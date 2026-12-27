from geometry import *
from rig import *
from skin import paint,mark
from mathutils.bvhtree import BVHTree

def build_anatomy(group,M):
 body,head,limbs,acc,face=group
 # four leg holes are removed from the body cage; their perimeter loops become
 # proximal shoulder/hip rings, so limbs and torso share vertices (not overlapping primitives).
 vv=[];ww=[];ff=[]
 def v(pos,w):
  i=len(vv);vv.append(pos);ww.append(w);return i
 def torso_w(y):
  return mixweight('Chest','Spine',(y+.12)/.26) if y<.13 else mixweight('Spine','Hips',(y-.13)/.17)
 def lw(z,li,side,y):
  n=li+'.'+side
  if z>.36:return mixweight('Upper.'+n,'Chest' if li=='Fore' else 'Hips',smooth((z-.36)/.16))
  if z>.19:return mixweight('Lower.'+n,'Upper.'+n,smooth((z-.19)/.125))
  return mixweight('End.'+n,'Lower.'+n,smooth((z-.065)/.115))
 def shapeY(y):return y if y<=-.11 else -.11+(y+.11)*.77
 def rearZ(y):return -.025*smooth((y-.055)/.36)
 ys=[-.355,-.322,-.30,-.25,-.2,-.15,-.10,-.05,.015,.085,.14,.185,.23,.275,.32,.366,.405,.447,.476]
 N=32;grid=[]
 for y in ys:
  t=(y-.06)/.42;q=max(.012,1-t*t)**.45;rx=(.303+.014*cos((y-.23)*4))*q;rz=.238*q;z0=.400+.014*cos((y+.2)*3.1)-.026*smooth((y-.16)/.30)+rearZ(y)
  row=[]
  for a in [j*2*pi/N for j in range(N)]:
   neckProfile=math.exp(-((y+.273)/.103)**2)
   cervical=.090*neckProfile*(.62+.38*max(0,cos(a)))
   outward=(rx+cervical)*sin(a)
   zz=z0+rz*cos(a)-.081*max(0,-cos(a))**1.25*q*(.80+.20*cos((y-.06)*4))+.024*neckProfile*max(0,cos(a))-.031*neckProfile*max(0,-cos(a))**1.25
   throat=math.exp(-((y+.315)/.071)**2)*max(0,-cos(a))**.83
   row.append(v((outward,shapeY(.34+(y-.34)*.55 if y>.34 else y)-.033*throat,zz-.024*throat),torso_w(y)))
  grid.append(row)
 patches=[(2,6,8,14,'Fore','L'),(2,6,18,24,'Fore','R'),(10,15,8,14,'Hind','L'),(10,15,18,24,'Hind','R')]
 ff.extend([tuple(grid[0]),tuple(grid[-1])])
 for r in range(len(ys)-1):
  for j in range(N):
   if any(a<=r<b and c<=j<d for a,b,c,d,_,_ in patches):continue
   ff.append((grid[r][j],grid[r+1][j],grid[r+1][(j+1)%N],grid[r][(j+1)%N]))
 for a,b,c,d,li,side in patches:
  ring=[grid[a][j] for j in range(c,d)]+[grid[i][d] for i in range(a,b)]+[grid[b][j] for j in range(d,c,-1)]+[grid[i][c] for i in range(b,a,-1)]
  pos=np.array([vv[i] for i in ring]);center=pos.mean(axis=0);angles=np.unwrap(np.arctan2((pos[:,1]-center[1])/(ys[b]-ys[a]),(pos[:,0]-center[0])/.13));turn=1 if angles[-1]>angles[0] else -1
  # shoulder boundary influences are shared by torso and longitudinal leg loops
  bond=('Chest' if li=='Fore' else 'Hips');bn=li+'.'+side
  def socketWeight(t):
   if t<.29:return mixweight(bond,'Upper.'+bn,.36+.64*smooth(t/.29))
   if t<.72:return mixweight('Upper.'+bn,'Lower.'+bn,smooth((t-.29)/.43))
   return mixweight('Lower.'+bn,'End.'+bn,smooth((t-.72)/.24))
  for rr in range(max(0,a-2),min(len(grid),b+3)):
   for jj in range(max(0,c-2),min(N,d+3)):
    dist=max(a-rr,rr-b,c-jj,jj-d,0)
    if dist==1 and abs(vv[grid[rr][jj]][0])>.086:
     ii=grid[rr][jj];t0=.16*smooth((abs(vv[ii][0])-.086)/.062)
     ww[ii]={k:v*(1-t0) for k,v in torso_w(vv[ii][1]).items()};ww[ii]['Upper.'+bn]=t0
  for i in ring:ww[i]=socketWeight(0)
  s=1 if side=='L' else -1;coords=limb(side,li);_,joint,ank,toe=coords
  socket=pos.copy()
  for it,(t,cx,cy,rx,ry) in enumerate([
   (.24,joint[0],joint[1]+(.023 if li=='Hind' else -.006),.123 if li=='Fore' else .148,.122 if li=='Fore' else .159),(.46,joint[0],joint[1]+(.020 if li=='Hind' else .004),.104 if li=='Fore' else .128,.114 if li=='Fore' else .142),(.65,lerp(joint[0],ank[0],.60),lerp(joint[1],ank[1],.60)-(.009 if li=='Hind' else .002),.100 if li=='Fore' else .085,.101 if li=='Fore' else .095),(.80,ank[0],ank[1]-.012,.096 if li=='Fore' else .086,.104 if li=='Fore' else .093),(.92,ank[0]+.002*s,ank[1]-.026,.095 if li=='Fore' else .087,.104 if li=='Fore' else .094),(.991,ank[0]+.002*s,ank[1]-.031,.081 if li=='Fore' else .076,.085),(1.,ank[0]+.002*s,ank[1]-.031,.054,.057)]):
   new=[]
   for j in range(len(ring)):
    ag0=angles[0]+turn*2*pi*j/len(ring);angle=.52*angles[j]+.48*ag0;muscle=.020*max(0,sin(angle))**2*math.exp(-((t-.32)/.24)**2) if li=='Hind' else .010*max(0,-sin(angle))**2*math.exp(-((t-.24)/.23)**2);ex=cx+rx*cos(angle);ey=cy+ry*sin(angle)+(muscle if li=='Hind' else -muscle);toeang=math.atan2(cos(angle),-sin(angle));toeShape=max(0,-sin(angle))**3*sum(math.exp(-((toeang-a)/.20)**2) for a in (-.64,0,.64));ey-=.016*toeShape*smooth((t-.77)/.14)*(1-.7*smooth((t-.97)/.03));e=smooth(min(1,t*1.62));px=lerp(socket[j,0],ex,e);py=lerp(socket[j,1],ey,e);pz=socket[j,2]*(1-t)
    new.append(v((px,py,pz),socketWeight(t)))
   for j in range(len(ring)):ff.append((ring[j-1],ring[j],new[j],new[j-1]))
   ring=new
  ff.append(tuple(ring))
 # unreferenced grid vertices inside holes are discarded
 used=sorted(set(x for f in ff for x in f));idx={v:i for i,v in enumerate(used)}
 skin=mesh('Body.Continuous', [vv[i] for i in used],[tuple(idx[q] for q in f) for f in ff],[ww[i] for i in used],M['skin'],body,1)
 marks=[]
 for side in [1,-1]:
  for cen,rad,k in [((.270,.174,.484),(.071,.059,.105),1),((.245,.060,.515),(.033,.047,.11),2),((.290,.298,.235),(.053,.064,.12),1),((.263,-.256,.104),(.025,.026,.091),1)]:
   x,y,z=cen;marks.append(mark((x*side,shapeY(y+(0 if side<0 else .012)),z+rearZ(y)+(0 if side<0 else .014)),(0,1,0),(0,0,1),*rad,(k if side<0 else (k+1)%3)))
 for x,y,z,s,k in [(-.09,.44,.326,.046,1),(.061,.46,.306,.055,2)]:marks.append(mark((x,shapeY(y),z+rearZ(y)),(1,0,0),(0,0,1),s,s,.06,k))
 for sign in [-1,1]:
  marks.append(mark((.280*sign,-.266,.205),(.55*sign,.85,0),(0,0,1),.052,.063,.092,2))
  marks.append(mark((.243*sign,-.022,.501),(0,1,0),(0,0,1),.020,.057,.082,1))
 paint(skin,marks,base='59bdca',ink='107d9a')
 # Fused sculpted head silhouette: mouth opening is backed by dark oral lining
 # and full articulated lower jaw; neutral lips share their projected outline.
 def ring(rx,ry,y,z,bend=0,n=48):
  out=[]
  for j in range(n):
   a=j*2*pi/n;x=sin(a);f=cos(a);xh=math.copysign(abs(x)**.96,x);yh=math.copysign(abs(f)**.96,f)
   # Corner lift and central snout have individual curvature. The rear jaw ring
   # contracts into the cheek so there is no inflated continuous lip collar.
   fr=max(0,f);back=max(0,-f);side=abs(x);th=abs(a if a<pi else a-2*pi)
   ripple=.035*fr**4+.025*side**1.9-.025*math.exp(-((side-.59)/.20)**2)*fr
   nose=math.exp(-((z-.438)/.052)**2)*fr**3.2
   brow=.012*math.exp(-((th-.86)/.24)**2)*math.exp(-((z-.565)/.052)**2)
   # Projecting rounded nasal bridge is distinct from broader cheek; short,
   # softly depressed nostril beds are geometry, not only dark paint.
   nasalBed=.010*math.exp(-((th-.20)/.125)**2)*math.exp(-((z-.455)/.020)**2)
   narrow=1-.079*fr**1.4*math.exp(-((z-.431)/.080)**2)-.113*back**1.25*math.exp(-((z-.445)/.131)**2)
   xx=rx*xh*narrow
   yy=y-ry*yh-.033*nose-.018*fr**3*math.exp(-((z-.55)/.08)**2)-.022*brow/.012+.042*back*math.exp(-((z-.393)/.135)**2)+nasalBed
   zz=z+bend*ripple+brow-.021*back**1.8*math.exp(-((z-.397)/.105)**2)
   out.append((xx,yy,zz))
  return out
 # Paired lip loops form a recessed cavity only at the *front*. Rear of the jaw and cheek share a continuous cage.
 # r:(x/y radii, y centre, z, ripple). Rows 6..9 fold into the oral cavity and are colored separately.
 jawrings=[(.042,.033,-.420,.237,0),(.130,.102,-.410,.247,0),(.210,.150,-.394,.275,0),(.262,.195,-.381,.327,.20),(.292,.219,-.377,.358,.58),(.309,.237,-.375,.3841,1)]
 middle=[(.309,.237,-.375,.3851,1),(.309,.237,-.375,.38537,1),(.309,.237,-.375,.38563,1),(.309,.237,-.375,.3862,1)]
 dome=[(.313,.238,-.373,.400,.96),(.332,.245,-.367,.425,.58),(.345,.246,-.360,.449,.40),(.352,.244,-.354,.477,.16),(.337,.224,-.343,.521,.04),(.306,.208,-.340,.570,0),(.255,.170,-.339,.619,0),(.177,.113,-.337,.657,0),(.083,.047,-.334,.676,0),(.022,.015,-.332,.678,0)]
 vs=[];fac=[];we=[];N=48
 sideLow=ring(*jawrings[4],n=N);sideHigh=ring(*dome[0],n=N)
 for ri,rr in enumerate(jawrings+middle+dome):
  for j,p in enumerate(ring(*rr,n=N)):
   a=j*2*pi/N;u=smooth((cos(a)-.30)/.42);x,y,z=p
   if 5<=ri<=9:
    t=(ri-4)/6;wide=tuple(lerp(a,b,t) for a,b in zip(sideLow[j],sideHigh[j]));x,y,z=tuple(lerp(a,b,u) for a,b in zip(wide,p))
   recess=smooth((cos(a)-.46)/.39)
   f=1-(.010 if ri in (6,9) else .115 if ri in (7,8) else 0)*recess
   x*=f*1.055;y=-.375+(y+.375)*f
   hf=1 if ri<=6 else .86 if ri==7 else .14 if ri==8 else 0
   hs=1 if ri<5 else 1-(ri-4)/6 if ri<=9 else 0
   h=lerp(hs,hf,u)*smooth((cos(a)+.67)/1.02)
   vs.append((x,y,z));weights=mixweight('Head','Jaw',h);neck=.31*smooth((y+.235)/.154)*smooth((.55-z)/.16);weights={k:v*(1-neck) for k,v in weights.items()};
   if neck>1.e-6:weights['Neck']=neck
   we.append(weights)
   if ri:
    k=ri*N+j;l=ri*N+(j+1)%N;fac.append((k-N,l-N,l,k))
 fac.extend([tuple(range(N)),tuple(range(len(vs)-N,len(vs)))])
 upper=mesh('Head.Cranium',vs,fac,we,M['skin'],head,1)
 marks=[mark((0,-.471,.631),(1,0,0),(0,-.69,-.72),.088,.092,.057,1)]
 for side in [1,-1]:
  marks.append(mark((side*.090,-.514,.581),(side,0,0),(0,.55,.84),.031,.031,.042,1));marks.append(mark((side*.297,-.314,.550),(0,1,0),(0,0,1),.036,.037,.030,1))
 paint(upper,marks,base='59bdca',ink='107d9a',sz=40)
 upper.data.materials.append(M['oral']);upper.data.materials.append(M['lipinner'])
 for i,p in enumerate(upper.data.polygons):
  ri,j=divmod(i,N)
  if ri in (6,7,8) and cos((j+.5)*2*pi/N)>.56:p.material_index=1 if ri==7 else 2
 # A tongue and mouth ceiling separate cleanly during opening.
 tongue=ell('Mouth.Tongue',(0,-.425,.360),(.174,.12,.014),'Jaw',M['tongue'],face,1)
 palate=ell('Mouth.Palate',(0,-.425,.390),(.215,.142,.015),'Head',M['oral'],face,1)
 for side,s in [('L',1),('R',-1)]:
  name='Ear.Base.'+side
  outline=[(.149,.578),(.171,.622),(.232,.670),(.292,.704),(.310,.711),(.316,.699),(.327,.639),(.330,.569),(.304,.542),(.238,.549),(.184,.560)]
  poly=[(s*x,z) for x,z in outline];ea=spherepoly('Ear.Shell.'+side,poly,[(-.358,.62),(-.354,.90),(-.343,1),(-.322,.98),(-.294,.72),(-.276,.30)],(.248*s,.59),name,M['skin'],head,2)
  inner=[(.202,.595),(.229,.637),(.283,.675),(.297,.681),(.305,.661),(.308,.620),(.301,.581),(.275,.576),(.242,.579)]
  ei=spherepoly('Ear.Inner.'+side,[(s*x,z) for x,z in inner],[(-.360,.86),(-.357,1),(-.353,.97)],(.262*s,.594),name,M['ear'],head,1)
  for e in [ea,ei]:
   for vtx in e.data.vertices:
    t0=smooth((vtx.co.z-.58)/.12);vtx.co.y=-.330+(vtx.co.y+.330)*(1-.46*t0)+.029*t0
  # each tapered canine follows the upper lip, and each toe follows a planted foot
  for li in ['Fore','Hind']:
   _,_,ank,_=limb(side,li);ax,ay,_=ank
   for j in [-1,0,1]:
    tt=j*.70;nx=ax+.092*sin(tt);ny=ay-.029-.103*cos(tt)
    rows=[zring(nx+sin(tt)*sh,ny-cos(tt)*sh,z*1.14,rw*1.20,rd*1.1,10) for z,rw,rd,sh in [(.0018,.003,.004,.024),(.004,.016,.018,.012),(.011,.020,.023,.003),(.034,.016,.016,-.006),(.045,.005,.006,-.014),(.048,.001,.002,-.017)]]
    loft('Claw.'+li+'.'+side+'.'+str(j+2),rows,'End.'+li+'.'+side,M['ivory'],limbs,1)
 # ray projection follows the actual Catmull-Clark surface. Face contours follow it rather than floating planar disks.
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();tree=BVHTree.FromObject(upper,dg)
 def sample(angle,z,off):
  a=math.radians(angle);direction=V((sin(a),-cos(a),0));c=V((0,-.349,z));p,no,_,_=tree.ray_cast(c+direction, -direction)
  if p is None:raise ValueError(('head surface',angle,z))
  return p+no*off
 # The two canines are seated directly into each new upper-lip surface.
 for side,sign in [('L',1),('R',-1)]:
  pos=sample(sign*48,.421,-.010)
  rows=[]
  for dz,rx,ry,advance,shift in [(-.058,.0013,.0015,-.006,.003),(-.048,.007,.007,-.008,.002),(-.028,.014,.011,-.008,0),(-.008,.020,.015,-.001,0),(.008,.012,.009,.009,0)]:
   rows.append(zring(pos.x+sign*shift,pos.y+advance,pos.z+dz,rx,ry,10))
  loft('Fang.'+side,rows,'Head',M['ivory'],face,1)
 def eye(side,s):
  nm='Eye.'+side;zs=[];rows=8;cols=22;vs=[];ws=[];uv=[];fs=[]
  # medial point low and sharp, lateral rim taller and rounded, like official game eyes.
  for j in range(rows+1):
   v=j/rows
   for i in range(cols+1):
    u=i/cols;theta=s*lerp(38,74,u);lo=.482-.024*u+.014*smooth((u-.82)/.18)
    h=.125*(sin(min(1,u/.81)*pi*.5)**.95)*max(0,1-max(0,(u-.87)/.13)**1.9)**.56+.0009
    z=lo+h*v;vs.append(sample(theta,z,.0016));ws.append(nm);uv.append((u,v))
    if i and j:
     k=j*(cols+1)+i;fs.append((k-cols-2,k-cols-1,k,k-1))
  artvs=len(vs);artfs=len(fs)
  for i in range(cols+1):
   u=i/cols
   for v in [0,1]:
    ang=s*lerp(38,74,u);z=.482-.022*u+.014*smooth((u-.82)/.18)+.0014*(v-.5);vs.append(sample(ang,z,-.0045));ws.append(nm);uv.append((u,v))
   if i:k=artvs+i*2;fs.append((k-2,k,k+1,k-1))
  ob=mesh('Eye.Paint.'+side,vs,fs,ws,M['eye'],face,0,uv);ob.data.materials.append(M['ink'])
  for poly in ob.data.polygons:
   if poly.index>=artfs:poly.material_index=1
  # shape key blink follows surface at every vertex, unlike scaling the entire eyeball through the cheek
  ob.shape_key_add(name='Basis');bl=ob.shape_key_add(name='Blink.'+side)
  for k,(u,v) in enumerate(uv):
   z=.482-.022*u+.014*smooth((u-.82)/.18)-.004*sin(pi*u);h=.0014 if k<artvs else (.001+.0054*sin(pi*u));bl.data[k].co=sample(s*lerp(38,74,u),z+h*(v-.5),.0017 if k<artvs else .003)
  # artist slider on armature + shape key driver installed after linking the rig
  return ob
 eyes=[eye(side,s) for side,s in [('L',1),('R',-1)]]
 # A short tapered crease above each medial lid (visible in the official artwork and HOME).
 for side,s in [('L',1),('R',-1)]:
  verts=[];f=[]
  for i in range(12):
   u=i/11;ang=s*(39+9.0*u);z=.524+.062*u-.004*u*u;w=.0002+.0015*sin(pi*u);verts.extend([sample(ang,z-w,.0012),sample(ang,z+w,.0012)])
   if i:f.append((2*i-2,2*i,2*i+1,2*i-1))
  mesh('Brow.Crease.'+side,verts,f,['Head']*len(verts),M['ink'],face,0)
 # Nostrils: two slanted thin skin-following lentils on leading snout
 for side,s in [('L',1),('R',-1)]:
  vs=[];ww2=[];fs=[]
  for rad in [.02,.5,.89,1]:
   for j in range(16):
    a=2*pi*j/16;uu=cos(a)*rad;vvv=sin(a)*rad;vs.append(sample(s*(12.0+2.1*uu),.454+.0070*uu+.0025*vvv,.0015));ww2.append('Head')
  for i in range(3):
   for j in range(16):l=i*16+j;r=i*16+(j+1)%16;fs.append((l,r,r+16,l+16))
  fs.append(tuple(range(16)));mesh('Nostril.'+side,vs,fs,ww2,M['ink'],face,0)
 return eyes
