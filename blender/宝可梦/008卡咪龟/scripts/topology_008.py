"""Rest fixed meshes, including genuine chain components and opposite directed half-edges after UV welding."""
import hashlib,json,numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D=Path(__file__).resolve().parents[1];cache=D/'work'/'点缓存'/hashlib.sha256((D/'model.blend').read_bytes()).hexdigest();ans={}
for p in sorted(cache.glob('*_中立.npz')):
 z=np.load(p);q=z['p'].astype('d');f=z['f'];tt=q[f];a=np.linalg.norm(np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]),axis=1)*.5;df=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]];E=np.sort(df,axis=1);uk,inv,co=np.unique(E,axis=0,return_inverse=True,return_counts=True);orient=np.bincount(inv,np.where(df[:,0]<df[:,1],1,-1));mx=coo_matrix((np.ones(len(uk)),(uk[:,0],uk[:,1])),shape=(len(q),len(q)));n,_=connected_components(mx,directed=False);v=float(np.einsum('ij,ij->',tt[:,0],np.cross(tt[:,1],tt[:,2]))/6)
 key=p.name.removesuffix('_中立.npz');ans[key]={'vertices':len(q),'edges':len(uk),'triangles':len(f),'components':n,'euler':len(q)-len(uk)+len(f),'non_two_sided_edges':int((co!=2).sum()),'inconsistent_winding_edges':int((orient!=0).sum()),'min_area_m2':float(a.min()),'signed_volume_m3':v}
 assert n==1 and (co==2).all() and (orient==0).all() and a.min()>0 and v>0,(key,ans[key])
assert len(ans)==21;print(sum(z['triangles'] for z in ans.values()),'connected closed surfaces',len(ans));(D/'reports'/'固定三角连通与定向拓扑.json').write_text(json.dumps(ans,ensure_ascii=False,indent=2))
