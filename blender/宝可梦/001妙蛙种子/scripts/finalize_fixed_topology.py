"""Cold-open the finalized source, attach solved fixed triangulation, save source,
and regenerate a clean 27-bone GLB from exactly the same modifier/animation stack."""
import bpy,json,sys
from pathlib import Path
from math import *
from mathutils import Vector as V,Matrix
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from fixed_triangulation import create_fixed_modifier
bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];ad=rig.data;parts=[o for o in sc.objects if o.type=='MESH' and o.parent==rig];body=next(o for o in parts if o.name.startswith('Body |'))
dur={'Idle':33,'Walk':25,'Run':17,'Jump':25,'Attack':25,'Hit':17};acts={n:bpy.data.actions[n] for n in dur};blinkvals={}
for n,a in acts.items():
 fc=a.fcurves.find('["blink_L"]');blinkvals[n]={int(k.co[0]):float(k.co[1]) for k in fc.keyframe_points}
def reset_pose():
 rig.animation_data.action=None
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 rig['blink_L']=rig['blink_R']=0.;rig.update_tag()
def neutral():
 reset_pose();sc.frame_set(1);bpy.context.view_layer.update()
def setaction(name):
 if name is None:reset_pose()
 else:rig.animation_data.action=acts[name]
 bpy.context.view_layer.update()
neutral()
solution=json.loads((D/'reports'/'fixed_triangulation.json').read_text())
q=create_fixed_modifier(body,solution);solution['source_modifier_check']=q;(D/'reports'/'fixed_triangulation.json').write_text(json.dumps(solution,indent=2));print(q,flush=True)
info=json.loads((D/'reports'/'source.json').read_text());next(x for x in info['mesh'] if x['name']==body.name)['modifiers']=[m.type for m in body.modifiers]
bones={n:(ad.bones[n].head_local,ad.bones[n].tail_local,b['parent'],{'deform':0,'control':1,'mechanism':2}[b['class']],None) for n,b in info['source_bones'].items()}
neutral();bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
def collection(name):
 c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
finish=(D/'scripts'/'finish.py').read_text();exec(compile(finish[finish.index('# Views, game/physical-reference'):],'runtime_export','exec'))
