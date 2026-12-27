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
 # Continuous skin shell; mouth loops form inner palate and lower oral wall rather than a decorative strip.
 cfg=[(.061,.031,.042,.019),(.074,.052,.063,.022),(.091,.075,.086,.023),(.111,.093,.104,.023),(.145,.108,.109,.021),(.181,.110,.110,.014),(.217,.105,.104,.006),(.254,.096,.090,-.004),(.284,.090,.082,-.010),(.310,.083,.077,-.009),(.330,.080,.083,-.013),(.345,.080,.090,-.019),(.359,.086,.099,-.028),(.369,.100,.109,-.036),(.379,.114,.114,-.040),(.390,.123,.117,-.043),(.402,.128,.121,-.043),(.408,.128,.120,-.043),(.414,.119,.105,-.041),(.418,.118,.102,-.041),(.424,.128,.118,-.042),(.430,.132,.119,-.041),(.444,.132,.119,-.037),(.462,.131,.114,-.033),(.484,.128,.109,-.031),(.508,.123,.109,-.028),(.531,.115,.103,-.025),(.553,.104,.092,-.024),(.575,.088,.078,-.023),(.591,.062,.055,-.022),(.602,.030,.027,-.022),(.608,.008,.007,-.024)]
 C.reset();N=40;ids=[];holes=[]
 def v(i,t):return ids[i][t%N]
 def addhole(l,h,a,b,n):holes.append((l,h,a,b,n))
 for s,n in [(1,'L'),(-1,'R')]:
  tab=10*s;addhole(7,10,tab-3,tab+3,'Arm.'+n);addhole(1,5,tab-3,tab+3,'Leg.'+n)
 addhole(2,5,16,24,'Tail')
 def I(t):return (t+20)%N-20
 def inhole(i,t):
  return any(l<=i<h and (t-a)%N < b-a for l,h,a,b,n in holes)
 for i,(z,rx,ry,cy) in enumerate(cfg):
  row=[]
  for j in range(N):
   th=2*pi*j/N;a=abs(I(j))*2*pi/N;fr=max(0,cos(th));kk=max(0,min(1,(1.47-a)/.28));kk=kk*kk*(3-2*kk)
   # Feather the dense lip loops into an ordinary cheek profile behind the commissure.
   if 14<=i<=22:
    backz=.379+(i-14)*.008125;cz=backz*(1-kk)+z*kk
    plain=[.104,.110,.116,.121,.125,.129,.131,.132,.132][i-14];rrx=rx*kk+plain*(1-kk)
    rry=ry*kk+(.103+(i-14)*.0010)*(1-kk);ccy=cy*kk+(-.030-(i-14)*.000625)*(1-kk)
    if 15<=i<=21:
     amp=max(.045,1-(a/1.16)**2.5)
     t=min(1,a/1.16);smile=.403+.022*t*t+.006*t**4
     # Shape the actual aperture: rounded muzzle above, a deeper lower lip at center, and tapering commissures.
     val=smile+[-.026,-.019,-.013,-.009,.004,.013,.021][i-15]*amp
     cz=cz*(1-kk)+val*kk
    if i==14:cz-=.006*fr**2
   else:cz=z;rrx=rx;rry=ry;ccy=cy
   p=(rrx*sin(th),ccy-rry*cos(th),cz)
   wt=interpweight(z,[(.060,'Hips'),(.145,'Hips'),(.214,'Spine'),(.303,'Chest'),(.35,'Neck'),(.382,'Head')]) if z<.383 else {'Head':1.}
   if 13<=i<=19:
    jaw=[.15,.48,.85,1.,1.,.69,.10][i-13]*kk;wt={n:w*(1-jaw) for n,w in wt.items()};wt['Jaw']=jaw
   row.append(C.vert(p,wt))
  ids.append(row)
 for i in range(len(cfg)-1):
  for j in range(N):
   if inhole(i,j):continue
   corners=[v(i,j),v(i,j+1),v(i+1,j+1),v(i+1,j)]
   oral=i in [17,18,19] and abs(I(j+.5))*2*pi/N<1.10
   m=('tongue' if i==17 else 'mouth') if oral else ('belly' if i<13 else 'skin')
   t0=I(j+.5)-.5;u0=.5+t0/N;u1=u0+1/N
   C.face(corners,m,[(u0,cfg[i][0]/.63),(u1,cfg[i][0]/.63),(u1,cfg[i+1][0]/.63),(u0,cfg[i+1][0]/.63)] if m=='belly' else None)
 C.tip(list(reversed(ids[0])),'belly');C.tip(ids[-1],'skin')
 for l,h,a,b,nm in holes:
  start=[v(l,j) for j in range(a,b)]+[v(ii,b) for ii in range(l,h)]+[v(h,j) for j in range(b,a,-1)]+[v(ii,a) for ii in range(h,l,-1)]
  if nm=='Tail':
   points=[(0,.121,.128),(.001,.150,.121),(.003,.179,.118),(.005,.209,.119),(.006,.239,.122),(.008,.266,.135),(.009,.291,.154),(.010,.310,.180),(.011,.326,.211),(.012,.337,.244),(.012,.343,.278),(.012,.344,.300)]
   radii=[(.047,.048),(.046,.047),(.042,.043),(.036,.038),(.030,.033),(.025,.028),(.020,.023),(.015,.018),(.012,.015),(.009,.012),(.0065,.009),(.005,.007)]
   ws=[interpweight(j,[(0,'Tail.01'),(2,'Tail.02'),(4,'Tail.03'),(6,'Tail.04'),(8.5,'Tail.05'),(10.5,'Tail.06')]) for j in range(len(points))]
   radii=radii
   points=[tailpose(p) for p in points];inds=tube(C,points,radii,ws,len(start),start=start)
   # Cylindrical UV follows tail tangent, with continuous rounded boundary instead of material steps.
   for j,(aa,bb) in enumerate(zip([start]+inds,inds)):
    def coords(row,kk):
     t=max(0,min(len(points)-1,kk));cc=V(points[t]) if kk>=0 else V((0,.098,.127));tangent=(V(points[min(t+1,len(points)-1)])-V(points[max(0,t-1)])).normalized();u=V((1,0,0));u=(u-u.dot(tangent)*tangent).normalized();down=tangent.cross(u).normalized()
     return [(math.atan2((V(C.v[ix])-cc).dot(u),(V(C.v[ix])-cc).dot(down))/(2*pi)+.5,max(0,(kk+1)/len(points))) for ix in row]
    aa_uv,bb_uv=coords(aa,j-1),coords(bb,j)
    for i in range(len(aa)):
     q=(i+1)%len(aa);fc=(aa[i],aa[q],bb[q],bb[i]);uv=[aa_uv[i],aa_uv[q],bb_uv[q],bb_uv[i]]
     if max(u for u,vv in uv)-min(u for u,vv in uv)>.5:uv=[(u+1 if u<.5 else u,vv) for u,vv in uv]
     ix=C.f.index(fc);C.fm[ix]='tailpaint';C.uv[ix]=uv
   continue
  kind,side=nm.split('.');s=1 if side=='L' else -1;bn=lambda n:n+'.'+nm
  if kind=='Arm':
   pts=[(.089,-.006,.309),(.106,-.017,.292),(.125,-.035,.273),(.142,-.052,.252),(.154,-.072,.231),(.165,-.090,.212),(.175,-.101,.203),(.186,-.111,.194),(.195,-.118,.187)]
   radii=[(.040,.041),(.037,.039),(.033,.035),(.030,.031),(.028,.028),(.024,.024),(.026,.023),(.028,.022),(.025,.020)]
   ws=[interpweight(j,[(0,bn('Upper')),(1.8,bn('Upper')),(3.4,bn('Lower')),(5.2,bn('End'))]) for j in range(len(pts))];sideaxis=(s*.45,.82,.42)
  else:
   pts=[(.082,.022,.140),(.094,.008,.121),(.098,-.012,.099),(.100,-.017,.081),(.099,-.009,.059),(.099,.002,.042),(.101,.002,.032),(.104,-.007,.025),(.105,-.023,.022),(.107,-.043,.022),(.110,-.057,.021)]
   radii=[(.052,.052),(.050,.050),(.047,.045),(.040,.041),(.033,.034),(.031,.028),(.037,.027),(.044,.023),(.048,.022),(.046,.020),(.036,.014)]
   ws=[interpweight(j,[(0,bn('Upper')),(1.7,bn('Upper')),(3.6,bn('Lower')),(5.4,bn('End'))]) for j in range(len(pts))];sideaxis=(1,0,0)
  pts=[(s*x,y,z) for x,y,z in pts]
  rings=tube(C,pts,radii,ws,len(start),sideaxis,start=start,cap=kind!='Arm')
  if kind=='Arm':
   q=V(pts[-1]);t=(q-V(pts[-2])).normalized();u=V(sideaxis);u=(u-u.dot(t)*t).normalized();vv=t.cross(u).normalized();raw=rings[-1];count=len(raw)
   rr=[min(raw,key=lambda k:(V(C.v[k])-(q+radii[-1][0]*cos(2*pi*i/count)*u+radii[-1][1]*sin(2*pi*i/count)*vv)).length_squared) for i in range(count)]
   assert len(set(rr))==18
   wt=bn('End')
   def chord(a,b):
    return [C.vert(V(C.v[a]).lerp(V(C.v[b]),f),wt) for f in [.333,.667]]
   c1=chord(rr[3],rr[15]);c2=chord(rr[6],rr[12])
   loops=[rr[15:]+rr[:4]+c1,rr[3:7]+c2+rr[12:16]+list(reversed(c1)),rr[6:13]+list(reversed(c2))]
   for k,loop in enumerate(loops):
    sidek=[1,0,-1][k];base=sum((V(C.v[i]) for i in loop),V((0,0,0)))/len(loop)
    # The distal branches curve gently down, with unequal silhouette lengths.
    dist=[.023,.029,.024][k];out=base+t*dist+u*sidek*.012+V((0,-.002,-.004))
    direction=out-base
    centers=[base+direction*f for f in [.28,.54,.79,.95,1.]]
    rs=[(.0091,.0082),(.0081,.0076),(.0058,.0051),(.0027,.0024),(.0009,.00085)]
    tube(C,centers,rs,[wt]*len(rs),len(loop),u,'skin',start=loop)

 # Flatten the load-bearing plantar rows, retaining a curved toe and ankle profile.
 for k,(p,w) in enumerate(zip(C.v,C.w)):
  x,y,z=p
  if z<.020 and any(n.startswith('End.Leg.') for n in w):
   f=max(0,min(1,(z-.012)/.008));C.v[k]=(x,y,z*f*f*(3-2*f))

  # Add depth to the round skull and muzzle from the side-photo check; broaden neck and breast only.
  x,y,z=C.v[k];q=max(0,min(1,(z-.333)/.099));q=q*q*(3-2*q);y=-.030+(y+.030)*(1+.140*q);x*=1-.035*q
  if not any(n.startswith(('Tail.','Upper.','Lower.','End.')) for n in w):
   egg=max(0,1-((z-.238)/.117)**2);y=.012+(y-.012)*(1+.03*egg);x*=1+.01*egg
  if not any(n.startswith('Tail.') for n in w):y-=upper_offset(z)
  C.v[k]=(x,y,z)
 body=C.done('Skin · continuous head body limbs and tail',0,1)
 return body

def parts(C,body):
 dg=bpy.context.evaluated_depsgraph_get();bvh=BVHTree.FromObject(body,dg)
 def project(th,z,offset=0):
  d=V((sin(th),-cos(th),0));p,n,_,_=bvh.ray_cast(V((0,-.027-upper_offset(z),z))+d*.45,-d,.6)
  if p is None:raise ValueError((th,z))
  return p+n*offset
 def blob(n,pts,rs,bone,mat,group,side=(1,0,0),sub=1):
  C.reset();tube(C,pts,rs,[bone]*len(pts),10,side,mat)
  if n.startswith('Digit.Hand'):
   C.v=[(x,y-upper_offset(z),z) for x,y,z in C.v]
  if n.startswith(('Digit.Foot','Claw.')):
   C.v=[(x,y,max(.0008,z)) for x,y,z in C.v]
  return C.done(n,group,sub)
 for side,sg in [('L',1),('R',-1)]:
  # Three soft finger tips with a continuous skin-colored knuckle, short and tapering.
  for k,dx in enumerate([-.024,0,.024]):
   a=V((sg*(.109+dx),-.049+abs(dx)*.18,.022));b=V((sg*(.112+dx*1.20),-.103+abs(dx)*.35,.0033));d=b-a
   blob('Digit.Foot.'+side+'.'+str(k+1),[a,a+d*.14,a+d*.30,a+d*.48],[(.018,.014),(.017,.014),(.016,.012),(.010,.008)],'End.Leg.'+side,'skin',2)
   # Elongated coniform nails with a broad buried base and a tiny descending point.
   blob('Claw.'+side+'.'+str(k+1),[a+d*.35,a+d*.47,a+d*.68,a+d*.88,b],[(.0115,.009),(.0115,.008),(.008,.0056),(.0037,.0028),(.0006,.00055)],'End.Leg.'+side,'claw',2)
  # eye plane is projected onto the finished head, not a flat sticker floating over it.
  C.reset();U=16;H=19;closed=[];grid=[]
  for j in range(H+1):
   tv=j/H;row=[]
   for i in range(U+1):
    tu=i/U;th=sg*(.755+(tu-.5)*.60+.012*(tv-.5))
    z=.502+(tv-.5)*.105-.0018*(tu-.5);xyz=project(th,z,.00064);row.append(C.vert(xyz,'Eye.'+side))
    zz=.461+.0048*((tu-.5)**2*4)+.0018*(tv-.5);closed.append(project(th,zz,-.00165))
   grid.append(row)
  for j in range(H):
   for i in range(U):
    f=[grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]];C.face(f,'eye',[(i/U,j/H),((i+1)/U,j/H),((i+1)/U,(j+1)/H),(i/U,(j+1)/H)])
  # Full closure is a visible tapered crease, not a white glint compressed into a line.
  # The ink ribbon is stowed below the skull at rest and comes to the surface in the same shape target.
  ribbon=[]
  for k in range(21):
   u=k/20;th=sg*(.455+.60*u);zz=.462+.0062*(2*u-1)**2-.0010*(2*u-1);wd=.0018*sin(pi*u)**.7+.00009;bar=[]
   for h in [-1,1]:
    bar.append(C.vert(project(th,zz+h*wd,-.0024),'Eye.'+side));closed.append(project(th,zz+h*wd,.00108))
   ribbon.append(bar)
  for lo,hi in zip(ribbon,ribbon[1:]):C.face((lo[0],hi[0],hi[1],lo[1]),'ink')
  ob=C.done('Eye.Pigment.'+side,4,0);ob.shape_key_add(name='Basis');blink=ob.shape_key_add(name='Blink.'+side)
  for i,p in enumerate(closed):blink.data[i].co=p
  # Nostrils as little dark comma-shaped, conformal ovals, pointed slightly at the outside.
  C.reset();center=project(sg*.210,.443,.00046);ci=C.vert(center,'Head');rr=[]
  for k in range(20):
   a=2*pi*k/20;th=sg*(.210+.034*cos(a));z=.443+.0018*sin(a)+.0014*cos(a);rr.append(C.vert(project(th,z,.00048),'Head'))
  for k in range(len(rr)):C.face([ci,rr[k],rr[(k+1)%len(rr)]],'ink')
  C.done('Nostril.'+side,4,0)
  # Small upper fangs tucked inside the smile.
  # Two small upper fang triangles and a lower corner tooth on each side, rooted in the actual lips.
  p=project(sg*.66,.421,-.0010)
  blob('Fang.'+side,[p,p+V((0,-.0009,-.003)),p+V((-.0008*sg,-.0012,-.0105))],[(.0050,.0038),(.0039,.0031),(.00045,.0004)],'Head','claw',4)
  p=project(sg*.53,.399,-.0014)
  blob('Fang.'+side+'.Lower',[p,p+V((0,-.0008,.002)),p+V((.0006*sg,-.0010,.0072))],[(.0038,.0030),(.003,.0024),(.0004,.00035)],'Jaw','claw',4)

 flame(C)
def flame(C):
 C.reset()
 # Unequal rising tongues carved from a single volume; a low lateral flare, two curling forks and the long off-center tip.
 N=24;rr=[];holes=[(2,4,0,4, .032,.380),(3,5,7,11,.041,.420),(2,4,15,20,.040,.402)]
 cfg=[(.286,.007,.007,0,0),(.298,.019,.014,-.002,.001),(.315,.033,.027,-.002,.002),(.333,.044,.036,-.003,.003),(.352,.039,.031,-.006,.001),(.373,.031,.024,-.009,.006),(.394,.019,.017,-.015,.010),(.413,.016,.011,-.007,.014),(.430,.009,.006,-.001,.016),(.449,.004,.003,-.007,.016),(.460,.0008,.0005,-.015,.014)]
 for j,(z,rx,ry,ox,oy) in enumerate(cfg):
  row=[]
  for i in range(N):
   a=2*pi*i/N;nu=.65*sin(3*a+.8)+.55*cos(5*a-1.1)+.30*cos(2*a+1.6)
   z1=z+.007*nu*max(0,1-abs(j-5)/5)
   x=.012+ox+rx*cos(a)*(1+.16*nu);y=.344+oy+ry*sin(a)*(1+.18*nu)
   w=interpweight(z,[(.286,'Flame.Base'),(.345,'Flame.Base'),(.440,'Flame.Tip')])
   row.append(C.vert((x,y,z1),w))
  if rr:
   for i in range(N):
    if not any(l<=j-1<h and aa<=i<bb for l,h,aa,bb,_,_ in holes):C.face((rr[-1][i],rr[-1][(i+1)%N],row[(i+1)%N],row[i]),'fire')
  rr.append(row)
 for l,h,aa,bb,wide,height in holes:
  root=[rr[l][i] for i in range(aa,bb)]+[rr[j][bb] for j in range(l,h)]+[rr[h][i] for i in range(bb,aa,-1)]+[rr[j][aa] for j in range(h,l,-1)]
  ang=2*pi*(aa+bb)/2/N;out=V((cos(ang),sin(ang),0));q=sum((V(C.v[i]) for i in root),V((0,0,0)))/len(root)
  curl=V((-sin(ang),cos(ang),0))
  cs=[q+out*.006+V((0,0,.004)),V((.008,.347,q.z+.012))+out*wide,V((.006,.350,height-.019))+out*(wide+.010),V((.006,.350,height-.006))+out*(wide+.004)+curl*.006,V((.006,.350,height))+out*(wide-.002)+curl*.011]
  tube(C,cs,[(.010,.011),(.010,.009),(.0055,.004),(.002,.0018),(.00045,.00055)],[interpweight(p.z,[(.29,'Flame.Base'),(.345,'Flame.Base'),(.44,'Flame.Tip')]) for p in cs],len(root),(sin(ang),-cos(ang),0),'fire',start=root)
 C.tip(rr[0],'fire');C.tip(rr[-1],'fire')
 C.v=[(.012+(x-.012)*1.34,.344+(y-.344)*1.20,z+.010*max(0,min(1,(z-.305)/.14))) for x,y,z in C.v]
 ob=C.done('Tail flame · uneven rising tongues',3,1)
 # Newly painted core and cooler silhouette, subject to export-safe vertex colors.
 attr=ob.data.color_attributes.new(name='Flame pigment',type='FLOAT_COLOR',domain='POINT')
 for i,v in enumerate(ob.data.vertices):
  x,y,z=v.co;a=math.atan2((y-.347),(x-.009));edge=.342+.023*sin(3*a+.35)+.010*cos(5*a)
  p=max(0,min(1,(z-edge+.005)/.016));rho=sqrt(((x-.006)/.043)**2+((y-.347)/.036)**2);q=max(0,min(1,(z-.356)/.044+.42*max(0,rho-.67)))
  colors=[colrgb(h) for h in ('fff05a','ff9e22','e83b1a')]
  attr.data[i].color=tuple((colors[0][k]*(1-p)+colors[1][k]*p)*(1-q)+colors[2][k]*q for k in range(4))
 ob.data.transform(Matrix.Translation((0,.075,.050)))
 node=ob.data.materials[0].node_tree;vc=node.nodes.new('ShaderNodeVertexColor');vc.layer_name=attr.name;bs=node.nodes.get('Principled BSDF');node.links.new(vc.outputs['Color'],bs.inputs['Base Color'])
 return ob
