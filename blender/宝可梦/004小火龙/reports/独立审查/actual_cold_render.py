import bpy,math,json
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'004_new'/'动态二版'
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=24
bpy.ops.import_scene.gltf(filepath=str(P/'exports'/'model.glb'),merge_vertices=False)
r=bpy.data.objects['Creature.Rig'];tracks={t.name:t.strips[0].action for t in r.animation_data.nla_tracks}; 
for t in r.animation_data.nla_tracks:t.mute=True
r.animation_data.action=None
for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.context.view_layer.update()
# Independent simple lighting, no original project camera, materials as embedded in .glb.
sc.world=bpy.data.worlds.new('audit_world');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.36,.36,.36,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.7
def light(name,pos,w,size):
 dat=bpy.data.lights.new(name,'AREA');dat.energy=w;dat.shape='DISK';dat.size=size;o=bpy.data.objects.new(name,dat);sc.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,.3))-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(-1,-1.5,2),75,1.3);light('Fill',(1,-.8,.9),32,1.1);light('Rim',(0,1,1.9),50,1.1)
camdata=bpy.data.cameras.new('Audit');camdata.type='ORTHO';cam=bpy.data.objects.new('Audit',camdata);sc.collection.objects.link(cam);sc.camera=cam
sc.render.engine='CYCLES';sc.cycles.samples=14;sc.cycles.use_denoising=False;sc.render.resolution_x=sc.render.resolution_y=460;sc.render.resolution_percentage=100;sc.render.film_transparent=False
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0005));plane=bpy.context.object;plane.name='audit_only_ground'
mat=bpy.data.materials.new('audit floor');mat.diffuse_color=(.35,.38,.42,1);plane.data.materials.append(mat)
def pose(act,frame):
 if act is None:
  r.animation_data.action=None
  for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
  sc.frame_set(0)
 else:
  a=tracks[act];r.animation_data.action=a;f=frame+float(a.frame_range[0])-1;sc.frame_set(int(f),subframe=f%1)
 bpy.context.view_layer.update()
def render(name,act,frame,angle,look,scale,ground=False):
 pose(act,frame)
 plane.hide_render=not ground
 v=Vector((math.sin(math.radians(angle)), -math.cos(math.radians(angle)),.07)).normalized()
 cam.location=Vector(look)+v*3
 cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();camdata.ortho_scale=scale
 sc.render.filepath=str(A/(name+'.png'));bpy.ops.render.render(write_still=True)
render('cold_rest',None,0,32,(0,.10,.3),.78,True)
render('cold_closed_eye', 'Face',7,25,(0,-.05,.45),.34)
render('cold_closed_mouth_side','Face',29,88,(0,-.05,.45),.34)
render('cold_walk_f1','Walk',1,65,(0,.05,.31),1.10,True)
render('cold_walk_f17','Walk',17,65,(0,.05,.31),1.10,True)
render('cold_run_air','Run',11,65,(0,-.14,.31),1.10,True)
render('cold_jump_top','Jump',17,65,(0,.05,.38),.95,True)
render('cold_attack_15','Attack',15,39,(0,.05,.3),.78,True)
