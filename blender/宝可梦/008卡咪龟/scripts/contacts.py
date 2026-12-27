"""Pairwise evaluated-surface and attachment audit. Fixed rest-coordinate attachment zones,
tested across all integer and half frames of six clips. Diagnostics on anatomical joins only.
The short ink decals are conformal open patches and tested separately via surface distance."""
from pathlib import Path
import sys,os,itertools,json
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];dg=bpy.context.evaluated_depsgraph_get()
rigreset(r);s.frame_set(0)
parts={o.name:o for o in s.objects if o.parent==r and o.type=='MESH'}
shell=next(n for n in parts if n.startswith('Shell'));tail=next(n for n in parts if n.startswith('Tail'));head=next(n for n in parts if n.startswith('Head'));neck=next(n for n in parts if n.startswith('Neck'));ears=[n for n in parts if n.startswith('Ear.')];hands=[n for n in parts if n.startswith('Flipper')];feet=[n for n in parts if n.startswith('Foot.')];claws=[n for n in parts if n.startswith('Claw.')];fangs=[n for n in parts if n.startswith('Fang.')];paint=[n for n in parts if n.startswith(('Eye.','Cheek.','Nostril.'))]
solids=[shell,tail,head,neck]+ears+hands+feet+claws+fangs
def mesh(o):
 e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.reshape(-1,3);t=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3);e.to_mesh_clear();return v,t
rest={n:mesh(parts[n]) for n in solids};ct={n:v[t].mean(1) for n,(v,t) in rest.items()}
def bvh(v,t):return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
tr={n:bvh(*rest[n]) for n in solids}
pairs=list(itertools.combinations(solids,2))
def bounds(z):return [np.round(z.min(0),3).tolist(),np.round(z.max(0),3).tolist()]
hits={}
for a,b in pairs:
 q=tr[a].overlap(tr[b])
 if q:
  a1,b1=np.array(q).T;hits[a+' ↔ '+b]={'contacts':len(q),'bounds_a':bounds(ct[a][a1]),'bounds_b':bounds(ct[b][b1])}
(D/'reports'/'rest_contacts.json').write_text(json.dumps(hits,indent=2,ensure_ascii=False))
if os.getenv('INSPECT'):
 for k,v in hits.items():print(k,v)
 sys.exit(0)

# Relative zones are fixed once using *rest* triangles, not recalculated to excuse bad poses.
def sign(n):return 1 if (n.endswith('.L') or '.L.' in n) else -1
def allowed(a,b):
 A,B=ct[a],ct[b]
 ax,ay,az=A.T;bx,by,bz=B.T
 T=lambda q:np.ones(len(q),dtype=bool)
 # Pair order is stable from "solids" above. Required joints must remain connected.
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
rules={(a,b):allowed(a,b) for a,b in pairs};req={(a,b):[999999,0] for (a,b),(ma,mb,rqt,note) in rules.items() if rqt};viol={};details={}
def issue(n,k,a,b,num,pts=None):
 z=viol.setdefault(k,{'count':0,'samples':[],'example':[]});z['count']+=1
 if len(z['samples'])<40:z['samples'].append(n)
 if len(z['example'])<5:z['example'].append({'sample':n,'triangles':num,'centroids':pts})
deforms=[head,neck,tail]+ears+hands+feet
E={};strain={};ground={}
for n in deforms:
 v,t=rest[n];ee=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0);length=np.linalg.norm(v[ee[:,0]]-v[ee[:,1]],axis=1);keep=length>.0012;E[n]=(ee[keep],length[keep])

def check_self(n,v,t,tree,key):
 q=np.asarray(tree.overlap(tree),dtype=np.int32)
 if not q.size:return
 q=q[q[:,0]<q[:,1]];qa=t[q[:,0]];qb=t[q[:,1]]
 bad=q[~(qa[:,:,None]==qb[:,None,:]).any((1,2))]
 if len(bad):issue(key,'self:'+n,n,n,len(bad),[v[t[i]].mean(0).tolist() for i in bad[0]])
def check(key):
 dg.update();meshes={n:mesh(parts[n]) for n in solids};trees={n:bvh(*meshes[n]) for n in solids};bbs={n:(v.min(0),v.max(0)) for n,(v,t) in meshes.items()}
 for n in deforms:
  v,t=meshes[n];check_self(n,v,t,trees[n],key)
  ee,ref=E[n];ratio=np.linalg.norm(v[ee[:,0]]-v[ee[:,1]],axis=1)/ref
  vals=[float(ratio.min()),float(ratio.max())];rec=strain.setdefault(n,[1.,1.]);rec[0]=min(rec[0],vals[0]);rec[1]=max(rec[1],vals[1])
  if n!=head and (vals[0]<.22 or vals[1]>3.0):issue(key,'strain:'+n,n,n,1,vals)
  # Head's deliberately opening internal occluded mouth pocket can stretch; self-overlap remains forbidden.
 footmin=min(float(meshes[n][0][:,2].min()) for n in feet);cl=key.split(':')[0];rec=ground.setdefault(cl,[999.,-999.]);rec[0]=min(rec[0],footmin);rec[1]=max(rec[1],footmin)
 if cl!='presentation' and footmin<-.003:issue(key,'floor_penetration','feet','ground',1,[footmin])

 for a,b in pairs:
  low,hi=bbs[a];lb,hb=bbs[b];ma,mb,needed,note=rules[a,b]
  if ((hi<lb)|(hb<low)).any():obs=[]
  else:obs=trees[a].overlap(trees[b])
  if needed:
   req[a,b][0]=min(req[a,b][0],len(obs));req[a,b][1]=max(req[a,b][1],len(obs))
   if not obs:issue(key,'detach:'+a+' ↔ '+b,a,b,0)
  if obs:
   q=np.asarray(obs,dtype=np.int32);bad=q[~(ma[q[:,0]]&mb[q[:,1]])]
   if len(bad): issue(key,'unexpected:'+a+' ↔ '+b,a,b,len(bad),[ct[a][bad[0,0]].tolist(),ct[b][bad[0,1]].tolist()])
 # Skin-adhering markings are checked by evaluated nearest-surface distance,
 # including the iris patch disappearing below the closed eyelid.
 for n in paint:
  v,_=mesh(parts[n]);ds=[];above=[]
  for pos in v:
   p,norm,ix,d=trees[head].find_nearest(V(pos))
   if p is not None:
    ds.append(d);above.append((V(pos)-p).dot(norm))
  maxd=max(ds);maxout=max(above);old=details.setdefault(n,{'max_abs_distance_m':0.,'max_external_distance_m':0.});old['max_abs_distance_m']=max(old['max_abs_distance_m'],maxd);old['max_external_distance_m']=max(old['max_external_distance_m'],maxout)
  if maxd>.015 or maxout>.010:issue(key,'decal:'+n,n,head,1,[maxd,maxout])
def write(N):
 data={'method':'All pairs among 18 anatomical closed solids, evaluated exact triangle BVH; fixed rest-coordinate anatomical root zones; required positive surface contact; nonadjacent triangles of deforming solids tested, others rigid; decal distances, sampled frames (not continuous proof).','source_samples':N,'pair_count':len(pairs),'required_join_counts_min_max':{' ↔ '.join(k):v for k,v in req.items()},'attachment_zone_criteria':{' ↔ '.join(k):[v[3],v[2]] for k,v in rules.items() if v[2] or v[0].any()},'decal_distances':details,'edge_stretch_ratio_min_max':strain,'lowest_sole_m_min_max_by_clip':ground,'violations':viol,'passed':not viol}
 (D/'reports'/'contact_validation.json').write_text(json.dumps(data,indent=2,ensure_ascii=False));print('CONTACT RESULTS',N,{k:v['count'] for k,v in viol.items()},flush=True)
if os.getenv('REST_ONLY'):
 check('neutral');write(1);sys.exit(0)
num=0
for nm,end in SPECS.items():
 if os.getenv('CLIP_ONLY') and os.environ['CLIP_ONLY']!=nm:continue
 rigreset(r);r.animation_data.action=bpy.data.actions[nm]
 for f in range(2,2*end+1,2 if os.getenv('INTEGER_ONLY') else 1):
  s.frame_set(f//2,subframe=(f%2)/2);check(nm+':'+str(f/2));num+=1
 print('DONE',nm,num, {k:v['count'] for k,v in viol.items()},flush=True);write(num)
assert not viol
