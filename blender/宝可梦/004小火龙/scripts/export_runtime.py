"""Export a clean DEF-only, compact, baked game copy. Never overwrite editable source."""
import bpy,json,numpy as np,math,sys,os
from mathutils import Matrix
from pathlib import Path
R=Path(__file__).resolve().parents[1];T=R/'technical';sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
src=bpy.data.objects['Creature.Rig'];bones=src.pose.bones;spec=json.loads((T/'动作清单.json').read_text())
objs=sorted([o for o in sc.objects if o.type=='MESH' and not o.name.startswith('权重精度表')],key=lambda o:o.name);names=[b.name for b in src.data.bones if b.use_deform];parents={b.name:b.parent.name if b.parent else None for b in src.data.bones if b.use_deform}
def reset():
 src.animation_data.action=None;src["mouth_seal"]=0.;src["ik_fk"]=1.;src["blink_L"]=0.;src["blink_R"]=0.
 for b in bones:b.matrix_basis=Matrix.Identity(4)
 sc.frame_set(0);bpy.context.view_layer.update();dg.update()
def bind_mats():
 ev=src.evaluated_get(dg);return [ev.pose.bones[n].matrix.copy() for n in names]
def local_pose(mats):
 ret={};ms=dict(zip(names,mats))
 for n in names:
  p=parents[n];lt=src.data.bones[n].matrix_local.copy();m=ms[n].copy()
  if p:lt=src.data.bones[p].matrix_local.inverted()@lt;m=ms[p].inverted()@m
  ret[n]=lt.inverted()@m
 return ret
STEPS=4;frames={};reset()
for name,end in spec.items():
 src.animation_data.action=bpy.data.actions[name];ls=[]
 for tick in range(STEPS*(end-1)+1):
  f=1+tick//STEPS;sc.frame_set(f,subframe=(tick%STEPS)/STEPS);bpy.context.view_layer.update();ls.append(local_pose(bind_mats()))
 frames[name]=ls
reset()
# Deform-only copy preserves exact rest matrices, parenting and roll; discard controls from leaf upwards.
copy=src.copy();copy.data=src.data.copy();copy.animation_data_clear();copy.name='tmp_RUNTIME';sc.collection.objects.link(copy)
for b in copy.pose.bones:
 for c in list(b.constraints):b.constraints.remove(c)
 b.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.objects.active=copy;copy.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for b in list(copy.data.edit_bones):
 if not b.use_deform:copy.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
for g in copy.data.collections:g.is_visible=True
for prop in ['ik_fk','mouth_seal','blink_L','blink_R']:
 if prop in copy:del copy[prop]
rt=[];weightreport={};mats={}
for o in objs:
 mod=next(md for md in o.modifiers if md.type=='ARMATURE');mod.show_viewport=False
bpy.context.view_layer.update();dg.update()
for o in objs:
 ev=o.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg);ob=o.copy();old=o.name;o.name='__SOURCE_'+old;ob.name=old;ob.data=me
 for md in list(ob.modifiers):ob.modifiers.remove(md)
 sc.collection.objects.link(ob);ob.parent=copy;ob.matrix_parent_inverse=Matrix.Identity(4)
 for key in list(ob.keys()):del ob[key]
 md=ob.modifiers.new('Runtime skin','ARMATURE');md.object=copy
 # Embedded per-point source index is independent of primitive, UV and normal slate.
 # Import audit uses this exact ID, not nearest-neighbour matching of arbitrary vertices.
 attr=me.attributes.new('_SOURCE_ID','FLOAT','POINT');attr.data.foreach_set('value',np.arange(len(me.vertices),dtype=np.float32))
 # Blender's editable Catmull weight interpolation may create 5 infinitesimal influences at a boundary.
 # Keep at most four normalized nonnegative influences on the runtime copy, report magnitude explicitly.
 maxd=0.;ntrim=0;maxt=0;vgs=ob.vertex_groups
 for v in me.vertices:
  vv=sorted([(g.weight,g.group) for g in v.groups if g.weight>1e-10],reverse=True);maxt=max(maxt,len(vv));assert vv,(o.name,v.index)
  keep=vv[:4];tot=sum(w for w,ix in keep);discard=sum(w for w,ix in vv[4:]);maxd=max(maxd,discard)
  if len(vv)>4:ntrim+=1
  for w,ix in vv[4:]:vgs[ix].remove([v.index])
  if abs(tot-1)>1e-7:
   for w,ix in keep:vgs[ix].add([v.index],w/tot,'REPLACE')
 weightreport[ob.name]={'maximum_original':maxt,'vertices_above_four':ntrim,'max_discarded_weight':maxd}
 if ob.name.startswith('尾端'):
  exec(compile((R/'scripts'/'runtime_fire.py').read_text(),'runtime_fire.py','exec'));rep=emissive_atlas(ob,R);(T/'尾焰发光烘焙.json').write_text(json.dumps(rep,ensure_ascii=False))
 rt.append(ob)
for o in objs:bpy.data.objects.remove(o,do_unlink=True)
bpy.data.objects.remove(src,do_unlink=True);copy.name='Creature.Rig';copy.data.name='Creature · Runtime'
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
copy.animation_data_create();ad=copy.animation_data
sc.render.fps=24*STEPS
for name,ls in frames.items():
 a=bpy.data.actions.new(name);ad.action=a;prevq={}
 for fr,row in enumerate(ls):
  for n,m in row.items():
   b=copy.pose.bones[n];loc,q,scl=m.decompose()
   if n in prevq:q.make_compatible(prevq[n])
   prevq[n]=q.copy();b.rotation_mode='QUATERNION';b.location=loc;b.rotation_quaternion=q;b.scale=scl
   for path in ('location','rotation_quaternion','scale'):b.keyframe_insert(path,frame=fr,group=n)
 for fc in a.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
 a.use_fake_user=True;ad.action=None
 tr=ad.nla_tracks.new();tr.name=name;strip=tr.strips.new(name,0,a);strip.extrapolation='NOTHING';tr.mute=True
for b in copy.pose.bones:b.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT');copy.select_set(True);bpy.context.view_layer.objects.active=copy
for ob in rt:ob.select_set(True)
dst=R/'exports'/'model.glb';dst.parent.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',use_selection=True,export_apply=False,export_attributes=True,export_texcoords=True,export_normals=True,export_yup=True,export_extras=False,export_animations=True,export_force_sampling=True,export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_frame_step=1,export_def_bones=False,export_all_influences=False,export_cameras=False,export_lights=False)
(T/'导出权重.json').write_text(json.dumps(weightreport,ensure_ascii=False,indent=2))
print('RUNTIME',len(names),weightreport,'bytes',dst.stat().st_size,flush=True)
