import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];cam=s.camera;dg=bpy.context.evaluated_depsgraph_get()
def render(n,ang,el,dim=420,lock=False):
 off=V((sin(math.radians(ang))*cos(math.radians(el)),-cos(math.radians(ang))*cos(math.radians(el)),sin(math.radians(el))));cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler();rot=cam.rotation_euler.to_matrix();right=rot@V((1,0,0));up=rot@V((0,1,0));dg.update()
 points=[]
 for ob in s.objects:
  if ob.type=='MESH' and ob.parent==r:
   ev=ob.evaluated_get(dg);me=ev.to_mesh();x=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',x);ev.to_mesh_clear();points.append(x.reshape(-1,3))
 a=np.vstack(points);h=a@np.asarray(right,dtype='f');v=a@np.asarray(up,dtype='f');cam.location=off*2+right*(h.max()+h.min())*.5+up*(v.max()+v.min())*.5;cam.data.ortho_scale=max(np.ptp(h),np.ptp(v))*1.13
 if lock:cam.location=off*2+V((0,.038,.27));cam.data.ortho_scale=.63
 Path(os.getenv('DEST',D/'.cache-render')).mkdir(exist_ok=True,parents=True);s.render.resolution_x=s.render.resolution_y=dim;s.render.filepath=str(Path(os.getenv('DEST',D/'.cache-render'))/(n+'.png'));bpy.ops.render.render(write_still=True)
rigreset(r);s.frame_set(0);s.render.use_persistent_data=True;s.cycles.use_denoising=False
if os.getenv('DRAFT'):
 s.cycles.samples=22;render('draft',31,6,440);render('draft-front',0,0,380);render('draft-side',90,0,380)
else:
 s.cycles.samples=96
 if not os.getenv('MATCH_ONLY'):
  for n,a,e in [('front',0,0),('side',90,0),('back',180,0),('three-quarter',45,0)]:render(n,a,e,500)
 s.cycles.samples=68
 for n,a,e in [('home',45,5),('art',45,4),('bandai-side',-76,12)]:render(n,a,e,500)
 from motion import loc,rot
 # Matched pose for the 3DS game: arm spread and shortened stance. Geometry is unchanged.
 def game_pose():
  rigreset(r);loc(r,'Hips',(0,0,-.011))
  for sd,sg in [('L',1),('R',-1)]:
   loc(r,'IK.Arm.'+sd,(sg*.027,.040,.009));rot(r,'IK.Arm.'+sd,z=sg*52)
  bpy.context.view_layer.update()
 game_pose()
 for n,a,e in [('pro-front',8,2),('pro-side',68,1),('pro-back',181,25),('pro-quarter',-43,1),('figure-back',178,9)]:render(n,a,e,500)
 rigreset(r)
 if os.getenv('MATCH_ONLY'):raise SystemExit(0)
 s.cycles.samples=40
 for n,fr in {'Idle':[12,31],'Walk':[9,25],'Run':[7,18],'Jump':[7,18],'Attack':[8,17],'Hit':[10,19]}.items():
  rigreset(r);r.animation_data.action=bpy.data.actions[n]
  for f in fr:s.frame_set(f);render(n+'-'+str(f),36,5,300,True)
