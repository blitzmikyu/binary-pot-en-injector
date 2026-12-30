#!/usr/bin/env python3
"""Translate the product labels in Satomi's cooking event CG."""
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

ROOT=os.path.dirname(os.path.abspath(__file__))

def render(im):
    draw=ImageDraw.Draw(im,'RGBA')
    # Cauliflower bag: rebuild only the central red product-name band.
    # The small origin/ingredient microcopy below is illegible in the source.
    band=(551,471,633,509)
    draw.rounded_rectangle(band,radius=2,fill=(198,45,35,242))
    f=font(DEFAULT_FONT,8)
    draw.text((592,490),'Cauliflower',font=f,fill='#ffffff',anchor='mm',stroke_width=1,stroke_fill='#8c1712')
    # Blueberry jar: the original Japanese is printed over the white/berry label.
    # Use a clean white product ribbon in the same registration and split the words.
    ribbon=(394,532,468,569)
    draw.rounded_rectangle(ribbon,radius=3,fill=(244,247,252,238),outline=(80,105,190,220),width=1)
    f1=font(DEFAULT_FONT,8);f2=font(DEFAULT_FONT,9)
    for txt,fnt,y in (('Blueberry',f1,543),('Jam',f2,558)):
        draw.text((431,y+1),txt,font=fnt,fill='#101a50',anchor='mm')
        draw.text((431,y),txt,font=fnt,fill='#2447b8',anchor='mm')
    return im

def main():
    os.makedirs(os.path.join(ROOT,'gfx-work','arc'),exist_ok=True)
    for n in (1,2):
        name=f'eve_sat03_{n}'
        im=Image.open(os.path.join(ROOT,'gfx-orig','arc',name+'.jpg')).convert('RGB')
        im=render(im)
        out=os.path.join(ROOT,'gfx-work','arc',name+'.jpg')
        im.save(out,quality=95)
        save_job(os.path.join(ROOT,f'job-{name}.json'),{
            'mode':'product_label_overlay','source':f'gfx-orig/arc/{name}.jpg','output':f'gfx-work/arc/{name}.jpg',
            'regions':[{'box':[551,471,633,509],'text':'Cauliflower','size':8},{'box':[394,532,468,569],'text':'Blueberry\nJam','size':8}],
            'notes':'Small origin/ingredient microcopy is blurred in the source and intentionally not invented.'})
        print('wrote',out)
if __name__=='__main__':main()