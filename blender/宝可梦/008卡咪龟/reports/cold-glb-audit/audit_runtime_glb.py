"""Cold GLB-only audit. Blender factory state -> import actual glTF indexed triangles.
No model.blend, no source vertices, no triangulation or remesh. Identical V2 source zones,
actual fixed triangles, logical within-object neutral coincidences for adjacency only.
Usage:
  blender -b -t 2 --python-exit-code 7 -P audit_runtime_glb.py -- /absolute/wartortle.glb /absolute/runtime_contact_validation.json
"""
import bpy,sys,json,hashlib,struct,itertools
import numpy as np
from pathlib import Path
from mathutils import Vector as V,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
SPECS={'Idle':49,'Walk':33,'Run':25,'Jump':35,'Attack':29,'Hit':25}
arg=sys.argv[sys.argv.index('--')+1:];assert len(arg)==2
GLB,OUT=map(Path,arg);raw=GLB.read_bytes();sha=hashlib.sha256(raw).hexdigest()
assert raw[:4]==b'glTF';length=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+length])
# Audit importer fidelity against the actual raw mesh primitives. glTF mode 4 is GL_TRIANGLES,
# the fixed indices in that buffer are the only connectivity allowed here.
access=g['accessors'];raw_counts={}
for nd in g['nodes']:
 if 'mesh' not in nd:continue
 msh=g['meshes'][nd['mesh']];prims=msh['primitives']
 assert all(p.get('mode',4)==4 and 'indices' in p for p in prims)
 raw_counts[nd['name']]=sum(access[p['indices']]['count']//3 for p in prims)
assert len(raw_counts)==24
# Independent clean startup. 48 fps preserves the imported half-sample time axis;
# no Blender source asset is opened, loaded, evaluated or used for the triangles.
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.fps=48
bpy.ops.import_scene.gltf(filepath=str(GLB));s=bpy.context.scene
r=next(o for o in s.objects if o.type=='ARMATURE')
parts={}
for o in s.objects:
 if o.type!='MESH' or o.parent!=r:continue
 nm=o.name
 if nm not in raw_counts and nm.endswith(' · cage') and nm.removesuffix(' · cage') in raw_counts:nm=nm.removesuffix(' · cage')
 if nm not in raw_counts and nm.rsplit('.',1)[0] in raw_counts:nm=nm.rsplit('.',1)[0]
 assert nm in raw_counts and nm not in parts,(nm,sorted(raw_counts))
 parts[nm]=o
assert set(parts)==set(raw_counts)
ids=[r]+[o.data.shape_keys for o in parts.values() if o.data.shape_keys]
assert all(x.animation_data for x in ids)
assert len(ids)==3
def neutral():
 for x in ids:
  x.animation_data.action=None
  for tr in x.animation_data.nla_tracks:tr.mute=True
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 for o in parts.values():
  if o.data.shape_keys:
   for k in o.data.shape_keys.key_blocks:k.value=0
 s.frame_set(0);bpy.context.view_layer.update()
neutral();dg=bpy.context.evaluated_depsgraph_get()
def mesh(o):
 e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
 assert all(len(p.vertices)==3 for p in m.polygons),'Importer changed triangle faces'
 v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.reshape(-1,3)
 # Actual evaluated world-space Blender coordinates after glTF reorientation.
 T=np.asarray(e.matrix_world,dtype=np.float64);v=(v@T[:3,:3].T+T[:3,3]).astype('f')
 t=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3)
 e.to_mesh_clear();return v,t
rest={n:mesh(o) for n,o in parts.items()}
assert all(len(t)==raw_counts[n] for n,(_,t) in rest.items()),[(n,len(t),raw_counts[n]) for n,(_,t) in rest.items()]
assert sum(len(t) for _,t in rest.values())==sum(raw_counts.values())
assert all(np.isfinite(v).all() for v,t in rest.values())
def bounds(z):return [np.round(z.min(0),6).tolist(),np.round(z.max(0),6).tolist()]
allp=np.vstack([v for v,t in rest.values()]);bb=bounds(allp);assert abs(bb[0][2])<1e-5 and abs(bb[1][2]-1)<1e-5
shell=next(n for n in parts if n.startswith('Shell'));tail=next(n for n in parts if n.startswith('Tail'));head=next(n for n in parts if n.startswith('Head'));neck=next(n for n in parts if n.startswith('Neck'))
ears=sorted(n for n in parts if n.startswith('Ear.'));hands=sorted(n for n in parts if n.startswith('Flipper'));feet=sorted(n for n in parts if n.startswith('Foot.'));claws=sorted(n for n in parts if n.startswith('Claw.'));fangs=sorted(n for n in parts if n.startswith('Fang.'));paint=sorted(n for n in parts if n.startswith(('Eye.','Cheek.','Nostril.')))
solids=[shell,tail,head,neck]+ears+hands+feet+claws+fangs;assert len(solids)==18 and len(paint)==6
ct={n:v[t].mean(1) for n,(v,t) in rest.items()};pairs=list(itertools.combinations(solids,2));assert len(pairs)==153
# Index equivalence is *only* a topological adjacency classifier. Triangle BVHs never use
# welded, averaged or moved coordinates. Exact duplicates are collapsed by np.unique,
# then submicron near-equal neutral points by DSU in a KDTree. Check group diameter.
EPS_REST=2.5e-7
EPS_DYNAMIC=2e-6
equiv={};splitinfo={};logical_tri={};duplicates={}
for n,(v,t) in rest.items():
 vv,inv=np.unique(v,axis=0,return_inverse=True);parent=np.arange(len(vv),dtype=np.int32)
 def find(i):
  while parent[i]!=i:
   parent[i]=parent[parent[i]];i=int(parent[i])
  return i
 kd=KDTree(len(vv))
 for i,x in enumerate(vv):kd.insert(x,i)
 kd.balance()
 for i,x in enumerate(vv):
  for co,j,ds in kd.find_range(x,EPS_REST):
   if j<=i:continue
   a,b=find(i),find(j)
   if a!=b:parent[max(a,b)]=min(a,b)
 root=np.asarray([find(i) for i in range(len(vv))],dtype=np.int32)
 _,logical=np.unique(root[inv],return_inverse=True)
 count=np.bincount(logical)
 representatives=np.full(len(count),len(v),dtype=np.int32);np.minimum.at(representatives,logical,np.arange(len(v),dtype=np.int32))
 group_rep=representatives[logical];dd=np.linalg.norm(v-v[group_rep],axis=1)
 # No chain-merging ambiguity: all members are within the stated rest epsilon.
 assert dd.max()<=EPS_REST*1.015+1e-10,(n,float(dd.max()))
 logical_tri[n]=logical[t];equiv[n]=logical
 group_idx=np.nonzero(count[logical]>1)[0];duplicates[n]=(group_idx,group_rep[group_idx])
 # For this closed object, the reconstructed logical mesh really is closed
 # (two incidences per unordered edge), except unused UV/alpha sheets which are open.
 lt=logical_tri[n]
 deg=int(np.count_nonzero((lt[:,0]==lt[:,1])|(lt[:,1]==lt[:,2])|(lt[:,2]==lt[:,0])))
 e=np.sort(np.concatenate([lt[:,(0,1)],lt[:,(1,2)],lt[:,(2,0)]]),axis=1)
 _,edge_counts=np.unique(e,axis=0,return_counts=True);bound=int(np.count_nonzero(edge_counts==1));nonmanifold=int(np.count_nonzero(edge_counts>2))
 if n in solids:assert deg==0 and bound==0 and nonmanifold==0,(n,deg,bound,nonmanifold)
 splitinfo[n]={'fixed_triangles':len(t),'raw_accessor_triangles':raw_counts[n],'imported_vertices':len(v),'neutral_unique_logical_vertices':len(count),'duplicate_vertex_copies':len(v)-len(count),'max_group_size':int(count.max()),'max_neutral_rep_distance_m':float(dd.max()),'degenerate_logical_triangles':deg,'logical_boundary_edges':bound,'logical_nonmanifold_edges':nonmanifold,'max_dynamic_duplicate_distance_m':0.,'max_dynamic_duplicate_sample':None}
# These are the exact same world-space, neutral-triangle centroid zones in the V2 SOURCE.
# Nothing about them is recomputed at a posed frame, and no thresholds have been widened.
def sign(n):return 1 if (n.endswith('.L') or '.L.' in n) else -1
def allowed(a,b):
 A,B=ct[a],ct[b]
 ax,ay,az=A.T;bx,by,bz=B.T
 T=lambda q:np.ones(len(q),dtype=bool)
 if a==shell and b==tail:return ((abs(ax)<.15)&(ay>.09)&(az<.345),(by>.07)&(bz<.345),True,'尾基穿过后下缘')
 if a==shell and b==head:return ((abs(ax)<.20)&(ay>-.14)&(az>.440),(by>-.135)&(bz<.660),False,'颈后/头下靠近壳前上，不允许脸部埋入')
 if a==shell and b==neck:return ((abs(ax)<.20)&(az>.383),T(B),True,'颈体与壳开口连续')
 if a==shell and b in hands:return ((ax*sign(b)>.065)&(az>.350)&(az<.620),(bx*sign(b)<.265),True,'短臂近端附着')
 if a==shell and b in feet:return ((ax*sign(b)>.05)&(az<.33),(bz>.115),True,'髋部附着')
 if a==head and b==neck:return ((abs(ax)<.18)&(az<.655),T(B),True,'颌后与颈体附着')
 if a==head and b in ears:return ((ax*sign(b)>.095)&(az>.655),(bz<.825),True,'耳根与颅体附着')
 if a==neck and b in hands:return ((ax*sign(b)>.055)&(az<.565),(bx*sign(b)<.234),True,'蓝色肩带与前肢肌肤连接')
 if a==head and b in fangs:return ((ax*sign(b)>.06)&(ay<-.115)&(az>.472)&(az<.640),T(B),True,'上颌牙根')
 if a in hands and b in claws and sign(a)==sign(b):return ((ax*sign(a)>.258),T(B),True,'三枚腕端短爪，齿根植入掌')
 return (np.zeros(len(A),bool),np.zeros(len(B),bool),False,'非解剖附着，禁止交错')
rules={(a,b):allowed(a,b) for a,b in pairs};req={(a,b):[999999,0] for (a,b),(ma,mb,rqt,note) in rules.items() if rqt};assert len(req)==19
viol={};details={};ground={};strain={};stamps={};clipcounts={}
def issue(key,kind,count,evidence=None):
 q=viol.setdefault(kind,{'count':0,'samples':[],'examples':[]});q['count']+=1;q['samples'].append(key)
 if len(q['examples'])<12:q['examples'].append({'sample':key,'triangle_pairs_or_count':int(count),'detail':evidence})
 if q['count']==1:print('FIRST_VIOLATION',key,kind,count,evidence,flush=True)
def bvh(v,t):return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
deforms=[head,neck,tail]+ears+hands+feet
# Retain source edge-strain threshold using fixed *logical* GLB edges; GLB diagonal
# edges genuinely present in the runtime triangle topology are accounted for.
E={}
for n in deforms:
 v,t=rest[n];e=np.unique(np.sort(np.concatenate([t[:,(0,1)],t[:,(1,2)],t[:,(2,0)]]),axis=1),axis=0)
 length=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1);keep=length>.0012;E[n]=(e[keep],length[keep])
def self_check(n,v,t,tree,key):
 obs=np.asarray(tree.overlap(tree),dtype=np.int32)
 if not obs.size:return
 obs=obs[obs[:,0]<obs[:,1]];lt=logical_tri[n]
 a=lt[obs[:,0]];b=lt[obs[:,1]]
 bad=obs[~(a[:,:,None]==b[:,None,:]).any((1,2))]
 if len(bad):
  k=bad[0];issue(key,'self:'+n,len(bad),{'fixed_imported_triangles':k.tolist(),'logical_vertex_ids':[lt[i].tolist() for i in k],'neutral_centroids':[ct[n][i].tolist() for i in k],'posed_centroids':[v[t[i]].mean(0).tolist() for i in k]})
def check(key,frame):
 dg.update();meshes={n:mesh(o) for n,o in parts.items()}
 for n,(v,t) in meshes.items():
  assert np.array_equal(t,rest[n][1]),(n,key,'FIXED_TRIANGLES_CHANGED')
  if not np.isfinite(v).all():issue(key,'nonfinite:'+n,1)
  ia,ib=duplicates[n]
  if ia.size:
   ds=np.linalg.norm(v[ia]-v[ib],axis=1);i=int(ds.argmax());mx=float(ds[i]);rec=splitinfo[n]
   if mx>rec['max_dynamic_duplicate_distance_m']:
    rec['max_dynamic_duplicate_distance_m']=mx;rec['max_dynamic_duplicate_sample']=key
   if mx>EPS_DYNAMIC:issue(key,'split_drift:'+n,int(np.count_nonzero(ds>EPS_DYNAMIC)),{'vertex_pair':[int(ia[i]),int(ib[i])],'distance_m':mx})
 trees={n:bvh(*meshes[n]) for n in solids};bbox={n:(meshes[n][0].min(0),meshes[n][0].max(0)) for n in solids}
 # ALL 18 closed components, not just the nine blend-skinned pieces.
 for n in solids:self_check(n,*meshes[n],trees[n],key)
 for n in deforms:
  v,t=meshes[n];ee,ref=E[n];ratio=np.linalg.norm(v[ee[:,0]]-v[ee[:,1]],axis=1)/ref;lo,hi=float(ratio.min()),float(ratio.max());rec=strain.setdefault(n,[1.,1.]);rec[0]=min(rec[0],lo);rec[1]=max(rec[1],hi)
  if n!=head and (lo<.22 or hi>3.):issue(key,'strain:'+n,1,[lo,hi])
 for a,b in pairs:
  low,hi=bbox[a];lb,hb=bbox[b];ma,mb,needed,note=rules[a,b]
  obs=[] if ((hi<lb)|(hb<low)).any() else trees[a].overlap(trees[b])
  if needed:
   req[a,b][0]=min(req[a,b][0],len(obs));req[a,b][1]=max(req[a,b][1],len(obs))
   if not obs:issue(key,'detach:'+a+' ↔ '+b,0)
  if obs:
   obs=np.asarray(obs,dtype=np.int32);bad=obs[~(ma[obs[:,0]]&mb[obs[:,1]])]
   if len(bad):
    i,j=bad[0];va,ta=meshes[a];vb,tb=meshes[b]
    issue(key,'unexpected:'+a+' ↔ '+b,len(bad),{'fixed_triangles':[int(i),int(j)],'neutral_centroids':[ct[a][i].tolist(),ct[b][j].tolist()],'posed_centroids':[va[ta[i]].mean(0).tolist(),vb[tb[j]].mean(0).tolist()]})
 # Same independent decal surface checks, feet-ground measure and thresholds.
 for n in paint:
  v,_=meshes[n];ds=[];external=[]
  for pos in v:
   p,norm,ix,d=trees[head].find_nearest(V(pos))
   if p is not None:ds.append(d);external.append((V(pos)-p).dot(norm))
  maxd=max(ds);maxout=max(external);rec=details.setdefault(n,{'max_abs_distance_m':0.,'max_external_distance_m':0.});rec['max_abs_distance_m']=max(rec['max_abs_distance_m'],maxd);rec['max_external_distance_m']=max(rec['max_external_distance_m'],maxout)
  if maxd>.015 or maxout>.010:issue(key,'decal:'+n,1,[maxd,maxout])
 footmin=min(float(meshes[n][0][:,2].min()) for n in feet);cl=key.split(':')[0];rc=ground.setdefault(cl,[999.,-999.]);rc[0]=min(rc[0],footmin);rc[1]=max(rc[1],footmin)
 if footmin<-.003:issue(key,'floor_penetration',1,[footmin])
 stamps[key]=int(frame)
def write():
 rpt={'artifact':GLB.name,'glb_sha256':sha,'glb_bytes':len(raw),'cold_open':'Blender factory empty -> GLB only, no .blend loaded. No triangulate, merge or remesh. Actual imported indexed-triangle connectivity checked unchanged at every sample.','runtime_fps':48,'expected_source_samples':386,'runtime_samples':len(stamps)-('neutral' in stamps),'neutral_tested':'neutral' in stamps,'clips_completed':clipcounts,'time_alignment':'source frame f -> imported action first frame + 2*(f-1), 24 fps source -> 48 fps runtime. Both shape-key strips activated separately.','neutral_bbox_m':bb,'raw_glb_triangle_count':sum(raw_counts.values()),'import_triangle_count':sum(len(t) for _,t in rest.values()),'fixed_triangle_counts_by_mesh':raw_counts,'logical_adjacency':'Neutral within-object coincidence only: exact coordinates then DSU <= 0.25 µm, group representative distance verified. Actual un-welded evaluated positions and fixed triangles fed to BVH. Adjacent iff triangles share a logical vertex. Every duplicate checked in every pose.','neutral_duplicate_epsilon_m':EPS_REST,'dynamic_duplicate_epsilon_m':EPS_DYNAMIC,'split_meshes':splitinfo,'closed_solids_per_frame':len(solids),'self_pairs_checked_samples':len(stamps)*len(solids),'component_pairs_per_frame':len(pairs),'cross_pair_sample_checks':len(stamps)*len(pairs),'required_attachment_pairs':len(req),'required_attachment_sample_checks':len(stamps)*len(req),'required_join_counts_min_max':{' ↔ '.join(k):v for k,v in req.items()},'attachment_zone_criteria':{' ↔ '.join(k):[v[3],v[2]] for k,v in rules.items() if v[2] or v[0].any()},'decal_distances':details,'edge_stretch_ratio_min_max':strain,'lowest_sole_m_min_max_by_clip':ground,'runtime_frames':stamps,'violations':viol,'passed':len(stamps)==387 and not viol}
 OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(rpt,indent=2,ensure_ascii=False));print('REAL_GLB_CONTACTS',len(stamps)-('neutral' in stamps),{k:v['count'] for k,v in viol.items()},flush=True)
print('OPEN',GLB,sha,'triangles',sum(raw_counts.values()),'vertices',sum(len(v) for v,t in rest.values()),'split copies',sum(q['duplicate_vertex_copies'] for q in splitinfo.values()),flush=True)
check('neutral',0);write()
for nm,N in SPECS.items():
 neutral()
 for x in ids:
  tr=next(t for t in x.animation_data.nla_tracks if t.name==nm);assert len(tr.strips)==1
  x.animation_data.action=tr.strips[0].action
 offs=r.animation_data.action.frame_range[0]
 assert abs((r.animation_data.action.frame_range[1]-offs)-2*(N-1))<1e-4
 for k in range(2*N-1):
  f=int(round(offs+k));s.frame_set(f);check(nm+':'+str(1+k/2),f)
 clipcounts[nm]=2*N-1;print('DONE',nm,clipcounts[nm],flush=True);write()
assert len(stamps)==387
assert not viol,'Actual imported fixed triangles do not satisfy contact gate; read runtime report.'
