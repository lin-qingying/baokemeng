# Run in the authoring blend. The runtime copy is temporary and never saved over it.
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
reset();pre=allpts();np.save(T/'source-neutral.npy',pre);expected={};refbones={};rt={}
for n,end in SPECS.items():
 start(n);rt[n]=[];refbones[n]={}
 for fr in range(1,end+1):
  sc.frame_set(fr);er=rig.evaluated_get(bpy.context.evaluated_depsgraph_get());vals=[]
  for k in defs:
   b=er.pose.bones[k];m=b.bone.matrix_local.inverted()
   if b.parent:m=m@b.parent.bone.matrix_local@b.parent.matrix.inverted()
   m=m@b.matrix;vals.append([tuple(t) for t in m.decompose()])
  rt[n].append(vals)
  if fr in (1,1+(end-1)//2,end):refbones[n][str(fr)]={k:list(er.pose.bones[k].head) for k in defs}
(Path(T)/'reference-bones.json').write_text(json.dumps(refbones));reset();rig.animation_data_clear()
for p in rig.pose.bones:
 for c in list(p.constraints):p.constraints.remove(c)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for b in list(rig.data.edit_bones):
 if not b.use_deform:rig.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
for ob in objs:
 bpy.context.view_layer.objects.active=ob
 for m in list(ob.modifiers):
  if m.type in ('SUBSURF','NODES'):bpy.ops.object.modifier_apply(modifier=m.name)
 # Retain maximum four normalized significant weights AFTER subdivision and BEFORE export.
 for v in ob.data.vertices:
  pairs=sorted([(g.weight,g.group) for g in v.groups if g.weight>1e-9],reverse=True);sel=pairs[:4];su=sum(w for w,g in sel)
  for w,g in pairs[4:]:ob.vertex_groups[g].remove([v.index])
  for w,g in sel:ob.vertex_groups[g].add([v.index],w/su,'REPLACE')
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
def fc(act,dp,ix,seq,g):
 f=act.fcurves.new(dp,index=ix,action_group=g);f.keyframe_points.add(len(seq));f.keyframe_points.foreach_set('co',[v for t,x in enumerate(seq,1) for v in (t,x)])
 for k in f.keyframe_points:k.interpolation='LINEAR'
 f.update()
for n,frames in rt.items():
 a=bpy.data.actions.new(n)
 for i,b in enumerate(defs):
  arr=[np.asarray([f[i][j] for f in frames]) for j in range(3)]
  for j in range(1,len(frames)):
   if arr[1][j-1]@arr[1][j]<0:arr[1][j]*=-1
  for j,(k,ar) in enumerate(zip(['location','rotation_quaternion','scale'],arr)):
   neutral=np.array(([0,0,0],[1,0,0,0],[1,1,1])[j])
   if np.max(np.abs(ar-neutral))<2e-6:continue
   for ix in range(ar.shape[1]):fc(a,'pose.bones["'+b+'"].'+k,ix,ar[:,ix],b)
 ad=rig.animation_data_create();ad.action=None;t=ad.nla_tracks.new();t.name=n;t.strips.new(n,1,a);t.mute=True
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.ops.object.select_all(action='DESELECT')
for ob in objs+[rig]:ob.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(P/'exports'/'charizard.glb'),export_format='GLB',use_selection=True,export_animation_mode='NLA_TRACKS',export_frame_range=False,export_force_sampling=True,export_animations=True,export_anim_slide_to_zero=True,export_rest_position_armature=True,export_yup=True,export_skins=True,export_def_bones=True,export_extras=False,export_cameras=False,export_lights=False,export_apply=False,export_influence_nb=4,export_optimize_animation_size=True,export_image_format='AUTO')
