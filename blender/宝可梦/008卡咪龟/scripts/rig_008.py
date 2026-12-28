"""Bind the approved 008 rest sculpture (turtle): rigid shells, two articulated plume paths,
bilateral ear fins, real hip/knee/ankle and shoulder/elbow/wrist IK/FK; cavity-weighted jaw and eye rig."""
import bpy,numpy as np,math,json,sys,os
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from scipy.optimize import minimize_scalar
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parents[1];T=D/'technical';sys.path.insert(0,str(D/'scripts'));from rig_common import *
sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();coll=bpy.data.collections['模型 · Creature'];objs=list(coll.all_objects);obj={o.name.split(' · ')[0]:o for o in objs};G=json.loads((D/'reports'/'geometry.json').read_text());V=lambda p:Vector(tuple(p));A=lambda p:np.array(p,float)
def transform(p,al=1):
 x,y,z=p;ang=math.radians(2.9)*al;Y=y*math.cos(ang)-(z-.226)*math.sin(ang);Z=.226+y*math.sin(ang)+(z-.226)*math.cos(ang);return np.array([x,Y+G['yOffset'],Z-G['ground']])*G['factor']
def xyz(n):return points(obj[n])
# Dental fit: keep the two upper gum rings anchored. The previous lower crown hooked
# backwards through the swept mandible at middle mouth angles; give its distal end the
# correct outward rake. Only this small tooth mounting changes from the accepted R23 neutral.
for sd,sg in [('L',1),('R',-1)]:
 ob=obj['Fang.'+sd];pp=points(ob);ix=np.arange(len(pp))//14;ix[-2:]=[0,5];mm=np.array([0,.0008,.002,.006,.010,.012])[ix];pp+=mm[:,None]*np.array([sg*.79,-.62,0]);ob.data.vertices.foreach_set('co',pp.astype('f').ravel());ob.data.update()
bpy.context.view_layer.update();dg.update()
rest0={o.name:points(o,dg) for o in objs};Pbody=rest0[obj['Head'].name];head=obj['Head'];bm=head.evaluated_get(dg).data;bm.calc_loop_triangles();bt=BVHTree.FromPolygons(Pbody,[p.vertices[:] for p in bm.loop_triangles],all_triangles=True)
arm=bpy.data.armatures.new('卡咪龟 · 解剖骨架');rig=bpy.data.objects.new('Creature.Rig',arm);c=bpy.data.collections.new('骨架 · Rig');sc.collection.children.link(c);c.objects.link(rig);rig.show_in_front=True;arm.display_type='OCTAHEDRAL';rig['ik_fk']=1.;rig.id_properties_ui('ik_fk').update(min=0.,max=1.,description='1 = 世界空间四肢 IK；0 = FK')
for k,desc in [('blink_L','左侧真实眼睑闭合'),('blink_R','右侧真实眼睑闭合')]:
 rig[k]=0.;rig.id_properties_ui(k).update(min=0.,max=1.,description=desc)
groups=[arm.collections.new(b) for b in ['0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾 / 翼 / 饰','5 · IK 控制','6 · 辅助与极向']]
for o in list(bpy.context.selected_objects):o.select_set(False)
rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT');rest={};roles={};digitverts={};earss={};bonecfg={}
def bone(n,h,t,par=None,g=1,role='DEF'):
 h=A(h);t=A(t);b=arm.edit_bones.new(n);b.head=V(h);b.tail=V(t);b.use_deform=role=='DEF'
 if par:b.parent=arm.edit_bones[par]
 groups[g].assign(b);rest[n]=(h,t);roles[n]=role;return b
bone('Root',(0,0,0),(0,0,.052),g=0)
for n,h,t,p in [('Hips',(0,.018,.224),(0,.015,.315),'Root'),('Spine',(0,.015,.315),(0,.011,.447),'Hips'),('Chest',(0,.011,.447),(0,-.002,.496),'Spine'),('Neck',(0,-.002,.496),(0,-.055,.538),'Chest'),('Head',(0,-.055,.538),(0,-.108,.756),'Neck')]:bone(n,h,t,p,g=2 if n=='Head' else 1)
bone('Jaw',(0,-.088,.557),(0,-.272,.526),'Head',2)
for st,sg in [('L',1),('R',-1)]:
 ey=xyz('Eye.'+st);cent=(ey.min(0)+ey.max(0))*.5;bone('Eye.'+st,cent,cent+[0,0,.032],'Head',2)
 er=xyz('Ear.'+st)[:-2].reshape(-1,60,3).mean(1);earss[st]=er
 bone('Ear.Base.'+st,er[2],er[21],'Head',4);bone('Ear.Tip.'+st,er[21],er[-1],'Ear.Base.'+st,4)
 for typ,par,sites in [('Arm','Chest',[(.145,.038,.480),(.236,-.035,.455),(.320,-.130,.484),(.395,-.172,.479)]),('Leg','Hips',[(.138,.021,.234),(.183,-.016,.148),(.211,.017,.063),(.222,-.078,.031)])]:
  k=typ+'.'+st;h,e,w,f=[A([sg*x,y,z]) for x,y,z in sites];bonecfg[k]=(h,e,w,f)
  for j,(nm,a,b) in enumerate([('Upper',h,e),('Lower',e,w),('End',w,f)]):
   n=nm+'.'+k;pa=par if j==0 else ('Upper.' if j==1 else 'Lower.')+k;bone(n,a,b,pa,3)
   if j<2:
    m=bone('MCH.'+n,a,b,par if j==0 else 'MCH.Upper.'+k,6,'MCH');m.use_connect=(j==1)
  bone('IK.'+k,w,f,'Root',5,'CTRL');bone('Target.'+k,w,(w+f)*.5,'IK.'+k,6,'MCH');axis=w-h;pr=h+axis*np.dot(e-h,axis)/np.dot(axis,axis);v=e-pr;pole=e+v/np.linalg.norm(v)*.145;bone('Pole.'+k,pole,pole+[0,0,.026],'Root',6,'CTRL')
 ao=obj['Arm.'+st];vv=xyz('Arm.'+st);adj={}
 for po in ao.data.polygons:
  if po.material_index!=1:continue
  ix=list(po.vertices)
  for i in ix:adj.setdefault(i,set()).update(ix)
 comps=[];todo=set(adj)
 while todo:
  cur={todo.pop()};stk=list(cur)
  while stk:
   j=stk.pop();new=(adj[j]&todo);cur.update(new);todo.difference_update(new);stk+=list(new)
  comps.append(np.array(sorted(cur),'i'))
 assert len(comps)==3
 dvec=A([sg*.92,-.35,0]);comps.sort(key=lambda a:vv[a].mean(0)[1])
 for j,ind in enumerate(comps,1):
  vals=vv[ind]@dvec;root=vv[ind[vals<np.percentile(vals,23)]].mean(0);end=vv[ind[vals>np.percentile(vals,85)]].mean(0);n='Finger.'+str(j)+'.'+st;bone(n,root,end,'End.Arm.'+st,3);digitverts[st,j]=set(ind.tolist())
 for j,xx in enumerate([-.054,0,.053],1):
  h=A([sg*(.226+xx),-.044+xx*.25,.036]);t=A([sg*(.232+xx),-.098+xx*.25,.020]);bone('Toe.'+str(j)+'.'+st,h,t,'End.Leg.'+st,3)
for n,h,t,p in [
 ('Tail.Root',(.052,.124,.185),(.112,.192,.180),'Hips'),('Tail.Stem',(.112,.192,.18),(.177,.276,.233),'Tail.Root'),('Tail.Fork',(.177,.276,.233),(.231,.335,.324),'Tail.Stem'),('Tail.Upper',(.231,.335,.324),(.253,.373,.498),'Tail.Fork'),('Tail.UpperTip',(.253,.373,.498),(.310,.446,.639),'Tail.Upper'),('Tail.Lower',(.231,.335,.324),(.296,.426,.369),'Tail.Fork'),('Tail.LowerTip',(.296,.426,.369),(.324,.457,.394),'Tail.Lower')]:bone(n,h,t,p,4)
bpy.ops.object.mode_set(mode='OBJECT')
for b in rig.pose.bones:b.rotation_mode='QUATERNION'
def driver(block,path,prop):
 f=block.driver_add(path);d=f.driver;d.type='AVERAGE';v=d.variables.new();v.name=prop;v.targets[0].id=rig;v.targets[0].data_path='["'+prop+'"]'
angles={}
for key in bonecfg:
 up='MCH.Upper.'+key;lo='MCH.Lower.'+key;ik=rig.pose.bones[lo].constraints.new('IK');ik.name='双节解剖IK';ik.target=rig;ik.subtarget='Target.'+key;ik.pole_target=rig;ik.pole_subtarget='Pole.'+key;ik.chain_count=2;ik.use_stretch=False
 def score(v):
  ik.pole_angle=float((v+math.pi)%(2*math.pi)-math.pi);bpy.context.view_layer.update();ev=rig.evaluated_get(dg);return sum(float(np.square(A(ev.pose.bones[n].matrix)-A(arm.bones[n].matrix_local)).sum()) for n in [up,lo])
 best=min(np.linspace(-math.pi,math.pi,17),key=score);res=minimize_scalar(score,bounds=(best-.45,best+.45),method='bounded',options={'xatol':1e-7});err=score(res.x);angles[key]=(float(ik.pole_angle),err)
 for nm in ['Upper','Lower','End']:
  pb=rig.pose.bones[nm+'.'+key];co=pb.constraints.new('COPY_TRANSFORMS' if nm!='End' else 'COPY_ROTATION');co.target=rig;co.subtarget='MCH.'+nm+'.'+key if nm!='End' else 'IK.'+key;co.owner_space=co.target_space='POSE';driver(co,'influence','ik_fk')
groups[6].is_visible=False
jaw=np.array([v.value for v in head.data.attributes['JawFlex'].data]);wstats={};gar={};exec(compile((D/'scripts'/'jaw_domain.py').read_text(),'jaw_domain.py','exec'))
for tag,o in obj.items():
 p=points(o);nn=len(p);gmap={};maxtrim=0
 def put(i,md):
  global maxtrim
  vv,discard=trim(md);maxtrim=max(maxtrim,discard)
  for n,v in vv.items():
   if n not in gmap:gmap[n]=o.vertex_groups.new(name=n)
   gmap[n].add([i],v,'REPLACE')
 for i,v in enumerate(p):
  x,y,z=v;s=tag.split('.')[-1];sg=1 if s=='L' else -1
  if tag in ['Shell','ShellRim']:w={'Spine':1.}
  elif tag=='Neck':w=chain(z,[(.465,'Chest'),(.510,'Neck'),(.553,'Head')])
  elif tag=='Head':w=mix('Head','Jaw',jaw[i])
  elif tag.startswith('Ear.'):
   u=(i//60)/(len(earss[s])-1) if i<len(p)-2 else (0 if i==len(p)-2 else 1)
   w=chain(u,[(.02,'Head'),(.24,'Ear.Base.'+s),(.39,'Ear.Base.'+s),(.72,'Ear.Tip.'+s)])
  elif tag.startswith('Arm.'):
   k='Arm.'+s;h,e,wi,en=bonecfg[k];axis=wi-h;axis/=np.linalg.norm(axis);f=np.dot(v-h,axis);ej=np.dot(e-h,axis);wj=np.dot(wi-h,axis);upper=float(smooth01((f-ej+.090)/.180));wrist=float(smooth01((f-wj+.066)/.139));root=float(smooth01((f+.058)/.151));w=mix('Chest',mix(mix('Upper.'+k,'Lower.'+k,upper),'End.'+k,wrist),root)
   for j in (1,2,3):
    dn='Finger.'+str(j)+'.'+s;ba,et=rest[dn];ab=et-ba;rate=float((v-ba)@ab/(ab@ab));dist=np.linalg.norm(v-(ba+np.clip(rate,0,1)*ab))
    if i in digitverts[s,j]:w=mix('End.'+k,dn,float(.38+.62*smooth01((rate+.2)/.88)));break
    if dist<.026 and rate>-.65 and f>wj+.020:w=mix(w,dn,float(.35*smooth01((rate+.65)/.65)*smooth01((.026-dist)/.010)))
  elif tag.startswith('Leg.'):
   k='Leg.'+s;upper=float(smooth01((z-.073)/.151));shin=float(smooth01((z-.026)/.093));hip=.83*float(smooth01((z-.198)/.080));w=mix(mix('End.'+k,mix('Lower.'+k,'Upper.'+k,upper),shin),'Hips',hip)
   if z<.067 and y<-.037:
    near=min(range(1,4),key=lambda j:np.linalg.norm(v[:2]-rest['Toe.'+str(j)+'.'+s][1][:2]));w=mix(w,'Toe.'+str(near)+'.'+s,float(smooth01((-.036-y)/.073)*smooth01((.07-z)/.035)))
  elif tag=='Tail':
   off=(x-.056)*math.sin(.646)+(y-.13)*math.cos(.646);base=chain(off,[(.018,'Hips'),(.084,'Tail.Root'),(.17,'Tail.Stem'),(.29,'Tail.Fork')]);br=float(smooth01((off-.255)/.105));upper=chain(z,[(.31,'Tail.Fork'),(.405,'Tail.Upper'),(.49,'Tail.Upper'),(.61,'Tail.UpperTip')]);lower=chain(off,[(.275,'Tail.Fork'),(.353,'Tail.Lower'),(.405,'Tail.Lower'),(.457,'Tail.LowerTip')]);u=float(smooth01((z-.335)/.103));w=mix(base,mix(lower,upper,u),br)
  elif tag.startswith('Eye.'):w={'Eye.'+s:1.}
  else:w={'Head':1.}
  put(i,w)
 wstats[tag]=dict(groups=list(gmap),cage_points=nn,largest_discarded_base_weight=maxtrim)
 o.parent=rig;o.matrix_parent_inverse=Matrix.Identity(4);md=o.modifiers.new('解剖形变 · 蒙皮','ARMATURE');md.object=rig;md.use_deform_preserve_volume=False
exec(compile((D/'scripts'/'blink_008.py').read_text(),'blink_008.py','exec'))
bpy.context.view_layer.update();dg.update();rest_error={}
for o in objs:
 new=points(o,dg);old=rest0[o.name];rest_error[o.name]=float(np.max(np.linalg.norm(new-old,axis=1)))
print('POLES',angles,'REST',max(rest_error.values()),flush=True)
meta={'bones':roles,'rest':{n:[a.tolist(),b.tolist()] for n,(a,b) in rest.items()},'ik_neutral_fit':angles,'before_after_bind_maximum_m':rest_error,'cage_weights':wstats}
(T/'骨架与权重组织.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
sc.render.fps=24;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'models'/'已绑定.blend'),compress=True)
