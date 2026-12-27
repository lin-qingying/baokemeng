"""Smooth spatial anatomical skin field for the final watertight cage.
Retopology removed intersecting source sheets, so old nearest-sheet skin values cannot safely drive it.
The field creates continuous weighting from neck to cheek, from sternum to shoulder, along each
leg and at the lower jaw. 4-influence local support is enforced on subdivision neighbourhoods.
"""
import math
def spatial_skin(ob,rig):
 def sm(a,b,x):
  t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3.-2.*t)
 def mix(a,b,t):return {a:1-t,b:t}
 def merger(a,b,t):
  q={k:v*(1-t) for k,v in a.items()}
  for k,v in b.items():q[k]=q.get(k,0.)+v*t
  return q
 ends={n.removeprefix('End.'):p.head_local.copy() for n,p in rig.data.bones.items() if n.startswith('End.')}
 W=[]
 for v in ob.data.vertices:
  x,y,z=v.co;side='L' if x>=0 else 'R'
  # A wide smooth median spine zone isolates front and rear pelvis weighting fields.
  if y>.15:core=mix('Spine','Hips',sm(.15,.27,y))
  elif y>-.035:core=mix('Chest','Spine',sm(-.035,.085,y))
  else:core={'Chest':1.}
  # Neck is a continuous band behind head and in front of scapulae. Upper posterior cheek
  # stays on Head rather than being weighted to whichever overlapping old sheet was nearest.
  hy=y-.080*sm(.20,.43,z)
  H=1-sm(-.235,-.095,hy)
  N=sm(-.095,-.02,-hy)*(1-H)
  cr=merger(core,{'Neck':1.},N)
  jaw=(1-sm(.253,.305,z))*(1-sm(-.31,-.205,y))
  headw=mix('Head','Jaw',jaw)
  ear=sm(.515,.568,z)*sm(.135,.216,abs(x));ew=mix('Ear.Base.'+side,'Ear.Tip.'+side,sm(.550,.610,z))
  headw=merger(headw,ew,ear)
  w=merger(cr,headw,H)
  # The foot and wrist weights are explicit spatial ramps along the four planted limbs.
  # Fore and hind support are disjoint around the lumbar midline.
  fore=y<.0;key=('Fore.' if fore else 'Hind.')+side;ep=ends[key]
  d=math.sqrt(((x-ep.x)/.13)**2+((y-ep.y)/.15)**2)
  radial=1-sm(.82,1.54,d)
  reach=radial*sm(.045,.105,abs(x))*sm(.045,.105,abs(y))
  # foot and ankle fully follow End; shoulder influences gently fade into the core.
  L=(1-sm(.21,.385,z))*reach
  if z<.075:L=max(L,(1-sm(1.03,1.45,d))*sm(.045,.09,abs(x))*sm(.045,.095,abs(y)))
  # At front of the snout no limb weight, even if projection lies near the forelimb.
  L*=sm(-.36,-.24,y)*(1-.78*H*sm(.18,.28,z))
  if z<.065 and d<1.38 and abs(x)>.085 and abs(y)>.09:L=max(L,1-sm(.035,.065,z))
  if z>.19:lw={'Upper.'+key:1.}
  elif z>.115:lw=mix('Lower.'+key,'Upper.'+key,sm(.115,.188,z))
  else:lw=mix('End.'+key,'Lower.'+key,sm(.042,.115,z))
  w=merger(w,lw,L)
  # Remove numerically insignificant influences before neighbour-support limiting.
  w={n:a for n,a in w.items() if a>.0005};w=dict(sorted(w.items(),key=lambda kv:-kv[1])[:4]);total=sum(w.values());W.append({n:a/total for n,a in w.items()})
 hood=[{v.index} for v in ob.data.vertices]
 for f in ob.data.polygons:
  for v in f.vertices:hood[v].update(f.vertices)
 # Smooth the sparse fields on the cage before enforcing support (two controlled iterations).
 for _ in range(4):
  NW=[]
  for i,w in enumerate(W):
   a={n:v*.75 for n,v in w.items()}
   for k in hood[i]:
    for n,v in W[k].items():a[n]=a.get(n,0.)+.25*v/len(hood[i])
   a={n:v for n,v in a.items() if v>.001};a=dict(sorted(a.items(),key=lambda kv:-kv[1])[:4]);total=sum(a.values());NW.append({n:v/total for n,v in a.items()})
  W=NW
 removed=0
 for _ in range(30):
  changed=False
  for h in hood:
   keys=set().union(*(W[k].keys() for k in h))
   while len(keys)>4:
    valid=[g for g in keys if all(len(W[k])>1 for k in h if g in W[k])]
    if not valid:
     raise RuntimeError(('skin field neighborhood',keys))
    g=min(valid,key=lambda g:sum(W[k].get(g,0.) for k in h))
    for k in h:
     if g in W[k]:
      W[k].pop(g);su=sum(W[k].values());W[k]={n:v/su for n,v in W[k].items()};removed+=1
    keys=set().union(*(W[k].keys() for k in h));changed=True
  if not changed:break
 assert max(len(set().union(*(W[k].keys() for k in h))) for h in hood)<=4
 for g in list(ob.vertex_groups):ob.vertex_groups.remove(g)
 names=sorted(set().union(*(w.keys() for w in W)));G={n:ob.vertex_groups.new(name=n) for n in names}
 for i,w in enumerate(W):
  for n,a in w.items():G[n].add([i],a,'REPLACE')
 return {'spatial_weight_support_removed':removed,'max_subdivision_neighborhood_palette':max(len(set().union(*(W[k].keys() for k in h))) for h in hood)}
