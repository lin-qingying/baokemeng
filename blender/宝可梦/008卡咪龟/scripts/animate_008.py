"""Seven hand directed actions with evaluated, real foot plant correction. Every half frame is authored
as a real source control sample; the clean runtime is independently baked at 48 Hz."""
import bpy,math,sys,json,os,numpy as np
from pathlib import Path
from mathutils import Quaternion,Vector,Matrix
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from rig_common import *;from armclear_008 import armclear;from runclear_008 import runclear
sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();rig=bpy.data.objects['Creature.Rig'];pb=rig.pose.bones;ad=rig.animation_data_create();rest={n:(A[0],A[1]) for n,A in json.loads((D/'technical'/'骨架与权重组织.json').read_text())['rest'].items()};spec={'Idle':25,'Walk':25,'Run':19,'Jump':27,'Attack':25,'Hit':19,'Face':33};sides=[('L',1),('R',-1)]
feet={sd:next(o for o in sc.objects if o.name.startswith('Leg.'+sd)) for sd,sg in sides};PI=math.pi;tau=2*PI
def bell(u,a,b,c):
 if not a<u<c:return 0.
 return float(smooth01((u-a)/(b-a)) if u<b else smooth01((c-u)/(c-b)))
def quat_world(n,xyz):
 basis=pb[n].bone.matrix_local.to_quaternion();x,y,z=np.radians(xyz);return basis.inverted()@Quaternion((0,0,1),z)@Quaternion((0,1,0),y)@Quaternion((1,0,0),x)@basis
def trans(n,xyz):pb[n].location=pb[n].bone.matrix_local.to_quaternion().inverted()@Vector(xyz)
def reset():
 for b in pb:b.matrix_basis=Matrix.Identity(4)
 rig['blink_L']=rig['blink_R']=0.;rig['ik_fk']=1.
skip={o.name:o.hide_viewport for o in bpy.data.collections['模型 · Creature'].all_objects if o not in feet.values()}
for nm in skip:bpy.data.objects[nm].hide_viewport=True
reset();sc.frame_set(0);bpy.context.view_layer.update();dg.update();f0={s:points(ob,dg) for s,ob in feet.items()};plant={s:np.flatnonzero(p[:,2]<p[:,2].min()+.00125) for s,p in f0.items()};cent={s:p[plant[s]].mean(0) for s,p in f0.items()};only=os.getenv('CLIP_ONLY','').split(',') if os.getenv('CLIP_ONLY') else [];goals=json.loads((D/'technical'/'实际足底目标.json').read_text()) if only else {};knots=json.loads((D/'technical'/'源动作半帧数.json').read_text()) if only else {}
for name,end in spec.items():
 if only and name not in only:continue
 if only and name in bpy.data.actions:
  for tr in list(ad.nla_tracks):
   if tr.name==name:ad.nla_tracks.remove(tr)
  bpy.data.actions.remove(bpy.data.actions[name])
 act=bpy.data.actions.new(name);act.use_fake_user=True;ad.action=act;track=[];iEnd=2*(end-1)
 for k in range(iEnd+1):
  fr=1+k*.5;fpsample(sc,fr);reset();u=k/iEnd;ph=tau*u;si=math.sin(ph);co=math.cos(ph);rt=np.zeros(3);hp=np.zeros(3);ha=np.zeros(3);sp=np.zeros(3);ch=np.zeros(3);he=np.zeros(3);ne=np.zeros(3);necklead=np.zeros(3);jaw=0.;blink=[0.,0.];ear=1.;tail=1.;grip=0.;gaze=np.zeros(3);targets={};footr={};handr={};footwant={};sidephase={};offset={}
  for sd,sg in sides:targets[sd]=np.zeros(3);footr[sd]=np.zeros(3);handr[sd]=np.zeros(3);footwant[sd]=0.;sidephase[sd]=0.;offset[sd]=np.zeros(3)
  if name=='Idle':
   hp=[.0024*si,0,-.004+.003*co];sp=[.9*si,0,.8*si];ch=[.7*si,0,0];he=[-1.3*si,.8*co,-1.6*si];jaw=.65*(1-co);blink=[bell(u,.59,.665,.75)]*2
   for sd,sg in sides:targets[sd]=[sg*.0018*si,-.003*si,.0032*si]
  if name in ('Walk','Run'):
   run=name=='Run';necklead=[0,-.012,.021] if run else [0,-.0025,.0085+.0015*math.cos(2*ph)]
   stride=.140 if run else .095;stance=.3975 if run else .58;rt[1]=-stride*u/stance
   if run and stance<(u%.5)<.5:rt[2]=.021*math.sin(PI*((u%.5)-stance)/(.5-stance))**1.35
   hp=[(.005 if run else .004)*si,0,(-.015 if run else -.017)+(-.010 if run else .004)*math.cos(2*ph)];ha=[5.0 if run else 1.8,2*si,3.8*si];sp=[5.5 if run else 1.4,-1.5*si,-2.3*si];ch=[3.4 if run else .7,0,-1.8*si];he=[-4.-1.5*math.cos(2*ph),-.7*si,1.8*si];tail=2.3 if run else 1.6;ear=2.0 if run else 1.25
   for sd,sg in sides:
    t=(u+(.5 if sd=='R' else 0))%1;sidephase[sd]=t
    if t<=stance:dy=-stride*.5+stride*t/stance;z=0.
    else:
     b=(t-stance)/(1-stance);dy=stride*.5-stride*float(smooth01(b));z=(.052 if run else .032)*math.sin(PI*b)**(1.40 if run else 1.55)
    offset[sd]=[.002*sg*z/.06,dy,z];footwant[sd]=rt[2]+z;targets[sd]=[-sg*.006*z/.04,-.43*dy,.006+.009*math.cos(t*tau)];handr[sd]=[5*math.sin(t*tau),0,sg*4*math.cos(t*tau)]
    if run:targets[sd]=[-sg*(.025+.013*math.sin(t*tau)),-.89*dy,-.012+.025*math.cos(t*tau)];handr[sd]=[13*math.sin(t*tau),sg*3*math.cos(t*tau),sg*8*math.cos(t*tau)]
  if name=='Jump':
   crou=bell(u,0,.145,.33)+bell(u,.71,.84,1);air=math.sin(PI*np.clip((u-.225)/.535,0,1))**1.18 if .225<u<.76 else 0
   rt[2]=.144*air;hp=[0,0,-.034*crou-.008*air];ha=[4.*crou-2*air,0,0];sp=[5.2*crou-2.9*air,0,0];he=[-5*crou+3*air,0,0];jaw=3*air;tail=2.4;ear=2.3
   for sd,sg in sides:
    offset[sd]=[sg*.003*air,-.012*air,.023*air];footwant[sd]=rt[2]+.023*air;targets[sd]=[sg*.018*air,-.018*air,.004*air-.022*crou];handr[sd]=[-8*air,sg*3*air,0];footr[sd]=[5*air,0,0]
  if name=='Attack':
   wind=bell(u,0,.27,.56);strike=bell(u,.27,.54,.83);necklead=[-.019*(strike-wind),-.008*wind+.027*strike,.032*wind+.046*strike]
   rt[1]=.036*wind-.076*strike;hp=[-.020*wind+.024*strike,0,-.032*wind-.030*strike];ha=[-2*wind+3*strike,-2*wind+3*strike,7.5*wind-9*strike];sp=[-3*wind+3.5*strike,1.5*wind-2.5*strike,9*wind-12*strike];ch=[-1*wind+.8*strike,0,3*wind-4*strike];he=[4*wind-5*strike,-2*wind+2*strike,-9.5*wind+13*strike];jaw=2.5*wind+4.5*strike;ear=2.0;tail=2.4;grip=wind+.5*strike
   for sd,sg in sides:
    offset[sd]=[0,-rt[1],0]
    if sd=='L':
     targets[sd]=np.array([+.008*wind-.018*strike,.012*wind-.062*strike,-.014*wind-.023*strike])+.92*(np.array([-.084,.051,-.045])*wind+np.array([-.156,-.108,-.005])*strike)
     handr[sd]=[-9*wind+4*strike,-5*wind+4*strike,-94*wind-69*strike]
    else:
     targets[sd]=np.array([-.027*wind-.026*strike,-.027*wind+.007*strike,-.027*wind-.029*strike])+.82*(np.array([.040,.020,-.030])*wind+np.array([.056,.043,-.037])*strike)
     handr[sd]=[-8*wind+4*strike,4*wind+2*strike,67*wind+94*strike]
   adv=float(smooth01((u-.235)/.205)) if u<.76 else 1-float(smooth01((u-.76)/.235));lift=0.
   if .235<u<.44:lift=.018*math.sin(PI*(u-.235)/.205)**1.4
   if .76<u<.995:lift=.014*math.sin(PI*(u-.76)/.235)**1.4
   offset['L']=[.005*adv,-rt[1]-.066*adv,lift];footwant['L']=lift
  if name=='Hit':
   imp=bell(u,.08,.28,.60);reb=bell(u,.35,.62,1);rt[1]=.049*imp;hp=[-.019*imp,0,-.031*imp];ha=[-7*imp,4.3*imp,-5*imp];sp=[-8*imp+2.5*reb,5.5*imp,-6*imp];ch=[-4*imp,3*imp,-3*imp];he=[-11*imp+4*reb,6*imp,-7*imp];necklead=[-.007*imp,-.008*imp,.020*imp];jaw=4.5*imp;blink=[imp,imp*.83];tail=1.8;ear=2.25
   for sd,sg in sides:
    offset[sd]=[0,-rt[1],0];targets[sd]=np.array([-sg*.015*imp,.030*imp,.024*imp])+.78*((np.array([-.053,-.070,-.052])*imp+np.array([.014,.011,.005])*reb) if sd=='L' else (np.array([-.047,.073,.049])*imp+np.array([-.011,-.012,-.009])*reb));handr[sd]=[-7*imp,0,sg*7*imp]
  if name=='Face':
   b1=bell(u,.01,.09,.17);b2=bell(u,.15,.25,.35);b3=bell(u,.78,.88,.99);blink=[max(b1,b3),max(b2,b3)];jaw=17.0*bell(u,.34,.55,.78);he=[-2*bell(u,.34,.55,.78),0,2*math.sin(ph)];gaze=[.4*math.sin(ph),0,1.3*math.sin(ph)];tail=.5;ear=1.24
  if name=='Attack':
   for sd,sg in sides:targets[sd]=np.asarray(targets[sd])+np.array([sg*.010,-.005,-.010])*(wind+strike)
  if name=='Attack':
   for sd,sg in sides:
    off,ang=armclear(sd,wind,strike,2);targets[sd]+=off;handr[sd]=ang
  if name=='Run':
   for sd,sg in sides:targets[sd]=np.array(targets[sd])+runclear(sd,sidephase[sd],2)
  trans('Root',rt);trans('Hips',hp);trans('Neck',necklead)
  for n,rr in [('Hips',ha),('Spine',sp),('Chest',ch),('Neck',ne),('Head',he),('Jaw',[jaw,0,0])]:pb[n].rotation_quaternion=quat_world(n,rr)
  for j,(sd,sg) in enumerate(sides):
   trans('IK.Arm.'+sd,targets[sd]);trans('IK.Leg.'+sd,offset[sd]);pb['IK.Arm.'+sd].rotation_quaternion=quat_world('IK.Arm.'+sd,handr[sd]);pb['IK.Leg.'+sd].rotation_quaternion=quat_world('IK.Leg.'+sd,footr[sd]);rig['blink_'+sd]=float(blink[j]);pb['Eye.'+sd].rotation_quaternion=quat_world('Eye.'+sd,gaze)
   for n,g in [('Ear.Base.',[1.9*ear*math.sin(ph+.32*sg),sg*1.9*ear*math.sin(ph-.41),1.4*sg*ear*si]),('Ear.Tip.',[2.7*ear*math.sin(ph-.40+.18*sg),sg*1.7*ear*math.sin(ph-.72),sg*.8*ear*co])]:
    if name=='Attack':
     scale=.48 if n=='Ear.Base.' else 1.;g=np.array(g)+scale*np.array([-6*wind+4*strike,sg*(2*wind+4*strike),sg*(-2*wind+3*strike)])
    if name=='Hit':
     scale=.46 if n=='Ear.Base.' else 1.;g=np.array(g)+scale*np.array([-13*imp+6*reb,sg*(5*imp-2*reb),sg*4*imp])
    if name=='Jump' and n=='Ear.Base.':g=np.array(g)*.78
    pb[n+sd].rotation_quaternion=quat_world(n+sd,g)
   for jj in range(1,4):
    b='Finger.'+str(jj)+'.'+sd;pb[b].rotation_quaternion=quat_world(b,[2.2*grip,sg*1.5*grip,0])
    b='Toe.'+str(jj)+'.'+sd;z=float(footwant[sd]);pb[b].rotation_quaternion=quat_world(b,[-1.6*min(z/.033,1.),0,0])
  for jj,n in enumerate(['Tail.Root','Tail.Stem','Tail.Fork','Tail.Upper','Tail.UpperTip','Tail.Lower','Tail.LowerTip']):
   lag=[0,.34,.61,.89,1.32,.74,1.18][jj];amp=[.8,1.15,1.2,1.7,1.45,1.6,1.25][jj]*tail;pb[n].rotation_quaternion=quat_world(n,[.55*amp*math.sin(ph-lag),amp*.7*math.cos(ph-lag),1.15*amp*math.sin(ph-lag)])
   if name in ('Attack','Hit'):
    g2=np.array([.55*amp*math.sin(ph-lag),amp*.7*math.cos(ph-lag),1.15*amp*math.sin(ph-lag)])
    if name=='Attack':g2+=np.array([1.1*wind-2.1*strike,0,2.2*wind-3.5*strike])
    else:g2+=np.array([3*imp-2.6*reb,3*imp,-2.5*imp+2*reb])
    pb[n].rotation_quaternion=quat_world(n,g2)
  tgt={s:cent[s][:2]+np.asarray(rt)[:2]+np.asarray(offset[s])[:2] for s,_ in sides};footctrl={s:np.asarray(offset[s],float).copy() for s,_ in sides}
  # Solve planted markers in actual evaluated object space (not with ankle centers or armature-only guesses).
  for it in range(5):
   bpy.context.view_layer.update();dg.update();mx=0.
   for sd,sg in sides:
    pp=points(feet[sd],dg);sample=pp[plant[sd]].mean(0);ec=np.r_[tgt[sd]-sample[:2],footwant[sd]-pp[:,2].min()];mx=max(mx,np.linalg.norm(ec));footctrl[sd]+=ec;trans('IK.Leg.'+sd,footctrl[sd])
   if mx<2.5e-6:break
  bpy.context.view_layer.update();row={'frame':fr,'target':{},'phase':sidephase}
  for sd,sg in sides:
   pp=points(feet[sd],dg);actual=pp[plant[sd]].mean(0);row['target'][sd]=[float(tgt[sd][0]),float(tgt[sd][1]),float(footwant[sd])];row[sd]=[float(actual[0]),float(actual[1]),float(pp[:,2].min())]
  track.append(row)
  for n in ['Root','Hips','Neck']+['IK.'+k+'.'+s for k in ['Arm','Leg'] for s in 'LR']:pb[n].keyframe_insert('location',frame=fr,group=n)
  for n in ['Hips','Spine','Chest','Neck','Head','Jaw']+[n for n in pb.keys() if n.startswith(('Ear.','Tail.','Eye.','Finger.','Toe.','IK.'))]:pb[n].keyframe_insert('rotation_quaternion',frame=fr,group=n)
  for s in 'LR':rig.keyframe_insert('["blink_'+s+'"]',frame=fr,group='表情')
 for fc in act.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
 goals[name]=track;knots[name]=len(track);ad.action=None;print('clip',name,len(track),'groundError',max(abs(r['target'][s][2]-r[s][2]) for r in track for s in 'LR'),flush=True)
for nm,val in skip.items():bpy.data.objects[nm].hide_viewport=val
reset();sc.frame_set(0);bpy.context.view_layer.update();sc.frame_end=max(spec.values());sc.render.fps=24
T=D/'technical';(T/'动作长度.json').write_text(json.dumps(spec,indent=2));(T/'实际足底目标.json').write_text(json.dumps(goals,indent=1));(T/'源动作半帧数.json').write_text(json.dumps(knots));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
