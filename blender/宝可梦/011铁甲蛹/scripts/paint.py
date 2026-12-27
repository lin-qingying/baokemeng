"""Paint original baked UV color/albedo from authored paths; no external image is sampled."""
from pathlib import Path
from PIL import Image as I,ImageDraw as Draw
import numpy as np,sys,math
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P));from surface import PATHS
D=P.parent/'textures';D.mkdir(exist_ok=True)
W,H=1024,1536
u,t=np.meshgrid((np.arange(W)+.5)/W,(np.arange(H)+.5)/H*18);u=np.minimum(u,1-u);shade=np.zeros_like(t)
def field(u,t,path):
 d=np.full_like(u,1e3);x=u*12
 for (x1,y1),(x2,y2) in zip(path,path[1:]):
  x1*=12;x2*=12;dx=x2-x1;dy=y2-y1;f=np.clip(((x-x1)*dx+(t-y1)*dy)/(dx*dx+dy*dy),0,1);d=np.minimum(d,np.sqrt((x-x1-f*dx)**2+(t-y1-f*dy)**2))
 return d
def edges(u,t):
 return np.minimum.reduce([field(u,t,p) for p in PATHS])
d=edges(u,t);a=.5*(1-np.cos(2*np.pi*u));off=(a-.54)*.26-np.sin(u*2*np.pi)*.62
tail=np.minimum.reduce([abs(t+off-v) for v in [12.55,14.36,15.89]])
shade=1-.16*np.exp(-(d/.032)**2)-.07*np.exp(-(d/.09)**2)+.045*np.exp(-(edges(u+.006,t-.034)/.075)**2)
shade*=1-.23*np.exp(-(tail/.07)**2)
# A subtle broad plane under each sculpted panel, no added markings.
shade*=1-.13*np.exp(-((u-.24)/.054)**2-((t-8.6)/.56)**2)
base=[111,183,18];arr=np.clip(shade[:,:,None]*np.array(base),0,255).astype('uint8')
I.fromarray(arr).save(D/'cocoon-color.png',optimize=True)
# Sclera atlas uses parametric chord coordinates. The pupil is centred just behind the upper rim;
# its upper part is covered by the heavy green eyelid.
N=256;y,x=np.mgrid[0:N,0:N];uu=(x+.5)/N; vv=1-(y+.5)/N
r=np.sqrt(((uu-.52)/.187)**2+((vv-.986)/.55)**2)
mix=np.clip((r-1)*58+.5,0,1);clr=mix[:,:,None]*np.array([241,244,229])+(1-mix[:,:,None])*np.array([20,28,18]);I.fromarray(np.uint8(clr)).save(D/'iris.png',optimize=True)
