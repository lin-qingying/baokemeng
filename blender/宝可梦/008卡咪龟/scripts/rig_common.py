"""Coordinate, transfer, and conservative skin weight utilities shared by the source and cold-file QA."""
import numpy as np, math
def smooth01(x):
 x=np.clip(x,0.,1.);return x*x*(3.-2.*x)
def mix(a,b,u):
 if isinstance(a,str):a={a:1.}
 if isinstance(b,str):b={b:1.}
 return {k:(1-u)*a.get(k,0.)+u*b.get(k,0.) for k in set(a)|set(b)}
def chain(val,knots):
 """Compact two-adjacent influence interpolation; no remote joint can bleed around a curve."""
 if val<=knots[0][0]:return {knots[0][1]:1.}
 for (lo,a),(hi,b) in zip(knots,knots[1:]):
  if val<=hi:return mix(a,b,float(smooth01((val-lo)/(hi-lo))))
 return {knots[-1][1]:1.}
def trim(w):
 nz=sorted([(float(v),k) for k,v in w.items() if v>1e-9],reverse=True);keep=nz[:4]
 if not keep:raise ValueError('unweighted vertex')
 s=sum(v for v,k in keep);return {k:v/s for v,k in keep},sum(v for v,k in nz[4:])
def points(ob,dep=None):
 obj=ob.evaluated_get(dep) if dep else ob;me=obj.data;p=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',p);p=p.reshape(-1,3);mt=np.array(obj.matrix_world,dtype='f');return p@mt[:3,:3].T+mt[:3,3]
def triangles(ob,dep):
 me=ob.evaluated_get(dep).data;me.calc_loop_triangles();q=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',q);return q.reshape(-1,3)
def erase_pose(r,sc):
 from mathutils import Matrix
 if r.animation_data:
  r.animation_data.action=None
  for tr in r.animation_data.nla_tracks:tr.mute=True
 for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
 sc.frame_set(0)
def fpsample(sc,t):
 k=math.floor(t);sc.frame_set(k,subframe=float(t-k))
def fn_for_mutating_object_action(r):
 # Important when establishing limits: an evaluated object's action slot is never mutated in cold QA.
 return r.animation_data_create()
