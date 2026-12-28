"""Finish the editable source: all seven actions are explicitly discoverable but muted in rest; human opening view;
pack textures with relocatable paths. Does not apply modifiers or change geometry."""
import bpy,sys,json,numpy as np
from mathutils import Vector,Matrix
from pathlib import Path
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from rig_common import *
sc=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];clips=json.loads((D/'technical'/'动作长度.json').read_text());ad=r.animation_data_create();ad.action=None
for k,end in clips.items():
 if not any(t.name==k for t in ad.nla_tracks):
  t=ad.nla_tracks.new();t.name=k;st=t.strips.new(k,1,bpy.data.actions[k]);st.extrapolation='NOTHING'
for t in ad.nla_tracks:t.mute=True
erase_pose(r,sc);r['blink_L']=r['blink_R']=0.;r['ik_fk']=1.;bpy.context.view_layer.update()
for im in bpy.data.images:
 if not im.packed_file:continue
 bn=Path(im.filepath).name;path=D/'textures'/bn;assert path.exists(),bn
 # Repack explicit bytes from this project, not an inaccessible historical sculpt folder.
 im.unpack(method='REMOVE');im.filepath=str(path);im.reload();im.pack();assert im.packed_file
 im.filepath='//textures/'+bn
 for pf in im.packed_files:
  if not pf.is_property_readonly('filepath'):pf.filepath='//textures/'+bn
for area in [a for s in bpy.data.screens for a in s.areas if a.type=='VIEW_3D']:
 sp=area.spaces.active
 if sp.region_3d:
  sp.region_3d.view_rotation=Vector((-.52,1,-.17)).to_track_quat('-Z','Y');sp.region_3d.view_distance=1.94;sp.region_3d.view_location=Vector((.01,.045,.49));sp.region_3d.view_perspective='ORTHO'
 sp.shading.type='MATERIAL';sp.overlay.show_overlays=False;sp.clip_start=.005;sp.clip_end=100
r['动作说明']='七支打包动作存于 Action Editor 与各自的静音 NLA；标准中立帧0。开启覆盖层及姿态模式可操作控制器。'
r['缩放说明']='普通形态单一标准，1 BU = 1 m；个体大小由运行时决定。'
for o in bpy.context.selected_objects:o.select_set(False)
r.select_set(True);bpy.context.view_layer.objects.active=r;sc.frame_start=0;sc.frame_end=max(clips.values());sc.render.fps=24;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
