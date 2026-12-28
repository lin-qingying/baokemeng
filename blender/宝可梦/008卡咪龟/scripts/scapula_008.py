import bpy,sys,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from rig_common import *
for sd in 'LR':
 ob=next(o for o in bpy.context.scene.objects if o.name.startswith('Arm.'+sd+' '));g=ob.vertex_groups;pp=points(ob)
 if ob.get('scapular_v4'):continue
 for v,p in zip(ob.data.vertices,pp):
  x,y,z=p;inc=.71*float(smooth01((z-.482)/.049)*smooth01((.265-abs(x))/.066)*smooth01((.035-y)/.060))
  if inc<1e-8:continue
  old={g[e.group].name:e.weight for e in v.groups};w,dd=trim(mix(old,'Chest',inc))
  for n in old:
   if n not in w:g[n].remove([v.index])
  for n,wt in w.items():g[n].add([v.index],wt,'REPLACE')
 ob['scapular_v4']=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
