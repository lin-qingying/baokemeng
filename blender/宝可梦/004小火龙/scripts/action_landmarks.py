"""Real surface landmarks in each clip, not assumed IK goals. Positions relative to
authored Root horizontal travel; support-height statistics are separate."""
from pathlib import Path
import numpy as np,json,os
R=Path(__file__).resolve().parents[1];P=R/'reports';T=R/'technical';C=T/('半帧缓存'+os.getenv('CACHE_SUFFIX',''));q=json.load(open(P/'运动检查/source-summary.json'));j=next(i for i,n in enumerate(q['objects']) if n.startswith('皮肤'));x=np.load(C/(str(j)+'-rest.npy'));G=json.load(open(T/'地面目标与实测.json'));X,Y,Z=x.T
vtx={'颅顶上半区':np.flatnonzero(Z>.525),'左腕掌外部':np.flatnonzero((X>.173)&(Z>.171)&(Z<.325)),'右腕掌外部':np.flatnonzero((X<-.173)&(Z>.171)&(Z<.325)),'尾部远段':np.flatnonzero((Y>.30)&(Z<.38))}
res={'定义':'按同一源点编号跟踪实际蒙皮顶点群平均值，不是只报骨数或控制目标。相对整体水平 Root 平移；X横向、Y前后、Z高。跳跃数据包含实际向上的根运动。','每区域中立点数':{n:len(ii) for n,ii in vtx.items()},'动作':{}}
for ac in q['frame_counts']:
 f=np.load(C/(ac+'-'+str(j)+'.npy'),mmap_mode='r');fr=np.arange(len(f))/2+1;rootY=np.interp(fr,[v['frame'] for v in G[ac]],[v['root_y'] for v in G[ac]]);rg={}
 for n,ii in vtx.items():
  pos=f[:,ii,:].mean(1);pos[:,1]-=rootY;rg[n]={'三轴峰间跨度毫米':np.round(1000*np.ptp(pos,axis=0),4).tolist(),'最前与最后所在帧':[float(fr[pos[:,1].argmin()]),float(fr[pos[:,1].argmax()])]}
 res['动作'][ac]=rg
(P/'动作真实表面地标跨度.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print(res['动作']['Attack'],flush=True)
