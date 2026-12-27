"""Test evaluated triangles for all six clips, both native rig and GLB readback.
Natural insertions at the shoulders, hips and base of the tail are intentionally retained."""
from pathlib import Path
import sys,os,itertools,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
runtime=bool(os.environ.get('CHECK_GLB'))
if runtime:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'squirtle.glb'))
s=bpy.context.scene;s.render.fps=24;r=next(o for o in s.objects if o.type=='ARMATURE')
if runtime:
 for t in r.animation_data.nla_tracks:t.mute=True
 r.animation_data.action=None
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
else:rigreset(r)
s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get()
ids={'Head':'Head · sculpted mouth pocket','Shell':'Shell · carapace rim and plastron','Tail':'Tail · rolled water curl',**{k+'.'+si:n+'.'+si for k,n in [('Arm','Flipper.Arm'),('Foot','Foot.Leg')] for si in 'LR'}}
obs={k:bpy.data.objects[oid] for k,oid in ids.items()}
def geom(o,full=False):
 e=o.evaluated_get(dg);me=e.to_mesh();x=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',x);x=x.reshape(-1,3)
 if full:
  me.calc_loop_triangles();tr=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',tr);tr=tr.reshape(-1,3);lab=[max([(g.weight,o.vertex_groups[g.group].name) for g in v.groups]+[(-1,'')])[1] for v in me.vertices];res=x,tr,np.array(lab)
 else:res=x
 e.to_mesh_clear();return res
data={k:geom(o,True) for k,o in obs.items()};regions={}
def region(n,k,sel):
 xyz,tr,lab=data[k];tt=tr[sel[tr].all(axis=1)];ii,flat=np.unique(tt,return_inverse=True);regions[n]=(k,ii,flat.reshape(-1,3));assert len(tt)>4
for k,(x,tr,l) in data.items():
 region(k,k,np.ones(len(x),bool))
 if k.startswith('Arm'):region('Paddle.'+k[-1],k,np.char.startswith(l,'End.')|np.char.startswith(l,'Lower.'))
 if k.startswith('Foot'):region('Sole.'+k[-1],k,x[:,2]<.057)
 if k=='Tail':region('RolledEnd',k,np.isin(l,['Tail.04','Tail.05']))
pairs=[('Paddle.'+sd,'Shell') for sd in 'LR']+[('Sole.'+sd,'Shell') for sd in 'LR']+[('RolledEnd','Shell'),('Foot.L','Foot.R'),('Arm.L','Arm.R'),('Head','RolledEnd')]
for sd in 'LR':
 pairs.extend([('Arm.'+sd,'Head'),('Paddle.'+sd,'Tail'),('Foot.'+sd,'RolledEnd'),*[(('Arm.'+sd),('Foot.'+qq)) for qq in 'LR']])
regions={n:spec for n,spec in regions.items() if n in set(z for pair in pairs for z in pair)}
frames=0;hit={};grounds={};inactive=[];clear=[]
for nm,last in SPECS.items():
 if runtime:
  a=next(t for t in r.animation_data.nla_tracks if t.name==nm).strips[0].action;r.animation_data.action=a;offset=int(round(a.frame_range[0]))-1
 else:
  rigreset(r);r.animation_data.action=bpy.data.actions[nm];offset=0
 extrema=[];moved=0.
 for f in range(1,last+1):
  s.frame_set(f+offset);xyz={k:geom(ob) for k,ob in obs.items()};bounding={};trees={};frames+=1
  for n,(k,ii,tt) in regions.items():
   xx=xyz[k][ii];bounding[n]=(xx.min(0),xx.max(0));trees[n]=None
  def tree(n):
   if trees[n] is None:
    k,ii,tt=regions[n];trees[n]=BVHTree.FromPolygons(xyz[k][ii].tolist(),tt.tolist(),all_triangles=True)
   return trees[n]
  for n,m in pairs:
   ba,bb=bounding[n],bounding[m]
   if (ba[0]>bb[1]).any() or (bb[0]>ba[1]).any():continue
   over=tree(n).overlap(tree(m))
   if over:
    row=hit.setdefault(n+' / '+m,{'frames':0,'peak_intersecting_triangle_pairs':0,'examples':[]});row['frames']+=1;row['peak_intersecting_triangle_pairs']=max(row['peak_intersecting_triangle_pairs'],len(over))
    if len(row['examples'])<12:row['examples'].append((nm,f,len(over)))
  extrema.append(float(min(xyz['Foot.L'][:,2].min(),xyz['Foot.R'][:,2].min())));moved=max(moved,max(float(np.linalg.norm(xxx-data[k][0],axis=1).max()) for k,xxx in xyz.items()))
 grounds[nm]={'sole_min_m':min(extrema),'sole_peak_m':max(extrema),'peak_vertex_displacement_m':moved}
 if moved<.001:inactive.append(nm)
out={'roundtrip_GLB':runtime,'frames':frames,'checks_per_frame':len(pairs),'regions':list(regions),'pairs':pairs,'intersections':hit,'foot_contact':grounds,'inactive_clips':inactive,'method':'Exact evaluated triangle/BVH intersections of named exposed regions; natural socket/neck and tail-base insertions intentionally excluded; contact check is global sole min.','passed':not hit and not inactive and min(x['sole_min_m'] for x in grounds.values())>-.0008}
(D/'reports'/('clearance-runtime.json' if runtime else 'clearance-native.json')).write_text(json.dumps(out,indent=2));print('POSE CHECK',out['passed'],hit,grounds,flush=True)
