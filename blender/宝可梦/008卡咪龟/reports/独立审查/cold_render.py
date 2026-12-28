import bpy,math
from pathlib import Path
from mathutils import Vector,Matrix
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'008_new'/'终审候选'
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=48;bpy.ops.import_scene.gltf(filepath=str(P/'exports'/'model.glb'),merge_vertices=False)
rig=bpy.data.objects['Creature.Rig'];nodes=[rig]+[o.data.shape_keys for o in sc.objects if o.type=='MESH' and o.data.shape_keys]
tracks={}
for o in nodes:
 ad=o.animation_data;tracks[o.name]={t.name:t.strips[0].action for t in ad.nla_tracks if len(t.strips)}
 for t in ad.nla_tracks:t.mute=True
 ad.action=None
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
for o in nodes[1:]:
 for k in o.key_blocks:k.value=0.
sc.frame_set(0);bpy.context.view_layer.update()
# Independent stage, no imported modeler lights, camera, floor.
sc.world=bpy.data.worlds.new('AuditWorld');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.40,.40,.40,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.65
def light(n,pos,power,size):
 d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,.45))-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(-1.8,-2.5,3.2),195,1.8);light('Fill',(2,-1.5,1.8),95,1.4);light('Rim',(0,2,3.1),140,1.7)
camdata=bpy.data.cameras.new('AuditCamera');camdata.type='ORTHO';cam=bpy.data.objects.new('AuditCamera',camdata);sc.collection.objects.link(cam);sc.camera=cam
sc.render.engine='CYCLES';sc.cycles.samples=18;sc.cycles.use_denoising=False;sc.render.resolution_x=sc.render.resolution_y=430;sc.render.resolution_percentage=100;sc.render.film_transparent=False
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0005));floor=bpy.context.object;floor.name='audit only floor';mat=bpy.data.materials.new('audit floor');mat.diffuse_color=(.34,.37,.40,1);floor.data.materials.append(mat)
def pose(act,fr):
 if act is None:
  for o in nodes:o.animation_data.action=None
  for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
  for o in nodes[1:]:
   for k in o.key_blocks:k.value=0
  tt=0
 else:
  for o in nodes:o.animation_data.action=tracks[o.name][act]
  tt=(fr-1)*2+tracks[rig.name][act].frame_range[0]
 sc.frame_set(int(tt),subframe=tt%1);bpy.context.view_layer.update()
def render(n,act,fr,az,look,scale,ground=False):
 pose(act,fr);floor.hide_render=not ground
 v=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),.08)).normalized();cam.location=Vector(look)+3.6*v;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();camdata.ortho_scale=scale
 sc.render.filepath=str(A/(n+'.png'));bpy.ops.render.render(write_still=True)
render('008-卡咪龟-独立冷渲中立',None,0,32,(0,.07,.5),1.14,True)
render('008-卡咪龟-独立冷渲闭眼','Face',9,25,(0,-.10,.71),.51)
render('008-卡咪龟-独立冷渲张颌','Face',18.5,32,(0,-.10,.71),.51)
render('008-卡咪龟-独立冷渲奔跑腾空','Run',9,73,(0,-.12,.51),1.38,True)
render('008-卡咪龟-独立冷渲跳跃腾空','Jump',13.5,70,(0,.02,.64),1.43,True)
render('008-卡咪龟-独立冷渲出掌','Attack',14,64,(0,-.02,.53),1.15,True)
render('008-卡咪龟-独立冷渲受击','Hit',6,64,(0,-.02,.53),1.15,True)
