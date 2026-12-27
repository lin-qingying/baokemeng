"""All evidence is rendered from a cold-open .blend. Only this source contains actual studio/refs."""
from pathlib import Path
import bpy,math
from mathutils import Vector
D=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));sc=bpy.context.scene;cam=sc.camera;rig=bpy.data.objects['Creature.Rig'];sc.render.threads=3;sc.render.threads_mode='FIXED';sc.render.resolution_percentage=100
def shot(n,az,el,size,scale=1.01,target=(0,0,.345),samples=32):
 a,e=math.radians(az),math.radians(el);t=Vector(target);cam.location=t+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*2.7;cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;sc.cycles.samples=samples;sc.render.resolution_x=sc.render.resolution_y=size;sc.render.filepath=str(D/'renders'/(n+'.png'));bpy.ops.render.render(write_still=True)
for n,a,e in [('front',0,0),('side',90,0),('back',180,0),('three_quarter',45,10),('home_match',31,6),('band_side_match',90,6),('band_back_match',180,5),('band_three_match',48,9),('rear_game_match',-145,13)]:shot(n,a,e,640)
for e in (28,33,39):shot('front_e'+str(e),0,e,580,1.12)
shot('face_detail',12,3,520,.65,(0,-.20,.364))
samples={'Idle':(1,13,23),'Walk':(3,9,15),'Run':(3,7,11),'Jump':(5,13,21),'Attack':(5,13,19),'Hit':(3,9,13)}
for n,frames in samples.items():
 rig.animation_data.action=bpy.data.actions[n]
 for fr in frames:
  sc.frame_set(fr)
  if n=='Idle' and fr==23:
   k=next(o.data.shape_keys for o in sc.objects if o.name.startswith('Eye.L'));assert k.key_blocks[1].value>.99
  shot(f'pose_{n.lower()}_{fr:02d}',47,9,350,1.03,(0,0,.37),26)
