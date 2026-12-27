"""Validate each plate's presentation pose too; attenuate a specific presentation as needed, never edit the cage."""
from pathlib import Path
p=Path(__file__).with_name('clearance.py');exec(compile(p.read_text().split('for nm,N in SPECS.items():')[0],str(p),'exec'))
from reference_pose import matched,fine_pose,blend_toward_rest
poses=json.loads((D/'reports'/'comparison_poses.json').read_text());assert len(poses)==8;out={}
for n,rec in poses.items():
 trials=[]
 for g in (1.,.95,.85,.7,.5,.25,0.):
  rigreset(r);s.frame_set(0);matched(r,n);fine_pose(r,n,rec['control_adjustments']);blend_toward_rest(r,g);bpy.context.view_layer.update();dg.update();tree={}
  for nm in solids:
   v,_=ev(parts[nm]);tree[nm]=BVHTree.FromPolygons(v.tolist(),sub[nm].tolist(),all_triangles=True)
  fail=[(a,b) for a,b in pairs if tree[a].overlap(tree[b])];trials.append([g,fail])
  if not fail:break
 assert not fail;rec['collision_safe_relative_strength']=g;out[n]={'trials':trials,'passes':True}
(D/'reports'/'comparison_poses.json').write_text(json.dumps(poses,indent=2));(D/'reports'/'presentation_clearance.json').write_text(json.dumps(out,indent=2,ensure_ascii=False));print('COMPARISON',[(n,z['collision_safe_relative_strength']) for n,z in poses.items()])
