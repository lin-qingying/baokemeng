import numpy as np
def make_input(n,typ):
 d=bpy.data.cameras.new(n) if typ=='CAMERA' else bpy.data.lights.new(n,'AREA');o=bpy.data.objects.new(n,d);sceneRig.objects.link(o);return o
(P.parent/'tmp').mkdir(exist_ok=True);cam=make_input('Review.Ortho','CAMERA');cam.data.type='ORTHO';sc.camera=cam
for n,pos,power,size in [('Key',(-3.4,-4.5,5),290,5.0),('Fill',(3,-2,3.5),130,4.5),('Rim',(.7,3,4),180,3.0)]:
 o=make_input(n,'LIGHT');o.location=pos;o.rotation_euler=(V((0,0,.8))-o.location).to_track_quat('-Z','Y').to_euler();o.data.energy=power;o.data.shape='DISK';o.data.size=size
sc.world=bpy.data.worlds.new('Neutral fill');sc.world.color=(.38,.38,.38);sc.render.engine='CYCLES';sc.cycles.samples=64;sc.cycles.use_denoising=False;sc.render.film_transparent=True
sc.view_settings.view_transform='Standard';sc.render.resolution_percentage=100
def render(name,ang,el,dim=440,skip=False):
 az,ee=radians(ang),radians(el);direct=V((sin(az)*cos(ee),-cos(az)*cos(ee),sin(ee)));cam.rotation_euler=(-direct).to_track_quat('-Z','Y').to_euler();right=cam.rotation_euler.to_matrix()@V((1,0,0));up=cam.rotation_euler.to_matrix()@V((0,1,0))
 bpy.context.view_layer.update();pts=np.array([list(q) for o in objects for q in cloud(o)]);xx=pts@np.array(right);yy=pts@np.array(up);cam.data.ortho_scale=max(np.ptp(xx),np.ptp(yy))*1.085;cam.location=direct*5+right*((max(xx)+min(xx))/2)+up*((max(yy)+min(yy))/2)
 if skip:return
 sc.render.resolution_x=sc.render.resolution_y=dim;sc.render.filepath=str(P.parent/'tmp'/(name+'.png'));bpy.ops.render.render(write_still=True)
render('three',33,6,skip=True)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_rotation=cam.rotation_euler.to_quaternion();area.spaces.active.region_3d.view_distance=3.5;area.spaces.active.region_3d.view_location=(0,.1,.84);area.spaces.active.shading.color_type='MATERIAL';area.spaces.active.shading.type='MATERIAL';area.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;sc.frame_start=1;sc.frame_end=49
bpy.ops.wm.save_as_mainfile(filepath=str(P/'model.blend'),compress=True)
if not os.getenv('NO_RENDER'):
 for nm,az,el in [('front',0,0),('three',45,4),('side',90,0),('back',180,0)]:render(nm,az,el)
print('SAVED',P,'scale=',scale,'ground=',zmin)
