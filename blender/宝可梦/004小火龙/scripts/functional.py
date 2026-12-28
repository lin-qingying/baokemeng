"""Independent manipulations of rig controls on source: not counts or driver-presence tests."""
import bpy,json,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
R=Path(__file__).resolve().parents[1];sc=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get();bones=r.pose.bones;skin=next(o for o in sc.objects if o.name.startswith('皮肤'));tg=json.loads((R/'technical'/'角色解剖点域.json').read_text())['tags']
def upd():r.update_tag();bpy.context.view_layer.update();dg.update()
def reset():
 if r.animation_data:
  r.animation_data.action=None
  for t in r.animation_data.nla_tracks:t.mute=True
 r['ik_fk']=1.;r['mouth_seal']=0.;r['blink_L']=0.;r['blink_R']=0.
 for b in bones:b.matrix_basis=Matrix.Identity(4)
 sc.frame_set(0);upd()
def bonesPos(name):
 p=r.evaluated_get(dg).pose.bones[name];return np.array(p.head),np.array(p.tail)
def coords():
 m=skin.evaluated_get(dg).data;v=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',v);return v.reshape(-1,3)
def translate(n,off):b=bones[n];b.location=b.bone.matrix_local.to_quaternion().inverted()@Vector(off)
def result():return {n:np.array(a.matrix_local).tolist() for n,a in r.data.bones.items()}
out={};reset()
for side,sg in [('L',1),('R',-1)]:
 for kind in ['Arm','Leg']:
  reset();s=kind+'.'+side;u='Upper.'+s;l='Lower.'+s;e='End.'+s;ik='IK.'+s;pole='Pole.'+s;p0=bonesPos(e)[0];side0=bonesPos(l)[0];tar=np.array((sg*.003,-.004,.007))
  translate(ik,tar);upd();p1=bonesPos(e)[0];t1=bonesPos(ik)[0];enderr=np.linalg.norm(p1-t1)
  oldjoint=bonesPos(l)[0];translate(pole,(-sg*.037,.024,.009));upd();jointshift=np.linalg.norm(bonesPos(l)[0]-oldjoint);polerr=np.linalg.norm(bonesPos(e)[0]-t1)
  reset();r['ik_fk']=0.;upd();f0=bonesPos(e)[0];translate(ik,(sg*.012,-.004,.003));upd();noise=np.linalg.norm(bonesPos(e)[0]-f0)
  b=bones[l];q=b.bone.matrix_local.to_quaternion();b.rotation_quaternion=q.inverted()@Quaternion((1,0,0),math.radians(15))@q;upd();fkd=np.linalg.norm(bonesPos(e)[0]-f0)
  out[s]={'IK_target_move_mm':float(np.linalg.norm(p1-p0)*1000),'IK_error_mm':float(enderr*1000),'pole_joint_response_mm':float(jointshift*1000),'pole_keeps_endpoint_error_mm':float(polerr*1000),'FK_target_suppressed_mm':float(noise*1000),'FK_rotation_response_mm':float(fkd*1000)}
reset();v0=coords();c=np.array([list(v.co) for v in skin.data.vertices])
m=skin.evaluated_get(dg).data;ids=np.unique(np.concatenate([np.array(p.vertices[:],"i") for p in m.polygons if p.material_index==6]));ey={s:ids[v0[ids,0]*s>0] for s in (-1,1)}
def evpoints(ob):
 m=ob.evaluated_get(dg).data;p=np.zeros(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',p);return p.reshape(-1,3)
for sg in [-1,1]:
 reset();st='L' if sg==1 else 'R';other='R' if sg==1 else 'L';ob=bpy.data.objects['上眼睑 · '+st];opp=bpy.data.objects['上眼睑 · '+other];l0=evpoints(ob);off0=evpoints(opp);v0=coords()
 r['blink_'+st]=1.;upd();v=coords();l1=evpoints(ob)
 out['眨眼'+str(sg)]={'实体上睑最大行程毫米':float(np.max(np.linalg.norm(l1-l0,axis=1))*1000),'本侧原虹膜位移毫米':float(np.max(np.linalg.norm(v[ey[sg]]-v0[ey[sg]],axis=1))*1000),'对侧睑最大位移毫米':float(np.max(np.linalg.norm(evpoints(opp)-off0,axis=1))*1000),'说明':'眼彩表面不缩放；原虹膜由实心上下睑遮住。四向光线遮盖率另见眼睑空间数据。'}
reset();mouth_idx=[]
for row in [4,9]:
 idx=[i for i,a in enumerate(tg) if a[0]=='j' and a[1]==row and abs(a[2])<.001][0];mouth_idx.append(int(np.linalg.norm(v0-c[idx],axis=1).argmin()))
for k in [0.,1.,-1.]:
 r['mouth_seal']=k;upd();v=coords();out['嘴'+str(k)]={'center_vertical_gap_mm':float((v[mouth_idx[1],2]-v[mouth_idx[0],2])*1000)}
reset();p=coords();sole=p[p[:,2]<p[:,2].min()+.0013];out['rest']={'height_m':float(np.ptp(p[:,2])),'min_z':float(p[:,2].min()),'sole_envelope_center_m':(0.5*(sole.min(0)+sole.max(0))).tolist(),'rig_matrix':np.array(r.matrix_world).tolist(),'source_bones':len(r.data.bones),'deforming_bones':sum(b.use_deform for b in r.data.bones),'no_morph_keys':all(not o.data.shape_keys for o in sc.objects if o.type=='MESH'),'source_meshes':[{ 'name':o.name,'points':len(o.data.vertices),'quads':sum(len(p.vertices)==4 for p in o.data.polygons),'faces':len(o.data.polygons),'modifiers':[m.type for m in o.modifiers]} for o in sc.objects if o.type=='MESH' and o.parent==r]}
(R/'reports'/'骨骼与表情实测.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='rest'},ensure_ascii=False))
