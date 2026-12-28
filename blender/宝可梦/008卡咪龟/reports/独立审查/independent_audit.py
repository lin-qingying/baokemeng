"""Independent read-only examination of 008's actual source and GLB, source-canonical
identity and all 21 closed surfaces over every integer/half frame. All writes are
outside the candidate. Any proximity warnings are retained for anatomical review."""
import bpy,sys,math,json,itertools,hashlib,struct,time,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'008_new'/'终审候选'
mode=sys.argv[-1];cold=mode=='cold'
raw=(P/'exports'/'model.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);rawn={n['name'] for n in g['nodes'] if 'mesh' in n}
assert len(rawn)==21
if cold:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=48;bpy.ops.import_scene.gltf(filepath=str(P/'exports'/'model.glb'),merge_vertices=False)
else:bpy.ops.wm.open_mainfile(filepath=str(P/'model.blend'))
s=bpy.context.scene;s.render.fps=48 if cold else 24;r=bpy.data.objects['Creature.Rig'];d=bpy.context.evaluated_depsgraph_get()
obs={}
for o in s.objects:
 if o.type!='MESH':continue
 if cold:
  if not any(a.name.lower()=='_source_id' for a in o.data.attributes):
   assert all(c.name=='glTF_not_exported' and c.hide_render for c in o.users_collection),(o.name,'unknown object')
   continue
  nm=o.name if o.name in rawn else o.name[:-4] if o.name.endswith('.001') and o.name[:-4] in rawn else o.name
  assert nm in rawn
 else:nm=o.name
 tag=nm.split(' · ')[0];obs[tag]=o
assert len(obs)==21
names=sorted(obs);pairs=list(itertools.combinations(names,2))
# Cold import keeps shape-key animation tracks on individual key datablocks.
nodes=[r]+[o.data.shape_keys for o in obs.values() if o.data.shape_keys]
tracks={}
for ob in nodes:
 if ob.animation_data:
  tracks[ob.name]={t.name:t.strips[0].action for t in ob.animation_data.nla_tracks if t.strips}
  for t in ob.animation_data.nla_tracks:t.mute=True
  ob.animation_data.action=None
for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
for k in ('blink_L','blink_R','ik_fk'):
 if k in r:r[k]=1. if k=='ik_fk' else 0.
for ob in nodes[1:]:
 for key in ob.key_blocks:key.value=0.
s.frame_set(0);r.update_tag();bpy.context.view_layer.update();d.update()
def geo(o):
 ev=o.evaluated_get(d);m=ev.data
 x=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',x);x=x.reshape(-1,3);M=np.array(ev.matrix_world,dtype=np.float32)
 return x@M[:3,:3].T+M[:3,3]
def tris(o):
 m=o.evaluated_get(d).data;m.calc_loop_triangles();f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',f);return f.reshape(-1,3)
def bv(p,f):return BVHTree.FromPolygons(p,f,all_triangles=True)
def ov(a,b):return np.array(a.overlap(b),dtype=np.int32).reshape(-1,2)
def inside(bt,v):
 votes=0
 for ray0 in ([.521,.317,.662],[.142,-.973,.221],[.803,.592,-.065]):
  ray=Vector(ray0).normalized();p=Vector(v);count=0
  for _ in range(48):
   h,_,_,_=bt.ray_cast(p,ray)
   if h is None:break
   count+=1;p=h+ray*2e-7
  votes+=count%2
 return votes>=2
def signed(bt,p):
 q,n,idx,dd=bt.find_nearest(Vector(p));return (Vector(p)-q).dot(n)
def kd(points):
 t=KDTree(len(points))
 for i,x in enumerate(points):t.insert(Vector(x),i)
 t.balance();return t
def volume(p,f):
 x=p.astype('d')[f]-p.mean(0,dtype='d');return float(np.einsum('ij,ij->',x[:,0],np.cross(x[:,1],x[:,2]))/6)
def frame(action,f):
 if action=='Rest':
  tt=0.
 elif cold:
  tt=(f-1)*2+float(tracks[r.name][action].frame_range[0])
 else:tt=f
 # Both source rig and its driven shape keys are evaluated. Runtime shapes carry separate NLA tracks.
 s.frame_set(math.floor(tt),subframe=tt%1);bpy.context.view_layer.update();d.update()
data={};results={'mode':mode,'source_sha256':hashlib.sha256((P/'model.blend').read_bytes()).hexdigest(),'glb_sha256':hashlib.sha256(raw).hexdigest(),'root':np.array(r.matrix_world).tolist(),'bones':len(r.data.bones),'deforming':sum(b.use_deform for b in r.data.bones),'unit': [s.unit_settings.system,s.unit_settings.scale_length],'objects':{},'issues':[],'domain_warnings':[],'frames':{},'neutral_contacts':{}}
for tag,o in obs.items():
 x=geo(o);f=tris(o);m=o.evaluated_get(d).data
 if cold:
  attr=next(a for a in m.attributes if a.name.lower()=='_source_id');out=np.zeros(len(attr.data),dtype='f' if attr.data_type=='FLOAT' else 'i');attr.data.foreach_get('value',out);ids=np.rint(out).astype(np.int32)
 else:ids=np.arange(len(x),dtype=np.int32)
 assert np.array_equal(np.unique(ids),np.arange(ids.max()+1))
 xx=np.empty((ids.max()+1,3),np.float32);xx[ids]=x
 assert np.max(np.linalg.norm(xx[ids]-x,axis=1))<.000001
 uf=ids[f];t=np.sort(uf,axis=1);order=np.lexsort((t[:,2],t[:,1],t[:,0]));t=t[order]
 E=np.vstack([uf[:,[0,1]],uf[:,[1,2]],uf[:,[2,0]]]);es=np.sort(E,axis=1);edge,ct=np.unique(es,axis=0,return_counts=True);assert np.all(ct==2),(tag,'closed side degree')
 # Check directional consistency by balancing the directed edge count.
 _,ii=np.unique(es,axis=0,return_inverse=True);w=np.bincount(ii,weights=np.where(E[:,0]<E[:,1],1,-1));assert np.all(w==0),(tag,'edge orientation')
 if not cold:
  np.savez(A/('neutral_'+tag+'.npz'),x=xx,f=uf)
 else:
  z=np.load(A/('neutral_'+tag+'.npz'));ff=np.sort(z['f'],axis=1);ff=ff[np.lexsort((ff[:,2],ff[:,1],ff[:,0]))];assert np.array_equal(t,ff),(tag,'triangle correspondence');assert np.max(np.linalg.norm(xx-z['x'],axis=1))<.00001
 ws=[]
 for v in m.vertices:
  z=[float(w.weight) for w in v.groups if w.weight>1e-7]
  assert len(z)>0 and (not cold or len(z)<=4),(tag,v.index,z)
  ws.append([len(z),sum(z),sum(sorted(z,reverse=True)[4:])])
 ws=np.array(ws)
 assert abs(ws[:,1]-1).max()<1e-5,(tag,'weight sum')
 shapes=[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []
 cent=x[f].mean(1);jaw=None
 if tag=='Head':
  vg=o.vertex_groups.get('Jaw');jaw=np.array([sum(w.weight for w in v.groups if w.group==vg.index) for v in m.vertices],np.float32)
 data[tag]={'o':o,'x':x,'stat':xx,'ids':ids,'f':f,'uf':uf,'tree':bv(x,f),'cent':cent,'Jaw':jaw,'vol':volume(xx,uf)}
 results['objects'][tag]={'canonical':len(xx),'points':len(x),'triangles':len(f),'shape_keys':shapes,'max_weights':int(ws[:,0].max()),'max_weight_error':float(abs(ws[:,1]-1).max()),'points_above_four':int((ws[:,0]>4).sum()),'max_extra_weight':float(ws[:,2].max()),'signed_volume_m3':data[tag]['vol']}
all0=np.vstack([q['stat'] for q in data.values()]);results['bounds']=[all0.min(0).tolist(),all0.max(0).tolist()]
results['stand_area_centers']={}
soleidx={};feet={}
for sd in 'LR':
 q=data['Leg.'+sd];x=q['stat'];soleidx[sd]=np.flatnonzero(x[:,2]<x[:,2].min()+.00125);feet[sd]=q
 f=q['uf'];pp=x[f];pp=pp[pp[:,:,2].max(1)<.0008];area=np.abs(np.cross(pp[:,1]-pp[:,0],pp[:,2]-pp[:,0])[:,2]);results['stand_area_centers'][sd]=np.average(pp.mean(1),axis=0,weights=area).tolist()
# Exact allowable relationships by anatomy, not assumed full-mesh exemptions.
def pair(a,b):return tuple(sorted((a,b)))
required=set(pair(*x) for x in [('Shell','ShellRim'),('Shell','Neck'),('Neck','Head'),('Shell','Tail')]+[('Shell',t+'.'+s) for t in ('Arm','Leg') for s in 'LR']+[('Head',t+'.'+s) for t in ('Ear','Naris','CheekPigment','Eye','UpperLid','Fang') for s in 'LR'])
allowed_pairs=required|{pair('Shell','Head')}|set(pair('ShellRim',t+'.'+s) for t in ('Arm','Leg') for s in 'LR')|set(pair('Eye.'+st,'UpperLid.'+st) for st in 'LR')
domains={}
for a,b in pairs:
 x=ov(data[a]['tree'],data[b]['tree'])
 if len(x):
  results['neutral_contacts'][a+'~'+b]=len(x)
  assert (a,b) in allowed_pairs,('unexpected rest contacts',a,b)
  domains[(a,b)]={}
  for j,(n,other) in enumerate([(a,b),(b,a)]):
   q=data[n];cent=q['cent'];seed=np.unique(x[:,j]);tree=kd(cent[seed])
   # Independent proxy for local anatomical domain: distance to actual neutral interface plus specific own socket.
   dd=np.array([tree.find(Vector(v))[2] for v in cent],np.float32)
   domain=dd<=.035
   if {n,other}=={'Shell','ShellRim'}:domain=dd<=.009
   if 'Fang.' in n or 'Fang.' in other:
    domain=dd<(.0045 if n=='Head' else .0030)
   if n=='Head' and other.startswith(('Eye.','UpperLid.')):
    ep=data['Eye.'+other[-1]]['stat'];sg=1 if other.endswith('L') else -1
    lo=ep.min(0)-[.016,.016,.009];hi=ep.max(0)+[.016,.016,.009];domain|=((cent>=lo)&(cent<=hi)).all(1)&(cent[:,0]*sg>0)
   if n.startswith('Eye.') and other in ['Head','UpperLid.'+n[-1]]:domain=np.ones(len(cent),bool)
   if n.startswith('UpperLid.') and other in ['Head','Eye.'+n[-1]]:domain=dd<=.028
   if n=='Head' and other.startswith(('Naris.','CheekPigment.')) or other=='Head' and n.startswith(('Naris.','CheekPigment.')):domain=dd<=.020
   if n.startswith('Ear.') or other.startswith('Ear.'):domain=dd<=.030
   if {n,other} in ({'Head','Shell'},{'Neck','Shell'},{'Neck','Head'}):domain=dd<=.069
   if {n,other}=={'Tail','Shell'}:domain=dd<=.060
   if ((n.startswith(('Arm.','Leg.')) and other in ['Shell','ShellRim']) or (other.startswith(('Arm.','Leg.')) and n in ['Shell','ShellRim'])):
    tag=n if n.startswith(('Arm.','Leg.')) else other;sg=1 if tag.endswith('L') else -1;c=cent.copy();c[:,0]*=sg
    if tag.startswith('Arm.'):lo,hi=[.055,-.16,.365],[.305,.135,.58]
    else:lo,hi=[.055,-.115,.13],[.275,.155,.31]
    domain=(dd<=.039)|((dd<=.081)&((c>=lo)&(c<=hi)).all(1))
   domains[(a,b)][n]=domain
 assert (a,b) not in required or len(x),('missing required neutral',a,b)
print('loaded',mode,'objects',len(data),'pairs',len(pairs),'rest contacts',len(domains),flush=True)
# Dental witness roots selected from actual embedded crown surface, for every frame.
dental={}
for sd in 'LR':
 n='Fang.'+sd;q=data[n];ds=np.array([signed(data['Head']['tree'],v) for v in q['stat']]);ix=np.argsort(ds)[:24];dental[sd]=ix[::3]
# Source caches only for comparing independent cold fixed-point animation exactly.
def issue(act,f,kind,**info):results['issues'].append({'action':act,'frame':f,'type':kind,**info})
def check(act,f,ref=None,store=None):
 frame(act,f)
 xyz={};can={};trees={};bounds={};err=0.;row={'f':f,'roundtrip_mm':0.,'foot':{},'volume_ratios':{},'contact_count':0}
 for n,q in data.items():
  x=geo(q['o']);assert np.isfinite(x).all();u=q['ids'];cx=np.empty_like(q['stat']);cx[u]=x;xyz[n]=x;can[n]=cx
  if store is not None:store[n][round(2*(f-1))]=cx
  if ref is not None:
   er=float(np.max(np.linalg.norm(x-ref[n][round(2*(f-1))][u],axis=1))*1000);err=max(err,er)
   if er>.15:issue(act,f,'roundtrip',part=n,mm=er)
  tb=bv(x,q['f']);trees[n]=tb;bounds[n]=(x.min(0),x.max(0))
  hh=ov(tb,tb);hh=hh[hh[:,0]<hh[:,1]]
  if len(hh):
   uu=q['uf'];i,j=hh.T;cr=hh[~np.any(uu[i,:,None]==uu[j,None,:],axis=(1,2))]
   if len(cr):issue(act,f,'nonadjacent_self',part=n,count=len(cr),example=cr[0].tolist())
  if n in ('Shell','ShellRim','Tail','Ear.L','Ear.R'):
   rat=volume(cx,q['uf'])/q['vol'];row['volume_ratios'][n]=rat
   if n in ('Shell','ShellRim') and abs(rat-1)>.0001:issue(act,f,'rigid_shell_volume',part=n,ratio=rat)
   if abs(rat-1)>.15:issue(act,f,'unwanted_volume_change',part=n,ratio=rat)
 row['roundtrip_mm']=err
 for a,b in pairs:
  A,B=bounds[a],bounds[b]
  xy=ov(trees[a],trees[b]) if not(np.any(A[1]<B[0]) or np.any(B[1]<A[0])) else np.empty((0,2),np.int32)
  if len(xy):
   row['contact_count']+=1
   if (a,b) not in allowed_pairs:
    issue(act,f,'forbidden_pair',pair=[a,b],count=len(xy));continue
   if (a,b) not in domains:
    issue(act,f,'unexpected_new_contact',pair=[a,b],count=len(xy));continue
   aa=domains[(a,b)][a][xy[:,0]];bb=domains[(a,b)][b][xy[:,1]];bad=~(aa&bb)
   if bad.any():
    results['domain_warnings'].append({'action':act,'frame':f,'pair':[a,b],'count':int(bad.sum()),'side_a':int((~aa).sum()),'side_b':int((~bb).sum()),'first_faces':xy[bad][:3].tolist()})
   if a.startswith('Fang.') and b=='Head' or b.startswith('Fang.') and a=='Head':
    i=0 if a=='Head' else 1;head=data['Head'];jw=head['Jaw'][head['f'][xy[:,i]]].mean(1)
    if np.any(jw>.11):issue(act,f,'fang_lower_lip_contact',pair=[a,b],count=int((jw>.11).sum()),max_jaw=float(jw.max()))
  elif (a,b) in required:
   n=b if a=='Head' else a if b=='Head' else None
   if n is not None and n.startswith(('Eye.','UpperLid.','Naris.','CheekPigment.')):
    pts=can[n];tp=pts.mean(0);hh=trees['Head'];ok=inside(hh,tp) and hh.find_nearest(tp)[3]<.012
    if not ok:issue(act,f,'required_connection_lost',pair=[a,b])
   else:issue(act,f,'required_connection_lost',pair=[a,b])
  elif (a,b) not in allowed_pairs:
   for inner,outer in [(a,b),(b,a)]:
    lo,hi=bounds[inner];ol,oh=bounds[outer]
    if np.all(lo>=ol) and np.all(hi<=oh) and inside(trees[outer],can[inner][0]):issue(act,f,'forbidden_containment',pair=[inner,outer])
 for sd in 'LR':
  n='Leg.'+sd;x=can[n];z=float(x[:,2].min());marker=x[soleidx[sd]].mean(0);row['foot'][sd]={'z':z,'plant':marker.tolist()}
  if z<-.0002:issue(act,f,'foot_below_ground',side=sd,mm=z*1000)
  fn='Fang.'+sd;w=can[fn][dental[sd]];dep=[signed(trees['Head'],v)*1000 for v in w];inside_n=sum(inside(trees['Head'],v) for v in w)
  if inside_n<3:issue(act,f,'tooth_root_outside',side=sd,inside=inside_n,max_signed=min(dep))
  # Inspect actual closed eye cap (the facial key is allowed, size or species morph is not).
  o=obs['Eye.'+sd];sk=o.data.shape_keys
  if sk:
   value=float(sk.key_blocks['合睑.'+sd].value);row['foot'][sd]['blink']=value
   if value>.975:
    cap=can['Eye.'+sd][::5];sp=np.array([signed(trees['Head'],p) for p in cap]);outside=int((sp>.0001).sum())
    if outside:issue(act,f,'exposed_iris_at_closed_eye',side=sd,count=outside,max_mm=float(sp.max()*1000))
 return row
# Rest source/cold checks are independent of animation.
results['rest']=check('Rest',0)
expected={'Idle':25,'Walk':25,'Run':19,'Jump':27,'Attack':25,'Hit':19,'Face':33}
for act,end in expected.items():
 if cold:
  for o in nodes:
   assert o.name in tracks and act in tracks[o.name],(o.name,act)
   o.animation_data.action=tracks[o.name][act]
 else:
  r.animation_data.action=bpy.data.actions[act]
 ref={};store={}
 if cold:
  deadline=time.monotonic()+900
  while True:
   try:
    done=act in json.load(open(A/'source_audit.json'))['frames']
   except (OSError,ValueError):done=False
   if done:break
   if time.monotonic()>deadline:raise TimeoutError('source cache waiting '+act)
   time.sleep(2)
 for n,q in data.items():
  p=A/f'{act}_{n}.npy'
  if cold:ref[n]=np.load(p,mmap_mode='r')
  else:store[n]=np.lib.format.open_memmap(p,mode='w+',dtype=np.float32,shape=(2*end-1,len(q['stat']),3))
 rows=[]
 for i in range(2*end-1):
  f=1+i/2;rows.append(check(act,f,ref if cold else None,store if not cold else None))
 results['frames'][act]=rows
 for z in store.values():z.flush()
 json.dump(results,open(A/(mode+'_audit.json'),'w'),ensure_ascii=False,indent=1)
 print(mode,act,len(rows),'issues',len(results['issues']),'domain warnings',len(results['domain_warnings']),flush=True)
print('DONE',mode,sum(len(q) for q in results['frames'].values())+1,len(results['issues']),len(results['domain_warnings']),flush=True)
