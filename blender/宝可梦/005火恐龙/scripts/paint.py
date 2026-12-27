"""Paint newly authored UV channels. No official images are sampled."""
from pathlib import Path
from PIL import Image,ImageDraw
import math
D=Path(__file__).resolve().parents[1]/'textures'
def texture():
 im=Image.new('RGB',(512,512));px=im.load()
 for j in range(512):
  z=(1-(j+.5)/512)*1.12
  for i in range(512):
   th=abs(((i+.5)/512-.5)*2*math.pi)
   # Pear-shaped ventral marking, not an applied separate belly object.
   if z<.641:
    h=(z-.394)/.247
    ah=1.05*max(0,(1-h*h))**.42*(1.05-.23*h)
    if z<.270:ah=max(ah,1.08+2.35*max(0,(.27-z)/.13)**1.4)
   else:ah=0.
   v=min(1,max(0,(ah-th)*58+.5)) if ah else 0
   px[i,j]=tuple(round(a*(1-v)+b*v) for a,b in zip((197,60,47),(242,211,150)))
 im.save(D/'ventral.png',optimize=True)
 tail=Image.new('RGB',(256,192));tp=tail.load()
 for j in range(192):
  v=1-(j+.5)/192;half=.185*max(0,1-(v/.96)**2)**.7
  for i in range(256):
   d=abs((i+.5)/256-.5);f=min(1,max(0,(half-d)*240+.5)) if v<.96 else 0
   tp[i,j]=tuple(round(a*(1-f)+b*f) for a,b in zip((197,60,47),(242,211,150)))
 tail.save(D/'tail-ventral.png',optimize=True)
 # Painted elliptic blue iris, white sclera, upper ink and small white glints.
 # The eye opening is triangular in mesh space. UV fills the entire opening.
 e=Image.new('RGB',(320,240),'#faf6ec');draw=ImageDraw.Draw(e)
 draw.ellipse((37,-74,230,282),fill='#162134');draw.ellipse((47,-61,220,266),fill='#216b9e');draw.ellipse((84,-29,179,236),fill='#152333')
 draw.ellipse((106,27,146,92),fill='#fffef4');draw.ellipse((104,165,122,190),fill='#99cce8')
 draw.polygon([(0,0),(320,0),(320,13),(250,14),(165,15),(56,19),(0,26)],fill='#32252b')
 e.resize((144,112),Image.Resampling.LANCZOS).save(D/'eye.png',optimize=True)
 im=Image.new('RGB',(256,256));p=im.load()
 for j in range(256):
  h=1-j/255
  for i in range(256):
   t=2*math.pi*i/255;v=h-.13*math.sin(3*t+2*h)-.10*math.sin(2*t-5*h)-.07*math.sin(6*t+4*h)
   a=min(1,max(0,(v-.25)/.20));b=min(1,max(0,(v-.45)/.25));s=a*a*(3-2*a);r=b*b*(3-2*b)
   p[i,j]=tuple(round(((1-s)*lo+s*md)*(1-r)+hi*r) for lo,md,hi in zip((255,225,48),(255,156,29),(243,60,18)))
 im.save(D/'flame.png',optimize=True)
texture()
