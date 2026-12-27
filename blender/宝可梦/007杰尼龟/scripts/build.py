import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from rig import make_rig
from motion import make_actions,protect_elbows
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.;s.render.fps=24
def col(n,parent):cc=bpy.data.collections.new(n);parent.children.link(cc);return cc
top=col('模型 · Creature',s.collection);cols=[col(n,top) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']]
mats={n:material(n,h,t) for n,h,t in [('water','5aaed0',None),('plastron','f4df9d','plastron.png'),('carapace','ac633b','carapace.png'),('rim','f7efe1',None),('eye','211e27','eye.png'),('mouth','623748',None),('tongue','b96f80',None),('soft line','48899c',None),('lid crease','294f60',None),('tail','5aaed0','tail.png')]}
C=Maker(cols,mats);ho=head(C);face(C,ho);ell(C,'Neck · collar',(0,-.022,.314),(.043,.037,.028),'water',1,'Neck');shell(C);limbs(C);curled(C)
def meshpts(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);ev.to_mesh_clear();return a.reshape(-1,3)
bpy.context.view_layer.update();pts=np.concatenate([meshpts(o) for o in C.obj]);z0,z1=pts[:,2].min(),pts[:,2].max();sole=pts[pts[:,2]<z0+.0005];off=V(((sole[:,0].max()+sole[:,0].min())/2,(sole[:,1].max()+sole[:,1].min())/2,z0));fac=float(.5/(z1-z0))
for ob in C.obj:
 ob.data.transform(Matrix.Scale(fac,4)@Matrix.Translation(-off),shape_keys=True)
r=make_rig(col('骨架 · Rig',s.collection),fac,off)
for ob in C.obj:
 ob.parent=r;m=ob.modifiers.new('Skin · Creature.Rig','ARMATURE');m.object=r
 if ob.data.shape_keys:
  side=ob.name[-1];key=ob.data.shape_keys.key_blocks[1];d=key.driver_add('value').driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id=r;v.targets[0].data_path='["blink_'+side+'"]'
# Correct any float / evaluator drift introduced by normalization after the final stack is present.
bpy.context.view_layer.update()
allp=np.vstack([meshpts(o) for o in C.obj]);bot,topz=float(allp[:,2].min()),float(allp[:,2].max());subfac=.500/(topz-bot)
for ob in C.obj:ob.data.transform(Matrix.Scale(subfac,4)@Matrix.Translation((0,0,-bot)),shape_keys=True)
# Wire-only authoring widgets; no animation/control geometry in the runtime export.
wc=col('Widgets · authoring only',s.collection);wc.hide_render=True;wc.hide_viewport=True
def widget(label,verts,edges):
 me=bpy.data.meshes.new(label);me.from_pydata(verts,edges,[]);o=bpy.data.objects.new(label,me);wc.objects.link(o);o.hide_render=True;return o
J=32;ring=widget('Widget · wrist ankle',[(cos(2*pi*i/J),sin(2*pi*i/J),0) for i in range(J)],[(i,(i+1)%J) for i in range(J)])
diamond=widget('Widget · pole',[(0,0,1),(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,-1)],[(0,1),(0,2),(0,3),(0,4),(5,1),(5,2),(5,3),(5,4),(1,2),(2,3),(3,4),(4,1)])
for pb in r.pose.bones:
 if pb.name.startswith(('Pole.','IK.')) or pb.name=='Root':
  pb.custom_shape=diamond if pb.name.startswith('Pole.') else ring;pb.use_custom_shape_bone_size=False
  rr=.015 if pb.name.startswith('Pole.') else .027 if pb.name!='Root' else .122;pb.custom_shape_scale_xyz=(rr,rr,rr)
  pb.bone.color.palette='THEME03' if pb.name.startswith('IK.') else 'THEME04'
make_actions(r);arm_fixes=protect_elbows(r);s.frame_set(0)
s.frame_start=1;s.frame_end=49
refs=col('观察依据 · References (not exported)',s.collection);refs.hide_render=True;refs.hide_viewport=True
for ix,(fn,label) in enumerate([('art.png','JP official artwork'),('home.png','HOME raster via mirror'),('bandai2.png','Scale World near side'),('xy-rear.png','XY rear sprite'),('pro-front-source.jpg','3DS screen front'),('pro-back-source.jpg','3DS screen rear'),('scale3.png','Scale World rear')]):
 im=bpy.data.images.load(str(D/'references'/fn),check_existing=True);im.filepath='//references/'+fn;em=bpy.data.objects.new('REF '+label,None);refs.objects.link(em);em.empty_display_type='IMAGE';em.data=im;em.empty_display_size=.6;em.rotation_euler=(math.radians(90),0,0);em.location=(.65*(ix-2.5),.7,.3);em.hide_render=True
st=col('Review · cameras and illumination',s.collection);camdata=bpy.data.cameras.new('Ortho');cam=bpy.data.objects.new('Review camera',camdata);st.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=.76
cam.location=(1.15,-1.8,.60);cam.rotation_euler=(V((0,.075,.30))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
for name,pt,pow,size in [('Softbox',(-1.5,-2.0,2.8),95,2.),('Fill',(1.6,-1.3,1.8),70,2.3),('Rim',(0,2,2.7),90,2.3)]:
 ld=bpy.data.lights.new(name,'AREA');ld.energy=pow;ld.shape='DISK';ld.size=size;lo=bpy.data.objects.new(name,ld);st.objects.link(lo);lo.location=pt;lo.rotation_euler=(V((0,0,.3))-lo.location).to_track_quat('-Z','Y').to_euler()
world=bpy.data.worlds.new('Diffuse studio');s.world=world;world.use_nodes=True;bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.84,.88,1,1);bg.inputs[1].default_value=.60
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False;s.render.film_transparent=True;s.view_settings.view_transform='Standard';s.render.resolution_percentage=100;s.render.resolution_x=s.render.resolution_y=512
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.overlay.show_overlays=False;sp.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=r
D.joinpath('reports','source.json').write_text(json.dumps({'height_m':.5,'wrist_retraction_projections':arm_fixes,'normalization_factor':fac,'authoring_offset_before_normalization_m':list(off),'collider_rest':list(sole.min(axis=0).astype(float)),'mesh_count':len(C.obj),'cage_vertices':sum(len(o.data.vertices) for o in C.obj),'cage_faces':sum(len(o.data.polygons) for o in C.obj),'cage_quads':sum(len(p.vertices)==4 for o in C.obj for p in o.data.polygons),'bones':dict((p.name,{'parent':p.parent.name if p.parent else None,'deform':p.use_deform}) for p in r.data.bones),'modifiers':{o.name:[m.type for m in o.modifiers] for o in C.obj},'runtime_materials':sorted(set(m.name for o in C.obj for m in o.data.materials))},indent=2,ensure_ascii=False))
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
