#!/usr/bin/env python3
"""Pass-2 typesetting helpers for Binary Pot graphics.

The pass-1 tool is optimised for ordinary JPEGs and four-cell text-only alpha
strips.  This module adds the two-pass-2 formats used by the remaining UI art:

* 2 half :a images: visible RGB on the left, inverted alpha on the right.
* direct image text replacement with inpainting / synthetic panel rebuilding.

Job files are plain JSON so every output remains reproducible.  The schema is
intentionally simple and documented in README-like comments at the bottom of
this file's implementation rather than hidden in ad hoc shell history.
"""
import json
import math
import os
import sys
import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')


# Reuse the pass-1 diffusion/text-detection code rather than maintaining a copy.
from typeset_job import (
    FONT,
    dilate_mask,
    fill_holes,
    inpaint_box,
    cyan_text_mask,
    white_text_mask,
    blue_text_mask,
    dark_blue_text_mask,
)

DEFAULT_FONT = FONT
NAVY = '#1a2a4a'
CYAN = '#1a9bc8'
WHITE = '#ffffff'


def font(path=DEFAULT_FONT, size=20):
    return ImageFont.truetype(path, int(size))


def measure(draw, text, fnt, stroke_w=0, spacing=2):
    if '\n' in text:
        return draw.multiline_textbbox((0, 0), text, font=fnt, spacing=spacing,
                                       stroke_width=stroke_w, align='center')
    return draw.textbbox((0, 0), text, font=fnt, stroke_width=stroke_w)


def fit_font(draw, text, box, size, stroke_w=2, spacing=2, font_path=DEFAULT_FONT,
             pad_x=0, pad_y=0, min_size=6):
    """Largest font <= size whose rendered bbox fits inside box."""
    x1, y1, x2, y2 = box
    allow_w = max(1, x2 - x1 - pad_x)
    allow_h = max(1, y2 - y1 - pad_y)
    size = int(size)
    while size > min_size:
        fnt = font(font_path, size)
        bb = measure(draw, text, fnt, stroke_w, spacing)
        if bb[2] - bb[0] <= allow_w and bb[3] - bb[1] <= allow_h:
            return fnt, size
        size -= 1
    return font(font_path, min_size), min_size


def draw_styled(draw, pos, text, size=20, fill=WHITE, stroke=CYAN,
                stroke_w=2, shadow=True, shadow_fill=NAVY,
                shadow_offset=(2, 2), anchor='mm', spacing=2,
                align='center', font_path=DEFAULT_FONT):
    """Draw pass-style white/cyan/navy text.  pos semantics follow anchor."""
    fnt = font(font_path, size)
    x, y = pos
    if shadow:
        sx, sy = shadow_offset
        if '\n' in text:
            draw.multiline_text((x + sx, y + sy), text, font=fnt,
                                fill=shadow_fill, anchor=anchor, spacing=spacing,
                                align=align, stroke_width=stroke_w,
                                stroke_fill=shadow_fill)
        else:
            draw.text((x + sx, y + sy), text, font=fnt, fill=shadow_fill,
                      anchor=anchor, stroke_width=stroke_w,
                      stroke_fill=shadow_fill)
    if '\n' in text:
        draw.multiline_text((x, y), text, font=fnt, fill=fill, anchor=anchor,
                            spacing=spacing, align=align,
                            stroke_width=stroke_w, stroke_fill=stroke)
    else:
        draw.text((x, y), text, font=fnt, fill=fill, anchor=anchor,
                  stroke_width=stroke_w, stroke_fill=stroke)


def wrap_to_width(draw, text, fnt, width):
    """Greedy word-wrap measured in pixels."""
    lines = []
    for para in text.split('\n'):
        words = para.split()
        if not words:
            lines.append('')
            continue
        cur = words[0]
        for word in words[1:]:
            trial = cur + ' ' + word
            if draw.textlength(trial, font=fnt) <= width:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return '\n'.join(lines)


def fit_wrapped(draw, text, box, size=12, min_size=7, font_path=DEFAULT_FONT,
                spacing=1, stroke_w=0):
    """Wrap English prose to a box, shrinking until both dimensions fit."""
    x1, y1, x2, y2 = box
    width = x2 - x1
    height = y2 - y1
    for sz in range(int(size), int(min_size) - 1, -1):
        fnt = font(font_path, sz)
        wrapped = wrap_to_width(draw, text, fnt, width)
        bb = draw.multiline_textbbox((0, 0), wrapped, font=fnt, spacing=spacing,
                                     stroke_width=stroke_w)
        if bb[2] - bb[0] <= width and bb[3] - bb[1] <= height:
            return fnt, sz, wrapped
    fnt = font(font_path, min_size)
    return fnt, min_size, wrap_to_width(draw, text, fnt, width)


def clear_rect(arr, box, value):
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    x1 = max(0, x1); y1 = max(0, y1)
    x2 = min(arr.shape[1] - 1, x2); y2 = min(arr.shape[0] - 1, y2)
    if x2 >= x1 and y2 >= y1:
        arr[y1:y2 + 1, x1:x2 + 1] = value


def text_position(box, align='center', margin=0, dx=0, dy=0):
    x1, y1, x2, y2 = box
    if align == 'left':
        return (x1 + margin, (y1 + y2) / 2 + dy, 'lm')
    if align == 'right':
        return (x2 - margin, (y1 + y2) / 2 + dy, 'rm')
    return ((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, 'mm')


def render_dual_alpha(src, job_spec, out_path):
    """Render a job onto a two-half inverted-alpha JPEG.

    Region keys: box (original Japanese area in the visible half), text,
    text_box, size, align, fill/stroke/stroke_w/shadow settings, clear_pad.
    Color pixels inside the original area are blacked; alpha pixels are whited
    (transparent), then the replacement union silhouette is drawn black.
    """
    im = Image.open(src).convert('RGB')
    arr = np.array(im)
    h, w = arr.shape[:2]
    half = w // 2
    work = Image.fromarray(arr)
    color_draw = ImageDraw.Draw(work)

    # First clear color and alpha regions.  All these backgrounds use black in
    # transparent color space and white in inverted-alpha transparent space.
    for r in job_spec.get('regions', []):
        box = r.get('box', r.get('text_box'))
        pad = int(r.get('clear_pad', 1))
        if r.get('clear', True):
            x1, y1, x2, y2 = [int(round(v)) for v in box]
            cbox = [x1 - pad, y1 - pad, x2 + pad, y2 + pad]
            clear_rect(arr, cbox, 0)
            abox = [cbox[0] + half, cbox[1], cbox[2] + half, cbox[3]]
            clear_rect(arr, abox, 255)

    work = Image.fromarray(arr)
    color_draw = ImageDraw.Draw(work)

    # Render visible text first.  Record drawing operations, then replay them
    # into the alpha half as solid black silhouettes.
    replay = []
    for r in job_spec.get('regions', []):
        if not r.get('text'):
            continue
        box = r.get('text_box', r['box'])
        align = r.get('align', 'center')
        margin = int(r.get('margin', 0))
        x, y, anch = text_position(box, align, margin, r.get('dx', 0), r.get('dy', 0))
        stroke_w = int(r.get('stroke_w', max(1, round(int(r.get('size', 20)) / 10))))
        spacing = int(r.get('spacing', 2))
        size = int(r.get('size', 20))
        if r.get('fit', True):
            fnt, size = fit_font(
                color_draw, r['text'], box, size, stroke_w, spacing,
                r.get('font', DEFAULT_FONT), int(r.get('fit_pad_x', 0)),
                int(r.get('fit_pad_y', 0)))
        else:
            fnt = font(r.get('font', DEFAULT_FONT), size)
        fill = r.get('fill', WHITE)
        stroke = r.get('stroke', CYAN)
        shadow_fill = r.get('shadow_fill', NAVY)
        sox, soy = r.get('shadow_offset', [2, 2])
        shadow = r.get('shadow', True)
        if shadow:
            _draw_text_anchor(color_draw, (x + sox, y + soy), r['text'], fnt,
                              shadow_fill, shadow_fill, stroke_w, spacing, anch,
                              align)
        _draw_text_anchor(color_draw, (x, y), r['text'], fnt,
                          fill, stroke, stroke_w, spacing, anch, align)
        replay.append((r['text'], fnt, x, y, stroke_w, spacing, anch,
                       shadow, sox, soy, align))

    arr = np.array(work)
    # Alpha silhouettes.  Draw on a separate overlay so anti-aliasing can be
    # thresholded cleanly; black remains opaque in NScripter inverted alpha.
    alpha_img = Image.fromarray(arr.copy())
    adraw = ImageDraw.Draw(alpha_img)
    for text, fnt, x, y, sw, spacing, anch, shadow, sox, soy, align in replay:
        xx = x + half
        if shadow:
            _draw_text_anchor(adraw, (xx + sox, y + soy), text, fnt,
                              '#000000', '#000000', sw, spacing, anch, align)
        _draw_text_anchor(adraw, (xx, y), text, fnt,
                          '#000000', '#000000', sw, spacing, anch, align)
    alpha_img.save(out_path, quality=int(job_spec.get('quality', 95)))


def _draw_text_anchor(draw, xy, text, fnt, fill, stroke_fill, stroke_w,
                      spacing=2, anchor='mm', align='center'):
    if '\n' in text:
        draw.multiline_text(xy, text, font=fnt, fill=fill, anchor=anchor,
                            spacing=spacing, align=align,
                            stroke_width=stroke_w, stroke_fill=stroke_fill)
    else:
        draw.text(xy, text, font=fnt, fill=fill, anchor=anchor,
                  stroke_width=stroke_w, stroke_fill=stroke_fill)


def load_job(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save_job(path, spec):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
        f.write('\n')


def run_job_file(job_path, work_root='.'):
    spec = load_job(job_path)
    src = os.path.join(work_root, spec['source'])
    out = os.path.join(work_root, spec['output'])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if spec.get('mode') == 'dual_alpha':
        render_dual_alpha(src, spec, out)
    else:
        raise ValueError(f"unsupported generic mode {spec.get('mode')!r}; use a custom script")
    print('wrote', out)


if __name__ == '__main__':
    if len(sys.argv) >= 2:
        for p in sys.argv[1:]:
            run_job_file(p, os.path.dirname(os.path.abspath(p)))