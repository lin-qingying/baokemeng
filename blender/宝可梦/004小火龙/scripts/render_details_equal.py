import bpy,os
from mathutils import Vector as V
from pathlib import Path
s=bpy.context.scene;cam=s.camera;r=bpy.data.objects['Creature.Rig'];s.frame_set(0);r.animation_data.action=None
s.cycles.samples=32;s.render.resolution_x=s.render.resolution_y=460;s.render.film_transparent=True
p=Path(os.environ['DEST']);p.mkdir(exist_ok=True,parents=True)
for name,target,direction,size in [('facefront',V((0,-.16,.474)),V((0,-2,.05)),.31),('facequarter',V((0,-.18,.47)),V((.85,-1.6,.20)),.32),('handfront',V((.18,-.11,.20)),V((0,-2,.04)),.182),('handquarter',V((.18,-.11,.20)),V((.8,-1.6,.25)),.20),('footfront',V((.10,-.05,.049)),V((0,-2,.16)),.17),('footquarter',V((.10,-.04,.049)),V((.9,-1.65,.6)),.20),('flame',V((.008,.43,.425)),V((1.3,-.35,.20)),.25)]:
 cam.location=target+direction;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=size;s.render.filepath=str(p/(name+'.png'));bpy.ops.render.render(write_still=True)
