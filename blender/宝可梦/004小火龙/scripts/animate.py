"""Seven actual hand-directed clips. IK feet set in world support phase and solved against evaluated soles."""
import bpy,math,numpy as np,json,sys,os
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
R=Path(__file__).resolve().parents[1];T=R/'technical';rig=bpy.data.objects['Creature.Rig'];bones=rig.pose.bones;sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
skin=next(o for o in sc.objects if o.name.startswith('皮肤'));P=math.pi
spec={'Idle':41,'Walk':33,'Run':25,'Jump':33,'Attack':29,'Hit':25,'Face':49}
sc.render.fps=24
focus=set(os.getenv('ACTS','').split(',')) if os.getenv('ACTS') else None
for ac in list(bpy.data.actions):
 if not focus or ac.name in focus:bpy.data.actions.remove(ac)
rig.animation_data_create();ad=rig.animation_data
def clamp(v,a=0,b=1):return max(a,min(v,b))
def smooth(v):v=clamp(v);return v*v*(3-2*v)
def bell(u,a,b,c):
 if u<=a or u>=c:return 0.
 return smooth((u-a)/(b-a)) if u<=b else 1-smooth((u-b)/(c-b))
def reset():
 for b in bones:b.matrix_basis=Matrix.Identity(4)
def vloc(name,x=0,y=0,z=0):
 b=bones[name];b.location=b.bone.matrix_local.to_quaternion().inverted()@Vector((x,y,z))
def worldRot(n,p=0,r=0,y=0):
 b=bones[n];B=b.bone.matrix_local.to_quaternion()
 q=Quaternion((0,0,1),math.radians(y))@Quaternion((0,1,0),math.radians(r))@Quaternion((1,0,0),math.radians(p));b.rotation_quaternion=B.inverted()@q@B
exec(compile((R/'scripts'/'arm_choreography.py').read_text(),'arm_choreography.py','exec'))
def pts():
 m=skin.evaluated_get(dg).data;x=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',x);return x.reshape(-1,3)
reset();bpy.context.view_layer.update();x=pts();low=x[:,2]<.015
feet={s:np.flatnonzero(low&(x[:,0]*sg>0)) for s,sg in [('L',1),('R',-1)]}
G=json.loads((T/'地面目标与实测.json').read_text()) if focus else {}
rotNames=set(['Hips','Spine','Chest','Neck','Head','Jaw','Tongue','Flame']+['Tail.%02d'%j for j in range(1,7)]+['IK.'+k+'.'+s for k in ['Arm','Leg'] for s in 'LR']+['Finger.'+str(j)+'.'+s for s in 'LR' for j in [1,2,3]])
locNames=set(['Root','Hips','Pole.Leg.L','Pole.Leg.R','Pole.Arm.L','Pole.Arm.R']+['IK.'+k+'.'+s for k in ['Arm','Leg'] for s in 'LR'])
for name,end in spec.items():
 if focus and name not in focus:continue
 a=bpy.data.actions.new(name);a.use_fake_user=True;ad.action=a;track=[]
 for fr in range(1,end+1):
  sc.frame_set(fr);reset();u=(fr-1)/(end-1);ph=u*P*2;si=math.sin(ph);co=math.cos(ph);Gphase={}
  root=[0,0,0];hips=[0,0,0];hipangles=[0,0,0];spine=[0,0,0];chest=[0,0,0];head=[0,0,0];neck=[0,0,0]
  jaw=0.;tn=0.;bl=[0,0];fl=1.2*si;tailamp=2.1;stride=0;armoffset={};legoffset={};armangle={};legangle={};grip=0.;pose=0.
  for sg,sd in [(1,'L'),(-1,'R')]:
   armoffset[sd]=[0,0,0];legoffset[sd]=[0,0,0];armangle[sd]=[0,0,0];legangle[sd]=[0,0,0];Gphase[sd]=0.
  if name=='Idle':
   hips[2]=.0019*si;chest=[1.6*si,0,.9*si];head=[-2.2*si,1.3*si,-1.4*si];jaw=.78*si;bl=[bell(u,.46,.52,.60)]*2
   for sg,sd in [(1,'L'),(-1,'R')]:armoffset[sd]=[.0012*sg*si,-.0022*si,.0025*si]
  if name in ('Walk','Run'):
   run=name=='Run';L=.129 if run else .105;stance=.345 if run else .592
   root[1]=-L*u/stance
   feetphase=[(u+d)%1 for d in (0,.5)]
   suspension=max(0.,min(math.sin(P*(t-stance)/(1-stance)) if t>stance else 0. for t in feetphase))
   # Childlike grounded walk versus a true alternating sprint with two aerial windows.
   hips=[(.004 if not run else .005)*math.sin(ph+.25),0,(-.004+.004*math.cos(2*ph+.5)) if not run else (-.003+.006*math.cos(2*ph+.7)+.017*suspension)]
   hipangles=[3.5 if not run else 6.,(2.7 if run else 1.8)*si,(5.7 if run else 4.0)*si];spine=[(2.3 if run else 1.6)*math.cos(2*ph),-1.7*si,-2.9*si]
   chest=[(10. if run else 4.)+(2. if run else 1.)*math.cos(2*ph),1.5*si,-6.8*si];head=[(-10 if run else -3)-2.0*math.cos(2*ph),-1.4*si,3.1*si];tailamp=5.9 if run else 3.4;fl=3.*si
   for sg,sd in [(1,'L'),(-1,'R')]:
    t=(u+(0 if sg==1 else .5))%1
    if t<=stance:localY=-L*.5+L*t/stance;up=0.;swing=0.
    else:
     w=(t-stance)/(1-stance);localY=L*.5-L*smooth(w);swing=math.sin(P*w);up=(.041*swing**.61 if run else .030*swing**1.08)
    legoffset[sd]=[sg*(.0027*up/.068+.018*swing),localY,up];Gphase[sd]=up
    # Opposite arm protracts as the near leg trails; keep wrist reachable rather than a translated straight rod.
    armoffset[sd]=[-(.007 if run else .006)*sg,-(.81 if run else .53)*localY+(.009 if run else .004),(.019 if run else .008)+(.011 if run else .006)*math.cos(2*P*t)]
    armangle[sd]=[(17 if run else 9)*math.sin(2*P*t),0,sg*6*math.cos(2*P*t)]
    vloc('Pole.Leg.'+sd,sg*(.025 if run else .014)*swing,.004*swing,0.)
    legangle[sd]=[-(5. if run else 3.)*swing,0,sg*(1.8 if run else 1.)*swing]
  if name=='Jump':
   squat=bell(u,.00,.17,.37)+bell(u,.74,.85,1);lift=math.sin(P*clamp((u-.23)/.52))**1.12 if .23<u<.75 else 0
   root[2]=.119*lift;hips[2]=-.032*squat-.009*lift;chest=[9*squat-4*lift,0,0];head=[-6*squat+3*lift,0,0];jaw=2.8*lift;tailamp=2.7;fl=5*lift
   for sg,sd in [(1,'L'),(-1,'R')]:
    legoffset[sd]=[.001*sg,-.008*lift,.019*lift];Gphase[sd]=root[2]+.019*lift
    armoffset[sd]=[.003*sg,-.018*lift,.023*lift-.011*squat];armangle[sd]=[-8*lift,2*sg*lift,0]
  if name=='Attack':
   wind=bell(u,0,.23,.46);bite=bell(u,.225,.515,.785);follow=bell(u,.47,.695,1)
   hips=[.005*wind-.004*bite,-.028*bite+.010*wind,-.017*bite-.015*wind];hipangles=[3*bite,2*wind,5*wind-5*bite];spine=[5*bite-5*wind,0,-7*wind+4*bite]
   chest=[13*bite-10*wind,1*wind,10*wind-8*bite];neck=[5*bite-4*wind,0,-3*wind];head=[-11*wind-10*bite+4*follow,0,7*wind-4*bite]
   jaw=-3.5*wind+10.0*bite-2.*follow;tn=.45*bite;grip=14*bite;tailamp=5.2
   for sg,sd in [(1,'L'),(-1,'R')]:
    # Open guard → asymmetric forward paw / roaring lunge → return.
    armoffset[sd]=[sg*(.013*wind-(.032 if sg==1 else .004)*bite),(.049 if sg==1 else .040)*wind-(.074 if sg==1 else -.029)*bite,.035*wind+(.023 if sg==1 else .014)*bite]
    armangle[sd]=[-16*bite+8*wind,sg*5*wind,sg*9*wind]
  if name=='Hit':
   hit=bell(u,.03,.25,.73);reb=bell(u,.50,.77,1);hips=[.006*hit,.004*hit,-.016*hit];chest=[-10*hit+3*reb,4*hit,3*hit];head=[-8*hit+4*reb,4*hit,-6*hit];jaw=6*hit;bl=[.97*bell(u,.08,.22,.53)]*2;tailamp=2.8;grip=4*hit
   for sg,sd in [(1,'L'),(-1,'R')]:armoffset[sd]=[sg*.005*hit,.008*hit,.014*hit];armangle[sd]=[-4*hit,sg*5*hit,0]
  if name=='Face':
   w1=bell(u,0,.115,.23);w2=bell(u,.19,.30,.40);close=bell(u,.34,.59,.76);open0=bell(u,.68,.84,1)
   bl=[w1,w2];head=[2.7*(w1-w2),1.9*(w1+w2),12*(w1-w2)+5*close];jaw=-14.5*close+10*open0;tn=1.1*open0;tailamp=1.
  vloc('Root',*root);vloc('Hips',*hips);worldRot('Hips',*hipangles);worldRot('Spine',*spine);worldRot('Chest',*chest);worldRot('Neck',*neck);worldRot('Head',*head);worldRot('Jaw',0.);worldRot('Tongue',tn*.20);rig['mouth_seal']=max(-1.,min(1.,-jaw/(14.5 if jaw<0 else 10.)));rig.keyframe_insert(data_path='["mouth_seal"]',frame=fr,group='Jaw')
  for k in range(1,7):worldRot('Tail.%02d'%k,(.36+k*.13)*math.sin(ph-k*.32),.24*math.sin(ph+k*.30),(.42+k*.10)*tailamp*math.sin(ph-k*.48))
  worldRot('Flame',fl,.55*si,1.*co)
  for j,(sg,sd) in enumerate([(1,'L'),(-1,'R')]):
   # Each independent physical lid pair follows its curved periorbital fold.
   rig['blink_'+sd]=float(bl[j]);rig.keyframe_insert(data_path='["blink_'+sd+'"]',frame=fr,group='Eyelids')
   for k in range(1,4):worldRot('Finger.'+str(k)+'.'+sd,grip*(.85+.06*k),0,sg*grip*.12)
   vloc('IK.Leg.'+sd,*legoffset[sd]);worldRot('IK.Leg.'+sd,*legangle[sd]);vloc('IK.Arm.'+sd,*armoffset[sd]);worldRot('IK.Arm.'+sd,*armangle[sd])
  if name in ('Walk','Run','Attack'):
   bpy.context.view_layer.update();dg.update()
   for sg,sd in [(1,'L'),(-1,'R')]:directed_arm(sd,sg,name,u)
  # Actual sole clearance, including deformed blunt heel with blended weights.
  for repeat in range(3):
   bpy.context.view_layer.update();dg.update();fp=pts();err=0.
   for sd in 'LR':
    z=float(fp[feet[sd],2].min());target=Gphase[sd];diff=target-z;err=max(err,abs(diff));legoffset[sd][2]+=diff
    vloc('IK.Leg.'+sd,*legoffset[sd])
   if err<.000018:break
  bpy.context.view_layer.update();fp=pts();track.append({'frame':fr,'target':[Gphase[s] for s in 'LR'],'actual':[float(fp[feet[s],2].min()) for s in 'LR'],'root_y':root[1]})
  for n in rotNames:bones[n].keyframe_insert('rotation_quaternion',frame=fr,group=n)
  for n in locNames:bones[n].keyframe_insert('location',frame=fr,group=n)
  for sd in 'LR':
   for path in ('scale','location'):bones['Eye.'+sd].keyframe_insert(path,frame=fr,group='Eye.'+sd)
 for curve in a.fcurves:
  for p in curve.keyframe_points:p.interpolation='LINEAR'
 print('motion',name,end,'max_sole_error_mm',max(abs(t-v)*1000 for row in track for t,v in zip(row['target'],row['actual'])),flush=True)
 G[name]=track
# Make every action explicitly own every channel used by another action. This also
# makes arbitrary action switching independent of the last pose in the editor.
acts=[bpy.data.actions.get(n) for n in spec];acts=[a for a in acts if a]
paths={(c.data_path,c.array_index) for a in acts for c in a.fcurves}
for a in acts:
 have={(c.data_path,c.array_index) for c in a.fcurves}
 for path,ix in sorted(paths-have):
  dflt=1. if path.endswith('scale') or path.endswith('rotation_quaternion') and ix==0 or 'ik_fk' in path else 0.
  c=a.fcurves.new(path,index=ix)
  for j in (1,spec[a.name]):c.keyframe_points.insert(j,dflt).interpolation='LINEAR'
ad.action=None;rig['mouth_seal']=0.;rig['blink_L']=0.;rig['blink_R']=0.;reset();sc.frame_set(0);bpy.context.view_layer.update();sc.frame_start=1;sc.frame_end=49
(T/'地面目标与实测.json').write_text(json.dumps(G,ensure_ascii=False))
(T/'动作清单.json').write_text(json.dumps(spec))
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(R/'models'/'model.blend'),compress=True)
