"""Diagnostic closeups of the actual isolated plume. Regular full-character renders retain all geometry."""
import bpy,numpy as np,os
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parent.parent;out=Path(os.environ.get('VIEW_OUT',str(D/'renders')));out.mkdir(exist_ok=True);sc=bpy.context.scene;cam=sc.camera
m=bpy.data.collections['模型 · Creature'];body=next(o for o in m.all_objects if o.name.startswith('Tail'));dg=bpy.context.evaluated_depsgraph_get();ev=body.evaluated_get(dg);p=np.empty(len(ev.data.vertices)*3,'f');ev.data.vertices.foreach_get('co',p);p=p.reshape(-1,3)
for o in list(m.all_objects):
 if o and o.type=='MESH' and o!=body:o.hide_render=True
sc.cycles.use_denoising=False;sc.cycles.samples=int(os.getenv('SAM','36'));sc.cycles.max_bounces=4;sc.render.resolution_x=sc.render.resolution_y=480;sc.render.resolution_percentage=int(os.getenv('PCT','100'));sc.render.use_persistent_data=True
for kind in ['裸彩','灰模']:
 if kind=='灰模':
  mm=bpy.data.materials.new('曲面核验灰');mm.use_nodes=True;bs=mm.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.46,.46,.46,1);bs.inputs['Roughness'].default_value=.76;body.data.materials[0]=mm
 for name,dir in [('前斜',(.39,-1,.10)),('正侧',(1,0,.04)),('侧后',(1,.45,.12)),('正后',(0,1,.07))]:
  to=np.array(dir,float);to/=np.linalg.norm(to);right=np.cross([0.,0.,1.],to);right/=np.linalg.norm(right);up=np.cross(to,right);x=p@right;y=p@up;center=right*(x.min()+x.max())*.5+up*(y.min()+y.max())*.5
  cam.location=Vector(center+to*2.4);cam.rotation_euler=(Vector(center)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=max(np.ptp(x),np.ptp(y))*1.10
  sc.render.filepath=str(out/f'008-卡咪龟-单独云尾{kind}{name}.png');bpy.ops.render.render(write_still=True)
