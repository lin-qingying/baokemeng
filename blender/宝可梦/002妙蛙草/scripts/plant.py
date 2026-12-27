from geometry import *
from rig import *

# Lobes are sculpted as individual asymmetric broad blades. Each triple is
# (cut station, remaining width at the cut, lobe shoulder width). These are
# independent artist-authored shapes, not periodic teeth or copied raster contours.
MARGINS={
 'Lateral.L':(
  [(.107,.74,1.01),(.219,.57,.99),(.358,.48,1.08),(.518,.65,1.04),(.626,.46,1.07),(.789,.59,.98),(.894,.57,1.04),(.953,.75,.90)],
  [(.146,.67,1.03),(.318,.49,1.08),(.42,.62,.97),(.557,.53,1.06),(.716,.45,1.05),(.819,.67,.99),(.913,.55,1.04)]),
 'Lateral.R':(
  [(.132,.78,.98),(.248,.54,1.04),(.408,.49,1.07),(.501,.63,.98),(.658,.52,1.03),(.808,.47,1.08),(.904,.72,.96)],
  [(.117,.67,1.02),(.273,.50,1.07),(.378,.69,1.00),(.530,.46,1.08),(.626,.65,1.00),(.782,.51,1.03),(.887,.56,.96),(.948,.76,.92)]),
 'Axial.Fore':(
  [(.152,.75,.98),(.297,.54,1.06),(.421,.49,1.07),(.618,.60,1.02),(.774,.46,1.03),(.911,.66,1.00)],
  [(.184,.69,1.03),(.288,.55,.98),(.462,.48,1.08),(.602,.62,1.00),(.715,.51,1.06),(.864,.66,1.00)]),
 'Axial.Hind':(
  [(.144,.72,1.02),(.259,.49,1.03),(.414,.55,1.08),(.505,.67,1.0),(.668,.46,1.07),(.792,.56,1.03),(.907,.67,.98)],
  [(.113,.70,1.02),(.286,.50,1.09),(.429,.46,1.04),(.581,.64,.97),(.686,.48,1.08),(.851,.55,1.03),(.949,.74,.96)])
}
def curve(spec):
 pts=[(.001,.46),(.033,.77),(.068,.99)]
 prev=.036
 # Four nonidentical shoulder types: uneven lengths, blunter and sharper lobes,
 # changing incisions. All use strict monotone t-stations and linear transverse rails.
 styles=[(.72,.37,.20,.071,.112),(.60,.22,.125,.050,.084),(.78,.44,.26,.081,.13),(.55,.28,.16,.062,.098)]
 for i,(t,cut,peak) in enumerate(spec):
  gap=t-prev;prev=t;cut=max(.43,cut-.035)
  entry,crest,skew,incise,exit=styles[i%len(styles)]
  pts.extend([(t-gap*entry,peak*.89),(t-gap*crest,peak),(t-gap*skew,peak*.94),(t-gap*incise,cut+.07),(t-gap*.021,cut),(t+gap*.035,cut+.035),(t+gap*exit,min(.99,cut+.31)),(t+gap*.16,min(1.0,peak*.99))])
 pts.extend([(.974,.87),(.988,.66),(.998,.34)])
 return sorted(pts)
def flora(col,M):
 for leaf_index,leaf in enumerate(LEAVES):
  n,dx,dy,length,W,height=leaf;along=V((dx,dy,0)).normalized();perp=V((-along.y,along.x,0))
  l,r=map(curve,MARGINS[n])
  # Strict longitudinal ordering plus monotone lateral rails: even deepest
  # notches remain a bijective lamina in the leaf's XY parameterisation.
  raw=sorted(set([t for t,w in l+r]));ts=[]
  for t in raw:
   if ts and t-ts[-1]<.004:ts[-1]=(ts[-1]+t)/2
   else:ts.append(t)
  fracs=[-1,-.77,-.36,0,.36,.77,1]
  vs=[];uv=[];we=[];fa=[]
  sideN=1 if n.endswith('.L') else -1 if n.endswith('.R') else .7 if 'Fore' in n else -.8
  for sideZ in [1,-1]:
   for t in ts:
    # Palm-frond silhouette: shoulder fills early, wide oblong middle,
    # taper along final two lobes; the margins have broad shoulders and narrow clefts.
    prof=(sin(pi*min(.999,t))**.39)*(.92+.16*t)*(1-.23*smooth((t-.70)/.30));cen=leafpt(leaf,t);wx=W*prof
    da=np.interp(t,[v[0] for v in l],[v[1] for v in l]);db=np.interp(t,[v[0] for v in r],[v[1] for v in r])
    rollBase=(31 if n.endswith('.L') else -28 if n.endswith('.R') else 11 if 'Fore' in n else -20);roll=math.radians(rollBase*(.56+.44*sin(pi*t)**.3)+6.0*sideN*smooth((t-.68)/.32))
    bend=V((perp.x*cos(roll),perp.y*cos(roll),sin(roll)))
    for f in fracs:
     margin=da if f<0 else db
     # The internal lamina travels smoothly across the variable edge; edge
     # stations flex in width without a periodic oscillation of the midrib.
     across=f*wx*margin
     baseArc=0.
     p=cen+bend*across+along*baseArc
     p.z+=(-.028*abs(f)**1.32+.011*abs(f)**3)*prof+.007*f*sin(pi*t)*sideN
     p.z+=sideZ*(.0018+.0042*(1-abs(f))**1.8)*(.50+.50*prof)
     vs.append(p);uv.append((t,(leaf_index+(.5+f*.5)*.92+.04)/4.));we.append(mixweight('Leaf.Base.'+n,'Leaf.Tip.'+n,smooth((t-.28)/.40)))
   L=len(fracs);R=len(ts);off=0 if sideZ==1 else L*R
   for k in range(R-1):
    for j in range(L-1):
     a=off+k*L+j;fa.append((a,a+L,a+L+1,a+1))
  ring=list(range(L))+[i*L+L-1 for i in range(1,R)]+list(range(R*L-2,(R-1)*L-1,-1))+[i*L for i in range(R-2,0,-1)]
  for i,a in enumerate(ring):
   b=ring[(i+1)%len(ring)];fa.append((a,b,b+L*R,a+L*R))
  mesh('Leaf.'+n,vs,fa,we,M['leaf'],col,1,uv)
 # Closed corolla with asymmetrical, upward folded petals and separate tapered calyx lobes.
 # Crown profile is pointed, broadest before the midpoint; no spheroidal cap.
 prof=[(.604,.066),(.629,.109),(.665,.159),(.709,.209),(.761,.238),(.811,.240),(.861,.220),(.909,.190),(.943,.153),(.966,.109),(.979,.067),(.980,.037),(.975,.011)]
 rows=[];segs=88
 def grooves(a,t):
  # non-periodic seams between five unequal overlapping folds.
  th=[-.16,1.02,2.31,3.52,4.91]
  m=0
  for i,v in enumerate(th):
   angle=v+.64*t+.20*sin(pi*t+i*.8)
   dist=math.atan2(sin(a-angle),cos(a-angle));m=max(m,math.exp(-(dist/.10)**2))
  return m
 for z,r in prof:
  t=clamp((z-.604)/.382);row=[]
  for i in range(segs):
   a=i*2*pi/segs;g=grooves(a,t);warp=(1+.05*cos(a+.3)+.04*cos(3*a+.92)*sin(pi*t))
   R=r*warp*(1-.075*g*smooth((t-.08)/.36))
   dz=(.010*cos(5*a+.7)+.0065*cos(2*a+1.4)-.007*g)*smooth((t-.54)/.46)
   row.append((R*sin(a)+.014*t-.009*t*t,.125-R*cos(a)*.88+.009*t+.018*t*t,z+dz))
  rows.append(row)
 def w(p):return mixweight('Bud.Base','Bud.Crown',smooth((p[2]-.677)/.14))
 bud=loft('Bud.Overlap',rows,w,M['bud'],col,1)
 uv=bud.data.uv_layers.new(name='Petal');me=bud.data
 for poly in me.polygons:
  luv=[]
  for li in poly.loop_indices:
   x,y,z=me.vertices[me.loops[li].vertex_index].co;t=clamp((z-.604)/.382);theta=math.atan2(x-.014*t+.009*t*t,-(y-.125-.009*t-.018*t*t)/.88);luv.append([(theta/(2*pi))%1,t])
  if max(c[0] for c in luv)-min(c[0] for c in luv)>.5:
   for c in luv:
    if c[0]<.5:c[0]+=1
  for li,c in zip(poly.loop_indices,luv):uv.data[li].uv=c
 yy,xx=np.mgrid[0:512,0:768];T=1-(yy+.5)/512;theta=(xx+.5)/768*2*pi
 groove=np.zeros_like(T+theta,dtype=float)
 for i,a in enumerate([-.16,1.02,2.31,3.52,4.91]):
  ph=theta-a-.64*T-.20*np.sin(pi*T+i*.8)
  groove=np.maximum(groove,np.exp(-(np.sin(.5*ph)/.05)**2))
 groove*=np.clip((T-.10)/.26,0,1)
 # highlights are curvature-based, not drawn; fine pink seam pigment is restrained.
 base=np.array([230,61,108],float);delta=np.array([20,8,12],float);pixels=np.clip(base[None,None,:]-groove[:,:,None]*delta[None,None,:],0,255).astype(np.uint8)
 path=D/'textures'/'petal.png';Image.fromarray(pixels).save(path);bud.data.materials[0]=material('Bud • folded rose','e63d6c',path)
 # Short stem seated into the leaf whorl; smooth collar rather than artificial crown.
 rows=[zring(0,.125,z,r,r*.92,44) for z,r in [(.560,.058),(.596,.079),(.622,.107),(.646,.127),(.665,.125),(.672,.113)]]
 loft('Bud.Calyx',rows,'Bud.Base',M['calyx'],col,1)
 # Unequal pointed sepals clothe the collar. Their folded bodies flare, then
 # wrap toward the outer petals; their tips do not repeat at one flat height.
 for i,(a,h,wide) in enumerate(zip([.21,.98,1.78,2.52,3.29,4.09,4.82,5.62],[.108,.096,.129,.108,.121,.098,.123,.108],[.040,.040,.052,.047,.045,.039,.047,.047])):
  arr=[]
  for t,spread,thick in [(0,.28,.010),(.18,.72,.012),(.48,1.,.011),(.72,.75,.008),(.9,.34,.004),(1,.035,.001)]:
   radius=.092+.079*t+.011*sin(pi*t)
   z=.612+h*t
   c=V((sin(a)*radius,.125-cos(a)*radius*.90,z));radial=V((sin(a),-cos(a),0));side=V((cos(a),sin(a),0))
   arr.append([c+side*(wide*spread*cos(k*2*pi/12))+radial*(thick*sin(k*2*pi/12)) for k in range(12)])
  loft('Bud.Sepal.%02d'%i,arr,w,M['calyx'],col,1)
