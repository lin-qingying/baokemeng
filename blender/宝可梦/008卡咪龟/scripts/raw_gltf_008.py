"""Read glTF accessor bytes independently from Blender: basis, actual Y-up bounds, muzzle projection,
area-weighted support center, normalized 4-slot skinning, complete continuous animated tracks."""
import json,struct,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parents[1];raw=(D/'exports'/'model.glb').read_bytes();ln=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+ln]);bb=raw[28+ln:];prim={};skinbad=0;werr=0.;names=[];surfs=[]
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];typ={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']];dtype=np.dtype(typ);dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];stride=v.get('byteStride',dims*dtype.itemsize);return np.ndarray((a['count'],dims),buffer=bb,offset=v.get('byteOffset',0)+a.get('byteOffset',0),dtype=dtype,strides=(stride,dtype.itemsize))
for n in g['nodes']:
 if 'mesh' not in n:continue
 assert not any(k in n for k in ['matrix','translation','rotation','scale']);tag=n['name'].split(' · ')[0];names.append(tag);a=[]
 for pp in g['meshes'][n['mesh']]['primitives']:
  att=pp['attributes'];v=acc(att['POSITION']);j=acc(att['JOINTS_0']);w=acc(att['WEIGHTS_0']).astype('d');assert j.max()<len(g['skins'][n['skin']]['joints']) and 'WEIGHTS_1' not in att and ((w>=0)&(w<=1)).all();er=abs(w.sum(1)-1);skinbad+=int((er>1e-5).sum());werr=max(werr,float(er.max()));a.append(v)
  if tag.startswith('Leg.'):
   f=acc(pp['indices']).ravel().reshape(-1,3);q=v[f];z=q[:,:,1];q=q[z.max(1)<.0008];N=np.abs(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])[:,1]);surfs.append((tag,q.mean(1),N))
 prim[tag]=np.concatenate(a)
P=np.concatenate(list(prim.values()));soles={}
for tag in ['Leg.L','Leg.R']:
 qs=[a for k,a,w in surfs if k==tag];ws=[w for k,a,w in surfs if k==tag];soles[tag]=np.average(np.concatenate(qs),axis=0,weights=np.concatenate(ws))
center=np.mean(list(soles.values()),axis=0);snout=float(np.mean(np.r_[prim['Naris.L'][:,2],prim['Naris.R'][:,2]])-np.mean(prim['Shell'][:,2]));assert snout>.15
an={}
for a in g['animations']:
 info={'dynamic':0,'constant':0,'weights':0,'max_step_value_delta':0.}
 for c in a['channels']:
  sampler=a['samplers'][c['sampler']];arr=acc(sampler['output']);interp=sampler.get('interpolation','LINEAR');path=c['target']['path'];info['weights']+=path=='weights'
  if interp=='STEP':
   err=float(abs(arr[1:]-arr[:-1]).max());info['max_step_value_delta']=max(info['max_step_value_delta'],err);assert err<1e-5,(a['name'],err)
  if len(arr)>2 or np.ptp(arr.astype('d'),axis=0).max()>1e-5:info['dynamic']+=1
  else:info['constant']+=1
 assert info['weights']==5;an[a['name']]=info
roots=[g['nodes'][k] for k in g['scenes'][g['scene']]['nodes']];assert len(roots)==1 and roots[0]['name']=='Creature.Rig' and not any(k in roots[0] for k in ['matrix','translation','rotation','scale']);assert abs(P[:,1].min())<2e-6 and abs(np.ptp(P[:,1])-1)<2e-6 and np.linalg.norm(center[[0,2]])<.00025 and not skinbad
out={'raw_Y_up_bounds':[P.min(0).tolist(),P.max(0).tolist()],'height_m':float(np.ptp(P[:,1])),'sole_area_centroid_XZ_m':center[[0,2]].tolist(),'facing_plus_Z_muzzle_ahead_of_shell_m':snout,'root_identity':True,'max_skin_weight_sum_error':werr,'bad_weight_sum_vertices':skinbad,'weighted_joint_limit':4,'action_channel_checks':an,'mesh_count':len(prim),'raw_root_names':[k['name'] for k in roots]}
(D/'reports'/'独立原始GLB字节坐标与蒙皮.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(out)
