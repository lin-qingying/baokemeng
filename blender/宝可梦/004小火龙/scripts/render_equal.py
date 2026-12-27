import bpy,math,os
from mathutils import Vector as V
from pathlib import Path
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];r.animation_data.action=None;s.frame_set(0);r['ik_fk']=1.;r['blink_L']=r['blink_R']=0.
from mathutils import Matrix
for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
dest=Path(os.environ['DEST']);dest.mkdir(exist_ok=True,parents=True)
cam=s.camera
s.render.engine='CYCLES';s.cycles.samples=int(os.environ.get('SAMPLES','24'));s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.use_persistent_data=True;s.render.resolution_x=s.render.resolution_y=int(os.environ.get('DIM','480'));s.render.resolution_percentage=100
angles=[('front',0,0),('side',90,0),('back',180,0),('quarter',45,4),('pro-front',0,4),('pro-side',-90,3),('pro-back',180,4),('pro-quarter',38,4)]
if os.environ.get('SHORT'):angles=angles[:4]
if os.environ.get('PRO_ONLY'):angles=angles[4:]
if os.environ.get('RENDER_NAME'):angles=[x for x in angles if x[0]==os.environ['RENDER_NAME']]
for n,a,e in angles:
 v=V((math.sin(math.radians(a))*math.cos(math.radians(e)),-math.cos(math.radians(a))*math.cos(math.radians(e)), math.sin(math.radians(e))))
 cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.location=v*2+V((0,.10,.30));cam.data.ortho_scale=.86;s.render.filepath=str(dest/(n+'.png'));bpy.ops.render.render(write_still=True)
 if n.startswith('pro-'):
  fire=next(o for o in s.objects if o.name.startswith('Tail flame'));fire.hide_render=True;s.render.filepath=str(dest/(n+'-body.png'));bpy.ops.render.render(write_still=True);fire.hide_render=False
