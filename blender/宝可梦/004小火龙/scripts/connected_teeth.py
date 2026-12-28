"""Symmetric connected motion continuation through both original alveolar sockets; smooth rigid motion, validated against source triangles."""
from pathlib import Path
import json,numpy as np,os,time
from scipy.ndimage import gaussian_filter1d
p=Path(__file__).with_name('fit_absolute_teeth.py');text=p.read_text();exec(compile(text[:text.index('for sign,levels in')],str(p),'exec'))
seed=json.load(open(T/'牙槽绝对固定路径.json'));out={n:[row[:] for row in a if row[0]<=0] for n,a in seed.items()};ks=np.linspace(0.,1.,65)
def side(u,sg):return u*np.array([sg,1.,1.])
pools={};tar={};prev={};pd={};mc={}
for kind in ('上','下'):
 L=kind+'犬齿.左';rr=kind+'犬齿.右';pL=np.array(seed[L])[-65:,1:];pR=np.array(seed[rr])[-65:,1:]*[-1,1,1]
 # At maximal closure choose the less distant, anatomical gum-side path as a guide.
 guide=pR if np.linalg.norm(pR[-1])<=np.linalg.norm(pL[-1]) else pL
 full=guide[-1];tar[kind]=(pL,pR,guide,full);prev[kind]=full.copy();pd[kind]=None
for i in range(65):
 k=float(ks[i]);setk(k);v,_,_=get(s);glob=tr(v,f);cent=v[f].mean(1)
 for kind in ('上','下'):
  L=kind+'犬齿.左';RR=kind+'犬齿.右';gg=[];dcs=[]
  for n,sg in [(L,1),(RR,-1)]:
   x,y,al,anc,ac,roots,rep=data[n];da=np.median(v[anc]-v0[anc],axis=0);dcs.append(side(da,sg));loc=np.flatnonzero(np.linalg.norm(cent-(x.mean(0)+da),axis=1)<.056)
   gg.append((n,sg,x,y,al,anc,roots,rep,loc,tr(v,f[loc])))
  dc=np.mean(dcs,0);pl,pr,guide,full=tar[kind]
  pred=np.zeros(3) if pd[kind] is None else prev[kind]+dc-pd[kind]
  # Pull toward the neutral socket progressively; unlike forward greedy fitting this
  # begins retracting before a narrow bridge disappears. Early closure keeps the crown above gum.
  u=np.clip(k/float(os.getenv("BURY","0.11")),0,1);ease=u*u*(3-2*u)
  # A real continuous neutral-socket ray trace (350 directions) established these
  # axes. Start moving INTO the own gum along that connected tunnel before it pinches.
  ray=np.array([.08,.69,-.72]) if kind=='下' else np.array([-.48,.38,.79]);ray/=np.linalg.norm(ray)
  targ0=dc+ray*(.0096 if kind=='下' else .0084)*ease;ideal=targ0
  def good(pos,tol=0):
   for n,sg,x,y,al,anc,roots,rep,loc,bt in gg:
    xx=x+side(pos,sg);hits=np.array(bt.overlap(tr(xx,y)),dtype='i').reshape(-1,2)
    if len(hits):
     if not al[loc[hits[:,0]]].all():return False
    elif not all(ind(xx[z],glob) for z in rep):return False
    if not any(ind(xx[z],glob) for z in roots[::3]):return False
    if np.linalg.norm(xx[roots].mean(0)-v[anc].mean(0))>.018:return False
   return True
  grid=np.array(np.meshgrid(*[np.arange(-2.25,2.26,.45)]*3,indexing='ij')).reshape(3,-1).T*.001
  pool=np.vstack([np.zeros(3),pred,ideal,pr[i],pl[i],pred+grid,ideal+grid[::3],pr[i]+grid[::3],pl[i]+grid[::3]])
  cost=.70*np.linalg.norm(pool-pred,axis=1)+1.7*np.linalg.norm(pool-ideal,axis=1);cost[np.linalg.norm(pool-pred,axis=1)>.0021]+=100.
  if i==0:pool=np.zeros((1,3));cost=np.zeros(1)
  best=None;backup=None
  for ii in np.argsort(cost):
   cand=pool[ii]
   if np.linalg.norm(cand-pred)>.0023 or not good(cand):continue
   if backup is None:backup=cand.copy()
   if all(good(cand+z) for z in [[0,.0001,0],[0,-.0001,0],[0,0,.00008],[0,0,-.00008]]):best=cand.copy();break
  if best is None:best=backup
  if best is None:
   # Fallback seeds from the other side's feasible prior grid, with a larger symmetric domain.
   coarse=np.array(np.meshgrid(*[np.arange(-5.4,5.41,.9)]*3,indexing='ij')).reshape(3,-1).T*.001
   pool=np.vstack([pred+coarse,pl[i]+coarse,pr[i]+coarse]);cost=1.6*np.linalg.norm(pool-pred,axis=1)+.8*np.linalg.norm(pool-ideal,axis=1)
   for ii in np.argsort(cost):
    if np.linalg.norm(pool[ii]-pred)<=.0026 and good(pool[ii]):best=pool[ii].copy();break
  if best is None:raise RuntimeError((kind,k,'no CONTINUOUS bilateral pocket',pred,targ0))
  if i:
   for n,sg in [(L,1),(RR,-1)]:out[n].append([k,*side(best,sg).tolist()])
  prev[kind]=best;pd[kind]=dc
 if i%6==0:
  print('connected motion',i,round(time.time()-start,1),flush=True);(T/'牙槽连续入槽临时.json').write_text(json.dumps(out,ensure_ascii=False))
for n,a in out.items():
 a.sort(key=lambda l:l[0]);a0=np.array(a);j=np.linalg.norm(np.diff(a0[:,1:],axis=0),axis=1);print(n,'max step mm',j.max()*1000,'at',a0[j.argmax(),0],flush=True)
(T/'牙槽连续入槽路径.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
