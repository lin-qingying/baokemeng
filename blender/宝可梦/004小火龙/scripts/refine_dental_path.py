"""Refine only risky interpolation spans using their true unsmoothed gingival triangles.
Keep rigid crown coordinates and own two-ring socket; never change the accepted contact mask."""
from pathlib import Path
p=Path(__file__).with_name('fit_absolute_teeth.py');ss=p.read_text();exec(compile(ss[:ss.index('for sign,levels in')],str(p),'exec'))
exec(compile(Path(__file__).with_name('closed_containment.py').read_text(),'closed_containment.py','exec'));ind=robust_inside
if not (T/'牙槽连续几何实测.json').exists():raise RuntimeError('dense report missing')
state=json.load(open(T/'牙槽连续几何实测.json'));seed=json.load(open(T/'牙槽绝对固定路径.json'));out={n:{float(q[0]):list(q[1:]) for q in a} for n,a in seed.items()};bad={};rows=state['levels'];Ks=np.array([a[0] for a in rows]);print('from',len(state['issues']),flush=True)
for row in state['issues']:
 n,k=row[:2];k=float(k)
 if len(row)>3 and row[2]=='observable_enamel_from_outside_closed_lips':raise RuntimeError('visible fully closed dental root; needs genuine shape correction')
 j=int(np.argmin(np.abs(Ks-k)));bad.setdefault(n,set()).update(map(float,Ks[max(0,j-2):min(len(Ks),j+3)]))
for k in sorted({v for a in bad.values() for v in a}):
 setk(k);v,_,_=get(s);glob=tr(v,f);c=v[f].mean(1)
 for n in bad:
  if k not in bad[n]:continue
  x,y,allow,anc,ac,roots,rep=data[n];a=np.array(seed[n]);ideal=np.array([np.interp(k,a[:,0],a[:,j]) for j in (1,2,3)])
  mean=v[anc].mean(0);i=np.flatnonzero(np.linalg.norm(c-mean,axis=1)<.048);bt=tr(v,f[i])
  def good(z):
   xx=x+z;pa=np.asarray(bt.overlap(tr(xx,y)),dtype='i').reshape(-1,2)
   if len(pa) and not allow[i[pa[:,0]]].all():return False
   if not len(pa) and not all(ind(xx[q],glob) for q in rep):return False
   if not any(ind(xx[q],glob) for q in roots[::3]):return False
   return np.linalg.norm(xx[roots].mean(0)-mean)<.018
  if k==0:assert good(ideal);continue
  dd=np.array(np.meshgrid(*[np.arange(-.00075,.000751,.000125)]*3)).reshape(3,-1).T;cost=np.linalg.norm(dd,axis=1)
  zbest=None;backup=None
  for j in np.argsort(cost):
   z=ideal+dd[j]
   if not good(z):continue
   if backup is None:backup=z.copy()
   if all(good(z+h) for h in [[0,.000055,0],[0,-.000055,0],[0,0,.000045],[0,0,-.000045]]):zbest=z;break
  if zbest is None:zbest=backup
  if zbest is None:raise RuntimeError(('no actual local route',n,k))
  out[n][k]=list(map(float,zbest));print(n,k,'mm',round(np.linalg.norm(zbest-ideal)*1000,4),flush=True)
out={n:[[k,*z] for k,z in sorted(a.items())] for n,a in out.items()};(T/'牙槽插值精修路径.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
