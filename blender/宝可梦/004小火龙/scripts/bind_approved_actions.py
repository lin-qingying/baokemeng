import bpy,json,os
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).resolve().parents[1]
names=json.loads((R/'technical'/'动作清单.json').read_text())
with bpy.data.libraries.load(str(R/'technical'/'审核动作.blend')) as (f,t):
 assert set(names)==set(f.actions);t.actions=list(names)
r=bpy.data.objects['Creature.Rig'];r.animation_data_create();r.animation_data.action=None;r['mouth_seal']=0.;r['ik_fk']=1.;r['blink_L']=0.;r['blink_R']=0.
for a in bpy.data.actions:a.use_fake_user=True
for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
bpy.context.scene.frame_set(0);r.update_tag();bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(os.getenv('MOTION_OUT',str(R/'models'/'model.blend')))),compress=True)
