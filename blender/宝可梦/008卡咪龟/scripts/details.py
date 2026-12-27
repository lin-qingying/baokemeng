"""Close-up renders and independent left/right pinna + single-blink response tests."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *;from motion import rot,loc
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];cam=s.camera;dg=bpy.context.evaluated_depsgraph_get()
def pts(o):
 ev=o.evaluated_get(dg);m=ev.to_mesh();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);ev.to_mesh_clear();return v.reshape(-1,3)
rigreset(r);s.frame_set(0);E={n:bpy.data.objects['Ear.Pinna.'+n] for n in 'LR'};ref={n:pts(o).copy() for n,o in E.items()};out={}
for n in 'LR':
 for part in ['Base','Mid','Tip']:
  rigreset(r);rot(r,'Ear.'+part+'.'+n,x=11.5);bpy.context.view_layer.update();v={sd:float(np.linalg.norm(pts(o)-ref[sd],axis=1).max()) for sd,o in E.items()};assert v[n]>.003 and v['L' if n=='R' else 'R']<1e-6;out['Ear.'+part+'.'+n]=v
(D/'reports'/'pinna_controls.json').write_text(json.dumps(out,indent=2))
def snap(n,az,el,c,scale):
 a,e=az*pi/180,el*pi/180;dr=V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)));cam.location=V(c)+2*dr;cam.rotation_euler=(-dr).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;s.render.resolution_x=s.render.resolution_y=336;s.cycles.samples=50;s.cycles.use_denoising=False;s.render.filepath=str(Path(os.environ.get('DEST',D/'.cache-render'))/('detail-'+n+'.png'));bpy.ops.render.render(write_still=True)
rigreset(r);s.frame_set(0);snap('neutral',21,5,(0,-.10,.650),.48)
r['blink_L']=1.;r.update_tag();bpy.context.view_layer.update();snap('wink',21,5,(0,-.10,.650),.48)
rigreset(r);r.animation_data.action=bpy.data.actions['Attack'];s.frame_set(17);snap('attack',20,3,(0,-.12,.620),.46)
rigreset(r);s.frame_set(0);snap('plume',95,5,(0,.408,.435),.70)
rigreset(r);s.frame_set(0);snap('palm',29,10,(.255,-.085,.465),.31)
rigreset(r);s.frame_set(0);snap('digits',13,17,(0,-.012,.122),.53)
