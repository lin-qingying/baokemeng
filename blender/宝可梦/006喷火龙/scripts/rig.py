execfile('refine.py')
def cloud(o,evaluated=True):
 ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get()) if evaluated else o;return [ob.matrix_world@v.co for v in ob.data.vertices]
bpy.context.view_layer.update();points=[p for ob in objects for p in cloud(ob)];zmin=min(p.z for p in points);scale=1.7/(max(p.z for p in points)-zmin)
sole=[p for p in points if p.z<zmin+.035];cy=(min(p.y for p in sole)+max(p.y for p in sole))/2
off=V((0,cy,zmin));normal=lambda p:(V(p)-off)*scale
for ob in objects:
 for v in ob.data.vertices:v.co=normal(v.co)
 ob.data.update()
execfile('fairing.py')
data=bpy.data.armatures.new('Charizard control skeleton');rig=bpy.data.objects.new('Creature.Rig',data);R.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p,g,d) in bones.items():
 e=data.edit_bones.new(n);e.head=normal(h) if n!='Root' else (0,0,0);e.tail=normal(t) if n!='Root' else (0,0,.13*scale);e.use_deform=d
 if p:e.parent=data.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT');rig.show_in_front=True;data.display_type='BBONE'
for i,g in enumerate(COL):
 bc=data.collections.new(g)
 for n,b in bones.items():
  if b[3]==i:bc.assign(data.bones[n])
for b in data.bones:
 if b.name.startswith('Target.'):b.hide=True
 if b.name.startswith(('IK.','Pole.')):b.color.palette='THEME04' if b.name.startswith('IK.') else 'THEME03'
for p in rig.pose.bones:p.rotation_mode='QUATERNION'
rig['ik_fk']=1.;rig.id_properties_ui('ik_fk').update(min=0.,max=1.,description='1 = IK limbs and wing wrists; 0 = FK')
def driver(c):
 f=c.driver_add('influence');d=f.driver;d.type='AVERAGE';v=d.variables.new();v.name='ik';v.type='SINGLE_PROP';v.targets[0].id=rig;v.targets[0].data_path='["ik_fk"]'
for key,(bs,ctrl,tar,po) in chains.items():
 up,lo,en=bs;c=rig.pose.bones[lo].constraints.new('IK');c.target=rig;c.subtarget=tar;c.pole_target=rig;c.pole_subtarget=po;c.chain_count=2;c.use_stretch=False;c.iterations=80;driver(c)
 cr=rig.pose.bones[en].constraints.new('COPY_ROTATION');cr.target=rig;cr.subtarget=tar;cr.owner_space=cr.target_space='POSE';driver(cr)
 # match rest bend on upper pole through optimizer measured directly in pose space
 def err(a):
  c.pole_angle=a;bpy.context.view_layer.update();pb=rig.pose.bones[lo];return (pb.head-data.bones[lo].head_local).length_squared+(rig.pose.bones[up].matrix.to_quaternion().rotation_difference(data.bones[up].matrix_local.to_quaternion()).angle% (2*pi))**2*.001
 best=min((err(radians(d)),d) for d in range(-180,181,15))[1]
 for step in (3,.5,.08,.01):best=min((err(radians(((best+k*step+180)%360)-180)),((best+k*step+180)%360)-180) for k in range(-7,8))[1]
 c.pole_angle=radians(best)
execfile('skin_limit.py');add_limit4(next(ob for ob in objects if ob.name=='Skin.Continuous'))
for ob in objects:
 ob.parent=rig;mod=ob.modifiers.new('Creature skeleton','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
bpy.context.view_layer.update()
# embed reference provenance and review assets, never part of the GLB
refs=coll('仅参考 · Reference board',sc.collection);refs.hide_render=True;refs.hide_viewport=True
for i,n in enumerate(['art','home','xyfront','xyback']):
 img=bpy.data.images.load(str(P/'references'/(n+'.png')));img.pack();e=bpy.data.objects.new('REF.'+n,None);refs.objects.link(e);e.empty_display_type='IMAGE';e.data=img;e.empty_display_size=1.5;e.location=(2+i*1.5,1,1);e.rotation_euler=(pi/2,0,0);e.hide_render=True
