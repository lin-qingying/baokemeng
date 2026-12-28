"""An independently solvable, rigid orthographic camera using neutral 3D landmarks, never warps vertices.
Run in Blender against the current source; loss and per-point pixel errors are recorded."""
import bpy,math,json,numpy as np
from scipy.optimize import least_squares
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent.parent;dg=bpy.context.evaluated_depsgraph_get();objs=list(bpy.data.collections['模型 · Creature'].all_objects)
def cloud(prefix):
 o=next(o for o in objs if o.name.startswith(prefix));m=o.evaluated_get(dg).data;x=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',x);return x.reshape(-1,3)
def tip(prefix):p=cloud(prefix);return p[p[:,2].argmax()]
def bottom(prefix):p=cloud(prefix);return np.mean(p[p[:,2]<p[:,2].min()+.003],axis=0)
L=[]
def add(n,p,t,w=1):L.append((n,np.array(p),np.array(t),w))
for e,x,y in [('R',54,10),('L',289,2)]:add('耳尖'+e,tip('Ear.'+e),(x,y))
add('额顶',tip('Head'),(154,70),.72)
for e,x,y in [('R',95,177),('L',170,174)]:
 p=cloud('Eye.'+e);k=p[(p[:,2]>.642)&(p[:,2]<.654)];mid=k[np.argmax(abs(k[:,0]))];na=k[np.argmin(abs(k[:,0]))];add('虹膜中段'+e,na*.71+mid*.29,(x,y),.85)
add('下颌中心',bottom('Head'),(151,230),.70)
add('腹底',bottom('Shell ·'),(193,368),.74)
for e,x,y in [('R',98,404),('L',283,439)]:add('支撑足'+e,bottom('Leg.'+e),(x,y),.90)
add('尾顶',tip('Tail'),(343,106),.6)
P=np.stack([q[1] for q in L]);q=np.stack([p[2] for p in L]);w=np.array([p[3] for p in L])
def basis(yaw,pitch,roll):
 a=np.radians(yaw);b=np.radians(pitch);g=np.radians(roll);side=np.array([np.cos(a),np.sin(a),0]);tow=np.array([np.cos(b)*np.sin(a),-np.cos(b)*np.cos(a),np.sin(b)]);up=np.cross(tow,side);return side*np.cos(g)+up*np.sin(g),-side*np.sin(g)+up*np.cos(g),tow
def pro(v):
 x,y,c=basis(*v[:3]);return np.stack([P@x,-P@y],axis=1)*v[3]+v[4:]
res=least_squares(lambda v:((pro(v)-q)*w[:,None]).ravel(),[28,10,-4,445,173,430],bounds=([5,0,-12,360,115,370],[55,34,12,550,232,495]),loss='soft_l1',f_scale=10)
data={'method':'Fixed anatomy, one rigid orthographic camera; HOME raster manually marked, uncertain pose. No image warping or per-part fit.','params_yaw_pitch_roll_pixel_scale_xy_origin':res.x.tolist(),'points':[{'name':n,'source_3d':p.tolist(),'reference_xy':t.tolist(),'projected_xy':v.tolist(),'px_error':float(np.linalg.norm(t-v))} for (n,p,t,w0),v in zip(L,pro(res.x))]}
(D/'reports'/'HOME相机刚体拟合.json').write_text(json.dumps(data,ensure_ascii=False,indent=2));print('camera fit',data['params_yaw_pitch_roll_pixel_scale_xy_origin'],[(q['name'],round(q['px_error'],1)) for q in data['points']])
