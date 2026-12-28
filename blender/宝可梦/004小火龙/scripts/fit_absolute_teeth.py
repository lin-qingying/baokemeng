"""Fit four rigid enamel anchors to ACTUAL moving gum triangles in their own original sockets.
No lateral contact exemptions. Full closure buries the enamel rather than scaling it."""
import bpy,numpy as np,json,math,os,time
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];T=R/'technical';sc=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];s=next(o for o in sc.objects if o.name.startswith('皮肤'));obs=[o for o in sc.objects if '犬齿' in o.name];dg=bpy.context.evaluated_depsgraph_get()
def get(o):
 m=o.evaluated_get(dg).data;m.calc_loop_triangles();v=np.array([v.co[:] for v in m.vertices]);f=np.array([t.vertices[:] for t in m.loop_triangles]);ma=np.array([t.material_index for t in m.loop_triangles]);return v,f,ma
def tr(v,f):return BVHTree.FromPolygons(v,f,all_triangles=True)
def ind(pt,b):
 h,no,fi,d=b.find_nearest(pt);return np.dot(pt-np.asarray(h),np.asarray(no))<0
def setk(k):
 r['mouth_seal']=float(k);r.update_tag();bpy.context.view_layer.update();dg.update()
setk(0);v0,f,ma=get(s);bt=tr(v0,f);data={};out={};start=time.time()
for o in obs:
 x,y,_=get(o);c=np.array(bt.overlap(tr(x,y)),dtype=int);assert len(c);ids=np.unique(c[:,0]);allowed=ids.copy()
 for _ in range(2):allowed=np.unique(np.r_[allowed,np.flatnonzero(np.isin(f,np.unique(f[allowed])).sum(1)>=2)])
 allowed=allowed[np.isin(ma[allowed],np.unique(ma[ids]))];al=np.zeros(len(f),bool);al[allowed]=True;anchor=np.unique(f[ids]);anc=v0[anchor].mean(0);depths=[]
 for pt in x:
  hit,n,_,dist=bt.find_nearest(pt);depths.append(float((pt-np.asarray(hit))@np.asarray(n)))
 roots=np.argsort(depths)[:max(7,len(x)//35)];rep=np.unique(np.r_[roots[::3],np.argmin(x,axis=0),np.argmax(x,axis=0),len(x)//2])
 data[o.name]=(x,y,al,anchor,anc,roots,rep);out[o.name]=[[0.,0.,0.,0.]]
for sign,levels in [(-1,int(os.getenv('NEG','17'))),(1,int(os.getenv('POS','65')))]:
 prev={o.name:(np.zeros(3),np.zeros(3)) for o in obs};prevv={o.name:np.zeros(3) for o in obs}
 for ith,k in enumerate(sign*np.linspace(0.,1.,levels)[1:]):
  setk(k);v,_,_=get(s);glob=tr(v,f);cent=v[f].mean(1)
  for o in obs:
   n=o.name;x,y,allow,anchor,anc,roots,rep=data[n];sg=1 if '左' in n else -1;up=1 if n.startswith('上') else -1
   # Median gum-bank transport accounts for the designed rolling lips; no canned tooth slide.
   dc=np.median(v[anchor]-v0[anchor],axis=0);loc=np.flatnonzero(np.linalg.norm(cent-(x.mean(0)+dc),axis=1)<.054);local=tr(v,f[loc]);tprev,oldc=prev[n];prediction=tprev+dc-oldc
   axis=np.array([-sg*.22,.975,0.]);vertical=np.array([0.,0.,1.]);extra=9.*max(0.,(k-.30)/.70)**1.35 if k>0 else 0.;des=dc+.001*(axis*extra+vertical*(up*.5*extra))
   def good(d,narrow=False):
    xx=x+d;pair=np.array(local.overlap(tr(xx,y)),dtype=int).reshape(-1,2)
    if len(pair) and not np.all(allow[loc[pair[:,0]]]):return False
    if len(pair) and k>.92:return False
    if not len(pair) and not all(ind(xx[j],glob) for j in rep):return False
    if not any(ind(xx[j],glob) for j in roots[::3]):return False
    if np.linalg.norm((xx[roots].mean(0))-(v[anchor].mean(0)))>.018:return False
    return True
   # Candidates near the previous solution are tried first; then a broader search in the local alveolar plane.
   pool=[]
   for pivot,ys,zs in [(prediction,np.arange(-2.1,2.2,.35),np.arange(-1.4,1.5,.35)),(dc,np.arange(-4.,22.1,.7),np.arange(-9.,9.1,.7))]:
    cand=pivot+ys[:,None,None]*axis[None,None,:]*.001+zs[None,:,None]*vertical[None,None,:]*.001
    pool.extend(cand.reshape(-1,3))
   pool=np.array(pool);cost=1.7*np.linalg.norm(pool-prediction,axis=1)+.68*np.linalg.norm(pool-des,axis=1)+.25*np.linalg.norm(pool-tprev-prevv[n],axis=1)
   best=None;backup=None
   for ix in np.argsort(cost):
    cand=pool[ix]
    if not good(cand):continue
    if backup is None:backup=cand
    if all(good(cand+z0) for z0 in [axis*.00016,-axis*.00016,vertical*.00012,-vertical*.00012]):best=cand;break
   if best is None and backup is None:
    # Dental sockets curve in THREE dimensions. If a sagittal slice has no pocket,
    # search medial/lateral alveolar volume rather than widening allowable contact.
    yy,zz=np.meshgrid(np.arange(-7.,21.,.95),np.arange(-9.,9.1,.85),indexing='ij');yz=yy[:,:,None]*axis[None,None,:]+zz[:,:,None]*vertical[None,None,:]
    lateral=np.array([[dx,0,0] for dx in np.arange(-8.,8.1,.68)])
    wide=dc+.001*(yz.reshape(1,-1,3)+lateral[:,None,:]).reshape(-1,3)
    cc=1.6*np.linalg.norm(wide-prediction,axis=1)+.53*np.linalg.norm(wide-des,axis=1)
    for ix in np.argsort(cc):
     cand=wide[ix]
     if not good(cand):continue
     if backup is None:backup=cand
     if all(good(cand+d0) for d0 in [axis*.00016,-axis*.00016,vertical*.00012,-vertical*.00012]):best=cand;break
   if best is None:best=backup
   if best is None:raise RuntimeError((n,k,'no feasible absolute socket seat',dc,prediction))
   prevv[n]=best-tprev;prev[n]=(best,dc);out[n].append([float(k),*map(float,best)])
  (T/'牙槽固定路径临时.json').write_text(json.dumps(out,ensure_ascii=False))
  if ith%6==0:print('fit',sign,ith,float(k),round(time.time()-start,1),flush=True)
 for p in out.values():p.sort(key=lambda a:a[0])
 (T/'牙槽绝对固定路径.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
print('complete',len(next(iter(out.values()))),round(time.time()-start,1),flush=True)
