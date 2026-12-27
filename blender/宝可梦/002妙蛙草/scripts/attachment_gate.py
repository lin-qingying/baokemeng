"""Check deliberate skin attachment/overlap throughout actual integer action frames.
Not a claim that inter-object intentional contacts are zero; the head/body/ear/teeth
are overlapping constructed shells. Self-collision gate is a separate test.
"""
import sys,bpy,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from geometry import *;from motion import reset,SPECS
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Creature.Rig'];s=bpy.context.scene
pairs=[('Head.Cranium','Body.Continuous'),('Head.Cranium','Ear.Shell.L'),('Head.Cranium','Ear.Shell.R'),('Head.Cranium','Fang.L'),('Head.Cranium','Fang.R')]
names=sorted({k for pair in pairs for k in pair});metrics={}
def tree(o):
 ev=bpy.data.objects[o].evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.data;m.calc_loop_triangles();return BVHTree.FromPolygons([v.co for v in m.vertices],[tuple(t.vertices) for t in m.loop_triangles],all_triangles=True)
for nm,end in [('Neutral',0),*SPECS.items()]:
 reset(r)
 if end:r.animation_data.action=bpy.data.actions[nm]
 result={}
 for f in range(1,end+1) if end else [0]:
  s.frame_set(f);trees={n:tree(n) for n in names}
  for a,b in pairs:
   key=a+' / '+b;n=len(trees[a].overlap(trees[b]))
   item=result.setdefault(key,{'minimum':n,'maximum':n,'zero_frames':[]});item['minimum']=min(item['minimum'],n);item['maximum']=max(item['maximum'],n)
   if n==0:item['zero_frames'].append(f)
 metrics[nm]=result;print(nm,{k:(v['minimum'],len(v['zero_frames'])) for k,v in result.items()},flush=True)
res={'method':'BVH evaluated non-neighboring shell overlap between deliberate interfaces. Positive overlap checks attachment contact, not perfect tangent continuity, not no inter-object intersections. Fully contained objects would require separate visual/containment review.','frames':sum([1,*SPECS.values()]),'pairs':metrics}
res['passed']=all(not v['zero_frames'] for d in metrics.values() for v in d.values())
(D/'reports'/'attachment_contact_gate.json').write_text(json.dumps(res,indent=2));print('ATTACHMENT CONTACT',res['passed'],flush=True)
if not res['passed']:raise RuntimeError('At least one shell interface has no triangle overlap; inspect actual contact.')
