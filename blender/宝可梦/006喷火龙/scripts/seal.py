"""Final integrity gate after independently exporting, reimporting, posing, rendering."""
import json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parents[1];R=P/'reports'
def get(n):return json.loads((R/n).read_text())
a=get('source.json');rt=get('roundtrip.json');cl=get('animation-clearance.json');skin=get('self-contact.json');surf=get('deform-roundtrip.json');pr=get('proportions.json');reg=get('silhouette-registration.json')
assert len(reg)==9 and len(cl['checks'])>=10 and sum(v['frames'] for v in cl['results'].values())==201
assert not any(v['crossings'] for v in cl['results'].values()) and not any(v['nonadjacent_triangle_contacts'] for v in skin.values())
assert min(min(rg[0] for rg in v['foot_z_range_m'].values()) for v in skin.values())>-.0001
assert not a['nonmanifold_edges'] and not a['zero_area_cage_faces'] and a['unbound_vertices']==0; assert len(a['ik_fk'])==6 and all(x['IK_motion_m']>.02 and x['FK_rotation_motion_m']>.015 and x['FK_ignores_target_m']<1e-4 for x in a['ik_fk'].values())
assert rt['roots']==['Creature.Rig'] and rt['joint_count']==41 and len(rt['materials'])==a['material_count'] and rt['hierarchy_exact'] and not rt['helper_leaks'] and not rt['forbidden_scene_objects'];assert rt['skin_weights_range'][0]>=1 and rt['skin_weights_range'][1]<=4 and rt['max_weight_sum_error']<1e-5
assert rt['bbox_discrepancy_m']<.0001 and abs(rt['rest_size_m'][2]-1.7)<.0001 and rt['gltf_snout_z']>rt['gltf_flame_z']
err=max(e for v in surf.values() for e in v['max_vertex_nearest_distance_m'].values());assert err<.003 and max(rt['animations_source_vs_import_head_error_m'].values())<.0001
for n in ['official-comparison.png','game-turntable.png','anatomy.webp','motion.webp','head-neck-review.webp']:assert (P/'renders'/n).is_file()
assert not any(p.name.endswith(('.blend1','.pyc')) for p in P.rglob('*'))
glb=P/'exports'/'charizard.glb';m={'dex':6,'species':'喷火龙','en':'Charizard','form':'ordinary','units':'m','height_official_m':1.7,'weight_official_kg':90.5,'forward_blender':'-Y','up_blender':'+Z','forward_gltf':'+Z','up_gltf':'+Y','root':'Creature.Rig','runtime':str(glb.relative_to(P)),'clips':list(cl['results']),'source_bones':a['bones'],'deform_bones':a['deform_bones'],'render_triangles':a['evaluated_triangles'],'size_xyz_m':rt['rest_size_m'],'glb_sha256':hashlib.sha256(glb.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256((P/'model.blend').read_bytes()).hexdigest(),'tested_animation_frames':201,'runtime_surface_roundtrip_max_m':err,'revision':'v2 head-neck proportions','anatomical_clearance_checks':len(cl['checks']),'automated_checks':'passed','scope':'asset only; no game integration','visual_basis':'Pokédex artwork, HOME, published Scarlet/Violet screenshot, third-party 3DS turntable captures, licensed figure photography; no source model imported'}
(P/'meta.json').write_text(json.dumps(m,ensure_ascii=False,indent=2));print(json.dumps(m,ensure_ascii=False,indent=2))
