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
 ys=[-.355,-.322,-.30,-.25,-.2,-.15,-.10,-.05,.015,.085,.14,.185,.23,.275,.32,.366,.405,.447,.476]
 N=32;grid=[]
 for y in ys:
  t=(y-.06)/.42;q=max(.012,1-t*t)**.45;rx=.312*q;rz=.245*q;z0=.40+.013*cos((y+.2)*3.1)
  grid.append([v((rx*sin(a),(.34+(y-.34)*.55 if y>.34 else y),z0+rz*cos(a)-.076*max(0,-cos(a))**1.18*q),torso_w(y)) for a in [j*2*pi/N for j in range(N)]])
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
   (.24,joint[0],joint[1],.101,.112),(.46,joint[0],joint[1],.108,.119),(.65,lerp(joint[0],ank[0],.60),lerp(joint[1],ank[1],.60),.107,.115),(.80,ank[0],ank[1]-.012,.102,.105),(.92,ank[0]+.002*s,ank[1]-.026,.095,.100),(.991,ank[0]+.002*s,ank[1]-.031,.076,.079),(1.,ank[0]+.002*s,ank[1]-.031,.055,.054)]):
   new=[]
   for j in range(len(ring)):
    ag0=angles[0]+turn*2*pi*j/len(ring);angle=.52*angles[j]+.48*ag0;ex=cx+rx*cos(angle);ey=cy+ry*sin(angle);e=smooth(min(1,t*1.62));px=lerp(socket[j,0],ex,e);py=lerp(socket[j,1],ey,e);pz=socket[j,2]*(1-t)
    new.append(v((px,py,pz),socketWeight(t)))
   for j in range(len(ring)):ff.append((ring[j-1],ring[j],new[j],new[j-1]))
   ring=new
  ff.append(tuple(ring))
 # unreferenced grid vertices inside holes are discarded
 used=sorted(set(x for f in ff for x in f));idx={v:i for i,v in enumerate(used)}
 skin=mesh('Body.Continuous', [vv[i] for i in used],[tuple(idx[q] for q in f) for f in ff],[ww[i] for i in used],M['skin'],body,1)
 marks=[]
 for side in [1,-1]:
  for cen,rad,k in [((.26,.16,.483),(.067,.075,.10),0),((.22,.065,.50),(.032,.035,.10),1),((.21,.267,.187),(.044,.053,.12),2),((.282,-.238,.101),(.021,.024,.091),1)]:
   x,y,z=cen;marks.append(mark((x*side,y,z),(0,1,0),(0,0,1),*rad,k))
 for x,y,z,s,k in [(-.09,.44,.326,.046,1),(.061,.46,.306,.055,2)]:marks.append(mark((x,y,z),(1,0,0),(0,0,1),s,s,.06,k))
 for sign in [-1,1]:
  marks.append(mark((.26*sign,-.261,.190),(.55*sign,.85,0),(0,0,1),.055,.062,.085,2))
  marks.append(mark((.24*sign,.016,.510),(0,1,0),(0,0,1),.020,.050,.082,1))
 paint(skin,marks,base='5ac2d3',ink='107d9a')
 # Fused sculpted head silhouette: mouth opening is backed by dark oral lining
 # and full articulated lower jaw; neutral lips share their projected outline.
 def ring(rx,ry,y,z,bend=0,n=48):
  out=[]
  for j in range(n):
   a=j*2*pi/n;x=sin(a);f=cos(a);xh=math.copysign(abs(x)**.91,x);yh=math.copysign(abs(f)**.92,f)
   ripple=-.0055*cos(6*a)*max(0,f)**2+.032*abs(sin(a))**1.8+.012*(1-f)/2
   out.append((rx*xh,y-ry*yh,z+bend*ripple))
  return out
 # Paired lip loops form a recessed cavity only at the *front*. Rear of the jaw and cheek share a continuous cage.
 # r:(x/y radii, y centre, z, ripple). Rows 6..9 fold into the oral cavity and are colored separately.
 jawrings=[(.045,.033,-.357,.229,0),(.147,.105,-.367,.238,0),(.237,.168,-.374,.267,0),(.294,.207,-.377,.310,.16),(.313,.224,-.377,.351,.48),(.321,.234,-.375,.378,1)]
 middle=[(.321,.234,-.375,.3835,1),(.321,.234,-.375,.3843,1),(.321,.234,-.375,.3849,1),(.321,.234,-.375,.3858,1)]
 dome=[(.328,.239,-.373,.397,.98),(.341,.246,-.367,.421,.67),(.346,.244,-.356,.460,.25),(.341,.231,-.34,.505,.04),(.322,.207,-.327,.555,0),(.272,.170,-.322,.600,0),(.191,.123,-.322,.627,0),(.085,.052,-.320,.639,0),(.021,.015,-.32,.638,0)]
 vs=[];fac=[];we=[];N=48
 for ri,rr in enumerate(jawrings+middle+dome):
  for j,p in enumerate(ring(*rr,n=N)):
   a=j*2*pi/N;u=smooth((cos(a)-.20)/.42);x,y,z=p
   f=1-(.030 if ri in (6,9) else .19 if ri in (7,8) else 0)*u
   x*=f*1.055;y=-.375+(y+.375)*f
   # low cheek is blended from the real hinge; inside mouth rows split at the lip.
   h=(1 if ri<=6 else .86 if ri==7 else .14 if ri==8 else 0)*smooth((cos(a)+.70)/1.0)
   vs.append((x,y,z));weights=mixweight('Head','Jaw',h);neck=.22*smooth((y+.21)/.12)*smooth((.52-z)/.13);weights={k:v*(1-neck) for k,v in weights.items()};
   if neck>1.e-6:weights['Neck']=neck
   we.append(weights)
   if ri:
    k=ri*N+j;l=ri*N+(j+1)%N;fac.append((k-N,l-N,l,k))
 fac.extend([tuple(range(N)),tuple(range(len(vs)-N,len(vs)))])
 upper=mesh('Head.Cranium',vs,fac,we,M['skin'],head,1)
 marks=[mark((0,-.472,.594),(1,0,0),(0,-.76,-.65),.068,.070,.044,1)]
 for side in [1,-1]:
  marks.append(mark((side*.087,-.502,.566),(side,0,0),(0,.55,.84),.031,.031,.042,1));marks.append(mark((side*.295,-.310,.537),(0,1,0),(0,0,1),.036,.037,.030,1))
 paint(upper,marks,base='5ac2d3',ink='107d9a',sz=40)
 upper.data.materials.append(M['oral'])
 for i,p in enumerate(upper.data.polygons):
  ri,j=divmod(i,N)
  if ri in (6,7,8) and cos((j+.5)*2*pi/N)>.20:p.material_index=1
 # A tongue and mouth ceiling separate cleanly during opening.
 tongue=ell('Mouth.Tongue',(0,-.426,.375),(.186,.12,.014),'Jaw',M['tongue'],face,1)
 palate=ell('Mouth.Palate',(0,-.425,.388),(.223,.145,.015),'Head',M['oral'],face,1)
 for side,s in [('L',1),('R',-1)]:
  name='Ear.Base.'+side
  outline=[(.149,.567),(.163,.607),(.228,.648),(.288,.68),(.304,.684),(.311,.669),(.318,.618),(.323,.555),(.301,.523),(.236,.530),(.182,.544)]
  poly=[(s*x,z) for x,z in outline];ea=spherepoly('Ear.Shell.'+side,poly,[(-.364,.63),(-.358,.90),(-.341,1),(-.313,1.02),(-.26,.85),(-.231,.50)],(.248*s,.59),name,M['skin'],head,2)
  inner=[(.207,.579),(.23,.612),(.277,.644),(.287,.647),(.295,.634),(.298,.598),(.294,.564),(.274,.55),(.248,.553)]
  ei=spherepoly('Ear.Inner.'+side,[(s*x,z) for x,z in inner],[(-.372,.88),(-.369,1),(-.361,.96)],(.262*s,.594),name,M['ear'],head,1)
  # each tapered canine follows the upper lip, and each toe follows a planted foot
  a=.78;xx=.339*sin(a)*s;yy=-.375-.233*cos(a)
  loft('Fang.'+side,[zring(xx+s*sh,yy+dy,z,rx,ry,10) for z,rx,ry,sh,dy in [(.345,.002,.002,.003,-.004),(.354,.010,.009,.002,-.004),(.376,.020,.015,0,-.003),(.390,.024,.018,0,0),(.398,.013,.011,0,.003)]],'Head',M['ivory'],face,1)
  for li in ['Fore','Hind']:
   _,_,ank,_=limb(side,li);ax,ay,_=ank
   for j in [-1,0,1]:
    tt=j*.63;nx=ax+.088*sin(tt);ny=ay-.029-.100*cos(tt)
    rows=[zring(nx+sin(tt)*sh,ny-cos(tt)*sh,z*1.14,rw*1.20,rd*1.1,10) for z,rw,rd,sh in [(.0018,.003,.004,.024),(.004,.015,.018,.012),(.011,.019,.023,.003),(.027,.014,.015,-.006),(.040,.005,.006,-.014),(.043,.001,.002,-.017)]]
    loft('Claw.'+li+'.'+side+'.'+str(j+2),rows,'End.'+li+'.'+side,M['ivory'],limbs,1)
 # ray projection follows the actual Catmull-Clark surface. Face contours follow it rather than floating planar disks.
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();tree=BVHTree.FromObject(upper,dg)
 def sample(angle,z,off):
  a=math.radians(angle);direction=V((sin(a),-cos(a),0));c=V((0,-.349,z));p,no,_,_=tree.ray_cast(c+direction, -direction)
  if p is None:raise ValueError(('head surface',angle,z))
  return p+no*off
 def eye(side,s):
  nm='Eye.'+side;zs=[];rows=8;cols=22;vs=[];ws=[];uv=[];fs=[]
  # medial point low and sharp, lateral rim taller and rounded, like official game eyes.
  for j in range(rows+1):
   v=j/rows
   for i in range(cols+1):
    u=i/cols;theta=s*lerp(34,73,u);lo=.458+.002*u+.008*u**3
    h=.115*(sin(min(1,u*1.05)*pi*.54)**.78)*max(0,1-max(0,(u-.92)/.08)**2.4)**.55+.0008
    z=lo+(h)*v+.006*u;vs.append(sample(theta,z,.0016));ws.append(nm);uv.append((u,v))
    if i and j:
     k=j*(cols+1)+i;fs.append((k-cols-2,k-cols-1,k,k-1))
  artvs=len(vs);artfs=len(fs)
  for i in range(cols+1):
   u=i/cols
   for v in [0,1]:
    ang=s*lerp(34,73,u);z=.464+.014*u+.0014*(v-.5);vs.append(sample(ang,z,-.0045));ws.append(nm);uv.append((u,v))
   if i:k=artvs+i*2;fs.append((k-2,k,k+1,k-1))
  ob=mesh('Eye.Paint.'+side,vs,fs,ws,M['eye'],face,0,uv);ob.data.materials.append(M['ink'])
  for poly in ob.data.polygons:
   if poly.index>=artfs:poly.material_index=1
  # shape key blink follows surface at every vertex, unlike scaling the entire eyeball through the cheek
  ob.shape_key_add(name='Basis');bl=ob.shape_key_add(name='Blink.'+side)
  for k,(u,v) in enumerate(uv):
   z=.464+.014*u-.004*sin(pi*u);h=.0014 if k<artvs else (.001+.0054*sin(pi*u));bl.data[k].co=sample(s*lerp(34,73,u),z+h*(v-.5),.0017 if k<artvs else .003)
  # artist slider on armature + shape key driver installed after linking the rig
  return ob
 eyes=[eye(side,s) for side,s in [('L',1),('R',-1)]]
 # A short tapered crease above each medial lid (visible in the official artwork and HOME).
 for side,s in [('L',1),('R',-1)]:
  verts=[];f=[]
  for i in range(12):
   u=i/11;ang=s*(39+8.0*u);z=.511+.063*u-.007*u*u;w=.0002+.0015*sin(pi*u);verts.extend([sample(ang,z-w,.0012),sample(ang,z+w,.0012)])
   if i:f.append((2*i-2,2*i,2*i+1,2*i-1))
  mesh('Brow.Crease.'+side,verts,f,['Head']*len(verts),M['ink'],face,0)
 # Nostrils: two slanted thin skin-following lentils on leading snout
 for side,s in [('L',1),('R',-1)]:
  vs=[];ww2=[];fs=[]
  for rad in [.02,.5,.89,1]:
   for j in range(16):
    a=2*pi*j/16;uu=cos(a)*rad;vvv=sin(a)*rad;vs.append(sample(s*(11.4+2.0*uu),.443+.0055*uu+.0026*vvv,.0015));ww2.append('Head')
  for i in range(3):
   for j in range(16):l=i*16+j;r=i*16+(j+1)%16;fs.append((l,r,r+16,l+16))
  fs.append(tuple(range(16)));mesh('Nostril.'+side,vs,fs,ww2,M['ink'],face,0)
 return eyes
