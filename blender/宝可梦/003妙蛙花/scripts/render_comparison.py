"""Render this revision and a separately supplied, unmodified V1 at the very same cameras.
Usage: blender -b -t 2 -P scripts/render_comparison.py -- --v1 /path/to/frozen/model.blend
If --v1 is omitted, only the current asset is rendered; existing V1 images are inert.
"""
from pathlib import Path
import bpy,sys,math,json,hashlib
from mathutils import Vector
D=Path(__file__).resolve().parents[1]
specs={
 'front':(0,0),'side':(90,0),'rear':(180,0),'three-quarter':(45,7),
 'home-calibrated':(0,21),'ref-pro-front':(0,-3),'ref-pro-side':(-90,3),'ref-pro-rear':(180,3),
 'pro-calibrated-oblique':(55,10),'ref-pro-top':(0,82),
 'ref-bandai-1':(49,5),'ref-bandai-2':(83,5),'ref-bandai-3':(180,6),
 'ref-go':(-32,20),'ref-home':(0,17)}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def setup(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];sc.render.engine='CYCLES';sc.cycles.samples=36;sc.cycles.use_denoising=False;sc.cycles.max_bounces=4;sc.render.resolution_x=sc.render.resolution_y=660;sc.render.resolution_percentage=100;sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='Standard'
 return sc,rig
def camera(sc,name,ang):
 az,el=ang;v=Vector((math.sin(math.radians(az))*math.cos(math.radians(el)),-math.cos(math.radians(az))*math.cos(math.radians(el)),math.sin(math.radians(el))));target=Vector((0,0,.99));ca=bpy.data.cameras.new('Comparison · '+name);ob=bpy.data.objects.new('Comparison · '+name,ca);sc.collection.objects.link(ob);ob.location=target+6*v;ob.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();ca.type='ORTHO';ca.ortho_scale=3.55;return ob
def render(sc,path):
 sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
V1=D/'references'/'v1-frozen-renders';V1.mkdir(exist_ok=True)
if '--v1' in sys.argv:
 path=Path(sys.argv[sys.argv.index('--v1')+1]).resolve();sha=digest(path);sc,rig=setup(path)
 for n,ang in specs.items():
  sc.camera=camera(sc,n,ang);render(sc,V1/(n+'.png'))
 (V1/'camera-source.json').write_text(json.dumps({'source_blend_sha256':sha,'camera_specs_az_el':specs,'orthographic_scale_m':3.55,'target':[0,0,.99]},indent=2))
sc,rig=setup(D/'model.blend');cams={}
for n,ang in specs.items():
 cams[n]=camera(sc,n,ang);sc.camera=cams[n];render(sc,D/'renders'/(n+'.png'))
# Renders from actual exported source action tests, not alternate shapes.
for name,frame in [('Idle',13),('Walk',9),('Run',7),('Jump',17),('Attack',14),('Hit',9)]:
 rig.animation_data.action=bpy.data.actions[name];sc.frame_set(frame);sc.camera=cams['three-quarter'];sc.render.resolution_percentage=86;render(sc,D/'renders'/('pose-'+name.lower()+'.png'))
(D/'reports'/'comparison-cameras.json').write_text(json.dumps({'source_blend_sha256':digest(D/'model.blend'),'camera_specs_az_el':specs,'orthographic_scale_m':3.55,'target':[0,0,.99],'action_sample_frames':{'Idle':13,'Walk':9,'Run':7,'Jump':17,'Attack':14,'Hit':9},'reference_camera_note':'The two authored revisions are rendered at exact identical world cameras. Real captured/illustrated views used pose and azimuth estimates, not fake camera calibration.'},ensure_ascii=False,indent=2))
