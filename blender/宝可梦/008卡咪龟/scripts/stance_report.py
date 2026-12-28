"""Calculate world support travel from contiguous stance runs. No reliance on the rig property "IK on"."""
from pathlib import Path
import numpy as np,json,itertools,sys
D=Path(__file__).resolve().parents[1];R=D/'reports'/'全动态';out={}
for mode in ['source','cold']:
 p=R/(mode+'-全帧-逐帧.json')
 if not p.exists():continue
 rows=json.loads(p.read_text());ans={}
 for act,g in itertools.groupby(rows,key=lambda k:k['action']):
  rr=list(g);a={};air=[z for z in rr if min(z['feet'][s][2] for s in 'LR')>.001];a['both_above_1mm_frames']=[z['frame'] for z in air];a['true_peak_clearance_mm']=max(min(z['feet'][s][2] for s in 'LR')*1000 for z in rr);a['swing_peak_left_right_mm']=dict((s,max(z['feet'][s][2] for z in rr)*1000) for s in 'LR');a['stance']={}
  for s in 'LR':
   intervals=[]
   for planted,group in itertools.groupby(rr,key=lambda z:z['feet'][s][3]<1e-7):
    qo=list(group)
    if not planted:continue
    xy=np.array([q['feet'][s][:2] for q in qo]);drift=np.linalg.norm(xy-xy[0],axis=1).max()*1000
    intervals.append(dict(source_frames=[qo[0]['frame'],qo[-1]['frame']],count=len(qo),actual_world_plant_drift_mm=float(drift),actual_z_range_mm=[1000*min(z['feet'][s][2] for z in qo),1000*max(z['feet'][s][2] for z in qo)]))
   a['stance'][s]=intervals
  a['tail_volume_percent_range']=[100*min(z['tissue']['Tail']['volume_ratio'] for z in rr),100*max(z['tissue']['Tail']['volume_ratio'] for z in rr)]
  a['ear_volume_percent_range']=[100*min(z['tissue']['Ear.'+s]['volume_ratio'] for z in rr for s in 'LR'),100*max(z['tissue']['Ear.'+s]['volume_ratio'] for z in rr for s in 'LR')]
  a['max_completed_blink_coloured_exposures']=max(z['blink'].get(s+'_visible_coloured_samples',0) for s in 'LR' for z in rr);ans[act]=a
 out[mode]=ans
(D/'reports'/'实际支撑摆动双卷容积汇总.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
