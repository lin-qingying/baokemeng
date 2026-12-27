# Executed within build.py; all action construction and readback fixtures are in the package.
from mathutils import Quaternion
def zero():
 for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
def mov(n,w,f):
 p=rig.pose.bones[n];p.location=arm.bones[n].matrix_local.to_3x3().inverted()@V(w);p.keyframe_insert('location',frame=f,group=n)
def rot(n,deg,f):
 p=rig.pose.bones[n];p.rotation_euler=[math.radians(x) for x in deg];p.keyframe_insert('rotation_euler',frame=f,group=n)
def scaled(n,vec,f):
 p=rig.pose.bones[n];p.scale=vec;p.keyframe_insert('scale',frame=f,group=n)
def wm(n,deg,f): # Rotation in rest-space global axes, not arbitrary bone roll.
 p=rig.pose.bones[n];R=arm.bones[n].matrix_local.to_3x3().to_quaternion();q=R.inverted()@Euler(tuple(math.radians(x) for x in deg),'XYZ').to_quaternion()@R;p.rotation_euler=q.to_euler('XYZ');p.keyframe_insert('rotation_euler',frame=f,group=n)
def getpos():
 dg=bpy.context.evaluated_depsgraph_get();return {n:rig.evaluated_get(dg).pose.bones[n].matrix.copy() for n in deform}
deform=[b.name for b in arm.bones if b.use_deform];jobs={'Idle':(49,13),'Walk':(33,9),'Run':(25,7),'Jump':(33,17),'Attack':(27,14),'Hit':(23,9)};source={}
ad=rig.animation_data_create();srcacts=[]
for name,(end,peak) in jobs.items():
 zero();a=bpy.data.actions.new(name);a.use_fake_user=True;ad.action=a;srcacts.append(a)
 for f in sorted(set([round(1+(end-1)*i/12) for i in range(13)]+[peak])):
  t=(f-1)/(end-1);phase=t*tau;wt=sin(pi*t)**2;wave=sin(phase);z=0.;hips=0.;hy=0.;hx=0.;head=(0,0,0);jaw=0.;stem=(0,0,0);leafD=0.;earD=0.;blink=0.;step=.0;lift=.0
  if name=='Idle':
   hips=.013*(1-cos(phase));head=(1.2*wave,0,.75*wave);stem=(1.5*wave,1.4*(1-cos(phase)),0);leafD=1.8*wave;earD=1.8*wave;blink=max(0,1-abs(t-.25)/.09)*.985
  elif name=='Walk':
   hips=.019*(1-cos(2*phase));hx=.028*wave;head=(2.1*sin(2*phase),0,2*wave);stem=(2.3*wave,1.2*sin(2*phase),0);leafD=4*wave;earD=2*wave;step=.145;lift=.082
  elif name=='Run':
   hips=.026*(1-cos(2*phase));hy=.030*sin(2*phase);head=(4.3*sin(2*phase),0,2*wave);stem=(6.8*wave,2.0*sin(2*phase),0);leafD=6*wave;earD=4*wave;step=.183;lift=.116
  elif name=='Jump':
   z=.39*max(0,sin((t-.18)/.64*pi)) if .18<=t<=.82 else 0.;hips=-.102*(math.exp(-((t-.16)/.11)**2)+math.exp(-((t-.83)/.09)**2));head=(-8*wt,0,0);jaw=4*wt;stem=(8*wave,0,0);leafD=-12*wave;earD=8*wt
  elif name=='Attack':
   wind=-math.exp(-((t-.26)/.13)**2)*.05;thrust=math.exp(-((t-.52)/.14)**2);hy=wind-.159*thrust;hips=.043*thrust;head=(-7*thrust+3*wave,0,-4*wave);jaw=13*thrust;stem=(14*thrust-9*wave,1.8*wave,0);leafD=14*thrust-5*wave;earD=-6*thrust
  elif name=='Hit':
   hit=math.exp(-((t-.35)/.14)**2);hy=.115*hit;hips=-.048*hit;head=(5.3*hit,1.6*hit,4.5*hit);jaw=3.6*hit;stem=(-10*hit,-5*hit,0);earD=10*hit;leafD=-10*hit;blink=.96*hit
  mov('Root',(0,0,z),f);mov('Hips',(hx,hy,hips),f);wm('Head',head,f);wm('Jaw',(jaw,0,0),f)
  # The upper flower has inertia but must remain separated from the lower leaf crown.
  # Dampen the major pitch/roll, retaining a clearly visible non-zero stem flex.
  safeStem=(max(-3.2,min(3.2,stem[0]*.32)),max(-2.6,min(2.6,stem[1]*.62)),stem[2]);wm('Bloom.Stem',safeStem,f)
  for j in range(6):
   for part in ['Petal','Leaf']:
    n=part+'.%02d'%(j+1);rot(n+'.Tip',(leafD*(.36 if part=='Petal' else .19)*(.90+.10*cos(j)),0,0),f)
    # The head lifts/rolls under the three forward leaves; let the base collar
    # open a small amount. Independently pitch the upper petals away from the
    # responding lower leaves, preserving the natural two separate plant tiers.
    demand=.90*max(0,-head[0])+.72*abs(head[1])+.44*abs(head[2])+.65*abs(earD)+.22*abs(leafD)
    if part=='Leaf':
     liftAngle=min(3.5,demand*.33)
    else:
     liftAngle=min(12.,.72*demand+.14*abs(leafD))
    az=-pi/2+(j+.49 if part=='Petal' else j)*tau/6;axis=V((sin(az),-cos(az),0));pb=rig.pose.bones[n]
    R=arm.bones[n].matrix_local.to_3x3().to_quaternion();pb.rotation_euler=(R.inverted()@Quaternion(axis,math.radians(liftAngle))@R).to_euler('XYZ');pb.keyframe_insert('rotation_euler',frame=f,group=n)
  for s,si in [('L',1),('R',-1)]:
   wm('Ear.'+s,(earD*.73,si*earD*.365,0),f);scaled('Eye.'+s,(1,1,1-blink),f);mov('Eye.'+s,(-si*.016*blink,.036*blink,-.009*blink),f);mov('Eyelid.Upper.'+s,(0,-.012*blink,-.056*blink),f)
   for ff in ['Fore','Hind']:
    offset=(0 if s=='L' else pi)+(0 if ff=='Fore' else pi)
    if name=='Run':offset=(0 if ff=='Fore' else pi)+(.19 if s=='R' else 0)
    stride=sin(phase+offset);up=max(0,cos(phase+offset))**2
    dis=(0,-step*stride,(.094 if name=='Run' and ff=='Hind' else lift)*up)
    if name=='Jump':dis=(0,(.09 if ff=='Fore' else -.11)*wt,.112*wt)
    if name=='Attack' and ff=='Fore':dis=(0,-.065*math.exp(-((t-.5)/.13)**2),.032*math.exp(-((t-.48)/.1)**2))
    mov('IK.'+ff+'.'+s,dis,f)
 for fc in a.fcurves:
  for pt in fc.keyframe_points:pt.interpolation='BEZIER';pt.handle_left_type=pt.handle_right_type='AUTO_CLAMPED'
ad.action=None;zero();sc.frame_set(1);bpy.context.view_layer.update()
# Independent manipulation checks – four separate chains respond in IK, and ignore effectors in FK.
test={}
for f in ['Fore','Hind']:
 for s in ['L','R']:
  n=f+'.'+s;ctrl=rig.pose.bones['IK.'+n];endbone=rig.pose.bones['End.'+n];out={}
  for mode in [0,1]:
   rig['ik_fk']=float(mode);rig.update_tag();ctrl.location=(0,0,0);bpy.context.view_layer.update();p=endbone.head.copy()
   ctrl.location=arm.bones[ctrl.name].matrix_local.to_3x3().inverted()@V((0,-.06,.072));bpy.context.view_layer.update();out[str(mode)]=(endbone.head-p).length;ctrl.location=(0,0,0)
  assert out['1']>.07 and out['0']<.0001,(n,out);test[n]=out
rig['ik_fk']=1.;rig.update_tag();zero();sc.frame_set(1);bpy.context.view_layer.update()
# Functional independent eye test: only requested eye lens collapses along vertical local Z.
blinks={}
for s in ['L','R']:
 ob=bpy.data.objects['Eye · iris and sclera.'+s];p=coordinates([ob]);pb=rig.pose.bones['Eye.'+s];pb.scale=(1,1,.06);bpy.context.view_layer.update();q=coordinates([ob]);pb.scale=(1,1,1);bpy.context.view_layer.update();blinks[s]=float(np.ptp(q[:,2])/np.ptp(p[:,2]));assert blinks[s]<.12
sc.frame_start=1;sc.frame_end=49;sc.camera=cams['three-quarter'];bpy.context.view_layer.objects.active=rig
for o in bpy.context.selected_objects:o.select_set(False)
rig.select_set(True);arm.collections['6 · 辅助与极向'].is_visible=False
for ar in bpy.context.screen.areas:
 if ar.type=='VIEW_3D':
  sp=ar.spaces.active;sp.region_3d.view_rotation=cams['three-quarter'].rotation_euler.to_quaternion();sp.region_3d.view_distance=4.2;sp.region_3d.view_location=(0,0,1);sp.region_3d.view_perspective='ORTHO';sp.shading.type='MATERIAL';sp.shading.color_type='TEXTURE';sp.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
if '--quick' not in sys.argv:
 for n in cams:render(n,n)
# Save reference deformation as evaluated vertex bounds and original preview; export from rest topology.
def ext(v):return [v.min(axis=0).tolist(),v.max(axis=0).tolist()]
def witnesses():
 # representative mesh support functions handle glTF vertex seam splitting and index reordering.
 obs=['Body · continuous shoulder hip and feet','Head · broad maxilla','Mouth · tongue','Eye · iris and sclera.L','Bloom · Petal.01','Bloom · Leaf.05','Bloom · golden staminal cup','Claw.Fore.L.1']
 v={}
 for n in obs:v[n]=ext(coordinates([bpy.data.objects[n]]))
 return v
records={};restWitness=witnesses();neutral=ext(coordinates(objects))
for a in srcacts:
 n=a.name;end,peak=jobs[n];ad.action=a
 records[n]={}
 for f in range(1,end+1):
  sc.frame_set(f);bpy.context.view_layer.update();records[n][f]=getpos()
 sc.frame_set(peak);bpy.context.view_layer.update();source[n]={'frame':peak,'witness':witnesses(),'bounds':ext(coordinates(objects))}
 if '--quick' not in sys.argv:render('pose-'+n.lower(),'three-quarter',True)
ad.action=None;zero();sc.frame_set(1);bpy.context.view_layer.update()
# Rest topologies and source control/deform hierarchy are checked before any stripping.
meshes={o.name:o for o in objects};qd=tri=ngon=verts=weightmax=0;nonmanifold=[];invalid=[];used=set()
for o in objects:
 m=o.data;verts+=len(m.vertices)
 for p in m.polygons:
  qd+=len(p.vertices)==4;tri+=len(p.vertices)==3;ngon+=len(p.vertices)>4
 bm=bmesh.new();bm.from_mesh(m)
 if any(not e.is_manifold for e in bm.edges):
  if not any(x.type=='SOLIDIFY' for x in o.modifiers):nonmanifold.append(o.name)
 bm.free()
 for v in m.vertices:
  gs=[(o.vertex_groups[g.group].name,g.weight) for g in v.groups if g.weight>1e-6];weightmax=max(weightmax,len(gs));used.update(n for n,w in gs)
  if not gs or abs(sum(w for n,w in gs)-1)>.0001 or any(n not in deform for n,w in gs):invalid.append([o.name,v.index])
assert not nonmanifold and not invalid and weightmax<=4, (nonmanifold,invalid[:2],weightmax)
assert abs(neutral[0][2])<1e-5 and abs(neutral[1][2]-2)<1e-5,neutral
assert 'Root' in deform and set(deform)-used=={'Root'},set(deform)-used
summary={'implicit_body_surface_net':SURFACE_NET_FIXES,'height_official_m':2,'neutral_extent':neutral,'rig_transform':{'translation':list(rig.location),'rotation':list(rig.rotation_euler),'scale':list(rig.scale)},'mesh_count':len(objects),'base_vertices':verts,'base_triangles':tri,'base_quads':qd,'base_ngons':ngon,'closed_after_modifiers':not nonmanifold,'source_bone_count':len(arm.bones),'deform_count':len(deform),'root_motion_only_bone':'Root','controls_IK':4,'helpers_pole':4,'mechanism_targets':4,'rest_IK_knee_error_m':iks,'IK_FK_effector_displacement_m':test,'blink_remaining_height_fraction':blinks,'weights_errors':invalid,'max_influences':weightmax,'shape_keys':0,'modifier_counts':{m:sum(1 for o in objects for k in o.modifiers if k.type==m) for m in ['SUBSURF','SOLIDIFY','NODES','ARMATURE']},'runtime_material_names':sorted(set(m.name for o in objects for m in o.data.materials)),'deform_hierarchy':{n:arm.bones[n].parent.name if arm.bones[n].parent else None for n in deform},'rest_witness':restWitness,'animation_witness':source}
(D/'reports'/'source.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
# The .blend on disk remains untouched. For the GLB, apply geometric modifiers BEFORE skin;
# bake the actual evaluated IK armature matrices to deform-only FK tracks, then strip control bones.
for ob in objects:
 bpy.context.view_layer.objects.active=ob
 for m in list(ob.modifiers):
  if m.type!='ARMATURE':bpy.ops.object.modifier_apply(modifier=m.name)
for a in srcacts:bpy.data.actions.remove(a)
for pb in rig.pose.bones:
 for c in list(pb.constraints):pb.constraints.remove(c)
if rig.animation_data:rig.animation_data_clear()
bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for b in list(arm.edit_bones):
 if not b.use_deform:arm.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
ad=rig.animation_data_create()
for name,(end,peak) in jobs.items():
 a=bpy.data.actions.new(name);a.use_fake_user=True;ad.action=a;prev={}
 for f in range(1,end+1):
  target=records[name][f]
  for n in deform:
   p=rig.pose.bones[n];p.rotation_mode='QUATERNION';bone=arm.bones[n];parent=bone.parent
   local=bone.matrix_local.inverted()@(parent.matrix_local@target[parent.name].inverted() if parent else Matrix.Identity(4))@target[n]
   loc,quat,scl=local.decompose()
   if n in prev:quat.make_compatible(prev[n])
   prev[n]=quat.copy();p.location=loc;p.rotation_quaternion=quat;p.scale=scl
   for path in ['location','rotation_quaternion','scale']:p.keyframe_insert(path,frame=f,group=n)
 for fc in a.fcurves:
  for pt in fc.keyframe_points:pt.interpolation='LINEAR'
ad.action=None;zero();sc.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
for o in [rig]+objects:o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(D/'exports'/'venusaur_deform.glb'),export_format='GLB',use_selection=True,export_apply=False,export_yup=True,export_animations=True,export_animation_mode='ACTIONS',export_anim_single_armature=True,export_force_sampling=True,export_skins=True,export_def_bones=True,export_lights=False,export_cameras=False,export_all_influences=False)
print('BUILD_COMPLETE',json.dumps({k:summary[k] for k in ['mesh_count','base_vertices','deform_count','source_bone_count','neutral_extent']}))
