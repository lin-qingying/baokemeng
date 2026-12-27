from geometry import *
from rig import *
SPECS={'Idle':49,'Walk':33,'Run':25,'Jump':33,'Attack':25,'Hit':21}
def reset(r):
 ad=r.animation_data_create();ad.action=None
 for p in r.pose.bones:p.location=(0,0,0);p.rotation_euler=(0,0,0);p.scale=(1,1,1)
 for s in 'LR':r['blink_'+s]=0
 r['ik_fk']=1.;r.update_tag();bpy.context.view_layer.update()
def add_actions(r):
 sc=bpy.context.scene
 for name,end in SPECS.items():
  reset(r);a=bpy.data.actions.new(name);a.use_fake_user=True;r.animation_data.action=a
  for fr in range(1,end+1,2):
   t=(fr-1)/(end-1);wave=math.sin(2*pi*t);lap=math.sin(pi*t)**2;ph=2*pi*t
   sc.frame_set(fr)
   def rot(b,rx=0,ry=0,rz=0):
    p=r.pose.bones[b];p.rotation_euler=tuple(math.radians(z) for z in (rx,ry,rz));p.keyframe_insert('rotation_euler',frame=fr,group=b)
   def shift(b,x,y,z):
    p=r.pose.bones[b];p.location=p.bone.matrix_local.to_3x3().inverted()@V((x,y,z));p.keyframe_insert('location',frame=fr,group=b)
   for sd in 'LR':
    val=max(0,1-abs(t-.70)/.055) if name=='Idle' else .72*lap if name=='Hit' else 0
    r['blink_'+sd]=val;r.keyframe_insert(data_path='["blink_'+sd+'"]',frame=fr,group='Face')
   swing=2.8*wave if name=='Idle' else 5.8*wave if name in ('Walk','Run') else 13*lap if name in ('Hit','Attack') else 8*wave
   rot('Bud.Crown',swing*.43,0,swing*.10);rot('Bud.Base',swing*.23)
   for lf in LEAVES:
    sign=1 if 'L' in lf[0] else -1;rot('Leaf.Base.'+lf[0],swing*(.74 if 'Front' in lf[0] else -.84),sign*swing*.12);rot('Leaf.Tip.'+lf[0],-swing*.65)
   for sd,sign in [('L',1),('R',-1)]:rot('Ear.Base.'+sd,swing*.7,sign*swing*.26)
   if name=='Idle':shift('Hips',0,0,.005*wave);rot('Head',1.2*wave,.4*wave,1.*wave);rot('Jaw',.6*lap)
   elif name in ('Walk','Run'):
    run=name=='Run';
    if run:shift('Root',0,0,.040*(1-cos(2*ph))*.5)
    bob=(.018 if run else .009)*(-math.cos(ph*2));shift('Hips',.008*wave if not run else 0,0,bob);rot('Spine',(3.5 if run else 1)*wave,0,1.6*wave);rot('Head',1.6*math.cos(ph*2),0,-1.7*wave)
    for li in ['Fore','Hind']:
     for sd in 'LR':
      phase=ph+(pi if ((sd=='R')^(li=='Hind')) else 0) if not run else ph+(pi*.84 if li=='Hind' else 0)+(.58 if sd=='L' else 0)
      shift('IK.'+li+'.'+sd,0,-(.079 if run else .048)*cos(phase),(.052 if run else .033)*max(0,sin(phase)))
   elif name=='Jump':
    h=.165*sin(pi*t)**3;squat=.044*math.sin(2*pi*t)**2;shift('Root',0,0,h);shift('Hips',0,0,-squat);rot('Head',-6*wave);rot('Spine',4*wave)
    for li in ['Fore','Hind']:
     for sd in 'LR':shift('IK.'+li+'.'+sd,0,(-.047 if li=='Fore' else .061)*lap,.044*lap)
   elif name=='Attack':
    lunge=math.sin(pi*t)**3;shift('Hips',0,-.034*lunge,-.025*lunge);rot('Chest',-7*lunge);rot('Head',-9*lunge,0,4*wave);rot('Jaw',20*lunge)
    for sd in 'LR':shift('IK.Fore.'+sd,0,-.025*lunge,0)
   else:shift('Hips',.018*lap,.028*lap,-.039*lap);rot('Head',9*lap,9*lap,7*lap);rot('Chest',4*lap,0,4*lap);rot('Jaw',4*lap)
   # expose editable channels for sources; reset fields outside a clip before changing clips
  for fc in a.fcurves:
   gain=1
   if any(q in fc.data_path for q in ['"Hips"','"Chest"','"Spine"','"IK.']):
    if name=='Run':gain=.66*((.68 if fc.array_index==1 else .095) if '"IK.' in fc.data_path else .12)
    else:gain={'Walk':.50,'Jump':.36,'Attack':.68,'Hit':.46}.get(name,1)
   for k in fc.keyframe_points:k.co[1]*=gain;k.interpolation='LINEAR'
   fc.update()
 reset(r);sc.frame_set(0);sc.frame_start=1;sc.frame_end=49
