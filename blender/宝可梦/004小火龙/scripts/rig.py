from common import *
LABELS=['0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾 / 翼 / 饰','5 · IK 控制','6 · 辅助与极向']
def make_rig(col,fac,off):
 arm=bpy.data.armatures.new('Creature.Rig');rig=bpy.data.objects.new('Creature.Rig',arm);col.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');cats={};defs={}
 def b(n,a,z,pa=None,g=1,deform=True,normalize=True):
  if normalize and not n.startswith(('Tail.','Flame.')):a=(a[0],a[1]-upper_offset(a[2]),a[2]);z=(z[0],z[1]-upper_offset(z[2]),z[2])
  eb=arm.edit_bones.new(n);eb.head=(V(a)-off)*fac if normalize else V(a);eb.tail=(V(z)-off)*fac if normalize else V(z);eb.use_deform=deform
  if pa:eb.parent=arm.edit_bones[pa]
  cats[n]=g;defs[n]=(eb.head.copy(),eb.tail.copy(),pa)
 b('Root',(0,0,0),(0,0,.058),g=0,normalize=False)
 body=[(0,.027,.134),(0,.022,.195),(0,.008,.255),(0,-.001,.321),(0,-.012,.36),(0,-.036,.495)];parent='Root'
 for i,n in enumerate(['Hips','Spine','Chest','Neck','Head']):b(n,body[i],body[i+1],parent,2 if n=='Head' else 1);parent=n
 b('Jaw',(0,-.024,.415),(0,-.153,.399),'Head',2)
 for j in range(6):b('Tail.%02d'%(j+1),tail[j],tail[j+1],'Hips' if j==0 else 'Tail.%02d'%j,4)
 b('Flame.Base',tail[-1],(.012,.425,.395),'Tail.06',4);b('Flame.Tip',(.012,.425,.395),(.004,.428,.515),'Flame.Base',4)
 for side,s in [('L',1),('R',-1)]:
  b('Eye.'+side,(s*.078,-.107,.499),(s*.090,-.121,.499),'Head',2)
  for li in ['Arm','Leg']:
   name=li+'.'+side;a,j,ank,toe=limb(side,li);p=j+(V((s*.05,.12,0)) if li=='Arm' else V((s*.02,-.18,0)))
   b('Upper.'+name,a,j,'Chest' if li=='Arm' else 'Hips',3);b('Lower.'+name,j,ank,'Upper.'+name,3);b('End.'+name,ank,toe,'Lower.'+name,3)
   b('IK.'+name,ank,ank+V((0,-.04,0)),'Root',5,False);b('Target.'+name,ank,toe,'IK.'+name,6,False);b('Pole.'+name,p,p+V((0,0,.024)),'Root',6,False)
 bpy.ops.object.mode_set(mode='OBJECT')
 for i,c in enumerate(LABELS):
  bc=arm.collections.new(c)
  for n,g in cats.items():
   if g==i:
    bone=arm.bones[n]
    for cc in list(bone.collections):cc.unassign(bone)
    bc.assign(bone)
  if i==6:bc.is_visible=False
 for c in list(arm.collections):
  if not len(c.bones):arm.collections.remove(c)
 rig['ik_fk']=1.;rig.id_properties_ui('ik_fk').update(min=0,max=1,description='1 = IK controls; 0 = FK deform rotations')
 for side in ['L','R']:rig['blink_'+side]=0.;rig.id_properties_ui('blink_'+side).update(min=0,max=1,description='Conformal eyelid close / open')
 def drive(c):
  fc=c.driver_add('influence');d=fc.driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id=rig;v.targets[0].data_path='["ik_fk"]'
 for li in ['Arm','Leg']:
  for side in ['L','R']:
   n=li+'.'+side;c=rig.pose.bones['Lower.'+n].constraints.new('IK');c.target=rig;c.subtarget='Target.'+n;c.chain_count=2;c.use_stretch=False;c.pole_target=rig;c.pole_subtarget='Pole.'+n;drive(c)
   cr=rig.pose.bones['End.'+n].constraints.new('COPY_ROTATION');cr.target=rig;cr.subtarget='Target.'+n;cr.owner_space='POSE';cr.target_space='POSE';drive(cr)
   dest=defs['Lower.'+n][0]
   def err(a):c.pole_angle=math.radians(a);bpy.context.view_layer.update();return (rig.pose.bones['Lower.'+n].head-dest).length
   best=min(range(-180,181,15),key=err);best=min([best+i/8 for i in range(-120,121)],key=err);fine=min([best+i*.002 for i in range(-65,66)],key=err);c.pole_angle=math.radians(min([fine+i*.0001 for i in range(-28,29)],key=err))
 for p in rig.pose.bones:p.rotation_mode='QUATERNION'
 rig.show_in_front=True;arm.display_type='BBONE';return rig
