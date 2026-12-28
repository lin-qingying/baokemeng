"""Bind frozen cage, normalize evaluated official rest height, build real IK/FK and facial controls."""
import sys,json,math,bpy,numpy as np,os
from pathlib import Path
from mathutils import Vector,Matrix
from scipy.optimize import minimize_scalar
R=Path(__file__).resolve().parents[1]; T=R/'technical'; O=R/'models';O.mkdir(exist_ok=True)
tags=json.loads((T/'角色解剖点域.json').read_text());raw=np.array(tags['raw']);tags=tags['tags']
assert (T/'冻结指纹.json').read_bytes()==(T/'绑定前指纹.json').read_bytes()
sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();skin=next(o for o in sc.objects if o.name.startswith('皮肤'));objs=[o for o in sc.objects if o.type=='MESH'];N=len(skin.data.vertices);assert N==len(tags)
def points(o,evald=False):
 m=o.evaluated_get(dg).data if evald else o.data
 x=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',x);return x.reshape(-1,3).astype('d')
def mask(k,side=None,num=None):
 return np.array([l[0]==k and (side is None or l[1]==side) and (num is None or l[2]==num) for l in tags])
# Game LOD: one non-destructive Catmull-Clark step on the dense sculpted skin; keep small face forms at level two.
# An independent frozen-geometry surface-deviation audit compares to the original display level.
sourcelevel=int(os.getenv('DETAIL','1'));skin.modifiers[0].levels=skin.modifiers[0].render_levels=sourcelevel
bpy.context.view_layer.update();dg.update()
x=points(skin,True);soles=x[x[:,2]<x[:,2].min()+.00125];base=np.array([(soles[:,0].min()+soles[:,0].max())*.5,(soles[:,1].min()+soles[:,1].max())*.5,x[:,2].min()])
base[2]-=8.5e-9;S=.600/(x[:,2].max()-base[2])*1.00000135; tr=lambda z:(np.array(z)-base)*S
for o in objs:
 xx=points(o);o.data.vertices.foreach_set('co',tr(xx).astype('f').ravel());o.data.update();o['用途']='已绑定；保留可编辑造型和非破坏性曲面'
if skin.data.attributes.get('cage_id'):skin.data.attributes.remove(skin.data.attributes['cage_id'])
bpy.context.view_layer.update();dg.update()
xx=points(skin); 
def center(k,sg=None,n=None):
 m=mask(k,sg,n);assert m.any(),(k,sg,n);return xx[m].mean(0)
def rr(z):return tr((0,0,z))
V=lambda v:Vector(tuple(v));D={};roles={};rest={};sides={1:'L',-1:'R'}
exec(compile((R/'scripts'/'anatomical_lids.py').read_text(),'anatomical_lids.py','exec'));LID_BONES,LID_WEIGHTS=make_lids();objs += [bpy.data.objects[n] for n in LID_WEIGHTS]
arm=bpy.data.armatures.new('Creature · 小火龙骨架');rig=bpy.data.objects.new('Creature.Rig',arm);bpy.data.collections['骨架 · Rig'].objects.link(rig);rig.show_in_front=True;arm.display_type='OCTAHEDRAL'
rig['ik_fk']=1.;rig.id_properties_ui('ik_fk').update(min=0.,max=1.,description='1 = 世界空间足/手 IK，0 = 直接 FK。')
groupnames=['0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾 / 翼 / 饰','5 · IK 控制','6 · 辅助与极向']
groups=[arm.collections.new(n) for n in groupnames]
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,par=None,g=1,role='DEF'):
 h=V(h);t=V(t);assert (h-t).length>.0001,(n,h,t)
 g=2 if n in ['Jaw','Head','Tongue'] or n.startswith(('Mouth.','Dental.','Eye.')) else (3 if any(q in n for q in ('.Arm.','.Leg.','Finger.','Toe.')) and role=='DEF' else g)
 b=arm.edit_bones.new(n);b.head=h;b.tail=t
 if par:b.parent=arm.edit_bones[par]
 b.use_deform=role=='DEF';groups[g].assign(b);rest[n]=(h.copy(),t.copy());roles[n]=role
 return b
bone('Root',[0,0,0],[0,0,.05],g=0)
hips=tr([0,.023,.131]);sp=tr([0,.012,.200]);ch=tr([0,-.000,.258]);ne=tr([0,-.013,.319]);hd=tr([0,-.039,.365])
for n,h,t,par in [('Hips',hips,sp,'Root'),('Spine',sp,ch,'Hips'),('Chest',ch,ne,'Spine'),('Neck',ne,hd,'Chest'),('Head',hd,tr([0,-.055,.541]),'Neck')]:bone(n,h,t,par)
bone('Jaw',tr([0,-.091,.401]),tr([0,-.195,.361]),'Head',4)
exec(compile((R/'scripts'/'seal_controls.py').read_text(),'seal_controls.py','exec'));mouthPivots=seal_bones()
bone('Tongue',tr([0,-.151,.375]),tr([0,-.190,.374]),'Lip.Roll.Mid',4)
for ss,st in sides.items():
 c=center('Eye',ss,0);bone('Eye.'+st,c,c+[0,0,.024],'Head',4).align_roll(V((ss*.66,-.75,0)))
 for kind,P,par,g,idx in [('Arm','arm','Chest',2,(0,3,6,10)),('Leg','leg','Hips',3,(0,3,6,12))]:
  h,e,w,f=[center(P,ss,i) for i in idx]
  if kind=='Leg':h=.52*h+.48*(hips+np.array([ss*.057,-.007,.008]));e=e+np.array([ss*.001,-.009,.002])
  else:h=.70*h+.30*(ne+np.array([ss*.045,-.007,-.017]))
  key=kind+'.'+st
  for j,(part,a,b) in enumerate([('Upper',h,e),('Lower',e,w),('End',w,f)]):
   n=part+'.'+key;parent=par if j==0 else ('Upper' if j==1 else 'Lower')+'.'+key;bone(n,a,b,parent,g)
   if j<2:
    mb=bone('MCH.'+n,a,b,par if j==0 else 'MCH.Upper.'+key,6,'MCH')
    if j==1:mb.use_connect=True
  bone('IK.'+key,w,f,'Root',5,'CTRL');bone('Target.'+key,w,w+.5*(f-w),'IK.'+key,5,'MCH')
  axis=w-h;proj=h+axis*np.dot(e-h,axis)/np.dot(axis,axis);d=e-proj;d/=np.linalg.norm(d)
  pole=e+d*(.13 if kind=='Leg' else .12);bone('Pole.'+key,pole,pole+[0,0,.024],'Root',6,'CTRL')
  for k in range(3):
   group='Digit' if kind=='Arm' else 'Toe';sel=np.where(mask(group,ss,k))[0]
   wa=np.array([tags[i][3] for i in sel]);a=xx[sel[wa==wa.min()]].mean(0);b=xx[sel[wa==wa.max()]].mean(0)
   bone(('Finger.' if kind=='Arm' else 'Toe.')+str(k+1)+'.'+st,a,b,'End.'+key,g)
for j,(i,k) in enumerate([(0,2),(2,4),(4,6),(6,8),(8,10),(10,11)]):
 bone('Tail.%02d'%(j+1),center('tail',1,i),center('tail',1,k),'Hips' if not j else 'Tail.%02d'%j,4)
fire=next(o for o in objs if o.name.startswith('尾端'));firept=points(fire)
bone('Flame',rest['Tail.06'][1],firept[firept[:,2].argmax()],'Tail.06',4)
for n,(h,t,st,disp,lift) in LID_BONES.items():bone(n,h,t,'Head',2)
bpy.ops.object.mode_set(mode='OBJECT')
lid_drivers()
def drv(c):
 f=c.driver_add('influence');d=f.driver;d.type='AVERAGE';v=d.variables.new();v.name='ik_fk';v.targets[0].id=rig;v.targets[0].data_path='["ik_fk"]'
angles={}
for st in 'LR':
 for kind in ('Arm','Leg'):
  key=kind+'.'+st;up='MCH.Upper.'+key;lo='MCH.Lower.'+key;ik=rig.pose.bones[lo].constraints.new('IK');ik.name='双节IK，已依骨架标定极向';ik.target=rig;ik.subtarget='Target.'+key;ik.pole_target=rig;ik.pole_subtarget='Pole.'+key;ik.chain_count=2;ik.use_stretch=False
  def score(angle):
   ik.pole_angle=float((angle+math.pi)%(2*math.pi)-math.pi);bpy.context.view_layer.update()
   e=rig.evaluated_get(dg);return sum(float(np.linalg.norm(np.array(e.pose.bones[n].matrix)-np.array(arm.bones[n].matrix_local))**2) for n in (up,lo))
  cands=np.linspace(-math.pi,math.pi,17);best=min(cands,key=score);ans=minimize_scalar(score,bounds=(best-.43,best+.43),method='bounded',options={'xatol':1e-6});err=score(ans.x);angles[key]=[float(ik.pole_angle),float(err)]
  for pp in ('Upper','Lower','End'):
   b=rig.pose.bones[pp+'.'+key];co=b.constraints.new('COPY_TRANSFORMS' if pp!='End' else 'COPY_ROTATION');co.name='世界约束 / IK–FK';co.target=rig;co.subtarget='MCH.'+pp+'.'+key if pp!='End' else 'IK.'+key;co.owner_space=co.target_space='POSE';drv(co)
# Weight by authored anatomical topology and ring station, not euclidean nearest-neighbour bone.
def smooth(q):
 q=float(np.clip(q,0,1));return q*q*(3-2*q)
def mix(a,b,w):
 w=float(np.clip(w,0,1));d={}
 for group,c in [(a,1-w),(b,w)]:
  if isinstance(group,str):group={group:1.}
  for n,k in group.items():d[n]=d.get(n,0)+c*k
 return d
def chain(t,lst):
 if t<=lst[0][0]:return {lst[0][1]:1.}
 for (a,ba),(b,bb) in zip(lst,lst[1:]):
  if t<=b:return mix(ba,bb,smooth((t-a)/(b-a)))
 return {lst[-1][1]:1.}
def skinweights(i):
 q=tags[i];k=q[0];x,y,z=raw[i];sx=1 if x>=0 else -1;st=sides[sx]
 if k=='Eye':return mix('Head','Eye.'+st,1-smooth((q[2]-1.02)/.22))
 if k=='EyeTransition':return mix('Head','Eye.'+st,.045*q[2])
 if k=='Tongue':
  rr0,ph=q[1:];t=abs(43.2*rr0*math.cos(ph));v=.504+rr0*math.sin(ph)*(.453 if math.sin(ph)>0 else .411)
  jw=(1-smooth((v-.40)/.66)*.63)*(1-smooth((t-24)/33)*.88)
  return mix(mix('Head','Jaw',jw),'Tongue',.52*(1-smooth((rr0-.25)/.75))*jw)
 if k=='j':
  row,t=q[1:];theta=abs(math.degrees(t));a=1-smooth((theta-16)/40)
  # Common oral commissure remains fully on Head, so the joined point cannot tear.
  jw=[.95,.98,1,1,1,1,.95,.43,.03,0,0][int(row)]*a
  return mix('Head','Jaw',jw)
 if k=='h':return {'Head':1}
 if k=='b':
  t=q[2];c=chain(z,[(18,'Hips'),(31,'Spine'),(44,'Chest'),(51.5,'Chest'),(56.2,'Neck'),(61,'Head')])
  if z>=53:
   a=1-smooth((abs(math.degrees(t))-15)/44)
   c=mix(c,'Jaw',smooth((z-53)/8)*a*.95)
  if abs(math.degrees(t))>38 and z<38:c=mix(c,'Upper.Leg.'+st,.19*math.exp(-((z-24)/9)**2)*smooth((abs(x)-6)/9))
  if z>39 and z<58:c=mix(c,'Upper.Arm.'+st,.18*math.exp(-((z-49)/6)**2)*smooth((abs(x)-7)/8))
  if y>7 and z<34:c=mix(c,'Tail.01',.20*math.exp(-((z-22)/9)**2)*smooth((y-7)/8))
  return c
 if k in ('leg','arm'):
  st=sides[q[1]];t=q[2];K='Arm.' if k=='arm' else 'Leg.';a,b,c=['Upper.'+K+st,'Lower.'+K+st,'End.'+K+st]
  return chain(t,[(-.7,'Chest' if k=='arm' else 'Hips'),(.85,a),(2.1,a),(4.2,b),(5.1,b),(7.15,c)])
 if k in ('Digit','Toe'):
  st=sides[q[1]];name=('Finger.' if k=='Digit' else 'Toe.')+str(int(q[2])+1)+'.'+st
  return mix('End.'+('Arm.' if k=='Digit' else 'Leg.')+st,name,smooth((q[3]+.015)/.6))
 if k=='tail':
  return chain(q[2],[(-1,'Hips'),(.9,'Tail.01'),(2.8,'Tail.02'),(4.8,'Tail.03'),(6.8,'Tail.04'),(8.8,'Tail.05'),(10.7,'Tail.06')])
 if z>=64:return {'Head':1.}
 if z<12:return {'End.Leg.'+st:1}
 if abs(x)>24:return {'End.Arm.'+st:1}
 raise ValueError((i,q,raw[i]))
exec(compile((R/"scripts"/"weight_fields.py").read_text(),"weight_fields.py","exec"))
def assign(o,i,w):
 w=dict(sorted(((k,v) for k,v in w.items() if v>1e-5),key=lambda a:-a[1])[:4]);sw=sum(w.values());assert 0<len(w)<=4,(i,w)
 for n,p in w.items():
  vg=o.vertex_groups.get(n) or o.vertex_groups.new(name=n);vg.add([i],p/sw,'REPLACE')
for o in objs:
 if o==skin:
  for i in range(N):assign(o,i,skinweights(i))
 elif o.name in LID_WEIGHTS:
  for i,ww in enumerate(LID_WEIGHTS[o.name]):assign(o,i,ww)
 elif o==fire:
  # Tail tip penetrates the flame core intentionally; proximal flame remains anchored.
  for i,v in enumerate(o.data.vertices):assign(o,i,mix('Tail.06','Flame',smooth((v.co.z-.320)/.100)*.85))
 else:
  st='L' if ('左' in o.name or o.name.endswith('· 1')) else 'R'
  a=chinw([8.23,-21.7,63.68])
  w={'Head':1.} if not o.name.startswith('下犬齿') else mix('Head','Jaw',a)
  for i in range(len(o.data.vertices)):assign(o,i,w)
 tri=o.modifiers.new('导出分面 · 固定对角线','TRIANGULATE');tri.quad_method='FIXED';tri.ngon_method='CLIP'
 md=o.modifiers.new('驱动 · 皮肤与面部','ARMATURE');md.object=rig;md.use_deform_preserve_volume=False
 o.parent=rig
for n in ['Mouth.Mid','Mouth.Corner.L','Mouth.Corner.R','Lip.Roll.Mid','Lip.Roll.Corner.L','Lip.Roll.Corner.R','Alveolar.Roll.Mid','Alveolar.Roll.Corner.L','Alveolar.Roll.Corner.R','Chin.Support']:
 if skin.vertex_groups.get(n) is None:skin.vertex_groups.new(name=n)
exec(compile((R/'scripts'/'precision_layer.py').read_text(),'precision_layer.py','exec'));add_precision(skin,rig,tags)
exec(compile((R/'scripts'/'socket_weights.py').read_text(),'socket_weights.py','exec'));seat_enamel(skin,rig,[o for o in objs if '犬齿' not in o.name]);configure_seal()
for g in (6,):groups[g].is_visible=False
# Camera and lights are separate from the export; reframe by the same uniform normalization.
for o in sc.objects:
 if o.type in ('CAMERA','LIGHT'):
  o.location=tr(o.location); 
  if o.type=='CAMERA':o.data.ortho_scale*=S
sc.render.fps=24;sc.frame_set(0);bpy.context.view_layer.update()
for a in rig.pose.bones:a.rotation_mode='QUATERNION'
bpy.context.preferences.filepaths.save_version=0
T.joinpath('骨架元数据.json').write_text(json.dumps({'base':base.tolist(),'S':S,'limb_rest_errors':angles,'bones':roles,'source_subdivision':sourcelevel,'skin_name':skin.name,'rest':{n:[list(a),list(b)] for n,(a,b) in rest.items()}},ensure_ascii=False,indent=2))
print('POLES',angles,'range',points(skin,True).min(0),points(skin,True).max(0))
# Sub-micron tolerance compensation on the top/sole cage only, not an object transform.
for _ in range(3):
 pv=points(skin,True);loz,topz=float(pv[:,2].min()),float(pv[:,2].max());za=float(np.float32(.6))-topz
 if abs(za)<3.05e-8 and abs(loz)<1e-8:break
 for ve in skin.data.vertices:
  if ve.co.z>.55:ve.co.z+=za
  elif ve.co.z<.028:ve.co.z-=loz
 skin.data.update();bpy.context.view_layer.update();dg.update()
print('normalized_rest',points(skin,True)[:,2].min(),points(skin,True)[:,2].max())
bpy.ops.wm.save_as_mainfile(filepath=str(T/os.getenv('RIG_FILENAME','绑定候选.blend')),compress=True)
