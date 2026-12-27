from common import *
import bmesh
from mathutils.bvhtree import BVHTree
class Context:
 def __init__(self,collections,mats):
  self.cols=collections;self.mats=mats;self.objects=[]
 def reset(self):self.v=[];self.f=[];self.w=[];self.fm=[];self.uv=[]
 def vert(self,p,w):self.v.append(tuple(p));self.w.append(w if isinstance(w,dict) else {w:1.});return len(self.v)-1
 def face(self,inds,m='skin',uv=None):
  self.f.append(tuple(inds));self.fm.append(m);self.uv.append(uv)
 def done(self,name,group,sub=1):
  me=bpy.data.meshes.new(name+' · cage');me.from_pydata(self.v,[],self.f);me.update()
  ob=bpy.data.objects.new(name,me);self.cols[group].objects.link(ob)
  mns=list(dict.fromkeys(self.fm))
  for n in mns:me.materials.append(self.mats[n])
  uv=me.uv_layers.new(name='UVMap') if any(self.uv) else None
  for f,n,u in zip(me.polygons,self.fm,self.uv):
   f.material_index=mns.index(n);f.use_smooth=True
   if uv and u:
    for i,co in zip(f.loop_indices,u):uv.data[i].uv=co
  for i,ws in enumerate(self.w):
   for n,x in ws.items():
    if x>1e-6:(ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([i],x,'REPLACE')
  # unify outward winding and discard vertices inside open branch roots
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
  if sub:
   mod=ob.modifiers.new('Editable surface','SUBSURF');mod.levels=mod.render_levels=sub
  self.objects.append(ob);return ob
 def bridge(self,lo,hi,m='skin'):
  for i in range(len(lo)):self.face((lo[i],lo[(i+1)%len(lo)],hi[(i+1)%len(lo)],hi[i]),m)
 def tip(self,ids,m):self.face(ids,m)
def tube(C,centers,radii,w,n=12,side=(1,0,0),mat='skin',start=None,cap=True):
 rings=[];cs=list(map(V,centers))
 for j,(q,rd,wt) in enumerate(zip(cs,radii,w)):
  tangent=(cs[min(j+1,len(cs)-1)]-cs[max(j-1,0)]).normalized();u=V(side);u=(u-u.dot(tangent)*tangent).normalized();vv=tangent.cross(u).normalized()
  rx,ry=rd if isinstance(rd,tuple) else (rd,rd)
  pts=[q+rx*cos(2*pi*k/n)*u+ry*sin(2*pi*k/n)*vv for k in range(n)]
  if start and j==0:
   pa=[V(C.v[i]) for i in start]
   _,seq=min(((sum((pa[k]-pts[is_[(k)%n]]).length_squared for k in range(n)),is_) for sign in [1,-1] for shift in range(n) for is_ in [[(shift+sign*k)%n for k in range(n)]]),key=lambda p:p[0])
  elif not start:seq=list(range(n))
  rr=[C.vert(pts[k],wt) for k in seq];prev=rings[-1] if rings else start
  if prev:C.bridge(prev,rr,mat)
  elif cap:C.tip(list(reversed(rr)),mat)
  rings.append(rr)
 if cap:C.tip(rings[-1],mat)
 return rings
def cook(C):
 # New loft + branch topology specific to 005. z, half-width, front radius, rear radius, center y.
 cfg=[
 (.143,.065,.075,.080,.023),(.158,.100,.086,.092,.026),(.183,.140,.118,.126,.026),
 (.215,.162,.136,.147,.029),(.265,.176,.153,.151,.027),(.307,.171,.159,.148,.023),
 (.355,.163,.153,.141,.018),(.408,.150,.141,.128,.014),(.461,.137,.128,.112,.009),
 (.518,.125,.116,.104,.001),(.561,.123,.103,.096,-.006),(.595,.125,.094,.093,-.012),
 (.625,.132,.088,.088,-.017),(.649,.114,.082,.082,-.019),(.668,.083,.076,.076,-.023),
 (.696,.074,.071,.071,-.032),(.727,.079,.078,.074,-.044),
 # chin, oral fold, muzzle, bridge, brow, brow rise, sloping crown and caudally-directed blunt horn
 (.739,.092,.119,.083,-.060),(.750,.116,.166,.103,-.067),
 (.758,.135,.207,.109,-.071),(.771,.139,.214,.116,-.074),(.774,.139,.203,.117,-.074),
 (.777,.139,.196,.120,-.075),(.780,.139,.202,.122,-.076),(.783,.140,.216,.124,-.077),
 (.796,.145,.221,.129,-.077),(.817,.155,.207,.133,-.074),(.831,.158,.175,.137,-.071),
 (.851,.163,.151,.137,-.067),(.881,.165,.151,.136,-.062),(.914,.155,.143,.124,-.056),
 (.944,.141,.135,.114,-.049),(.967,.122,.119,.100,-.037),(.987,.095,.098,.079,-.016),
 (1.010,.070,.078,.063,.010),(1.039,.053,.067,.047,.043),(1.066,.040,.055,.038,.071),
 (1.086,.030,.036,.029,.089),(1.098,.017,.021,.016,.096)]
 C.reset();N=48;ids=[];holes=[];I=lambda j:(j+24)%N-24
 for sg,sd in [(1,'L'),(-1,'R')]:
  k=12*sg;holes+=[(10,13,k-3,k+3,'Arm.'+sd),(1,5,k-4,k+4,'Leg.'+sd)]
 holes.append((2,5,20,28,'Tail'))
 for i,(z,rx,fr,ba,cy) in enumerate(cfg):
  row=[]
  for j in range(N):
   th=2*pi*j/N;a=abs(I(j))*2*pi/N;c=cos(th);st=sin(th);forward=max(c,0);m=max(0,min(1,(1.62-a)/.41));m=m*m*(3-2*m);zz=z;rrx=rx;rrf=fr
   # Distinctive hooked lip: centered nose tip, small corner of muzzle raised near cheek.
   if 17<=i<=27:
    endh=.736+(i-17)*.0097;zz=zz*m+endh*(1-m)
    rrx=rrx*m+(.092+(i-17)*.00655)*(1-m)
    if 18<=i<=25:
     smile=.772-.011*math.exp(-((a-.35)/.17)**2)+.017*math.exp(-((a-1.30)/.28)**2)
     amp=max(.03,1-(a/1.52)**3)*.78
     zz=zz*(1-m)+(smile+[-.035,-.013,-.004,-.002,.0004,.0027,.006,.022][i-18]*amp)*m
   if 27<=i<=32: # inner v-shaped brow: slopes up/out and stays anatomical in profile
    zz+=.008*math.exp(-((a-1.05)/.40)**2)*math.exp(-((i-30)/2.3)**2)
   xx=rrx*st
   if 18<=i<=27 and c>0: # broaden cheeks but keep a rounded, narrower snout end
    xx*=1-.16*c**2
   yy=cy-c*(rrf if c>=0 else ba)
   if 24<=i<=31:yy-=.012*math.exp(-((a-.65)/.34)**2)*math.exp(-((i-30)/2.0)**2)
   wt=interpweight(z,[(.14,'Hips'),(.30,'Hips'),(.42,'Spine'),(.60,'Chest'),(.69,'Neck'),(.738,'Head')])
   if 16<i<24:
    jaw=[.23,.65,.90,1.,.95,.60,.08][i-17]*m;wt={n:w*(1-jaw) for n,w in wt.items()};wt['Jaw']=jaw
   # Single cranial spike sweeps behind the forehead. The distal 60 mm retains a near-parallel shaft.
   if i>=33:
    k=i-33;yy+=[0,.004,.013,.030,.052,.066][k];xx*=[1,.99,.91,.91,.92,.95][k]
   if 8<=i<=13:xx*=[1.05,1.08,1.08,1.08,1.07,1.05][i-8]
   if i<=7:yy-=.012*(1-abs(i-4)/5)*forward
   # Deeper pear barrel and round projecting nose. Central lower jaw hangs under the raised cheek commissure.
   if i<=8:
    xx*=1+.11*max(0,1-abs(i-4)/6);yy+=.009*max(0,1-abs(i-4)/6)
   if 17<=i<=26:
    zz += [-.021,-.018,-.010,-.004,-.002,.001,.002,.005,.008,.008][i-17]*forward**1.7
    zz += .018*math.exp(-((a-1.24)/.30)**2)*math.exp(-((i-22)/5.0)**2)
    xx *= 1+.075*forward**2
    yy -= .014*forward**2*math.exp(-((i-24)/3.4)**2)
   # Raised nasal bridge sits between recessed eye openings, with soft lateral crease, rather than a flat graphic eyebrow.
   if 26<=i<=32:
    rr=.024*math.exp(-((a-.35)/.20)**2)*math.exp(-((zz-.875)/.06)**2)-.007*math.exp(-((a-.55)/.11)**2)*math.exp(-((zz-.888)/.06)**2)
    yy-=rr*forward;xx+=rr*.45*st
   # Oral recess: the inner wall moves inward between lip loops rather than stretching a flat stripe across the open jaw.
   if 20<=i<=24:
    rec=[.002,.022,.048,.030,.001][i-20]*m;xx-=rec*st;yy+=rec*c
   if 27<=i<=32:
    yy -= .018*math.exp(-((a-.58)/.22)**2)*math.exp(-((i-29.5)/1.45)**2)
   row.append(C.vert((xx,yy,zz),wt))
  ids.append(row)
 def v(i,j):return ids[i][j%N]
 for i in range(len(cfg)-1):
  for j in range(N):
   if any(lo<=i<hi and (j-a)%N<b-a for lo,hi,a,b,n in holes):continue
   mt=('tongue' if i==21 else 'mouth') if i in [20,21,22,23] and abs(I(j+.5))*2*pi/N<1.45 else ('belly' if i<16 else 'skin')
   u0=.5+(I(j+.5)-.5)/N;u1=u0+1/N;t0=cfg[i][0]/1.12;t1=cfg[i+1][0]/1.12
   C.face([v(i,j),v(i,j+1),v(i+1,j+1),v(i+1,j)],mt,[(u0,t0),(u1,t0),(u1,t1),(u0,t1)] if mt=='belly' else None)
 C.tip(ids[0][::-1],'belly');C.tip(ids[-1],'skin')
 for l,h,a,b,nm in holes:
  start=[v(l,j) for j in range(a,b)]+[v(ii,b) for ii in range(l,h)]+[v(h,j) for j in range(b,a,-1)]+[v(ii,a) for ii in range(h,l,-1)]
  if nm=='Tail':
   pts=[(0,.164,.222),(.003,.204,.192),(.008,.25,.168),(.013,.310,.154),(.017,.380,.149),(.018,.446,.154),(.019,.516,.166),(.020,.586,.187),(.020,.651,.220),(.019,.699,.268),(.018,.730,.330),(.016,.747,.405),(.015,.750,.454)]
   radii=[(.091,.085),(.092,.084),(.087,.076),(.080,.069),(.071,.063),(.063,.056),(.057,.050),(.049,.044),(.041,.037),(.032,.030),(.025,.024),(.018,.018),(.013,.014)]
   ws=[interpweight(j,[(0,'Hips')]+[(j*2+1,'Tail.%02d'%(j+1)) for j in range(6)]) for j in range(len(pts))]
   inds=tube(C,pts,radii,ws,len(start),start=start)
   for j,(aa,bb) in enumerate(zip([start]+inds,inds)):
    def uv(row,k):
     t=max(0,k);q=V(pts[t]) if k>=0 else V((0,.135,.222));tv=(V(pts[min(t+1,len(pts)-1)])-V(pts[max(t-1,0)])).normalized();u=V((1,0,0));u=(u-u.dot(tv)*tv).normalized();dn=tv.cross(u).normalized()
     return [(math.atan2((V(C.v[ix])-q).dot(u),(V(C.v[ix])-q).dot(dn))/(2*pi)+.5,max(0,(k+1)/len(pts))) for ix in row]
    ua,ub=uv(aa,j-1),uv(bb,j)
    for i in range(len(aa)):
     k=(i+1)%len(aa);ix=C.f.index((aa[i],aa[k],bb[k],bb[i]));uvw=[ua[i],ua[k],ub[k],ub[i]]
     if max(u for u,vv in uvw)-min(u for u,vv in uvw)>.5:uvw=[(u+1 if u<.5 else u,vv) for u,vv in uvw]
     C.fm[ix]='tailpaint';C.uv[ix]=uvw
   continue
  kind,sd=nm.split('.');sg=1 if sd=='L' else -1
  if kind=='Arm':
   pts=[(.143,-.012,.616),(.167,-.009,.594),(.207,-.003,.572),(.250,.001,.549),(.268,-.003,.535),(.275,-.022,.514),(.287,-.058,.480),(.302,-.095,.448),(.315,-.126,.419),(.324,-.141,.397),(.331,-.151,.373)]
   rs=[(.051,.048),(.046,.044),(.038,.037),(.037,.037),(.041,.041),(.043,.044),(.044,.045),(.051,.053),(.063,.056),(.069,.052),(.060,.042)]
   ks=[(0,'Upper.'+nm),(3,'Upper.'+nm),(5.5,'Lower.'+nm),(7,'Lower.'+nm),(9,'End.'+nm)];u=(0,1,0)
  else:
   pts=[(.141,.020,.261),(.159,.006,.243),(.179,-.036,.209),(.186,-.065,.185),(.187,-.074,.163),(.187,-.061,.142),(.192,-.025,.112),(.200,.007,.083),(.202,.007,.064),(.203,-.016,.045),(.204,-.062,.035),(.205,-.103,.033),(.205,-.129,.029)]
   rs=[(.099,.093),(.105,.102),(.103,.095),(.096,.090),(.089,.085),(.083,.079),(.077,.069),(.069,.055),(.070,.046),(.077,.042),(.083,.035),(.082,.033),(.070,.024)]
   ks=[(0,'Upper.'+nm),(2.8,'Upper.'+nm),(5.5,'Lower.'+nm),(7.4,'Lower.'+nm),(8.8,'End.'+nm)];u=(1,0,0)
  if kind=='Arm':pts=[armshape(p) for p in pts]
  tube(C,[(sg*x,y,z) for x,y,z in pts],rs,[interpweight(j,ks) for j in range(len(pts))],len(start),side=u,start=start)
 for k,((x,y,z),w) in enumerate(zip(C.v,C.w)):
  if z<.024 and any(n.startswith('End.Leg.') for n in w):
   f=max(0,min(1,(z-.014)/.010));C.v[k]=(x,y,z*f*f*(3-2*f))
 return C.done('Skin · continuous head body limbs and tail',0,1)
def parts(C,body):
 bpy.context.view_layer.update();tree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
 def project(th,z,off):
  d=V((sin(th),-cos(th),0));origin=V((0,-.064,z))+d*.9;p,no,idx,dist=tree.ray_cast(origin,-d,1.1)
  if p is None:raise RuntimeError((th,z))
  return p+no*off
 def part(n,pts,rs,wt,m,side=(1,0,0)):
  C.reset();tube(C,pts,rs,wt if isinstance(wt,list) else [wt]*len(pts),10,side=side,mat=m)
  if n.startswith(('Toe','Claw.Foot')):C.v=[(x,y,max(.0023,z)) for x,y,z in C.v]
  return C.done(n,2,1)
 for sd,sg in [('L',1),('R',-1)]:
  for k,dx in enumerate([-.052,0,.050]):
   # Three red digital knuckles, each with a long ivory hooked keratin sheath.
   ax,ay,az=armshape((.331+dx*.84,-.147-.011*(1-abs(dx)/.047),.387+.009*abs(dx)/.047));aa=V((sg*ax,ay,az));bb=aa+V((sg*(dx*.17),-.020,-.024))
   part(f'Finger.{k+1}.{sd}',[aa,aa.lerp(bb,.36),bb],[.021,.020,.018],'End.Arm.'+sd,'skin')
   tip=bb+V((sg*dx*.10,-.021,-(.049 if k==1 else .040)))
   part(f'Claw.Hand.{k+1}.{sd}',[bb+V((0,.002,.006)),bb,bb.lerp(tip,.4)+V((0,-.003,0)),bb.lerp(tip,.78)+V((0,-.003,0)),tip],[.0152,.017,.0138,.006,.0010],'End.Arm.'+sd,'claw')
   a=V((sg*(.205+dx*.88),-.104+.012*abs(dx)/.047,.033));b=V((sg*(.205+dx*1.19),-.163+.014*abs(dx)/.047,.025));t=b+V((sg*dx*.20,-(.056 if k==1 else .043),-.019))
   part(f'Toe.{k+1}.{sd}',[a,a.lerp(b,.32),a.lerp(b,.75),b],[.031,.030,.026,.022],'End.Leg.'+sd,'skin')
   part(f'Claw.Foot.{k+1}.{sd}',[b+V((0,.017,.005)),b+V((0,.007,.004)),b,b.lerp(t,.55)+V((0,0,.004)),t],[.021,.0215,.019,.012,.0014],'End.Leg.'+sd,'claw')
  # Conformal triangular socket. The upper contour climbs caudally rather than making round baby dragon eyes.
  def eye(s,t):
   th=sg*(.50+.85*s-.028*t*s);base=.850+.010*(s-.5)+.002*cos(2*pi*s)
   height=(.002+.066*max(0,sin(s*pi/2))**1.16)*max(.025,1-max(0,(s-.82)/.18)**1.45)
   return th,base,t*height
  C.reset();grid=[];sh=[];rows=10;cols=20
  for j in range(rows+1):
   row=[]
   for i in range(cols+1):
    u=i/cols;t=j/rows;th,b,dz=eye(u,t);row.append(C.vert(project(th,b+dz,.0013),'Eye.'+sd))
    sh.append(project(th,b+.0018*(t-.5),.00052 if t>=.99 else -.00185))
   grid.append(row)
  for j in range(rows):
   for i in range(cols):C.face([grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]],'eye',[(i/cols,j/rows),((i+1)/cols,j/rows),((i+1)/cols,(j+1)/rows),(i/cols,(j+1)/rows)])
  o=C.done('Eye.Pigment.'+sd,4,0);o.shape_key_add(name='Basis');ky=o.shape_key_add(name='Blink.'+sd)
  for i,p in enumerate(sh):ky.data[i].co=p
  # Oral teeth sit behind the lip when closed, visible when Jaw pitches in Attack.
  for k,(th,zz,le) in enumerate([(.43,.787,.014),(.76,.801,.015)]):
   base=project(sg*th,zz,0)-V((sg*sin(th),-cos(th),0))*.011;tip=base+V((0,.002,-le))
   part(f'Tooth.{k+1}.{sd}',[base+V((0,0,.005)),base,base.lerp(tip,.7),tip],[.006,.0065,.003,.0008],'Head','claw')
  # A weighted flush sculpted brow follows the sharp outer edge. No decorative eyebrows or ink stripes.
  C.reset();rr=[]
  for i in range(23):
   u=i/22;th,b,dz=eye(u,1);h=.004+.005*sin(pi*u);rr.append([C.vert(project(th,b+dz+h*k,.00018+.0026*sin(pi*u)*sin(pi*k)),'Head') for k in [0,.3,1]])
  for a,b in zip(rr,rr[1:]):
   for j in range(2):C.face([a[j],b[j],b[j+1],a[j+1]],'skin')
  C.done('Supraorbital ridge.'+sd,1,0)
  C.reset();tt=sg*.235;base=.8140;q=C.vert(project(tt,base,.00135),'Head');ring=[]
  for k in range(24):
   a=2*pi*k/24;th=sg*(.235+.052*cos(a));zz=base+.0060*sin(a)+.0027*cos(a);ring.append(C.vert(project(th,zz,.00149),'Head'))
  for i in range(24):C.face([q,ring[i],ring[(i+1)%24]],'ink')
  C.done('Naris.'+sd,4,0)
 # Large swept flame with each tongue branching from a hole in the common flame shell.
 C.reset();N=24;rings=[]
 ringspec=[(.423,.012,.014,0,0),(.448,.029,.030,0,0),(.471,.047,.040,.001,0),(.498,.065,.051,.003,-.001),(.534,.076,.062,.001,-.002),(.575,.076,.060,-.004,-.005),(.619,.064,.049,-.013,-.010),(.659,.050,.040,-.025,-.020),(.702,.035,.029,-.040,-.034),(.742,.022,.021,-.052,-.052),(.775,.012,.012,-.063,-.067),(.811,.0018,.002,-.079,-.071)]
 holes=[(4,6,2,6,.658,.034,-.016),(4,6,10,14,.705,-.010,.024),(3,5,17,21,.642,.016,.018)]
 def w(z):return interpweight(z,[(.42,'Flame.Base'),(.50,'Flame.Base'),(.70,'Flame.Tip')])
 for j,(z,rx,ry,ox,oy) in enumerate(ringspec):
  row=[]
  for k in range(N):
   t=2*pi*k/N;sw=sin(3*t+.3)+.46*cos(5*t+j*.27)
   row.append(C.vert((.015+ox+rx*cos(t)*(1+.11*sw),.750+oy+ry*sin(t)*(1+.11*sw),z+.014*sw*max(0,1-abs(j-5)/4)),w(z)))
  rings.append(row)
 for j in range(len(rings)-1):
  for k in range(N):
   if any(l<=j<h and a<=k<b for l,h,a,b,*_ in holes):continue
   u=k/N;b=(k+1)/N;l=j/(len(rings)-1);h=(j+1)/(len(rings)-1)
   C.face([rings[j][k],rings[j][(k+1)%N],rings[j+1][(k+1)%N],rings[j+1][k]],'fire',[(u,l),(b,l),(b,h),(u,h)])
 C.tip(rings[0][::-1],'fire');C.tip(rings[-1],'fire')
 for l,h,a,b,zt,ox,oy in holes:
  start=[rings[l][j] for j in range(a,b)]+[rings[ii][b] for ii in range(l,h)]+[rings[h][j] for j in range(b,a,-1)]+[rings[ii][a] for ii in range(h,l,-1)]
  avg=sum([V(C.v[i]) for i in start],V((0,0,0)))/len(start);th=(a+b)*pi/N;out=V((cos(th),sin(th),0));end=avg+out*.051+V((ox*.25,oy*.25,zt-avg.z));rr=start[:]
  for s in [.25,.5,.77,.98]:
   center=avg.lerp(end,s)+out*(.026*sin(s*pi));new=[]
   for idx in start:
    delta=V(C.v[idx])-avg;p=center+delta*(1-s)**.78;new.append(C.vert(p,w(p.z)))
   for i in range(len(rr)):
    u=i/len(rr);v=(i+1)/len(rr);lo=(center.z-.44)/.36-.06;hi=(center.z-.44)/.36+.09;C.face([rr[i],rr[(i+1)%len(rr)],new[(i+1)%len(rr)],new[i]],'fire',[(u,lo),(v,lo),(v,hi),(u,hi)])
   rr=new
  C.tip(rr,'fire')
 # Taper the shorter forks and gather the tip of the main flame, matching the lopsided plume.
 C.v=[(x-.031*(max(0,z-.49)/.32)**1.8+.019*sin(pi*max(0,min(1,(z-.49)/.32))),y+.037*((max(0,z-.49)/.32)**1.3),z-.20*max(0,z-.445)) for x,y,z in C.v]
 fobj=C.done('Tail flame · fused tongues',3,1)
 from fair import untangle
 untangle(fobj,weights=False)
