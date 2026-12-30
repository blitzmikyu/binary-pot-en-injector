#!/usr/bin/env python3
"""Typesetter for Binary Pot baked graphics.

Detect cyan-outlined white label text, inpaint, render English replacements.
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

def detect_text_boxes(img_arr):
    """Find connected components of the cyan-blue outline color."""
    r = img_arr[:,:,0].astype(int); g = img_arr[:,:,1].astype(int); b = img_arr[:,:,2].astype(int)
    mask = ((b > 150) & (b - r > 40) & (g > r)).astype(np.uint8)
    lab = np.zeros(mask.shape, dtype=np.int32)
    n = 0
    H, W = mask.shape
    visited = np.zeros(mask.shape, dtype=bool)
    from collections import deque
    comps = []
    for sy in range(0, H, 2):
        for sx in range(0, W, 2):
            if mask[sy, sx] and not visited[sy, sx]:
                n += 1
                q = deque([(sy, sx)])
                visited[sy, sx] = True
                pts = []
                while q:
                    y, x = q.popleft()
                    pts.append((y, x))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = y + dy, x + dx
                            if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q.append((ny, nx))
                comps.append(pts)
    boxes = []
    for pts in comps:
        if len(pts) < 25:
            continue
        ys = np.array([p[0] for p in pts]); xs = np.array([p[1] for p in pts])
        x1, x2, y1, y2 = xs.min(), xs.max(), ys.min(), ys.max()
        w, h = x2-x1+1, y2-y1+1
        if w < 12 or h < 8 or w > 700 or h > 120:
            continue
        fill = len(xs) / (w*h)
        if fill < 0.05:  # sparse noise not text strokes
            continue
        boxes.append((x1, y1, x2, y2, len(xs)))
    # merge overlapping/nearby boxes (same label split into strokes)
    merged = []
    for b_ in sorted(boxes):
        x1,y1,x2,y2,c = b_
        placed = False
        for m in merged:
            mx1,my1,mx2,my2,mc = m
            if x1 < mx2+12 and x2 > mx1-12 and y1 < my2+8 and y2 > my1-8:
                m[0]=min(mx1,x1); m[1]=min(my1,y1); m[2]=max(mx2,x2); m[3]=max(my2,y2); m[4]=mc+c
                placed = True
                break
        if not placed:
            merged.append([x1,y1,x2,y2,c])
    return merged

def inpaint(img_arr, box, pad=3):
    """Simple surround-fill inpainting: diffuse edge pixels inward."""
    x1,y1,x2,y2 = box
    x1=max(0,x1-pad); y1=max(0,y1-pad); x2=min(img_arr.shape[1]-1,x2+pad); y2=min(img_arr.shape[0]-1,y2+pad)
    out = img_arr.copy()
    region = out[y1:y2+1, x1:x2+1].astype(float)
    h, w, _ = region.shape
    mask = np.ones((h, w), dtype=bool)
    # fill iteratively from edges
    inner = np.zeros((h, w), dtype=bool)
    inner[3:-3, 3:-3] = True
    work = region.copy()
    known = ~inner
    for _ in range(max(h, w)):
        if known.all():
            break
        new = work.copy()
        newknown = known.copy()
        for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
            shifted_known = np.roll(known, (dy,dx), (0,1))
            shifted_val = np.roll(work, (dy,dx), (0,1))
            upd = ~known & shifted_known
            new[upd] = shifted_val[upd]
            newknown |= upd
        work, known = new, newknown
    out[y1:y2+1, x1:x2+1] = work
    return out, (x1, y1, x2, y2)

def render_text(img, box, text, size, fill='#ffffff', stroke='#2299cc', stroke_w=3):
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, size)
    x1,y1,x2,y2 = box
    cx, cy = (x1+x2)//2, (y1+y2)//2
    draw.text((cx, cy), text, font=font, fill=fill, anchor='mm',
              stroke_width=stroke_w, stroke_fill=stroke)
    return img

if __name__ == '__main__':
    src = sys.argv[1]
    arr = np.array(Image.open(src).convert('RGB'))
    boxes = detect_text_boxes(arr)
    print(f'{len(boxes)} text regions detected')
    for b in sorted(boxes, key=lambda b:(b[1],b[0])):
        print(f'  box x{b[0]}-{b[2]} y{b[1]}-{b[3]} count={b[4]}')