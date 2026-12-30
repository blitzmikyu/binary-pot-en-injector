#!/usr/bin/env python3
"""Replace Japanese title logos and omake episode list with English UI art."""
import os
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

ROOT=os.path.dirname(os.path.abspath(__file__))
EPISODES=[
 'Mission: Innerspace',
 'Raising a Daughter, Get You!',
 'Near-Future Overlord Chronicles',
 'Platonic but Lovey-Dovey in Uniform',
 'The Last Emperor']

def stroke_text(d,pos,text,fnt,anchor='mm',fill='#ffffff',stroke='#1a9bc8',sw=3):
 x,y=pos
 d.text((x+3,y+3),text,font=fnt,fill='#13264c',anchor=anchor,stroke_width=sw,stroke_fill='#13264c')
 d.text((x,y),text,font=fnt,fill=fill,anchor=anchor,stroke_width=sw,stroke_fill=stroke)

def logo_plate(im,box,large=True):
 d=ImageDraw.Draw(im,'RGBA')
 x1,y1,x2,y2=box
 # Intentional pale-blue title plaque.  The original logotype is dense,
 # outlined, and overlaps different background/character layers, so a clean
 # branded replacement is safer than destructive large-area inpainting.
 d.rounded_rectangle(box,radius=20,fill=(225,240,249,248),outline=(255,255,255,255),width=3)
 d.rounded_rectangle((x1+7,y1+7,x2-7,y2-7),radius=15,outline=(47,150,210,210),width=2)
 cx=(x1+x2)//2
 if large:
  f=font(DEFAULT_FONT,48)
  stroke_text(d,(cx,y1+82),'BINARY POT',f,sw=4)
  ft=font(DEFAULT_FONT,10)
  d.text((cx,y2-31),'Set forth and walk about in the "WORLD"',font=ft,fill='#ffffff',anchor='mm',stroke_width=1,stroke_fill='#13264c')
  d.text((cx,y2-15),'through its length and breadth, for to you I will give it.',font=ft,fill='#ffffff',anchor='mm',stroke_width=1,stroke_fill='#13264c')
 else:
  f=font(DEFAULT_FONT,39)
  stroke_text(d,(cx,y1+52),'BINARY POT',f,sw=4)
 return im

def render_main(path):
 im=Image.open(path).convert('RGB')
 return logo_plate(im,(8,8,422,244),True)

def render_omake(path):
 im=Image.open(path).convert('RGB')
 im=logo_plate(im,(220,235,590,420),False)
 d=ImageDraw.Draw(im,'RGBA')
 # Replace the five-row Japanese omake index with a translucent localized panel.
 box=(132,428,724,591)
 d.rounded_rectangle(box,radius=13,fill=(24,64,128,252),outline=(255,255,255,238),width=2)
 labf=font(DEFAULT_FONT,18);tf=font(DEFAULT_FONT,17)
 ys=[446,474,502,530,558]
 for i,(ep,y) in enumerate(zip(EPISODES,ys),1):
  d.text((150,y),f'Bonus {i}',font=labf,fill='#ffffff',anchor='lm',stroke_width=2,stroke_fill='#13264c')
  d.text((285,y),ep,font=tf,fill='#ffffff',anchor='lm',stroke_width=2,stroke_fill='#13264c')
 return im

def main():
 os.makedirs(os.path.join(ROOT,'gfx-work','arc1'),exist_ok=True)
 for a in range(1,5):
  for b in (1,2):
   name=f'title_{a}_{b}';im=render_main(os.path.join(ROOT,'gfx-orig','arc1',name+'.jpg'))
   out=os.path.join(ROOT,'gfx-work','arc1',name+'.jpg');im.save(out,quality=95)
   save_job(os.path.join(ROOT,f'job-{name}.json'),{'mode':'title_logo_plate','source':f'gfx-orig/arc1/{name}.jpg','output':f'gfx-work/arc1/{name}.jpg','text':'BINARY POT','box':[8,8,422,244],'notes':'Dense Japanese logotype replaced with a deliberate localized title plaque; original menu and August mark were already English.'})
   print('wrote',out)
 for n in (1,2):
  name=f'title_omake{n}';im=render_omake(os.path.join(ROOT,'gfx-orig','arc1',name+'.jpg'))
  out=os.path.join(ROOT,'gfx-work','arc1',name+'.jpg');im.save(out,quality=95)
  save_job(os.path.join(ROOT,f'job-{name}.json'),{'mode':'omake_title_and_episode_index','source':f'gfx-orig/arc1/{name}.jpg','output':f'gfx-work/arc1/{name}.jpg','text':'BINARY POT','episodes':EPISODES,'notes':'Episode titles translated literally/naturally; no established English script renderings were found in the translation workspace.'})
  print('wrote',out)
if __name__=='__main__':main()