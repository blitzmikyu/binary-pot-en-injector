#!/usr/bin/env python3
"""Rebuild the position-select SYSTEM strip (four-cell alphablend format)."""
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
CELL = 105
H = 70
CENTER = (52, 39)
R = 31


def badge_array(fill_text):
    """Return RGB color cell and L inverted-alpha cell for one state."""
    # RGB color cell, transparent black background.
    arr = np.zeros((H, CELL, 3), dtype=float)
    cx, cy = CENTER
    yy, xx = np.mgrid[0:H, 0:CELL]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    # shadow behind badge
    sd = np.sqrt((xx - cx - 3) ** 2 + (yy - cy - 3) ** 2)
    shadow = (sd <= R + 1)
    arr[shadow] = np.array([8, 25, 68], float) * 0.92

    # Molded/seal blue circular badge.
    vertical = np.clip((yy - (cy - R)) / (2 * R), 0, 1)[:, :, None]
    horizontal = np.clip((xx - (cx - R)) / (2 * R), 0, 1)[:, :, None]
    light = np.array([86, 174, 224], float)
    mid = np.array([35, 119, 194], float)
    dark = np.array([15, 64, 139], float)
    face = (1 - vertical) * light + vertical * dark
    face = face * (1 - horizontal * 0.20) + mid * (horizontal * 0.20)
    # Subtle machined-ring texture.
    face += np.sin(dist * 1.8)[:, :, None] * 4.0
    inside = dist <= R
    arr[inside] = face[inside]
    # Outer cyan rim and inner darker ring.
    rim = (dist <= R) & (dist >= R - 2.2)
    arr[rim] = [111, 211, 242]
    rim2 = (dist < R - 2.2) & (dist >= R - 4.0)
    arr[rim2] = arr[rim2] * 0.35 + np.array([13, 70, 150], float) * 0.65
    # Decorative faint concentric rings evocative of the original seal text.
    for rr, alpha in ((R - 7, 0.30), (R - 12, 0.20)):
        ring = (dist <= rr) & (dist >= rr - 0.9)
        arr[ring] = arr[ring] * (1 - alpha) + np.array([145, 218, 245], float) * alpha

    color = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(color)

    # Inverted alpha cell: white transparent, black opaque.  Build it with the
    # same geometry, then replay text silhouettes so no Japanese shape survives.
    alpha = Image.new('RGB', (CELL, H), '#ffffff')
    ad = ImageDraw.Draw(alpha)
    ad.ellipse((cx - R + 3, cy - R + 3, cx + R + 3, cy + R + 3), fill='#555555')
    ad.ellipse((cx - R, cy - R, cx + R, cy + R), fill='#000000')

    top_font = font(DEFAULT_FONT, 18)
    bot_font = font(DEFAULT_FONT, 19)
    # Two-line treatment deliberately mirrors the bilingual source: small caption
    # above, large localized label below.
    elements = [
        ('SYSTEM', top_font, (cx, 20), 1),
        ('SYSTEM', bot_font, (cx, 45), 2),
    ]
    for text, fnt, pos, sw in elements:
        x, y = pos
        draw.text((x + 2, y + 2), text, font=fnt, fill='#1a2a4a', anchor='mm',
                  stroke_width=sw, stroke_fill='#1a2a4a')
        draw.text(pos, text, font=fnt, fill=fill_text, anchor='mm',
                  stroke_width=sw, stroke_fill='#1a9bc8')
        ad.text((x + 2, y + 2), text, font=fnt, fill='#303030', anchor='mm',
                stroke_width=sw, stroke_fill='#303030')
        ad.text(pos, text, font=fnt, fill='#000000', anchor='mm',
                stroke_width=sw, stroke_fill='#000000')
    return color, alpha


def main():
    normal, normal_a = badge_array('#ffffff')
    hover, hover_a = badge_array('#ffd34a')
    out = Image.new('RGB', (420, 70), '#000000')
    out.paste(normal, (0, 0))
    out.paste(normal_a, (105, 0))
    out.paste(hover, (210, 0))
    out.paste(hover_a, (315, 0))
    os.makedirs(os.path.join(ROOT, 'gfx-work', 'arc1'), exist_ok=True)
    path = os.path.join(ROOT, 'gfx-work', 'arc1', 'ps_sys.jpg')
    out.save(path, quality=95)
    save_job(os.path.join(ROOT, 'job-ps_sys.json'), {
        'mode': 'four_cell_round_system_strip_rebuild',
        'source': 'gfx-orig/arc1/ps_sys.jpg',
        'output': 'gfx-work/arc1/ps_sys.jpg',
        'layout': '[normal RGB | normal inverted alpha | hover RGB | hover inverted alpha]',
        'cell_size': [105, 70],
        'texts': ['SYSTEM', 'SYSTEM'],
        'normal_fill': '#ffffff',
        'hover_fill': '#ffd34a',
        'font': DEFAULT_FONT,
        'notes': 'Entire color/alpha cells rebuilt so no Japanese silhouette remains in the inverted alpha data.',
    })
    print('wrote', path)


if __name__ == '__main__':
    main()