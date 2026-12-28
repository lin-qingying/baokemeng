"""Probe physically distinct depth-support profiles on identical frozen skin; no final model is overwritten."""
from pathlib import Path
p=Path(__file__).with_name('fit_absolute_teeth.py');ss=p.read_text();exec(compile(ss[:ss.index('for sign,levels in')],str(p),'exec'))
from scipy.spatial import cKDTree
tab=next(o for o in sc.objects if o.name.startswith('权重精度表'));names=[vg.name for vg in s.vertex_groups];idx={n:i for i,n in enumerate(names)};arr=tab.data.attributes;N=len(v0);w=np.zeros((N,len(names)),dtype='f')
for j in range(len(names)):arr['w'+str(j)].data.foreach_get('value',w[:,j].copy()) if False else None
for j in range(len(names)):
 c=np.zeros(N,'f');arr['w'+str(j)].data.foreach_get('value',c);w[:,j]=c
S=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1));X=np.abs(v0[:,0]);Y=v0[:,1];Z=v0[:,2]
tags=json.loads((T/'角色解剖点域.json').read_text())['tags'];c=np.array([v.co[:] for v in s.data.vertices]);v2=v0.copy()
def along(row):
 jj=[i for i,t in enumerate(tags) if t[0]=='j' and t[1]==row and 0<=t[2]<=np.deg2rad(54.01)];l=c[sorted(jj,key=lambda i:c[i,0])];return np.interp(X,l[:,0],l[:,1]),np.interp(X,l[:,0],l[:,2])
uy,uz=along(9);ly,lz=along(4);zmid=(uz+lz)/2;U=.383+.045*X/.155;dyp=Y+.35*(Z-U);mouth2=3
groups=[(idx['Lip.Roll.'+nm],idx['Alveolar.Roll.'+nm]) for nm in ('Mid','Corner.L','Corner.R')];gids=[i for t in groups for i in t];prev=w.copy()
def apply(t):
 global prev
 ww=w.copy()
 for j,i in groups:
  sm=w[:,i]+w[:,j];ww[:,i]=sm*t;ww[:,j]=sm*(1-t)
 keep=np.argpartition(ww,-4,axis=1)[:,-4:];q=np.zeros_like(ww);ii=np.arange(len(q))[:,None];q[ii,keep]=ww[ii,keep];q/=q.sum(1,keepdims=True)
 for j in np.flatnonzero(np.any(prev!=q,axis=0)):arr['w'+str(j)].data.foreach_set('value',np.ascontiguousarray(q[:,j]))
 tab.data.update();tab.update_tag();s.update_tag();bpy.context.view_layer.update();dg.update();prev=q
def chk(k):
 setk(k);v,_,_=get(s);b=tr(v,f);a=np.array(b.overlap(b),dtype='i').reshape(-1,2);a=a[a[:,0]<a[:,1]];hit=a[~(f[a[:,0],:,None]==f[a[:,1],None,:]).any((1,2))]
 return len(hit)
defs={'R7':np.zeros(N)}
# g depends only on the same lateral position in an entire sagittal cross section.
# With shared y-roll, these profiles do not force short teeth into a warped pocket.
for val in [.09,.15,.24,.36,.52]:
 defs['lateral'+str(val)]=val*S((X-.020)/.027)*(1-S((X-.063)/.035))
 defs['flat'+str(val)]=np.full(N,val)
 defs['depth'+str(val)]=val*S((dyp+.165)/.030)
 defs['rear'+str(val)]=val*S((dyp+.166)/.032)*S((.099-X)/.030)
for name,coef in defs.items():
 apply(coef);a=chk(1.);b=chk(.81) if a<12 else None;print(name,a,b,flush=True)
