#!/usr/bin/env python3
"""Create localized Binary Pot logo placeholder tiles."""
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

ROOT = os.path.dirname(os.path.abspath(__file__))


def periodic_clean(im, box, vectors=((-22, -22), (22, 22), (-44, -44), (44, 44))):
    """Fill the central logo using the tile's diagonal watermark period."""
    arr = np.array(im.convert('RGB')).copy()
    h, w = arr.shape[:2]
    x1, y1, x2, y2 = box
    clean = np.ones((h, w), dtype=bool)
    clean[y1:y2 + 1, x1:x2 + 1] = False
    out = arr.copy()
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            found = None
            for vx, vy in vectors:
                xx, yy = x + vx, y + vy
                if 0 <= xx < w and 0 <= yy < h and clean[yy, xx]:
                    found = (xx, yy)
                    break
            if found is not None:
                out[y, x] = arr[found[1], found[0]]
    return Image.fromarray(out)


def draw_tile_logo(im, scale=1.0):
    im = im.convert('RGB')
    draw = ImageDraw.Draw(im)
    cx = im.width / 2
    cy = im.height / 2 + 2 * scale
    f1 = font(DEFAULT_FONT, max(8, round(22 * scale)))
    f2 = font(DEFAULT_FONT, max(9, round(30 * scale)))
    # Draw separately so the two lines can use display-like sizes while still
    # fitting the little tile.  Slight overlap reproduces the compact logo feel.
    parts = [('BINARY', f1, cy - 12 * scale), ('POT', f2, cy + 13 * scale)]
    for text, fnt, yy in parts:
        for dx, dy in ((2 * scale, 2 * scale),):
            draw.text((cx + dx, yy + dy), text, font=fnt, fill='#1a2a4a', anchor='mm',
                      stroke_width=max(1, round(2 * scale)), stroke_fill='#1a2a4a')
        draw.text((cx, yy), text, font=fnt, fill='#ffffff', anchor='mm',
                  stroke_width=max(1, round(2 * scale)), stroke_fill='#1a9bc8')
    return im


def main():
    src = Image.open(os.path.join(ROOT, 'gfx-orig', 'arc9', 'mem_huta.jpg'))
    clean = periodic_clean(src, (25, 27, 128, 91))
    tile = draw_tile_logo(clean, 1.0)
    out9 = os.path.join(ROOT, 'gfx-work', 'arc9', 'mem_huta.jpg')
    os.makedirs(os.path.dirname(out9), exist_ok=True)
    tile.save(out9, quality=95)
    save_job(os.path.join(ROOT, 'job-mem_huta.json'), {
        'mode': 'periodic_watermark_logo_tile',
        'source': 'gfx-orig/arc9/mem_huta.jpg',
        'output': 'gfx-work/arc9/mem_huta.jpg',
        'clean_box': [25, 27, 128, 91],
        'period_vectors': [[-22, -22], [22, 22], [-44, -44], [44, 44]],
        'text': 'BINARY\nPOT',
        'font': DEFAULT_FONT,
        'notes': 'Japanese logotype removed using the repeating Binary Pot watermark period; English display logo redrawn.',
    })
    print('wrote', out9)

    # cg_huta is the same placeholder asset downscaled/cropped to 105x80.
    small = tile.resize((105, 80), Image.Resampling.LANCZOS)
    out1 = os.path.join(ROOT, 'gfx-work', 'arc1', 'cg_huta.jpg')
    os.makedirs(os.path.dirname(out1), exist_ok=True)
    small.save(out1, quality=95)
    save_job(os.path.join(ROOT, 'job-cg_huta.json'), {
        'mode': 'resize_localized_logo_tile',
        'source': 'gfx-work/arc9/mem_huta.jpg',
        'output': 'gfx-work/arc1/cg_huta.jpg',
        'resize': [105, 80],
        'notes': 'Downscaled copy of the localized mem_huta placeholder, matching the original asset relationship.',
    })
    print('wrote', out1)


if __name__ == '__main__':
    main()