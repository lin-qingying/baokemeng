"""Calibrate two candidate rear-view camera angles against the archived low-resolution XY frame."""
import bpy,math
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));s=bpy.context.scene;c=s.camera;s.render.resolution_x=s.render.resolution_y=480;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.samples=28;c.data.ortho_scale=1.02
for az,e in [(-160,7),(-151,3)]:
 a=math.radians(az);e=math.radians(e);t=Vector((0,0,.345));c.location=t+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*2.7;c.rotation_euler=(t-c.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(D/'renders'/f'rear_e{abs(az)}.png');bpy.ops.render.render(write_still=True)
