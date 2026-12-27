"""File inventory & acceptance evidence for a single asset revision. Does not hash itself recursively."""
from pathlib import Path
import hashlib,json
from PIL import Image
D=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):return json.loads((D/'reports'/(n+'.json')).read_text())
r,m,pro=map(read,['roundtrip','motion','proportions']);s=sha(D/'model.blend');g=sha(D/'exports/venusaur_deform.glb')
assert r['source_blend_sha256']==m['source_blend_sha256']==pro['source_blend_sha256']==s and r['glb_sha256']==g and r['passed']
tp=read('evaluated_topology');assert tp['passed'] and tp['source_blend_sha256']==s
cp=read('clearance');assert cp['passed'] and cp['source_blend_sha256']==s and cp['glb_sha256']==g and cp['checker_sha256']==sha(D/'scripts/clearance.py')
assert r['checker_sha256']==sha(D/'scripts/verify.py') and m['checker_sha256']==sha(D/'scripts/motion_checks.py')
expected=['front','side','rear','three-quarter','ref-home','ref-bandai-1','ref-bandai-2','ref-bandai-3','ref-unite','ref-xy-rear']+['pose-'+a.lower() for a in r['animations']]
for f in expected+['comparison','turnaround','actions','official-study','clearance-check']:
 p=D/'renders'/(f+'.png')
 with Image.open(p) as im:im.verify()
f=D/'reports'/'sha256.json';inventory={p.relative_to(D).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(D.rglob('*')) if p.is_file() and p!=f}
f.write_text(json.dumps({'asset':'003 Venusaur standard male','source_blend_sha256':s,'runtime_glb_sha256':g,'validation':'GLB & complete source identity checked against independent test receivers; all raw renders and sheets decoded. This inventory does not hash itself.','files':inventory},ensure_ascii=False,indent=2))
print('SEALED', len(inventory),s,g)
