import bpy, os
from mathutils import Vector
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));O=os.path.join(D,'reports')
bpy.ops.wm.open_mainfile(filepath=os.path.join(D,'model.blend'));sc=bpy.context.scene
sc.cycles.samples=160;sc.cycles.adaptive_threshold=.012;sc.render.resolution_x=sc.render.resolution_y=900
camera=bpy.data.objects['Three-quarter'];camera.hide_set(False);sc.camera=camera
for name,location,point,size in [
 ('Face',(.44,-1.10,.43),(0,-.018,.266),.24),
 ('Forepaws',(.34,-.93,.29),(0,-.062,.132),.200),
 ('Hindpaws',(.44,-1.14,.24),(0,-.014,.042),.25),
 ('EarRoot',(.48,-1.14,.59),(.02,.001,.334),.22),
 ('Tail',(1.10,.60,.51),(.057,.174,.152),.315)
]:
 camera.location=location;camera.rotation_euler=(Vector(point)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=size;sc.render.filepath=os.path.join(D,'renders','detail-'+name.lower()+'.png');bpy.ops.render.render(write_still=True)
