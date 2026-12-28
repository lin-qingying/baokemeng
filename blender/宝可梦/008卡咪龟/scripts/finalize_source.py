import bpy
from pathlib import Path
D=Path(__file__).resolve().parents[1]
for o in list(bpy.data.collections['模型 · Creature'].all_objects):
 if o.type!='MESH':continue
 bpy.context.view_layer.objects.active=o;t=o.modifiers.new('固定游戏三角 · 不破坏粗笼','TRIANGULATE');t.quad_method='FIXED';t.ngon_method='CLIP';bpy.ops.object.modifier_move_to_index(modifier=t.name,index=len(o.modifiers)-2)
bpy.context.view_layer.objects.active=bpy.data.objects['Creature.Rig'];bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
