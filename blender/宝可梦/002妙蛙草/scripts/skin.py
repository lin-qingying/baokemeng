"""Original per-control-face paint atlases. No bitmap from the references enters an asset material."""
import numpy as np,math,bpy
from PIL import Image
from geometry import *
# position; horizontal/vertical tangent; radii+ depth; contour variant
PAT=[[(0,.93),(.69,.55),(.97,.12),(.66,-.49),(-.16,-.90),(-.74,-.69),(-.98,-.17),(-.69,.56)],
 [(-.40,1),(.38,.65),(.94,-.54),(.69,-.80),(-.92,-.47),(-.91,-.19)],
 [(-.85,.66),(-.27,.98),(.77,.32),(.93,-.55),(.48,-.94),(-.48,-.67),(-.91,.03)]]
def mark(p,e1,e2,rx,rz,rdep,k=0):
 a=np.array(e1,dtype=float);a/=np.linalg.norm(a);b=np.array(e2,dtype=float);b-=a*np.dot(b,a);b/=np.linalg.norm(b);c=np.cross(a,b)
 return np.array(p),a/rx,b/rz,c/rdep,PAT[k]
def paint(o,marks,base='66C3C7',ink='237B93',sz=32):
 m=o.data;cols=math.ceil(math.sqrt(len(m.polygons)));n=cols*sz
 base=np.array([int(base[i:i+2],16) for i in (0,2,4)]);ink=np.array([int(ink[i:i+2],16) for i in (0,2,4)])
 im=np.empty((n,n,3),np.uint8);im[:]=base
 tex=m.uv_layers.new(name='Paint');Y,X=np.mgrid[:sz,:sz];sx=((X+0.5)-3)/(sz-6);sy=((Y+0.5)-3)/(sz-6)
 for pi,p in enumerate(m.polygons):
  row,col=divmod(pi,cols);vs=np.array([list(m.vertices[i].co) for i in p.vertices]);cc=[(0,0),(1,0),(1,1),(0,1)] if len(vs)==4 else [(0,0),(1,0),(0,1)] if len(vs)==3 else [(math.sin(2*math.pi*i/len(vs))*.48+.5,math.cos(2*math.pi*i/len(vs))*.48+.5) for i in range(len(vs))]
  for li,(x,y) in zip(p.loop_indices,cc):tex.data[li].uv=((col*sz+3+x*(sz-6))/n,(row*sz+3+y*(sz-6))/n)
  if len(vs) not in (3,4):continue
  u=sx[:,:,None];v=sy[:,:,None];w=(vs[0]*(1-u)*(1-v)+vs[1]*u*(1-v)+vs[2]*u*v+vs[3]*(1-u)*v) if len(vs)==4 else vs[0]+u*(vs[1]-vs[0])+v*(vs[2]-vs[0])
  mask=np.zeros((sz,sz),dtype=bool)
  for pos,a,b,c,poly in marks:
   q=w-pos;xx=q@a;yy=q@b;dep=q@c
   if np.min(xx)>1.02 or np.max(xx)<-1.02 or np.min(yy)>1.02 or np.max(yy)<-1.02 or np.min(np.abs(dep))>1:continue
   inside=np.zeros_like(mask)
   for i,(x0,y0) in enumerate(poly):
    x1,y1=poly[(i+1)%len(poly)];inside^=((y0>yy)!=(y1>yy)) & (xx < (x1-x0)*(yy-y0)/(y1-y0+1e-10)+x0)
   mask|=inside&(np.abs(dep)<1)
  im[row*sz:(row+1)*sz,col*sz:(col+1)*sz][mask]=ink
 path=D/'textures'/(o.name+'.png');Image.fromarray(im[::-1]).save(path)
 mm=material(o.name+' • skin pigment','66c3c7',path);o.data.materials[0]=mm
