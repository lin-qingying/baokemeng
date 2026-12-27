from geometry import *
from rig import *
def flora(col,M):
 for leaf in LEAVES:
  n,dx,dy,length,W,height=leaf;along=V((dx,dy,0)).normalized();perp=V((-along.y,along.x,0))
  # Each nick is a narrow cut between broad, squared lobes, rather than evenly spaced saw teeth.
  ts=[.001,.052,.117];teeth=[(.20,.66),(.305,.57),(.417,.61),(.527,.54),(.64,.57),(.747,.55),(.843,.61),(.918,.62)]
  for t,_ in teeth:ts.extend([t-.043,t-.031,t-.015,t-.002,t,t+.019])
  ts.extend([.957,.979,.997]);ts=sorted(ts)
  fractions=[-1,-.64,-.12,0,.12,.64,1]
  vs=[];uv=[];we=[];fa=[]
  for sideZ in [1,-1]:
   for i,t in enumerate(ts):
    prof=(sin(pi*min(.999,t))**.49)*(.93+.16*t)*(1-.50*smooth((t-.76)/.24));cen=leafpt(leaf,t);wx=W*prof
    for f in fractions:
     # radial notches persist as the leaf broadens; opposite margins modestly staggered
     notch=1.0;lead=0
     for tooth,depth in teeth:
      if abs(t-tooth)<.0031:notch=depth-.10;lead=-.058
      elif abs(t-tooth+.015)<.0001:notch=.74;lead=-.015
      elif abs(t-tooth+.031)<.0001:notch=1;lead=.024
      elif abs(t-tooth-.015)<.0001:notch=.92;lead=.006
     edge=notch
     roll=math.radians((48 if dx>0 else -49) if 'Lateral' in n else (24 if 'Fore' in n else -42)) * (.5+.5*sin(pi*t)**.3);bend=V((perp.x*cos(roll),perp.y*cos(roll),sin(roll)));p=cen+bend*(f*wx*edge)+along*(.64*abs(f*wx*edge))
     p.z+=(-.016*abs(f*edge)**1.25+.002*abs(f*edge)**3)*prof+.011*f*sin(pi*t)*(-1 if 'R' in n else 1)
     p.z+=sideZ*(.0027+.0027*(1-abs(f)))*(.45+.55*prof)
     vs.append(p);uv.append((t,f*.5+.5));we.append(mixweight('Leaf.Base.'+n,'Leaf.Tip.'+n,smooth((t-.29)/.37)))
   L=len(fractions);R=len(ts);offset=0 if sideZ==1 else L*R
   for r in range(R-1):
    for j in range(L-1):k=offset+r*L+j;fa.append((k,k+L,k+L+1,k+1))
  ring=list(range(L))+[r*L+L-1 for r in range(1,R)]+list(range(R*L-2,(R-1)*L-1,-1))+[r*L for r in range(R-2,0,-1)]
  for i,a in enumerate(ring):b=ring[(i+1)%len(ring)];fa.append((a,b,b+L*R,a+L*R))
  mesh('Leaf.'+n,vs,fa,we,M['leaf'],col,1,uv)
 def w(p):return mixweight('Bud.Base','Bud.Crown',smooth((p[2]-.687)/.12))
 # Fluted closed bud. A single continuous shell tapers with wrapping grooves; peaks feather at the top.
 prof=[(.615,.072),(.647,.115),(.69,.148),(.733,.206),(.795,.219),(.843,.209),(.899,.184),(.943,.13),(.966,.094),(.984,.054),(.980,.036),(.974,.010)]
 rows=[];segs=56
 for z,r in prof:
  t=clamp((z-.615)/.37);row=[]
  for j in range(segs):
   a=j*2*pi/segs;arg=3*a+1.6*t+.55*sin(pi*t*1.5)+.3;g=(.5+.5*cos(arg))**15
   R=r*1.12*(1-.118*g*smooth((t-.10)/.60));dz=(.013*sin(arg+.65)-.010*g)*smooth((t-.72)/.23)+.010*max(0,sin(10*a+.3))**3*smooth((t-.9)/.09)
   row.append((R*sin(a)+.007*t,.125-R*cos(a)*.91+.016*t*t,z+dz))
  rows.append(row)
 bud=loft('Bud.Overlap',rows,w,M['bud'],col,1)
 # Hand-authored cylindrical colour field: continuous pigment along the sculpted folds,
 # instead of polygon material IDs which would make a staircase on the visible pink shell.
 uv=bud.data.uv_layers.new(name='Petal');me=bud.data
 for poly in me.polygons:
  luv=[]
  for li in poly.loop_indices:
   x,y,z=me.vertices[me.loops[li].vertex_index].co;t=clamp((z-.615)/.37);theta=math.atan2(x-.007*t,-(y-.125-.016*t*t)/.91);luv.append([(theta/(2*pi))%1,t])
  if max(c[0] for c in luv)-min(c[0] for c in luv)>.5:
   for c in luv:
    if c[0]<.5:c[0]+=1
  for li,c in zip(poly.loop_indices,luv):uv.data[li].uv=c
 yy,xx=np.mgrid[0:512,0:768];T=1-(yy+.5)/512;theta=(xx+.5)/768*2*pi
 ph=3*theta+1.6*T+.55*np.sin(pi*T*1.5)+.3
 groove=np.exp(-(np.sin(.5*ph)/.100)**2)*np.clip((T-.10)/.25,0,1)
 base=np.array([226,63,108],float);delta=np.array([18,10,14],float);pixels=np.clip(base[None,None,:]-groove[:,:,None]*delta[None,None,:],0,255).astype(np.uint8)
 path=D/'textures'/'petal.png';Image.fromarray(pixels).save(path);bud.data.materials[0]=material('Bud • folded rose','e23f6c',path)
 rows=[]
 for z,r,var in [(.587,.08,0),(.61,.105,0),(.647,.13,.002),(.67,.135,.008),(.691,.135,.014),(.694,.133,.014)]:
  row=[]
  for i in range(44):
   a=i*2*pi/44;row.append((r*sin(a),.125-r*cos(a),z+var*cos(11*a)))
  rows.append(row)
 loft('Bud.Calyx',rows,'Bud.Base',M['calyx'],col,1)
