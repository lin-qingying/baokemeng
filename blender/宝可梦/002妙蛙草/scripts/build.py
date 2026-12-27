import bpy,sys,os,math,json
from pathlib import Path
scriptdir=Path(__file__).resolve().parent;sys.path.insert(0,str(scriptdir))
from geometry import *
from rig import *
from anatomy import *
from plant import *
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1;sc.render.fps=24;bpy.context.preferences.filepaths.save_version=0
def coll(n,parent):
 c=bpy.data.collections.new(n);parent.children.link(c);return c
fam=coll('模型 · Creature',sc.collection)
G=[coll(n,fam) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']]
rg=coll('骨架 · Rig',sc.collection);studio=coll('检查 · Studio',sc.collection)
rig=make_rig(rg)
def drawEye(d,w,h):
 # white sclera at lateral edge; iris curves clipped by upper lid of triangular eye. Clean dark outline.
 d.rectangle((0,0,w,h),fill='#26383c');d.rectangle((0,h*.064,w,h*.936),fill='#fff8ed')
 d.ellipse((w*.12,-.42*h,w*.79,1.43*h),fill='#6c292e');d.ellipse((w*.135,-.40*h,w*.776,1.4*h),fill='#df5261')
 d.ellipse((w*.25,-.37*h,w*.50,.83*h),fill='#281e2a')
 d.rectangle((0,0,w,h*.055),fill='#26383c');d.rectangle((0,h*.948,w,h),fill='#425054');d.rectangle((w*.978,0,w,h),fill='#354448')
def drawLeaf(d,w,h):
 d.rectangle((0,0,w,h),fill='#438735')
 d.polygon([(0,h*.480),(.89*w,h*.499),(w*.99,h*.500),(.89*w,h*.504),(0,h*.52)],fill='#346e3e')
 for t in [.29,.44,.60,.76]:
  for s in [-1,1]:
   d.polygon([(t*w,h*.5),((t+.104)*w,h*(.50+s*.258)),((t+.03)*w,h*(.50+s*.050))],fill='#438643')
M={k:material(n,col) for k,(n,col) in {'skin':('Dermis','5ac2d3'),'ivory':('Enamel & claws','f5efe7'),'ink':('Nostril','36575b'),'ear':('Inner ear','39464e'),'oral':('Mouth lining','593841'),'tongue':('Tongue','ce727e'),'bud':('Bud • rose','e13e6b'),'budshadow':('Bud • fold','ce3760'),'calyx':('Calyx','4c873f')}.items()}
M['eye']=material('Eye • handpaint','df5261',texture('iris.png',512,256,drawEye),.55);M['leaf']=material('Leaf • handpaint','529945',texture('blade.png',768,384,drawLeaf))
eyes=build_anatomy(G,M);flora(G[3],M)
parts=[o for g in G for o in g.objects]
# Fourth registered-view correction: raise the facial mass by tipping the skull from the neck;
# enlarge the triangular ears about their own bases. Apply to all sculpt controls + face shape keys.
pivot=V((0,-.205,.44));HT=Matrix.Translation(V((0,0,.039))+pivot) @ Matrix.Rotation(-.127,4,'X') @ Matrix.Translation(-pivot)
def earT(n):
 sign=1 if n.endswith('.L') else -1;c=V((.185*sign,-.30,.545));return Matrix.Translation(c)@Matrix.Scale(1.19,4)@Matrix.Translation(-c)
for o in [*G[1].objects,*G[4].objects]:o.data.transform(HT@(earT(o.name) if o.name.startswith('Ear.') else Matrix.Identity(4)),shape_keys=True)
# Bud sits among the upper blades, not above a visible pole. Its crown must be the highest point.
BP=V((0,.125,.622));BT=Matrix.Translation(BP+V((0,-.036,0)))@Matrix.Diagonal((1.,1.,1.22,1.))@Matrix.Translation(-BP)
for o in G[3].objects:
 if o.name=='Bud.Overlap':o.data.transform(BT)
 elif o.name=='Bud.Calyx':o.data.transform(Matrix.Translation((0,-.036,0)))
 else:o.data.transform(Matrix.Translation((0,-.036,.008)))
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for b in rig.data.edit_bones:
 if b.name=='Neck':b.tail=HT@b.tail
 if b.name in ('Head','Jaw') or b.name.startswith(('Eye.','Ear.')):
  tt=HT@(earT(b.name) if b.name.startswith('Ear.') else Matrix.Identity(4));b.head=tt@b.head;b.tail=tt@b.tail
 if b.name=='Bud.Crown':b.head=BT@b.head;b.tail=BT@b.tail
 if b.name.startswith('Leaf.'):b.head+=V((0,-.036,.008));b.tail+=V((0,-.036,.008))
 if b.name=='Bud.Base':b.tail=BT@b.tail
bpy.ops.object.mode_set(mode='OBJECT')
# neutral lowest point to apex in the export-evaluated meshes. Bake common scale and offset in data, not Object transforms.
def bounds(objs):
 dg=bpy.context.evaluated_depsgraph_get();dg.update();a=[] 
 for o in objs:
  ev=o.evaluated_get(dg);me=ev.to_mesh();arr=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',arr);a.append(arr.reshape(-1,3));ev.to_mesh_clear()
 a=np.concatenate(a);return a.min(axis=0),a.max(axis=0)
low,hi=bounds(parts);s=1./(hi[2]-low[2]);dg=bpy.context.evaluated_depsgraph_get();bodyev=bpy.data.objects['Body.Continuous'].evaluated_get(dg);bodyme=bodyev.to_mesh();verts=np.array([list(v.co) for v in bodyme.vertices]);contact=verts[verts[:,2]<verts[:,2].min()+.001];mid=(contact.max(axis=0)+contact.min(axis=0))/2;bodyev.to_mesh_clear();off=Vector((-float(mid[0]),-float(mid[1]),-float(low[2])));T=Matrix.Scale(s,4)@Matrix.Translation(off)
for o in parts:o.data.transform(T,shape_keys=True)
# transform editable bones in edit mode
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for b in rig.data.edit_bones:
 b.head=T@b.head;b.tail=T@b.tail
b=rig.data.edit_bones['Root'];step=b.head.copy();b.head-=step;b.tail-=step
bpy.ops.object.mode_set(mode='OBJECT')
for ob in parts:
 am=ob.modifiers.new('Skin • Creature.Rig','ARMATURE');am.object=rig;ob.parent=rig
for ob in eyes:
 side=ob.name[-1];rig['blink_'+side]=0.;rig.id_properties_ui('blink_'+side).update(min=0,max=1,description='Continuous independent lid closure')
 k=ob.data.shape_keys.key_blocks['Blink.'+side];f=k.driver_add('value');v=f.driver.variables.new();v.name='blink';v.targets[0].id=rig;v.targets[0].data_path='["blink_'+side+'"]';f.driver.expression='blink'
def look(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
camera=bpy.data.cameras.new('Orthographic inspection');cam=bpy.data.objects.new('Inspection.Camera',camera);studio.objects.link(cam);camera.type='ORTHO';camera.ortho_scale=1.65;cam.location=(-2,-3,1.25);look(cam,(0,-.035,.48));sc.camera=cam
def light(n,loc,power,size):
 d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;ob=bpy.data.objects.new(n,d);studio.objects.link(ob);ob.location=loc;look(ob,(0,0,.4))
light('Key',(-2,-3,4),245,3);light('Soft fill',(2.5,-1.1,2.5),115,3);light('Rim',(.5,2.9,3.4),185,2.5)
sc.world=bpy.data.worlds.new('Soft grey world');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.68,.73,.78,1);bg.inputs[1].default_value=.51
sc.render.engine='CYCLES';sc.cycles.samples=48;sc.cycles.max_bounces=2;sc.cycles.adaptive_threshold=.023;sc.cycles.use_denoising=False;sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA';sc.render.resolution_x=sc.render.resolution_y=640;sc.render.resolution_percentage=100;sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
for ob in studio.objects:ob.hide_set(True)
rig.show_in_front=False
for ob in bpy.context.selected_objects:ob.select_set(False)
bpy.context.view_layer.objects.active=rig
# source file opens in material colour with studio camera framing
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.shading.type='MATERIAL';sp.overlay.show_overlays=False;sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion();sp.region_3d.view_distance=2;sp.region_3d.view_location=(0,0,.48)
from motion import add_actions
add_actions(rig)
rig['ik_fk']=1;rig.update_tag();sc.frame_set(0);bpy.context.view_layer.update()
# Optional first-party visual guides are kept separate from all runtime geometry and textures.
refs=coll('参考 · 非导出',sc.collection);refs.hide_render=True;refs.hide_viewport=True
for nm,filename,xx in [('Official art','dex-art.png',-.8),('HOME render (raster mirror)','home-render.png',.8)]:
 im=bpy.data.images.load(str(D/'references'/filename),check_existing=True);im.pack();o=bpy.data.objects.new(nm,None);refs.objects.link(o);o.empty_display_type='IMAGE';o.data=im;o.empty_display_size=1.15;o.location=(xx,.5,.5);o.rotation_euler=(math.pi/2,0,0)
# Reusable thin wire handles; hidden helpers are never selected for runtime export.
widgets=coll('Widgets · 不导出',sc.collection);widgets.hide_render=True
def widget(n,pts):
 me=bpy.data.meshes.new(n);me.from_pydata(pts,[(i,(i+1)%len(pts)) for i in range(len(pts))],[]);ob=bpy.data.objects.new(n,me);widgets.objects.link(ob);ob.hide_set(True);return ob
foot=widget('WGT.IK',[(-.082,-.102,0),(.082,-.102,0),(.105,-.04,0),(.105,.064,0),(.063,.094,0),(-.063,.094,0),(-.105,.064,0),(-.105,-.04,0)])
pole=widget('WGT.Pole',[(0,-.035,0),(.035,0,0),(0,.035,0),(-.035,0,0)])
master=widget('WGT.Root',[(.35*cos(i*2*pi/36),0,.35*sin(i*2*pi/36)) for i in range(36)])
for pb in rig.pose.bones:
 if pb.name.startswith('IK.'):pb.custom_shape=foot;pb.use_custom_shape_bone_size=False;pb.bone.color.palette='THEME04'
 elif pb.name.startswith('Pole.'):pb.custom_shape=pole;pb.use_custom_shape_bone_size=False;pb.bone.color.palette='THEME03'
 elif pb.name.startswith('Target.'):pb.bone.color.palette='THEME13'
 elif pb.name=='Root':pb.custom_shape=master;pb.use_custom_shape_bone_size=False;pb.bone.color.palette='THEME09'
readme=bpy.data.texts.new('READ ME');readme.write('Ivysaur / #0002. Artist rig: IK=1, FK=0. Alternate limb IK, jaw, leaf, bud, ears, independent eyes/blink. Use Action Editor to select six motion tests. Neutral frame 0. External reference provenance in references/sources.md. No game integration.')
for im in bpy.data.images:
 for folder in ('textures','references'):
  if (D/folder/im.name).exists():im.filepath='//'+folder+'/'+im.name
bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
print('SAVED',bounds(parts),flush=True)
