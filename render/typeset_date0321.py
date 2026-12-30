#!/usr/bin/env python3
"""Translate the holiday caption on the March 21 date wheel."""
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

from typeset_pass2 import DEFAULT_FONT, save_job, font
from typeset_job import dilate_mask
ROOT=os.path.dirname(os.path.abspath(__file__))
def main():
 im=Image.open(os.path.join(ROOT,'gfx-orig','arc1','date_0321.jpg')).convert('RGB')
 arr=np.array(im)
 # Color plane is the left half; right half is the alpha strip and must not be touched.
 x1,y1,x2,y2=116,68,176,96
 crop=arr[y1:y2,x1:x2]
 r,g,b=crop[:,:,0],crop[:,:,1],crop[:,:,2]
 mask=((r>150)&(r>g*1.25)&(r>b*1.15))|((r>170)&(g<150))
 mask=dilate_mask(mask,2)
 out=cv2.inpaint(crop,(mask.astype(np.uint8)*255),2,cv2.INPAINT_TELEA)
 arr[y1:y2,x1:x2]=out
 im=Image.fromarray(arr);d=ImageDraw.Draw(im,'RGBA')
 # Rebuild the cramped caption ribbon rather than risk red/white stencil ghosts.
 d.rounded_rectangle((112,59,192,117),radius=4,fill=(48,137,190,242),outline=(198,235,250,210),width=1)
 f=font(DEFAULT_FONT,7)
 d.text((153,80),'Equinox Day',font=f,fill='#5c1530',anchor='mm',stroke_width=1,stroke_fill='#5c1530')
 d.text((152,79),'Equinox Day',font=f,fill='#ff6076',anchor='mm',stroke_width=1,stroke_fill='#ffffff')
 ff=font(DEFAULT_FONT,11)
 d.text((153,102),'FRI',font=ff,fill='#1a2a4a',anchor='mm',stroke_width=1,stroke_fill='#1a2a4a')
 d.text((152,101),'FRI',font=ff,fill='#ffffff',anchor='mm',stroke_width=1,stroke_fill='#1a9bc8')
 outp=os.path.join(ROOT,'gfx-work','arc1','date_0321.jpg');os.makedirs(os.path.dirname(outp),exist_ok=True);im.save(outp,quality=95)
 save_job(os.path.join(ROOT,'job-date_0321.json'),{'mode':'date_holiday_caption','source':'gfx-orig/arc1/date_0321.jpg','output':'gfx-work/arc1/date_0321.jpg','text':'Equinox Day','box':[116,68,176,96],'notes':'NScripter alpha strip in right half preserved byte-for-byte except JPEG recompression; caption shortened to fit the wheel.'})
 print('wrote',outp)
if __name__=='__main__':main()