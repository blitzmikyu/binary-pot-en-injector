#!/usr/bin/env python3
"""Typeset the fifteen full-screen March date cards."""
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

from typeset_pass2 import DEFAULT_FONT, save_job, font, fit_font
from typeset_job import dilate_mask

ROOT=os.path.dirname(os.path.abspath(__file__))
DAYS={17:'Monday',18:'Tuesday',19:'Wednesday',20:'Thursday',21:'Friday',22:'Saturday',23:'Sunday',24:'Monday',25:'Tuesday',26:'Wednesday',27:'Thursday',28:'Friday',29:'Saturday',30:'Sunday',31:'Monday'}

def clean_base():
    stack=[]
    for day in DAYS:
        p=os.path.join(ROOT,'gfx-orig','arc1',f'03{day:02d}.jpg')
        stack.append(np.array(Image.open(p).convert('RGB')))
    a=np.stack(stack)
    # Background is very light and the date ink is colored/dark.  A high
    # percentile removes the differing date glyphs while retaining the shared wash.
    base=np.percentile(a,92,axis=0).astype(np.uint8)
    return Image.fromarray(base)

def remove_logo(im):
    arr=np.array(im)
    x1,y1,x2,y2=510,420,795,595
    crop=arr[y1:y2,x1:x2]
    hsv=cv2.cvtColor(crop,cv2.COLOR_RGB2HSV)
    h,s,v=cv2.split(hsv)
    # Saturated blue/red/yellow logo ink and dark outlines.  White borders are
    # captured by dilation; the pale background remains untouched.
    mask=((s>55)&(v<250)|(v<135)).astype(np.uint8)*255
    # Restrict to the connected central logo zone so foliage texture at the edges survives.
    zone=np.zeros_like(mask);zone[15:150,20:270]=255;mask&=zone
    mask=cv2.dilate(mask,np.ones((5,5),np.uint8),iterations=1)
    out=cv2.inpaint(crop,mask,4,cv2.INPAINT_TELEA)
    arr[y1:y2,x1:x2]=out
    return Image.fromarray(arr)

def draw_logo(im):
    d=ImageDraw.Draw(im)
    f=font(DEFAULT_FONT,23)
    x,y=675,520
    d.text((x+2,y+2),'Binary Pot',font=f,fill='#1a2a4a',anchor='mm',stroke_width=2,stroke_fill='#1a2a4a')
    d.text((x,y),'Binary Pot',font=f,fill='#ffffff',anchor='mm',stroke_width=2,stroke_fill='#1a9bc8')
    return im

def soft_cover(arr, box, center_col, edge_col, feather=24):
    """Feathered pale-wash replacement plate used only over former ink areas."""
    x1,y1,x2,y2=box
    h,w=y2-y1,x2-x1
    yy,xx=np.mgrid[0:h,0:w]
    # normalized distance from center, elliptical feather
    nx=(xx-w/2)/(w/2);ny=(yy-h/2)/(h/2)
    dist=np.sqrt(nx*nx+ny*ny)
    alpha=np.clip((1.25-dist)/(feather/100.0),0,1)
    alpha=np.clip(alpha,0,1)[:,:,None]
    t=np.clip(dist,0,1)[:,:,None]
    c1=np.array(center_col,float);c2=np.array(edge_col,float)
    plate=c1*(1-t)+c2*t
    # very subtle paper grain prevents a perfectly digital flat rectangle
    plate=plate+(np.sin(xx*0.31+yy*0.17)+np.sin(xx*0.07-yy*0.23))[:,:,None]*0.7
    reg=arr[y1:y2,x1:x2].astype(float)
    arr[y1:y2,x1:x2]=np.clip(reg*(1-alpha)+plate*alpha,0,255).astype(np.uint8)

def render(base,day):
    arr=np.array(base).copy()
    # Broad feathered washes guarantee that no differing Japanese date glyphs
    # or the shared Japanese logotype can survive; the source backdrop is
    # already an extremely faint white/yellow wash in these areas.
    soft_cover(arr,(90,225,710,350),(239,240,207),(250,250,236),22)
    soft_cover(arr,(500,410,800,600),(232,235,218),(255,255,255),20)
    im=Image.fromarray(arr);d=ImageDraw.Draw(im)
    # localized corner wordmark
    lf=font(DEFAULT_FONT,22)
    d.text((677,522),'Binary Pot',font=lf,fill='#1a2a4a',anchor='mm',stroke_width=2,stroke_fill='#1a2a4a')
    d.text((675,520),'Binary Pot',font=lf,fill='#ffffff',anchor='mm',stroke_width=2,stroke_fill='#1a9bc8')
    text=f'{DAYS[day]}, March {day}'
    box=[95,245,705,335]
    f,sz=fit_font(d,text,box,46,stroke_w=3,spacing=2,font_path=DEFAULT_FONT,pad_x=10,pad_y=0,min_size=24)
    x,y=400,292
    d.text((x+3,y+3),text,font=f,fill='#1a2a4a',anchor='mm',stroke_width=3,stroke_fill='#1a2a4a')
    d.text((x,y),text,font=f,fill='#ffffff',anchor='mm',stroke_width=3,stroke_fill='#1a9bc8')
    return im,sz

def main():
    base0=clean_base()
    base0.save(os.path.join(ROOT,'inspect','date-clean-base.jpg'),quality=95)
    os.makedirs(os.path.join(ROOT,'gfx-work','arc1'),exist_ok=True)
    for day in DAYS:
        name=f'03{day:02d}';im,sz=render(base0,day)
        out=os.path.join(ROOT,'gfx-work','arc1',name+'.jpg');im.save(out,quality=95)
        save_job(os.path.join(ROOT,f'job-{name}.json'),{'mode':'date_card','source':f'gfx-orig/arc1/{name}.jpg','output':f'gfx-work/arc1/{name}.jpg','text':f'{DAYS[day]}, March {day}','box':[95,245,705,335],'size':sz,'logo':'rebuilt as English Binary Pot','notes':'Shared light background recovered with a 92nd-percentile stack, then former text/logo areas are covered with feathered pale washes; logotype replaced in English.'})
        print('wrote',out)
if __name__=='__main__':main()