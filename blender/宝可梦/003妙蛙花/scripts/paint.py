"""Paint original parametric pattern atlases. No external image or official texture is sampled."""
from pathlib import Path
from PIL import Image, ImageDraw
import math
D=Path(__file__).resolve().parents[1]/'textures';D.mkdir(exist_ok=True)
S=512
for k in ['petal','leaf','bark','eye']:
 im=Image.new('RGB',(S,S));pix=im.load()
 for y in range(S):
  t=1-y/(S-1)
  for x in range(S):
   u=(x/(S-1)-.5)*2
   if k=='petal':
    w=.65*t+.12*(1-u*u); a=(201,57,81);b=(242,102,119)
   elif k=='leaf':
    w=.28+.32*t+.19*(1-abs(u))+.1*math.sin((abs(u)*.8 - t)*math.pi*15)*max(0,1-abs(u))
    a=(48,103,62);b=(107,165,77)
   elif k=='bark':
    w=.30+.27*t+.12*math.sin(u*9); a=(159,113,60);b=(220,175,91)
   else:
    w=t; a=(246,242,228);b=(255,253,242)
   pix[x,y]=tuple(int(a[i]+(b[i]-a[i])*w) for i in range(3))
 d=ImageDraw.Draw(im)
 if k=='petal':
  for ux,ty,sz,turn in [(.26,.72,.115,.6),(.66,.48,.080,.33),(.80,.80,.066,.82),(.39,.30,.055,.25)]:
   coords=[]
   for j,r in enumerate([.93,.82,1.08,.95,1.04,.83,.96]):
    a=j*math.tau/7+turn;coords.append(((ux+math.cos(a)*r*sz)*S,(1-ty+math.sin(a)*r*sz*.79)*S))
   d.polygon(coords,fill=(255,220,219))
 elif k=='leaf':
  d.polygon([(S*.475,S*.97),(S*.525,S*.97),(S*.507,S*.42),(S*.50,S*.11),(S*.489,S*.44)],fill=(58,106,61))
  for s in [-1,1]:
   for j in range(5):
    yy=(.81-.135*j)*S;d.polygon([(S*.50,yy),(S*(.5+s*.36),yy-.12*S),(S*.50,yy-.012*S)],fill=(57,111,61))
 elif k=='bark':
  for t in [.20,.46,.72,.95]:
   pts=[(j*S/28,(1-t + (j%2)*.070)*S) for j in range(29)];d.line(pts,fill=(141,99,56),width=6)
 elif k=='eye':
  # graphic iris and pupil, leaf-like eyelid is separate physical geometry
  d.ellipse((.275*S,.05*S,.715*S,.91*S),fill=(89,42,49));d.ellipse((.29*S,.07*S,.70*S,.89*S),fill=(168,51,60));d.ellipse((.36*S,.14*S,.64*S,.69*S),fill=(103,38,49));d.ellipse((.378*S,.20*S,.464*S,.38*S),fill=(255,249,237))
 im.save(D/(k+'.png'),optimize=True)
