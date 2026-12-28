import bpy,sys,math,json,numpy as np
from mathutils import Vector,Quaternion,Matrix
from pathlib import Path
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'004_new'/'动态二版';bpy.ops.wm.open_mainfile(filepath=str(P/'models'/'model.blend'))
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];d=bpy.context.evaluated_depsgraph_get()
skin=next(o for o in s.objects if o.type=='MESH' and o.name.startswith('皮肤'))
def update():r.update_tag();bpy.context.view_layer.update();d.update()
def reset():
 r.animation_data.action=None
 for t in r.animation_data.nla_tracks:t.mute=True
 r['ik_fk']=1.;r['mouth_seal']=0.;r['blink_L']=0.;r['blink_R']=0.
 for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
 s.frame_set(0);update()
def head(n):
 return np.array(r.evaluated_get(d).pose.bones[n].head)
def translate(n,world):
 b=r.pose.bones[n];b.location=b.bone.matrix_local.to_quaternion().inverted()@Vector(world)
def pts(o):
 e=o.evaluated_get(d);m=e.data;x=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',x);return x.reshape(-1,3)
out={}
for side,sg in [('L',1),('R',-1)]:
 for typ in ['Leg','Arm']:
  reset();n=f'{typ}.{side}';en='End.'+n;lower='Lower.'+n
  before=head(en);mesh0=pts(skin)
  
  upper=head('Upper.'+n); reach_vector=upper-before; reach_vector=reach_vector/np.linalg.norm(reach_vector); translate('IK.'+n,reach_vector*.012+np.array([0,-.004,.002]));update()
  after=head(en);goal=head('IK.'+n)
  elbow=head(lower);translate('Pole.'+n, (sg*.031,.014,-.013));update();ep=head(en);ep_j=head(lower)
  maxdeform=np.linalg.norm(mesh0-pts(skin),axis=1).max()
  reset();r['ik_fk']=0.;update()
  rest=head(en);translate('IK.'+n, (sg*.004,.014,.004));update();off=head(en)
  b=r.pose.bones[lower];b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion((1,0,0),math.radians(18));update();fk=head(en)
  out[n]={'IK_shift_mm':float(np.linalg.norm(after-before)*1000),'IK_goal_error_mm':float(np.linalg.norm(after-goal)*1000),'pole_error_mm':float(np.linalg.norm(ep-goal)*1000),'pole_bend_mm':float(np.linalg.norm(ep_j-elbow)*1000),'mesh_max_deformation_mm':float(maxdeform*1000),'FK_IK_suppression_mm':float(np.linalg.norm(rest-off)*1000),'FK_movement_mm':float(np.linalg.norm(fk-rest)*1000)}
reset();m=skin.evaluated_get(d).data;p=pts(skin);mats=[(i,x.name if x else None) for i,x in enumerate(m.materials)];print('materials',mats)
eyids=[i for i,n in mats if n and ('眼彩' in n or '眼缘' in n)]
eidx=np.unique(np.concatenate([np.array(poly.vertices[:]) for poly in m.polygons if poly.material_index in eyids]))
lidobj={o.name:o for o in s.objects if o.type=='MESH' and '眼睑' in o.name}
reset();lid0={n:pts(o) for n,o in lidobj.items()};p=pts(skin)
for side,sg in [('L',1),('R',-1)]:
 reset();ix=eidx[sg*p[eidx,0]>0];opp=eidx[sg*p[eidx,0]<0]
 r['blink_'+side]=1.0;update();v=pts(skin)
 out['blink_'+side]={'own_iris_max_move_mm':float(np.linalg.norm(v[ix]-p[ix],axis=1).max()*1000),'opposite_iris_max_move_mm':float(np.linalg.norm(v[opp]-p[opp],axis=1).max()*1000),'own_lid_move_mm':max(float(np.linalg.norm(pts(o)-lid0[n],axis=1).max()*1000) for n,o in lidobj.items() if n.endswith(side)),'opposite_lid_move_mm':max(float(np.linalg.norm(pts(o)-lid0[n],axis=1).max()*1000) for n,o in lidobj.items() if not n.endswith(side))}
# Direct control: independently select labial rim vertices via connected oral material boundary (not authored tags)
reset(); mouthmats=[i for i,n in mats if n and any(k in n for k in ['口腔','口底','口缘','舌','唇'])]
print('mouthmats',mouthmats)
# mouth close/open by actual material geometry span at center front
if mouthmats:
 m=skin.evaluated_get(d).data
 mouth_v=np.unique(np.concatenate([np.array(poly.vertices[:]) for poly in m.polygons if poly.material_index in mouthmats]))
 central=mouth_v[np.abs(p[mouth_v,0])<.007];front=central[p[central,1]<np.quantile(p[central,1],.33)]
 for k in (0,1,-1):
  r['mouth_seal']=float(k);update();v=pts(skin);out['mouth_'+str(k)]={'front_vertical_span_mm':float(np.ptp(v[front,2])*1000),'front_verts':int(len(front))}
# Verify all source images required by materials packed and available
out['images']=[{'name':im.name,'width':im.size[0],'height':im.size[1],'packed':bool(im.packed_file),'filepath':im.filepath} for im in bpy.data.images if im.source!='VIEWER']
out['drivers']=[(fc.data_path,fc.is_valid) for fc in r.animation_data.drivers]
json.dump(out,open(A/'functional_reachable_results.json','w'),ensure_ascii=False,indent=2);print(json.dumps(out,ensure_ascii=False,indent=1),flush=True)
