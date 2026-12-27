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
 if lock:cam.location=off*2+V((0,.14,.35));cam.data.ortho_scale=.83
 Path(os.getenv('DEST',D/'.cache-render')).mkdir(exist_ok=True,parents=True);s.render.resolution_x=s.render.resolution_y=dim;s.render.filepath=str(Path(os.getenv('DEST',D/'.cache-render'))/(n+'.png'));bpy.ops.render.render(write_still=True)
rigreset(r);s.frame_set(0);s.render.use_persistent_data=True;s.cycles.use_denoising=False
if os.getenv('DRAFT'):
 s.cycles.samples=22;render('draft',31,6,440);render('draft-front',0,0,380);render('draft-side',90,0,380)
else:
 s.cycles.samples=48
 render('three-quarter',45,4,500)
 # Comparison-only pose: HOME's splayed open arms, slightly opened jaw. Not a new model/shape.
 from motion import loc,rot
 # Sculpt photographs and Let's Go show lower arms. Match only pose, not geometry.
 for side,sign in [('L',1),('R',-1)]:loc(r,'IK.Arm.'+side,(-sign*.031,-.001,-.042))
 bpy.context.view_layer.update()
 if os.getenv('AUXILIARY'):
  for n,a,e in [('figure-quarter',51,6),('figure-side',86,4),('figure-back',180,5),('letsgo-match',-55,6)]:render(n,a,e,500)
 rigreset(r)
 for side,sign in [('L',1),('R',-1)]:loc(r,'IK.Arm.'+side,(sign*.035,.028,.090))
 rot(r,'Jaw',5,0,0);rot(r,'Tail.02',-3.0,0,0);rot(r,'Tail.04',-2.0,0,0);bpy.context.view_layer.update();render('home-match',29,8,500);render('art-match',30,4,500);rigreset(r)
 # Close facial inspection plate, orthographic framing of the actual production head.
 cam.location=V((.84,-1.9,.55));tar=V((0,-.183,.46));cam.rotation_euler=(tar-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.325
 s.render.resolution_x=s.render.resolution_y=410;s.render.filepath=str(Path(os.getenv('DEST',D/'.cache-render'))/'face-detail.png');bpy.ops.render.render(write_still=True)
 # Close frames of actual rebuilt hand/forearm and sculpted flame.
 for name,target,direction,size in [('hand-detail',V((.183,-.126,.197)),V((.65,-1.7,.48)),.19),('flame-detail',V((.008,.43,.425)),V((1.3,-.35,.20)),.25),('foot-detail',V((.08,-.04,.049)),V((.9,-1.65,.60)),.20)]:
  cam.location=target+direction;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=size;s.render.resolution_x=s.render.resolution_y=400;s.render.filepath=str(Path(os.getenv('DEST',D/'.cache-render'))/(name+'.png'));bpy.ops.render.render(write_still=True)
 s.cycles.samples=40
 for n,fr in {'Idle':[12,31],'Walk':[9,25],'Run':[7,18],'Jump':[7,18],'Attack':[8,17],'Hit':[10,19]}.items():
  rigreset(r);r.animation_data.action=bpy.data.actions[n]
  for f in fr:s.frame_set(f);render(n+'-'+str(f),34,7,320,True)
