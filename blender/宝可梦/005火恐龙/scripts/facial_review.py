from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from motion import rot
P=D/'scripts'/'render.py';exec(compile(P.read_text().split("if os.getenv('DRAFT')")[0],str(P),'exec'));s.cycles.samples=44
def head(n,ang):
 off=V((sin(math.radians(ang))*cos(.06),-cos(math.radians(ang))*cos(.06),sin(.06)))
 cam.location=r.pose.bones['Head'].head+V((0,-.020,.124))+2*off;cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.478
 s.render.resolution_x=s.render.resolution_y=385;s.render.filepath=str(Path(os.environ.get('DEST',D/'.render-cache'))/(n+'.png'));bpy.ops.render.render(write_still=True)
r['blink_L']=1.;r.update_tag();bpy.context.view_layer.update();head('wink',4)
rigreset(r);r.animation_data.action=bpy.data.actions['Attack'];s.frame_set(18);head('strike-face',52)
