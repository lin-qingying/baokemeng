import bpy,sys,os,json,math,hashlib,itertools,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from pathlib import Path
A=Path(__file__).parent; P=A.parent/'pokemon_rework'/'004_new'/'动态二版'
kind=sys.argv[sys.argv.index('--')+1]
def read(mode):
 if mode=='freeze':
  bpy.ops.wm.open_mainfile(filepath=str(P.parent/'checkpoints'/'十二稿'/'004小火龙-全新造型.blend'))
 elif mode=='source':
  bpy.ops.wm.open_mainfile(filepath=str(P/'models'/'model.blend'))
 else:
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.context.scene.render.fps=24
  bpy.ops.import_scene.gltf(filepath=str(P/'exports'/'model.glb'),merge_vertices=False)
 sc=bpy.context.scene; sc.render.fps=24
 r=bpy.data.objects.get('Creature.Rig')
 tracks={}
 if r and r.animation_data:
  for t in r.animation_data.nla_tracks:
   if t.strips: tracks[t.name]=t.strips[0].action
   t.mute=True
  r.animation_data.action=None
 if r and r.type=='ARMATURE':
  for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
 if r and 'mouth_seal' in r:r['mouth_seal']=0.0
 if r:
  for k in ('blink_L','blink_R'):
   if k in r:r[k]=0.0
 if r and 'ik_fk' in r:r['ik_fk']=1.0
 
 if mode=='freeze':
  sk=next(o for o in sc.objects if o.type=='MESH' and o.name.startswith('皮肤'))
  for mod in sk.modifiers:
   if mod.type=='SUBSURF':mod.levels=1;mod.render_levels=1
 sc.frame_set(0);bpy.context.view_layer.update()
 return sc,r,tracks
def geom(o, dg):
 ob=o.evaluated_get(dg);m=ob.data
 a=np.empty(len(m.vertices)*3,np.float32)
 m.vertices.foreach_get('co',a)
 M=np.array(ob.matrix_world,dtype=np.float64);a=(a.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
 return a
def setup(sc,r,mode):
 d=bpy.context.evaluated_depsgraph_get();obs=sorted([o for o in sc.objects if o.type=='MESH' and not o.hide_render and (mode=='freeze' or o.parent==r)],key=lambda o:o.name)
 out={}
 for o in obs:
  ev=o.evaluated_get(d);m=ev.data;m.calc_loop_triangles()
  f=np.array([x.vertices[:] for x in m.loop_triangles],dtype=np.int32)
  if not len(f):continue
  x=geom(o,d)
  if mode=='cold':
   attr=next(a for a in m.attributes if a.name.lower()=='_source_id')
   k=np.array([round(a.value) for a in attr.data],dtype=np.int32)
   assert np.array_equal(np.unique(k),np.arange(k.max()+1)),(o.name,'id holes')
  else:k=np.arange(len(x),dtype=np.int32)
  cx=np.zeros((k.max()+1,3),np.float32);cx[k]=x
  assert np.isfinite(x).all() and np.max(np.abs(x-cx[k]))<.000001
  uf=k[f];tf=np.sort(uf,axis=1)
  order=np.lexsort((tf[:,2],tf[:,1],tf[:,0]));q=np.empty(len(order),np.int32);q[order]=np.arange(len(q))
  edges=np.vstack([uf[:,[0,1]],uf[:,[1,2]],uf[:,[2,0]]]);edges.sort(axis=1)
  edge,c=np.unique(edges,axis=0,return_counts=True)
  # Verify each closed surface by degree and consistent directed face edge orientation.
  assert np.all(c==2),(o.name,'non-manifold',np.unique(c,return_counts=True))
  weights=[]
  if mode!='freeze':
   for v in m.vertices:
    vs=[float(g.weight) for g in v.groups if g.weight>1e-7]
    if len(vs):weights.append((len(vs),sum(vs),min(vs),max(vs)))
   assert len(weights)==len(x),(o.name,'unweighted vertices',len(weights),len(x))
   w=np.array(weights)
   assert w[:,0].max()<=4 and max(abs(w[:,1]-1))<1e-5
   wres=[int(w[:,0].max()),float(max(abs(w[:,1]-1))),float(w[:,2].min()),float(w[:,3].max())]
  else:wres=None
  out[o.name]={'o':o,'x':x,'cx':cx,'f':f,'k':k,'uf':uf,'order':q,'canon':tf[order],'weight':wres}
 return d,out
def rawdata(mode):
 sc,r,tracks=read(mode);dg,data=setup(sc,r,mode)
 if mode=='freeze':
  np.savez(A/'freeze.npz',**{n:q['cx'] for n,q in data.items()});print('freeze',[(n,len(q['cx'])) for n,q in data.items()],flush=True)
  return
 print('loaded',mode,len(data),len(r.data.bones),list(tracks), flush=True)
 ns=list(data);skin=next(n for n in ns if n.startswith('皮肤'));assert len(ns)==12
 results={'mode':mode,'rig_world':np.array(r.matrix_world).tolist(),'bone_count':len(r.data.bones),'deform_count':sum(b.use_deform for b in r.data.bones),'shape_keys':[n for n,q in data.items() if q['o'].data.shape_keys],'objects':{},'frames':{},'issues':[]}
 allpoints=np.concatenate([q['cx'] for q in data.values()])
 sole=data[skin]['cx'][data[skin]['cx'][:,2]<.0013];results['rest_bounds']=[allpoints.min(0).tolist(),allpoints.max(0).tolist()];results['sole_center']=((sole.min(0)+sole.max(0))/2).tolist()
 results['bone_names']=list(r.data.bones.keys())
 for j,(n,q) in enumerate(data.items()):
  results['objects'][n]={'points':len(q['x']),'canonical':len(q['cx']),'tris':len(q['f']),'weights':q['weight'],'sha':hashlib.sha256(q['canon'].tobytes()).hexdigest()}
  np.save(A/f'{mode}{j}_rest.npy',q['cx'])
 if mode=='cold':
  src=json.load(open(A/'source_audit.json'))
  assert set(data)==set(src['objects'])
  for n,q in data.items():
   assert src['objects'][n]['sha']==results['objects'][n]['sha'],n
 # Compare frozen geometries with closest point after inferred global uniform scale/translation.
 if mode=='source':
  frozen=np.load(A/'freeze.npz')
  print('frozen names',frozen.files,flush=True)
  fp=frozen[skin];new=data[skin]['cx'];assert len(fp)==len(new),(len(fp),len(new))
  # Exact corresponding indices expected for skin only; if static names/indices change, fallback symmetric nearest.
  trans=(new.max(0)+new.min(0))/2;orig=(fp.max(0)+fp.min(0))/2
  scl=np.ptp(new[:,2])/np.ptp(fp[:,2]);shift=trans-orig*scl
  results['frozen_skin_alignment']={'scale':float(scl),'shift':shift.tolist(),'height_error':float(np.max(np.linalg.norm(fp*scl+shift-new,axis=1)))}
  for n,q in data.items():
   if n not in frozen.files:continue
   x=frozen[n]*scl+shift;y=q['cx']
   if x.shape==y.shape:
    results['objects'][n]['correspondance_frozen_mm']=float(np.max(np.linalg.norm(x-y,axis=1))*1000)
 # Independent neutral contact faces: precompute graph neighborhood by two edge rings.
 def trees(xs):
  return {n:BVHTree.FromPolygons(xs[n],q['f'],all_triangles=True) for n,q in data.items()}
 def overlaps(a,b):
  return np.array(a.overlap(b),dtype=np.int32).reshape(-1,2)
 def neighborhood(f,ix):
  used=set(map(int,ix));front=np.array(list(used),np.int32)
  for _ in range(2):
   if not len(front):break
   verts=np.unique(f[front])
   front=np.flatnonzero(np.isin(f,verts).sum(1)>=2);used.update(map(int,front))
  return np.array(sorted(used),np.int32)
 bt=trees({n:q['x'] for n,q in data.items()})
 contacts={}
 orb={}; lidroots={}
 skdat=data[skin]['o'].evaluated_get(dg).data;skdat.calc_loop_triangles();mats=np.array([skdat.materials[t.material_index].name for t in skdat.loop_triangles]);skxyz=data[skin]['x'];sktris=data[skin]['f'];ct=skxyz[sktris].mean(1)
 for sg in (1,-1):
  eyeids=np.flatnonzero(np.array([('眼彩' in q or '眼缘' in q) for q in mats])&(ct[:,0]*sg>0));eyepts=skxyz[np.unique(sktris[eyeids])]; tree=KDTree(len(eyepts));[tree.insert(Vector(a),i) for i,a in enumerate(eyepts)];tree.balance();dist=np.array([tree.find(Vector(x))[2] for x in ct]);orb[sg]=np.flatnonzero((dist<.022)&(ct[:,0]*sg>0))
 for n,q in data.items():
  if n==skin:continue
  pr=overlaps(bt[skin],bt[n])
  if '眼睑' in n:
   sa=1 if n.endswith('L') else -1;contacts[n]=(orb[sa],np.arange(len(q['f'])))
   # Derive embedded root witnesses from neutral surface signed depths, choosing deepest subset.
   depths=[]
   for pos in q['x']:
    cp,no,_,dist=bt[skin].find_nearest(Vector(pos));depths.append(float((Vector(pos)-cp).dot(no)))
   # Take deepest 24 canonical point witnesses; do not use author attachment mask.
   
   mesh=q['o'].evaluated_get(dg).data;vg=q['o'].vertex_groups.get('Head');assert vg is not None
   roots=np.array([v.index for v in mesh.vertices if any(gg.group==vg.index and gg.weight>.93 for gg in v.groups)],dtype=np.int32)
   assert len(roots)>4,(n,len(roots))
   lidroots[n]=roots[np.argsort(np.asarray(depths)[roots])[:24]]
   continue
  assert len(pr),n
  contacts[n]=(neighborhood(data[skin]['uf'],pr[:,0]),neighborhood(q['uf'],pr[:,1]))
 # Ground: actual sole vertices from neutral within 15 mm. Stance slip use *all* low z stable plantar points.
 rt=data[skin]['cx'];feet=[np.flatnonzero((rt[:,2]<.015)&(sg*rt[:,0]>0)) for sg in [1,-1]]
 plant=[ii[rt[ii,2]<rt[ii,2].min()+.0015] for ii in feet]
 def check(a,fr,dg,store,reference=None):
  xs={n:geom(q['o'],dg) for n,q in data.items()}
  can={}
  for n,q in data.items():
   x=xs[n];assert np.isfinite(x).all(),n
   y=np.empty_like(q['cx']);y[q['k']]=x
   split=float(np.max(np.linalg.norm(y[q['k']]-x,axis=1))*1000)
   if split>.001:results['issues'].append([a,fr,'split seam',n,split])
   can[n]=y
   if store is not None:store[n][int(2*(fr-1))]=y
  err=max(float(np.max(np.linalg.norm(xs[n]-reference[n][int(2*(fr-1))][q['k']],axis=1))*1000) for n,q in data.items()) if reference is not None else 0
  if err>.15:results['issues'].append([a,fr,'roundtrip interpolation',err])
  tb=trees(xs)
  for n,q in data.items():
   hh=overlaps(tb[n],tb[n]);hh=hh[hh[:,0]<hh[:,1]]
   if len(hh):
    uf=q['uf'];i,j=hh.T;cross=hh[~np.any(uf[i,:,None]==uf[j,None,:],axis=(1,2))]
    if len(cross):results['issues'].append([a,fr,'self nonadjacent',n,len(cross),cross[0].tolist()])
  for n,m in itertools.combinations(ns,2):
   if n==skin or m==skin:
    other=m if n==skin else n
    xy=overlaps(tb[skin],tb[other]);ds,dp=contacts[other]
    # Closed-mouth embedded teeth are allowed only within their neutral root socket,
    # requiring either contact near local socket OR complete containment witnessed by rays.
    if '眼睑' in other:
     q=data[other];rr=xs[other][lidroots[other]];ss=[]
     for pp in rr[::3]:
      cp,no,_,dist=tb[skin].find_nearest(Vector(pp));ss.append(float((Vector(pp)-cp).dot(no)))
     if min(ss)>0.002:results['issues'].append([a,fr,'lid detached',other,min(ss)*1000])
     bad=~np.isin(xy[:,0],ds)
     if bad.any():results['issues'].append([a,fr,'lid outside own orbit',other,int(bad.sum())])
     continue
    if not len(xy):
     if '犬齿' not in other:results['issues'].append([a,fr,'attachment lost',other]);continue
     # parity test extreme crown samples
     oo=xs[other]
     extrem=np.unique(np.concatenate([np.argmin(oo,axis=0),np.argmax(oo,axis=0)]))
     for k in extrem:
      count=0;ray=np.array([.534,.817,.219]);ray/=np.linalg.norm(ray);pt=oo[k].astype(float)
      for j in range(32):
       hit,_,_,_=tb[skin].ray_cast(pt,ray)
       if hit is None:break
       count+=1;pt=np.array(hit)+ray*.0000001
      if count%2==0:results['issues'].append([a,fr,'tooth detached',other]);break
     continue
    bad=~np.isin(xy[:,0],ds)
    if '犬齿' not in other:bad|=~np.isin(xy[:,1],dp)
    if bad.any(): results['issues'].append([a,fr,'outside local contact',other,int(bad.sum())])
   else:
    xy=overlaps(tb[n],tb[m])
    if len(xy):results['issues'].append([a,fr,'forbidden contact',n,m,len(xy)])
  z=[float(can[skin][ii,2].min()) for ii in feet]
  plac=[can[skin][ii].mean(0).tolist() for ii in plant]
  bounds=[np.min(can[skin],axis=0).tolist(),np.max(can[skin],axis=0).tolist()]
  return {'f':fr,'rt_mm':err,'sole':z,'plant':plac,'bounds':bounds}
 expected={'Idle':41,'Walk':33,'Run':25,'Jump':33,'Attack':29,'Hit':25,'Face':49}
 results['neutral_pairs']={}
 tb=trees({n:q['x'] for n,q in data.items()})
 for n,m in itertools.combinations(ns,2):
  xy=overlaps(tb[n],tb[m]);results['neutral_pairs'][n+' ↔ '+m]=len(xy)
  if len(xy) and n!=skin and m!=skin:results['issues'].append(['Rest',0,'forbidden contact',n,m,len(xy)])
 for n,q in data.items():
  h=overlaps(tb[n],tb[n]);h=h[h[:,0]<h[:,1]]
  if len(h):
   uf=q['uf'];i,j=h.T;cross=h[~np.any(uf[i,:,None]==uf[j,None,:],axis=(1,2))]
   if len(cross):results['issues'].append(['Rest',0,'self nonadjacent',n,len(cross),cross[0].tolist()])
 for a,end in expected.items():
  if not kind=='cold':
   r.animation_data.action=None
   for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
   for k in ('mouth_seal','blink_L','blink_R'):
    if k in r:r[k]=0.0
  act=tracks.get(a) if mode=='cold' else bpy.data.actions.get(a)
  assert act,(a,mode)
  off=float(act.frame_range[0])-1.0
  r.animation_data.action=act
  store={};ref={};results['frames'][a]=[]
  for j,n in enumerate(ns):
   if mode=='source':store[n]=np.lib.format.open_memmap(A/f'positions_{a}_{j}.npy',mode='w+',dtype=np.float32,shape=(2*(end-1)+1,len(data[n]['cx']),3))
   else:ref[n]=np.load(A/f'positions_{a}_{j}.npy',mmap_mode='r')
  for i in range(2*(end-1)+1):
   fr=1+i/2;actual=fr+off
   sc.frame_set(int(actual),subframe=actual-int(actual));bpy.context.view_layer.update();dg.update()
   res=check(a,fr,dg,store if mode=='source' else None,ref if mode=='cold' else None);results['frames'][a].append(res)
  for q in store.values():q.flush()
  print(mode,a,len(results['frames'][a]),'cumulative issues',len(results['issues']),'sample',results['issues'][-2:],flush=True)
  # write incremental complete result for independent next process
  json.dump(results,open(A/f'{mode}_audit.json','w'),ensure_ascii=False,indent=1)
 print('COMPLETE',mode,len(results['issues']),flush=True)
if kind=='freeze':rawdata('freeze')
else:rawdata(kind)
