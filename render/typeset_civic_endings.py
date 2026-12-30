#!/usr/bin/env python3
"""Typeset the civic-building banner/signage in bg101 and ed_7 variants."""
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
from typeset_eve_sat03 import render as render_products

ROOT=os.path.dirname(os.path.abspath(__file__))

def draw_perspective_banner(im, poly, text, fontsize=9):
    """Rebuild a small brown banner, preserving green foliage occlusion."""
    arr=np.array(im.convert('RGB')).copy()
    # Create a replacement plate large enough for the shallow perspective.
    x1=min(p[0] for p in poly)-3;y1=min(p[1] for p in poly)-3
    x2=max(p[0] for p in poly)+3;y2=max(p[1] for p in poly)+3
    w,h=x2-x1,y2-y1
    plate=Image.new('RGBA',(w,h),(0,0,0,0))
    pd=ImageDraw.Draw(plate)
    local=[(x-x1,y-y1) for x,y in poly]
    pd.polygon(local,fill=(83,70,61,245),outline=(218,211,190,255))
    # Slight inner panel line.
    inset=[(x+3,y+3) for x,y in local]
    pd.line(inset+[inset[0]],fill=(151,135,112,255),width=1)
    f=font(DEFAULT_FONT,fontsize)
    # Rotate the plate/text together by a small negative angle matching the sign.
    cx=(w)/2;cy=(h)/2+1
    pd.text((cx+1,cy+1),text,font=f,fill=(60,48,40,255),anchor='mm')
    pd.text((cx,cy),text,font=f,fill=(239,232,195,255),anchor='mm')
    angle=-4 if text!='TAX MONTH' else 0
    plate=plate.rotate(angle,resample=Image.Resampling.BICUBIC,center=(cx,cy))
    # Composite only onto sign-colored pixels; vegetation remains in front.
    overlay=Image.new('RGBA',im.size,(0,0,0,0));overlay.paste(plate,(x1,y1),plate)
    ov=np.array(overlay)
    orig=arr.astype(int)
    # sign pixels are brown/gray/pale lettering; strong green is foliage.
    strong_green=(orig[:,:,1]>orig[:,:,0]*1.15)&(orig[:,:,1]>orig[:,:,2]*1.05)&(orig[:,:,1]>80)
    alpha=ov[:,:,3:4].astype(float)/255.0
    alpha[strong_green]=0
    out=arr.astype(float)*(1-alpha)+ov[:,:,:3].astype(float)*alpha
    return Image.fromarray(np.clip(out,0,255).astype(np.uint8))

def lumie_vertical(im):
    draw=ImageDraw.Draw(im,'RGBA')
    # Right-edge hanging sign.  Blue panel is partly off-canvas in the source.
    draw.rectangle((765,62,799,176),fill=(37,70,160,245),outline=(210,220,240,255),width=1)
    f=font(DEFAULT_FONT,11)
    for i,ch in enumerate('LUMIE'):
        draw.text((783,78+i*18),ch,font=f,fill='#ffffff',anchor='mm')
    return im

def render_bg101():
    im=Image.open(os.path.join(ROOT,'gfx-orig','arc','bg_101.jpg')).convert('RGB')
    im=lumie_vertical(im)
    return draw_perspective_banner(im,[(48,232),(199,223),(203,250),(52,259)],'TAX ENFORCEMENT MONTH',8)

def render_ed7(path):
    im=Image.open(path).convert('RGB')
    # Camera crop in the ending sequence cuts the left side of the same banner.
    return draw_perspective_banner(im,[(0,205),(151,198),(158,226),(0,237)],'TAX MONTH',9)

def main():
    im=render_bg101();out=os.path.join(ROOT,'gfx-work','arc','bg_101.jpg');os.makedirs(os.path.dirname(out),exist_ok=True);im.save(out,quality=95)
    save_job(os.path.join(ROOT,'job-bg_101.json'),{'mode':'civic_signage','source':'gfx-orig/arc/bg_101.jpg','output':'gfx-work/arc/bg_101.jpg','regions':[{'text':'TAX ENFORCEMENT MONTH','box':[48,223,203,259]},{'text':'LUMIE','box':[765,62,799,176],'vertical':True}],'notes':'Other small storefront lettering was illegible/pseudo-text and intentionally left. Foliage occlusion preserved.'})
    print('wrote',out)
    os.makedirs(os.path.join(ROOT,'gfx-work','arc9'),exist_ok=True)
    for n in (1,2,3):
        name=f'ed_7_{n}';im=render_ed7(os.path.join(ROOT,'gfx-orig','arc9',name+'.jpg'))
        out=os.path.join(ROOT,'gfx-work','arc9',name+'.jpg');im.save(out,quality=95)
        save_job(os.path.join(ROOT,f'job-{name}.json'),{'mode':'civic_signage','source':f'gfx-orig/arc9/{name}.jpg','output':f'gfx-work/arc9/{name}.jpg','regions':[{'text':'TAX MONTH','box':[0,198,158,237]}],'notes':'Source banner is cropped at the left edge; concise translation fitted to visible sign. English credit overlay is original.'})
        print('wrote',out)
    # ed_sat1 uses the same product-label art as eve_sat03.
    im=Image.open(os.path.join(ROOT,'gfx-orig','arc9','ed_sat1.jpg')).convert('RGB')
    im=render_products(im);out=os.path.join(ROOT,'gfx-work','arc9','ed_sat1.jpg');im.save(out,quality=95)
    save_job(os.path.join(ROOT,'job-ed_sat1.json'),{'mode':'product_label_overlay','source':'gfx-orig/arc9/ed_sat1.jpg','output':'gfx-work/arc9/ed_sat1.jpg','regions':[{'text':'Cauliflower','box':[551,471,633,509]},{'text':'Blueberry\nJam','box':[394,532,468,569]}],'notes':'Same product-label treatment as eve_sat03; package microcopy is illegible in source.'})
    print('wrote',out)
if __name__=='__main__':main()