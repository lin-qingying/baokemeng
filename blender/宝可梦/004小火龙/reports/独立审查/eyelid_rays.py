import bpy,sys,math,json,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'004_new'/'动态二版'
mode=sys.argv[-1]
if mode=='source':bpy.ops.wm.open_mainfile(filepath=str(P/'models'/'model.blend'))
else:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=24;bpy.ops.import_scene.gltf(filepath=str(P/'exports'/'model.glb'),merge_vertices=False)
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];d=bpy.context.evaluated_depsgraph_get();tracks={t.name:t.strips[0].action for t in r.animation_data.nla_tracks};sk=next(o for o in s.objects if o.type=='MESH' and o.name.startswith('皮肤')); lids={o.name:o for o in s.objects if o.type=='MESH' and '眼睑' in o.name}
for t in r.animation_data.nla_tracks:t.mute=True
def reset():
 r.animation_data.action=None
 for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
 for k in ('blink_L','blink_R','mouth_seal'):
  if k in r:r[k]=0.
 s.frame_set(0);r.update_tag();bpy.context.view_layer.update();d.update()
def ge(o):
 e=o.evaluated_get(d);m=e.data;m.calc_loop_triangles();x=np.array([list(e.matrix_world@v.co) for v in m.vertices]);f=np.array([q.vertices[:] for q in m.loop_triangles]);mats=[m.materials[t.material_index].name for t in m.loop_triangles]
 return x,f,mats
def btree(x,f):return BVHTree.FromPolygons(x,f,all_triangles=True)
def geometry():
 g=ge(sk);b=btree(g[0],g[1]);lb={n:btree(*ge(o)[:2]) for n,o in lids.items()};return g,b,lb
reset();g0,bt0,lb0=geometry();x0,f,ms=g0
sel={}
for side,sg in [('L',1),('R',-1)]:
 inds=np.flatnonzero(np.array([('眼彩' in n or '眼缘' in n) for n in ms]) & (x0[f].mean(1)[:,0]*sg>0))
 bary=np.array([[.4,.3,.3],[.2,.6,.2],[.2,.2,.6]])
 sel[side]=[(fi,w) for fi in inds for w in bary]
def rays(g,b,lb,side,transform=None):
 sg=1 if side=='L' else -1;others={n:b for n,b in lb.items() if n.endswith(side)}
 results={}
 for ang in (5,28,54,82):
  v=Vector((sg*math.sin(math.radians(ang)),-math.cos(math.radians(ang)),.04)).normalized()
  if transform:v=transform@v
  visible=covered=nearcover=0
  for fi,w in sel[side]:
   target=Vector(w@g[0][g[1][fi]])
   p=target+v*.25
   hp,_,i,dist=b.ray_cast(p,-v)
   if hp is None or (hp-target).length>.00015:continue
   if '眼彩' not in g[2][i] and '眼缘' not in g[2][i]:continue
   visible+=1
   for tr in others.values():
    h,_,_,l=tr.ray_cast(p,-v)
    if h is not None:
     if l<dist-.00001:covered+=1;break
     if l<dist+.00003:nearcover+=1
  results[str(ang)]={'eye_surface_visible':visible,'physically_covered':covered,'not_covered':visible-covered,'nearcover':nearcover}
 return results
report={}
if mode=='source':
 for side in 'LR':
  for k in (0,.25,.5,.75,1):
   reset();r['blink_'+side]=k;r.update_tag();bpy.context.view_layer.update();d.update();g,b,lb=geometry()
   report[side+'_'+str(k)]=rays(g,b,lb,side)
 # check bilateral independently at full close
 reset();r['blink_L']=r['blink_R']=1.;r.update_tag();bpy.context.view_layer.update();d.update();g,b,lb=geometry();report['both']={side:rays(g,b,lb,side) for side in 'LR'}
else:
 for act,fr,side in [('Face',1,'L'),('Face',7,'L'),('Face',15,'R'),('Idle',22,'L'),('Idle',22,'R')]:
  reset();ac=tracks[act];r.animation_data.action=ac;fno=fr+float(ac.frame_range[0])-1.;s.frame_set(int(fno),subframe=fno%1);bpy.context.view_layer.update();d.update();g,b,lb=geometry();q=r.evaluated_get(d).pose.bones['Head'].matrix.to_quaternion() @ r.data.bones['Head'].matrix_local.to_quaternion().inverted()
  report[act+'_'+str(fr)+'_'+side]=rays(g,b,lb,side,q)
json.dump(report,open(A/('lid_rays_'+mode+'.json'),'w'),indent=1,ensure_ascii=False);print(json.dumps(report,indent=1),flush=True)
