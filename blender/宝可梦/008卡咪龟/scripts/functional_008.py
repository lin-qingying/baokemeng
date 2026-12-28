"""Prove four IK/FK controls, poles, real eyelid closure, dental/mandibular attachment and ears/dual-tail articulation.
Tests read real mesh positions, not only authored pose channels."""
import bpy,numpy as np,sys,json,math
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from rig_common import *
r=bpy.data.objects['Creature.Rig'];sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();pb=r.pose.bones;obs={o.name.split(' · ')[0]:o for o in bpy.data.collections['模型 · Creature'].all_objects};report={}
def update():r.update_tag();bpy.context.view_layer.update();dg.update()
def reset():erase_pose(r,sc);r['ik_fk']=1.;r['blink_L']=r['blink_R']=0.;update()
def loc(n,x):pb[n].location=pb[n].bone.matrix_local.to_quaternion().inverted()@Vector(x)
def rot(n,ax,deg):
 q=pb[n].bone.matrix_local.to_quaternion();pb[n].rotation_quaternion=q.inverted()@Quaternion(ax,math.radians(deg))@q
def head(n):return np.array(r.evaluated_get(dg).pose.bones[n].head)
def P(k):return points(obs[k],dg)
def surface(k):o=obs[k];return BVHTree.FromPolygons(P(k),triangles(o,dg),all_triangles=True)
def mshift(q):return float(np.linalg.norm(q,axis=1).max()*1000)
reset();p0={k:P(k) for k in obs}
for sd,sg in [('L',1),('R',-1)]:
 for typ in ['Arm','Leg']:
  k=typ+'.'+sd;n='End.'+k;ik='IK.'+k;lo='Lower.'+k;reset();h0=head(n);q0=P(k)
  loc(ik,[-sg*.004,-.003,.007]);update();h=head(n);err=float(np.linalg.norm(h-head(ik))*1000);d0=float(np.linalg.norm(h-h0)*1000);q1=P(k);el=head(lo)
  loc('Pole.'+k,[-sg*.029,.029,.017]);update();pd=float(np.linalg.norm(head(lo)-el)*1000);pe=float(np.linalg.norm(head(n)-head(ik))*1000)
  reset();r['ik_fk']=0.;update();a=head(n);loc(ik,[.009,-.007,.008]);update();leak=float(np.linalg.norm(head(n)-a)*1000);rot(lo,[1,0,0],14.0);update();fd=float(np.linalg.norm(head(n)-a)*1000)
  report[k]={'ik_tip_move_mm':d0,'ik_target_error_mm':err,'pole_elbow_knee_change_mm':pd,'pole_endpoint_error_mm':pe,'actual_plant_or_hand_move_mm':mshift(q1-q0),'fk_target_leak_mm':leak,'real_fk_tip_rotation_move_mm':fd}
 # A full blink should hide the coloured surface underneath the closed orbital tissue, with the
 # visible dark upper fold touching the same curved blue skin. Use signed normal length plus ray parity outside.
 reset();r['blink_'+sd]=1.;update();eye=P('Eye.'+sd);bt=surface('Head')
 def signed(v):
  near,n,ix,d=bt.find_nearest(v);return float((v-np.asarray(near))@np.asarray(n))
 sy=np.array([signed(v) for v in eye[::3]])*1000;lid=np.array([signed(v) for v in P('UpperLid.'+sd)[::2]])*1000;other='R' if sd=='L' else 'L';q0=p0['Eye.'+sd]
 def band(p):
  xx=p[:,0]*sg;res=[]
  for st in np.linspace(.09,.9,14):
   mid=xx.min()+st*np.ptp(xx);part=p[abs(xx-mid)<.0020]
   if len(part):res.append(float(np.ptp(part[:,2]))*1000)
  return max(res) if res else 0.
 report['Blink.'+sd]={'open_max_vertical_band_mm':band(q0),'closed_max_vertical_band_mm':band(eye),'coloured_eye_outside_skin_fraction':float((sy>.1).mean()),'max_signed_pigment_mm':float(sy.max()),'upper_lid_signed_extent_mm':[float(lid.min()),float(lid.max())],'visible_upper_lid_fraction':float((lid>.025).mean()),'opposite_eye_noise_mm':mshift(P('Eye.'+other)-p0['Eye.'+other])}
 reset();rot('Eye.'+sd,[0,0,1],3);update();report['EyeAim.'+sd]={'actual_mm':mshift(P('Eye.'+sd)-q0),'opposite_mm':mshift(P('Eye.'+other)-p0['Eye.'+other])}
 reset();rot('Ear.Base.'+sd,[0,1,0],8);rot('Ear.Tip.'+sd,[1,0,0],9);update();orig=p0['Ear.'+sd];new=P('Ear.'+sd);report['Ear.'+sd]={'tip_mm':mshift((new-orig)[orig[:,2]>orig[:,2].max()-.028]),'root_mm':mshift((new-orig)[orig[:,2]<orig[:,2].min()+.010]),'opposite_mm':mshift(P('Ear.'+other)-p0['Ear.'+other])}
reset();h=obs['Head'];pf=p0['Head'];labels=np.array(json.loads((D/'technical'/'颅面解剖站点.json').read_text()));c=points(h);ixg=h.vertex_groups['Jaw'].index;ev=h.evaluated_get(dg).data;wg=np.array([next((q.weight for q in v.groups if q.group==ixg),0.) for v in ev.vertices]);ix=[]
for lb,pred in [('upper_lip',wg<.05),('lower_lip',wg>.85)]:
 sel=c[labels==lb];target=sel[np.argmin(abs(sel[:,0]))];cands=np.flatnonzero(pred);ix.append(int(cands[np.linalg.norm(pf[cands]-target,axis=1).argmin()]))
rep={}
for deg in [0,4,10,17]:
 reset();rot('Jaw',(1,0,0),deg);update();p=P('Head');rep[str(deg)]={'pair_separation_mm':float(np.linalg.norm(p[ix[0]]-p[ix[1]])*1000),'lip_dz_mm':float((p[ix[0],2]-p[ix[1],2])*1000),'anchored_upper_change_mm':float(np.linalg.norm(p[ix[0]]-pf[ix[0]])*1000),'lower_drop_mm':float((pf[ix[1],2]-p[ix[1],2])*1000)}
report['Jaw']=rep
reset();tt=p0['Tail']
for n in ['Tail.Stem','Tail.Upper','Tail.Lower']:
 reset();rot(n,(0,0,1),9);update();x=P('Tail');dx=np.linalg.norm(x-tt,axis=1)*1000;report[n]={'peak_mm':float(dx.max()),'root_peak_mm':float(dx[(tt[:,1]<tt[:,1].min()+.035)].max()),'upper_tip_mm':float(dx[(tt[:,2]>.57)].max()),'lower_curl_mm':float(dx[(tt[:,2]>.32)&(tt[:,2]<.44)&(tt[:,1]>.42)].max())}
reset();A=np.concatenate([P(k) for k in obs]);report['standard']={'dimensions_xyz_m':np.ptp(A,axis=0).tolist(),'ground_z_m':float(A[:,2].min()),'height_m':float(np.ptp(A[:,2])),'root_matrix':np.array(r.matrix_world).tolist(),'plant_marker_mean_xy_m_not_area_centroid':(np.mean([p0['Leg.'+s][p0['Leg.'+s][:,2]<.00125].mean(0)[:2] for s in 'LR'],axis=0)).tolist(),'bones':len(r.data.bones),'deform_bones':sum(b.use_deform for b in r.data.bones),'weight_stats':{k:{'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'quads':sum(len(z.vertices)==4 for z in o.data.polygons),'modifiers':[m.type for m in o.modifiers],'face_only_keys':[b.name for b in o.data.shape_keys.key_blocks] if o.data.shape_keys else []} for k,o in obs.items()}}
solecs=[]
for k in ['Leg.L','Leg.R']:
 x=p0[k];f=triangles(obs[k],dg);q=x[f];q=q[q[:,:,2].max(1)<.0008];area2=np.abs(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])[:,2]);solecs.append(np.average(q.mean(1),axis=0,weights=area2))
report['standard']['sole_area_centroid_xy_m']=np.mean(solecs,axis=0)[:2].tolist();report['standard']['unit']=[sc.unit_settings.system,sc.unit_settings.scale_length]
crits={}
for sd in 'LR':
 for typ in ['Arm','Leg']:
  k=typ+'.'+sd;q=report[k];crits[k+'_real_IK_FK']=q['ik_tip_move_mm']>6 and q['ik_target_error_mm']<.05 and q['pole_elbow_knee_change_mm']>.5 and q['pole_endpoint_error_mm']<.05 and q['fk_target_leak_mm']<.005 and q['real_fk_tip_rotation_move_mm']>10
 k='Blink.'+sd;q=report[k];crits[k+'_skin_seal']=q['closed_max_vertical_band_mm']<.09*q['open_max_vertical_band_mm'] and q['coloured_eye_outside_skin_fraction']==0 and q['visible_upper_lid_fraction']>.25 and q['opposite_eye_noise_mm']<.001
 q=report['Ear.'+sd];crits['Ear.'+sd]=q['tip_mm']>20 and q['root_mm']<.1
crits['jaw_hinges_without_translating_roof']=report['Jaw']['17']['lower_drop_mm']>40 and report['Jaw']['17']['anchored_upper_change_mm']<.01
crits['real_stance_and_official_height']=bool(np.linalg.norm(np.mean(solecs,axis=0)[:2])<.00025 and abs(np.ptp(A[:,2])-1.0)<2e-6 and abs(A[:,2].min())<2e-6)
crits['root_identity']=bool(np.allclose(np.array(r.matrix_world),np.eye(4)))
report['controls_passed']={k:bool(v) for k,v in crits.items()};assert all(crits.values()),crits
(D/'reports'/'控制器与真实表情功能实测.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('FUNCTIONAL',json.dumps({k:v for k,v in report.items() if k!='standard'},ensure_ascii=False),flush=True)
