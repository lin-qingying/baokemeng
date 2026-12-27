"""Prove exact fixed triangle connectivity of actual cold-open source vs GLB import.
Logical vertices are matched by actual neutral position only to account for GLB UV/normal splits.
"""
import bpy,json
from pathlib import Path
from mathutils.kdtree import KDTree
from mathutils import Matrix
D=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];ob=next(o for o in sc.objects if o.name.startswith('Body |'))
def mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();P=[e.matrix_world@v.co for v in m.vertices];T=[tuple(f.vertices) for f in m.loop_triangles];e.to_mesh_clear();return P,T
def orient(t):
 k=t.index(min(t));return t[k:]+t[:k]
a,t=mesh(ob);kd=KDTree(len(a))
for i,p in enumerate(a):kd.insert(p,i)
kd.balance();expected={tuple(sorted(q)) for q in t};wexp={orient(q) for q in t}
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'bulbasaur_deform.glb'),disable_bone_shape=True);sc=bpy.context.scene;r=next(o for o in sc.objects if o.type=='ARMATURE')
for tr in r.animation_data.nla_tracks:tr.mute=True
r.animation_data.action=None
for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.context.view_layer.update();ob=next(o for o in sc.objects if o.type=='MESH' and 'Body | watertight' in o.name)
b,u=mesh(ob);mapping=[kd.find(p) for p in b];ids=[x[1] for x in mapping]
actual={tuple(sorted(ids[i] for i in q)) for q in u};wact={orient(tuple(ids[i] for i in q)) for q in u}
out={'source_logical_vertices':len(a),'glb_raw_vertices':len(b),'glb_logical_matched_vertices':len(set(ids)),'max_match_m':max(x[2] for x in mapping),'source_triangles':len(expected),'glb_triangles':len(actual),'triangles_missing':len(expected-actual),'triangles_extra':len(actual-expected),'orientation_missing':len(wexp-wact),'orientation_extra':len(wact-wexp)}
out['pass']=out['source_logical_vertices']==out['glb_logical_matched_vertices'] and out['max_match_m']<1e-5 and not any(out[k] for k in ('triangles_missing','triangles_extra','orientation_missing','orientation_extra'))
(D/'reports'/'topology_roundtrip.json').write_text(json.dumps(out,indent=2));print(out,flush=True);assert out['pass'],out
