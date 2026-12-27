from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
reset();p=bpy.data.objects['Skin.Continuous'];ev=p.evaluated_get(bpy.context.evaluated_depsgraph_get());pts=points(p);me=ev.data;rigp=rig.data.bones
def bonesel(names,threshold=.51):
 idx=[v.index for v in me.vertices if sum(g.weight for g in v.groups if p.vertex_groups[g.group].name in names)>threshold];return pts[idx]
def dims(q):return list(map(float,np.ptp(q,axis=0)))
def union(a):return np.vstack([points(o) for o in a])
def byprefix(p):return [o for o in objs if o.name.startswith(p)]
core=bonesel(['Hips','Spine','Chest']);headA=bonesel(['Head']);hjaw=union([bpy.data.objects['Mandible']]);eye=union([bpy.data.objects['Sclera.L']]);ec=eye.mean(0);lc=union([bpy.data.objects['Sclera.R']]).mean(0)
l='L';n1=rigp['Neck'];n2=rigp['Neck.02'];arm=sum(rigp[n+'.Arm.L'].length for n in ('Upper','Lower','Hand'));leg=sum(rigp[n+'.Leg.L'].length for n in ('Upper','Lower','Foot'))
horn=bpy.data.objects['Horn.L'];h=points(horn);a=h[h[:,1].argmin()];b=h[h[:,1].argmax()];delta=b-a
r={'method':'Neutral evaluated geometry in Blender XYZ; regional dimensions use named components or >0.51 total category weight. Bone arc lengths are joint-chain lengths, not official part data.','height_width_depth_m':list(map(float,np.ptp(allpts(),axis=0)[[2,0,1]])),'head_skull_and_jaw_xyz_m':dims(np.vstack([headA,hjaw])),'trunk_xyz_m':dims(core),'neck_chain_m':n1.length+n2.length,'neck_midwidth_m':float(np.ptp(pts[(abs(pts[:,0])<.15)&(abs(pts[:,2]-1.27)<.035)&(pts[:,1]<.23),0])),'horn_span_xyz_m':dims(h),'horn_endpoint_chord_m':float(np.linalg.norm(delta)),'horn_tip_slope_deg':float(np.degrees(np.arctan2(delta[2],np.linalg.norm(delta[:2])))),'arm_chain_m':arm,'leg_chain_m':leg,'upper_arm_diameter_z_m':float(np.ptp(pts[(abs(pts[:,0]-.33)<.025)&(pts[:,2]>.77)&(pts[:,2]<1.04)&(pts[:,1]<.23),2])),'leg_upper_width_x_m':float(np.ptp(bonesel(['Upper.Leg.L'])[:,0])),'tail_chain_m':sum(rigp['Tail.%02d'%i].length for i in range(1,9)),'tail_thickness_mid_m':float(np.ptp(bonesel(['Tail.04'])[:,2])),'eyes_center_span_m':float(np.linalg.norm(ec-lc)),'eye_open_xyz_m':dims(eye),'wing_neutral_span_m':float(np.ptp(union(byprefix('Patagium.'))[:,0]))}
dump('proportions.json',r)
