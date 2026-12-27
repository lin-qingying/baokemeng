"""Paint from species landmarks; no official raster is sampled into the material."""
from pathlib import Path
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parents[1];h=1024;w=1024
v,u=np.mgrid[0:h,0:w];t=(1-(v+.5)/h)*28;a=((u+.5)/w*2-1)*np.pi
def color(s):return np.array(bytes.fromhex(s) and list(bytes.fromhex(s)))
skin=color('6db553');belly=color('f0d983');ring=color('ebdc91')
blend=np.clip((-np.sin(a)-.32)*135+.5,0,1);out=skin+(belly-skin)*blend[:,:,None]
# Five distinct rings each flank, largest on upper thorax. UV diameter corrects longitudinal curvature.
for tc,rt,ra in [(3.7,1.05,.353),(9.85,1.08,.320),(15.65,1.09,.340),(20.65,1.10,.340),(25.65,1.24,.351)]:
 for ac in (0,np.pi):
  da=(a-ac+np.pi)%(2*np.pi)-np.pi;da=da-(.095 if ac==0 else -.095)
  d=np.sqrt((da/ra)**2+((t-tc)/rt)**2);m=np.clip((1-np.abs((d-.84)/.16))*15,0,1);out+= (ring-out)*m[:,:,None]
# Intersegmental membrane visible on the ventrolateral transition (particularly the first two joints).
for center,half,alpha in [(0.85,1.15,.95),(6.85,.49,.92)]:
 facing=-np.sin(a); angular=np.clip(1-((facing-.61)/.38)**2,0,1)
 opacity=alpha*angular*np.exp(-((t-center)/(half*(.25+.75*angular)))**2)
 out=out*(1-opacity[:,:,None])
Image.fromarray(out.astype('uint8')).save(D/'textures'/'abdomen.png',optimize=True)
for sd in 'LR':
 h=w=256;v,u=np.mgrid[0:h,0:w];x=(u+.5)/w*2-1;y=1-(v+.5)/h*2
 # forward/upwards glint, shared direction in world axes for mirrored eyes.
 d=((x+.28)/.37)**2+((y-.56)/.405)**2
 base=color('151a1c');gl=color('fcfcf0');p=base+(gl-base)*np.clip((1-d)*35+.5,0,1)[:,:,None]
 Image.fromarray(p.astype('uint8')).save(D/'textures'/('eye-'+sd+'.png'),optimize=True)
