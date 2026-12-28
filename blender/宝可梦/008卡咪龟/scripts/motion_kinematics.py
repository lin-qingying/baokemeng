"""Measure actual point travel in fixed world and rigid-carapace-local space, not pose-property magnitude."""
from pathlib import Path
import json,hashlib,numpy as np
D=Path(__file__).resolve().parents[1];root=D/'work'/'点缓存'/hashlib.sha256((D/'model.blend').read_bytes()).hexdigest();spec=json.loads((D/'technical'/'动作长度.json').read_text());x0={p.name.removesuffix('_中立.npz'):np.load(p)['p'] for p in root.glob('*_中立.npz')};S=x0['Shell'];ix=np.linspace(0,len(S)-1,40,dtype=int);ref=S[ix].astype('d');refc=ref.mean(0);ref-=refc;land={}
for k in ['Arm.L','Arm.R','Ear.L','Ear.R','Naris.L','Naris.R','Tail']:
 q=x0[k];tag=k
 if k.startswith('Arm.'):land[k]=(k,np.flatnonzero(abs(q[:,0])>=np.percentile(abs(q[:,0]),88)))
 elif k.startswith('Ear.'):land[k]=(k,np.flatnonzero(q[:,2]>=np.percentile(q[:,2],93)))
 elif k=='Tail':
  for a,b in [('Tail.Upper',(q[:,2]>.535)),('Tail.Lower',(q[:,1]>.425)&(q[:,2]>.31)&(q[:,2]<.395))]:land[a]=(k,np.flatnonzero(b))
 else:land[k]=(k,np.arange(len(q)))
out={}
for name,n in spec.items():
 n=2*(n-1)+1;dat={k:np.load(root/(k+'_'+name+'.npy'),mmap_mode='r') for k in set([q[0] for q in land.values()]+['Shell'])};traces={k:[] for k in land};wc=[]
 for j in range(n):
  ss=dat['Shell'][j][ix].astype('d');c=ss.mean(0);U,e,V=np.linalg.svd(ref.T@(ss-c));rot=U@V;wc.append(c)
  for k,(nm,ii) in land.items():p=dat[nm][j][ii].mean(0);traces[k].append((p-c)@rot.T+refc)
 q={};w=np.array(wc);q['shell_net_world_motion_m']=(w[-1]-w[0]).tolist();q['shell_peak_world_excursion_z_mm']=float((w[:,2].max()-w[:,2].min())*1000)
 for k,pt in traces.items():
  ds=(np.array(pt)-np.array(pt)[0])*1000;q[k]={'relative_to_shell_peak_travel_mm':float(np.linalg.norm(ds,axis=1).max()),'frontmost_delta_mm':float(-ds[:,1].min()),'backmost_delta_mm':float(ds[:,1].max()),'lowest_delta_mm':float(-ds[:,2].min()),'highest_delta_mm':float(ds[:,2].max())}
 out[name]=q
(D/'reports'/'七动作实物运动与刚壳相对行程.json').write_text(json.dumps({'scope':'由真实源网格计算。先用40个固定背甲点消除刚体旋转平移，再量掌端、耳尖、双卷、鼻；冷文件另有全表面逐点对应检验。','actions':out},ensure_ascii=False,indent=2));print('MOTION',[(n,round(v['Arm.L']['relative_to_shell_peak_travel_mm'],1),round(v['Tail.Upper']['relative_to_shell_peak_travel_mm'],1)) for n,v in out.items()])
