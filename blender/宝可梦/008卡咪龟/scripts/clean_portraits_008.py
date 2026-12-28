"""Three extra uncluttered neutral renders. Same geometry and cameras as the RAW proof; higher ray count without a post filter.
Never use this beauty image instead of the separately archived raw geometry/color and clay proof."""
import bpy
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parents[1];s=bpy.context.scene;cam=s.camera;s.frame_set(0);s.cycles.samples=160;s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.015;s.cycles.max_bounces=5;s.render.resolution_percentage=100;s.render.use_persistent_data=True
for name,v,c,sp,n in [('中立斜前',(.45,-1,.195),(.022,.045,.49),1.12,768),('颜面耳鳍',(.48,-1,.13),(.012,-.060,.743),.615,640),('侧后壳尾',(1,.34,.12),(.06,.223,.464),.745,640)]:
 cam.location=Vector(c)+Vector(v).normalized()*2.7;cam.rotation_euler=(Vector(c)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=sp;s.render.resolution_x=s.render.resolution_y=n;s.render.filepath=str(D/'renders'/('008-卡咪龟-清晰成品'+name+'.png'));bpy.ops.render.render(write_still=True)
