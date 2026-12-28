import bpy,json,math,os,numpy as np
from mathutils import Matrix,Vector
from pathlib import Path
D=Path(__file__).resolve().parent.parent;s=bpy.context.scene;cam=s.camera
data=json.loads((D/'reports'/'HOME相机刚体拟合.json').read_text());a,b,g,sc,ox,oy=data['params_yaw_pitch_roll_pixel_scale_xy_origin'];a,b,g=np.radians([a,b,g])
right=np.array([np.cos(a),np.sin(a),0]);to=np.array([np.cos(b)*np.sin(a),-np.cos(b)*np.cos(a),np.sin(b)]);up=np.cross(to,right);X=right*np.cos(g)+up*np.sin(g);Y=-right*np.sin(g)+up*np.cos(g)
w,h=391,443;center=X*((w/2-ox)/sc)+Y*((oy-h/2)/sc)
cam.matrix_world=Matrix([[X[0],Y[0],to[0],0],[X[1],Y[1],to[1],0],[X[2],Y[2],to[2],0],[0,0,0,1]]);cam.location=Vector(center+to*2.5)
cam.data.type='ORTHO';cam.data.ortho_scale=h/sc
s.render.resolution_x=w*2;s.render.resolution_y=h*2;s.render.resolution_percentage=int(os.environ.get('PCT','100'))
s.cycles.use_denoising=False;s.cycles.max_bounces=4;s.cycles.samples=int(os.environ.get('SAM','40'));s.render.filepath=str(Path(os.environ.get('VIEW_OUT',str(D/'renders')))/'008-卡咪龟-HOME地标机位真实裸渲.png');bpy.ops.render.render(write_still=True)
