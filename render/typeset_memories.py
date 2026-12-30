#!/usr/bin/env python3
"""Typeset Memories-menu assets (mem_1 and mem10)."""
import os
import numpy as np
from PIL import Image, ImageDraw
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')


from typeset_pass2 import DEFAULT_FONT, save_job, font
from typeset_sm_bg import circular_button_patch

ROOT = os.path.dirname(os.path.abspath(__file__))

SLOT_POS = [
    (310, 100), (470, 100), (630, 100),
    (215, 225), (375, 225), (535, 225),
    (120, 350), (280, 350), (440, 350),
]
QUOTE = 'Set forth and walk about in the "WORLD",\nthrough its length and breadth;\nfor to you I will give it.'


def paste_with_feather(dst_arr, patch, x1, y1, feather_x=12, feather_y=8):
    h, w = patch.shape[:2]
    x2, y2 = x1 + w, y1 + h
    orig = dst_arr[y1:y2, x1:x2].astype(float)
    yy, xx = np.mgrid[0:h, 0:w]
    alpha = np.ones((h, w, 1))
    if feather_x:
        alpha *= np.clip((w - xx) / feather_x, 0, 1)[:, :, None]
    if feather_y:
        alpha *= np.clip((h - yy) / feather_y, 0, 1)[:, :, None]
    dst_arr[y1:y2, x1:x2] = np.clip(orig * (1 - alpha) + patch.astype(float) * alpha, 0, 255).astype(np.uint8)


def render_mem1():
    im = Image.open(os.path.join(ROOT, 'gfx-orig', 'arc1', 'mem_1.jpg')).convert('RGB')
    arr = np.array(im).copy()

    # The room underneath the menu is the night variant bg_012 with a strong
    # white lift.  Rebuild the header block from that clean donor.  The upper
    # checker strip is periodic, so the small part contaminated by the former
    # bilingual title is copied from the uncontaminated repetition to the right.
    arr[0:60, 0:360] = arr[0:60, 360:720]
    bg = np.array(Image.open(os.path.join(ROOT, 'gfx-orig', 'arc', 'bg_012.jpg')).convert('RGB')).astype(float)
    donor = np.clip(bg * 0.5 + 127.5, 0, 255).astype(np.uint8)
    paste_with_feather(arr, donor[60:190, 0:360], 0, 60, 14, 8)
    im = Image.fromarray(arr)

    # Replace every locked-memory placeholder with the already localized tile.
    tile = Image.open(os.path.join(ROOT, 'gfx-work', 'arc9', 'mem_huta.jpg')).convert('RGB')
    for x, y in SLOT_POS:
        im.paste(tile, (x, y))

    draw = ImageDraw.Draw(im)
    header_font = font(DEFAULT_FONT, 22)
    header = '- MEMORIES -'
    draw.text((168, 36), header, font=header_font, fill='#1a2a4a', anchor='mm',
              stroke_width=2, stroke_fill='#1a2a4a')
    draw.text((166, 34), header, font=header_font, fill='#ffffff', anchor='mm',
              stroke_width=2, stroke_fill='#1a9bc8')
    title_font = font(DEFAULT_FONT, 36)
    title = 'Memory Mode'
    draw.text((37, 107), title, font=title_font, fill='#1a2a4a', anchor='lm',
              stroke_width=2, stroke_fill='#1a2a4a')
    draw.text((35, 105), title, font=title_font, fill='#ffffff', anchor='lm',
              stroke_width=2, stroke_fill='#1a9bc8')
    qfont = font(DEFAULT_FONT, 11)
    # Shadow then face, in the same small bilingual-caption registration.
    draw.multiline_text((13, 132), QUOTE, font=qfont, fill='#1a2a4a', spacing=1,
                        stroke_width=1, stroke_fill='#1a2a4a')
    draw.multiline_text((12, 130), QUOTE, font=qfont, fill='#ffffff', spacing=1,
                        stroke_width=1, stroke_fill='#1a9bc8')

    # Lower-right circular EXIT control: rebuild as the same style of clean
    # localized molded button used in sound mode.
    im = circular_button_patch(im, (744, 550), 'EXIT')
    return im


def small_round_button(im, center, label, radius=23):
    """Rebuilding variant sized for the 60x50 mem10 state cells."""
    arr = np.array(im).copy().astype(float)
    cx, cy = center
    r = radius
    y0, y1 = max(0, cy - r - 4), min(im.height - 1, cy + r + 4)
    x0, x1 = max(0, cx - r - 4), min(im.width - 1, cx + r + 4)
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    region = arr[y0:y1 + 1, x0:x1 + 1]
    # shadow
    sd = np.sqrt((xx - cx - 2) ** 2 + (yy - cy - 2) ** 2)
    sa = np.clip((r + 1 - sd) / 2.0, 0, 1)[:, :, None] * 0.85
    region[:] = region * (1 - sa) + np.array([15, 38, 86], float) * sa
    vertical = np.clip((yy - (cy - r)) / (2 * r), 0, 1)[:, :, None]
    light = np.array([75, 157, 211], float)
    dark = np.array([24, 78, 141], float)
    face = (1 - vertical) * light + vertical * dark
    face += np.sin((xx * 1.9 + yy * 2.1) * 0.9)[:, :, None] * 1.5
    fa = np.clip((r - dist) / 1.5, 0, 1)[:, :, None]
    region[:] = region * (1 - fa) + face * fa
    rim = (dist <= r) & (dist >= r - 2.0)
    region[rim] = np.array([105, 203, 239], float)
    arr[y0:y1 + 1, x0:x1 + 1] = region
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(out)
    fnt = font(DEFAULT_FONT, 9)
    draw.text((cx + 1, cy + 2), label, font=fnt, fill='#102850', anchor='mm',
              stroke_width=1, stroke_fill='#102850')
    draw.text((cx, cy + 1), label, font=fnt, fill='#ffffff', anchor='mm',
              stroke_width=1, stroke_fill='#1a9bc8')
    return out


def render_mem10():
    im = Image.open(os.path.join(ROOT, 'gfx-orig', 'arc1', 'mem10.jpg')).convert('RGB')
    for cx in (30, 90):
        im = small_round_button(im, (cx, 25), 'EXIT', 23)
    return im


def main():
    os.makedirs(os.path.join(ROOT, 'gfx-work', 'arc1'), exist_ok=True)
    im = render_mem1()
    out = os.path.join(ROOT, 'gfx-work', 'arc1', 'mem_1.jpg')
    im.save(out, quality=95)
    save_job(os.path.join(ROOT, 'job-mem_1.json'), {
        'mode': 'memories_menu_rebuild',
        'source': 'gfx-orig/arc1/mem_1.jpg',
        'output': 'gfx-work/arc1/mem_1.jpg',
        'header': {
            'text': 'Memory Mode', 'position': [35, 105], 'size': 36,
            'small_header': '- MEMORIES -',
            'quote': QUOTE, 'quote_position': [12, 130], 'quote_size': 11,
            'donor': 'gfx-orig/arc/bg_012.jpg white-lifted by 50%',
        },
        'slot_tile': 'gfx-work/arc9/mem_huta.jpg',
        'slot_positions': SLOT_POS,
        'exit_button': {'center': [744, 550], 'text': 'EXIT', 'radius': 32},
        'notes': 'Japanese mode title and placeholder logos replaced; English flavor quote retained/retypeset.',
    })
    print('wrote', out)

    im = render_mem10()
    out = os.path.join(ROOT, 'gfx-work', 'arc1', 'mem10.jpg')
    im.save(out, quality=95)
    save_job(os.path.join(ROOT, 'job-mem10.json'), {
        'mode': 'two_state_round_exit_button',
        'source': 'gfx-orig/arc1/mem10.jpg',
        'output': 'gfx-work/arc1/mem10.jpg',
        'cells': [{'center': [30, 25], 'text': 'EXIT'}, {'center': [90, 25], 'text': 'EXIT'}],
        'notes': 'Normal/hover button cells rebuilt as clean localized molded circles.',
    })
    print('wrote', out)


if __name__ == '__main__':
    main()