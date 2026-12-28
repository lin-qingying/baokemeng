import numpy as np,json
from pathlib import Path
A=Path(__file__).parent
r=json.load(open(A/'source_audit.json'))
shell=np.load(A/'neutral_Shell.npz')['x'];idx=np.linspace(0,len(shell)-1,100,dtype=int);ref=shell[idx].astype('d');rcenter=ref.mean(0);rc=ref-rcenter
data={};rest={}
for n in ['Arm.L','Arm.R','Ear.L','Ear.R','Naris.L','Naris.R','Tail','Head']:
 v=np.load(A/f'neutral_{n}.npz')['x'];rest[n]=v
 if n.startswith('Arm.'):
  sg=1 if n.endswith('L') else -1;mask=sg*v[:,0]>np.quantile(sg*v[:,0],.86)
 elif n.startswith('Ear.'):mask=v[:,2]>np.quantile(v[:,2],.90)
 elif n=='Tail':mask=v[:,2]>np.quantile(v[:,2],.87)
 elif n=='Head':mask=v[:,2]>np.quantile(v[:,2],.84)
 else:mask=np.ones(len(v),bool)
 data[n]=mask
out={'parts':{n:int(m.sum()) for n,m in data.items()},'actions':{}}
for ac,rows in r['frames'].items():
 sh=np.load(A/f'{ac}_Shell.npy',mmap_mode='r')[:,idx].astype('d');q=sh.mean(1);diff=sh-q[:,None,:];R=[]
 for f in diff:
  U,S,V=np.linalg.svd(rc.T@f);rot=U@V
  if np.linalg.det(rot)<0:U[:,-1]*=-1;rot=U@V
  R.append(rot)
 R=np.asarray(R)
 ground=np.array([[p['foot'][s]['z'] for s in 'LR'] for p in rows])*1000;plant=np.array([[p['foot'][s]['plant'] for s in 'LR'] for p in rows])*1000;fr=np.array([p['f'] for p in rows])
 rr={'duration_sec':float((fr[-1]-fr[0])/24),'net_shell_translation_mm':((q[-1]-q[0])*1000).tolist(),'max_dual_air_mm':float(ground.min(1).max()),'dual_air_over1mm_frames':fr[ground.min(1)>1].tolist(),'min_ground_mm':float(ground.min()),'foot_net_translation_mm':(plant[-1]-plant[0]).tolist(),'foot_max_horizontal_stance_slip_mm':{},'relative_regions':{}}
 for side,j in [('L',0),('R',1)]:
  ix=np.flatnonzero(abs(ground[:,j])<.1);gps=np.split(ix,np.flatnonzero(np.diff(ix)>1)+1);drifts=[np.linalg.norm(plant[group,j,:2]-plant[group[0],j,:2],axis=1).max() for group in gps if len(group)>1];rr['foot_max_horizontal_stance_slip_mm'][side]=float(max(drifts,default=0))
 for n,mask in data.items():
  v=np.load(A/f'{ac}_{n}.npy',mmap_mode='r')[:,mask].mean(1).astype('d');loc=np.einsum('bi,bij->bj',v-q,np.swapaxes(R,1,2))+rcenter
  rr['relative_regions'][n]={'peak_to_peak_mm':(np.ptp(loc,axis=0)*1000).tolist(),'max_displacement_mm':float(np.linalg.norm(loc-loc[0],axis=1).max()*1000)}
 out['actions'][ac]=rr
json.dump(out,open(A/'motion_geometry.json','w'),indent=1)
for ac,rr in out['actions'].items():
 print(ac,'net',rr['net_shell_translation_mm'],'dual_air',rr['max_dual_air_mm'],'stance slip',rr['foot_max_horizontal_stance_slip_mm'])
 print('landmarks',[(n,[round(x,1) for x in d['peak_to_peak_mm']]) for n,d in rr['relative_regions'].items() if n in ('Arm.L','Arm.R','Head','Ear.L','Tail')])
