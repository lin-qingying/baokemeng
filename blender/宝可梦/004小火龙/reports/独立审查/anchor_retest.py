"""Recheck source eyelid anchors from real strong Head weights, not the deepest retracted flap points.
The first independent pass deliberately chose deepest neutral points and found false positives when moving flaps rose; this recheck uses the actual attached bone root, independently derived from the evaluated weights.
"""
import bpy,numpy as np,json
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'004_new'/'动态二版'
bpy.ops.wm.open_mainfile(filepath=str(P/'models'/'model.blend'));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];d=bpy.context.evaluated_depsgraph_get()
r.animation_data.action=None
for t in r.animation_data.nla_tracks:t.mute=True
for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
for k in ('mouth_seal','blink_L','blink_R'):r[k]=0.
s.frame_set(0);r.update_tag();bpy.context.view_layer.update();d.update()
objs=sorted([o for o in s.objects if o.type=='MESH' and o.parent==r and not o.hide_render],key=lambda o:o.name);si=next(i for i,o in enumerate(objs) if o.name.startswith('皮肤'));sk=objs[si];m=sk.evaluated_get(d).data;m.calc_loop_triangles();f=np.array([t.vertices[:] for t in m.loop_triangles],dtype=np.int32);x=np.load(A/f'source{si}_rest.npy')
bt=BVHTree.FromPolygons(x,f,all_triangles=True)
roots={}
def sign(bt,pt):
 p,no,_,dd=bt.find_nearest(Vector(pt));return (Vector(pt)-p).dot(no)
def inside(bt,pt):
 total=0
 for dd in ([.521,.317,.662],[.142,-.973,.221],[.803,.592,-.065]):
  q=Vector(dd).normalized();p=Vector(pt);count=0
  for z in range(32):
   hit,_,_,_=bt.ray_cast(p,q)
   if hit is None:break
   count+=1;p=hit+q*1e-7
  total+=count%2
 return total>=2
for j,o in enumerate(objs):
 if '眼睑' not in o.name:continue
 vg=o.vertex_groups['Head'].index;m=o.evaluated_get(d).data;ix=np.array([v.index for v in m.vertices if any(g.group==vg and g.weight>=.93 for g in v.groups)]);xr=np.load(A/f'source{j}_rest.npy')
 depths=np.array([sign(bt,xr[k]) for k in ix]);sort=ix[np.argsort(depths)];roots[j]=sort[:24]
 print(o.name,'strong_head',len(ix),'root nearest depth mm',depths.min()*1000, 'root range xyz mm',np.ptp(xr[roots[j]],axis=0)*1000,flush=True)
teeth={}
for j,o in enumerate(objs):
 if '犬齿' not in o.name:continue
 m=o.evaluated_get(d).data;m.calc_loop_triangles();tf=np.array([t.vertices[:] for t in m.loop_triangles],dtype=np.int32);xr=np.load(A/f'source{j}_rest.npy')
 dd=np.array([sign(bt,v) for v in xr]);ix=np.argsort(dd)[:24];tn=BVHTree.FromPolygons(xr,tf,all_triangles=True);xy=np.array(bt.overlap(tn),dtype=np.int32).reshape(-1,2)
 assert len(xy)
 ids=np.unique(f[np.unique(xy[:,0])]);teeth[j]=(tf,ix,ids)
out=[];issues=[];dental=[]

# Only pose-specific anchor recheck. Use independent evaluated point cache already produced by inspect.py.
for a in ('Idle','Walk','Run','Jump','Attack','Hit','Face'):
 p=np.load(A/f'positions_{a}_{si}.npy',mmap_mode='r');qs={j:np.load(A/f'positions_{a}_{j}.npy',mmap_mode='r') for j in list(roots)+list(teeth)}
 for i in range(len(p)):
  if i>0 and i%(20)==0:print(a,i,flush=True)
  bt=BVHTree.FromPolygons(p[i],f,all_triangles=True)
  for j,ix in roots.items():
   q=qs[j][i,ix[::3]];sg=[sign(bt,pt)*1000 for pt in q];ins=sum(inside(bt,pt) for pt in q)
   rec={'action':a,'frame':1+i/2,'part':objs[j].name,'signed_min_mm':min(sg),'root_inside_count':ins,'witnesses':len(q)};out.append(rec)
   if ins<3:issues.append(rec)
  for j,(tf,ix,socket_ids) in teeth.items():
   xx=qs[j][i];tb=BVHTree.FromPolygons(xx,tf,all_triangles=True);cross=bt.overlap(tb)
   rrt=xx[ix];depths=[sign(bt,pt)*1000 for pt in rrt[::4]];dist=float(np.linalg.norm(p[i,socket_ids]-rrt.mean(0),axis=1).min()*1000)
   rec={'action':a,'frame':1+i/2,'tooth':objs[j].name,'crossings':len(cross),'root_signed_min_mm':min(depths),'socket_distance_mm':dist}
   if not len(cross):
    witnesses=np.unique(np.r_[ix[::4],np.argmin(xx,axis=0),np.argmax(xx,axis=0)])
    nins=sum(inside(bt,xx[k]) for k in witnesses);rec['inside_count']=nins;rec['witnesses']=len(witnesses)
    if nins<len(witnesses):issues.append(dict(rec,reason='detached tooth robust parity'))
   if min(depths)>.10 or dist>19:issues.append(dict(rec,reason='socket support'))
   dental.append(rec)

print('COMPLETE','issues',len(issues),flush=True);json.dump({'rows':out,'dental':dental,'issues':issues},open(A/'root_anchors_source.json','w'),ensure_ascii=False,indent=1)
