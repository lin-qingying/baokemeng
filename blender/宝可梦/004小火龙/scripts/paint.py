"""Paint newly authored UV channels. No official images are sampled."""
from pathlib import Path
from PIL import Image,ImageDraw
import math
D=Path(__file__).resolve().parents[1]/'textures'
def texture():
 im=Image.new('RGB',(512,512));px=im.load()
 for j in range(512):
  z=(1-(j+.5)/512)*.63
  for i in range(512):
   th=abs(((i+.5)/512-.5)*2*math.pi)
   # Pear-shaped ventral marking, not an applied separate belly object.
   if z<.341:
    h=(z-.178)/.165
    ah=1.05*max(0,(1-h*h))**.42*(1.05-.23*h)
    if z<.09:ah=max(ah,.97*(1-(max(z,.057)-.057)/.045))
   else:ah=0.
   v=min(1,max(0,(ah-th)*58+.5)) if ah else 0
   px[i,j]=tuple(round(a*(1-v)+b*v) for a,b in zip((249,130,41),(255,225,145)))
 im.save(D/'ventral.png',optimize=True)
 tail=Image.new('RGB',(256,192));tp=tail.load()
 for j in range(192):
  v=1-(j+.5)/192;half=.13*max(0,1-(v/.96)**2)**.7
  for i in range(256):
   d=abs((i+.5)/256-.5);f=min(1,max(0,(half-d)*240+.5)) if v<.96 else 0
   tp[i,j]=tuple(round(a*(1-f)+b*f) for a,b in zip((249,130,41),(255,225,145)))
 tail.save(D/'tail-ventral.png',optimize=True)
 e=Image.new('RGBA',(512,640));dr=ImageDraw.Draw(e)
 # Ink contour: tilted arch and gently flattened lower corners. Hand drawn bezier loops, not traced.
 def bez(ctx,path,color):
  cur=path[0];q=[cur]
  for p1,p2,p3 in path[1:]:
   for k in range(1,26):
    t=k/25;u=1-t;q.append(tuple(u**3*cur[j]+3*u*u*t*p1[j]+3*u*t*t*p2[j]+t**3*p3[j] for j in (0,1)))
   cur=p3
  ctx.polygon(q,fill=color)
 bez(dr,[(44,557),((35,421),(68,115),(191,47)),((309,-10),(427,119),(455,480)),((465,552),(453,574),(435,581)),((304,629),(130,617),(44,557))],(34,32,38,255))
 bez(dr,[(59,543),((56,385),(93,119),(197,65)),((326,14),(420,203),(438,529)),((429,579),(238,636),(59,543))],(252,248,231,255))
 bez(dr,[(83,533),((76,395),(90,154),(205,77)),((334,2),(444,227),(433,547)),((361,591),(167,601),(83,533))],(24,55,64,255))
 bez(dr,[(89,422),((160,380),(298,370),(430,404)),((437,456),(436,511),(429,544)),((356,582),(184,598),(89,531)),((84,500),(84,457),(89,422))],(33,109,126,255))
 bez(dr,[(186,355),((157,279),(176,141),(236,133)),((331,123),(357,293),(332,384)),((298,492),(218,480),(186,355))],(29,30,38,255))
 dr.ellipse((99,72,255,310), fill=(255,255,251,255))
 e.resize((144,180),Image.Resampling.LANCZOS).save(D/'eye.png',optimize=True)
texture()
