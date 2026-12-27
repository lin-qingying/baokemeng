"""Compare nonadjacent-region clearance on every source and imported integer/half frame.
We check the exported positions on canonical source triangles, to avoid invalid collisions from duplicated
UV/material seam indices. The original runtime geometry is separately checked by bidirectional proximity.
"""
from pathlib import Path
import sys,struct
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get();rigreset(r);s.frame_set(0)
def geo(ob,template=False):
 ev=ob.evaluated_get(dg);me=ev.to_mesh();a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);a=a.reshape(-1,3);matrix=np.array(ev.matrix_world);a=(a@matrix[:3,:3].T+matrix[:3,3]).astype('f')
 if template:
  me.calc_loop_triangles();tri=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',tri);tri=tri.reshape(-1,3);labels=np.array([max([(g.weight,ob.vertex_groups[g.group].name) for g in v.groups])[1] for v in me.vertices]);res=(a,tri,labels)
 else:res=a
 ev.to_mesh_clear();return res
objects={o.name:o for o in s.objects if o.parent==r and o.type=='MESH' and o.name.startswith(('Skin ·','Tail flame','Claw.Hand','Finger.'))}
tm={n:geo(o,True) for n,o in objects.items()};bi=next(n for n in tm if n.startswith('Skin ·'));fi=next(n for n in tm if n.startswith('Tail flame'))
regions={};bp,bt,bl=tm[bi]
def sub(name,mask):
 reg=bt[mask[bt].all(1)];regions[name]=(bi,reg)
sub('Head/body',np.isin(bl,['Hips','Spine','Chest','Neck','Head','Jaw']));sub('Legs',np.char.find(bl,'Leg.')>=0);sub('Tail proximal',np.isin(bl,['Tail.01','Tail.02','Tail.03','Tail.04']));sub('Forearms',np.char.startswith(bl,'Lower.Arm.'))
for n,(x,tri,lab) in tm.items():
 if n not in [bi]:regions[n]=(n,tri)
pairs=[(n,v) for n in tm if n.startswith(('Claw.Hand','Finger.')) for v in ['Head/body','Legs','Tail proximal']]+[(fi,v) for v in ['Head/body','Legs','Tail proximal','Forearms']+list(n for n in tm if n.startswith(('Claw.Hand','Finger.')))]
comps={k:[set(t) for t in tm[k][1]] for k in [bi,fi]};rawobj=objects.copy();maps={n:np.arange(len(vs)) for n,(vs,_,_) in tm.items()};counts={};hits=[]
def scan(src,frame_local):
 totals={};vmax=0
 for n,N in SPECS.items():
  frame_local(n)
  ntested=0;peak=0;pairpeak=0
  for f in np.arange(1,N+.25,.5):
   fr=f+offset;fi0=math.floor(fr);s.frame_set(fi0,subframe=float(fr-fi0));dg.update()
   ar={k:geo(o)[maps[k]] for k,o in objects.items()}
   for k in [bi,fi]:
    tri=tm[k][1];tree=BVHTree.FromPolygons(ar[k].tolist(),tri.tolist(),all_triangles=True);bad=sum(1 for i,j in tree.overlap(tree) if i<j and comps[k][i].isdisjoint(comps[k][j]));peak=max(peak,bad)
    if bad:hits.append([src,n,float(f),k,bad])
   gb={};trees={}
   for k,(nr,ts) in regions.items():
    xyz=ar[nr];flat=xyz[ts.reshape(-1)];gb[k]=[flat.min(0),flat.max(0)]
   for a,b in pairs:
    if np.any(gb[a][0]>gb[b][1]) or np.any(gb[b][0]>gb[a][1]):continue
    for k in [a,b]:
     if k not in trees:
      nr,ts=regions[k];trees[k]=BVHTree.FromPolygons(ar[nr].tolist(),ts.tolist(),all_triangles=True)
    h=len(trees[a].overlap(trees[b]));pairpeak=max(pairpeak,h)
    if h:hits.append([src,n,float(f),a,b,h])
   ntested+=1
  totals[n]={'integer_and_half_frames':ntested,'skin_and_flame_self_crossings_peak':peak,'nonadjacent_pairs_peak':pairpeak}
 counts[src]=totals
def select(n):rigreset(r);r.animation_data.action=bpy.data.actions[n]
offset=0.;scan('source',select)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'charmeleon.glb'));s=bpy.context.scene;r=next(o for o in s.objects if o.type=='ARMATURE');s.render.fps=24
ids=[x for x in [r]+[o.data.shape_keys for o in s.objects if o.type=='MESH' and o.data.shape_keys] if x.animation_data]
for x in ids:
 x.animation_data.action=None
 for track in x.animation_data.nla_tracks:track.mute=True
for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
for o in s.objects:
 if o.type=='MESH' and o.data.shape_keys:
  for k in o.data.shape_keys.key_blocks:k.value=0
s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get();dg.update();objects={n:bpy.data.objects[n] for n in tm}
for k,o in objects.items():
 xx=geo(o);tree=KDTree(len(xx))
 for i,v in enumerate(xx):tree.insert(v,i)
 tree.balance();maps[k]=np.array([tree.find(v)[1] for v in tm[k][0]])
def read(n):
 global offset
 for x in ids:x.animation_data.action=next(t.strips[0].action for t in x.animation_data.nla_tracks if t.name==n)
 offset=r.animation_data.action.frame_range[0]-1.
scan('glb_reimport',read)
rep={'passed':not hits,'clips':counts,'sample_count_per_source':sum(z['integer_and_half_frames'] for z in counts['source'].values()),'nonadjacent_region_pairs_per_sample':len(pairs),'collision_hits':hits,'method':'actual evaluated triangles, canonical welded adjacency for GLB; both body skin and flame checked against self; hand claws & fingers vs core and legs, flame vs proximal tail, body and hands; deliberate attachments and mouth interior excluded from cross-part test.'}
(D/'reports'/'runtime_motion.json').write_text(json.dumps(rep,indent=2));print('HALF FRAME',rep['passed'],rep['sample_count_per_source'],hits[:20],flush=True);assert rep['passed']
