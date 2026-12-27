"""Author all textures from original geometry parameters. No reference image pixels used."""
from pathlib import Path
from PIL import Image,ImageDraw
import math,random
D=Path(__file__).resolve().parents[1]/'textures';D.mkdir(exist_ok=True)
S=512
def calc(a,b,w):return tuple(round(a[i]+(b[i]-a[i])*max(0,min(1,w))) for i in range(3))
def polygon(d,cx,cy,r,aspect,angle,seed,fill):
 rng=random.Random(seed);pts=[]
 for i in range(8):
  a=angle+math.tau*i/8;rr=r*(.81+.28*rng.random());pts.append((cx+math.cos(a)*rr,cy+math.sin(a)*rr*aspect))
 d.polygon(pts,fill=fill)
# Real petal pattern varies on each of six blades: fewer/more irregular ivory spots, with placement handcrafted per blade.
atlas=Image.new('RGB',(S*3,S*2))
spots=[[(.27,.73,.10),(.68,.48,.07),(.73,.82,.08),(.42,.25,.035)],
       [(.42,.72,.141),(.76,.53,.074),(.20,.42,.057)],
       [(.30,.65,.095),(.66,.81,.075),(.63,.37,.061),(.23,.86,.037)],
       [(.27,.75,.103),(.64,.57,.129),(.45,.28,.051)],
       [(.31,.79,.125),(.68,.48,.087),(.69,.81,.04),(.23,.48,.050)],
       [(.38,.68,.124),(.73,.43,.069),(.69,.81,.052)]]
for i in range(6):
 im=Image.new('RGB',(S,S));pix=im.load()
 for y in range(S):
  t=1-y/(S-1)
  for x in range(S):
   u=2*x/(S-1)-1;w=.27+.50*t+.16*(1-u*u)
   pix[x,y]=calc((201,32,72),(237,66,113),w)
 d=ImageDraw.Draw(im)
 for k,(ux,ty,r) in enumerate(spots[i]):polygon(d,ux*S,(1-ty)*S,r*S,.82+.16*((i+k)%2),.2+k*.41,179+i*19+k,(255,218,221))
 # Blender UV starts from bottom; the lower atlas row is petals 0–2.
 atlas.paste(im,(i%3*S,(1-i//3)*S))
atlas.save(D/'petal.png',optimize=True)
for k in ['leaf','bark','eye']:
 im=Image.new('RGB',(S,S));pix=im.load()
 for y in range(S):
  v=1-y/(S-1)
  for x in range(S):
   u=2*x/(S-1)-1
   if k=='leaf':
    w=.41+.22*v+.15*(1-abs(u))+.09*math.sin((abs(u)*.53-v)*math.pi*17)*(1-abs(u));col=calc((27,103,21),(81,166,35),w)
   elif k=='bark':
    w=.49+.21*v+.08*math.sin(u*12);col=calc((146,98,44),(222,177,78),w)
   else:
    # The round ruby iris is cut by the genuinely sloping upper eyelid; bright white below.
    xx=(x/(S-1)-.5)*.345;yy=(v-.5)*.262
    dx=xx-.001;dy=yy-.018;r=math.hypot(dx,dy)
    col=(247,244,238)
    if r<.079:
     t=math.sqrt(max(0,1-(r/.079)**2));col=calc((110,21,36),(202,42,59),t)
    if math.hypot(dx+.006,dy-.009)<.036:col=(119,19,31)
    if math.hypot(dx+.020,dy-.009)<.011:col=(254,247,237)
   pix[x,y]=col
 d=ImageDraw.Draw(im)
 if k=='leaf':
  d.polygon([(S*.465,S*.97),(S*.535,S*.97),(S*.509,S*.26),(S*.50,S*.055),(S*.493,S*.27)],fill=(38,109,31))
  for side in [-1,1]:
   for j in range(6):
    y=(.84-.115*j)*S;d.polygon([(S*.50,y),(S*(.50+side*.375),y-.079*S),(S*.50,y-.013*S)],fill=(42,114,31))
 elif k=='bark':
  for v in [.20,.47,.73,.96]:
   pts=[(j*S/32,(1-v +(j%2)*.069)*S) for j in range(33)];d.line(pts,fill=(132,91,37),width=7)
 im.save(D/(k+'.png'),optimize=True)
