"""Additional independent cold-GLB proof of the actual connectivity used by Blender's BVH.
Reads the *binary* glTF POSITION and INDEX accessors, maps neutral position-coincident vertices
to the imported mesh, and compares multisets of fixed triangle index triples, not just counts.
Usage: blender -b -t 2 --python-exit-code 7 -P raw_triangle_fidelity.py -- model.glb output.json
"""
import sys,struct,json,hashlib
from pathlib import Path
import numpy as np,bpy
from mathutils import Matrix
from mathutils.kdtree import KDTree
p,out=map(Path,sys.argv[sys.argv.index('--')+1:]);raw=p.read_bytes();L=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+L]);B=memoryview(raw)[20+L+8:]
def accessor(ix):
 a=g['accessors'][ix];view=g['bufferViews'][a['bufferView']];assert 'sparse' not in a and view.get('buffer',0)==0
 dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);dim={'SCALAR':1,'VEC3':3}[a['type']]
 ofs=view.get('byteOffset',0)+a.get('byteOffset',0);st=view.get('byteStride',dt.itemsize*dim)
 return np.ndarray((a['count'],dim),dtype=dt,buffer=B,offset=ofs,strides=(st,dt.itemsize))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=48;bpy.ops.import_scene.gltf(filepath=str(p))
s=bpy.context.scene;r=next(o for o in s.objects if o.type=='ARMATURE')
ids=[r]+[o.data.shape_keys for o in s.objects if o.type=='MESH' and o.parent==r and o.data.shape_keys]
for x in ids:
 if x.animation_data:
  x.animation_data.action=None
  for tr in x.animation_data.nla_tracks:tr.mute=True
for pb in r.pose.bones:pb.matrix_basis=Matrix.Identity(4)
for o in s.objects:
 if o.type=='MESH' and o.data.shape_keys:
  for k in o.data.shape_keys.key_blocks:k.value=0
s.frame_set(0);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
nodes={nd['name']:nd for nd in g['nodes'] if 'mesh' in nd}
parts={}
for o in s.objects:
 if o.type!='MESH' or o.parent!=r:continue
 n=o.name
 if n not in nodes and n.endswith(' · cage') and n.removesuffix(' · cage') in nodes:n=n.removesuffix(' · cage')
 if n not in nodes and n.rsplit('.',1)[0] in nodes:n=n.rsplit('.',1)[0]
 assert n in nodes and n not in parts;parts[n]=o
def sort_tri(t):
 t=np.sort(t,axis=1)
 return t[np.lexsort((t[:,2],t[:,1],t[:,0]))]
report={}
for n,o in parts.items():
 nd=nodes[n]
 # All mesh nodes have identity glTF rest transforms; the armature mesh spaces are
 # therefore exactly world glTF coordinates, converted (X,Y,Z) -> (X,-Z,Y).
 assert not {'translation','rotation','scale','matrix'}.intersection(nd),n
 ev=o.evaluated_get(dg);m=ev.to_mesh();m.calc_loop_triangles()
 assert all(len(q.vertices)==3 for q in m.polygons)
 v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.reshape(-1,3);T=np.asarray(ev.matrix_world,dtype=np.float64);v=(v@T[:3,:3].T+T[:3,3]).astype('f')
 t=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3);ev.to_mesh_clear()
 # Exact duplicate logical keys are enough for the connectivity comparison here:
 # GLB copies store identical float positions. Nearest-neutral match allows tiny import rounding.
 logical,inv=np.unique(v,axis=0,return_inverse=True);kd=KDTree(len(logical))
 for i,x in enumerate(logical):kd.insert(x,i)
 kd.balance();rawtri=[];mx=0.
 for pr in g['meshes'][nd['mesh']]['primitives']:
  assert pr.get('mode',4)==4;pos=accessor(pr['attributes']['POSITION']);q=pos[:,[0,2,1]].copy();q[:,1]*=-1
  mp=[]
  for a in q:
   c,i,ds=kd.find(a);mp.append(i);mx=max(mx,ds)
  indices=accessor(pr['indices']).ravel().reshape(-1,3)
  rawtri.append(np.asarray(mp,dtype=np.int32)[indices])
 a=sort_tri(np.concatenate(rawtri));b=sort_tri(inv[t])
 same=np.array_equal(a,b);assert mx<2e-6 and same,(n,mx,same)
 report[n]={'binary_index_triangle_count':len(a),'cold_import_triangle_count':len(b),'same_triangle_multiset':same,'max_raw_to_import_position_m':mx}
result={'glb_sha256':hashlib.sha256(raw).hexdigest(),'identity_mesh_transforms':True,'expected_orientation_mapping':'raw glTF X,Y,Z to Blender X,-Z,Y','triangle_multiset_total':sum(x['binary_index_triangle_count'] for x in report.values()),'mesh_count':len(report),'all_fixed_triangles_same':all(x['same_triangle_multiset'] for x in report.values()),'max_raw_to_import_position_m':max(x['max_raw_to_import_position_m'] for x in report.values()),'meshes':report}
out.write_text(json.dumps(result,indent=2,ensure_ascii=False));print('RAW INDEX EQUIVALENCE',result['all_fixed_triangles_same'],result['triangle_multiset_total'],result['max_raw_to_import_position_m'],flush=True)
