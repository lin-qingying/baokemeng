import bpy,sys,os,math
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P));from geometry import *;from motion import reset,SPECS
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];cam=s.camera
s.cycles.use_denoising=False;s.render.use_persistent_data=True
if os.getenv('PREVIEW'):s.cycles.samples=18
def render(n,angle,elev=0,target=(0,-.02,.5),scale=1.53,dim=640):
 s.cycles.samples=(18 if os.getenv('PREVIEW') else 42 if n in ('home-match','three-quarter','front','face-detail','official-game-face') else 30);ang=math.radians(angle);el=math.radians(elev);offset=V((sin(ang)*cos(el),-cos(ang)*cos(el),sin(el)));cam.location=V(target)+offset*3;cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 if n!='face-detail':
  # Centre exact evaluated silhouette in each orthographic plate without x/y distortion.
  dg=bpy.context.evaluated_depsgraph_get();dg.update();mi=[1e8,1e8];ma=[-1e8,-1e8];rot=cam.rotation_euler.to_matrix();right=rot@V((1,0,0));up=rot@V((0,1,0))
  for o in bpy.data.objects:
   if o.type!='MESH' or o.parent!=r:continue
   ev=o.evaluated_get(dg);me=ev.to_mesh();arr=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',arr);arr=arr.reshape(-1,3)
   for j,axis in enumerate([right,up]):
    aa=arr@np.array(axis,dtype=np.float32);mi[j]=min(mi[j],aa.min());ma[j]=max(ma[j],aa.max())
   ev.to_mesh_clear()
  cam.location+=right*((ma[0]+mi[0])/2-V(target).dot(right))+up*((ma[1]+mi[1])/2-V(target).dot(up));cam.data.ortho_scale=max(scale,max(ma[j]-mi[j] for j in (0,1))*1.13)
 s.render.resolution_x=s.render.resolution_y=dim;s.render.filepath=str(Path(os.getenv('RENDER_DEST',D/'renders'))/(n+'.png'));bpy.ops.render.render(write_still=True)
reset(r);s.frame_set(0)
if os.getenv('PREVIEW'):
 render('draft',-43,10,dim=480)
else:
 for n,ang,elev in [('figure-side',80,7),('figure-back',177,7),('go-match',24,17)]:
  render(n,ang,elev)
 reset(r);r.animation_data.action=bpy.data.actions['Attack'];s.frame_set(13);render('official-game-face',24,16,(0,-.30,.52),1.12)
 reset(r);s.frame_set(0)
 for n,f in [('Idle',34),('Walk',9),('Run',7),('Jump',17),('Attack',13),('Hit',11)]:
  reset(r);r.animation_data.action=bpy.data.actions[n];s.frame_set(f);render('motion-'+n,-40,8,(0,-.03,.53),1.65,480)

# Side close-ups specifically check the newly filled cheek/neck during the
# most relevant opening and recoil frames. Not duplicate whole-character plates.
if not os.getenv('PREVIEW'):
 for n,fr in [('Attack',13),('Hit',11)]:
  reset(r);r.animation_data.action=bpy.data.actions[n];s.frame_set(fr)
  render('neck-'+n,90,0,(0,-.20,.44),.95,520)
