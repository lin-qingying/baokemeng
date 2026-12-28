"""Locate extreme source-surface edge stretch ratios instead of hiding a single global number.
Exclude submillimetre edges from strain ratios. No collision tests/geometry are masked."""
from pathlib import Path
import numpy as np,json,os
R=Path(__file__).resolve().parents[1];P=R/'reports';C=R/'technical'/('半帧缓存'+os.getenv('CACHE_SUFFIX',''));m=json.load(open(P/'运动检查/source-summary.json'));out={}
for j,(name,_) in enumerate(m['objects'].items()):
 x=np.load(C/(str(j)+'-rest.npy'));f=np.load(C/(str(j)+'-tri.npy'));e=np.unique(np.sort(np.vstack((f[:,:2],f[:,1:],f[:,[2,0]])),axis=1),axis=0);L=np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1);e=e[L>.001];L=L[L>.001];rr={'最小比':1.,'最大比':1.}
 if not len(e):out[name]={'注':'所有边均短于1 mm；不作该比值统计。'};continue
 for ac,frames in m['frame_counts'].items():
  v=np.load(C/(ac+'-'+str(j)+'.npy'),mmap_mode='r')
  for k in range(len(v)):
   a=v[k];q=np.linalg.norm(a[e[:,0]]-a[e[:,1]],axis=1)/L;mn,mx=np.argmin(q),np.argmax(q)
   for nm,ii,func in [('最小比',mn,min),('最大比',mx,max)]:
    val=float(q[ii])
    if func(val,rr[nm])==val and val!=rr[nm]:rr[nm]=val;rr[nm+'位置']={'动作':ac,'帧':1+k/2,'中立边长毫米':float(L[ii])*1000,'中立边中心米':x[e[ii]].mean(0).tolist(),'边点编号':e[ii].tolist()}
 out[name]=rr
(P/'局部形变极值与实际位置.json').write_text(json.dumps({'范围':'每条中立长度>1 mm的真实边；报告并定位比值，不将其作为主观美术通过依据。','网格':out},ensure_ascii=False,indent=2))
print(sorted([(r['最大比'],s,r['最大比位置']) for s,r in out.items() if '最大比位置' in r],reverse=True)[:2],flush=True)
