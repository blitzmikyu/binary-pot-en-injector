#!/usr/bin/env python3
"""Typeset CG-gallery heroine headers and navigation buttons."""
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

ROOT=os.path.dirname(os.path.abspath(__file__))
HEROINES={
 'chi':('Chitose','Ozu'), 'kas':('Kasumi','Yoshino'), 'mil':('Millie',''),
 'nat':('Natsuko','Suwa'), 'sat':('Satomi','Kawanakajima'), 'yuk':('Yuki','Hanei')}

def pale_cover(arr,box):
 x1,y1,x2,y2=box;h,w=y2-y1,x2-x1
 yy,xx=np.mgrid[0:h,0:w]
 nx=(xx-w/2)/(w/2);ny=(yy-h/2)/(h/2);dist=np.sqrt(nx*nx+ny*ny)
 alpha=np.clip((1.20-dist)/0.20,0,1)[:,:,None]
 # faint blue-white diagonal wash matching the gallery header backdrop
 t=np.clip((xx+yy)/(w+h),0,1)[:,:,None]
 plate=np.array([239,244,248],float)*(1-t)+np.array([220,232,244],float)*t
 plate+=(np.sin(xx*.23+yy*.41)+np.sin(xx*.11-yy*.19))[:,:,None]*1.2
 reg=arr[y1:y2,x1:x2].astype(float)
 arr[y1:y2,x1:x2]=np.clip(reg*(1-alpha)+plate*alpha,0,255).astype(np.uint8)

def render(path,key):
    im=Image.open(path).convert('RGB')
    d=ImageDraw.Draw(im,'RGBA')
    # Rebuild the whole gallery header as an intentional translucent UI panel.
    # The original heroine logotype overlaps the CG-MODE caption/tagline, so
    # piecemeal inpainting cannot preserve all layers cleanly.
    panel=(8,8,430,166)
    d.rounded_rectangle(panel,radius=18,fill=(232,240,248,252),outline=(255,255,255,235),width=2)
    d.rounded_rectangle((14,14,424,160),radius=14,outline=(120,160,200,110),width=1)
    first,last=HEROINES[key]
    d.text((28,27),'CG MODE',font=font(DEFAULT_FONT,17),fill='#ffffff',stroke_width=2,stroke_fill='#1a2a4a')
    if last:
        parts=[(first,font(DEFAULT_FONT,29),66),(last,font(DEFAULT_FONT,25),105)]
    else:
        parts=[(first,font(DEFAULT_FONT,37),83)]
    for txt,fnt,y in parts:
        d.text((29,y+2),txt,font=fnt,fill='#1a2a4a',stroke_width=2,stroke_fill='#1a2a4a')
        d.text((27,y),txt,font=fnt,fill='#ffffff',stroke_width=2,stroke_fill='#1a9bc8')
    tag='Set forth and walk about in the "WORLD"'
    tag2='through its length and breadth, for to you I will give it.'
    ft=font(DEFAULT_FONT,10)
    d.text((28,137),tag,font=ft,fill='#ffffff',stroke_width=1,stroke_fill='#1a2a4a')
    d.text((28,151),tag2,font=ft,fill='#ffffff',stroke_width=1,stroke_fill='#1a2a4a')
    # Rebuild navigation circles once in English (source had English caption + Japanese action).
    for center,label in (((128,556),'BACK'),((238,556),'EXIT'),((348,556),'NEXT')):
        im=circular_button_patch(im,center,label,radius=36)
    return im

def main():
 os.makedirs(os.path.join(ROOT,'gfx-work','arc1'),exist_ok=True)
 for key in HEROINES:
  for n in (2,3):
   name=f'cg_{key}{n:02d}';im=render(os.path.join(ROOT,'gfx-orig','arc1',name+'.jpg'),key)
   out=os.path.join(ROOT,'gfx-work','arc1',name+'.jpg');im.save(out,quality=95)
   save_job(os.path.join(ROOT,f'job-{name}.json'),{'mode':'cg_gallery_header_nav','source':f'gfx-orig/arc1/{name}.jpg','output':f'gfx-work/arc1/{name}.jpg','heroine':' '.join(x for x in HEROINES[key] if x),'controls':['BACK','EXIT','NEXT'],'notes':'Japanese heroine logotype replaced by two-line natural-English-order name; bilingual circular nav labels unified into single English controls.'})
   print('wrote',out)
if __name__=='__main__':main()