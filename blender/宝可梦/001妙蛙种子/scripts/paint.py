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
path([(-16,.468),(-12,.483),(9,.526),(16,.524),(20,.509),(16,.497),(-5,.448),(-12,.447)],spot)
path([(4,.437),(11,.452),(12,.440),(11,.428),(7,.429)],spot)
path([(-23,.441),(-19,.449),(-17,.440),(-19,.435)],spot)
for s in [-1,1]:
 path([(s*4.3,.324),(s*4.8,.317),(s*6.8,.321),(s*7.7,.326),(s*6.6,.327)],(49,101,88))
 path([(s*19,.406),(s*22,.430),(s*29,.452),(s*29,.449),(s*23,.424),(s*20,.405)],crease)
im.save(D/'face_marks.png')
# Eye shape artwork in square tangent coordinates q=(inner→outer), t=(bottom→top).
S=768;im=Image.new('RGBA',(S,S));d=ImageDraw.Draw(im)
def cv(ps):return [(int(x*S),int((1-y)*S)) for x,y in ps]
outer=[(.058,.126),(.10,.255),(.255,.525),(.49,.805),(.70,.895),(.851,.845),(.935,.665),(.965,.39),(.941,.19),(.864,.14),(.60,.112),(.25,.102)]
d.polygon(cv(smooth(outer)),fill=(60,57,64,255))
inner=[(.092,.148),(.135,.251),(.289,.522),(.514,.787),(.709,.861),(.835,.813),(.911,.643),(.940,.397),(.923,.213),(.853,.167),(.60,.138),(.255,.124)]
d.polygon(cv(smooth(inner)),fill=(249,244,232,255))
iris=[(.375,.137),(.349,.256),(.370,.46),(.443,.658),(.537,.792),(.701,.858),(.834,.81),(.907,.64),(.939,.40),(.922,.214),(.853,.167),(.61,.14)]
d.polygon(cv(smooth(iris)),fill=(161,42,50,255))
# warm reflected red confined to iris interior, no black pupil in HOME design.
d.polygon(cv(smooth([(.404,.171),(.413,.288),(.46,.34),(.52,.329),(.50,.226),(.53,.164)])),fill=(188,50,51,255))
pts=[]
for i in range(64):
 a=i*2*pi/64;v=.46+.15*sin(a);u=.676+.054*cos(a)+.23*(v-.46);pts.append((u,v))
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
for s in (-1,1):
 blob('hull',(s*115,.391),15,.042,s*5);blob('hull',(s*139,.362),4.0,.010)
blob('hull',(169,.24),15,.04,-3);blob('hull',(151,.19),4,.01)
for q in range(4):
 s=1 if q%2==0 else -1
 if q<2:
  blob(q,(s*44,.113),19,.031,s*7);blob(q,(s*73,.074),10,.015,s*3)
 else:
  blob(q,(s*76,.105),23,.027,s*8)
im.save(D/'body_marks.png')
# Continuous leaf recess tone over the seed's own unwrapped coordinates. No stepped face colours.
import numpy as np
ny,nx=512,1024; y,x=np.mgrid[0:ny,0:nx]
f=1-y/(ny-1);t=x/(nx-1)*2*pi;phase=4*(t+.15+.70*f)
l=(1+np.cos(phase))/2; shade=1.-.16*(1-l)**7+.05*l+.06*f
arr=np.clip(shade[:,:,None]*np.array([49,127,19])[None,None,:],0,255).astype('uint8')
Image.fromarray(arr).save(D/'seed_folds.png')

# Inside of the smile, painted only onto the recessed oral loops: tongue fills the centre;
# shadow is concentrated inside each mouth corner, not a pair of dark ribbons along the lips.
yy,xx=np.mgrid[0:160,0:768];vv=1-yy/159;side=np.abs(2*xx/767-1)
def ease(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
corner=ease(.62,.93,side);upper=.18*ease(.82,1.,vv);floor=.08*(1-ease(.05,.3,vv))
shade=1-(1-corner)*(1-upper)*(1-floor)
base=np.array([234,135,132]);deep=np.array([119,48,59]);im=(base*(1-shade[:,:,None])+deep*shade[:,:,None]).clip(0,255).astype(np.uint8)
Image.fromarray(im).save(D/'oral_cavity.png')
