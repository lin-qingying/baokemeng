"""Independent material / facial morph plate rendered from the delivered GLB, not source geometry."""
import sys,os,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'squirtle.glb'));s=bpy.context.scene;s.render.fps=24;r=next(o for o in s.objects if o.type=='ARMATURE');eyes={}
for o in s.objects:
 if o.type=='MESH' and o.data.shape_keys:
  for k in o.data.shape_keys.key_blocks:
   if k.name.startswith('Blink.'):eyes[k.name[-1]]=k
assert set(eyes)==set('LR')
ids=[r]+[o.data.shape_keys for o in s.objects if o.type=='MESH' and o.data.shape_keys]
for idb in ids:
 if idb.animation_data:
  idb.animation_data.action=None
  for tr in idb.animation_data.nla_tracks:tr.mute=True
for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
for k in eyes.values():k.value=0
c=bpy.data.cameras.new('Inspection');cam=bpy.data.objects.new('Roundtrip camera',c);s.collection.objects.link(cam);cam.location=(.26,-1.2,.47);target=V((0,-.038,.399));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();c.type='ORTHO';c.ortho_scale=.295;s.camera=cam
w=bpy.data.worlds.new('Neutral illumination');w.use_nodes=True;s.world=w;n=w.node_tree.nodes.get('Background');n.inputs[0].default_value=(.8,.85,.95,1);n.inputs[1].default_value=.65
for name,pos,power in [('Key',(-1.5,-2,2.8),95),('Fill',(1.6,-1.3,1.8),72)]:
 ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=2.;ob=bpy.data.objects.new(name,ld);s.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=36;s.cycles.use_denoising=False;s.render.film_transparent=True;s.view_settings.view_transform='Standard';s.render.resolution_percentage=100;s.render.resolution_x=s.render.resolution_y=264
dest=Path(os.getenv('DEST',D/'.cache-render'));dest.mkdir(exist_ok=True)
for name in ['open','blink-L','blink-R','jaw']:
 for sd,k in eyes.items():k.value=float(name=='blink-'+sd)
 if name=='jaw':
  from motion import rot
  rot(r,'Jaw',x=8.)
 s.frame_set(0);bpy.context.view_layer.update();s.render.filepath=str(dest/('glb-face-'+name+'.png'));bpy.ops.render.render(write_still=True)
