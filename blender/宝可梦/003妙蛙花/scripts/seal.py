from pathlib import Path
from PIL import Image
import json,hashlib
D=Path(__file__).resolve().parents[1];P=D/'exports'/'venusaur_deform.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda n:json.loads((D/'reports'/(n+'.json')).read_text())
s=sha(D/'model.blend');g=sha(P)
for n in ['roundtrip','motion','proportions','evaluated_topology','clearance','self_intersection','comparison-cameras']:
 z=read(n);assert z['source_blend_sha256']==s,n
 if 'glb_sha256'in z:assert z['glb_sha256']==g,n
 if 'passed'in z:assert z['passed'],n
 if 'checker_sha256'in z:
  mapn={'roundtrip':'verify','motion':'motion_checks','clearance':'clearance','self_intersection':'self_intersection'}
  assert z['checker_sha256']==sha(D/'scripts'/(mapn[n]+'.py')),n
assert sum(map(len,read('roundtrip')['pose_distance_per_frame'].values()))==190
q=read('leaf-root-comparison');assert q['current']['source_blend_sha256']==s;assert q['previous_R12']['source_blend_sha256']=='6d2ca610ea7ffede4cb5f10eaa2403c5686ec3bed104577b1f89eb2d343de0e1';assert q['checker_sha256']==sha(D/'scripts/clearance.py');assert q['current']['leaf_leaf_pairs_outside_radius']==0 and q['current']['petal_petal_pairs_outside_radius']==0
frozen=json.loads((D/'references/v1-frozen-renders/camera-source.json').read_text());assert frozen['source_blend_sha256']=='129f28a0af5a0182f8bc835592b618357d7b33115949baafc680e713c76843fd';assert frozen['camera_specs_az_el']==read('comparison-cameras')['camera_specs_az_el']
early=json.loads((D/'references/v2-r10-review-samples/camera-source.json').read_text());assert early['camera_specs_az_el']==read('comparison-cameras')['camera_specs_az_el']
for n in ['妙蛙花_二次实体返工前后_同机位精修','妙蛙花_V1与V2_同机位四视图','妙蛙花_HOME与立绘及授权参考_轮廓叠图','妙蛙花_真实3D图鉴实机_多角对照','妙蛙花_五官叶缘及四肢_精修细节','妙蛙花_V2四视图','妙蛙花_V2六动作验证']:
 p=D/'renders'/(n+'.png');assert p.exists()
for p in sorted((D/'renders').glob('*.png')):
 with Image.open(p) as im:im.verify()
f=D/'reports'/'sha256.json';parts={i.relative_to(D).as_posix():{'sha256':sha(i),'bytes':i.stat().st_size} for i in sorted(D.rglob('*')) if i.is_file() and i!=f};f.write_text(json.dumps({'asset':'003 Venusaur V2','source_blend_sha256':s,'runtime_glb_sha256':g,'frozen_V1_blend_sha256':frozen['source_blend_sha256'],'validation':'Every final source/GLB and checker receipt tied to hashes; all actual delivered render files decoded, archive will be verified byte by byte. V1 model is not included.','files':parts},ensure_ascii=False,indent=2))
print('SEALED V2',len(parts),s,g)
