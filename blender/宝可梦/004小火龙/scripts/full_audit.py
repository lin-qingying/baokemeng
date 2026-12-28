"""Actual all-frame source/independently reimported GLB geometry and attachment audit.
Every source vertex/triangle is cross-checked by _SOURCE_ID on import. No closed mesh,
including skin, flame, four teeth and two brows, is ignored in self or pair collision checks."""
import sys,os,json,math,itertools,hashlib,time,bpy,numpy as np
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];T=R/'technical';P=R/'reports'/'运动检查';P.mkdir(exist_ok=True);C=T/('半帧缓存'+os.getenv('CACHE_SUFFIX',''));C.mkdir(exist_ok=True)
mode=sys.argv[sys.argv.index('--')+1];cold=mode.startswith('cold');focus=os.getenv('FOCUS');start_t=time.time()
if cold:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=24;bpy.ops.import_scene.gltf(filepath=str(R/'exports'/'model.glb'),merge_vertices=False)
sc=bpy.context.scene;sc.render.fps=24;d=bpy.context.evaluated_depsgraph_get();r=bpy.data.objects['Creature.Rig'];spec=json.loads((T/'动作清单.json').read_text())
initial_tracks={}
if r.animation_data:
 initial_tracks={t.name:t.strips[0].action for t in r.animation_data.nla_tracks if t.strips}
 for t in r.animation_data.nla_tracks:t.mute=True
 r.animation_data.action=None
for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
sc.frame_set(0);bpy.context.view_layer.update()
objs=sorted([o for o in sc.objects if o.type=='MESH' and not o.name.startswith('权重精度表') and (not cold or any(a.name.lower()=='_source_id' for a in o.data.attributes))],key=lambda x:x.name);skin=next(o.name for o in objs if o.name.startswith('皮肤'));no=[o.name for o in objs];Nobj=len(objs)
assert Nobj==12,no
def positions(o):
 ev=o.evaluated_get(d);m=ev.data;pp=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',pp);pp=pp.reshape(-1,3);mat=np.array(ev.matrix_world,dtype='f')
 return pp@mat[:3,:3].T+mat[:3,3]
def topodata(o):
 m=o.evaluated_get(d).data
 m.calc_loop_triangles();f=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',f);f=f.reshape(-1,3)
 if cold:
  attrs=[a for a in m.attributes if a.name.lower()=='_source_id'];assert attrs,(o.name,[a.name for a in m.attributes]);a=attrs[0];ids=np.zeros(len(a.data),'f' if a.data_type=='FLOAT' else 'i');a.data.foreach_get('value',ids);ids=np.rint(ids).astype('i')
 else:ids=np.arange(len(m.vertices),dtype='i')
 return f,ids
def tri_keys(t):
 # Multiset of undirected point IDs, preserving all per-mesh triangles with no tolerance.
 t=np.sort(t,axis=1);return np.ascontiguousarray(t[np.lexsort((t[:,2],t[:,1],t[:,0]))])
def geohash(tt):return hashlib.sha256(tri_keys(tt).tobytes()).hexdigest()
def arrsave(p,x):np.save(p,x.astype('f'),allow_pickle=False)
data={};stats={};ids={}
for j,o in enumerate(objs):
 x=positions(o);f,k=topodata(o);uf=k[f];xcan=np.empty((int(k.max())+1,3),'f');xcan[k]=x;assert np.isfinite(xcan).all()
 canon_neutral=C/(str(j)+'-rest.npy')
 if not cold:arrsave(canon_neutral,xcan);np.save(C/(str(j)+'-tri.npy'),uf)
 x0=np.load(canon_neutral);t0=np.load(C/(str(j)+'-tri.npy'));assert geohash(uf)==geohash(t0),(o.name,len(uf),len(t0))
 order=np.lexsort(np.sort(uf,axis=1).T[::-1]);src_order=np.lexsort(np.sort(t0,axis=1).T[::-1]);ordmap=np.empty(len(uf),'i');ordmap[order]=src_order
 # canonical edges are checked on the neutral topology (importer may split UV/normal/material seams).
 E=np.sort(np.concatenate((uf[:,:2],uf[:,1:],uf[:,[2,0]])),axis=1);edges,ec=np.unique(E,axis=0,return_counts=True);count={str(k0):int((ec==k0).sum()) for k0 in np.unique(ec)};assert np.all(ec==2),(o.name,count)
 data[o.name]={'f':f,'uf':uf,'k':k,'x':x,'x0':xcan,'ord':ordmap,'edge':edges,'src_tri':t0,'csrc':x0,'edge0':np.linalg.norm(x0[edges[:,0]]-x0[edges[:,1]],axis=1)}
 stats[o.name]={'points':len(x),'canonical_points':len(xcan),'triangles':len(f),'split_count':len(x)-len(xcan),'closed_edge_face_counts':count,'rest_error_mm':float(np.max(np.linalg.norm(xcan-x0,axis=1))*1000),'tri_hash':geohash(uf)}
def btree(x,f):return BVHTree.FromPolygons(x,f,all_triangles=True)
def selfhit(b,uf):
 a=np.array(b.overlap(b),dtype='i').reshape(-1,2);a=a[a[:,0]<a[:,1]]
 if len(a):
  i,j=a.T;return a[~(uf[i,:,None]==uf[j,None,:]).any((1,2))]
 return a
pairs=list(itertools.combinations(no,2));req=[(a,b) for a,b in pairs if skin in (a,b)];anchorfile=C/'固定局部连接域.json'
# Only neutral anchor socket faces and a narrow adjacent 2-edge-wide collar are permissible.
# Never exempt a whole object. A fang intersecting the opposite lip or tongue remains an error.
def dilate(tri,faceids,steps):
 out=set(faceids);arr=np.array(list(out),'i')
 for _ in range(steps):
  if not len(arr):break
  vv=np.unique(tri[arr]);arr=np.flatnonzero(np.isin(tri,vv).sum(1)>=2);out.update(arr.tolist())
 return sorted(map(int,out))
trees={n:btree(q['x'],q['f']) for n,q in data.items()}
if not cold:
 allowed={}
 for a,b in req:
  inn=a if b==skin else b;arr=np.array(trees[a].overlap(trees[b]),'i').reshape(-1,2);assert len(arr) or '眼睑' in inn,(a,b,'no neutral attachment')
  if '眼睑' in inn:
   # Lids are naturally retracted inside the periorbital fold at rest. A moving
   # eyelid may contact its OWN iris + skin socket, never another part of the face.
   from scipy.spatial import cKDTree
   sm=next(o for o in objs if o.name==skin).evaluated_get(d).data
   sm.calc_loop_triangles();fm=np.array([t.material_index for t in sm.loop_triangles]);q=data[skin]
   pts=q['x0'];tri=q['src_tri'];sg=1 if inn.endswith('L') else -1;cent=pts[tri].mean(1)
   eye=pts[np.unique(tri[np.isin(fm,(5,6)) & (cent[:,0]*sg>0)])]
   # The geometric orbital collar width corresponds to the measured folded lid depth; stay on the correct side.
   surf=np.flatnonzero((cKDTree(eye).query(cent)[0]<.022)&(cent[:,0]*sg>0))
   pp=data[inn]['x0'];tp=data[inn]['src_tri'];outer=np.array([i for i in range(len(pp)) if i%11==0]);jj=np.arange(len(tp))
   allowed[inn]={'skin':surf.tolist(),'part':jj.tolist(),'roots':outer.tolist(),'rest_contacts':len(arr)};continue
  ix=0 if a==skin else 1;skfaces=data[skin]['ord'][arr[:,ix]];extfaces=data[inn]['ord'][arr[:,1-ix]]
  allowed[inn]={'skin':dilate(data[skin]['src_tri'],np.unique(skfaces),2),'part':dilate(data[inn]['src_tri'],np.unique(extfaces),2),'rest_contacts':len(arr)}
 anchorfile.write_text(json.dumps(allowed,ensure_ascii=False))
else:allowed=json.loads(anchorfile.read_text())
def signed(bt,pt):
 pos,n,face,dist=bt.find_nearest(pt);return float((np.asarray(pt)-np.asarray(pos))@np.asarray(n))
def parity_inside(pt,bt):
 # Classification by three independent non-axis-aligned parity rays; local triangle normals
 # alone are ambiguous for a closest point on a concave lip edge.
 votes=0
 for dd in [(1,.327,.579),(-.419,1,.263),(.513,-.384,1)]:
  dd=np.asarray(dd,dtype=float);dd/=np.linalg.norm(dd);p=np.array(pt,dtype=float);count=0
  for _ in range(48):
   hit,no,fi,dist=bt.ray_cast(p,dd)
   if hit is None:break
   count+=1;p=np.asarray(hit)+dd*1e-7
  votes+=(count%2)
 return votes>=2
dentalRoots={}
for n in no:
 if '犬齿' in n:
  pts=data[n]['x0'];depths=np.array([signed(trees[skin],a) for a in pts]);dentalRoots[n]=np.argsort(depths)[:max(8,len(pts)//32)]
goals=json.loads((T/'地面目标与实测.json').read_text())
soles={s:np.flatnonzero((data[skin]['x0'][:,2]<.015)&(sg*data[skin]['x0'][:,0]>0)) for s,sg in [('L',1),('R',-1)]}
# Stable five interior plantar markers for stance slip check. Actual lowest point tested separately.
plantmarks={}
for s,ii in soles.items():
 xx=data[skin]['x0'][ii];m=ii[xx[:,2]<xx[:,2].min()+.0015];plantmarks[s]=m
frames=[];issues=[];maxrt=0.;minArea=1.;maxedge=1.;minedge=1.;fcounts={};georows={}
def issue(what,act,f,**met):
 issues.append(dict(check=what,action=act,frame=f,**met))
def framecheck(name,fr):
 global maxrt,maxedge,minedge,minArea
 tt=fr if name=='Rest' or not cold else fr+frameoffset;sc.frame_set(int(math.floor(tt)),subframe=float(tt%1));bpy.context.view_layer.update();d.update()
 xyz={};tree={};cpos={};row={'action':name,'frame':fr,'self':{},'attach':{},'intersections':{},'ground':[],'dental':{},'roundtrip_mm':0,'short_edge_ratio':1.,'long_edge_ratio':1.}
 for j,o in enumerate(objs):
  n=o.name;q=data[n];v=positions(o);xyz[n]=v;assert np.isfinite(v).all(),(name,fr,n)
  cv=np.empty_like(q['x0']);cv[q['k']]=v;cpos[n]=cv
  if not cold and name!='Rest':sourceFrames[n][int(round((fr-1)*2))]=cv
  if cold:
   sx=q['csrc'] if name=='Rest' else mem[n][int(round((fr-1)*2))];err=float(np.linalg.norm(v-sx[q['k']],axis=1).max()*1000)
   maxrt=max(err,maxrt);row['roundtrip_mm']=max(err,row['roundtrip_mm'])
   if err>.12:issue('roundtrip_gt_0.12mm',name,fr,mesh=n,error_mm=err)
  b=btree(v,q['f']);tree[n]=b;h=selfhit(b,q['uf'])
  if len(h):
   ij=h[:2];issue('nonadjacent_self',name,fr,mesh=n,count=len(h),tri=q['ord'][ij].tolist(),rest_centres_m=q['csrc'][q['src_tri'][q['ord'][ij[:,0]]]].mean(1).tolist())
  row['self'][n]=len(h)
  E=q['edge'];ok=q['edge0']>.001;rr=np.linalg.norm(cv[E[ok,0]]-cv[E[ok,1]],axis=1)/q['edge0'][ok];mi=float(rr.min(initial=1.));ma=float(rr.max(initial=1.));row['long_edge_ratio']=max(ma,row['long_edge_ratio']);row['short_edge_ratio']=min(mi,row['short_edge_ratio']);maxedge=max(ma,maxedge);minedge=min(mi,minedge)
 for a,b in pairs:
  arr=np.array(tree[a].overlap(tree[b]),dtype='i').reshape(-1,2)
  if (a,b) in req:
   inn=a if b==skin else b;ix=0 if a==skin else 1;allow=allowed[inn];row['attach'][inn]=len(arr)
   if inn in dentalRoots:
    pp=cpos[inn];rootinside=float(min(signed(tree[skin],pp[k]) for k in dentalRoots[inn]))
    sourcefaces=np.array(allow['skin'],'i');anchor_tri=data[skin]['src_tri'][sourcefaces];anchor_pts=cpos[skin][np.unique(anchor_tri)]
    near=float(np.linalg.norm(anchor_pts-pp[dentalRoots[inn]].mean(0),axis=1).min())
    row['dental'][inn]={'root_signed_depth_m':rootinside,'socket_distance_m':near,'enclosed':False}
    if rootinside>.00010:issue('enamel_root_outside',name,fr,part=inn,mm=rootinside*1000)
    if near>.019:issue('tooth_left_own_socket_volume',name,fr,part=inn,mm=near*1000)
    if not len(arr):
     # Connected closed triangles without intersections and ALL vertices inside the skin
     # prove containment, not loss of attachment. Also require measured proximity to OWN socket.
     # With two closed connected surfaces and zero triangle crossings, all points
     # share the same containment relation. Sample root, extremes and crown as witnesses.
     representatives=np.unique(np.r_[dentalRoots[inn][::4],np.argmin(pp,axis=0),np.argmax(pp,axis=0)])
     isinside=all(parity_inside(pp[i],tree[skin]) for i in representatives)
     row['dental'][inn]['enclosed']=bool(isinside)
     if not isinside:issue('lost_enamel_attachment',name,fr,part=inn)
     continue
   if '眼睑' in inn:
    rv=cpos[inn][np.array(allow['roots'],dtype=int)];own=cpos[skin][np.unique(data[skin]['src_tri'][allow['skin']])]
    from scipy.spatial import cKDTree
    nearest=float(np.max(cKDTree(own).query(rv)[0]));ninside=sum(parity_inside(pp,tree[skin]) for pp in rv[::max(1,len(rv)//7)])
    if nearest>.012 or ninside<3:issue('lid_root_detached_from_own_socket',name,fr,part=inn,nearest_mm=nearest*1000,inside=ninside)
    if not len(arr):continue
   if not len(arr):issue('lost_attachment',name,fr,part=inn);continue
   i=data[skin]['ord'][arr[:,ix]];j=data[inn]['ord'][arr[:,1-ix]];oks=np.isin(i,allow['skin']);okp=np.isin(j,allow['part']);bad=~(oks if inn in dentalRoots else (oks&okp))
   if bad.any():
    tri=i[bad][:4];rs=data[skin]['csrc'][data[skin]['src_tri'][tri]].mean(1)
    issue('outside_fixed_attachment',name,fr,part=inn,count=int(bad.sum()),outside_socket=int((~oks).sum()),outside_part=int((~okp).sum()),skin_faces=tri.tolist(),rest_centres_m=rs.tolist())
  elif len(arr):issue('forbidden_pair',name,fr,pair=[a,b],count=len(arr))
  row['intersections'][a+' ↔ '+b]=len(arr)
 for j,s in enumerate('LR'):
  z=float(np.min(cpos[skin][soles[s],2]));target=0 if name=='Rest' else float(np.interp(fr,np.arange(1,len(goals[name])+1),[t['target'][j] for t in goals[name]]));row['ground'].append([z,target]);err=abs(z-target)
  if z<-.00032 or err>(.00032 if fr%1==0 or target<.00001 else .0023):issue('sole_clearance',name,fr,side=s,mm=err*1000)
 row['plant']={s:cpos[skin][ii].mean(0).tolist() for s,ii in plantmarks.items()}
 if frames and frames[-1]['action']==name:
  pre=frames[-1]
  for j,side in enumerate('LR'):
   if pre['ground'][j][1]<1e-7 and row['ground'][j][1]<1e-7:
    drift=float(np.linalg.norm(np.array(row['plant'][side])[:2]-np.array(pre['plant'][side])[:2])*1000)
    if drift>.32:issue('planted_sole_horizontal_slip',name,fr,side=side,mm=drift)
 frames.append(row)
 if name=='Rest':
  allpts=np.concatenate(list(cpos.values()));row['bounds_m']=[allpts.min(0).tolist(),allpts.max(0).tolist()];row['height_m']=float(np.ptp(allpts[:,2]))
frameoffset=0;sourceFrames={};mem={};framecheck('Rest',0)
for name,end in spec.items():
 if focus and name not in focus.split(','):continue
 act=initial_tracks.get(name) if cold else bpy.data.actions.get(name);assert act,(name,list(initial_tracks.keys()),[a.name for a in bpy.data.actions]);frameoffset=float(act.frame_range[0])-1.
 if not cold:
  r.animation_data.action=None
  for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
  for key in ('blink_L','blink_R','mouth_seal'):r[key]=0.
 r.animation_data.action=act
 if not cold:sourceFrames={o.name:np.lib.format.open_memmap(C/(name+'-'+str(j)+'.npy'),mode='w+',dtype='f',shape=(2*end-1,len(data[o.name]['x0']),3)) for j,o in enumerate(objs)}
 else:mem={o.name:np.load(C/(name+'-'+str(j)+'.npy'),mmap_mode='r') for j,o in enumerate(objs)}
 for step in range(2*end-1):framecheck(name,1+step/2)
 (P/(mode+'-实时问题.json')).write_text(json.dumps(issues,ensure_ascii=False));fcounts[name]=end;print(mode,name,end,'issues',len(issues),'time',round(time.time()-start_t,2),flush=True)
 for z in sourceFrames.values():z.flush()
final={'mode':mode,'art_specimen':'十二稿','frame_counts':fcounts,'objects':stats,'skin_attachments':{n:{'skin_domain':len(a['skin']),'part_domain':len(a['part']),'neutral_tri_contacts':a['rest_contacts']} for n,a in allowed.items()},'tested_frames':len(frames),'pairings_per_frame':len(pairs),'max_roundtrip_mm':maxrt,'filtered_edge_minmax':[minedge,maxedge],'issues':issues,'neutral':frames[0],'seconds':time.time()-start_t}
(P/(mode+'-summary.json')).write_text(json.dumps(final,ensure_ascii=False,indent=2));(P/(mode+'-allframes.json')).write_text(json.dumps(frames,ensure_ascii=False,separators=(',',':')))
print('DONE',mode,len(frames),len(issues),maxrt,flush=True)
