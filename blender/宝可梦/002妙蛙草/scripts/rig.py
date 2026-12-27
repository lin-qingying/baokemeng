import bpy,math
from math import sin,cos,pi
from mathutils import Vector,Matrix
from geometry import *
LABELS=['0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾 / 翼 / 饰','5 · IK 控制','6 · 辅助与极向']
LEAVES=[('Lateral.L',.992,-.126,.69,.186,.145),('Lateral.R',-.985,-.17,.704,.189,.091),('Axial.Fore',.035,-.999,.418,.151,.04),('Axial.Hind',-.17,.986,.682,.169,-.127)]
def limb(side,lim):
 s=1 if side=='L' else -1
 if lim=='Fore':return [(.222*s,-.20,.43),(.249*s,-.184,.25),(.269*s,-.24,.105),(.273*s,-.32,.036)]
 return [(.185*s,.177,.374),(.224*s,.145,.213),(.233*s,.188,.108),(.236*s,.146,.038)]
def leafpt(leaf,t):
 _,dx,dy,length,_,height=leaf
 n=leaf[0];sweep=(.052 if n.endswith('.L') else -.033 if n.endswith('.R') else .019 if 'Fore' in n else -.040)
 sidecurve=sweep*sin(pi*t)*t**.35 + sweep*.37*t*t
 droop=(.028 if 'Lateral' in n else .017 if 'Fore' in n else -.013)*smooth((t-.71)/.29)
 return V((dx*length*t-dy*sidecurve,.125+dy*length*t+dx*sidecurve,.650+height*(.97*t)+.034*sin(pi*t)-.021*t*t-droop))
def make_rig(col):
 arm=bpy.data.armatures.new('Creature.Rig');rig=bpy.data.objects.new('Creature.Rig',arm);col.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 cats={};defs={}
 def b(n,a,z,pa=None,g=1,deform=True):
  eb=arm.edit_bones.new(n);eb.head=a;eb.tail=z;eb.use_deform=deform
  if pa:eb.parent=arm.edit_bones[pa]
  cats[n]=g;defs[n]=(a,z,pa)
 b('Root',(0,0,0),(0,0,.15),g=0);b('Hips',(0,.190,.325),(0,.060,.382),'Root');b('Spine',(0,.060,.382),(0,-.075,.40),'Hips');b('Chest',(0,-.075,.40),(0,-.21,.43),'Spine');b('Neck',(0,-.21,.43),(0,-.295,.45),'Chest');b('Head',(0,-.295,.45),(0,-.54,.48),'Neck',2);b('Jaw',(0,-.265,.383),(0,-.57,.34),'Head',2)
 b('Bud.Base',(0,.125,.50),(0,.125,.69),'Spine',4);b('Bud.Crown',(0,.125,.69),(0,.14,.975),'Bud.Base',4)
 for leaf in LEAVES:
  n=leaf[0];b('Leaf.Base.'+n,leafpt(leaf,.035),leafpt(leaf,.43),'Bud.Base',4);b('Leaf.Tip.'+n,leafpt(leaf,.43),leafpt(leaf,1),'Leaf.Base.'+n,4)
 for side,s in [('L',1),('R',-1)]:
  b('Ear.Base.'+side,(.205*s,-.30,.55),(.273*s,-.28,.68),'Head',4)
  b('Eye.'+side,(.195*s,-.505,.503),(.195*s,-.545,.503),'Head',2)
  for li in ['Fore','Hind']:
   name=f'{li}.{side}';a,j,ank,toe=map(V,limb(side,li));p=V((j.x,j.y+(1 if li=='Fore' else -1)*.33,j.z))
   b('Upper.'+name,a,j,'Chest' if li=='Fore' else 'Hips',3);b('Lower.'+name,j,ank,'Upper.'+name,3);b('End.'+name,ank,toe,'Lower.'+name,3)
   b('IK.'+name,(ank.x,ank.y,.03),(ank.x,ank.y-.09,.03),'Root',5,False);b('Target.'+name,ank,toe,'IK.'+name,6,False);b('Pole.'+name,p,p+V((0,0,.06)),'Root',6,False)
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
 rig['ik_fk']=1.0;rig.id_properties_ui('ik_fk').update(min=0,max=1,description='1 IK / 0 FK; move IK.*; rotate FK deform bones')
 def drive(c):
  fc=c.driver_add('influence');d=fc.driver;d.type='AVERAGE';v=d.variables.new();v.name='ik_fk';v.targets[0].id=rig;v.targets[0].data_path='["ik_fk"]'
 for li in ['Fore','Hind']:
  for side in ['L','R']:
   n=li+'.'+side;c=rig.pose.bones['Lower.'+n].constraints.new('IK');c.name='IK';c.target=rig;c.subtarget='Target.'+n;c.chain_count=2;c.use_stretch=False;c.pole_target=rig;c.pole_subtarget='Pole.'+n;drive(c)
   cr=rig.pose.bones['End.'+n].constraints.new('COPY_ROTATION');cr.name='IK follow';cr.target=rig;cr.subtarget='Target.'+n;cr.owner_space='POSE';cr.target_space='POSE';drive(cr)
   target=V(defs['Lower.'+n][0])
   def err(angle):
    c.pole_angle=angle;bpy.context.view_layer.update();return (rig.pose.bones['Lower.'+n].head-target).length
   best=min(range(-180,181,10),key=lambda a:err(math.radians(a)))
   best=min([best+i/10 for i in range(-100,101)],key=lambda a:err(math.radians(a)));c.pole_angle=math.radians(best)
 for p in rig.pose.bones:p.rotation_mode='XYZ'
 rig.show_in_front=True;arm.display_type='OCTAHEDRAL'
 return rig
