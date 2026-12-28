"""Dimensions of actual evaluated geometry, not dimensions imputed to game artwork."""
import bpy,numpy as np,json
from pathlib import Path
D=Path(__file__).resolve().parent.parent;d=bpy.context.evaluated_depsgraph_get();col=bpy.data.collections['模型 · Creature'].all_objects
r={};pts={}
for ob in col:
 if ob.type!='MESH':continue
 m=ob.evaluated_get(d).data;p=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',p);p=p.reshape(-1,3)
 tag=ob.name.split(' · ')[0];sig={'min':p.min(0).tolist(),'max':p.max(0).tolist(),'xyz_span_m':np.ptp(p,axis=0).tolist(),'span_center_m':((p.max(0)+p.min(0))/2).tolist()}
 pts[tag]=p;r[tag]=sig
 # Based on authored ring correspondence, not an estimated line from a camera screenshot.
 if tag.startswith('Ear.'):
  q=np.array([v.co[:] for v in ob.data.vertices[:-2]]).reshape(-1,60,3);cent=q.mean(1);delta=cent[-1]-cent[0];sig['centerline_length_m']=float(np.linalg.norm(np.diff(cent,axis=0),axis=1).sum());sig['cant_degrees_from_vertical']=float(np.degrees(np.arccos(delta[2]/np.linalg.norm(delta))));sig['max_width_of_section_m']=max(float(np.linalg.norm(rr[:30]-rr[30:],axis=1).max()) for rr in q)
for side in ['L','R']:
 p=pts['Arm.'+side]
 # Proximal and distal endpoints conservatively measured on the exposed whole closed sculpt.
 sg=1 if side=='L' else -1;curve=p[:,0]*sg;q=p[curve>curve.max()-.004].mean(0);rr=p[curve<curve.min()+.012].mean(0);r['Arm.'+side]['shoulder_to_distal_tip_chord_m']=float(np.linalg.norm(q-rr));r['Arm.'+side]['palm_yz_cross_section_85th_lateral_m']=np.ptp(p[abs(curve-np.percentile(curve,85))<.009,1:],axis=0).tolist()
for typ in ['Eye','Naris','Fang']:
 a,b=[np.asarray(r[typ+'.'+x]['span_center_m']) for x in ['L','R']];r[typ+'_pair']={'center_spacing_m':float(np.linalg.norm(a-b)),'midpoint':((a+b)/2).tolist()}
p=pts['Tail'];r['Tail']['tip_center_m']=p[p[:,2]>p[:,2].max()-.0015].mean(0).tolist();r['Tail']['root_near_shell_m']=p[p[:,1]<p[:,1].min()+.005].mean(0).tolist()
allpts=np.concatenate(list(pts.values()));result={'source':'求值后的实际中立三维模型；这些是重建测量值，不代表官方公布的局部尺寸。唯一官方标定为总高 1.0 m。','overall_dimensions_xyz_m':np.ptp(allpts,axis=0).tolist(),'lowest_z_m':float(allpts[:,2].min()),'highest_z_m':float(allpts[:,2].max()),'part_measurements':r}
(D/'reports'/'模型中立三维比例实测.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('Dimensions XYZ m',result['overall_dimensions_xyz_m'])
