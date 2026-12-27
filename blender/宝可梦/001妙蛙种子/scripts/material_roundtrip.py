"""Same camera/lights/seed comparison from a cold-open source and a fresh GLB import. No material replacement."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector,Matrix
D=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];original=[o for o in s.objects if o.parent==r and o.type=='MESH'];imginfo={i.name:bool(i.packed_file) for i in bpy.data.images if i.type=='IMAGE'}
assert all(imginfo.values()),imginfo
alpha=.64;el=.12;target=Vector((0,0,.35));c=s.camera;c.location=target+Vector((math.sin(alpha)*math.cos(el),-math.cos(alpha)*math.cos(el),math.sin(el)))*2.7;c.rotation_euler=(target-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=1.02;s.render.threads_mode='FIXED';s.render.threads=2;s.render.resolution_x=s.render.resolution_y=480;s.render.resolution_percentage=100;s.cycles.samples=34;s.cycles.seed=23
def shot(n):
 s.render.filepath=str(D/'renders'/(n+'.png'));bpy.ops.render.render(write_still=True)
shot('roundtrip_source')
for o in original:o.hide_render=True
bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'bulbasaur_deform.glb'),disable_bone_shape=True)
rr=bpy.data.objects['Creature.Runtime'];mes=[o for o in s.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rr for m in o.modifiers)]
for ob in [rr]+[o.data.shape_keys for o in mes if o.data.shape_keys]:
 if ob.animation_data:
  ob.animation_data.action=None
  for tr in ob.animation_data.nla_tracks:tr.mute=True
for p in rr.pose.bones:p.matrix_basis=Matrix.Identity(4)
for o in mes:
 if o.data.shape_keys:o.data.shape_keys.key_blocks[1].value=0.
s.frame_set(0);bpy.context.view_layer.update();shot('roundtrip_glb');(D/'reports'/'packing.json').write_text(json.dumps(imginfo,indent=2))
