"""Explicit source-cage partitions; these are reconstruction measurements, not official body dimensions."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
r=bpy.data.objects['Creature.Rig'];rigreset(r);bpy.context.scene.frame_set(0)
shell=next(o for o in bpy.context.scene.objects if o.name.startswith('Shell •'));a=np.array([v.co[:] for v in shell.data.vertices]);N=40
ts=sorted(set([0,.25,.65]+[float(i) for i in range(1,19)]+[4.5,5.6,6.25,7.48,8.82,9.23,11.5,12.35,12.55,12.77,14.15,14.36,14.60,15.68,15.89,16.13,17.6]))
assert len(a)==N*len(ts)+2
def measure(a):
 return {'size_XYZ_m':[round(float(x),6) for x in np.ptp(a,axis=0)],'bounds_m':[a.min(0).round(6).tolist(),a.max(0).round(6).tolist()]}
res={'notes':'Cage ring zones share boundary rings; eyes fitted independently. Not official sub-part dimensions. XYZ = width / depth / height.','body_evaluated':measure(points(shell))}
for nm,l,h in [('crown_stations_0_to_4',0,4),('head_shield_eye_zone_4_to_9',4,9),('abdomen_9_to_18',9,18),('tail_tip_14_to_18',14,18)]:
 mask=np.array([l<=t<=h for t in ts]);ar=a[:N*len(ts)].reshape(-1,N,3)[mask].reshape(-1,3);res[nm]=measure(ar)
for side in 'LR':
 e=bpy.data.objects['Eye.Pigment.'+side];q=points(e);res['eye_'+side]=measure(q)
 pl=q[3];pr=q[(32)*7+3];res['eye_'+side]['upper_rim_declination_deg']=round(float(math.degrees(math.atan2(pr[2]-pl[2],pr[1]-pl[1]))),2)
 mid=q[16*7+3];res['eye_'+side]['central_lid_line_m']=mid.tolist()
res['bilateral_eye_line_spacing_m']=abs(res['eye_L']['central_lid_line_m'][0]-res['eye_R']['central_lid_line_m'][0])
(D/'reports'/'landmarks.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
