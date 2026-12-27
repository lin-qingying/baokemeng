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
 cfg=[(.065,.029,.038,.020),(.076,.053,.058,.023),(.090,.072,.074,.026),(.115,.085,.089,.029),(.145,.097,.094,.029),(.181,.098,.093,.027),(.217,.092,.086,.022),(.254,.083,.073,.014),(.284,.077,.069,.007),(.314,.073,.064,.002),(.335,.070,.064,-.003),(.353,.070,.066,-.006),(.367,.073,.072,-.012),(.375,.076,.079,-.019),(.385,.092,.091,-.027),(.397,.106,.098,-.034),(.403,.111,.102,-.036),(.407,.110,.100,-.036),(.413,.104,.089,-.032),(.417,.103,.088,-.032),(.423,.114,.104,-.036),(.428,.117,.109,-.036),(.440,.119,.108,-.035),(.457,.117,.099,-.032),(.478,.113,.093,-.030),(.501,.110,.090,-.028),(.526,.106,.087,-.027),(.549,.099,.081,-.026),(.572,.085,.069,-.025),(.589,.064,.053,-.024),(.599,.038,.030,-.024),(.603,.014,.011,-.024)]
 C.reset();N=40;ids=[];holes=[]
 def v(i,t):return ids[i][t%N]
 def addhole(l,h,a,b,n):holes.append((l,h,a,b,n))
 for s,n in [(1,'L'),(-1,'R')]:
  tab=10*s;addhole(7,10,tab-2,tab+2,'Arm.'+n);addhole(1,5,tab-3,tab+3,'Leg.'+n)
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
    backz=.385+(i-14)*.0069;cz=backz*(1-kk)+z*kk
    plain=[.079,.083,.088,.093,.098,.102,.106,.109,.112][i-14];rrx=rx*kk+plain*(1-kk)
    rry=ry*kk+(.080+(i-14)*.0018)*(1-kk);ccy=cy*kk+(-.023-(i-14)*.0012)*(1-kk)
    if 15<=i<=21:
     amp=max(.06,1-(a/1.22)**2)
     smile=.402+.031*abs(sin(min(a,1.22)*1.14))**1.58
     val=smile+[-.022,-.016,-.012,-.006,.004,.011,.016][i-15]*amp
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
   oral=i in [17,18,19] and abs(I(j+.5))*2*pi/N<1.22
   m=('tongue' if i in [17,18] else 'mouth') if oral else ('belly' if i<13 else 'skin')
   t0=I(j+.5)-.5;u0=.5+t0/N;u1=u0+1/N
   C.face(corners,m,[(u0,cfg[i][0]/.63),(u1,cfg[i][0]/.63),(u1,cfg[i+1][0]/.63),(u0,cfg[i+1][0]/.63)] if m=='belly' else None)
 C.tip(list(reversed(ids[0])),'belly');C.tip(ids[-1],'skin')
 for l,h,a,b,nm in holes:
  start=[v(l,j) for j in range(a,b)]+[v(ii,b) for ii in range(l,h)]+[v(h,j) for j in range(b,a,-1)]+[v(ii,a) for ii in range(h,l,-1)]
  if nm=='Tail':
   points=[(0,.125,.120),(.004,.149,.114),(.01,.183,.111),(.014,.213,.114),(.019,.246,.126),(.024,.282,.143),(.030,.322,.167),(.034,.351,.200),(.037,.374,.231),(.039,.392,.272),(.041,.403,.314),(.041,.404,.332)]
   radii=[(.045,.042),(.043,.040),(.037,.035),(.031,.031),(.027,.028),(.023,.025),(.020,.022),(.017,.020),(.014,.018),(.012,.015),(.0095,.012),(.007,.009)]
   ws=[interpweight(j,[(0,'Tail.01'),(2,'Tail.02'),(4,'Tail.03'),(6,'Tail.04'),(8.5,'Tail.05'),(10.5,'Tail.06')]) for j in range(len(points))]
   radii=[(x*(1.08+.17*sin(j*pi/(len(radii)-1))),y*(1.10+.19*sin(j*pi/(len(radii)-1)))) for j,(x,y) in enumerate(radii)]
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
   pts=[(.085,-.002,.296),(.104,.000,.282),(.121,.003,.262),(.131,-.007,.256),(.146,-.030,.250),(.154,-.042,.248),(.164,-.048,.249),(.174,-.054,.249)]
   radii=[(.037,.039),(.034,.035),(.031,.031),(.028,.029),(.023,.023),(.022,.022),(.023,.024),(.016,.018)]
   ws=[interpweight(j,[(0,bn('Upper')),(1.5,bn('Upper')),(3.6,bn('Lower')),(5.4,bn('End'))]) for j in range(len(pts))];sideaxis=(0,1,0)
  else:
   pts=[(.083,.018,.137),(.095,.002,.120),(.098,-.015,.100),(.100,-.015,.083),(.100,.000,.060),(.100,.008,.041),(.102,.007,.031),(.105,-.001,.025),(.108,-.021,.023),(.111,-.040,.023),(.114,-.054,.023)]
   radii=[(.048,.05),(.049,.049),(.047,.046),(.042,.043),(.033,.034),(.031,.029),(.037,.028),(.043,.024),(.047,.024),(.046,.023),(.035,.015)]
   ws=[interpweight(j,[(0,bn('Upper')),(1.7,bn('Upper')),(3.6,bn('Lower')),(5.4,bn('End'))]) for j in range(len(pts))];sideaxis=(1,0,0)
  pts=[(s*x,y,z) for x,y,z in pts];tube(C,pts,radii,ws,len(start),sideaxis,start=start)
 # Flatten the load-bearing plantar rows, retaining a curved toe and ankle profile.
 for k,(p,w) in enumerate(zip(C.v,C.w)):
  x,y,z=p
  if z<.020 and any(n.startswith('End.Leg.') for n in w):
   f=max(0,min(1,(z-.012)/.008));C.v[k]=(x,y,z*f*f*(3-2*f))
  if any(n.endswith(('Arm.L','Arm.R')) for n in w):C.v[k]=(x,y,z+max(0,abs(x)-.077)*.21)
  # Add depth to the round skull and muzzle from the side-photo check; broaden neck and breast only.
  x,y,z=C.v[k];q=max(0,min(1,(z-.333)/.099));q=q*q*(3-2*q);y=-.022+(y+.022)*(1+.22*q)
  if not any(n.startswith(('Tail.','Upper.','Lower.','End.')) for n in w):
   egg=max(0,1-((z-.238)/.117)**2);y=.012+(y-.012)*(1+.06*egg);x*=1+.04*egg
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
   C.v=[(x,y-upper_offset(z+max(0,abs(x)-.077)*.21),z+max(0,abs(x)-.077)*.21) for x,y,z in C.v]
  if n.startswith(('Digit.Foot','Claw.')):
   C.v=[(x,y,max(.0008,z)) for x,y,z in C.v]
  return C.done(n,group,sub)
 for side,sg in [('L',1),('R',-1)]:
  # Three soft finger tips with a continuous skin-colored knuckle, short and tapering.
  for k,(dy,dz,xext) in enumerate([(-.015,.016,.015),(-.003,.002,.028),(.012,-.014,.012)]):
   a=V((sg*.165,-.049+dy*.40,.249+dz*.35));b=V((sg*(.174+xext),-.060+dy,.249+dz));d=b-a
   blob('Digit.Hand.'+side+'.'+str(k+1),[a,a+d*.30,a+d*.62,a+d*.89,b],[.012,.011,.0075,.003,.0009],'End.Arm.'+side,'skin',2,side=(0,1,0))
  for k,dx in enumerate([-.025,0,.025]):
   a=V((sg*(.113+dx),-.044+abs(dx)*.20,.020));b=V((sg*(.12+dx*1.62),-.095+abs(dx)*.46,.0025));d=b-a
   blob('Digit.Foot.'+side+'.'+str(k+1),[a,a+d*.15,a+d*.38,a+d*.57],[.018,.017,.014,.010],'End.Leg.'+side,'skin',2)
   blob('Claw.'+side+'.'+str(k+1),[a+d*.37,a+d*.51,a+d*.74,b],[.0127,.013,.009,.0007],'End.Leg.'+side,'claw',2)
  # eye plane is projected onto the finished head, not a flat sticker floating over it.
  C.reset();U=16;H=19;closed=[];grid=[]
  for j in range(H+1):
   tv=j/H;row=[]
   for i in range(U+1):
    tu=i/U;th=sg*(.790+(tu-.5)*.58+.042*(tv-.5))
    z=.495+(tv-.5)*.096-.0018*(tu-.5);xyz=project(th,z,.00064);row.append(C.vert(xyz,'Eye.'+side))
    zz=.460+.0048*((tu-.5)**2*4)+.0018*(tv-.5);closed.append(project(th,zz,-.00165))
   grid.append(row)
  for j in range(H):
   for i in range(U):
    f=[grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]];C.face(f,'eye',[(i/U,j/H),((i+1)/U,j/H),((i+1)/U,(j+1)/H),(i/U,(j+1)/H)])
  # Full closure is a visible tapered crease, not a white glint compressed into a line.
  # The ink ribbon is stowed below the skull at rest and comes to the surface in the same shape target.
  ribbon=[]
  for k in range(21):
   u=k/20;th=sg*(.545+.50*u);zz=.461+.0062*(2*u-1)**2-.0010*(2*u-1);wd=.0018*sin(pi*u)**.7+.00009;bar=[]
   for h in [-1,1]:
    bar.append(C.vert(project(th,zz+h*wd,-.0024),'Eye.'+side));closed.append(project(th,zz+h*wd,.00108))
   ribbon.append(bar)
  for lo,hi in zip(ribbon,ribbon[1:]):C.face((lo[0],hi[0],hi[1],lo[1]),'ink')
  ob=C.done('Eye.Pigment.'+side,4,0);ob.shape_key_add(name='Basis');blink=ob.shape_key_add(name='Blink.'+side)
  for i,p in enumerate(closed):blink.data[i].co=p
  # Nostrils as little dark comma-shaped, conformal ovals, pointed slightly at the outside.
  C.reset();center=project(sg*.225,.438,.00046);ci=C.vert(center,'Head');rr=[]
  for k in range(20):
   a=2*pi*k/20;th=sg*(.225+.043*cos(a));z=.438+.0022*sin(a)+.0014*cos(a);rr.append(C.vert(project(th,z,.00048),'Head'))
  for k in range(len(rr)):C.face([ci,rr[k],rr[(k+1)%len(rr)]],'ink')
  C.done('Nostril.'+side,4,0)
  # Short brow accent slopes into the eye's medial edge, like the HOME illustration.
  C.reset();rows=[]
  for j in range(9):
   f=j/8;th=sg*(.505+.101*f);z=.527+.019*f-.002*f*f;dz=.00086*sin(pi*f)**.65+.00006
   rows.append([C.vert(project(th,z-dz,.00048),'Head'),C.vert(project(th,z+dz,.00048),'Head')])
  for aa,bb in zip(rows,rows[1:]):C.face([aa[0],bb[0],bb[1],aa[1]],'ink')
  C.done('Brow.'+side,4,0)
  # Small upper fangs tucked inside the smile.
  p=project(sg*.72,.4295,-.0025);blob('Fang.'+side,[p,p+V((0,-.0004,-.002)),p+V((-.0008*sg,0,-.0095))],[.0043,.0034,.00035],'Head','claw',4)
 flame(C)
def flame(C):
 C.reset()
 # A compact flickering volume. Surface crest folds into several unequal tongues around the longer centre.
 N=20;rr=[];holes=[(3,5,1,4,.037,.436),(3,5,8,11,.046,.431),(2,4,14,17,.039,.412)]
 for j,(z,rx,ry,ox,oy) in enumerate([(.309,.008,.008,0,0),(.321,.018,.015,0,0),(.341,.029,.022,0,.002),(.36,.036,.026,-.001,.004),(.382,.035,.023,-.003,.007),(.403,.028,.019,-.004,.011),(.428,.021,.015,-.008,.014),(.453,.013,.008,-.015,.017),(.474,.0048,.004,-.015,.020),(.486,.0007,.0008,-.010,.014)]):
  row=[]
  for i in range(N):
   a=2*pi*i/N;nu=(sin(3*a+.45)+.55*cos(5*a-.9));crest=max(0,nu)
   z1=z+.010*nu*max(0,1-abs(j-4)/3)
   x=.041+ox+rx*cos(a)*(1+.09*nu);y=.402+oy+ry*sin(a)*(1+.12*nu)
   if j in (5,6):
    z1+=.028*crest*(1 if j==5 else .55);mul=1+.25*crest;x=.041+ox+(x-.041-ox)*mul;y=.402+oy+(y-.402-oy)*mul
   w=interpweight(z,[(.31,'Flame.Base'),(.355,'Flame.Base'),(.451,'Flame.Tip')])
   row.append(C.vert((x,y,z1),w))
  if rr:
   for i in range(N):
    if not any(l<=j-1<h and aa<=i<bb for l,h,aa,bb,_,_ in holes):C.face((rr[-1][i],rr[-1][(i+1)%N],row[(i+1)%N],row[i]),'fire')
  rr.append(row)
 for l,h,aa,bb,wide,height in holes:
  root=[rr[l][i] for i in range(aa,bb)]+[rr[j][bb] for j in range(l,h)]+[rr[h][i] for i in range(bb,aa,-1)]+[rr[j][aa] for j in range(h,l,-1)]
  ang=2*pi*(aa+bb)/2/N;out=V((cos(ang),sin(ang),0));q=sum((V(C.v[i]) for i in root),V((0,0,0)))/len(root);a=V((.038,.408,q.z))+out*wide
  cs=[q+out*.007+V((0,0,.004)),a+V((0,0,.019)),a+out*.004+V((0,0,.034)),a-out*.001+V((0,0,height-q.z-.009)),a-out*.003+V((0,0,height-q.z))]
  tube(C,cs,[(.012,.009),(.010,.007),(.006,.004),(.002,.0018),(.00045,.00055)],[interpweight(p.z,[(.32,'Flame.Base'),(.36,'Flame.Base'),(.45,'Flame.Tip')]) for p in cs],len(root),(sin(ang),-cos(ang),0),'fire',start=root)
 C.tip(rr[0],'fire');C.tip(rr[-1],'fire')
 for k,(x,y,z) in enumerate(C.v):
  C.v[k]=(.012+(x-.041)*1.40,.418+(y-.402)*1.45,.267+(z-.309)*1.39)
 ob=C.done('Tail flame · living crest',3,1)
 # Disc-independent, all-angle emissive color. Color attribute is used by both Principled channels.
 attr=ob.data.color_attributes.new(name='Flame pigment',type='FLOAT_COLOR',domain='POINT')
 for i,v in enumerate(ob.data.vertices):
  x,y,z=v.co;a=math.atan2((y-.425)/1.45,(x-.008)/1.40);z=.309+(z-.267)/1.39;edge=.363+.021*sin(3*a+.35)+.008*cos(5*a)
  p=max(0,min(1,(z-edge+.004)/.018));q=max(0,min(1,(z-.383)/.042));colors=[colrgb(h) for h in ('fff047','ff9426','f14621')];attr.data[i].color=tuple((colors[0][k]*(1-p)+colors[1][k]*p)*(1-q)+colors[2][k]*q for k in range(4))
 node=ob.data.materials[0].node_tree;vc=node.nodes.new('ShaderNodeVertexColor');vc.layer_name=attr.name;bs=node.nodes.get('Principled BSDF');node.links.new(vc.outputs['Color'],bs.inputs['Base Color'])
 return ob
