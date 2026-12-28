import numpy as np,struct,json,hashlib
from pathlib import Path
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'008_new'/'终审候选';p=P/'exports'/'model.glb';f=p.open('rb');head=struct.unpack('<4sII',f.read(12));n,t=struct.unpack('<II',f.read(8));g=json.loads(f.read(n));n,t=struct.unpack('<II',f.read(8));bin=f.read(n)
comps={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def data(i):
 a=g['accessors'][i]
 if 'sparse' in a: raise RuntimeError('Sparse accessor needs expansion')
 v=g['bufferViews'][a['bufferView']];dt=np.dtype(comps[a['componentType']]);k=dims[a['type']];byte=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',dt.itemsize*k);x=np.ndarray((a['count'],k),dtype=dt,buffer=bin,offset=byte,strides=(stride,dt.itemsize))
 if a.get('normalized'):
  if dt.kind=='u':x=x.astype(float)/(2**(dt.itemsize*8)-1)
  elif dt.kind=='i':x=np.maximum(-1,x.astype(float)/(2**(dt.itemsize*8-1)-1))
 return x
out={'header':str(head),'roots':g['scenes'][g['scene']]['nodes'],'root_node':g['nodes'][g['scenes'][g['scene']]['nodes'][0]],'skins':[],'meshes':{},'animations':{}}
for s in g['skins']:
 out['skins'].append({'joints':len(s['joints']),'inverse_bind_finite':bool(np.isfinite(data(s['inverseBindMatrices'])).all()),'joint_names':[g['nodes'][j]['name'] for j in s['joints']]})
for m in g['meshes']:
 info=[]
 for p0 in m['primitives']:
  a=p0['attributes'];w=data(a['WEIGHTS_0']);j=data(a['JOINTS_0']);v=data(a['POSITION']);i=data(p0['indices']);assert np.isfinite(v).all() and np.isfinite(w).all() and i.max()<len(v)
  assert j.max()<len(g['skins'][0]['joints'])
  morph={}
  for nt in p0.get('targets',[]):
   for k,aa in nt.items():
    try:morph[k]=bool(np.isfinite(data(aa)).all())
    except RuntimeError:morph[k]='sparse'
  info.append({'points':len(v),'tris':len(i)//3,'max_influences':int((w>1e-7).sum(1).max()),'sum_error':float(abs(w.sum(1)-1).max()),'morph_targets':len(p0.get('targets',[])),'joint_max':int(j.max()),'embedded_position_min':v.min(0).tolist(),'embedded_position_max':v.max(0).tolist(),'material':g['materials'][p0['material']]['name'],'morph_fields':morph})
 out['meshes'][m['name']]={'primitives':info,'targetNames':m.get('extras',{}).get('targetNames',[])}
for a in g['animations']:
 times=[data(x['input']) for x in a['samplers']];shape=[g['nodes'][c['target']['node']]['name'] for c in a['channels'] if c['target']['path']=='weights']
 out['animations'][a['name']]={'channels':len(a['channels']),'min_sec':min(float(t.min()) for t in times),'max_sec':max(float(t.max()) for t in times),'max_sample_keys':max(len(t) for t in times),'shape_nodes':shape}
out['embedded_images']=[(im.get('name'),im.get('mimeType'),bool('bufferView' in im)) for im in g['images']]
json.dump(out,open(A/'glb_binary.json','w'),indent=1,ensure_ascii=False)
pr=[q for m in out['meshes'].values() for q in m['primitives']];print('triangles',sum(q['tris'] for q in pr),'max influences',max(q['max_influences'] for q in pr),'max weight error',max(q['sum_error'] for q in pr),'morphs',[(n,m['targetNames']) for n,m in out['meshes'].items() if m['targetNames']],'animations',out['animations'],'images',out['embedded_images'])
