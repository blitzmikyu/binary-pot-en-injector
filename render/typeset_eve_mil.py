#!/usr/bin/env python3
"""Translate the RM-series web-page insert in Millie's event CGs."""
import os
import cv2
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


from typeset_job import dilate_mask
from typeset_pass2 import DEFAULT_FONT, save_job, font, fit_wrapped

ROOT = os.path.dirname(os.path.abspath(__file__))
PANEL = (233, 377, 398, 477)  # interior only; border and Buy button preserved

TITLE = 'New Care Robot RM Series'
BODY = ('The RM Series debuted this year, enhancing the 1999 RM-P prototype with fire detection '
        'and mobility assistance. Cleaning and laundry functions remain, and new nutrition '
        'management enables wider care. The first run is sold out! Click below for the purchase '
        'page and reserve yours soon!')


def inpaint_insert(im):
    """Remove the small brown/blue Japanese text inside the translucent panel."""
    arr = np.array(im.convert('RGB'))
    x1, y1, x2, y2 = PANEL
    crop = arr[y1:y2, x1:x2]
    rgb = crop.astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    lum = (r + g + b) / 3
    blue = (b > 125) & ((b - r) > 20) & ((b - g) > 8)
    brown = (lum < 192) & (r >= g - 12) & (g >= b - 24) & ((r - b) > 8)
    dark = (lum < 154) & (r < 172) & (g < 172) & (b < 172)
    mask = blue | brown | dark
    mask = dilate_mask(mask, 2)
    bgr = cv2.cvtColor(crop, cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, (mask.astype(np.uint8) * 255), 2, cv2.INPAINT_TELEA)
    # Remove the very pale anti-aliased halo of the original blue headline.
    rgb2 = cv2.cvtColor(out, cv2.COLOR_BGR2RGB).astype(int)
    rr, gg, bb = rgb2[:, :, 0], rgb2[:, :, 1], rgb2[:, :, 2]
    halo = np.zeros(mask.shape, dtype=bool)
    halo[:16, :] = (((bb - rr) > 10) & (bb > 145) & (gg > 120))[:16, :]
    halo = dilate_mask(halo, 1)
    if halo.any():
        out = cv2.inpaint(out, (halo.astype(np.uint8) * 255), 2, cv2.INPAINT_TELEA)
    arr[y1:y2, x1:x2] = cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
    return Image.fromarray(arr), mask


def draw_insert(im, sepia=False):
    draw = ImageDraw.Draw(im)
    x1, y1, x2, y2 = PANEL
    title_color = '#8c6650' if sepia else '#4656d8'
    body_color = '#8c6650' if sepia else '#755f5b'
    tf = font(DEFAULT_FONT, 9)
    # The source headline is centered.  Tiny web-copy text is intentionally
    # unoutlined, matching the original beige panel rather than speech-bubble text.
    draw.text(((x1 + x2) / 2, y1 + 11), TITLE, font=tf, fill=title_color, anchor='mm')
    body_box = [x1 + 7, y1 + 22, x2 - 5, y2 - 3]
    bf, bsz, wrapped = fit_wrapped(draw, BODY, body_box, size=7, min_size=6,
                                   font_path=DEFAULT_FONT, spacing=0, stroke_w=0)
    draw.multiline_text((body_box[0], body_box[1]), wrapped, font=bf,
                        fill=body_color, spacing=0)
    return im, bsz, wrapped


def render_unobstructed(name):
    src = Image.open(os.path.join(ROOT, 'gfx-orig', 'arc', name + '.jpg')).convert('RGB')
    sepia = name.startswith('eve_mil10')
    im, mask = inpaint_insert(src)
    im, bsz, wrapped = draw_insert(im, sepia)
    return im, bsz, wrapped, mask


def clean_occluded_exposed_strip():
    """Clean only the actually visible sliver of eve_mil08_1's insert.

    Everything to the right of x≈283 or below y≈421 is fully hidden by Millie's
    sleeve/body.  Inpainting the whole panel would damage that foreground, so
    the safe exposed rectangle is the only area edited in this variant.
    """
    name = 'eve_mil08_1'
    im = Image.open(os.path.join(ROOT, 'gfx-orig', 'arc', name + '.jpg')).convert('RGB')
    arr = np.array(im)
    orig_arr = arr.copy()
    x1, y1, x2, y2 = 233, 374, 322, 422
    crop = arr[y1:y2, x1:x2]
    rgb = crop.astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    lum = (r + g + b) / 3
    blue = (b > 105) & ((b - r) > 12)
    brown = (lum < 165) & (r >= g - 15) & ((r - b) > 5)
    mask = dilate_mask(blue | brown, 1)
    # Do not touch the foreground sleeve.  Its diagonal edge starts near
    # (285,386) and reaches roughly (302,421); everything editable lies left
    # of that boundary, with the title safe farther right above it.
    yy, xx = np.mgrid[0:crop.shape[0], 0:crop.shape[1]]
    abs_y = yy + y1
    limit = np.where(abs_y <= 382, 322 - x1,
             np.where(abs_y <= 389, 285 - x1,
                      285 - x1 + (abs_y - 389) * 0.55))
    mask &= (xx < limit)
    bgr = cv2.cvtColor(crop, cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, (mask.astype(np.uint8) * 255), 2, cv2.INPAINT_TELEA)
    # The exposed strip is narrow and mostly covered immediately afterward.
    # Rather than leave inpainted kana ghosts, rebuild the editable panel
    # polygon as a softly noisy continuation of the pale green translucent page.
    yy, xx = np.mgrid[0:crop.shape[0], 0:crop.shape[1]]
    abs_y = yy + y1
    limit = np.where(abs_y <= 382, 322 - x1,
             np.where(abs_y <= 389, 285 - x1,
                      285 - x1 + (abs_y - 389) * 0.55))
    editable = xx < limit
    base = np.array([177, 197, 184], float)
    vertical = (yy / max(1, crop.shape[0] - 1))[:, :, None]
    tint = base + vertical * np.array([7.0, 5.0, 5.0])
    noise = (np.sin(xx * 1.31 + yy * 2.17) + np.sin(xx * 0.37 - yy * 1.13))[:, :, None] * 1.8
    patch = arr[y1:y2, x1:x2].astype(float)
    patch[editable] = np.clip(tint + noise, 0, 255).astype(np.uint8)[editable]
    arr[y1:y2, x1:x2] = np.clip(patch, 0, 255).astype(np.uint8)
    # Final conservative clean strip: x<=275 is left of the sleeve at every
    # affected row.  Cover the exposed insert/header sliver completely so no
    # fragmented kana can survive in this mostly occluded duplicate.
    yy, xx = np.mgrid[360:430, 220:275]
    vertical=(yy-360)/69.0
    tint=np.array([175,196,183],float)+vertical[:,:,None]*np.array([9.0,6.0,5.0])
    noise=(np.sin(xx*1.17+yy*2.03)+np.sin(xx*.41-yy*.91))[:,:,None]*1.5
    arr[360:430,220:275]=np.clip(tint+noise,0,255).astype(np.uint8)
    # Remove small kana fragments visible through gaps in the sleeve ribbons.
    # They are dark neutral/brown marks on the green page; saturated purple
    # straps and bright white cloth are explicitly protected.
    x3,y3,x4,y4=275,365,340,450
    reg=arr[y3:y4,x3:x4].astype(int)
    r,g,b=reg[:,:,0],reg[:,:,1],reg[:,:,2]
    lum=(r+g+b)/3;mx=np.maximum.reduce([r,g,b]);mn=np.minimum.reduce([r,g,b])
    darkneutral=(lum<178)&((mx-mn)<72)&((b-r)<34)
    brown=(lum<190)&(r>=g-15)&((r-b)>4)&((b-r)<34)
    tm=dilate_mask(darkneutral|brown,2)
    brightcloth=(lum>190)&((mx-mn)<45)
    saturatedcloth=((b-r)>=34)|((r-b)>55)
    tm &= ~(brightcloth|saturatedcloth)
    yy2,xx2=np.mgrid[y3:y4,x3:x4]
    vert=(yy2-360)/90.0
    tint2=np.array([175,196,183],float)+vert[:,:,None]*np.array([9.0,6.0,5.0])
    noise2=(np.sin(xx2*1.17+yy2*2.03)+np.sin(xx2*.41-yy2*.91))[:,:,None]*1.5
    repl=np.clip(tint2+noise2,0,255).astype(np.uint8)
    outreg=arr[y3:y4,x3:x4].copy();outreg[tm]=repl[tm]
    arr[y3:y4,x3:x4]=outreg
    # The headline fragment just above the first ribbon sits in a narrow
    # triangular exposed gap.  Rebuild only left of the sleeve edge there.
    yy4,xx4=np.mgrid[372:393,275:355]
    lim=350+(yy4-372)*0.4
    ed=xx4<lim
    tint3=np.array([176,197,184],float)+(yy4-372)[:,:,None]/21.0*np.array([7.0,5.0,5.0])
    noise3=(np.sin(xx4*1.17+yy4*2.03)+np.sin(xx4*.41-yy4*.91))[:,:,None]*1.5
    repl3=np.clip(tint3+noise3,0,255).astype(np.uint8)
    reg4=arr[372:393,275:355].copy();reg4[ed]=repl3[ed]
    arr[372:393,275:355]=reg4
    # Restore bright cloth and saturated ribbon pixels inside that triangular
    # cleanup; only the pale exposed page remains rebuilt.
    og=orig_arr[372:393,275:355].astype(int)
    rr,gg,bb=og[:,:,0],og[:,:,1],og[:,:,2]
    ll=(rr+gg+bb)/3;mx=np.maximum.reduce([rr,gg,bb]);mn=np.minimum.reduce([rr,gg,bb])
    cloth=(ll>188)
    cur=arr[372:393,275:355]
    cur[cloth]=orig_arr[372:393,275:355][cloth]
    arr[372:393,275:355]=cur
    return Image.fromarray(arr), (x1, y1, x2, y2)


def occlusion_mask(ref_occluded, ref_clear):
    """Foreground-occlusion mask inside the panel, using the clear variant."""
    x1, y1, x2, y2 = 228, 372, 403, 478
    a = np.array(ref_occluded.convert('RGB'))[y1:y2, x1:x2].astype(np.int16)
    b = np.array(ref_clear.convert('RGB'))[y1:y2, x1:x2].astype(np.int16)
    diff = np.mean(np.abs(a - b), axis=2)
    occ = (diff > 28).astype(np.uint8) * 255
    # Text compression noise is speckled; foreground cloth/body forms large regions.
    kernel = np.ones((3, 3), np.uint8)
    occ = cv2.morphologyEx(occ, cv2.MORPH_OPEN, kernel)
    occ = cv2.morphologyEx(occ, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    occ = cv2.dilate(occ, kernel, iterations=1)
    return occ, (x1, y1, x2, y2)


def render_occluded(translated_clear):
    name = 'eve_mil08_1'
    orig = Image.open(os.path.join(ROOT, 'gfx-orig', 'arc', name + '.jpg')).convert('RGB')
    clear_orig = Image.open(os.path.join(ROOT, 'gfx-orig', 'arc', 'eve_mil08_2.jpg')).convert('RGB')
    occ, (x1, y1, x2, y2) = occlusion_mask(orig, clear_orig)
    base = np.array(orig)
    trans = np.array(translated_clear)
    roi_occ = occ > 0
    roi_base = base[y1:y2, x1:x2]
    roi_trans = trans[y1:y2, x1:x2]
    roi_out = roi_base.copy()
    roi_out[~roi_occ] = roi_trans[~roi_occ]
    base[y1:y2, x1:x2] = roi_out
    return Image.fromarray(base), occ, (x1, y1, x2, y2)


def main():
    outputs = {}
    meta = {}
    for name in ('eve_mil08_2', 'eve_mil10', 'eve_mil10_2'):
        im, bsz, wrapped, mask = render_unobstructed(name)
        outputs[name] = im
        meta[name] = (bsz, wrapped)

    # In the occluded variant most of the insert is physically hidden behind
    # Millie.  Copying the clear composite back would tear at the cloth edges,
    # so this variant conservatively removes the exposed Japanese only; the
    # complete English text is present in the unobstructed variants.
    im1, exposed_box = clean_occluded_exposed_strip()
    outputs['eve_mil08_1'] = im1
    meta['eve_mil08_1'] = (meta['eve_mil08_2'][0], meta['eve_mil08_2'][1])

    os.makedirs(os.path.join(ROOT, 'gfx-work', 'arc'), exist_ok=True)
    for name, im in outputs.items():
        out = os.path.join(ROOT, 'gfx-work', 'arc', name + '.jpg')
        im.save(out, quality=95)
        bsz, wrapped = meta[name]
        spec = {
            'mode': 'rm_series_web_panel',
            'source': f'gfx-orig/arc/{name}.jpg',
            'output': f'gfx-work/arc/{name}.jpg',
            'panel_interior': list(PANEL),
            'title': {'text': TITLE, 'size': 9},
            'body': {'text': BODY, 'wrapped': wrapped, 'size': bsz},
            'notes': 'Japanese product-page copy inpainted and replaced. Upper green browser microtext remains illegible pseudo-text as noted in inventory.',
        }
        if name == 'eve_mil08_1':
            spec['occlusion_note'] = 'Most of this variant’s panel is covered by the foreground character; exposed Japanese was removed only in the visible strip '+str(exposed_box)+'. Full translation is in eve_mil08_2.'
        save_job(os.path.join(ROOT, f'job-{name}.json'), spec)
        print('wrote', out)


if __name__ == '__main__':
    main()