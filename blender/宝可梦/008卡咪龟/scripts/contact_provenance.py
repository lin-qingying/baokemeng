"""Document exactly which pieces of which rest surface may meet, including area fractions.
Every anatomical pair not listed is forbidden, and listed pairs are NOT exempt outside the listed surfaces."""
from pathlib import Path
import numpy as np,json,hashlib
D=Path(__file__).resolve().parents[1];ca=D/'work'/'点缓存'/hashlib.sha256((D/'model.blend').read_bytes()).hexdigest();zones=json.loads((D/'technical'/'局部解剖接合面域.json').read_text());layout={}
for p in ca.glob('*_中立.npz'):
 n=p.name.removesuffix('_中立.npz');z=np.load(p);x=z['p'].astype('d');f=z['f'];q=x[f];ar=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5;layout[n]=(q.mean(1),ar)
from contact_spec_008 import verify as verify_predeclared_contacts
assert verify_predeclared_contacts(zones)
res={}
for pair,m in zones.items():
 zz={}
 for n,inds in m.items():
  pts,ar=layout[n];p=pts[inds];zz[n]={'admissible_triangles':len(inds),'all_triangles':len(ar),'area_ratio':float(ar[inds].sum()/ar.sum()),'rest_centroid_xyz_bounds':[p.min(0).tolist(),p.max(0).tolist()]}
 res[pair]=zz
(D/'reports'/'局部结构接缝范围与面积占比.json').write_text(json.dumps({'predeclared_anatomical_interfaces':len(zones),'exact_predeclared_pair_set_verified':True,'policy':'未列的全部禁止。列出的两个结构也必须双方接触三角都在对应限域内；耳尖、云卷、面部、手掌、足掌不得借根部连接域穿入壳/头。自己的眼珠可完全滑进限制的小眼窝；另测闭眼颜料暴露、独立眼瞄准与睑边。','pairs':res},ensure_ascii=False,indent=2))
