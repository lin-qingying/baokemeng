"""Unchanged world-space camera per sheet. No numeric IK markers are used to stand in for an actual rendered foot or face."""
import bpy,math,sys,os,numpy as np
from mathutils import Vector,Matrix
from pathlib import Path
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from rig_common import *
COLD=bool(os.getenv('COLD'));SHORT=bool(os.getenv('MATCHED'))
if COLD:
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.fps=48;bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'model.glb'),merge_vertices=False);s.render.fps=48
 world=bpy.data.worlds.new('检验指向光');s.world=world;world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.74,.79,.86,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.62
 def aim(ob,point):ob.rotation_euler=(Vector(point)-ob.location).to_track_quat('-Z','Y').to_euler()
 for nm,loc,power,size in [('主光',(-2,-3,4),152,3),('侧光',(2.1,-1.3,2.8),81,2.5),('背光',(.8,2.3,3),86,2.4),('胸腹柔光',(.20,-1.55,.37),9.0,2.40)]:
  l=bpy.data.lights.new(nm,'AREA');l.energy=power;l.shape='DISK';l.size=size;o=bpy.data.objects.new(nm,l);s.collection.objects.link(o);o.location=loc;aim(o,(0,0,.45))
 cam=bpy.data.objects.new('固定相机',bpy.data.cameras.new('固定相机'));s.collection.objects.link(cam);s.camera=cam;s.render.engine='CYCLES';s.render.film_transparent=True;s.view_settings.view_transform='Standard';s.view_settings.look='None';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
 rr=bpy.data.objects['Creature.Rig'];nd=[rr]+[o.data.shape_keys for o in s.objects if o.type=='MESH' and o.data.shape_keys];ts={}
 for ob in nd:
  ad=ob.animation_data;ts[ob.name]={t.name:t.strips[0].action for t in ad.nla_tracks if t.strips}
  for t in ad.nla_tracks:t.mute=True
  ad.action=None
 offset=float(ts[rr.name]['Idle'].frame_range[0])
out=Path(os.getenv('VIEW_OUT',str(D/'renders'/'动作裸渲')));out.mkdir(parents=True,exist_ok=True);sc=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get();cam=sc.camera;sc.cycles.use_denoising=False;sc.cycles.samples=int(os.getenv('SAM','15'));sc.cycles.max_bounces=4;sc.render.resolution_x=sc.render.resolution_y=int(os.getenv('SIZE','384'));sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
cams={'动作':((.61,-1,.19),(0,-.045,.53),1.27),'颜面':((.43,-1,.10),(0,-.145,.631),.53),'足底':((1,-.09,.075),(0,-.105,.150),.67),'云尾':((.99,-.2,.04),(.185,.340,.436),.72)}
clips={'动作':{'Idle':[1,8,16,25],'Walk':[1,7,13,19,25],'Run':[1,5.5,9,14.5,18],'Jump':[1,5,13.5,21,27],'Attack':[1,7,14,18.5,25],'Hit':[1,6,11.5,19]},'颜面':{'Face':[1,4,9,18.5,29]},'足底':{'Walk':[1,7,13,19,25],'Run':[1,5.5,9,14.5,18],'Jump':[1,5,13.5,21,27]},'云尾':{'Idle':[1,8,16],'Attack':[1,7,14],'Hit':[1,6,11.5]}}
cams['定侧全身']=((1,-.03,.09),(0,-.095,.522),1.28);clips['定侧全身']={'Walk':[1,5,10,16,25],'Run':[1,5.5,9,14.5,18],'Attack':[1,7,11,14,25],'Hit':[1,4,6,11.5,19],'Jump':[1,5,13.5,21,27]}
cams['收掌与受击']=((.87,-.63,.13),(.020,-.060,.561),.94);clips['收掌与受击']={'Attack':[1,7,11,14,22],'Hit':[1,4,6,11.5,19]}
kind=os.getenv('KIND');early=os.getenv('EARLY');clipfilter=os.getenv('CLIP_FILTER','').split(',') if os.getenv('CLIP_FILTER') else []
for ty,ac in clips.items():
 if kind and ty!=kind:continue
 v,c,sp=cams[ty];cam.location=Vector(c)+Vector(v).normalized()*2.8;cam.rotation_euler=(Vector(c)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=sp
 # A diagnostic fixed world grid is added only to the foot test, never saved or exported.
 if '审查世界地面' not in bpy.data.objects:
  bpy.ops.mesh.primitive_plane_add(size=2.4,location=(0,0,-.00032));floor=bpy.context.object;floor.name='审查世界地面';mm=bpy.data.materials.new('审查世界网格');mm.use_nodes=True;nt=mm.node_tree;ck=nt.nodes.new('ShaderNodeTexChecker');ck.inputs['Color1'].default_value=(.42,.50,.53,1);ck.inputs['Color2'].default_value=(.63,.68,.69,1);ck.inputs['Scale'].default_value=48;uv=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(uv.outputs['UV'],ck.inputs['Vector']);nt.links.new(ck.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color']);floor.data.materials.append(mm)
 bpy.data.objects['审查世界地面'].hide_render=(ty!='足底')
 for name,fs in ac.items():
  if clipfilter and name not in clipfilter:continue
  if SHORT:
   ms={'动作':{'Walk':[7],'Run':[9],'Jump':[13.5],'Attack':[14],'Hit':[6],'Idle':[16]},'颜面':{'Face':[4,9,18.5,29]},'足底':{'Jump':[5,13.5],'Run':[9]},'云尾':{'Attack':[14],'Hit':[6]}};ms['定侧全身']={'Attack':[7,14],'Hit':[6],'Run':[9]};ms['收掌与受击']={'Attack':[7,14],'Hit':[6]};fs=ms[ty].get(name,[])
  if COLD:
   for ob in nd:ob.animation_data.action=ts[ob.name][name]
  else:erase_pose(r,sc);r['blink_L']=r['blink_R']=0.;r.animation_data.action=bpy.data.actions[name]
  for f in fs:
   if early and ty=='动作' and (name not in ['Jump','Attack','Hit'] or f!=fs[2]):continue
   if os.getenv('RESUME') and (out/(ty+'-'+name+'-'+str(f)+'.png')).exists():continue
   fpsample(sc,(f-1)*2+offset if COLD else f);bpy.context.view_layer.update();sc.render.filepath=str(out/(ty+'-'+name+'-'+str(f)+'.png'));bpy.ops.render.render(write_still=True)
