from common import *
def setup(col,fac,offset):
 arm=bpy.data.armatures.new('Caterpie • peristalsis');r=bpy.data.objects.new('Creature.Rig',arm);col.objects.link(r);bpy.context.view_layer.objects.active=r;r.select_set(True);r.show_in_front=True;r['ik_fk']=1.;r['blink_L']=r['blink_R']=0.
 for k in ('ik_fk','blink_L','blink_R'):r.id_properties_ui(k).update(min=0.,max=1.)
 groups=[arm.collections.new(n) for n in ['0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾与额角','5 · IK 控制','6 · 辅助与机制']]
 def point(p):return (V(p)-offset)*fac
 bpy.ops.object.mode_set(mode='EDIT')
 def b(n,p,q,parent=None,g=1,d=True,absolute=False):
  a=arm.edit_bones.new(n);a.head=V(p) if absolute else point(p);a.tail=V(q) if absolute else point(q);a.use_deform=d
  if parent:a.parent=arm.edit_bones[parent]
  groups[g].assign(a);return a
 b('Root',(0,0,0),(0,0,.032),g=0,absolute=True)
 bz=lambda i:(0,*PROFILE[i][:2])
 b('Abdomen.02',bz(20),bz(18),'Root')
 b('Abdomen.01',bz(18),bz(13),'Abdomen.02')
 b('Thorax.02',bz(13),bz(7),'Abdomen.01')
 b('Thorax.01',bz(7),bz(0),'Thorax.02')
 b('Head',bz(1),(0,-.282,.861),'Thorax.01',2)
 b('Mouth',(0,-.410,.637),(0,-.570,.572),'Head',2)
 b('Abdomen.03',bz(23),bz(28),'Abdomen.02')
 b('Tail.Neck',bz(28),(0,.486,.289),'Abdomen.03',4)
 b('Tail.Club',(0,.486,.289),(0,.553,.500),'Tail.Neck',4)
 b('Fork.Base',(0,-.500,.838),(0,-.497,.916),'Head',4)
 for sd,sg in [('L',1),('R',-1)]:
  b('Fork.'+sd,(0,-.497,.916),(sg*.242,-.470,.997),'Fork.Base',4)
  pt=face_xyz(sg*1.30,.20);b('Eye.'+sd,pt,pt+V((sg*.030,-.008,.008)),'Head',2)
  for i in (0,1):
   p,q,t,rad=foot(i,sg);suffix=str(i+1)+'.'+sd
   b('Foot.'+suffix,p,t,BODY[i],3)
   b('Helper.Socket.'+suffix,p,p+V((0,-.017,.012)),BODY[i],6,False)
   c=t+V((sg*.035,0,0));b('IK.'+suffix,c,c+V((0,-.025,0)),'Helper.Socket.'+suffix,5,False)
   b('Target.'+suffix,t,t+V((0,-.012,.006)),'IK.'+suffix,6,False)
 bpy.ops.object.mode_set(mode='OBJECT');arm.display_type='BBONE';arm.collections[-1].is_visible=False
 for pb in r.pose.bones:
  pb.rotation_mode='QUATERNION';pb.bone.bbone_x=pb.bone.bbone_z=.0025
  if pb.name.startswith('Foot.'):
   sf=pb.name[5:];ik=pb.constraints.new('IK');ik.name='Adhesive pad • IK / FK';ik.target=r;ik.subtarget='Target.'+sf;ik.chain_count=1;ik.use_stretch=False
   drv=ik.driver_add('influence').driver;drv.type='AVERAGE';v=drv.variables.new();v.targets[0].id=r;v.targets[0].data_path='["ik_fk"]'
  if pb.name.startswith('IK.'):pb.bone.color.palette='THEME03'
 return r
