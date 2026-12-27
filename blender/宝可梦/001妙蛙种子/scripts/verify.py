"""Blender 4.3: cold-open both assets. Compare actual evaluated, skinned world-space vertex sets in 18 poses."""
import bpy,json,math,struct,sys
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
D=Path(__file__).resolve().parents[1];src=D/'model.blend';glb=D/'exports'/'bulbasaur_deform.glb'
bpy.ops.wm.open_mainfile(filepath=str(src))
sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];parts=[o for o in sc.objects if o.type=='MESH' and o.parent==rig];eyes=[o for o in parts if o.data.shape_keys]
dur={'Idle':33,'Walk':25,'Run':17,'Jump':25,'Attack':25,'Hit':17}
samples={'Idle':(1,13,23),'Walk':(3,9,15),'Run':(3,7,11),'Jump':(5,13,21),'Attack':(5,13,19),'Hit':(3,9,13)}
def coords(parts):
 dg=bpy.context.evaluated_depsgraph_get();out={}
 for ob in parts:
  eva=ob.evaluated_get(dg);me=eva.to_mesh();ar=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',ar);v=ar.reshape((-1,3));M=np.asarray(eva.matrix_world);out[ob.name.removeprefix('Export | ').split(' | cage')[0]]=(v@M[:3,:3].T+M[:3,3]).astype('f');eva.to_mesh_clear()
 return out
refs={};refs['rest']=coords(parts)
for name in dur:
 rig.animation_data.action=bpy.data.actions[name]

 for fr in range(1,dur[name]+1):
  sc.frame_set(fr);refs[(name,fr)]=coords(parts)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb),disable_bone_shape=True);sc=bpy.context.scene
rr=next(o for o in sc.objects if o.type=='ARMATURE');mes=[o for o in sc.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rr for m in o.modifiers)];sk=[o.data.shape_keys for o in mes if o.data.shape_keys]
def actions_by_track(ob):
 a=ob.animation_data
 if not a:return {}
 res={t.name:t.strips[0].action for t in a.nla_tracks if len(t.strips)}
 for t in a.nla_tracks:t.mute=True
 a.action=None
 return res
maps={ob:actions_by_track(ob) for ob in [rr]+sk}
for p in rr.pose.bones:p.matrix_basis=Matrix.Identity(4)
for k in sk:k.key_blocks[1].value=0
sc.frame_set(0);bpy.context.view_layer.update()
assert set(maps[rr])==set(dur),[(k.name,list(v)) for k,v in maps.items()]
raw=glb.read_bytes();l=struct.unpack_from('<I',raw,12)[0];G=json.loads(raw[20:20+l]);binstart=20+l+8
res={'glb_bytes':len(raw),'mesh_count':len(mes),'exported_triangles':sum(len(o.data.polygons) for o in mes),'exported_vertices':sum(len(o.data.vertices) for o in mes),'glb_skin_joints':len(G['skins'][0]['joints']),'runtime_bones':{b.name:b.parent.name if b.parent else None for b in rr.data.bones},'gltf_materials':[m['name'] for m in G['materials']],'embedded_images':[i['name'] for i in G['images'] if 'bufferView' in i and 'uri' not in i],'runtime_mesh_morphs':{m['name']:m['extras']['targetNames'] for m in G['meshes'] if m.get('extras',{}).get('targetNames')},'nodes_by_type':{t:sum(o.type==t for o in sc.objects) for t in set(o.type for o in sc.objects)},'animation_vertex_comparison':{},'clip_seconds':{},'rig_matrix_world':[list(r) for r in rr.matrix_world]}
print('NODE-TYPES', res['nodes_by_type'],[(o.name,o.type) for o in sc.objects if o.type not in {'MESH','ARMATURE'}],G.get('cameras'),G['images'])
joints=set(G['skins'][0]['joints']);assert all(i in joints or 'mesh' in n or n['name']=='Creature.Runtime' for i,n in enumerate(G['nodes'])) and not G.get('cameras') and all('bufferView' in im for im in G['images']);res['glb_node_counts']={'skinned_meshes':sum('skin' in n for n in G['nodes']),'joints':len(joints),'skeleton_container':1};res['importer_only_helpers']=[o.name for o in sc.objects if o not in mes and o!=rr]
assert all(not n.startswith(('Pole.','Target.','IK.','MCH.')) for n in res['runtime_bones'])
assert all(o.modifiers.get('Armature') is not None or any(m.type=='ARMATURE' and m.object==rr for m in o.modifiers) for o in mes)
rootdata=next(n for n in G['nodes'] if n.get('name')=='Root');res['runtime_root_joint_translation']=rootdata.get('translation',[0,0,0]);assert max(map(abs,res['runtime_root_joint_translation']))<1e-7;source=json.loads((D/'reports'/'source.json').read_text());deforms={n:v['parent'] for n,v in source['source_bones'].items() if v['class']=='deform'}
assert res['runtime_bones']==deforms,(res['runtime_bones'],deforms)
rcoords=coords(mes);allv=np.concatenate(list(rcoords.values()));res['reimport_bbox_m']=[allv.min(axis=0).tolist(),allv.max(axis=0).tolist()];res['dimensions_xyz_m']=(allv.max(axis=0)-allv.min(axis=0)).tolist()
rawz=res['reimport_bbox_m'];assert abs(rawz[0][2])<1e-5 and abs(rawz[1][2]-.70)<1e-5,rawz
def acc(i):
 a=G['accessors'][i];bv=G['bufferViews'][a['bufferView']];off=binstart+bv.get('byteOffset',0)+a.get('byteOffset',0);return np.frombuffer(raw,'<f4',count=a['count']*{'VEC3':3,'SCALAR':1}[a['type']],offset=off)
def glpositions(meshname):
 m=next(v for v in G['meshes'] if meshname in v['name']);return np.concatenate([acc(z['attributes']['POSITION']).reshape((-1,3)) for z in m['primitives']])
# glTF geometry axis proof: raw eye positions forward +Z vs hips/seed, raw feet at Y=0, crown rises.
ey=glpositions('Eye.L');sd=glpositions('Seed |');foot=glpositions('Claw.Fore.L');res['gltf_axis_landmarks']={'left_eye_mean':ey.mean(0).tolist(),'seed_mean':sd.mean(0).tolist(),'fore_claw_min_Y':float(foot[:,1].min()),'seed_max_Y':float(sd[:,1].max())}
assert ey.mean(0)[2]>sd.mean(0)[2]+.2 and abs(sd[:,1].max()-.70)<1e-5
def compare(source,actual):
 assert set(source)==set(actual),(set(source)-set(actual),set(actual)-set(source))
 worst=0.;mse=0.;count=0;wname=''
 for n,va in actual.items():
  ref=source[n];kd=KDTree(len(ref))
  for ii,v in enumerate(ref):kd.insert(v,ii)
  kd.balance()
  for p in va:
   _,_,d=kd.find(p);count+=1;mse+=d*d
   if d>worst:worst=d;wname=n
 return {'max_m':worst,'rms_m':math.sqrt(mse/count),'worst_mesh':wname,'compared_runtime_vertices':count}
res['neutral_vertex_comparison']=compare(refs['rest'],rcoords);print('REST',res['neutral_vertex_comparison'])
for name in dur:
 times=[]
 for ob,track in maps.items():
  assert name in track,(ob.name,track.keys());ac=track[name];ob.animation_data.action=ac;times.append(float(ac.frame_range[0]))
  if ob==rr:res['clip_seconds'][name]=float(ac.frame_range[1]-ac.frame_range[0])/24
 assert max(times)-min(times)<.1,times
 res['animation_vertex_comparison'][name]={}
 for fr in range(1,dur[name]+1):
  sc.frame_set(round(times[0]+fr-1));obs=coords(mes);record=compare(refs[(name,fr)],obs);res['animation_vertex_comparison'][name][fr]=record
  if fr in samples[name]:print('POSE',name,fr,record)
maxerr=max([res['neutral_vertex_comparison']['max_m']]+[pose['max_m'] for cl in res['animation_vertex_comparison'].values() for pose in cl.values()])
res['max_skin_geometry_delta_m']=maxerr
weights=[sum(g.weight for g in v.groups) for o in mes for v in o.data.vertices];res['reimport_weight_max_error']=max(abs(x-1) for x in weights);res['reimport_influences_max']=max(len(v.groups) for o in mes for v in o.data.vertices);res['pass']=maxerr<.00005 and res['reimport_weight_max_error']<.00005
(D/'reports'/'validation.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
assert res['pass'],('reimport validation failed',maxerr)
