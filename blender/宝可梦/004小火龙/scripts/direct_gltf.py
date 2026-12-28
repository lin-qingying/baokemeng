"""Second reader, independent of Blender's importer: parse embedded glTF binary,
evaluate every joint's TRS and inverse bind matrix, then linear-blend actual surface vertices
and compare the stored exact source point IDs at target time. Does not replace cold Blender check."""
from pathlib import Path
import struct,json,os,numpy as np
from scipy.spatial.transform import Rotation
R=Path(__file__).resolve().parents[1];b=(R/'exports/model.glb').read_bytes();l=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+l]);off=20+l+8;dt={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4',5122:'<i2',5120:'i1'};ncomp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16};C=R/'technical'/('半帧缓存'+os.getenv('CACHE_SUFFIX',''));P=R/'reports'/'运动检查';src=json.loads((P/'source-summary.json').read_text());nms=list(src['objects']);V=g['nodes'];K=len(V)
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];d=np.dtype(dt[a['componentType']]);c=ncomp[a['type']];return np.ndarray((a['count'],c),dtype=d,buffer=b,offset=off+v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d.itemsize*c),d.itemsize))
T=np.array([v.get('translation',[0,0,0]) for v in V],dtype=float);Q=np.array([v.get('rotation',[0,0,0,1]) for v in V],dtype=float);S=np.array([v.get('scale',[1,1,1]) for v in V],dtype=float);pr={ch:i for i,v in enumerate(V) for ch in v.get('children',[])}
depth=lambda i:0 if i not in pr else 1+depth(pr[i]);order=sorted(range(K),key=depth)
M={}
for i,v in enumerate(V):
 if 'mesh' not in v:continue
 nn=v['name'];sk=g['skins'][v['skin']];J=np.array(sk['joints']);I=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
 ps=[]
 for pp in g['meshes'][v['mesh']]['primitives']:
  at=pp['attributes'];r=acc(at['POSITION']);j=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);ids=acc(at['_SOURCE_ID']).ravel().astype('i');ps.append((r,j,w,ids))
 X=np.vstack([p[0] for p in ps]);j=np.vstack([p[1] for p in ps]);w=np.vstack([p[2] for p in ps]);ids=np.concatenate([p[3] for p in ps]);M[nn]=(J,I,np.c_[X,np.ones(len(X))],j,w,ids)
def mixed(A,B,q,quat):
 if not quat:return (1-q)*A+q*B
 ds=np.sum(A*B);C=B if ds>=0 else -B;ang=np.arccos(np.clip(abs(ds),-1,1))
 return ((1-q)*A+q*C) if ang<.0001 else (np.sin((1-q)*ang)*A+np.sin(q*ang)*C)/np.sin(ang)
res={}
for ac in g['animations']:
 name=ac['name'];focus=os.getenv('FOCUS')
 if focus and name not in focus.split(','):continue
 a=src['frame_counts'][name];refs={n:np.load(C/(name+'-'+str(nms.index(n))+'.npy'),mmap_mode='r') for n in M};sam=[(acc(p['input']).ravel(),acc(p['output'])) for p in ac['samplers']];base=min(t[0] for t,_ in sam);rr=[]
 for k0 in range(2*a-1):
  u=float(base)+k0/48.;te=T.copy();qu=Q.copy();sc=S.copy();by={'translation':te,'rotation':qu,'scale':sc}
  for ch in ac['channels']:
   t,x=sam[ch['sampler']];j=int(np.clip(np.searchsorted(t,u,side='right')-1,0,len(t)-1));p=ch['target']['path'];dst=ch['target']['node']
   by[p][dst]=x[j] if j==len(t)-1 else mixed(x[j],x[j+1],np.clip((u-t[j])/(t[j+1]-t[j]),0,1),p=='rotation')
  F=np.tile(np.eye(4),(K,1,1));F[:,:3,:3]=Rotation.from_quat(qu).as_matrix()*sc[:,None,:];F[:,:3,3]=te
  for j in order:
   if 'matrix' in V[j]:F[j]=np.array(V[j]['matrix']).reshape(4,4).T
   if j in pr:F[j]=F[pr[j]]@F[j]
  er={}
  for n,(J,I,X,j,w,ids) in M.items():
   z=F[J]@I;out=np.zeros((len(X),3))
   for hh in range(4):out+=np.einsum('nij,nj->ni',z[j[:,hh],:3,:],X)*w[:,hh,None]
   v=out[:,[0,2,1]]*np.array([1.,-1.,1.]);er[n]=float(np.max(np.linalg.norm(v-refs[n][k0,ids],axis=1))*1000)
  rr.append([1+k0/2,er])
 res[name]={'max_mm':max(v for _,x in rr for v in x.values()),'poses':len(rr),'frame_errors_mm':rr};print(name,res[name]['max_mm'],flush=True)
(P/'独立矩阵蒙皮半帧实测.json').write_text(json.dumps(res,ensure_ascii=False))
