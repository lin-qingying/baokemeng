"""Source and genuinely independent cold GLB evaluation of every action integer AND half frame;
all 21 rigid/deformed parts checked for nonadjacent self intersections, 210 cross-component
pairs, designated anatomical contact domains, continuous teeth/seal anchoring and actual soles."""
import bpy,numpy as np,os,sys,json,time,itertools,math,hashlib,struct
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'scripts'));from rig_common import *
T=D/'technical';cache=D/'work'/'点缓存';cache.mkdir(exist_ok=True);out=D/'reports'/'全动态';out.mkdir(exist_ok=True);mode=sys.argv[sys.argv.index('--')+1];cold=mode=='cold';early=os.getenv('EARLY','')!='';suffix='预检' if early else '全帧';goals=json.loads((T/'实际足底目标.json').read_text());spec=json.loads((T/'动作长度.json').read_text())
if not early:
 if cold:
  jb=json.loads((T/'导出权重与动作.json').read_text());idv=jb['model_sha256'];assert hashlib.sha256((D/'exports'/'model.glb').read_bytes()).hexdigest()==jb['glb_sha256']
 else:idv=hashlib.sha256((D/'model.blend').read_bytes()).hexdigest()
 cache=cache/idv;cache.mkdir(exist_ok=True)
 def stamped(name):
  return cache/(name+'.finished')
 def waitsrc(name):
  endtime=time.monotonic()+900
  while not stamped(name).exists():
   if time.monotonic()>endtime:raise TimeoutError('waiting on independently complete source point cache: '+name)
   time.sleep(2)
 if cold:waitsrc('Rest')
if cold:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=48;bpy.ops.import_scene.gltf(filepath=str(D/'exports'/'model.glb'),merge_vertices=False)
sc=bpy.context.scene;sc.render.fps=48 if cold else 24;dg=bpy.context.evaluated_depsgraph_get();r=bpy.data.objects['Creature.Rig'];allmeshes=[o for o in sc.objects if o.type=='MESH'];canonical=lambda nm:nm
if cold:
 raw=(D/'exports'/'model.glb').read_bytes();jl=struct.unpack_from('<I',raw,12)[0];gj=json.loads(raw[20:20+jl]);rawnames={n['name'] for n in gj['nodes'] if 'mesh' in n};assert len(rawnames)==21
 # Blender's importer fabricates a hidden bone-display Icosphere in glTF_not_exported plus empties
 # for skinned morph transform channels. Check the raw 21 source-ID-bearing mesh nodes explicitly;
 # never evade a geometric check by ignoring an unknown visible node.
 ignored=[o for o in allmeshes if not any(a.name.lower()=='_source_id' for a in o.data.attributes)]
 assert all(o.name not in rawnames and o.users_collection and all(c.name=='glTF_not_exported' and c.hide_render for c in o.users_collection) for o in ignored),[o.name for o in ignored]
 allmeshes=[o for o in allmeshes if o not in ignored];canonical=lambda nm:nm if nm in rawnames else nm[:-4] if nm.endswith('.001') and nm[:-4] in rawnames else nm
 assert {canonical(o.name) for o in allmeshes}==rawnames
objs=sorted(allmeshes,key=lambda o:canonical(o.name));assert len(objs)==21,[o.name for o in objs]
tags={o.name:canonical(o.name).split(' · ')[0] for o in objs};bytag={v:k for k,v in tags.items()};nodes=[r]+[o.data.shape_keys for o in objs if o.data.shape_keys];tracks={}
for o in nodes:
 ad=o.animation_data
 if not ad:continue
 tr={t.name:t.strips[0].action for t in ad.nla_tracks if t.strips}
 if tr:tracks[o.name]=tr
 for t in ad.nla_tracks:t.mute=True
 ad.action=None
if cold:
 (T/'冷导入动作对应.json').write_text(json.dumps({k:{n:a.name for n,a in di.items()} for k,di in tracks.items()},ensure_ascii=False,indent=2));assert all(n in tracks[r.name] for n in spec),tracks
else:r['blink_L']=r['blink_R']=0.;r['ik_fk']=1.
for b in r.pose.bones:b.matrix_basis=Matrix.Identity(4)
for o in nodes[1:]:
 for sk in o.key_blocks:sk.value=0
sc.frame_set(0);bpy.context.view_layer.update();dg.update()
def trimesh(p,f):return BVHTree.FromPolygons(p,f,all_triangles=True)
def sortedtri(ff):
 Q=np.sort(ff,axis=1);oo=np.lexsort((Q[:,2],Q[:,1],Q[:,0]));return Q[oo],oo
data={};bits={};hulls={};req=set();names=list(tags);pairlist=list(itertools.combinations(names,2));allowed={};errs=[];rows=[];maxrt=0.;mxsole=0.;mxxy=0.
for ob in objs:
 n=ob.name;u=tags[n];x=points(ob,dg);tri=triangles(ob,dg)
 if cold:
  me=ob.evaluated_get(dg).data;at=next(a for a in me.attributes if a.name.lower()=='_source_id');ids=np.empty(len(at.data),'f' if at.data_type=='FLOAT' else 'i');at.data.foreach_get('value',ids);ids=np.rint(ids).astype('i')
  sav=np.load(cache/(u+'_中立.npz'));srcx,srcf=sav['p'],sav['f'];A,ao=sortedtri(ids[tri]);B,bo=sortedtri(srcf);assert np.array_equal(A,B),(u,'fixed topology mismatch',A.shape,B.shape);ord=np.empty(len(tri),'i');ord[ao]=bo;xx=np.empty_like(srcx);xx[ids]=x;resterr=np.linalg.norm(x-srcx[ids],axis=1).max()
 else:
  ids=np.arange(len(x),dtype='i');ord=np.arange(len(tri),dtype='i');srcf=tri;xx=x;np.savez(cache/(u+'_中立.npz'),p=x,f=tri);resterr=0
 es=np.sort(np.r_[srcf[:,[0,1]],srcf[:,[1,2]],srcf[:,[0,2]]],axis=1);um,ct=np.unique(es,axis=0,return_counts=True);assert (ct==2).all(),(u,np.unique(ct,return_counts=True))
 data[n]={'o':ob,'tri':tri,'ids':ids,'ord':ord,'F':srcf,'X':xx,'rest_rt':float(resterr)};hulls[n]=trimesh(x,tri)
 if u=='Head':
  me=ob.evaluated_get(dg).data;ix=ob.vertex_groups['Jaw'].index;wv=np.array([next((z.weight for z in v.groups if z.group==ix),0.) for v in me.vertices]);buf=np.zeros(len(xx),'f');buf[ids]=wv;data[n]['jaww']=buf
def volume(p,f):
 # Signed tetra volumes about the centroid, double precision to remain translation invariant.
 t=p.astype('d')[f]-p.mean(0,dtype='d');return abs(float(np.einsum('ij,ij->',t[:,0],np.cross(t[:,1],t[:,2]))))/6.
for n,z in data.items():
 if tags[n] in ['Shell','ShellRim','Tail','Ear.L','Ear.R']:
  f=z['F'];kk=np.arange(len(f))[::3];z['rest_vol']=volume(z['X'],f);z['edge']=f[kk,:2];e=z['edge'];z['lens']=np.linalg.norm(z['X'][e[:,1]]-z['X'][e[:,0]],axis=1)
def pair(a,b):return tuple(sorted((bytag[a],bytag[b])))
# Required structural interfaces. Eye pigment may retract completely inside the sealed head at full blink;
# this is verified via interior socket depth, not failed over for being legitimately enclosed.
for a,b in [('Shell','ShellRim'),('Shell','Neck'),('Neck','Head'),('Shell','Tail')]+[('Shell',k+'.'+s) for s in 'LR' for k in ['Arm','Leg']]+[('Head',k+'.'+s) for s in 'LR' for k in ['Ear','Naris','CheekPigment','Eye','UpperLid','Fang']]:req.add(pair(a,b))
def ankey(a,b):return tags[a]+'~'+tags[b]
def make_zone(n,seen,rad):
 f=data[n]['F'];p=data[n]['X'];cent=p[f].mean(1);from scipy.spatial import cKDTree
 seeds=np.unique(seen);tree=cKDTree(cent[seeds]);dd=tree.query(cent,k=1)[0];return np.flatnonzero(dd<=rad)
if not cold:
 for a,b in pairlist:
  raw=hulls[a].overlap(hulls[b])
  if not raw:continue
  ij=np.asarray(raw,'i');ta,tb=tags[a],tags[b];md={}
  for j,n in enumerate([a,b]):
   ntag=tags[n];other=tags[b if j==0 else a]
   if ntag.startswith(('Eye.','UpperLid.')):rad=.014
   elif ntag.startswith('Fang.'):rad=.0028
   elif ntag=='Head' and other.startswith('Fang.'):rad=.0045
   elif ntag=='Head' and other.startswith(('Eye.','UpperLid.','Naris.','CheekPigment.')):rad=.019
   elif ntag=='Head' and other.startswith('Ear.'):rad=.019
   elif ntag.startswith('Ear.'):rad=.021
   elif ntag in ['Neck','Head'] and other in ['Head','Neck','Shell']:rad=.029
   elif ntag in ['Shell','ShellRim'] and other in ['Shell','ShellRim']:rad=.008
   else:rad=.038
   vv=make_zone(n,ij[:,j],rad)
   # Orbital socket legitimately receives the upper lid edge over the entire original eye footprint.
   if ntag=='Head' and other.startswith(('Eye.','UpperLid.')):
    ee=bytag['Eye.'+other.split('.')[-1]];pt=data[ee]['X'];hd=data[n]['X'][data[n]['F']].mean(1);xmin=pt.min(0)-[.014,.015,.007];xmax=pt.max(0)+[.012,.015,.007];vv=np.union1d(vv,np.flatnonzero(((hd>=xmin)&(hd<=xmax)).all(1)))
   if ntag.startswith('Eye.') and other=='Head':
    # A mobile eye cap is designed to slide completely into its OWN anatomical socket;
    # require every contact on the head side to lie strictly inside that side's orbital footprint.
    vv=np.arange(len(data[n]['F']))
   if ntag.startswith('UpperLid.') and other=='Head':rad=.025;vv=make_zone(n,ij[:,j],rad)
   if (ntag.startswith(('Arm.','Leg.')) and other in ['Shell','ShellRim']) or (other.startswith(('Arm.','Leg.')) and ntag in ['Shell','ShellRim']):
    # Additional swept motion of the *proximal* organic cuff immediately surrounding its own shoulder or hip.
    # Never allow the hands, feet, opposite limb, face or scenery against these anatomical surfaces.
    wide=make_zone(n,ij[:,j],.076);cent=data[n]['X'][data[n]['F']].mean(1);typ=ntag if ntag.startswith(('Arm.','Leg.')) else other;sg=1 if typ.endswith('L') else -1
    lo,hi=([.080,-.135,.389],[.282,.115,.555]) if typ.startswith('Arm.') else ([.075,-.093,.152],[.252,.130,.290])
    c=cent.copy();c[:,0]*=sg;vv=np.union1d(vv,np.intersect1d(wide,np.flatnonzero(((c>=lo)&(c<=hi)).all(1))))
   if (ntag=='Head' and other.startswith('Ear.')) or (ntag.startswith('Ear.') and other=='Head'):
    # At the thick temporal anchor only. Distal fin and face/eye contacts remain prohibited.
    cent=data[n]['X'][data[n]['F']].mean(1);sd=(other if other.startswith('Ear.') else ntag)[-1];ax=cent[:,0]*(1 if sd=='L' else -1);ok=(ax>.105)&(ax<.217)&(cent[:,1]>-.193)&(cent[:,1]<.025)&(cent[:,2]>.669)&(cent[:,2]<.786)
    vv=np.union1d(vv,np.intersect1d(make_zone(n,ij[:,j],.030),np.flatnonzero(ok)))
   if {ntag,other} in [{'Head','Shell'},{'Neck','Shell'}]:
    # Only the rear cranium / cervical plug meet the upper dorsal collar.
    cent=data[n]['X'][data[n]['F']].mean(1);xx,yy,zz=cent.T
    if ntag=='Head':ok=(abs(xx)<.130)&(yy>-.085)&(yy<.122)&(zz>.492)&(zz<.603)
    elif ntag=='Neck':ok=(abs(xx)<.069)&(yy>-.110)&(yy<.061)&(zz>.459)&(zz<.548)
    else:ok=(abs(xx)<.135)&(yy>-.143)&(yy<.115)&(zz>.482)&(zz<.628)
    vv=np.union1d(vv,np.intersect1d(make_zone(n,ij[:,j],.066),np.flatnonzero(ok)))
   if {ntag,other}=={'Shell','Tail'}:
    # Only the proximal stem (before either curl or tip), where the tail actually emerges from the small rear shell aperture.
    cent=data[n]['X'][data[n]['F']].mean(1);xx,yy,zz=cent.T
    if ntag=='Tail':ok=(xx>-.01)&(xx<.142)&(yy>.085)&(yy<.225)&(zz>.123)&(zz<.254)
    else:ok=(xx>-.033)&(xx<.155)&(yy>.115)&(yy<.239)&(zz>.145)&(zz<.29)
    vv=np.union1d(vv,np.intersect1d(make_zone(n,ij[:,j],.059),np.flatnonzero(ok)))
   if ntag.startswith('Eye.') and other.startswith('UpperLid.'):vv=np.arange(len(data[n]['F'])) # the eye may touch its own eyelid anywhere on the ocular surface only
   md[ntag]=vv.tolist()
  allowed[ankey(a,b)]=md
 assert all(ankey(a,b) in allowed for a,b in req),req; (T/'局部解剖接合面域.json').write_text(json.dumps(allowed,ensure_ascii=False,separators=(',',':')))
else:allowed=json.loads((T/'局部解剖接合面域.json').read_text())
from contact_spec_008 import verify as verify_predeclared_contacts
verify_predeclared_contacts(allowed)
for a,b in pairlist:
 key=ankey(a,b)
 if key in allowed:
  allowed[key]={tags[n]:np.isin(np.arange(len(data[n]['F'])),allowed[key][tags[n]]) for n in (a,b)}
def inside(bt,p):
 votes=0
 for vv in [(1.,.273,.415),(-.371,1.,.241),(.47,-.224,1.)]:
  v=np.asarray(vv);v/=np.linalg.norm(v);q=np.array(p);ct=0
  for _ in range(36):
   p0,no,ix,dd=bt.ray_cast(q,v)
   if p0 is None:break
   q=np.asarray(p0)+v*2e-7;ct+=1
  votes+=ct%2
 return votes>=2
rootpath=list(data);sources={};st=time.time()
def mark(act,fr,check,m):
 errs.append({'clip':act,'frame':fr,'check':check,**m})
def sample(act,fr):
 global maxrt,mxsole,mxxy
 timing=0 if act=='Rest' else ((fr-1)*2+offset if cold else fr);fpsample(sc,timing);bpy.context.view_layer.update();dg.update();xyz={};tree={};bounds={};selfsum=0;badcross=0;nreq=0;dentr={};contacts={};ground={};step=.0;maxfr=.0;tmarkers={};num=round((fr-1)*2) if act!='Rest' else 0
 for n,z in data.items():
  p=points(z['o'],dg);ids=z['ids'];tmp=np.empty_like(z['X']);tmp[ids]=p;xyz[n]=tmp;tr=z['tri'];tree[n]=trimesh(p,tr);bounds[n]=(p.min(0),p.max(0));f=z['F']
  if not cold:
   if act!='Rest' and not early:sources[n][num]=tmp
  else:
   if act=='Rest':err=z['rest_rt']
   else:err=np.linalg.norm(p-sources[n][num][ids],axis=1).max()
   maxfr=max(maxfr,float(err));maxrt=max(maxrt,float(err))
   if err>.00015:mark(act,fr,'冷回读顶点偏差',{'part':tags[n],'mm':float(err*1000)})
  h=np.asarray(tree[n].overlap(tree[n]),'i').reshape(-1,2);h=h[h[:,0]<h[:,1]]
  if len(h):
   a,b=h.T;ft=ids[tr];h=h[~(ft[a,:,None]==ft[b,None,:]).any((1,2))]
  if len(h):
   selfsum+=len(h);mark(act,fr,'非相邻自交',{'part':tags[n],'count':len(h),'examples':[[int(z['ord'][i]),int(z['ord'][j])] for i,j in h[:4]]})
 for a,b in pairlist:
  key=ankey(a,b);A,B=bounds[a],bounds[b];ij=[] if np.any(A[1]<B[0]) or np.any(B[1]<A[0]) else tree[a].overlap(tree[b]);c=len(ij)
  if not c and key not in allowed:
   for inner,outer in [(a,b),(b,a)]:
    ci,co=bounds[inner],bounds[outer]
    if np.all(ci[0]>=co[0]) and np.all(ci[1]<=co[1]) and inside(tree[outer],xyz[inner][0]):badcross+=1;mark(act,fr,'禁区完全包含',{'pair':key,'enclosed':tags[inner]})
  if c:
   contacts[key]=c
   if key not in allowed:badcross+=c;mark(act,fr,'禁区互穿',{'pair':key,'count':c})
   else:
    ij=np.array(ij,'i');ii=data[a]['ord'][ij[:,0]];jj=data[b]['ord'][ij[:,1]];v=(allowed[key][tags[a]][ii]&allowed[key][tags[b]][jj]);bad=int((~v).sum())
    if bad:badcross+=bad;mark(act,fr,'连接域外穿插',{'pair':key,'count':bad,'examples':np.c_[ii[~v],jj[~v]][:4].tolist()})
    if (tags[a].startswith('Fang.') and tags[b]=='Head') or (tags[b].startswith('Fang.') and tags[a]=='Head'):
     hn=a if tags[a]=='Head' else b;ht=ii if hn==a else jj;jw=data[hn]['jaww'][data[hn]['F'][ht]].mean(1);jr=int((jw>.11).sum())
     if jr:mark(act,fr,'牙冠擦碰真实下唇',{'pair':key,'count':jr,'max_jaw_weight':float(jw.max())})
  elif (a,b) in req:
   tag=tags[a] if tags[a]!='Head' else tags[b];nn=a if tags[a]!='Head' else b;enclosed=False
   if tag.startswith(('Eye.','UpperLid.','Naris.','CheekPigment.')):
    ph=xyz[nn];site=ph.mean(0);hh=bytag['Head'];near=tree[hh].find_nearest(site);enclosed=inside(tree[hh],site) and near[3]<.012
   if not enclosed:mark(act,fr,'必需连接脱离',{'pair':key})
   else:contacts[key]='closed socket'
  if (a,b) in req and key in contacts:nreq+=1
 for sd in 'LR':
  k=bytag['Leg.'+sd];pv=xyz[k];rest=data[k]['X'];ids=np.flatnonzero(rest[:,2]<rest[:,2].min()+.00125);z0=float(pv[:,2].min());xy=pv[ids].mean(0)[:2]
  if act=='Rest':goal=np.r_[rest[ids].mean(0)[:2],0]
  else:goal=np.asarray(goals[act][num]['target'][sd])
  exy=float(np.linalg.norm(xy-goal[:2]));ez=float(abs(z0-goal[2]));mxsole=max(mxsole,ez);mxxy=max(mxxy,exy);ground[sd]=[float(xy[0]),float(xy[1]),z0,float(goal[2]),exy,ez]
  if z0<-.00016 or ez>.00028 or exy>.00030:mark(act,fr,'真实足底位移',{'side':sd,'z':z0,'target_z':float(goal[2]),'xy_mm':exy*1000,'z_error_mm':ez*1000})
  fa=bytag['Fang.'+sd];hf=bytag['Head'];p0=data[fa]['X'];test=np.flatnonzero(p0[:,2]>p0[:,2].max()-.004);probe=xyz[fa][test].mean(0);ok=inside(tree[hf],probe);dentr[sd]=ok
  if not ok:mark(act,fr,'上牙根脱离头体',{'side':sd})
 if any(b[0][2]<-.00016 for b in bounds.values()):mark(act,fr,'整体穿地',{'min_z':min(float(b[0][2]) for b in bounds.values())})
 tissue={};shape={}
 for n,z in data.items():
  if 'rest_vol' in z:
   x=xyz[n];e=z['edge'];lens=np.linalg.norm(x[e[:,1]]-x[e[:,0]],axis=1);valid=z['lens']>1e-6;ratio=lens[valid]/z['lens'][valid];vol=volume(x,z['F'])/z['rest_vol'];tissue[tags[n]]={'volume_ratio':vol,'edge_length_ratio_p01_p99':[float(a) for a in np.percentile(ratio,[1,99])]}
   if tags[n] in ('Shell','ShellRim') and abs(vol-1.)>1e-4:mark(act,fr,'硬甲不应软塌',{'part':tags[n],'volume_ratio':vol})
   if not .85<vol<1.15:mark(act,fr,'立体附肢体积异常',{'part':tags[n],'volume_ratio':vol})
 for sd in 'LR':
  eo=data[bytag['Eye.'+sd]]['o'];kv=eo.data.shape_keys.key_blocks['合睑.'+sd].value;shape[sd]=float(kv)
  if kv>.975:
   v=xyz[bytag['Eye.'+sd]][::9];signed=[]
   for pt in v:
    near,normal,idx,d=tree[bytag['Head']].find_nearest(pt);signed.append(float((pt-np.array(near))@np.array(normal)))
   shape[sd+'_visible_coloured_samples']=int(sum(x>.0001 for x in signed))
   if shape[sd+'_visible_coloured_samples']:mark(act,fr,'完成闭眼仍有虹膜暴露',{'side':sd,'max_mm':max(signed)*1000,'weight':float(kv)})
 rows.append(dict(tissue=tissue,blink=shape,action=act,frame=float(fr),self=selfsum,forbidden=badcross,required=nreq,rt_mm=maxfr*1000,feet=ground,dental=dentr,contacts=contacts))
for o in objs:
 if o.data.shape_keys and cold and o.data.shape_keys.name not in tracks:raise AssertionError(('missing morph animation NLA',o.name))
# Determine the importer's actual integer frame origin from action keys; no guessed +/-1 frame.
offset=float(tracks[r.name]['Idle'].frame_range[0]) if cold else 0
sample('Rest',0)
if not early and not cold:stamped('Rest').write_text(idv)
for clip in (os.environ.get('CLIP_ORDER','').split(',') if os.environ.get('CLIP_ORDER') else list(spec)):
 end=spec[clip]
 if early and clip not in ['Idle','Run','Walk','Jump','Attack','Hit','Face']:continue
 if cold:
  for ob in nodes:
   if ob.name in tracks:ob.animation_data.action=tracks[ob.name][clip]
 else:r.animation_data.action=bpy.data.actions[clip]
 if not early and cold:waitsrc(clip)
 for n,dd in data.items():
  if not early or cold:
   fname=cache/(tags[n]+'_'+clip+'.npy');sources[n]=np.load(fname,mmap_mode='r') if cold else np.lib.format.open_memmap(fname,mode='w+',dtype='float32',shape=(2*(end-1)+1,len(dd['X']),3))
 sel=[1+(end-1)*x for x in (.0,.25,.5,.75,1)] if early else [1+j*.5 for j in range(2*(end-1)+1)]
 for fr in sel:sample(clip,round(fr*2)*.5)
 if not early and not cold:
  for mm in sources.values():mm.flush()
  stamped(clip).write_text(idv)
 print('AUDIT',mode,clip,len(rows),'issues',len(errs),'time',round(time.time()-st,1),flush=True)
 (out/(mode+'-'+suffix+'-发现.json')).write_text(json.dumps(errs,ensure_ascii=False,indent=1))
(out/(mode+'-'+suffix+'-逐帧.json')).write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')))
rep={'version':idv if not early else 'development','source':mode,'scope':suffix,'samples':len(rows),'meshes':len(data),'pairs_checked_every_sample':len(pairlist),'required_connections':len(req),'errors':len(errs),'max_cold_deviation_mm':maxrt*1000,'max_sole_z_vs_goal_mm':mxsole*1000,'max_planar_plant_vs_goal_mm':mxxy*1000,'time_seconds':time.time()-st,'unintended_self_pairs_total':sum(x['self'] for x in rows),'unintended_cross_pairs_total':sum(x['forbidden'] for x in rows)}
(out/(mode+'-'+suffix+'-摘要.json')).write_text(json.dumps(rep,ensure_ascii=False,indent=2));print('RESULT',rep,flush=True)

if errs and not early:raise RuntimeError(f'{mode}: {len(errs)} actual findings in exhaustive audit; no GO')
