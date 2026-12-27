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
    ah=1.11*max(0,(1-h*h))**.42*(1.05-.23*h)
    if z<.09:ah=max(ah,.97*(1-(max(z,.057)-.057)/.045))
   else:ah=0.
   v=min(1,max(0,(ah-th)*58+.5)) if ah else 0
   px[i,j]=tuple(round(a*(1-v)+b*v) for a,b in zip((243,135,40),(255,226,157)))
 im.save(D/'ventral.png',optimize=True)
 tail=Image.new('RGB',(256,192));tp=tail.load()
 for j in range(192):
  v=1-(j+.5)/192;half=.13*max(0,1-(v/.96)**2)**.7
  for i in range(256):
   d=abs((i+.5)/256-.5);f=min(1,max(0,(half-d)*240+.5)) if v<.96 else 0
   tp[i,j]=tuple(round(a*(1-f)+b*f) for a,b in zip((243,135,40),(255,226,157)))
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
 bez(dr,[(47,470),((31,301),(73,103),(174,63)),((285,11),(418,52),(462,226)),((493,391),(473,521),(446,550)),((365,629),(151,619),(65,552)),((46,533),(45,503),(47,470))],(35,31,37,255))
 bez(dr,[(57,471),((45,304),(82,106),(177,73)),((285,23),(408,66),(450,230)),((482,383),(463,508),(437,541)),((360,614),(158,606),(72,546)),((54,530),(54,500),(57,471))],(30,41,45,255))
 # A little pale edge toward the outer/lower corner, then the deep teal iris and black pupil.
 bez(dr,[(70,493),((62,365),(83,150),(186,88)),((281,34),(410,114),(441,240)),((463,348),(458,484),(429,525)),((365,587),(158,598),(83,548)),((70,529),(70,509),(70,493))],(49,83,82,255))
 bez(dr,[(82,449),((147,361),(320,382),(448,411)),((451,476),(441,520),(423,535)),((348,597),(171,589),(88,533)),((82,507),(80,473),(82,449))],(33,111,110,255))
 bez(dr,[(89,501),((154,445),(298,448),(436,470)),((428,523),(385,552),(338,563)),((244,585),(138,568),(89,533)),((86,522),(87,510),(89,501))],(49,137,129,255))
 bez(dr,[(170,366),((144,277),(150,153),(228,116)),((320,97),(369,214),(362,350)),((352,448),(316,492),(252,482)),((197,475),(180,432),(170,366))],(28,29,36,255))
 dr.ellipse((126,100,246,265),fill=(255,255,252,255))
 e.resize((144,180),Image.Resampling.LANCZOS).save(D/'eye.png',optimize=True)
texture()
