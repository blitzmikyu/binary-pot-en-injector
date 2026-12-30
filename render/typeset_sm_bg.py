#!/usr/bin/env python3
"""Typeset the four sound-mode track-list backgrounds.

The sound-mode café backdrop is a lightened copy of arc/bg_201.jpg.  That
clean background is therefore used as a donor for the list area, avoiding
large-blur inpainting scars; the replacement text is then fitted in the same
two-column registration.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')


from typeset_pass2 import DEFAULT_FONT, save_job, font, measure
from typeset_sm_comments import TRACKS

ROOT = os.path.dirname(os.path.abspath(__file__))
ORIG1 = os.path.join(ROOT, 'gfx-orig', 'arc1')
ORIG = os.path.join(ROOT, 'gfx-orig', 'arc')
OUT = os.path.join(ROOT, 'gfx-work', 'arc1')

# Robust linear fit of sm_bg central art against clean bg_201, calculated on
# text-free regions (see pass-2 notes).  The sound-mode scene is essentially a
# 50% white lift of the café background.
COEF = [
    (0.51004862, 126.14413351),
    (0.49784037, 127.82554419),
    (0.48626912, 129.48490869),
]
ROW_Y = [109 + 31 * i for i in range(10)]
LEFT_BOX = [90, 0, 382, 0]
RIGHT_BOX = [406, 0, 776, 0]


def clean_cafe():
    bg = np.array(Image.open(os.path.join(ORIG, 'bg_201.jpg')).convert('RGB')).astype(float)
    out = np.zeros_like(bg)
    for c, (a, b) in enumerate(COEF):
        out[:, :, c] = bg[:, :, c] * a + b
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def fit_line(draw, text, box, max_size=20, min_size=14):
    x1, y1, x2, y2 = box
    for size in range(max_size, min_size - 1, -1):
        fnt = font(DEFAULT_FONT, size)
        bb = measure(draw, text, fnt, 2)
        if bb[2] - bb[0] <= x2 - x1 and bb[3] - bb[1] <= y2 - y1 + 3:
            return fnt, size
    return font(DEFAULT_FONT, min_size), min_size


def draw_track(draw, xy, text, fnt, fill):
    x, y = xy
    # Navy silhouette first, then the pass-standard white/cyan face.  The
    # original list uses the same heavy outline registration.
    draw.text((x + 2, y + 2), text, font=fnt, fill='#1a2a4a', anchor='lm',
              stroke_width=2, stroke_fill='#1a2a4a')
    draw.text((x, y), text, font=fnt, fill=fill, anchor='lm',
              stroke_width=2, stroke_fill='#1a9bc8')


def circular_button_patch(im, center, label, hover=False, radius=32):
    """Rebuild one small round control as a clean localized button.

    The source labels extend all the way into the rim, so partial inpainting
    always leaves fragments.  At this size a faithful molded-blue replacement
    button is cleaner than a damaged decorative ring.
    """
    arr = np.array(im).copy().astype(float)
    cx, cy = center
    r = radius
    h, w = arr.shape[:2]
    y0, y1 = max(0, cy - r - 5), min(h - 1, cy + r + 5)
    x0, x1 = max(0, cx - r - 5), min(w - 1, cx + r + 5)
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    region = arr[y0:y1 + 1, x0:x1 + 1]

    # Soft navy drop shadow behind the disc, matching the original buttons.
    shadow_dist = np.sqrt((xx - cx - 3) ** 2 + (yy - cy - 3) ** 2)
    shadow_a = np.clip((r + 1 - shadow_dist) / 2.5, 0, 1)[:, :, None] * 0.82
    region[:] = region * (1 - shadow_a) + np.array([18, 42, 92], float) * shadow_a

    # Molded blue face: light upper-left, darker lower-right, subtle grain.
    vertical = np.clip((yy - (cy - r)) / (2 * r), 0, 1)[:, :, None]
    horizontal = np.clip((xx - (cx - r)) / (2 * r), 0, 1)[:, :, None]
    light = np.array([72, 154, 211], float)
    mid = np.array([42, 117, 184], float)
    dark = np.array([24, 78, 141], float)
    face = (1 - vertical) * light + vertical * dark
    face = face * (1 - horizontal * 0.18) + mid * (horizontal * 0.18)
    face += np.sin((xx * 1.7 + yy * 2.3) * 0.8)[:, :, None] * 1.4
    face_a = np.clip((r - dist) / 1.5, 0, 1)[:, :, None]
    region[:] = region * (1 - face_a) + face * face_a

    # Cyan outer rim and a darker inner bevel.
    rim = (dist <= r) & (dist >= r - 2.2)
    rim2 = (dist < r - 2.2) & (dist >= r - 4.0)
    region[rim] = np.array([105, 203, 239], float)
    region[rim2] = np.array([21, 82, 148], float) * 0.75 + region[rim2] * 0.25

    arr[y0:y1 + 1, x0:x1 + 1] = region
    im2 = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(im2)
    fnt = font(DEFAULT_FONT, max(12, int(r * 0.32)))
    draw.text((cx + 1, cy + 2), label, font=fnt, fill='#102850', anchor='mm',
              stroke_width=1, stroke_fill='#102850')
    draw.text((cx, cy + 1), label, font=fnt, fill='#ffffff', anchor='mm',
              stroke_width=1, stroke_fill='#1a9bc8')
    return im2


def render(num):
    name = f'sm_bg{num}'
    im = Image.open(os.path.join(ORIG1, f'{name}.jpg')).convert('RGB')
    donor = clean_cafe()
    # Replace only the two-column list area.  This area contains no other UI;
    # header, separator, composer panel and round controls remain original.
    arr = np.array(im)
    darr = np.array(donor)
    arr[82:418, 0:800] = darr[82:418, 0:800]
    im = Image.fromarray(arr)
    draw = ImageDraw.Draw(im)
    fill = '#ffffff' if num != 4 else '#f6aa18'
    rows_present = {1: 18, 2: 19, 3: 20, 4: 20}[num]
    jobs = []
    for n in range(1, rows_present + 1):
        title = TRACKS[n][0]
        text = f'{n}. {title}'
        col = 0 if n <= 10 else 1
        row = (n - 1) % 10
        y = ROW_Y[row]
        x1 = LEFT_BOX[0] if col == 0 else RIGHT_BOX[0]
        x2 = LEFT_BOX[2] if col == 0 else RIGHT_BOX[2]
        box = [x1, y - 15, x2, y + 15]
        fnt, size = fit_line(draw, text, box, max_size=20, min_size=14)
        draw_track(draw, (x1, y), text, fnt, fill)
        jobs.append({'track': n, 'text': text, 'box': box, 'size': size, 'fill': fill})

    # The original labels protrude a few pixels beyond the circular faces.
    # Restore the clean café donor behind the upper halves before drawing the
    # replacement buttons so no white outline fragments survive outside them.
    arr = np.array(im)
    arr[505:538, 515:760] = darr[505:538, 515:760]
    im = Image.fromarray(arr)

    # Round controls have overlapping English captions and large Japanese labels.
    # Rebuild the inner disk and restate each action once in English.
    for center, label in (((559, 542), 'EXIT'), ((636, 542), 'STOP'), ((713, 542), 'PLAY')):
        im = circular_button_patch(im, center, label, num == 4)
    return im, jobs


def main():
    os.makedirs(OUT, exist_ok=True)
    for num in range(1, 5):
        name = f'sm_bg{num}'
        im, rows = render(num)
        out = os.path.join(OUT, f'{name}.jpg')
        im.save(out, quality=95)
        spec = {
            'mode': 'sound_mode_track_list',
            'source': f'gfx-orig/arc1/{name}.jpg',
            'output': f'gfx-work/arc1/{name}.jpg',
            'background_reconstruction': {
                'donor': 'gfx-orig/arc/bg_201.jpg',
                'region': [0, 82, 799, 417],
                'per_channel_linear_transform': COEF,
                'reason': 'sound-mode café art is the clean bg_201 background with a white lift',
            },
            'font': DEFAULT_FONT,
            'rows': rows,
            'controls': [
                {'center': [559, 542], 'text': 'EXIT'},
                {'center': [636, 542], 'text': 'STOP'},
                {'center': [713, 542], 'text': 'PLAY'},
            ],
            'notes': 'All rows including originally Latin titles redrawn for consistent ASCII numbering and outlines. sm_bg4 uses the original orange selected-row fill.',
        }
        save_job(os.path.join(ROOT, f'job-{name}.json'), spec)
        print('wrote', out)


if __name__ == '__main__':
    main()