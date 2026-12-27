import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from rig import make_rig
from motion import make_actions
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.;s.render.fps=24
def col(n,parent):cc=bpy.data.collections.new(n);parent.children.link(cc);return cc
top=col('模型 · Creature',s.collection);cols=[col(n,top) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']]
mats={n:material(n,h,t) for n,h,t in [('water','899ad2',None),('plastron','f4df9d','plastron.png'),('carapace','ac633b','carapace.png'),('rim','f5eee0',None),('fin','b5d9e5','fin.png'),('claw','f7f2e7',None),('mark','526eac',None),('ink','3b4c72',None),('eye','211e27','eye.png'),('mouth','623748',None),('tongue','b96f80',None),('soft line','48899c',None),('tail','899ad2','tail.png')]}
C=Maker(cols,mats);ho=head(C);face(C,ho);ell(C,'Neck · collar',(0,-.056,.565),(.101,.085,.079),'water',1,'Neck');shell(C);limbs(C);ears(C);plume(C)
# Additional head volume below the cheek line without shifting the crown / pinna insertions.
for ob in C.obj:
 if ob.name.startswith(('Head ·','Eye.Pigment','Fang.','Cheek.','Nostril.')):
  ob.data.transform(Matrix.Translation((0,0,.842))@Matrix.Diagonal((1.035,1.012,1.069,1))@Matrix.Translation((0,0,-.842)),shape_keys=True)
def meshpts(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);ev.to_mesh_clear();return a.reshape(-1,3)
bpy.context.view_layer.update();pts=np.concatenate([meshpts(o) for o in C.obj]);z0,z1=pts[:,2].min(),pts[:,2].max();sole=pts[pts[:,2]<z0+.0005];off=V(((sole[:,0].max()+sole[:,0].min())/2,(sole[:,1].max()+sole[:,1].min())/2,z0));fac=float(1.0/(z1-z0))
for ob in C.obj:
 ob.data.transform(Matrix.Scale(fac,4)@Matrix.Translation(-off),shape_keys=True)
r=make_rig(col('骨架 · Rig',s.collection),fac,off)
for ob in C.obj:
 ob.parent=r;m=ob.modifiers.new('Skin · Creature.Rig','ARMATURE');m.object=r
 if ob.data.shape_keys:
  side=ob.name[-1];key=ob.data.shape_keys.key_blocks[1];d=key.driver_add('value').driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id=r;v.targets[0].data_path='["blink_'+side+'"]'
# Correct any float / evaluator drift introduced by normalization after the final stack is present.
bpy.context.view_layer.update()
allp=np.vstack([meshpts(o) for o in C.obj]);bot,topz=float(allp[:,2].min()),float(allp[:,2].max());subfac=1.000/(topz-bot)
for ob in C.obj:ob.data.transform(Matrix.Scale(subfac,4)@Matrix.Translation((0,0,-bot)),shape_keys=True)
make_actions(r);s.frame_set(0)
s.frame_start=1;s.frame_end=49
refs=col('观察依据 · References (not exported)',s.collection);refs.hide_render=True;refs.hide_viewport=True
for ix,(fn,label) in enumerate([('art.png','Official Pokedex illustration'),('home.png','HOME raster via mirror'),('scale2.png','Bandai profile photo'),('xyrear.png','XY rear raster')]):
 im=bpy.data.images.load(str(D/'references'/fn),check_existing=True);im.filepath='//references/'+fn;em=bpy.data.objects.new('REF '+label,None);refs.objects.link(em);em.empty_display_type='IMAGE';em.data=im;em.empty_display_size=.6;em.rotation_euler=(math.radians(90),0,0);em.location=(.65*(ix-2.5),.7,.3);em.hide_render=True
st=col('Review · cameras and illumination',s.collection);camdata=bpy.data.cameras.new('Ortho');cam=bpy.data.objects.new('Review camera',camdata);st.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=1.22
cam.location=(1.35,-2.1,.73);cam.rotation_euler=(V((0,.060,.51))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
for name,pt,pow,size in [('Softbox',(-1.5,-2.0,2.8),95,2.),('Fill',(1.6,-1.3,1.8),70,2.3),('Rim',(0,2,2.7),90,2.3)]:
 ld=bpy.data.lights.new(name,'AREA');ld.energy=pow;ld.shape='DISK';ld.size=size;lo=bpy.data.objects.new(name,ld);st.objects.link(lo);lo.location=pt;lo.rotation_euler=(V((0,0,.5))-lo.location).to_track_quat('-Z','Y').to_euler()
world=bpy.data.worlds.new('Diffuse studio');s.world=world;world.use_nodes=True;bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.84,.88,1,1);bg.inputs[1].default_value=.60
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False;s.render.film_transparent=True;s.view_settings.view_transform='Standard';s.render.resolution_percentage=100;s.render.resolution_x=s.render.resolution_y=512
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.overlay.show_overlays=False;sp.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=r
D.joinpath('reports','source.json').write_text(json.dumps({'height_m':1.0,'normalization_factor':fac,'authoring_offset_before_normalization_m':list(off),'collider_rest':list(sole.min(axis=0).astype(float)),'mesh_count':len(C.obj),'cage_vertices':sum(len(o.data.vertices) for o in C.obj),'cage_faces':sum(len(o.data.polygons) for o in C.obj),'cage_quads':sum(len(p.vertices)==4 for o in C.obj for p in o.data.polygons),'bones':dict((p.name,{'parent':p.parent.name if p.parent else None,'deform':p.use_deform}) for p in r.data.bones),'modifiers':{o.name:[m.type for m in o.modifiers] for o in C.obj},'runtime_materials':sorted(set(m.name for o in C.obj for m in o.data.materials))},indent=2,ensure_ascii=False))
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
