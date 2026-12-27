"""Hand-drawn UV accents, not traced/sampled from reference pixels. Python Pillow."""
from PIL import Image,ImageDraw
from pathlib import Path
from math import *
D=Path(__file__).resolve().parents[1]/'textures'; D.mkdir(exist_ok=True)
skin=(120,193,180);spot=(54,113,96);crease=(48,105,96)
N=1024
def smooth(ps,closed=True,steps=14):
 p=ps
 if not closed:p=[p[0]]+p+[p[-1]]
 out=[]
 for i in range(len(ps) if closed else len(ps)-1):
  a,b,c,d=([p[(i+j)%len(p)] for j in (-1,0,1,2)] if closed else p[i:i+4])
  for k in range(steps):
   t=k/steps
   out.append(tuple(.5*(2*b[j]+(-a[j]+c[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(-a[j]+3*b[j]-3*c[j]+d[j])*t*t*t) for j in (0,1)))
 return out
# Equirectangular around Z; u=.5 is nose; v is z/.7, for cheeks and cranium.
im=Image.new('RGB',(2048,1024),skin);d=ImageDraw.Draw(im)
def hz(t,z):return ((.5+t/360)*2048,(1-z/.7)*1024)
def path(p,color):d.polygon([hz(*a) for a in smooth(p)],fill=color)
# one large leaning, irregular quadrilateral; two asymmetric satellites.
path([(-15.5,.479),(-13,.497),(-1.5,.532),(8.5,.542),(16,.531),(18.5,.515),(13,.491),(1.5,.451),(-5,.451),(-14,.466)],spot)
path([(3,.438),(12,.452),(14,.439),(11,.422),(8,.421),(5,.428)],spot)
path([(-17,.450),(-13,.458),(-11,.448),(-12,.438),(-16,.440)],spot)
for s in [-1,1]:
 path([(s*4.6,.332),(s*4.9,.322),(s*5.8,.321),(s*7.6,.330),(s*8.3,.334),(s*6.7,.334)],(49,101,88))
 path([(s*18.5,.418),(s*21.8,.439),(s*29,.470),(s*29.4,.462),(s*23.6,.435),(s*20.1,.417)],crease)
im.save(D/'face_marks.png')
# Eye shape artwork in square tangent coordinates q=(inner→outer), t=(bottom→top).
S=768;im=Image.new('RGBA',(S,S));d=ImageDraw.Draw(im)
def cv(ps):return [(int(x*S),int((1-y)*S)) for x,y in ps]
# Red iris is a rounded, nearly vertical segment with a dark boundary as in the HOME
# image. The inner white wedge is short and softly curved, not a long triangular spear.
outer=[(.155,.150),(.193,.301),(.308,.560),(.490,.802),(.666,.891),(.802,.850),(.900,.700),(.951,.500),(.961,.279),(.937,.167),(.799,.123),(.520,.112),(.314,.121)]
d.polygon(cv(smooth(outer)),fill=(40,61,61,255))
inner=[(.197,.167),(.229,.295),(.333,.544),(.509,.773),(.665,.849),(.791,.814),(.873,.679),(.921,.492),(.928,.285),(.908,.191),(.786,.151),(.520,.143),(.329,.151)]
d.polygon(cv(smooth(inner)),fill=(249,247,239,255))
rim=[(.437,.147),(.400,.299),(.418,.510),(.481,.692),(.557,.812),(.668,.850),(.791,.814),(.873,.679),(.923,.492),(.928,.285),(.908,.191),(.786,.151),(.520,.143)]
d.polygon(cv(smooth(rim)),fill=(83,30,34,255))
iris=[(.458,.157),(.429,.303),(.445,.510),(.502,.681),(.573,.793),(.669,.83),(.782,.796),(.858,.667),(.900,.490),(.907,.290),(.891,.203),(.778,.163),(.521,.154)]
d.polygon(cv(smooth(iris)),fill=(187,32,42,255))
# Small tapered upper contour extension and thin true outline, no invented black central dot.
d.polygon(cv(smooth([(.55,.843),(.652,.907),(.769,.887),(.835,.850),(.750,.874),(.653,.882)])),fill=(42,65,62,255))
pts=[]
for i in range(64):
 a=i*2*pi/64;v=.455+.145*sin(a);u=.694+.053*cos(a)+.06*(v-.455);pts.append((u,v))
d.polygon(cv(pts),fill=(255,253,241,255))
im.resize((384,384),Image.Resampling.LANCZOS).save(D/'eye.png')
im=Image.new('RGB',(1024,1024),skin);d=ImageDraw.Draw(im)
# Atlas: upper half torso (circumference, z 0..0.55), lower four quarters unwrapped tapered legs.
def coords(p,isle):
 if isle=='hull':return [((.5+t/360)*1024,(.5-z/.55*.48)*1024) for t,z in p]
 return [((isle*.25+(.5+t/360)*.25)*1024,(1.-z/.40*.465)*1024) for t,z in p]
def blob(isle,center,rx,ry,angle=0):
 cx,cy=center
 p=[(-.94,.25),(-.68,.75),(-.25,.96),(.62,.78),(.93,.38),(.85,-.26),(.50,-.66),(-.26,-.96),(-.69,-.75)]
 p=[(cx+x*rx+y*angle,cy+y*ry) for x,y in p]; d.polygon(coords(smooth(p),isle),fill=spot)
 if isle=='hull':
  for shift in (-360,360):d.polygon(coords(smooth([(x+shift,y) for x,y in p]),isle),fill=spot)
for s in (-1,1):
 blob('hull',(s*115,.391),15,.042,s*5);blob('hull',(s*139,.362),4.0,.010)
blob('hull',(176,.251),18,.049,-6);blob('hull',(157,.187),5.5,.013)
for q in range(4):
 s=1 if q%2==0 else -1
 if q<2:
  blob(q,(s*42,.149),20,.050,s*9);blob(q,(s*74,.072),10,.018,s*3)
 else:
  blob(q,(s*76,.114),25,.036,s*8)
im.save(D/'body_marks.png')
# Continuous leaf recess tone over the seed's own unwrapped coordinates. No stepped face colours.
import numpy as np
ny,nx=512,1024; y,x=np.mgrid[0:ny,0:nx]
f=1-y/(ny-1);t=x/(nx-1)*2*pi;phase=4*(t+.12+.69*f+.035*np.sin(2*t+f))
l=(1+np.cos(phase))/2; shade=1.-.16*(1-l)**7+.05*l+.06*f
arr=np.clip(shade[:,:,None]*np.array([49,127,19])[None,None,:],0,255).astype('uint8')
Image.fromarray(arr).save(D/'seed_folds.png')

# Inside of the smile, painted only onto the recessed oral loops: tongue fills the centre;
# shadow is concentrated inside each mouth corner, not a pair of dark ribbons along the lips.
yy,xx=np.mgrid[0:160,0:768];vv=1-yy/159;side=np.abs(2*xx/767-1)
def ease(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
corner=ease(.49,.92,side);upper=.32*ease(.75,1.,vv);floor=.11*(1-ease(.03,.30,vv))
shade=1-(1-corner)*(1-upper)*(1-floor)
base=np.array([230,127,125]);deep=np.array([93,30,39]);im=(base*(1-shade[:,:,None])+deep*shade[:,:,None]).clip(0,255).astype(np.uint8)
Image.fromarray(im).save(D/'oral_cavity.png')
