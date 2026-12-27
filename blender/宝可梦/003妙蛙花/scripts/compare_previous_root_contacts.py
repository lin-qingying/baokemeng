"""Compare current and an explicitly supplied archived earlier source with one checker.
blender -b -t 2 -P scripts/compare_previous_root_contacts.py -- /path/to/old/model.blend
Does not modify either .blend. R12 archive is external, as is V1.
"""
from pathlib import Path
import hashlib,json,sys
D=Path(__file__).resolve().parents[1]
p=D/'scripts/clearance.py'
# Reuse the exact geometric sample function without starting the full actions at import.
exec(compile(p.read_text().split("is_trial='--source-only'")[0],str(p),'exec'))
assert '--' in sys.argv
previous=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out={}
for key,path in [('previous_R12',previous),('current',D/'model.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(path));r=bpy.data.objects['Creature.Rig'];reset(r)
 a,s,e=sample();out[key]={'source_blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'intersections':a,'leaf_leaf_pairs_outside_radius':sum(x for k,x in a.items() if k.count('Leaf.')==2),'petal_petal_pairs_outside_radius':sum(x for k,x in a.items() if k.count('Petal.')==2)}
out['method']='One neutral evaluated source sample each; same checker, both leaf triangle centroids outside .33m stalk-bone cross-sectional radius, .255m petal radius.'
out['checker_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
(D/'reports'/'leaf-root-comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('ROOT_PAIR_COMPARISON',json.dumps(out,ensure_ascii=False),flush=True)
