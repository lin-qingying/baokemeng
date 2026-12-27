from common import *
import bmesh
from mathutils.bvhtree import BVHTree
def obj(name,vs,fs,w,material,group,sub=1,uv=None):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name,me);cols[group].objects.link(o);me.materials.append(mats[material])
 if uv:
  lay=me.uv_layers.new(name="Pigment UV")
  for f,uvs in zip(me.polygons,uv):
   for l,p in zip(f.loop_indices,uvs):lay.data[l].uv=p
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 for f in me.polygons:f.use_smooth=True
 if isinstance(w,str):w=[{w:1.}]*len(vs)
 for i,ws in enumerate(w):
  for n,v in ws.items():
   if v>1e-7:(o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i],v,'REPLACE')
 if sub:
  mod=o.modifiers.new('Editable smooth cage','SUBSURF');mod.levels=mod.render_levels=sub
 objects.append(o);return o
def lathe(name,surf,n,m,bone,mat,group,sub=1):
 vs=[surf(0,-pi/2)];fs=[]
 for j in range(1,m):
  for i in range(n):vs.append(surf(i*2*pi/n,-pi/2+j*pi/m))
 vs.append(surf(0,pi/2))
 for i in range(n):
  nx=(i+1)%n;fs.extend([(0,1+i,1+nx),(len(vs)-1,1+(m-2)*n+i,1+(m-2)*n+nx)])
  for j in range(m-2):a=1+j*n;fs.append((a+i,a+nx,a+n+nx,a+n+i))
 return obj(name,vs,fs,bone,mat,group,sub)
def ell(name,C,R,bone,mat,g,rot=None,shape=None):
 C=V(C);rr=Matrix.Identity(3) if rot is None else rot
 def surf(a,t):
  p=V((R[0]*sin(a)*cos(t),-R[1]*cos(a)*cos(t),R[2]*sin(t)))
  return C+rr@(shape(p,a,t) if shape else p)
 return lathe(name,surf,20,12,bone,mat,g)
def main(c,m):
 global cols,mats,objects;cols=c;mats=m;objects=[]
 head=lathe('Head.Crown',face_xyz,32,20,'Head','Leaf',1)
 # Depth offsets use the subdivided cranium, not a tangent plane.
 bpy.context.view_layer.update();ev=head.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 bvh=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons]);ev.to_mesh_clear()
 for sd,sg in [('L',1),('R',-1)]:
  def surface(u,v,d):
   p=face_xyz(sg*(1.48+u*.454),.20+v*.468)
   ray=(p-V((0,-.254,.765))).normalized();hit,no,ix,di=bvh.ray_cast(p+ray*.04,-ray,.11);return hit+no*d
  for inner in [False,True]:
   # Black pupil and glint texture compress together; rim remains yellow in blink.
   N=40;vs=[];vsclose=[];uv=[];f=[];uv_pt=[]
   rad=.735 if inner else 1.
   def pt(U,V,th):
    vs.append(surface(rad*U,rad*V,th));vsclose.append(surface(rad*U,rad*V*.035,th));uv_pt.append((U*.5+.5,V*.5+.5))
   h0=.0025 if inner else .0008
   pt(0,0,h0+.001)
   for rr in [.24,.50,.73,.91,1]:
    for i in range(N):
     a=2*pi*i/N;pt(rr*cos(a),rr*sin(a),h0+.001*(1-rr*rr))
   for i in range(N):
    j=(i+1)%N;f.append((0,1+i,1+j))
    for k in range(4):
     a=1+k*N;f.append((a+i,a+j,a+N+j,a+N+i))
   for i in range(N):a=2*pi*i/N;pt(cos(a)*.985,sin(a)*.985,h0-.0018)
   for i in range(N):
    j=(i+1)%N;f.append((1+4*N+i,1+4*N+j,1+5*N+j,1+5*N+i))
   # closed back, inset to avoid coincident contact
   pt(0,0,h0-.004)
   for i in range(N):f.append((len(vs)-1,1+5*N+(i+1)%N,1+5*N+i))
   o=obj(('Eye.Iris.' if inner else 'Eye.GoldRim.')+sd,vs,f,'Eye.'+sd if inner else 'Head','Iris.'+sd if inner else 'Eye gold',4,0,[[uv_pt[i] for i in face] for face in f])
   if inner:
    o.shape_key_add(name='Basis');key=o.shape_key_add(name='Blink.'+sd)
    for p,co in zip(key.data,vsclose):p.co=co
 # Snout slopes down/front; oval terminal spinneret is a real second contour.
 A=V((0,-.905,-.425)).normalized();up=V((0,A.z,-A.y));origin=V((0,-.385,.661));vs=[];fs=[];ws=[];segments=[(0,.052),(.035,.103),(.067,.143),(.104,.159),(.133,.152),(.157,.144),(.174,.131),(.180,.126),(.182,.124),(.187,.124),(.190,.125),(.197,.119),(.210,.102),(.222,.069),(.232,.020)];K=24
 for j,(along,rad) in enumerate(segments):
  influence=max(0,min(1,(along-.066)/.129))
  for i in range(K):
   ang=i*2*pi/K;vs.append(origin+A*along+up*(rad*.90*sin(ang))+V((rad*cos(ang),0,0)));ws.append({n:w for n,w in [('Head',1-influence),('Mouth',influence)] if w>0})
 for j in range(len(segments)-1):
  for i in range(K):
   n=(i+1)%K;fs.append((j*K+i,j*K+n,(j+1)*K+n,(j+1)*K+i))
 fs.extend([tuple(range(K)),tuple((len(segments)-1)*K+i for i in range(K))])
 muzzle=obj('Face.Spinneret',vs,fs,ws,'Leaf',4,1);muzzle.data.materials.append(mats['Muzzle green']);muzzle.data.materials.append(mats['Lip fold'])
 for f in muzzle.data.polygons:
  idx=f.index//K
  if 7<=idx<=8:f.material_index=2
  elif idx>=9:f.material_index=1
 # Single continuous 3-socket fork. Join is a triangular prism, open at the arm sockets.
 base=V((0,-.497,.916))
 coords=[(-.035,-.015),(.035,-.015),(0,.035)];vs=[];w=[];f=[(0,1,2),(3,5,4)]
 for sy in [-1,1]:
  for x,z in coords:
   vs.append(base+V((x,.030*sy,z)));w.append({'Fork.Base':1})
 for edge,seq,bn in [((0,1),[(0,-.511,.887,.040,.034),(0,-.515,.838,.039,.033),(0,-.497,.816,.025,.022)],'Fork.Base'),((1,2),[(.060,-.500,.938,.039,.038),(.135,-.491,.959,.049,.044),(.202,-.478,.983,.056,.048),(.246,-.470,.997,.047,.040),(.264,-.467,1.002,.023,.023)],'Fork.L'),((2,0),[(-.060,-.500,.938,.039,.038),(-.135,-.491,.959,.049,.044),(-.202,-.478,.983,.056,.048),(-.246,-.470,.997,.047,.040),(-.264,-.467,1.002,.023,.023)],'Fork.R')]:
  a,b=edge;prior=[a,b,b+3,a+3];vz=V((coords[b][0]-coords[a][0],0,coords[b][1]-coords[a][1])).normalized()
  for j,(x,y,z,r1,r2) in enumerate(seq):
   C=V((x,y,z));ids=[]
   for vsign,ysign in [(-1,-1),(1,-1),(1,1),(-1,1)]:
    ids.append(len(vs));vs.append(C+vz*(vsign*r1)+V((0,ysign*r2,0)));w.append({bn:1} if bn=='Fork.Base' or j>0 else {bn:.70,'Fork.Base':.30})
   for k in range(4):f.append((prior[k],prior[(k+1)%4],ids[(k+1)%4],ids[k]))
   prior=ids
  f.append(tuple(prior))
 obj('Osmeterium.Y fork',vs,f,w,'Coral',3,2)
 # Longitudinal ring-cage. The abdominal grooves are fitted into the silhouette itself.
 K=24;vs=[];fs=[];uv=[];ws=[]
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(PROFILE)[:,:2],axis=0),axis=1))];kn=[0,4,6,9,12,15,18,21,24,26,28];angles=[-90,-85,-80,-65,-38,-20,-3,9,22,39,52]
 for i,(y,z,rx,rv) in enumerate(PROFILE):
  tang=math.radians(float(np.interp(arc[i],arc[kn],angles)));dy,dz=cos(tang),sin(tang)
  for j in range(K):
   a=(j/K*2-1)*pi
   # Per-segment ventral folds: retract the cream pads further than the dorsal cuticle.
   fold={6:.16,7:.28,8:.05,12:.15,13:.22,14:.045,17:.08,18:.145,19:.02,22:.08,23:.145,24:.02}.get(i,0)
   vent=max(0,-sin(a));fold*=.65+.82*vent;erx=rx*(1-fold);erv=rv*(1-fold)
   vs.append((erx*cos(a),y-dz*erv*sin(a),z+dy*erv*sin(a)));ws.append(weights(i))
 for i in range(len(PROFILE)-1):
  for j in range(K):
   nx=(j+1)%K;a=i*K;fs.append((a+j,a+nx,a+K+nx,a+K+j));uv.append([(j/K,i/28),((j+1)/K,i/28),((j+1)/K,(i+1)/28),(j/K,(i+1)/28)])
 for ii in (0,len(PROFILE)-1):
  y,z,rx,rz=PROFILE[ii];cid=len(vs);vs.append((0,y,z));ws.append(weights(ii))
  for j in range(K):fs.append((cid,ii*K+j,ii*K+(j+1)%K));uv.append([(.5,ii/28),((j+.0)/K,ii/28),((j+1.)/K,ii/28)])
 body=obj('Body.Mantle',vs,fs,ws,'Mantle',0,1,uv)
 bpy.context.view_layer.update();ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 bvh=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons]);ev.to_mesh_clear()
 import common
 for i in [0,1]:
  p,q,t,rad=foot(i,1);center=q.lerp(t,.20);hit,no,ix,di=bvh.ray_cast(V((center.x,-1,center.z)),V((0,1,0)),2)
  common.FOOT_Y[i]=hit.y-.014-center.y
 for idx in [0,1]:
  for sd,sg in [('L',1),('R',-1)]:
   p,q,t,rad=foot(idx,sg);center=q.lerp(t,.20);o=ell('Foot.'+str(idx+1)+'.'+sd,center,(rad,rad*.85,rad),'Foot.'+str(idx+1)+'.'+sd,'Cream',2)
   # Blend mucular insertion across proximal half; distal pad remains responsive to its IK target.
   gr=o.vertex_groups[0];th=o.vertex_groups.new(name=BODY[idx])
   for v in o.data.vertices:
    a=max(0,min(.55,(v.co.y-center.y)/rad))
    if a>0:th.add([v.index],a,'REPLACE');gr.add([v.index],1-a,'REPLACE')
 # Upturned tail club with narrower base and rounded apex, distinct small cream junction.
 ell('Tail.Neck',(0,.475,.253),(.028,.029,.030),'Tail.Neck','Cream',3)
 def club(a,t):
  h=(1+sin(t))/2;u=cos(t);width=(.050*(.47+.87*h));return V((width*u*sin(a),.477+.073*h-width*.75*u*cos(a),.257+.248*h))
 lathe('Tail.Club',club,16,12,'Tail.Club','Cream',3)
 return objects
