#!/usr/bin/env python3
"""Run a typesetting job spec on an image.

Spec: {"regions":[{"box":[x1,y1,x2,y2],"text":"...","size":N,
                   "stroke_w":N(optional)}]}
Inpaints each box then renders replacement centered in the original box.

Useful optional per-region keys:
  pad / inpaint_pad   extra pixels around box while inpainting (default 4)
  inpaint             false to leave pixels untouched
  fill, stroke        main text colors (defaults: #ffffff, #1a9bc8)
  stroke_w            outline width (default 3)
  shadow              false to disable the navy shadow
  shadow_fill         shadow color (default #1a2a4a)
  shadow_offset       [dx,dy] (default [2,2])
  dx, dy              post-centering text adjustment
  text_box            center/fit in this box instead of the inpaint box
  spacing             multiline spacing in pixels (default 2)
  fit                 false to disable automatic shrinking
"""
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')


FONT = __font_path__('DejaVuSans-Bold.ttf')


def dilate_mask(mask, radius):
    """Small binary dilation implemented with slices (no scipy dependency)."""
    radius = int(radius)
    if radius <= 0:
        return mask.copy()
    h, w = mask.shape
    padded = np.pad(mask, radius, mode='constant', constant_values=False)
    out = np.zeros_like(mask)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy > radius * radius:
                continue
            out |= padded[radius + dy:radius + dy + h,
                          radius + dx:radius + dx + w]
    return out


def fill_holes(mask):
    """Fill background enclaves inside a binary contour mask."""
    inv = ~mask
    h, w = mask.shape
    reachable = np.zeros_like(mask)
    from collections import deque
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if inv[y, x] and not reachable[y, x]:
                reachable[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if inv[y, x] and not reachable[y, x]:
                reachable[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if (0 <= ny < h and 0 <= nx < w and inv[ny, nx]
                    and not reachable[ny, nx]):
                reachable[ny, nx] = True
                q.append((ny, nx))
    return mask | (inv & ~reachable)


def shift_mask(mask, dx, dy):
    """Translate a boolean mask without wrapping."""
    out = np.zeros_like(mask)
    h, w = mask.shape
    sx1 = max(0, -dx)
    sx2 = min(w, w - dx)
    sy1 = max(0, -dy)
    sy2 = min(h, h - dy)
    dx1 = max(0, dx)
    dy1 = max(0, dy)
    if sx2 > sx1 and sy2 > sy1:
        out[dy1:dy1 + (sy2 - sy1), dx1:dx1 + (sx2 - sx1)] = (
            mask[sy1:sy2, sx1:sx2])
    return out


def cyan_text_mask(region):
    """Detect the bright cyan outline used by the original label font.

    The blue counters in the position-select art are darker (green channel
    usually below 130), while the label outline/antialiasing is brighter.  The
    outline is dilated by the caller so it also covers the enclosed white fill
    and the offset navy shadow.
    """
    rr = region[:, :, 0].astype(int)
    gg = region[:, :, 1].astype(int)
    bb = region[:, :, 2].astype(int)
    return ((bb > 140) & (gg > 135) & (rr < 130) &
            ((bb - rr) > 40) & ((bb - gg) > 12))


def diffuse_unknown(region, unknown, smooth_passes=8):
    """Fill small unknown areas from their surroundings.

    First peel/copy nearby known pixels inward so diagonal grain can continue
    across thin strokes, then relax only the unknown pixels for a few passes to
    hide hard directional seams.  Known pixels are never altered.
    """
    work = region.copy()
    known = ~unknown
    if not unknown.any():
        return work

    for _ in range(max(region.shape[0], region.shape[1]) * 2):
        if known.all():
            break
        new = work.copy()
        newknown = known.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sk = np.roll(known, (dy, dx), (0, 1))
            sv = np.roll(work, (dy, dx), (0, 1))
            upd = ~known & sk
            # Avoid copying wrapped pixels across the border.
            if dy == 1:
                upd[0, :] = False
            elif dy == -1:
                upd[-1, :] = False
            if dx == 1:
                upd[:, 0] = False
            elif dx == -1:
                upd[:, -1] = False
            new[upd] = sv[upd]
            newknown |= upd
        work, known = new, newknown

    # A few Laplacian relaxation passes.  Eight is enough to soften the fill
    # without turning narrow diagonal texture into a flat wash.
    for _ in range(smooth_passes):
        total = np.zeros_like(work)
        count = np.zeros(work.shape[:2], dtype=float)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shifted = np.roll(work, (dy, dx), (0, 1))
            valid = np.ones(work.shape[:2], dtype=bool)
            if dy == 1:
                valid[0, :] = False
            elif dy == -1:
                valid[-1, :] = False
            if dx == 1:
                valid[:, 0] = False
            elif dx == -1:
                valid[:, -1] = False
            total[valid] += shifted[valid]
            count[valid] += 1
        avg = total / np.maximum(count[:, :, None], 1)
        work[unknown] = avg[unknown]
    return work


def white_text_mask(region):
    """Detect the opaque white fill of tile lettering on blue art."""
    rr = region[:, :, 0].astype(int)
    gg = region[:, :, 1].astype(int)
    bb = region[:, :, 2].astype(int)
    return (rr > 175) & (gg > 175) & (bb > 175)


def dark_blue_text_mask(region):
    """Detect the dark navy-blue outline used by the large header label."""
    rr = region[:, :, 0].astype(int)
    gg = region[:, :, 1].astype(int)
    bb = region[:, :, 2].astype(int)
    return ((rr < 100) & (gg < 130) & (bb > 80) & (bb < 170) &
            ((bb - gg) > 15) & ((gg - rr) > 8))


def blue_text_mask(region):
    """Detect the periwinkle/navy lettering used in speech-bubble buttons."""
    rr = region[:, :, 0].astype(int)
    gg = region[:, :, 1].astype(int)
    bb = region[:, :, 2].astype(int)
    return ((bb > 120) & (rr < 165) & (gg < 175) &
            ((bb - rr) > 35) & ((bb - gg) > 8))


def synth_name_plaque(arr, width, clear_width=380):
    """Rebuild the position-select name strip as one continuous striped plaque.

    The source graphics use NScripter alphablend JPEGs: color in the left half
    and an inverted alpha level in the right half.  Japanese full names were
    split over separate kanji tiles; English given names are much shorter, so a
    compact continuous plaque is both cleaner and more legible.  The stripe and
    border palette is sampled/approximated from the original tile faces.
    """
    out = arr.copy()
    h, w = out.shape[:2]
    half = w // 2
    width = int(width)
    clear_width = min(int(clear_width), half)

    # Clear every original tile/shadow first.  In the alpha half, white is
    # transparent; black color pixels are irrelevant once transparent.
    out[:, :clear_width] = 0
    out[:, half:half + clear_width] = 255

    if width <= 0 or width > half:
        return out

    # Diagonal pinstripes running bottom-left to top-right, with a broad slow
    # modulation approximating the hand-drawn original tile texture.
    yy, xx = np.mgrid[0:65, 0:width]
    period = 15
    ss = xx + yy
    wave = np.sin((ss % period) / period * 2 * np.pi)
    wave2 = np.sin((ss % 47) / 47 * 2 * np.pi + 0.8)
    t = (wave + 1) / 2
    u = (wave2 + 1) / 2
    dark = np.array([58, 105, 190], float)
    mid = np.array([92, 135, 211], float)
    light = np.array([145, 178, 232], float)
    col = mid[None, None, :] * (1 - t[:, :, None]) + light[None, None, :] * t[:, :, None]
    col = col * (0.90 + 0.10 * u[:, :, None]) + dark[None, None, :] * (0.10 * (1 - u[:, :, None]))
    out[:65, :width] = np.clip(col, 0, 255).astype(np.uint8)

    # Edge model sampled from the original tiles: light top/left bevel, dark
    # bottom/right bevel, then a soft navy shadow offset down/right.
    for y, c in enumerate(([169, 194, 239], [149, 178, 231], [104, 143, 214])):
        out[y, :width] = c
    for y, c in ((62, [69, 102, 161]), (63, [30, 54, 98]), (64, [18, 32, 63])):
        out[y, :width] = c
    for x, c in enumerate(([133, 160, 205], [122, 157, 219])):
        out[:65, x] = c
    if width >= 3:
        out[:65, width - 2] = [43, 75, 131]
        out[:65, width - 1] = [29, 48, 89]

    shadow_w = min(w - width, 5)
    if shadow_w > 0:
        out[65:71, 5:width + shadow_w] = [0, 5, 35]
        out[5:71, width:width + shadow_w] = [0, 5, 35]

    # Alpha: opaque face; the shadow uses the same 102 level as the source
    # strips (black opaque, white transparent, gray partial).
    out[:65, half:half + width] = 0
    if shadow_w > 0:
        out[65:71, half + 5:half + width + shadow_w] = 102
        out[5:71, half + width:half + width + shadow_w] = 102
    return out


def inpaint_box(arr, box, pad=4, detect_cyan=False, mask_dilate=4,
                detect_darkblue=False, detect_white=False, detect_blue=False):
    """Inpaint either a whole box or detected cyan text strokes inside it."""
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    x1 = max(0, x1 - pad)
    y1 = max(0, y1 - pad)
    x2 = min(arr.shape[1] - 1, x2 + pad)
    y2 = min(arr.shape[0] - 1, y2 + pad)
    out = arr.copy()
    region = out[y1:y2 + 1, x1:x2 + 1].astype(float)
    h, w, _ = region.shape
    if h <= 0 or w <= 0:
        return out

    if detect_cyan or detect_white or detect_blue:
        # Work in integer space for detection, but in float space for filling.
        # First close hairline gaps in the contour/fill mask, then fill the
        # interior: for cyan outlines this captures enclosed white fill even
        # over white art, and for direct white lettering it covers counters.
        # The baked shadow is the same glyph silhouette offset down/right, so
        # cover a shifted copy as well rather than relying on fragile dark-
        # pixel colour detection (the shadow changes colour over blue art).
        detect_region = out[y1:y2 + 1, x1:x2 + 1]
        if detect_white:
            base = white_text_mask(detect_region)
        elif detect_blue:
            base = blue_text_mask(detect_region)
        else:
            base = cyan_text_mask(detect_region)
        if detect_darkblue:
            base |= dark_blue_text_mask(detect_region)
        base = dilate_mask(base, 1)
        base = fill_holes(base)
        unknown = dilate_mask(base, mask_dilate)
        unknown |= shift_mask(unknown, 4, 4)
        # Never alter the outermost ring: it is both boundary and context.
        unknown[0, :] = unknown[-1, :] = False
        unknown[:, 0] = unknown[:, -1] = False
        smooth = 5
    else:
        # The interior corresponding to the requested box is unknown; the pad
        # ring remains known and acts as the boundary condition.
        unknown = np.zeros((h, w), dtype=bool)
        iy2 = max(pad, h - pad)
        ix2 = max(pad, w - pad)
        unknown[pad:iy2, pad:ix2] = True
        if not unknown.any():
            # Very small strips: preserve only the outermost pixel ring.
            unknown[1:-1, 1:-1] = True
        smooth = 8

    work = diffuse_unknown(region, unknown, smooth_passes=smooth)
    out[y1:y2 + 1, x1:x2 + 1] = work
    return out


def text_bbox(draw, xy, text, font, stroke_w, spacing):
    if '\n' in text:
        return draw.multiline_textbbox(
            xy, text, font=font, anchor='mm', spacing=spacing,
            stroke_width=stroke_w, align='center')
    return draw.textbbox(
        xy, text, font=font, anchor='mm', stroke_width=stroke_w)


def draw_text(draw, xy, text, font, fill, stroke, stroke_w, spacing):
    if '\n' in text:
        draw.multiline_text(
            xy, text, font=font, fill=fill, anchor='mm', align='center',
            spacing=spacing, stroke_width=stroke_w, stroke_fill=stroke)
    else:
        draw.text(xy, text, font=font, fill=fill, anchor='mm',
                  stroke_width=stroke_w, stroke_fill=stroke)


def fitted_font(draw, text, box, size, stroke_w, spacing, font_path,
                fit=True, fit_extra_x=8, fit_extra_y=4):
    x1, y1, x2, y2 = box
    font = ImageFont.truetype(font_path, size)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    if fit:
        width_allow = (x2 - x1) + fit_extra_x
        height_allow = (y2 - y1) + fit_extra_y
        while size > 6:
            bb = text_bbox(draw, (cx, cy), text, font, stroke_w, spacing)
            if (bb[2] - bb[0] <= width_allow and
                    bb[3] - bb[1] <= height_allow):
                break
            size -= 1
            font = ImageFont.truetype(font_path, size)
    return font, size, (cx, cy)


def render_alpha_text_strip(arr, spec):
    """Rebuild a two-cell NScripter alpha-button strip.

    These files are not four visible copies.  Their quarters are:
    cell0 color, cell0 alpha, cell1 color, cell1 alpha.  Alpha levels are
    inverted (black opaque, white transparent).  Clearing and rebuilding all
    four quarters avoids any Japanese silhouette surviving in the alpha data.
    """
    out = arr.copy()
    h, w = out.shape[:2]
    qw = w // 4
    if qw <= 0:
        return out

    # Color cells are black; alpha cells are transparent white.
    for x0, value in ((0, 0), (qw, 255), (2 * qw, 0), (3 * qw, 255)):
        out[:, x0:x0 + qw] = value

    img = Image.fromarray(out.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    for r in spec['regions']:
        if not r.get('text'):
            continue
        cell = int(r.get('cell', 0))
        color_x = cell * 2 * qw
        mask_x = color_x + qw
        box = [0, 0, qw - 1, h - 1]
        size = int(r.get('size', 20))
        stroke_w = int(r.get('stroke_w', max(1, round(size / 9))))
        spacing = int(r.get('spacing', 2))
        font_path = r.get('font', FONT)
        font, size, (cx, cy) = fitted_font(
            draw, r['text'], box, size, stroke_w, spacing, font_path,
            r.get('fit', True), int(r.get('fit_extra_x', -8)),
            int(r.get('fit_extra_y', 1)))
        cx += r.get('dx', 0)
        cy += r.get('dy', 0)
        fill = r.get('fill', '#ffffff')
        stroke = r.get('stroke', fill)
        shadow_fill = r.get('shadow_fill', '#303030')
        sox, soy = r.get('shadow_offset', [2, 2])

        # Visible color cell.
        if r.get('shadow', True):
            draw_text(draw, (color_x + cx + sox, cy + soy), r['text'], font,
                      shadow_fill, shadow_fill, stroke_w, spacing)
        draw_text(draw, (color_x + cx, cy), r['text'], font,
                  fill, stroke, stroke_w, spacing)

        # Inverted alpha cell: one solid silhouette for fill+outline+shadow.
        # Gray rather than black for the offset shadow gives the same softer
        # edge ownership seen in the original masks.
        silhouette = r.get('mask_fill', '#000000')
        shadow_mask = r.get('mask_shadow_fill', '#404040')
        if r.get('shadow', True):
            draw_text(draw, (mask_x + cx + sox, cy + soy), r['text'], font,
                      shadow_mask, shadow_mask, stroke_w, spacing)
        draw_text(draw, (mask_x + cx, cy), r['text'], font,
                  silhouette, silhouette, stroke_w, spacing)

    return np.array(img)


def render_region(draw, r):
    box = r.get('text_box', r['box'])
    x1, y1, x2, y2 = box
    size = int(r.get('size', 20))
    stroke_w = int(r.get('stroke_w', max(2, round(size / 8))))
    spacing = int(r.get('spacing', 2))
    font = ImageFont.truetype(r.get('font', FONT), size)
    cx, cy = (x1 + x2) / 2 + r.get('dx', 0), (y1 + y2) / 2 + r.get('dy', 0)

    # Shrink until the replacement fits the target box.  The small positive
    # width allowance mirrors the original tool; height is also checked so
    # tiny UI strips cannot overflow vertically.
    if r.get('fit', True):
        width_allow = (x2 - x1) + r.get('fit_extra_x', 8)
        height_allow = (y2 - y1) + r.get('fit_extra_y', 4)
        while size > 6:
            bb = text_bbox(draw, (cx, cy), r['text'], font, stroke_w, spacing)
            if (bb[2] - bb[0] <= width_allow and
                    bb[3] - bb[1] <= height_allow):
                break
            size -= 1
            font = ImageFont.truetype(r.get('font', FONT), size)
            if 'stroke_w' not in r:
                stroke_w = max(1, int(round(size / 8)))

    if r.get('align', 'center') == 'left':
        bb = text_bbox(draw, (cx, cy), r['text'], font, stroke_w, spacing)
        cx += (x1 + r.get('margin_x', 4)) - bb[0]
    fill = r.get('fill', '#ffffff')
    stroke = r.get('stroke', '#1a9bc8')
    if r.get('shadow', True):
        sox, soy = r.get('shadow_offset', [2, 2])
        shadow_fill = r.get('shadow_fill', '#1a2a4a')
        draw_text(draw, (cx + sox, cy + soy), r['text'], font,
                  shadow_fill, shadow_fill, stroke_w, spacing)
    draw_text(draw, (cx, cy), r['text'], font, fill, stroke, stroke_w, spacing)


def main():
    src, specp, out = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(specp, encoding='utf-8'))
    img = Image.open(src).convert('RGB')
    arr = np.array(img)

    if spec.get('alpha_strip'):
        arr = render_alpha_text_strip(arr, spec)
        Image.fromarray(arr.astype(np.uint8)).save(out, quality=95)
        print('wrote', out)
        return

    plaque = spec.get('name_plaque')
    if plaque:
        arr = synth_name_plaque(
            arr, plaque.get('width', 160), plaque.get('clear_width', 380))

    # Inpaint all regions first so replacement ink never contaminates later fills.
    for r in spec['regions']:
        if r.get('solid_fill') and r.get('inpaint', True):
            x1, y1, x2, y2 = [int(round(v)) for v in r['box']]
            val = r['solid_fill'].lstrip('#')
            arr[max(0,y1):min(arr.shape[0],y2+1),
                max(0,x1):min(arr.shape[1],x2+1)] = [int(val[i:i+2],16) for i in (0,2,4)]
        elif r.get('inpaint', True):
            arr = inpaint_box(
                arr, r['box'], int(r.get('pad', r.get('inpaint_pad', 4))),
                detect_cyan=bool(r.get('detect_cyan', False)),
                mask_dilate=int(r.get('mask_dilate', 4)),
                detect_darkblue=bool(r.get('detect_darkblue', False)),
                detect_white=bool(r.get('detect_white', False)),
                detect_blue=bool(r.get('detect_blue', False)))
        if r.get('alpha_opaque', False):
            # NScripter alphablend JPEGs store the inverted alpha level in the
            # right half.  Black is opaque there, so mirroring a small patch to
            # black opens otherwise transparent gaps underneath replacement text.
            h, w = arr.shape[:2]
            shift = int(r.get('alpha_shift', w // 2))
            apad = int(r.get('alpha_pad', 0))
            x1, y1, x2, y2 = [int(round(v)) for v in r.get('alpha_box', r['box'])]
            x1 = max(0, x1 + shift - apad)
            x2 = min(w - 1, x2 + shift + apad)
            y1 = max(0, y1 - apad)
            y2 = min(h - 1, y2 + apad)
            if x2 >= x1 and y2 >= y1:
                arr[y1:y2 + 1, x1:x2 + 1] = 0

    img = Image.fromarray(arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    for r in spec['regions']:
        if r.get('text'):
            render_region(draw, r)
    img.save(out, quality=95)
    print('wrote', out)


if __name__ == '__main__':
    main()