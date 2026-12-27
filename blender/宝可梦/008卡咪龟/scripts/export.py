"""Build runtime-only rig in memory from sampled constraint results; never save this scene over model.blend."""
import bpy,sys,json,math
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P));from common import *;from mathutils import Matrix;from common import rigreset as reset,SPECS
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];parts=[o for o in bpy.data.objects if o.type=='MESH' and o.parent==r]
eyes=[o for o in parts if o.data.shape_keys];defs=[b.name for b in r.data.bones if b.use_deform]
samples={};shapes={}
for nm,end in SPECS.items():
 reset(r);r.animation_data.action=bpy.data.actions[nm];samples[nm]=[];shapes[nm]=[]
 for twice in range(2,2*end+1):
  s.frame_set(twice//2,subframe=(twice%2)/2);dg=bpy.context.evaluated_depsgraph_get();er=r.evaluated_get(dg);local=[]
  for n in defs:
   b=er.pose.bones[n];m=b.bone.matrix_local.inverted()
   if b.parent:m=m@b.parent.bone.matrix_local@b.parent.matrix.inverted()
   m=m@b.matrix;loc,rot,sca=m.decompose();local.append((tuple(loc),tuple(rot),tuple(sca)))
  samples[nm].append(local);shapes[nm].append([r.get('blink_'+o.name[-1],0) for o in eyes])
reset(r);s.frame_set(0);r.animation_data_clear()
for pb in r.pose.bones:
 for c in list(pb.constraints):pb.constraints.remove(c)
bpy.context.view_layer.objects.active=r;r.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for b in list(r.data.edit_bones):
 if not b.use_deform:r.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
for o in eyes:o.data.shape_keys.animation_data_clear()
# Freeze authoring smoothing only in the temporary copy (keeping independently editable blink targets).
for o in parts:
 bpy.context.view_layer.objects.active=o
 for m in list(o.modifiers):
  if m.type in ('SUBSURF','NODES'):
   bpy.ops.object.modifier_apply(modifier=m.name)
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
s.render.fps=48 # one key per half of the 24 fps source frame, same physical duration.
def track(id,act,n):
 ad=id.animation_data_create();ad.action=None;t=ad.nla_tracks.new();t.name=n;strip=t.strips.new(n,1,act);t.mute=True
def channel(a,path,ix,series,grp):
 fc=a.fcurves.new(path,index=ix,action_group=grp);fc.keyframe_points.add(len(series));ar=[]
 for fr,v in enumerate(series,1):ar.extend((fr,v))
 fc.keyframe_points.foreach_set('co',ar)
 for k in fc.keyframe_points:k.interpolation='LINEAR'
 fc.update()
for nm,frames in samples.items():
 a=bpy.data.actions.new(nm+' • baked')
 for i,n in enumerate(defs):
  pb=r.pose.bones[n];pb.rotation_mode='QUATERNION';vals=[[list(fr[i][j]) for fr in frames] for j in range(3)]
  for j in range(1,len(frames)):
   if sum(x*y for x,y in zip(vals[1][j-1],vals[1][j]))<0:vals[1][j]=[-v for v in vals[1][j]]
  for k,(path,val) in enumerate(zip(['location','rotation_quaternion','scale'],vals)):
   for ix in range(len(val[0])):channel(a,'pose.bones["'+n+'"].'+path,ix,[v[ix] for v in val],n)
 track(r,a,nm)
 for oi,o in enumerate(eyes):
  key=o.data.shape_keys;an=bpy.data.actions.new(nm+' • '+o.name);shape=key.key_blocks[1];fc=an.fcurves.new(shape.path_from_id('value'));series=[f[oi] for f in shapes[nm]]
  for fr,val in enumerate(series,1):fc.keyframe_points.insert(fr,val,options={'FAST'}).interpolation='LINEAR'
  fc.update();track(key,an,nm)
for pb in r.pose.bones:pb.matrix_basis=Matrix.Identity(4)
s.frame_set(0);bpy.ops.object.select_all(action='DESELECT')
for o in parts+[r]:o.select_set(True)
bpy.context.view_layer.objects.active=r
file=D/'exports'/'wartortle.glb'
bpy.ops.export_scene.gltf(filepath=str(file),export_format='GLB',use_selection=True,export_animation_mode='NLA_TRACKS',export_frame_range=False,export_force_sampling=True,export_animations=True,export_anim_slide_to_zero=True,export_rest_position_armature=True,export_yup=True,export_skins=True,export_morph=True,export_def_bones=True,export_extras=False,export_cameras=False,export_lights=False,export_apply=False,export_influence_nb=4,export_optimize_animation_size=True)
print('GLB',file,file.stat().st_size)
