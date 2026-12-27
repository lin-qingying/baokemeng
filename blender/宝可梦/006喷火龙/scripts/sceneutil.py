import bpy,sys,math,json,os,struct
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
import numpy as np
P=Path(__file__).resolve().parents[1];T=P.parent/'tmp';T.mkdir(exist_ok=True)
sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];objs=[o for o in sc.objects if o.type=='MESH' and o.parent==rig]
defs=[b.name for b in rig.data.bones if b.use_deform]
SPECS={'Idle':49,'Walk':25,'Run':17,'Jump':31,'Attack':25,'Hit':21,'WingFold':33}
V=Vector
def reset():
 if rig.animation_data:rig.animation_data.action=None
 for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
 rig['ik_fk']=1.;rig.update_tag();sc.frame_set(0);bpy.context.view_layer.update()
def start(n):
 reset();rig.animation_data_create().action=bpy.data.actions[n]
def dump(f,x):(P/'reports'/f).write_text(json.dumps(x,indent=2,ensure_ascii=False))
def points(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.data;a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a);return a.reshape((-1,3))
def allpts():return np.vstack([points(o) for o in objs])
def loc(n,v):
 p=rig.pose.bones[n];p.location=p.bone.matrix_local.to_quaternion().inverted()@V(v)
def rot(n,axis,deg):
 p=rig.pose.bones[n];q=p.bone.matrix_local.to_quaternion();p.rotation_quaternion=q.inverted()@Quaternion(V(axis),math.radians(deg))@q
def render(n,az,el,dim=440,samples=40,crop=None):
 cam=sc.camera;ea,ee=math.radians(az),math.radians(el);d=V((math.sin(ea)*math.cos(ee),-math.cos(ea)*math.cos(ee),math.sin(ee)));cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();right=cam.rotation_euler.to_matrix()@V((1,0,0));up=cam.rotation_euler.to_matrix()@V((0,1,0));bpy.context.view_layer.update();pts=allpts() if crop is None else crop;xx=pts@np.array(right);yy=pts@np.array(up);cam.data.ortho_scale=max(np.ptp(xx),np.ptp(yy))*1.10;cam.location=d*5+right*((max(xx)+min(xx))/2)+up*((max(yy)+min(yy))/2)
 sc.cycles.samples=samples;sc.cycles.use_denoising=False;sc.render.resolution_x=sc.render.resolution_y=dim;sc.render.image_settings.file_format='PNG';sc.render.filepath=str(T/(n+'.png'));bpy.ops.render.render(write_still=True)
