"""Check self-overlap of all animated closed volumes at each frame. Rest topology IDs match.
Rigidly transformed triangles remain disjoint; all deforming head, limbs and tail re-evaluated."""
from pathlib import Path
import sys, json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];rigreset(r);s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get()
obs=[o for o in s.objects if o.parent==r and o.name.startswith(('Head ·','Tail ·','Foot.','Flipper.'))];T={};sets={};hits={};frames=0
for o in obs:
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();T[o.name]=[tuple(z.vertices) for z in me.loop_triangles];sets[o.name]=[set(t) for t in T[o.name]];ev.to_mesh_clear()
for nm,end in SPECS.items():
 rigreset(r);r.animation_data.action=bpy.data.actions[nm]
 for f in range(1,end+1):
  s.frame_set(f);frames+=1
  for o in obs:
   ev=o.evaluated_get(dg);me=ev.to_mesh();vec=[v.co.copy() for v in me.vertices];ev.to_mesh_clear();bv=BVHTree.FromPolygons(vec,T[o.name],all_triangles=True);t=sets[o.name]
   bad=[(i,j) for i,j in bv.overlap(bv) if i<j and t[i].isdisjoint(t[j])]
   if bad:
    h=hits.setdefault(o.name,dict(frames=0,peak=0,examples=[]));h['frames']+=1;h['peak']=max(h['peak'],len(bad))
    if len(h['examples'])<10:h['examples'].append([nm,f,len(bad)])
out={'frames_per_mesh':frames,'tested_meshes':[o.name for o in obs],'excluded':'Rigid single-bone neck and shell checked once in topology.json; conformal gaze/naris/brow surfaces are intentionally open. Cross-object tests in clearance-native.json.','intersections':hits,'passed':not hits};(D/'reports'/'solid-animation.json').write_text(json.dumps(out,indent=2,ensure_ascii=False));print('SELF',out,flush=True)
