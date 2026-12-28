import bpy,json,numpy as np,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'008_new'/'终审候选'
bpy.ops.wm.open_mainfile(filepath=str(P/'model.blend'));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];d=bpy.context.evaluated_depsgraph_get();obs={o.name.split(' · ')[0]:o for o in s.objects if o.type=='MESH'}
assert len(obs)==21
def upd():r.update_tag();bpy.context.view_layer.update();d.update()
def reset():
 r.animation_data.action=None
 for t in r.animation_data.nla_tracks:t.mute=True
 for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
 for k in ('blink_L','blink_R','ik_fk'):r[k]=1. if k=='ik_fk' else 0.
 s.frame_set(0);upd()
def p(tag):
 o=obs[tag].evaluated_get(d);m=o.data;v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.reshape(-1,3);M=np.array(o.matrix_world);return v@M[:3,:3].T+M[:3,3]
def geo(tag):
 x=p(tag);m=obs[tag].evaluated_get(d).data;m.calc_loop_triangles();f=np.array([q.vertices[:] for q in m.loop_triangles],dtype=np.int32);return x,f
def tree(tag):
 x,f=geo(tag);return BVHTree.FromPolygons(x,f,all_triangles=True)
def h(n):return np.array(r.evaluated_get(d).pose.bones[n].head)
def translate(n,v):
 b=r.pose.bones[n];b.location=b.bone.matrix_local.to_quaternion().inverted()@Vector(v)
def rot(n,axis,a):
 b=r.pose.bones[n];q=b.bone.matrix_local.to_quaternion();b.rotation_quaternion=q.inverted()@Quaternion(axis,math.radians(a))@q
def M(x):return float(np.linalg.norm(x,axis=1).max()*1000)
def sign(bt,q):
 pt,no,_,dd=bt.find_nearest(Vector(q));return (Vector(q)-pt).dot(no)
reset();rest={k:p(k) for k in obs};result={}
for sd,sg in [('L',1),('R',-1)]:
 for typ in ('Leg','Arm'):
  tag=typ+'.'+sd;reset();end='End.'+tag;upper='Upper.'+tag;lower='Lower.'+tag
  pre=h(end);direction=h(upper)-pre;direction/=np.linalg.norm(direction)
  translate('IK.'+tag,direction*.010+np.array([0,-.004,.004]));upd();q=h(end);goal=h('IK.'+tag);prej=h(lower);translate('Pole.'+tag,(-sg*.03,.019,-.01));upd();postj=h(lower);pole_err=np.linalg.norm(h(end)-goal)
  deform=M(p(tag)-rest[tag]);reset();r['ik_fk']=0.;upd();f0=h(end);translate('IK.'+tag,(-sg*.011,.012,.008));upd();f1=h(end);rot(lower,(1,0,0),18);upd();f2=h(end)
  result[tag]={'move_mm':float(np.linalg.norm(q-pre)*1000),'goal_error_mm':float(np.linalg.norm(q-goal)*1000),'pole_joint_shift_mm':float(np.linalg.norm(postj-prej)*1000),'pole_endpoint_error_mm':float(pole_err*1000),'mesh_change_mm':deform,'FK_ignores_IK_mm':float(np.linalg.norm(f1-f0)*1000),'FK_movement_mm':float(np.linalg.norm(f2-f0)*1000)}
 reset();other='R' if sd=='L' else 'L';eye='Eye.'+sd;lid='UpperLid.'+sd;r['blink_'+sd]=1.;upd();head=tree('Head');xyz=p(eye);xp=p(lid)
 se=np.array([sign(head,v) for v in xyz]);sl=np.array([sign(head,v) for v in xp]);result['Blink.'+sd]={'coloured_cap_vertices':len(xyz),'outside_skin_over_0.1mm':int((se>.0001).sum()),'max_signed_mm':float(se.max()*1000),'eyelid_surface_visible_fraction':float(np.mean(sl>.000025)),'own_cap_motion_mm':M(xyz-rest[eye]),'opposite_eye_motion_mm':M(p('Eye.'+other)-rest['Eye.'+other]),'opposite_lid_motion_mm':M(p('UpperLid.'+other)-rest['UpperLid.'+other])}
 reset();rot('Eye.'+sd,(0,0,1),4);upd();result['EyeAim.'+sd]={'own_mm':M(p(eye)-rest[eye]),'opp_mm':M(p('Eye.'+other)-rest['Eye.'+other])}
 reset();n='Ear.'+sd;rot('Ear.Base.'+sd,(0,1,0),9);rot('Ear.Tip.'+sd,(1,0,0),8);upd();xx=rest[n];dx=p(n)-xx;tip=xx[:,2]>xx[:,2].max()-.025;root=xx[:,2]<xx[:,2].min()+.009;result[n]={'tip_mm':M(dx[tip]),'root_mm':M(dx[root]),'opp_mm':M(p('Ear.'+other)-rest['Ear.'+other])}
reset();head=obs['Head'].evaluated_get(d).data;vg=obs['Head'].vertex_groups['Jaw'];w=np.array([sum(g.weight for g in v.groups if g.group==vg.index) for v in head.vertices]);x=rest['Head'];front=x[:,1]<np.quantile(x[:,1],.18);middle=abs(x[:,0])<.03
upper=np.flatnonzero(front&middle&(w<.035));lower=np.flatnonzero(front&middle&(w>.85));result['Jaw']={}
for a in (0,5,12,17):
 reset();rot('Jaw',(1,0,0),a);upd();v=p('Head');result['Jaw'][str(a)]={'stable_upper_max_mm':M(v[upper]-x[upper]),'lower_max_drop_mm':float((x[lower,2]-v[lower,2]).max()*1000),'lower_motion_mm':M(v[lower]-x[lower])}
xx=rest['Tail'];root=xx[:,1]<xx[:,1].min()+.025;upper=xx[:,2]>.60;lower=(xx[:,2]>.27)&(xx[:,2]<.43)&(xx[:,1]>.39)
for n in ('Tail.Stem','Tail.Upper','Tail.Lower'):
 reset();rot(n,(0,0,1),9);upd();dx=p('Tail')-xx;result[n]={'max_move_mm':M(dx),'root_move_mm':M(dx[root]),'upper_move_mm':M(dx[upper]) if upper.any() else None,'lower_move_mm':M(dx[lower]) if lower.any() else None}
result['images']=[{'name':im.name,'size':list(im.size),'packed':bool(im.packed_file)} for im in bpy.data.images if im.source!='VIEWER']
json.dump(result,open(A/'functional_results.json','w'),ensure_ascii=False,indent=1);print(json.dumps(result,ensure_ascii=False,indent=1),flush=True)
