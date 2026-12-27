"""Evaluate leaf vs anatomy surface intersections throughout all six real animations.
Uses triangulated, skinned mesh coordinates independently in the saved .blend and fresh GLB import.
Also requires the leaf roots to stay in contact with the stalk and both ears to stay attached to the skull.
Checks integer frames and between-frame midpoint samples to catch interpolation collisions.
"""
from pathlib import Path
import bpy,json,hashlib,math,sys,time
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parents[1]
P=D/'exports'/'venusaur_deform.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
LEAVES=['Bloom · Leaf.%02d'%i for i in range(1,7)]
EARS=['Ear · pinna.L','Ear · pinna.R']
HEAD='Head · broad maxilla';BODY='Body · continuous shoulder hip and feet';STEM='Bloom · tapered barrel trunk'
LIDS=['Eye.Lid.L','Eye.Lid.R','Eye.Shadow.L','Eye.Shadow.R','Eye · iris and sclera.L','Eye · iris and sclera.R']
PETALS=['Bloom · Petal.%02d'%i for i in range(1,7)]
SKIN=[HEAD,BODY]+EARS+LIDS+PETALS
# Both source and export independently generate their own evaluated coordinates and triangulation.
def tree(name,dg):
 o=bpy.data.objects[name];assert not o.hide_render,name
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
 p=np.empty((len(me.vertices),3),dtype=np.float32);me.vertices.foreach_get('co',p.reshape(-1))
 w=np.array(ev.matrix_world,dtype=np.float32);p=p@w[:3,:3].T+w[:3,3]
 fs=np.empty((len(me.loop_triangles),3),dtype=np.int32);me.loop_triangles.foreach_get('vertices',fs.reshape(-1))
 ev.to_mesh_clear()
 return BVHTree.FromPolygons(p.tolist(),fs.tolist(),all_triangles=True,epsilon=0.0),p.min(axis=0),p.max(axis=0)
def pairs(a,b):
 if np.any(a[1]>b[2]) or np.any(b[1]>a[2]):return 0
 return len(a[0].overlap(b[0]))
def sample():
 dg=bpy.context.evaluated_depsgraph_get()
 T={name:tree(name,dg) for name in LEAVES+SKIN+[STEM]}
 bad={f'{a} <> {b}':n for a in LEAVES for b in SKIN if (n:=pairs(T[a],T[b]))}
 stem={n:pairs(T[n],T[STEM]) for n in LEAVES}
 ears={n:pairs(T[n],T[HEAD]) for n in EARS}
 return bad,stem,ears
def reset(r):
 r.animation_data.action=None
 for tr in r.animation_data.nla_tracks:tr.mute=True
 for pb in r.pose.bones:pb.matrix_basis=Matrix.Identity(4)
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
def run(r,export):
 reset(r);sc=bpy.context.scene;bad,stem,ear=sample();rest={'leaf_anatomy_intersections':bad,'leaf_stalk_contacts':stem,'ear_skull_contacts':ear}
 if bad or min(stem.values())==0 or min(ear.values())==0:print('REST_FAIL',rest,flush=True)
 stats={};fail=[]
 for n in ['Idle','Walk','Run','Jump','Attack','Hit']:
  a=bpy.data.actions[n+('_Creature.Rig' if export else '')];r.animation_data.action=a;end=float(a.frame_range[1]);frames=np.arange(1,end+.01,.5);worst=0;ms=1e9;me=1e9;samples=0
  for f in frames:
   sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update();bad,s,e=sample();samples+=1
   ct=sum(bad.values());worst=max(ct,worst);ms=min(ms,min(s.values()));me=min(me,min(e.values()))
   if bad or min(s.values())==0 or min(e.values())==0:fail.append({'action':n,'frame':float(f),'leaf_anatomy_intersections':bad,'stalk_contacts':s,'ear_contacts':e})
  stats[n]={'integer_frames':int(end),'midpoint_frames':len(frames)-int(end),'samples':samples,'worst_leaf_anatomy_and_petal_triangle_pair_intersections':worst,'min_leaf_stalk_triangle_pairs':ms,'min_ear_skull_triangle_pairs':me}
  print('GLB' if export else 'BLEND',n,stats[n],flush=True)
 return {'rest':rest,'actions':stats,'fails':fail,'passed':not fail and not rest['leaf_anatomy_intersections'] and min(rest['leaf_stalk_contacts'].values())>0 and min(rest['ear_skull_contacts'].values())>0}
is_trial='--source-only' in sys.argv
source=Path(sys.argv[-1]).resolve() if is_trial else D/'model.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));r=bpy.data.objects['Creature.Rig'];src=run(r,False)
if is_trial:
 print('TRIAL',json.dumps(src,ensure_ascii=False),flush=True);sys.exit(0 if src['passed'] else 2)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(P));runtime=run(bpy.data.objects['Creature.Rig'],True)
rep={'source_blend_sha256':sha(D/'model.blend'),'glb_sha256':sha(P),'checker_sha256':sha(Path(__file__)),'method':'BVHTree overlap on evaluated triangle surfaces in world space; 6 leaves vs skull, torso, two ears, two eyes and four eyelid/line meshes, plus all six upper flower petals. Positive contacts to stalk and between each ear/skull intentionally expected. This detects surface crossings at integer and half-frame time samples, not a continuous collision proof for arbitrary poses.','blend':src,'glb':runtime,'passed':bool(src['passed'] and runtime['passed'])}
(D/'reports'/'clearance.json').write_text(json.dumps(rep,indent=2,ensure_ascii=False))
print('CLEARANCE',rep['passed'],flush=True);assert rep['passed']
