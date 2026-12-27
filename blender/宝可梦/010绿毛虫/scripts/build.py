from pathlib import Path
import sys
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P))
from common import *
import geometry,rig,motion
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.;s.render.fps=24
def col(n,p):c=bpy.data.collections.new(n);p.children.link(c);return c
top=col('模型 · Creature',s.collection);cc=[col(n,top) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']]
mats={n:material(n,h,t) for n,h,t in [('Mantle','80c764','abdomen.png'),('Leaf','6eb54f',None),('Muzzle green','7cbb64',None),('Lip fold','4c7941',None),('Cream','e2cc78',None),('Coral','c84e52',None),('Eye gold','ffe36c',None),('Iris.L','151a1c','eye-L.png'),('Iris.R','151a1c','eye-R.png')]}
part=geometry.main(cc,mats);bpy.context.view_layer.update();pts=np.concatenate([meshpts(o) for o in part]);z0,z1=pts[:,2].min(),pts[:,2].max();near=pts[pts[:,2]<z0+.00018];offset=V((*((near.max(0)+near.min(0))*.5)[:2],z0));fac=float(.300/(z1-z0))
for o in part:o.data.transform(Matrix.Scale(fac,4)@Matrix.Translation(-offset),shape_keys=True)
r=rig.setup(col('骨架 · Rig',s.collection),fac,offset)
for o in part:
 o.parent=r;m=o.modifiers.new('Skin • Caterpie','ARMATURE');m.object=r
 if o.data.shape_keys:
  k=o.data.shape_keys.key_blocks[1];driver=k.driver_add('value').driver;driver.type='AVERAGE';v=driver.variables.new();v.targets[0].id=r;v.targets[0].data_path='["blink_'+o.name[-1]+'"]'
# Authoring only: the visible handle sits clear of its tiny foot; local target returns to the pad.
widgets=col('Widgets · 仅编辑',s.collection);widgets.hide_render=True;widgets.hide_viewport=True
def wire(n,verts,edges):
 me=bpy.data.meshes.new(n);me.from_pydata(verts,edges,[]);o=bpy.data.objects.new(n,me);widgets.objects.link(o);o.hide_render=True;return o
M=24;ring=wire('Widget.Pad',[(cos(i*2*pi/M),0,sin(i*2*pi/M)) for i in range(M)],[(i,(i+1)%M) for i in range(M)])
ring2=wire('Widget.Root',[(cos(i*2*pi/M),0,sin(i*2*pi/M)) for i in range(M)]+[(0,0,1.3),(-.15,0,1),(.15,0,1)],[(i,(i+1)%M) for i in range(M)]+[(24,25),(24,26)])
for pb in r.pose.bones:
 if pb.name=='Root' or pb.name.startswith('IK.'):
  pb.custom_shape=ring2 if pb.name=='Root' else ring;pb.use_custom_shape_bone_size=False;radius=.049 if pb.name=='Root' else .006;pb.custom_shape_scale_xyz=(radius,)*3
motion.actions(r,part);s.frame_set(0);s.frame_start=1;s.frame_end=max(SPECS.values());rigreset(r)
st=col('Review · lighting',s.collection);cam=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Orthographic'));st.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=.42;cam.location=(.63,-.9,.26);cam.rotation_euler=(V((0,-.01,.15))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
for name,pos,power,size in [('Softbox',(-1.4,-1.8,2.2),78,1.90),('Fill',(1.8,-1.1,1.7),43,2.20),('Rim',(.1,1.7,2.0),42,2.25)]:
 ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.size=size;lo=bpy.data.objects.new(name,ld);st.objects.link(lo);lo.location=pos;lo.rotation_euler=(V((0,0,.14))-lo.location).to_track_quat('-Z','Y').to_euler()
world=bpy.data.worlds.new('Neutral fill');s.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.88,.89,.90,1);world.node_tree.nodes['Background'].inputs[1].default_value=.61
s.render.engine='CYCLES';s.cycles.use_denoising=False;s.cycles.samples=24;s.render.film_transparent=True;s.view_settings.view_transform='Standard';s.render.resolution_x=s.render.resolution_y=512;s.render.resolution_percentage=100
ref=col('参考 · 禁止导出',s.collection);ref.hide_render=True;ref.hide_viewport=True
for i,fn in enumerate(['japan.png','home.png','frame1.png','frame2.png','frame3.png']):
 im=bpy.data.images.load(str(D/'references'/fn));im.filepath='//references/'+fn;o=bpy.data.objects.new('Ref.'+fn,None);ref.objects.link(o);o.empty_display_type='IMAGE';o.data=im;o.empty_display_size=.38;o.rotation_euler=(pi/2,0,0);o.location=(i*.4,1,.2);o.hide_render=True
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.shading.type='MATERIAL';sp.overlay.show_overlays=False;sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
print('SCALE',fac,'OFFSET',list(offset))
