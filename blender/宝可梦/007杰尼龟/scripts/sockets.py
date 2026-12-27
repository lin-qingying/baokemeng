"""Positive connectivity test: rigged appendages must stay seated during every frame."""
import sys,itertools,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree as BVH
reimport=bool(os.getenv('CHECK_GLB'))
if reimport:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'squirtle.glb'))
s=bpy.context.scene;s.render.fps=24;r=bpy.data.objects['Creature.Rig']
if reimport:
 for t in r.animation_data.nla_tracks:t.mute=True
 r.animation_data.action=None
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
else:rigreset(r)
s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get()
objs={k:bpy.data.objects[n] for k,n in [('shell','Shell · carapace rim and plastron'),('head','Head · sculpted mouth pocket'),('neck','Neck · collar'),('tail','Tail · rolled water curl')]+[(k+'-'+sd,m+'.'+sd) for k,m in [('arm','Flipper.Arm'),('leg','Foot.Leg')] for sd in 'LR']}
pairs=[('shell',k+'-'+sd) for k in ['arm','leg'] for sd in 'LR']+[('neck','shell'),('neck','head'),('shell','tail')]
records={str(a+'/'+b):{'touch_frames':0,'containment_frames':0,'separated_frames':0,'max_gap_m':0.,'examples':[]} for a,b in pairs};frames=0
for nm,last in SPECS.items():
 if reimport:
  act=next(t for t in r.animation_data.nla_tracks if t.name==nm).strips[0].action;r.animation_data.action=act;offset=int(round(act.frame_range[0]))-1
 else:rigreset(r);r.animation_data.action=bpy.data.actions[nm];offset=0
 for f in range(1,last+1):
  s.frame_set(f+offset);frames+=1;trees={k:BVH.FromObject(o,dg) for k,o in objs.items()}
  for a,b in pairs:
   rec=records[a+'/'+b]
   if trees[a].overlap(trees[b]):rec['touch_frames']+=1;continue
   # If an entire socket is inside, closest signed normal on the closed other solid is nonpositive.
   ev=objs[b].evaluated_get(dg);me=ev.to_mesh();inward=False;minimum=1
   for v in me.vertices:
    pos,no,_,dist=trees[a].find_nearest(v.co);minimum=min(minimum,dist)
    if (v.co-pos).dot(no)<=0:inward=True;break
   ev.to_mesh_clear()
   if inward:rec['containment_frames']+=1;continue
   rec['separated_frames']+=1;rec['max_gap_m']=max(rec['max_gap_m'],minimum)
   if len(rec['examples'])<6:rec['examples'].append((nm,f,minimum))
out=dict(frames=frames,pairs=records,passed=all(v['separated_frames']==0 for v in records.values()));(D/'reports'/('sockets-runtime.json' if reimport else 'sockets-native.json')).write_text(json.dumps(out,indent=2));print('SOCKETS',out,flush=True)
