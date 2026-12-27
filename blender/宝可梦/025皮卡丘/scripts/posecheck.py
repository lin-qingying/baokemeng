import bpy, os, math, json, numpy as np
from mathutils import Vector, Quaternion
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));O=os.path.join(D,'reports')
bpy.ops.wm.open_mainfile(filepath=os.path.join(D,'model.blend'))
sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig']
meshes=[o for o in sc.objects if o.type=='MESH']
def coords(o):
 de=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(de);m=e.to_mesh();v=np.array([tuple(e.matrix_world@i.co) for i in m.vertices]);e.to_mesh_clear();return v
base={o.name:coords(o) for o in meshes};results={}
def rotate(bn,axis,deg):
 b=rig.pose.bones[bn];a=(b.bone.matrix_local.to_quaternion().inverted() @ Vector(axis)).normalized();b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion(a,math.radians(deg))
def reset():
 for b in rig.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0)
 bpy.context.view_layer.update()
poses={
 'alert': {'Head':([0,1,0],-9),'Ear.L':([0,1,0],-12),'EarTip.L':([1,0,0],8),'Ear.R':([0,1,0],-11),'EarTip.R':([1,0,0],-10),'Arm.L':([1,0,0],-25),'Forepaw.L':([0,1,0],9),'Arm.R':([1,0,0],-9),'Tail.Base':([1,0,0],10),'Tail.Mid':([0,0,1],-12)},
 'step':{'Chest':([0,1,0],-4),'Head':([0,1,0],5),'Ear.R':([1,0,0],10),'Ear.L':([1,0,0],-8),'Hip.L':([1,0,0],14),'Foot.L':([1,0,0],-13),'Hip.R':([1,0,0],-8),'Foot.R':([1,0,0],9),'Arm.L':([1,0,0],18),'Arm.R':([1,0,0],-17),'Tail.Base':([0,0,1],7)}
}
for pose,des in poses.items():
 reset()
 for b,(axis,deg) in des.items():rotate(b,axis,deg)
 bpy.context.view_layer.update();reports={}
 for o in meshes:
  now=coords(o);ori=base[o.name];assert np.isfinite(now).all()
  ed=np.array([[*e.vertices] for e in o.data.edges],dtype=int)
  l0=np.linalg.norm(ori[ed[:,0]]-ori[ed[:,1]],axis=1);l1=np.linalg.norm(now[ed[:,0]]-now[ed[:,1]],axis=1)
  mask=l0>0.000025;rr=l1[mask]/l0[mask]
  # Face orientation/normal/connection is inspected in render; these are normalized local edge stretches.
  reports[o.name]={'moved_mm':float(np.max(np.linalg.norm(now-ori,axis=1))*1000),'edge_stretch_p01_p50_p99':[float(v) for v in np.percentile(rr,[1,50,99])],'collapsed_edges_below_0.2':int(np.sum(rr<.2)),'stretched_edges_above_3':int(np.sum(rr>3.0))}
 results[pose]={'bone_world_rest_axes_and_degrees':des,'meshes':reports}
 sc.camera=bpy.data.objects['Three-quarter'];sc.render.resolution_x=sc.render.resolution_y=720;sc.cycles.samples=64;sc.render.filepath=os.path.join(D,'renders','pose-'+pose+'.png');bpy.ops.render.render(write_still=True)
 reset();err=max(np.max(np.abs(coords(o)-base[o.name])) for o in meshes);assert err<1e-6
 results[pose]['reset_max_m']=float(err)
json.dump(results,open(os.path.join(O,'pose_validation.json'),'w'),indent=2,ensure_ascii=False);print('POSE_VALIDATED')
