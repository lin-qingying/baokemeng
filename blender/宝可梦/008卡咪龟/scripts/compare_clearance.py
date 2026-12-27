"""Validate every published presentation pose with V2 whole-component contact gate."""
from pathlib import Path
p=Path(__file__).with_name('contacts.py');exec(compile(p.read_text().split("if os.getenv('REST_ONLY')")[0],str(p),'exec'))
from reference_pose import matched,fine_pose,blend_toward_rest
poses=json.loads((D/'reports'/'comparison_poses.json').read_text());assert len(poses)==8;out={}
for n,rec in poses.items():
 trials=[]
 for g in (1.,.85,.70,.55,.40,.25,0.):
  viol.clear();details.clear()
  rigreset(r);s.frame_set(0);matched(r,n);fine_pose(r,n,rec['control_adjustments']);blend_toward_rest(r,g);bpy.context.view_layer.update()
  check('presentation:'+n);trials.append([g,sorted(viol)])
  if not viol:break
 assert not viol
 rec['collision_safe_relative_strength']=g
 out[n]={'trials':trials,'passes':True}
(D/'reports'/'comparison_poses.json').write_text(json.dumps(poses,indent=2));(D/'reports'/'presentation_clearance.json').write_text(json.dumps(out,indent=2,ensure_ascii=False));print('COMPARISON',[(n,z['collision_safe_relative_strength']) for n,z in poses.items()])
