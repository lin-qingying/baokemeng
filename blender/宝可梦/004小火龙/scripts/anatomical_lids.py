"""Solid paired eyelids. The iris is stationary during a blink. Neutral flaps rest inside
their orbital folds; an independently controlled pair slides over its own eye, with a convex margin.
No texture is shrunk/hidden, no morph targets, no visibility switching."""
from scipy.spatial import ConvexHull
from mathutils.bvhtree import BVHTree
import math,numpy as np,bpy
def make_lids():
 dg=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update();em=skin.evaluated_get(dg).data;em.calc_loop_triangles();xyz=np.array([list(v.co) for v in em.vertices]);tri=np.array([q.vertices[:] for q in em.loop_triangles],dtype='i');mat=np.array([q.material_index for q in em.loop_triangles]);bt=BVHTree.FromPolygons(xyz,tri,all_triangles=True)
 surf=skin.data.materials[0];warm=bpy.data.materials.new('睑缘 · 暖橘');warm.use_nodes=True;bs=warm.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(.63,.191,.063,1);bs.inputs['Roughness'].default_value=.76
 bones={};mesh={};S=np.array([0,0,1.])
 for sg,st in [(1,'L'),(-1,'R')]:
  eye=xyz[np.unique(tri[((mat==5)|(mat==6))&(xyz[tri].mean(1)[:,0]*sg>0)])];cen=eye.mean(0);N0=np.array([sg*.74,-.673,0]);N0/=np.linalg.norm(N0);H=np.array([sg*.673,.74,0]);H/=np.linalg.norm(H);a=np.c_[(eye-cen)@H,eye[:,2]];c=np.mean(a,0);a=c+(a-c)*[1.135,1.069];hu=ConvexHull(a);h=a[hu.vertices];u0,u1=h[:,0].min(),h[:,0].max();mr=(u0+u1)/2;z0=np.min(a[:,1]);z1=np.max(a[:,1])
  def surf_at(u,z):
   start=cen+u*H+(z-cen[2])*S+N0*.24;hit,no,fi,d=bt.ray_cast(start,-N0)
   assert hit is not None,(st,u,z);return np.array(hit)
  def bounds(u):
   u=np.clip(u,u0+.000015,u1-.000015);vv=[]
   for x,y in zip(h,np.roll(h,-1,axis=0)):
    if (x[0]<=u<y[0]) or (y[0]<=u<x[0]):vv.append(x[1]+(u-x[0])/(y[0]-x[0])*(y[1]-x[1]))
   assert len(vv)>=2,(u,vv);return min(vv),max(vv)
  def profile(u):
   zl,zu=bounds(u);v=np.clip((u-mr)/((u1-u0)/2),-1,1);sep=min(.001,(zu-zl)*.16)
   seam=np.clip(z0+.364*(z1-z0)+.0100*(1-v*v)+.0018*v,zl+sep,zu-sep)
   return zl,zu,seam
  sub='Lid.Depth.'+st;bones[sub]=(cen-N0*.014,cen-N0*.014+S*.012,st,N0*.070,0.)
  for typ in ('Upper','Lower'):
   sign=1 if typ=='Upper' else -1;delta=[];stations=np.linspace(u0,u1,7)
   for j,u in enumerate(stations):
    zl,zu,seam=profile(u);vtop=zu+.0008 if sign==1 else zl-.0008
    loc1=surf_at(u,seam);op=surf_at(u,vtop)-N0*.0018
    disp=loc1+N0*(.00195 if sign==1 else .00075)-op
    # The flap has finite folded height in neutral. Limit travel at narrow canthi so
    # the parametrization stays monotone at all intermediate blink values.
    usp=np.linspace(stations[max(0,j-1)],stations[min(len(stations)-1,j+1)],35)
    reach=min(((profile(xx)[1]+.00490-profile(xx)[2]) if sign==1 else (profile(xx)[2]-profile(xx)[0]+.00490)) for xx in usp)
    disp[2]=float(np.sign(disp[2])*min(abs(disp[2])*.93,max(0.,reach-.0036)))
    n=f'Lid.{typ}.{j+1:02d}.{st}';bones[n]=(op,op+S*.012,st,disp/.76,.0060/.76)
    delta.append(disp)
   nr=29;vv=[0.,.07,.18,.33,.50,.67,.81,.90,.95,.981,1.];nc=len(vv);verts=[];weights=[];faces=[];midx=[];depthweights={}
   # Lexicographic surface rows, then the inner side. Finite closed thickness even at both canthi.
   for layer in (0,1):
    for i,u in enumerate(np.linspace(u0,u1,nr)):
     zl,zu,seam=profile(u);uni=np.clip((u-u0)/(u1-u0),0,1);sine=np.sin(np.pi*uni);pad=np.clip((sine-.21)/.31,0,1);pad=pad*pad*(3-2*pad)
     leading=seam+((.000065-.00046*pad) if sign==1 else (-.000065+.00013*pad))
     outer=zu+.00490 if sign==1 else zl-.00490
     for t in vv:
      z=(1-t)*outer+t*leading;q=surf_at(u,z);puff=(.00210 if sign==1 else .00076)*np.clip(t/.52,0,1)
      # The attached upper arc remains inside the socket; its free, softly rolled front margin projects slightly.
      edgefac=np.clip((sine-.024)/.24,0,1);edgefac=edgefac*edgefac*(3-2*edgefac)
      along=np.clip(t/.105,0,1);along=along*along*(3-2*along)
      depth=-.00085 + ((.00205 if sign==1 else .00090)*(.83+.17*np.sin(np.pi*t))+.00085)*along*edgefac
      if sign==1:depth+=.00022*np.exp(-((t-.92)/.075)**2)*sine
      if layer:depth-=.00044 if sign==1 else .00029
      closed=q+N0*depth;u5=uni*(len(stations)-1);j=min(len(stations)-2,int(u5));alpha=u5-j;d0=(1-alpha)*delta[j]+alpha*delta[j+1];w=.76*t;op=closed-t*d0;uu=(op-cen)@H;surfop=surf_at(uu,op[2]);outererr=np.dot(op-surfop,N0);need=max(0.,(outererr+.00092+.00013*t)/.070);need=min(1.-w,need)
      if layer==0:depthweights[i,t]=need
      else:need=depthweights[i,t]
      op-=need*.070*N0
      # The central upper cuff passes behind, not through, the separate brow fold.
      # Limit clearance to its actual buried root; the moving free lid margin stays unchanged.
      if sign==1:
       cf=lambda a:(lambda g:g*g*(3.-2.*g))(np.clip(a,0,1))
       cuff=cf((uni-.16)/.125)*(1-cf((uni-.53)/.145))*(1-cf((t-.099)/.103))
       op-=.00235*cuff*N0
      names={f'Lid.{typ}.{j+1:02d}.{st}':w*(1-alpha),f'Lid.{typ}.{j+2:02d}.{st}':w*alpha,sub:need,'Head':1-w-need};verts.append(op);weights.append({k:v for k,v in names.items() if v>1e-8})
   def add(f,m):faces.append(f);midx.append(m)
   delta_i=nr*nc
   for i in range(nr-1):
    for j in range(nc-1):
     f=[i*nc+j,(i+1)*nc+j,(i+1)*nc+j+1,i*nc+j+1];mi=1 if (sign==1 and j==nc-2) else 0
     # Hold the same diagonal on opposing surfaces: the hem is sub-millimetre
     # thick and selecting the opposite diagonal would intersect a curved cell.
     add([f[0],f[1],f[2]],mi);add([f[0],f[2],f[3]],mi)
     add([f[0]+delta_i,f[2]+delta_i,f[1]+delta_i],0);add([f[0]+delta_i,f[3]+delta_i,f[2]+delta_i],0)
   perimeter=[i*nc for i in range(nr)]+[(nr-1)*nc+j for j in range(1,nc)]+[i*nc+nc-1 for i in range(nr-2,-1,-1)]+[j for j in range(nc-2,0,-1)]
   for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):add([b,a,a+delta_i,b+delta_i],1 if a%nc==nc-1 and b%nc==nc-1 else 0)
   me=bpy.data.meshes.new('真实滑动眼睑');me.from_pydata(verts,[],faces);me.materials.append(surf);me.materials.append(warm);me.update()
   ob=bpy.data.objects.new(('上眼睑' if sign==1 else '下眼睑')+' · '+st,me);bpy.data.collections['05 · 五官'].objects.link(ob)
   for p,mi in zip(me.polygons,midx):p.material_index=mi;p.use_smooth=True
   # Recalculate consistent outward normals on the closed solid.
   import bmesh
   bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();mesh[ob.name]=weights
 return bones,mesh
def lid_drivers():
 for st in 'LR':
  prop='blink_'+st;rig[prop]=0.;rig.id_properties_ui(prop).update(min=0.,max=1.,description='真实上下眼睑在固定眼球前滑合，0睁开，1闭合。')
 for n,(h,t,st,disp,lift) in LID_BONES.items():
  b=rig.pose.bones[n];inv=b.bone.matrix_local.to_quaternion().inverted();v=inv@V(disp);normal=np.array([(1 if st=='L' else -1)*.74,-.673,0]);normal/=np.linalg.norm(normal);v2=inv@V(normal*lift)
  for j in range(3):
   fc=b.driver_add('location',j);d=fc.driver;d.type='SCRIPTED';var=d.variables.new();var.name='x';var.targets[0].id=rig;var.targets[0].data_path='["blink_'+st+'"]';v3=(inv@V(normal*(.0025/.76 if n.startswith('Lid.Upper.') else 0.)))[j];d.expression=f'{v[j]:.12g}*x+{v2[j]:.12g}*sin(pi*x)+{v3:.12g}*sin(pi*min(1,max(0,(x-.82)/.18)))**2'
