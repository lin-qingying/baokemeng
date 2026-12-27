"""Cold-open real geometry from V2 or prior V1, same cameras and identical jaw-only closed pose for both."""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector,Euler,Matrix
D=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
src=Path(args[0]) if args else D/'model.blend';out=Path(args[1]) if len(args)>1 else D/'renders'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;cam=sc.camera;rig=bpy.data.objects['Creature.Rig']
sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.samples=24;sc.cycles.use_denoising=False
sc.render.resolution_percentage=100;sc.render.resolution_x=sc.render.resolution_y=600
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=True
def shot(name,a,e,scale=1.01,target=(0,0,.345),closed=False):
 t=Vector(target);a,e=map(math.radians,(a,e));cam.location=t+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*2.7;cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 jaw=rig.pose.bones['Jaw'];q=jaw.bone.matrix_local.to_quaternion();jaw.rotation_mode='QUATERNION';jaw.rotation_quaternion=q.inverted()@Euler(tuple(math.radians(v) for v in ((-6 if closed else 0),0,0))).to_quaternion()@q
 rig.update_tag();bpy.context.view_layer.update();sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
# Uncalibrated approximate camera poses from original gameplay capture: rear is pronounced underside;
# screenshot UI clips bottom, so not an exact full silhouette. No per-body-part scale, no warp.
for name,a,e,cl in [('pro_front_match',-5,5,True),('pro_side_match',-92,-2,True),('pro_rear_match',180,-48,True),('pro_quarter_match',-34,8,True),('audit_home',31,6,False),('audit_front',0,0,False),('audit_side',90,0,False),('audit_back',180,0,False),('audit_face',31,6,False)]:
 if name=='audit_face':shot(name,a,e,.76,(0,-.23,.40),cl)
 else:shot(name,a,e,closed=cl)
