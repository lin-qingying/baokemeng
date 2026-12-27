"""Compare complete evaluated mesh positions (not merely bboxes) of fresh import against source."""
import bpy, json,struct,math,sys,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
D=Path(__file__).resolve().parents[1];S=json.loads((D/'reports'/'source.json').read_text());P=D/'exports'/'venusaur_deform.glb'
raw=P.read_bytes();L=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+L]);joints=g['skins'][0]['joints'];jn={g['nodes'][i]['name'] for i in joints};assert jn==set(S['deform_hierarchy'])
assert not g.get('cameras') and not g.get('lights');assert all(n.get('mesh') is not None or n['name'] in jn|{'Creature.Rig'} for n in g['nodes'])
assert len(g['images'])==4 and all('bufferView' in i and 'uri' not in i for i in g['images'])
assert {m['name'] for m in g['materials']}==set(S['runtime_material_names'])
name_mesh={n['name']:g['meshes'][n['mesh']] for n in g['nodes'] if 'mesh' in n}
def rawbounds(n):
 ac=[g['accessors'][p['attributes']['POSITION']] for p in name_mesh[n]['primitives']];return np.min([a['min'] for a in ac],axis=0),np.max([a['max'] for a in ac],axis=0)
nose=rawbounds('Nostril.L');rump=rawbounds('Skin relief.Rump.1.0');top=rawbounds('Bloom · golden staminal cup');foot=rawbounds('Claw.Fore.L.1')
assert nose[0][2]>rump[1][2]+1 and top[0][1]>foot[1][1]+1.5
counts={'triangles':sum(g['accessors'][p['indices']]['count']//3 for m in name_mesh.values() for p in m['primitives']),'runtime_vertices_including_UV_splits':sum(g['accessors'][p['attributes']['POSITION']]['count'] for m in name_mesh.values() for p in m['primitives'])}
def collect():
 dg=bpy.context.evaluated_depsgraph_get();o={}
 for name in name_mesh:
  ob=bpy.data.objects[name];ev=ob.evaluated_get(dg);me=ev.to_mesh();a=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',a);m=np.array(ev.matrix_world);o[name]=(a.reshape(-1,3)@m[:3,:3].T+m[:3,3]).astype('float32');ev.to_mesh_clear()
 return o
def pose_clear(r):
 r.animation_data.action=None
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
def setup_source():
 bpy.ops.wm.open_mainfile(filepath=str(D/'model.blend'));r=bpy.data.objects['Creature.Rig'];pose_clear(r);return r
jobs=list(S['animation_witness'])
srcRig=setup_source();src=collect();samples={};tracks={}
for n in jobs:
 a=bpy.data.actions[n];end=int(a.frame_range[1]);frames=sorted(set([1,round(end*.25),round(end*.5),round(end*.75),end,S['animation_witness'][n]['frame']]));tracks[n]=frames;srcRig.animation_data.action=a
 for frame in frames:
  bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();samples[(n,frame)]=collect()
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(P));sc=bpy.context.scene;r=next(o for o in sc.objects if o.type=='ARMATURE')
for t in r.animation_data.nla_tracks:t.mute=True
pose_clear(r);new=collect()
hi={b.name:b.parent.name if b.parent else None for b in r.data.bones};assert hi==S['deform_hierarchy']
weights=0;nbad=0;maxin=0
for n in name_mesh:
 ob=bpy.data.objects[n];assert any(m.type=='ARMATURE' and m.object==r for m in ob.modifiers)
 for v in ob.data.vertices:
  vg=[(ob.vertex_groups[gr.group].name,gr.weight) for gr in v.groups if gr.weight>1e-6];maxin=max(maxin,len(vg));nbad+=int(not vg or any(b not in jn for b,_ in vg) or abs(sum(w for b,w in vg)-1)>.0002);weights+=1
assert nbad==0 and maxin<=4
# glTF vertices can split at UV seams. Match in model coordinates, on each original object independently.
mapping={}
for n,ar in src.items():
 kd=KDTree(len(ar))
 for k,v in enumerate(ar):kd.insert(v,k)
 kd.balance();mapping[n]=np.array([kd.find(v)[1] for v in new[n]])
def errors(old,cur):
 row={}
 for n in cur:
  err=np.linalg.norm(cur[n]-old[n][mapping[n]],axis=1);row[n]=float(np.max(err))
 key=max(row,key=row.get);return {'max_m':row[key],'mesh':key}
baseerr=errors(src,new);pts=np.concatenate(list(new.values()));mins=pts.min(axis=0);maxs=pts.max(axis=0);err={}
for n,fs in tracks.items():
 act=bpy.data.actions[n+'_Creature.Rig'];r.animation_data.action=act;rows=[]
 for f in fs:
  sc.frame_set(f);bpy.context.view_layer.update();cur=collect();e=errors(samples[(n,f)],cur);e['frame']=f
  e['max_visual_displacement_from_rest_m']=float(max(np.max(np.linalg.norm(cur[k]-new[k],axis=1)) for k in cur));rows.append(e)
 err[n]=rows
mxerr=max(e['max_m'] for rows in err.values() for e in rows)
rep={'source_blend_sha256':hashlib.sha256((D/'model.blend').read_bytes()).hexdigest(),'glb_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'checker_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),**counts,'runtime_bones':len(jn),'runtime_meshes':len(name_mesh),'packed_images':[i['name'] for i in g['images']],'materials':[m['name'] for m in g['materials']],'animations':jobs,'rest_extent_blender_m':[mins.tolist(),maxs.tolist()],'total_height_m':float(maxs[2]-mins[2]),'floor_z_m':float(mins[2]),'raw_gltf_axis_measurement':{'nostril_min_Z':nose[0][2],'rump_max_Z':rump[1][2],'crown_min_Y':top[0][1],'claw_max_Y':foot[1][1]},'imported_skin_vertices_checked':weights,'weight_error_count':nbad,'max_influences':maxin,'rest_distance':baseerr,'pose_distance_per_frame':err,'worst_pose_distance_m':mxerr,'tolerance_m':.0002,'root_identity':bool(np.allclose(np.array(r.matrix_world),np.eye(4),atol=1e-6)),'deform_hierarchy_equal':True,'unrelated_objects':0}
rep['passed']=bool(abs(rep['total_height_m']-2)<1e-5 and abs(mins[2])<1e-5 and mxerr<.0002 and baseerr['max_m']<.0002 and rep['root_identity'] and all(max(e['max_visual_displacement_from_rest_m'] for e in err[n])>.025 for n in jobs))
(D/'reports'/'roundtrip.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2))
print('RESULT',rep['passed'],baseerr,'worst',mxerr);assert rep['passed']
