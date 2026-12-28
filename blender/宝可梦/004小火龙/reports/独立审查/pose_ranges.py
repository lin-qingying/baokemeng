import bpy,numpy as np,json,math
from pathlib import Path
from mathutils import Matrix
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'004_new'/'动态二版';bpy.ops.wm.open_mainfile(filepath=str(P/'models'/'model.blend'))
r=bpy.data.objects['Creature.Rig'];s=bpy.context.scene;d=bpy.context.evaluated_depsgraph_get()
bones=['Root','Hips','Spine','Chest','Neck','Head','Jaw','End.Arm.L','End.Arm.R','Lower.Arm.L','Lower.Arm.R','End.Leg.L','End.Leg.R','Lower.Leg.L','Lower.Leg.R','Flame','Tail.06','Tail.03']
out={}
for name in ('Idle','Walk','Run','Jump','Attack','Hit','Face'):
 ac=bpy.data.actions[name];r.animation_data.action=ac
 frames=np.linspace(ac.frame_range[0],ac.frame_range[1],2*int(ac.frame_range[1]-ac.frame_range[0])+1)
 vals=[];rot=[]
 for f in frames:
  s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();d.update();bs=r.evaluated_get(d).pose.bones
  vals.append([list(bs[n].head) for n in bones]);rot.append([list(bs[n].matrix.to_quaternion()) for n in bones])
 v=np.array(vals);q=np.array(rot);x=v-v[:,0:1,:]
 angles=2*np.degrees(np.arccos(np.minimum(1,np.abs((q*q[0:1,:,:]).sum(2)))));a={}
 for i,n in enumerate(bones):
  a[n]={'world_xyz_span_mm':(np.ptp(v[:,i,:],axis=0)*1000).tolist(),'relative_root_xyz_span_mm':(np.ptp(x[:,i,:],axis=0)*1000).tolist(),'relative_max_disp_mm':float(np.linalg.norm(x[:,i,:]-x[0,i,:],axis=1).max()*1000),'max_angle_from_start_deg':float(angles[:,i].max()),'first_last_world_delta_mm':((v[-1,i,:]-v[0,i,:])*1000).tolist()}
 out[name]=a
json.dump(out,open(A/'pose_ranges.json','w'),indent=1)
