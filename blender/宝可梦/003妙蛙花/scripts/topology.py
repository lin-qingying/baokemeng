"""Check the actual evaluated production surfaces, including the two solidified eye lenses."""
from pathlib import Path
import bpy,bmesh,json,hashlib
D=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));dg=bpy.context.evaluated_depsgraph_get();r=bpy.data.objects['Creature.Rig'];rows={}
for o in r.children:
 if o.type!='MESH':continue
 ev=o.evaluated_get(dg);me=ev.to_mesh();bm=bmesh.new();bm.from_mesh(me);areas=[f.calc_area() for f in bm.faces];rows[o.name]={'vertices':len(bm.verts),'faces':len(bm.faces),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'zero_area_faces_le_1e-14_m2':sum(a<=1e-14 for a in areas),'smallest_area_m2':min(areas),'signed_volume_m3':bm.calc_volume(signed=True)};bm.free();ev.to_mesh_clear()
rep={'source_blend_sha256':hashlib.sha256((D/'model.blend').read_bytes()).hexdigest(),'evaluated_meshes':rows,'passed':all(not x['nonmanifold_edges'] and not x['zero_area_faces_le_1e-14_m2'] and x['signed_volume_m3']>0 for x in rows.values())};(D/'reports'/'evaluated_topology.json').write_text(json.dumps(rep,indent=2,ensure_ascii=False));print('TOPOLOGY',rep['passed'],[(k,v) for k,v in rows.items() if v['nonmanifold_edges']or v['zero_area_faces_le_1e-14_m2'] or v['signed_volume_m3']<=0]);assert rep['passed']
