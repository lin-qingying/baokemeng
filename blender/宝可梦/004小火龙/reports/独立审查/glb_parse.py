import numpy as np,struct,json,hashlib
from pathlib import Path
p=Path('pokemon_rework/004_new/动态二版/exports/model.glb');f=p.open('rb');head=struct.unpack('<4sII',f.read(12));n,t=struct.unpack('<II',f.read(8));g=json.loads(f.read(n));n,t=struct.unpack('<II',f.read(8));bin=f.read(n)
comps={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def data(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype(comps[a['componentType']]);k=dims[a['type']];byte=v.get('byteOffset',0)+a.get('byteOffset',0)
 stride=v.get('byteStride',dt.itemsize*k)
 x=np.ndarray((a['count'],k),dtype=dt,buffer=bin,offset=byte,strides=(stride,dt.itemsize))
 if a.get('normalized'):
  if dt.kind=='u':x=x.astype(float)/(2**(dt.itemsize*8)-1)
  elif dt.kind=='i':x=np.maximum(-1,x.astype(float)/(2**(dt.itemsize*8-1)-1))
 return x
out={'header':str(head),'roots':g['scenes'][g['scene']]['nodes'],'root_node':g['nodes'][g['scenes'][g['scene']]['nodes'][0]],'skins':[],'meshes':{},'animations':{}}
for s in g['skins']:
 out['skins'].append({'joints':len(s['joints']),'inverse_bind_finite':bool(np.isfinite(data(s['inverseBindMatrices'])).all()),'joint_firstlast':[g['nodes'][s['joints'][0]]['name'],g['nodes'][s['joints'][-1]]['name']]})
for m in g['meshes']:
 info=[]
 for p0 in m['primitives']:
  a=p0['attributes'];w=data(a['WEIGHTS_0']);j=data(a['JOINTS_0']);v=data(a['POSITION']);i=data(p0['indices']);assert np.isfinite(v).all() and np.isfinite(w).all() and i.max()<len(v)
  assert j.max()<len(g['skins'][0]['joints'])
  info.append({'points':len(v),'tris':len(i)//3,'max_influences':int((w>1e-7).sum(1).max()),'sum_error':float(abs(w.sum(1)-1).max()),'morph_targets':len(p0.get('targets',[])),'joint_max':int(j.max()),'embedded_position_min':v.min(0).tolist(),'embedded_position_max':v.max(0).tolist(),'material':g['materials'][p0['material']]['name']})
 out['meshes'][m['name']]=info
for a in g['animations']:
 out['animations'][a['name']]={'channels':len(a['channels']),'times':[float(data(x['input']).min()) for x in a['samplers']][:1]+[float(data(x['input']).max()) for x in a['samplers']][:1],'keys':[len(data(x['input'])) for x in a['samplers']][:1]}
out['embedded_images']=[(i.get('name'),i.get('mimeType'),bool('bufferView' in i)) for i in g['images']]
json.dump(out,open('audit004_dynamic2/glb_binary.json','w'),indent=1,ensure_ascii=False)
print('triangles',sum(q['tris'] for li in out['meshes'].values() for q in li),'max influence',max(q['max_influences'] for li in out['meshes'].values() for q in li),'error',max(q['sum_error'] for li in out['meshes'].values() for q in li),'morphs',sum(q['morph_targets'] for li in out['meshes'].values() for q in li),'actions',out['animations'],'images',out['embedded_images'])
