from PIL import Image,ImageDraw,ImageFont
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')

src='gfx-orig/arc9/staffroll_2.jpg';outp='gfx-work/arc9/staffroll_2.jpg'
im=Image.open(src).convert('RGB')
d=ImageDraw.Draw(im)
# Credits are on a plain white scroll. Clear the Japanese credit block, preserving
# the game logo above and the AUGUST logo artwork below.
d.rectangle((0,1000,400,6245),fill=(255,255,255))
cyan=(32,154,216); shadow=(205,220,232)
reg=__font_path__('DejaVuSans.ttf')
bold=__font_path__('DejaVuSans-Bold.ttf')
def font(path,size):return ImageFont.truetype(path,size)
def fitfont(text,path,size,maxw):
 while size>7:
  f=font(path,size)
  if f.getbbox(text)[2]-f.getbbox(text)[0]<=maxw:return f,size
  size-=1
 return font(path,7),7
def center(text,y,size=14,boldfont=False,maxw=380,color=cyan):
 path=bold if boldfont else reg
 f,_=fitfont(text,path,size,maxw)
 bb=f.getbbox(text);w=bb[2]-bb[0];x=(400-w)//2-bb[0]
 # matching pale offset shadow of the original credit type
 d.text((x+2,y+2),text,font=f,fill=shadow)
 d.text((x,y),text,font=f,fill=color)
def pair(left,right,y,size=12,maxhalf=175):
 # right/left aligned credit columns, centered around x=200
 fl,_=fitfont(left,reg,size,maxhalf)
 fr,_=fitfont(right,bold,size,maxhalf)
 bb=fl.getbbox(left);w=bb[2]-bb[0];x=185-w-bb[0]
 d.text((x+2,y+2),left,font=fl,fill=shadow);d.text((x,y),left,font=fl,fill=cyan)
 x=215
 d.text((x+2,y+2),right,font=fr,fill=shadow);d.text((x,y),right,font=fr,fill=cyan)
def section(title,names,y,title_size=13,name_size=15,step=None,title_gap=35):
 center(title,y,title_size,False)
 yy=y+title_gap
 if isinstance(names,str):names=[names]
 if step is None:step=24 if len(names)>4 else 42
 for n in names:
  center(n,yy,name_size,True)
  yy+=step
# Main staff positions follow the original scroll timing.
section('Planning & Script','Taku Sakakibara',1270)
section('Original Art','Bekkankou',1515)
section('Character Design',['Bekkankou','AUGUST Staff'],1735,step=30,title_gap=40)
section('CG Supervision','Fujihisa Satomi',1980)
center('CG Coloring',2195,13,False)
cg=['Bekkankou','Hironii','Maruto!','Kuzunoha Kyouji','Mizunoe RYUJIN','Semi no Yuu','Kitou Kaki','Kazupon','Sea Chicken','Tsukinami Yuu','Yagami Kyou','Yoshihara Maito','Watase Kaoru','Mi','Aru Ajif','JB Yotsuya','Misumi Yuki','Gochi Masaharu']
y=2245
for n in cg:center(n,y,13,True);y+=24
section('Backgrounds','Usukeshi Ashari',2845)
section('Music','Yaritsu Ouga',3060)
center('Chibi Characters',3275,13,False);center('Mizunoe RYUJIN',3315,15,True)
section('Program','Naoki Takahashi',3485)
section('Script',['Taku Sakakibara','Usukeshi Ashari'],3705,step=30,title_gap=40)
section('System Design','rune',3940)
section('Scenario Assistance','Xu Jieliang',4160)
# Songs, using aligned label/value columns.
def song(title,y):
 center(title,y,12,False,maxw=390)
 labels=['Lyrics','Music','Vocals','Recording','Engineer','Assistant']
 vals=['ikuma*','Yaritsu Ouga','masa','Studio Crossroad','Inoue Yuuji','chiku']
 yy=y+28
 for a,b in zip(labels,vals):pair(a,b,yy,11);yy+=22
 return yy
center('Theme Song  "First Avenue"',4375,12,False,maxw=390)
y=4405
for a,b in [('Lyrics','ikuma*'),('Music','Yaritsu Ouga'),('Vocals','masa'),('Recording','Studio Crossroad'),('Engineer','Inoue Yuuji'),('Assistant','chiku')]:pair(a,b,y,11);y+=22
center('Insert Song  "Colors of Infinity"',4595,12,False,maxw=390)
y=4625
for a,b in [('Lyrics','ikuma*'),('Music','Yaritsu Ouga'),('Vocals','masa'),('Recording','Studio Crossroad'),('Engineer','Inoue Yuuji'),('Assistant','chiku')]:pair(a,b,y,11);y+=22
center('Voice Cast',4905,13,False)
cast=[
 ('Yuki Hanei','Kanon Torii'),('Natsuko Suwa','Yura Hinata'),('Satomi Kawanakajima','Hiyori Haruno'),
 ('Kasumi Yoshino / Miki','Reiko Kotori'),('Chitose Ozu / Carmine','Yoko Jouge'),('Millie','An Kasuga')]
y=4945
for a,b in cast:pair(a,b,y,11);y+=24
y+=8
for a,b in [('Recording','Bazooka Studio'),('Voice Production','Threecom Co., Ltd.'),('Editing','JB Yotsuya')]:pair(a,b,y,11);y+=24
section('Webmaster','Yomogi',5340)
section('Special Thanks','JB Yotsuya',5565)
section('Production Supervisor','rune',5915)
center('Production & Copyright',6205,13,False)
im.save(outp,quality=95)
print('wrote',outp)