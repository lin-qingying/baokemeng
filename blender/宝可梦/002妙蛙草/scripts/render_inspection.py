"""Render V1 and V2 with *identical* fixed camera transforms and sample settings.
Run from the V2 directory, using V1 file in git history or frozen original:
REVIEW_DEST=... blender -b <model.blend> -t 2 --python scripts/render_inspection.py
The canonical world poses are unchanged; this script neither modifies the model nor saves it.
"""
import bpy,os,math
from pathlib import Path
from mathutils import Vector,Quaternion
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];cam=s.camera
if r.animation_data:r.animation_data.action=None
for p in r.pose.bones:p.location=(0,0,0);p.rotation_euler=(0,0,0);p.scale=(1,1,1)
for n in ['L','R']:r['blink_'+n]=0.
r['ik_fk']=1.;r.update_tag();s.frame_set(0);bpy.context.view_layer.update()
d=Path(os.environ.get('REVIEW_DEST',Path(__file__).resolve().parents[1]/'renders'/'review_after'));d.mkdir(parents=True,exist_ok=True)
s.cycles.samples=72;s.cycles.use_denoising=False;s.cycles.adaptive_threshold=.017;s.render.use_persistent_data=True
s.render.resolution_percentage=100;s.render.resolution_x=s.render.resolution_y=560
# Angles are yaw measured from front (-Y), elevation from horizon. The four
# canonical comparisons use the same world target, scale and pixel grid.
shots=[
 ('front',0,0,(0,-.015,.500),1.55),
 ('side',90,0,(0,-.015,.500),1.55),
 ('back',180,0,(0,-.015,.500),1.55),
 ('home',-42,5,(0,-.015,.500),1.55),
 ('quarter',-45,0,(0,-.015,.500),1.55),
 ('face',-42,5,(0,-.355,.476),.81),
 ('plant',145,50,(0,.085,.733),1.43),
 ('rear-quarter',145,15,(0,-.015,.500),1.55),
]
# Compare the actual same-game recorded views with coarse estimated camera angles.
# They are *not* labelled calibrated orthographic official views.
if os.environ.get('ONLY_CANONICAL')!='1':
 shots+=[
  ('game-front',0,2,(0,-.015,.500),1.55),
  ('game-side',-85,6,(0,-.015,.500),1.55),
  ('game-back',175,5,(0,-.015,.500),1.55),
  ('game-quarter',-35,3,(0,-.015,.500),1.55),
  ('game-rear-upper',155,42,(0,-.015,.500),1.55),
 ]
for n,yaw,el,target,scale in sorted(shots,key=lambda q:0 if q[0]=='home' else 1):
 if os.environ.get('REVIEW_ONLY') and n!=os.environ['REVIEW_ONLY']:continue
 yaw,el=map(math.radians,(yaw,el));off=Vector((math.sin(yaw)*math.cos(el),-math.cos(yaw)*math.cos(el),math.sin(el)));cam.location=Vector(target)+off*3;cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale
 s.render.resolution_x=s.render.resolution_y=420 if n.startswith('game-') else 560
 s.render.filepath=str(d/(n+'.png'));bpy.ops.render.render(write_still=True)

# The HOME promotional raster has visibly pitched leaf attitudes; preserve
# neutral as "home.png". The auxiliary "home-leaf-pose" uses the same rig
# and same camera, recording explicit reversible leaf angles only.
if os.environ.get('ONLY_CANONICAL')!='1' and os.environ.get('REVIEW_ONLY') in (None,'home-leaf-pose'):
 angles={'Lateral.L':-13.5,'Lateral.R':-6.,'Axial.Hind':11.,'Axial.Fore':0.}
 rolls={'Lateral.L':7.,'Lateral.R':-7.,'Axial.Hind':-25.,'Axial.Fore':0.}
 for name,ang in angles.items():
  p=r.pose.bones['Leaf.Base.'+name];direction=p.bone.tail_local-p.bone.head_local
  along=Vector((direction.x,direction.y,0)).normalized();perp=Vector((-along.y,along.x,0));inv=p.bone.matrix_local.to_3x3().inverted()
  q=Quaternion(inv@perp,math.radians(ang)) @ Quaternion(inv@along,math.radians(rolls[name]))
  p.rotation_euler=q.to_euler()
 bpy.context.view_layer.update()
 yaw,el=map(math.radians,(-42,5));off=Vector((math.sin(yaw)*math.cos(el),-math.cos(yaw)*math.cos(el),math.sin(el)));cam.location=Vector((0,-.015,.500))+off*3;cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.55
 s.render.resolution_x=s.render.resolution_y=560
 s.render.filepath=str(d/'home-leaf-pose.png');bpy.ops.render.render(write_still=True)
