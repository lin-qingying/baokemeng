"""Actual GLB import in a new, empty scene; rebuild only the inspection camera/lighting."""
import bpy,os,numpy as np,math,json
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[1];O=R/'renders';O.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=24;bpy.ops.import_scene.gltf(filepath=str(R/'exports'/'model.glb'),merge_vertices=False)
r=bpy.data.objects['Creature.Rig'];ad=r.animation_data;actions={t.name:t.strips[0].action for t in ad.nla_tracks if t.strips}
for t in ad.nla_tracks:t.mute=True
ad.action=None
for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.context.view_layer.update()
sc.render.engine='CYCLES';sc.cycles.samples=32;sc.cycles.use_denoising=False;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=600;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('无色环境光');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.7,.72,.74,1);bg.inputs[1].default_value=.77
sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0.
def light(n,xyz,power,size):
 l=bpy.data.lights.new(n,'AREA');l.energy=power;l.shape='DISK';l.size=size;o=bpy.data.objects.new(n,l);sc.collection.objects.link(o);o.location=xyz;o.rotation_euler=(Vector((0,0,.34))-o.location).to_track_quat('-Z','Y').to_euler()
for z in [('主光',(-1.05,-1.8,2.2),50,1.7),('反光',(1.7,-.55,1.2),10,1.9),('背光',(-.4,1.4,1.7),35,1.15)]:light(*z)
cd=bpy.data.cameras.new('检视');cam=bpy.data.objects.new('检视',cd);sc.collection.objects.link(cam);cd.type='ORTHO';sc.camera=cam
def shot(key,pt,scale,a,e):
 a,e=map(math.radians,(a,e));d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)));cam.location=Vector(pt)+d*2.45;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cd.ortho_scale=scale;sc.render.filepath=str(O/('004-小火龙-GLB冷回读'+key+'.png'));bpy.ops.render.render(write_still=True)
meta=json.load(open(R/'technical'/'骨架元数据.json'));S=meta['S'];base=np.array(meta['base']);shot('斜前裸渲',(np.array((0,.018,.29))-base)*S,.672*S,29,8)
ad.action=actions['Face'];tt=28+float(ad.action.frame_range[0]);sc.frame_set(int(tt),subframe=tt%1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();er=r.evaluated_get(dg);pt=er.matrix_world@er.pose.bones['Head'].head+Vector((0,-.057,.060));shot('合口斜前',pt,.331,24,4);shot('合口近侧',pt,.382,70,4)

# Left/right unilateral blinks and the separate bilateral idle blink, selected on
# cold-imported runtime clips. No Blender source drivers or hidden camera tracks.
for ac,fr,key,angle in [('Face',7,'左眼眨合',27),('Face',15,'右眼眨合',-27),('Idle',22,'双眼眨合',19)]:
 ad.action=actions[ac];tt=fr+float(ad.action.frame_range[0])-1;sc.frame_set(int(tt),subframe=tt%1);bpy.context.view_layer.update();er=r.evaluated_get(bpy.context.evaluated_depsgraph_get());pt=er.matrix_world@er.pose.bones['Head'].head+Vector((0,-.057,.060));shot(key,pt,.326,angle,4)
