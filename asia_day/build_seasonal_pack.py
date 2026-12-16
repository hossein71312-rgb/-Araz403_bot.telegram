#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate a dated, seasonal WEBM sticker for every Jalali day in a range."""
import argparse, math, os, subprocess, zipfile
from datetime import timedelta
from pathlib import Path
import jdatetime
from PIL import Image, ImageDraw, ImageFont, features

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"asia_day"/"seasonal_pack"
W=H=512
FPS=12
FRAMES=24
DIGITS=str.maketrans("0123456789","۰۱۲۳۴۵۶۷۸۹")
DAYS=["دوشنبه","سه‌شنبه","چهارشنبه","پنجشنبه","جمعه","شنبه","یکشنبه"]
MONTHS=["فروردین","اردیبهشت","خرداد","تیر","مرداد","شهریور","مهر","آبان","آذر","دی","بهمن","اسفند"]
GMON=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
THEMES=[
 ((105,53,160),(197,121,205),(255,221,130),(255,183,210),"بهار"),
 ((72,43,157),(139,102,218),(255,221,95),(255,238,142),"تابستان"),
 ((82,35,107),(153,77,103),(255,190,100),(244,139,65),"پاییز"),
 ((49,39,121),(111,102,190),(210,235,255),(235,247,255),"زمستان")]
def fa(x): return str(x).translate(DIGITS)
def font(n):
 layout=ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
 for p in (ROOT/"font.ttf",Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
  if p.exists():
   try:return ImageFont.truetype(str(p),n,layout_engine=layout)
   except:pass
 return ImageFont.load_default()
def txt(d,s,xy,n,color):
 kw=dict(font=font(n),fill=color,anchor="mm")
 if features.check("raqm"): d.text(xy,str(s),direction="rtl",language="fa",**kw)
 else:d.text(xy,str(s),**kw)
def frame(g,i):
 j=jdatetime.date.fromgregorian(date=g); idx=(j.month-1)//3
 top,bottom,accent,particle,label=THEMES[idx]; t=i/FPS; pulse=(math.sin(t*math.tau/2)+1)/2
 im=Image.new("RGBA",(512,512)); grad=Image.new("RGBA",(512,512)); px=grad.load()
 for y in range(512):
  q=y/511;c=tuple(round(top[k]*(1-q)+bottom[k]*q) for k in range(3))+(255,)
  for x in range(512):px[x,y]=c
 mask=Image.new("L",(512,512));ImageDraw.Draw(mask).rounded_rectangle((8,8,504,504),radius=78,fill=255)
 im.alpha_composite(Image.composite(grad,Image.new("RGBA",(512,512)),mask));d=ImageDraw.Draw(im)
 d.rounded_rectangle((18,18,494,494),radius=68,outline=accent+(int(175+70*pulse),),width=5)
 d.rounded_rectangle((29,29,483,483),radius=57,outline=(255,255,255,145),width=2)
 txt(d,"موبایل آسیا",(256,66),28,(255,255,255,255));txt(d,"ASIA • ۱۳۸۹",(256,101),17,accent+(255,))
 d.line((115,126,397,126),fill=accent+(190,),width=2);txt(d,label,(256,157),26,(255,255,255,255))
 d.rounded_rectangle((68,188,444,379),radius=34,fill=(255,250,242,248),outline=accent+(255,),width=4)
 txt(d,DAYS[g.weekday()],(256,222),27,top+(255,));txt(d,fa(j.day),(256,292),int(106+4*pulse),top+(255,))
 txt(d,MONTHS[j.month-1]+" "+fa(j.year),(256,354),28,top+(255,))
 d.rounded_rectangle((91,397,421,434),radius=17,fill=(44,24,79,220),outline=accent+(200,),width=1)
 txt(d,f"{g.day:02d} {GMON[g.month-1]} {g.year}",(256,415),18,(255,255,255,255))
 d.rounded_rectangle((112,447,400,480),radius=15,fill=(255,255,255,38),outline=(255,255,255,175),width=1)
 txt(d,"روز شمار اختصاصی موبایل آسیا",(256,464),17,(255,255,255,255))
 for k in range(10):
  x=34+(k*47)%444+math.sin(t*2.2+k)*8;y=(k*61+int(t*28))%490;c=particle+(225,)
  if idx==0:
   d.ellipse((x-5,y-3,x+5,y+3),fill=c);d.ellipse((x-3,y-5,x+3,y+5),fill=c)
  elif idx==1:
   d.ellipse((x-5,y-5,x+5,y+5),fill=c)
   for a in range(0,360,45):d.line((x,y,x+math.cos(math.radians(a))*9,y+math.sin(math.radians(a))*9),fill=c,width=2)
  elif idx==2:
   d.ellipse((x-8,y-4,x+8,y+4),fill=c);d.line((x-6,y+3,x+6,y-3),fill=accent+(255,),width=2)
  else:
   d.line((x-6,y,x+6,y),fill=c,width=2);d.line((x,y-6,x,y+6),fill=c,width=2)
 sx=256+math.cos(t*math.tau/2)*220;sy=256+math.sin(t*math.tau/2)*220
 d.ellipse((sx-3,sy-3,sx+3,sy+3),fill=(255,255,225,245))
 return im
def encode(g,path):
 cmd=["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgba","-s","512x512","-r",str(FPS),"-i","-","-an","-c:v","libvpx-vp9","-pix_fmt","yuva420p","-b:v","0","-crf","43","-deadline","good","-cpu-used","5","-auto-alt-ref","0","-t","2","-metadata:s:v:0","alpha_mode=1",str(path)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  for i in range(FRAMES):p.stdin.write(frame(g,i).tobytes())
  p.stdin.close();err=p.stderr.read().decode("utf-8","replace");code=p.wait()
 except: p.kill();raise
 if code:raise RuntimeError(err[-1500:])
 if path.stat().st_size>256*1024:raise RuntimeError(path.name+" exceeds Telegram's 256 KiB sticker limit")
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--start",default="1405-09-25");ap.add_argument("--end",default="1406-12-29");a=ap.parse_args()
 sy,sm,sd=map(int,a.start.split("-"));ey,em,ed=map(int,a.end.split("-"))
 cur=jdatetime.date(sy,sm,sd);end=jdatetime.date(ey,em,ed)
 if end<cur:raise SystemExit("End date must not precede start date")
 OUT.mkdir(parents=True,exist_ok=True);made=[]
 while cur<=end:
  g=cur.togregorian();folder=OUT/str(cur.year)/f"{cur.month:02d}";folder.mkdir(parents=True,exist_ok=True)
  path=folder/f"{cur.year}-{cur.month:02d}-{cur.day:02d}.webm";encode(g,path);made.append(path)
  print(f"Built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
  cur+=timedelta(days=1)
 archive=ROOT/"asia_day"/"mobile_asia_calendar_1405-1406.zip"
 with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in made:z.write(p,p.relative_to(ROOT/"asia_day"))
 print(f"Built {len(made)} stickers: {archive}")
if __name__=="__main__":main()
