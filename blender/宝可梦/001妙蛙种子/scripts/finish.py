# Executed in build.py shared namespace; author actions on IK controls, bake runtime rig independently.
from mathutils import Euler
acts={};blinkvals={};eyeobjs=[o for o in parts if o.data.shape_keys];shacts={}
def reset_pose():
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 rig['blink_L']=0.;rig['blink_R']=0.;rig.update_tag()
def rotw(r,n,e): # animator-space XYZ delta in parent rest frame
 p=r.pose.bones[n];q=p.bone.matrix_local.to_quaternion();p.rotation_quaternion=q.inverted()@Euler(tuple(radians(a) for a in e)).to_quaternion()@q
def locw(r,n,xyz):
 p=r.pose.bones[n];p.location=p.bone.matrix_local.to_quaternion().inverted()@V(xyz)
def key_pose(r,fr):
 for p in r.pose.bones:
  if p.name.startswith(('Pole.','Target.')):continue
  for prop in ('rotation_quaternion','location','scale'):p.keyframe_insert(prop,frame=fr,group=p.name)
def author(name,duration):
 reset_pose();ac=bpy.data.actions.new(name);rig.animation_data_create().action=ac;acts[name]=ac;ac.use_fake_user=True
 blinkvals[name]={}
 for fr in range(1,duration+1,2):
  t=(fr-1)/(duration-1);wave=sin(t*tau);cs=cos(t*tau);pg=sin(t*pi)**2;pa=max(0,sin((t-.28)*pi/.58))**2 if .28<t<.86 else 0
  headR=(0,0,0);baseR=(0,0,0);crownR=(0,0,0);hipsR=(0,0,0);rootZ=0.;hipY=0.;hipZ=0.;jaw=0.;ear=0.;blink=0.
  if name=='Idle':
   headR=(1.8*wave,0,1.45*wave);hipZ=.004*(1-cs);baseR=(2.2*wave,0,0);crownR=(2.8*wave,0,0);ear=2.5*wave;blink=max(0,1-abs(t-.6875)/.075)
  elif name in ('Walk','Run'):
   run=name=='Run';rootZ=(.011 if run else .005)*sin(2*t*tau)**2;hipsR=(1.0*wave if run else 0,1.8*wave if not run else .7*wave,1.0*wave)
   headR=((-2.6 if run else -1.9)*sin(2*t*tau),0,2*wave);baseR=((6 if run else 3)*sin(t*tau),0,-1.4*wave);crownR=((8 if run else 4)*sin(t*tau-.25),0,0);ear=(6 if run else 3)*sin(2*t*tau)
  elif name=='Jump':
   crouch=max(0,sin(t*pi/.30)) if t<.30 else max(0,sin((t-.76)*pi/.24)) if t>.76 else 0.;air=max(0,sin((t-.24)*pi/.57)) if .24<t<.81 else 0
   rootZ=.102*air;hipZ=-.020*crouch;hipsR=(-5*air+2*crouch,0,0);headR=(-3.5*crouch+4*air,0,0);baseR=(8*air,0,0);crownR=(-9*air,0,0);ear=-12*air;jaw=3*air
  elif name=='Attack':
   pred=sin(min(1,t/.33)*pi) if t<.33 else 0;hipY=.014*pred-.037*pa;hipZ=-.010*pred+.003*pa;hipsR=(-3*pred+2.5*pa,0,0);headR=(-5*pred+6*pa,0,-1.7*pa);baseR=(-8*pa,0,0);crownR=(-10*pa,0,0);ear=-7*pa;jaw=7*pa
  else:
   hit=pg*(.70+.30*cos(3*t*pi));hipY=.047*hit;hipZ=-.031*hit;hipsR=(-5*hit,3*hit,0);headR=(7.5*hit,-4*hit,6*hit);baseR=(-9*hit,0,-7*hit);crownR=(-10*hit,0,0);ear=-13*hit;blink=hit;jaw=4*hit
  locw(rig,'Root',(0,0,rootZ));locw(rig,'Hips',(0,hipY,hipZ));rotw(rig,'Hips',hipsR);rotw(rig,'Head',headR);rotw(rig,'Jaw',(jaw,0,0));rotw(rig,'Seed.Base',baseR);rotw(rig,'Seed.Crown',crownR)
  for s,side in [(1,'L'),(-1,'R')]:rotw(rig,'Ear.Base.'+side,(ear*.4,s*ear,0));rotw(rig,'Ear.Tip.'+side,(ear*.3,s*ear*.48,0))
  for key in arms:
   fore=key.startswith('Fore');left=key.endswith('L');yy=zz=0.;r=0.
   if name in ('Walk','Run'):
    run=name=='Run';phase=t*tau+((0 if left==fore else pi) if not run else (0 if fore else pi)+(.32 if left else -.32))
    yy=(.046 if run else .039)*sin(phase);zz=(.032 if run else .028)*max(0,cos(phase))**2;r=(-7 if run else -5)*max(0,cos(phase))
   elif name=='Jump':zz=(.022 if fore else .028)*air;yy=(-.026 if fore else .017)*air;r=-7*air
   elif name=='Attack' and fore:
    travel=max(0.,min(1.,(t-.12)/.22))*(1-max(0.,min(1.,(t-.74)/.24)));yy=-.042*travel
    zz=.012*(sin(pi*max(0.,min(1.,(t-.12)/.22)))+sin(pi*max(0.,min(1.,(t-.74)/.24))));r=-2.5*pa
   elif name=='Hit':yy=.019*hit*(1 if left else .5);zz=.011*hit if not fore else 0
   locw(rig,'IK.'+key,(0,yy,zz));rotw(rig,'IK.'+key,(r,0,0))
  key_pose(rig,fr)
  blinkvals[name][fr]=float(blink)
  for side in ('L','R'):
   prop='blink_'+side;rig[prop]=float(blink);rig.keyframe_insert('["'+prop+'"]',frame=fr,group='Face')
 return ac
dur={'Idle':33,'Walk':25,'Run':17,'Jump':25,'Attack':25,'Hit':17}
for name,frames in dur.items():author(name,frames)
def setaction(name):
 rig.animation_data.action=acts[name] if name else None

 if not name:reset_pose()
 bpy.context.view_layer.update()
def neutral():
 setaction(None);sc.frame_set(1);reset_pose();bpy.context.view_layer.update()
neutral()
def simplemeshinfo(ob):
 import collections
 me=ob.data;bm=bmesh.new();bm.from_mesh(me);man=sum(not e.is_manifold for e in bm.edges);bm.free()
 wg=[sum(g.weight for g in v.groups) for v in me.vertices];return {'name':ob.name,'cage_vertices':len(me.vertices),'faces':len(me.polygons),'quads':sum(len(p.vertices)==4 for p in me.polygons),'boundary_or_nonmanifold_edges':man,'max_influences':max(len(v.groups) for v in me.vertices),'weight_error':max(abs(x-1) for x in wg),'modifiers':[m.type for m in ob.modifiers]}
info={'mesh':list(map(simplemeshinfo,parts)),'source_bones':{n:{'parent':p,'class':['deform','control','mechanism'][k]} for n,(h,t,p,k,g) in bones.items()},'source_shape_keys':dict((o.name,[k.name for k in o.data.shape_keys.key_blocks]) for o in eyeobjs),'source_bounds_m':[list(a) for a in bounds(parts)],'meters_per_unit':sc.unit_settings.scale_length,'source_root_matrix':[list(a) for a in rig.matrix_world],'actions':dur}
# Control verification for every leg. Move IK, switch FK (same translated target no longer drives joint), rotate FK.
ikres={}
for key in arms:
 pb=rig.pose.bones['End.'+key];initial=pb.head.copy();ctrl=rig.pose.bones['IK.'+key];locw(rig,ctrl.name,(0,-.033,.036));bpy.context.view_layer.update();delta=(pb.head-initial).length
 rig['ik_fk']=0.;rig.update_tag();bpy.context.view_layer.update();fixed=(pb.head-initial).length;rotw(rig,'Upper.'+key,(16,0,0));bpy.context.view_layer.update();fk=(pb.head-initial).length
 ikres[key]={'ik_displacement':delta,'disabled_target_neutral_delta':fixed,'FK_displacement':fk};assert delta>.02 and fixed<.001 and fk>.025,ikres
 reset_pose();rig['ik_fk']=1.;rig.update_tag();bpy.context.view_layer.update()
info['ik_fk_actual']=ikres;info['neutral_weight_bearing_sole_centers_m']={k:list(v) for k,v in sole_centres().items()};print('PADS',centre,sole_centres(),info['source_bounds_m']);assert (sum(sole_centres().values(),V((0,0,0)))/4).length<1e-5
# Store in-file reference inspection aids. Packed 2D image empties are hidden and never exported.
for i,n in enumerate(['dex_art.png','home_render.png','pro-front.png','pro-side.png','pro-rear.png','pro-quarter.png']):
 im=bpy.data.images.load(str(D/'references'/n),check_existing=True);im.pack();e=bpy.data.objects.new('Reference | '+n,None);refs.objects.link(e);e.empty_display_type='IMAGE';e.data=im;e.empty_display_size=.9;e.location=(1.4+i*1.1,.8,.5);e.rotation_euler.x=pi/2;e.hide_render=True
refs.hide_viewport=True;refs.hide_render=True
# Source-only practical animator widgets. Nothing here is selected for runtime export.
widgets=collection('控件外形 · Widgets');widgets.hide_render=True
def wire(name,co,edges):
 me=bpy.data.meshes.new(name);me.from_pydata(co,edges,[]);me.update();ob=bpy.data.objects.new(name,me);widgets.objects.link(ob);ob.hide_set(True);ob.hide_render=True;return ob
def hoop(n,rx,ry,points=32):
 return wire(n,[(rx*cos(i*tau/points),ry*sin(i*tau/points),0) for i in range(points)],[(i,(i+1)%points) for i in range(points)])
footw=hoop('Widget.Foot',.075,.088);rootw=hoop('Widget.Master',.332,.34)
polew=wire('Widget.Pole',[(.022,0,0),(-.022,0,0),(0,.022,0),(0,-.022,0),(0,0,.022),(0,0,-.022)],[(i,j) for i in range(6) for j in range(i+1,6) if i//2!=j//2])
for pb in rig.pose.bones:
 if pb.name=='Root' or pb.name.startswith(('IK.','Pole.')):
  pb.custom_shape=rootw if pb.name=='Root' else footw if pb.name.startswith('IK.') else polew
  pb.use_custom_shape_bone_size=False
  if pb.name=='Root':pb.custom_shape_rotation_euler=(pi/2,0,0)
cam(35,10);sc.render.resolution_x=sc.render.resolution_y=640;sc.render.resolution_percentage=100;sc.render.filepath='//renders/preview.png';bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.region_3d.view_distance=1.57;sp.region_3d.view_location=(0,0,.34);sp.region_3d.view_rotation=camera.rotation_euler.to_quaternion();sp.shading.color_type='TEXTURE';sp.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
# Views, game/physical-reference matching cameras, face and six distinct deformation witness poses.
samples={'Idle':(1,13,23),'Walk':(3,9,15),'Run':(3,7,11),'Jump':(5,13,21),'Attack':(5,13,19),'Hit':(3,9,13)}
neutral()
# Build a second clean skeleton from REST data, never strip controls out of the editable source.
runtime=collection('ExportOnly | transient');arm2=bpy.data.armatures.new('Runtime bones');rr=bpy.data.objects.new('Rig.runtime',arm2);runtime.objects.link(rr)
bpy.ops.object.select_all(action='DESELECT');rr.select_set(True);bpy.context.view_layer.objects.active=rr;bpy.ops.object.mode_set(mode='EDIT')
for n,(_,_,parent,kind,g) in bones.items():
 if kind:continue
 bone0=ad.bones[n];eb=arm2.edit_bones.new(n);eb.head=bone0.head_local;eb.tail=bone0.tail_local;eb.matrix=bone0.matrix_local;eb.length=bone0.length
 if parent:eb.parent=arm2.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
for pb in rr.pose.bones:pb.rotation_mode='QUATERNION'
runmeshes=[]
for src in parts:
 dest=src.copy();dest.data=src.data.copy();dest.name='Export | '+src.name;runtime.objects.link(dest);dest.parent=rr;dest.animation_data_clear()
 if dest.data.shape_keys: dest.data.shape_keys.animation_data_clear()
 # Apply Subsurf in rest pose but keep runtime armature/shape keys. No scene/reference junk copied.
 for mod in list(dest.modifiers):
  if mod.type in ('SUBSURF','NODES','TRIANGULATE'):
   bpy.context.view_layer.objects.active=dest;bpy.ops.object.modifier_apply(modifier=mod.name)
  elif mod.type=='ARMATURE':mod.object=rr
 runmeshes.append(dest)
# Name source and runtime actions distinctly, NLA tracks define exact exported clip IDs across armature + morphs.
rr.animation_data_create()
def stow(owner,action,name):
 adata=owner.animation_data_create();adata.action=None;tr=adata.nla_tracks.new();tr.name=name;st=tr.strips.new(action.name,1,action);st.name=name;tr.mute=True
matrixsamples={}
for name,end in dur.items():
 setaction(name);ac=bpy.data.actions.new('Runtime | '+name);rr.animation_data.action=ac;previous={};matrixsamples[name]={}
 for fr in range(1,end+1):
  sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get();src=rig.evaluated_get(dg);globalmat={p.name:p.matrix.copy() for p in src.pose.bones}
  for p in rr.pose.bones:
   n=p.name;rest=p.bone.matrix_local;parent=p.parent
   local=(parent.bone.matrix_local.inverted()@rest).inverted() @ (globalmat[parent.name].inverted()@globalmat[n]) if parent else rest.inverted()@globalmat[n]
   loc,qu,scale=local.decompose()
   if n in previous:qu.make_compatible(previous[n])
   previous[n]=qu.copy();p.location=loc;p.rotation_quaternion=qu;p.scale=scale
   for prop in ('rotation_quaternion','location','scale'):p.keyframe_insert(prop,frame=fr,group=n)
  if fr in samples[name]:
   matrixsamples[name][fr]={n:[list(x) for x in globalmat[n]] for n in bones if bones[n][3]==0}
 stow(rr,ac,name)
 for ob,dest in zip(parts,runmeshes):
  if not ob.data.shape_keys:continue
  ac=bpy.data.actions.new('Runtime | '+name+' | '+ob.name[:5]);fc=ac.fcurves.new(data_path='key_blocks["'+ob.data.shape_keys.key_blocks[1].name+'"].value');
  for fr,val in blinkvals[name].items():fc.keyframe_points.insert(fr,val)
  stow(dest.data.shape_keys,ac,name)
neutral()
for p in rr.pose.bones:p.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update();bpy.ops.object.select_all(action='DESELECT');rr.select_set(True)
for o in runmeshes:o.select_set(True)
bpy.context.view_layer.objects.active=rr;sc.frame_set(1)
# NLA export uses tracks, even staged muted; explicitly unmute before exporter samples each track in isolation.
for owner in [rr]+[o.data.shape_keys for o in runmeshes if o.data.shape_keys]:
 for tr in owner.animation_data.nla_tracks:tr.mute=False
rr.name='Creature.Runtime'
for ac in list(acts.values()):bpy.data.actions.remove(ac)
opts=dict(filepath=str(D/'exports'/'bulbasaur_deform.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_skins=True,export_morph=True,export_extras=False,export_apply=False,export_nla_strips_merged_animation_name='Animation')
avail=bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
bpy.ops.export_scene.gltf(**{k:v for k,v in opts.items() if k in avail})
info['source_reference_pose_matrices']=matrixsamples
(D/'reports'/'source.json').write_text(json.dumps(info,indent=1,ensure_ascii=False))
