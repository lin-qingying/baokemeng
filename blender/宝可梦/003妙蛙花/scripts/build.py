"""Build #003, authored cage, rig & inspection scene. Run Blender 4.3+ -b -t 2 -P scripts/build.py"""
import bpy,bmesh,math,sys,json,os
from pathlib import Path
from math import sin,cos,pi,tau,sqrt
from mathutils import Vector,Matrix,Euler
import numpy as np
D=Path(__file__).resolve().parents[1];V=Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1;sc.render.fps=24
bpy.context.preferences.filepaths.save_version=0
def col(n,parent=None):
 c=bpy.data.collections.new(n);(parent or sc.collection).children.link(c);return c
master=col('模型 · Creature');cols=[col(n,master) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']];rigcol=col('骨架 · Rig');studio=col('Review · Cameras and Lights')
def linear(x):
 x=x/255;return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4
def mat(n,rgb,tex=None,rough=.68):
 m=bpy.data.materials.new(n);m.use_nodes=True;c=tuple(linear(x) for x in rgb)+(1,);m.diffuse_color=c;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=c;p.inputs['Roughness'].default_value=rough;p.inputs['Specular IOR Level'].default_value=.23
 if tex:
  im=bpy.data.images.load(str(D/'textures'/tex));im.pack();node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=im;m.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
 return m
skin=mat('003 · Lagoon blue',(42,165,180)); lip=skin;dark=mat('003 · Mouth and nostril shadow',(62,39,54));tongue=mat('003 · Tongue',(230,119,127));cavity=mat('003 · Gums',(117,39,52));claw=mat('003 · Ivory',(244,237,212));ear=mat('003 · Inner ear',(190,47,63));lid=skin;eye=mat('003 · Eye',(226,230,218),'eye.png',.43);petal=mat('003 · Petal',(230,90,107),'petal.png');leaf=mat('003 · Leaf',(82,138,68),'leaf.png');bark=mat('003 · Flower trunk',(171,132,68),'bark.png');yellow=mat('003 · Staminal crown',(236,183,70));gold=mat('003 · Crown cup',(184,122,43));bump=mat('003 · Skin relief',(42,158,174));crease=mat('003 · Ocular skin crease',(33,123,140));objects=[]
def mesh(n,vs,fs,material,weight,group=0,sub=1,uv=None,mids=None):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update()
 ob=bpy.data.objects.new(n,me);cols[group].objects.link(ob);objects.append(ob)
 for m in (material if isinstance(material,list) else [material]):me.materials.append(m)
 for p in me.polygons:
  p.use_smooth=True
  if mids:p.material_index=mids[p.index]
 if uv:
  layer=me.uv_layers.new(name='Paint'); 
  for l in me.loops:layer.data[l.index].uv=uv[l.vertex_index]
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 groups={}
 for i,p in enumerate(vs):
  ws=weight(i,V(p)) if callable(weight) else weight
  if isinstance(ws,str):ws={ws:1}
  for k,w in ws.items():
   if w<=1e-6:continue
   if k not in groups:groups[k]=ob.vertex_groups.new(name=k)
   groups[k].add([i],w,'REPLACE')
 if sub:
  m=ob.modifiers.new('Editable cage · subdivision','SUBSURF');m.levels=m.render_levels=sub
 return ob
def strip(n,rs,m,w,g=0,sub=1,uv=None):
 vs=sum(rs,[]);N=len(rs[0]);fs=[]
 for j in range(len(rs)-1):
  for i in range(N):a=j*N+i;b=j*N+(i+1)%N;fs.append((a,b,b+N,a+N))
 fs.extend([tuple(range(N-1,-1,-1)),tuple(range((len(rs)-1)*N,len(vs)))])
 return mesh(n,vs,fs,m,w,g,sub,uv)
def ell(n,c,r,m,b,g=0,axes=None,seg=12,nlat=7):
 c=V(c);axes=axes or [V((1,0,0)),V((0,1,0)),V((0,0,1))]
 rs=[]
 for a in np.linspace(-pi*.498,pi*.498,nlat):
  rs.append([c+axes[0]*(r[0]*cos(a)*cos(tau*i/seg))+axes[1]*(r[1]*cos(a)*sin(tau*i/seg))+axes[2]*(r[2]*sin(a)) for i in range(seg)])
 return strip(n,rs,m,b,g,1)
def interpW(z,anchors):
 if z<=anchors[0][0]:return {anchors[0][1]:1}
 for (a,na),(b,nb) in zip(anchors,anchors[1:]):
  if z<=b:
   if na==nb:return {na:1.0}
   t=(z-a)/(b-a);return {na:1-t,nb:t}
 return {anchors[-1][1]:1}
def body():
 # Original signed-distance form study, joined at the actual shoulder, thigh and paw masses.
 # Surface Nets turns the single continuous anatomical field into an editable quad cage.
 # No mesh, rig, texture, or deformation data has been taken from a reference game asset.
 delta=.066
 gx=np.arange(-1.518,1.518+delta,delta);gy=np.arange(-1.103,1.56+delta,delta);gz=np.arange(-.087,1.36+delta,delta)
 x,y,z=np.meshgrid(gx,gy,gz,indexing='ij');grid=np.stack([x,y,z],axis=-1)
 def ellfield(c,rad):
  q=(grid-np.array(c))/np.array(rad);q0=np.linalg.norm(q,axis=-1);q1=np.linalg.norm(q/np.array(rad),axis=-1)
  return np.where(q1>1e-10,q0*(q0-1)/np.maximum(q1,1e-10),-min(rad))
 def sm(a,b,k):
  h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
 # Form primitives also define reusable scalar fields for source weight ownership.
 torsoSpec=[((0,.105,.661),(.866,.862,.432),.143),((0,-.203,.652),(.800,.475,.422),.142),((0,.594,.627),(.838,.592,.432),.125),((0,.768,.535),(.802,.492,.467),.125)]
 limbSpec={}
 for side,si in [('L',1),('R',-1)]:
  limbSpec['Fore.'+side]=[((si*.744,-.425,.622),(.310,.290,.319),.105),((si*.796,-.477,.427),(.267,.244,.269),.096),((si*.759,-.588,.237),(.206,.214,.219),.090),((si*.735,-.659,.105),(.245,.278,.140),.068)]
  limbSpec['Hind.'+side]=[((si*.866,.756,.574),(.403,.410,.373),.086),((si*.850,.799,.341),(.234,.245,.241),.068),((si*.821,.840,.184),(.206,.213,.179),.075),((si*.800,.810,.104),(.245,.270,.140),.067)]
 def union(spec):
  d=ellfield(spec[0][0],spec[0][1])
  for c,r,k in spec[1:]:d=sm(d,ellfield(c,r),k)
  return d
 d=union(torsoSpec)
 for spec in limbSpec.values():d=sm(d,union(spec),.100)
 # Indicate sculpted shoulder and haunch valleys without severing the low, continuous animal body.
 d+=.091*np.exp(-((np.abs(x)-.99)/.29)**2-((y-.43+.31*(z-.55)+.42*(z-.55)**2)/.127)**2-((z-.53)/.285)**2)
 d+=.026*np.exp(-((np.abs(x)-1.02)/.27)**2-((y-.89)/.27)**2-((z-.263)/.067)**2)
 d+=.044*np.exp(-((np.abs(x)-.92)/.24)**2-((y+.16-.24*(z-.48))/.12)**2-((z-.53)/.28)**2)
 # Seat for the head and lower jaw: ablate only the anterior core where the original oral cavity occupies space.
 # The continuous torso still intersects the posterior skull/neck, not the interior material of the open mouth.
 cut=ellfield((0,-.982,.475),(.825,.450,.350));d=-sm(-d,cut,.044)
 # Flat soles with a rounded 1.4-cm roll into the pad; chair/plane not included in mesh.
 d=-sm(-d,z,.028)
 mn=d.min();assert mn<0
 # Resolve dual-contour face ambiguities at a sub-cell scale before meshing:
 # on a grid face with checkerboard signs, its dual edge would otherwise have four incident quads.
 # Flip the nearest-to-isosurface corner (and symmetric partner) to the other side of zero;
 # does not add subdivision or alter the intended anatomy. Assert no ambiguous faces remain.
 def ambiguous(f):
  out=[]
  for ax in range(3):
   aa=(ax+1)%3;bb=(ax+2)%3;v=[]
   for i,j in ((0,0),(1,0),(0,1),(1,1)):
    q=[slice(None)]*3;q[aa]=slice(i,len(f.shape) if False else f.shape[aa]-1+i);q[bb]=slice(j,f.shape[bb]-1+j);v.append(f[tuple(q)]<0)
   mask=(v[0]==v[3])&(v[1]==v[2])&(v[0]!=v[1])
   for pos in np.argwhere(mask):
    coords=[]
    for i,j in ((0,0),(1,0),(0,1),(1,1)):
     q=pos.copy();q[aa]+=i;q[bb]+=j;coords.append(tuple(map(int,q)))
    out.append(coords)
  return out
 fixes=0;max_perturb=0.
 for i in range(96):
  groups=ambiguous(d)
  if not groups:break
  c=min(groups[0],key=lambda v:abs(d[v]));mirror=(len(gx)-1-c[0],c[1],c[2])
  for q in {c,mirror}:
   val=float(d[q]);nv=(-1 if val>=0 else 1)*min(.0035,max(.0007,abs(val)*.35));max_perturb=max(max_perturb,abs(nv-val));d[q]=nv;fixes+=1
 assert not ambiguous(d),('unresolved surface net ambiguity',fixes)
 print('SURFACE_NET_DISAMBIGUATION',fixes,round(max_perturb,6))
 globals()['SURFACE_NET_FIXES']={'ambiguous_grid_corner_adjustments':fixes,'maximum_scalar_adjustment_m':max_perturb,'grid_m':delta}
 verts=[];faces=[];cells={}
 off=np.array([(i,j,k) for i in (0,1) for j in (0,1) for k in (0,1)],dtype=int)
 edge=[(i,j) for i in range(8) for j in range(i+1,8) if np.abs(off[i]-off[j]).sum()==1]
 # Identify crossing cells vectorially. Use one centroid of actual linear crossings per cell.
 v8=np.stack([d[o[0]:len(gx)-1+o[0],o[1]:len(gy)-1+o[1],o[2]:len(gz)-1+o[2]] for o in off],axis=-1)
 active=np.argwhere((v8.min(axis=-1)<0)&(v8.max(axis=-1)>=0))
 pmin=np.array([gx[0],gy[0],gz[0]])
 for pos in active:
  i,j,k=map(int,pos);vs=v8[i,j,k];pp=[]
  for aa,bb in edge:
   va=vs[aa];vb=vs[bb]
   if (va<0)==(vb<0):continue
   pp.append(off[aa]+(off[bb]-off[aa])*(va/(va-vb)))
  point=pmin+delta*(pos+np.asarray(pp).mean(axis=0));cells[(i,j,k)]=len(verts);verts.append(point)
 # Quad dual of each sign-changing grid edge.
 for ax in range(3):
  sl0=[slice(None)]*3;sl1=sl0.copy();sl0[ax]=slice(0,-1);sl1[ax]=slice(1,None)
  changed=np.argwhere((d[tuple(sl0)]<0)!=(d[tuple(sl1)]<0));ax1=(ax+1)%3;ax2=(ax+2)%3
  for q in changed:
   corners=[]
   for a,b in [(0,0),(-1,0),(-1,-1),(0,-1)]:
    v=q.copy();v[ax1]+=a;v[ax2]+=b;corners.append(cells.get(tuple(map(int,v))))
   if None not in corners and len(set(corners))==4:faces.append(tuple(corners))
 # Anatomically constrained weights: body is the winning trunk / limb volume, then continuous
 # proximity to the relevant joint chain. No nearest-bone bleed across left/right or front/hind.
 def smooth(a,b,t):u=min(1,max(0,(t-a)/(b-a)));return u*u*(3-2*u)
 def es(p,c,r):
  d=[(p[i]-c[i])/r[i] for i in range(3)];q0=math.sqrt(sum(v*v for v in d));q1=math.sqrt(sum((d[i]/r[i])**2 for i in range(3)));return q0*(q0-1)/q1 if q1>1e-9 else -min(r)
 def ss(a,b,k):
  h=max(k-abs(a-b),0)/k;return min(a,b)-h*h*k*.25
 def scalar(p,sp):
  v=es(p,sp[0][0],sp[0][1])
  for c,r,k in sp[1:]:v=ss(v,es(p,c,r),k)
  return v
 def W(i,v):
  x,y,z=v
  # Blend the actual sculpted implicit form contributions. This is continuous at y=0,
  # inner ankle and hip boundaries; no hard threshold choosing a single unrelated leg.
  spans={'Body':scalar(v,torsoSpec),**{n:scalar(v,sp) for n,sp in limbSpec.items()}};mm=min(spans.values())
  rates={n:math.exp(-(d-mm)/.089) for n,d in spans.items()}
  sole=smooth(.180,.054,z)
  rates['Body']*=max(0.000001,1-sole)
  # Prevent an opposite limb from influencing this particular paw or flank.
  for n in limbSpec:
   sgn=1 if n.endswith('.L') else -1
   rates[n]*=smooth(-.12,.22,sgn*x)
  den=sum(rates.values());weights={}
  trunk=interpW(y,[(-.65,'Neck'),(-.32,'Chest'),(.12,'Spine'),(.63,'Hips')])
  for k,w in trunk.items():weights[k]=w*rates['Body']/den
  for f in limbSpec:
   lw=interpW(z,[(.140,'End.'+f),(.275,'Lower.'+f),(.438,'Lower.'+f),(.662,'Upper.'+f)])
   for k,w in lw.items():weights[k]=w*rates[f]/den
  best=sorted(weights.items(),key=lambda e:-e[1])[:4];q=sum(w for k,w in best)
  return {k:w/q for k,w in best if w/q>1e-7}
 return mesh('Body · continuous shoulder hip and feet',verts,faces,skin,W,0,1)
BODY=body()
# Geodesic four-neighbour relaxation across the shoulder/hip junction, not spatial proximity of unrelated limbs.
# The topological bridge spans the torso and foot; the ankle/soles remain anchored.
adj=[set() for _ in BODY.data.vertices]
for ed in BODY.data.edges:
 u,v=ed.vertices;adj[u].add(v);adj[v].add(u)
ws=[{BODY.vertex_groups[g.group].name:g.weight for g in v.groups} for v in BODY.data.vertices]
for it in range(9):
 nxt=[]
 for i,(v,w) in enumerate(zip(BODY.data.vertices,ws)):
  mix=min(.55,max(0,(v.co.z-.075)*2.8));ww={k:x*(1-mix) for k,x in w.items()}
  for j in adj[i]:
   for k,x in ws[j].items():ww[k]=ww.get(k,0)+x*mix/len(adj[i])
  top=sorted(ww.items(),key=lambda e:-e[1])[:4];sm=sum(x for k,x in top);nxt.append({k:x/sm for k,x in top if x>1e-6})
 ws=nxt
for vg in list(BODY.vertex_groups):BODY.vertex_groups.remove(vg)
wv={}
for i,ww in enumerate(ws):
 for k,x in ww.items():
  if k not in wv:wv[k]=BODY.vertex_groups.new(name=k)
  wv[k].add([i],x,'REPLACE')
exec(compile((D/'scripts'/'skin_limit.py').read_text(),str(D/'scripts'/'skin_limit.py'),'exec'))
add_limit4(BODY)
bpy.context.view_layer.update()
# Sculpted skull surface with shallow ocular recesses and a gently pointed central muzzle.
def surf(t,rx,ry,yc,z,seam=0):
 x=sin(t);f=max(0,cos(t));return V((rx*x,yc-ry*cos(t)-.058*f**7-(.070*math.exp(-((z-.535)/.115)**2))*f**5,z+seam*(1-f**2)+.014*(abs(x)*f)**2))
def skinweights(p,idx):
 ev=BODY.evaluated_get(bpy.context.evaluated_depsgraph_get())
 vs=[ev.data.vertices[k] for k in ev.data.polygons[idx].vertices];ws={};q=0.
 for v in vs:
  w=1/max(.0001,(v.co-p).length);q+=w
  for gr in v.groups:
   n=BODY.vertex_groups[gr.group].name;ws[n]=ws.get(n,0.)+w*gr.weight
 top=sorted(ws.items(),key=lambda e:-e[1])[:4];sm=sum(x for n,x in top);return {n:x/sm for n,x in top if x/sm>1e-7}
# Ring-based continuous head: one outer skin, true rounded mouth aperture, and inward oral wall.
# It replaces the first version's two overlapping solid caps. All outside skin and interior are one
# manifold cage; upper/lower facial muscles have a smooth Head/Jaw transition at the lateral corners.
def continuous_head():
 N=64;C=N//2;A=9
 ang=[tau*(i-C)/N for i in range(N)]
 # The lower chin, lip itself, upper lip, round muzzle and tall forehead/occiput are separate edited bands.
 lower=[(.145,.190,-.63,.225),(.40,.337,-.634,.238),(.615,.441,-.640,.252),(.726,.500,-.645,.277),(.779,.546,-.649,.305)]
 upper=[(.796,.565,-.632,.579),(.828,.593,-.637,.631),(.838,.604,-.632,.694),(.822,.568,-.603,.774),(.776,.504,-.577,.847),(.687,.402,-.549,.929),(.492,.272,-.50,.990),(.28,.166,-.474,1.028),(.105,.07,-.47,1.040)]
 # Open around front 135 degrees; lateral corners taper to a small gusset linking upper/lower cheek.
 def rails(theta):
  l=abs(sin(theta));f=max(0,cos(theta));v=min(1.,abs(theta)/(A*tau/N))
  mid=.477+.084*(l**1.52)*f**.25
  gap=.294*max(0,1-v**3)**.72+.026
  # Nose center dips only subtly. The jaw's mouth rim is a wide crescent, not a V cut.
  mid-=.042*f**14
  ca=cos(theta);shape=max(0.,min(1.,(1.53-abs(theta))/.43));fc=ca*(1-shape)+math.copysign(abs(ca)**.70,ca)*shape
  yu=-.641-.570*fc-.046*f**7;yl=-.643-.554*fc-.039*f**7
  ru=.788*(1-.010*f);rl=.767
  if abs(theta)>A*tau/N:
   gap=.028+.031*(1-f);mid=.524+.018*(1-f)
  return V((rl*sin(theta),yl,mid-gap/2)),V((ru*sin(theta),yu,mid+gap/2))
 railsL=[];railsU=[]
 for an in ang:
  l,u=rails(an);railsL.append(l);railsU.append(u)
 vs=[];weights=[];fs=[];matids=[];rows=[]
 def jawW(th,isLower,blend=1.):
  a=abs(th)
  # Around each oral corner retain musculature that moves slightly with the lower jaw.
  if isLower:
   w=1. if a<.86 else max(.08,1.-(a-.86)/.67)
   w*=blend
  else:w=0.
  return {'Head':1-w,'Jaw':w}
 def addrow(pts,weightsFor):
  row=[]
  for pt,w in zip(pts,weightsFor):row.append(len(vs));vs.append(pt);weights.append(w)
  rows.append(row);return row
 def shell(th,row,which,part):
  rx,ry,y,h=row;f=max(0,cos(th));l=abs(sin(th));pt=surf(th,rx,ry,y,h);pt.z=h
  low,high=rails(th)
  if which=='low':
   # Last sublabial band approaches true lower lip, with full rounded chin volume.
   if part>0:
    t=frontshape=math.exp(-((abs(th)/1.45)**6))*.94
    target=low.z-[.125,.103,.077,.048,.026][part]
    pt.z=(1-t)*h+t*target
    if part>=3:pt.y=pt.y*.57+(low.y+.025+(4-part)*.025)*.43
   return pt
  # First two upper muzzle bands follow the curved upper lip edge and blend into broad smooth head.
  if part<3:
   t=(1-part/3)**2
   pt.z=(1-t)*h+t*(high.z+.018+part*.035)
   pt.y=(1-t)*pt.y+t*(high.y-.014+part*.006)
  alpha=abs(math.atan2(sin(th),cos(th)));d=((alpha-.59)/.244)**2+((h-.806)/.122)**2
  inset=.052*math.exp(-2.1*d)-.018*math.exp(-((sqrt(d)-1.)/.32)**2)
  pt.y+=inset*f;pt.x-=math.copysign(inset*.28,pt.x);pt.z-=inset*.12
  return pt
 last=[-10.]*N
 for i,row in enumerate(lower):
  p=[shell(x,row,'low',i) for x in ang]
  for j,pt in enumerate(p):
   pt.z=min(railsL[j].z-.012*(len(lower)-i),max(pt.z,last[j]+.010));last[j]=pt.z
  addrow(p,[jawW(x,True) for x in ang])
 L=addrow(railsL,[jawW(x,True) for x in ang]);U=addrow(railsU,[jawW(x,False) for x in ang])
 last=[v.z for v in railsU]
 for i,row in enumerate(upper):
  p=[shell(x,row,'up',i) for x in ang]
  for j,pt in enumerate(p):pt.z=max(pt.z,last[j]+.012);last[j]=pt.z
  addrow(p,[jawW(x,False) for x in ang])
 gapidx=len(lower)
 def face(x,m=0):fs.append(tuple(x));matids.append(m)
 for j,(aa,bb) in enumerate(zip(rows,rows[1:])):
  for i in range(N):
   q=(i+1)%N
   if j==gapidx and C-A<=i<C+A:continue
   face((aa[i],aa[q],bb[q],bb[i]))
 face(rows[0][::-1]);face(rows[-1])
 # Sculpt the cavity inwards from the lower and upper lip edges, with a rounded oral arch at its rear.
 ids=list(range(C-A,C+A+1));arrL=[L[i] for i in ids];arrU=[U[i] for i in ids]
 def inner(rail,th,depth,is_lower):
  v=rail.copy();centerY=-.907
  v.x*=1-depth*.29
  v.y=centerY+(v.y-centerY)*(1-depth*.76)
  lo,hi=rails(th);gap=hi.z-lo.z
  delta=min(.020,gap*.16)*(.78+.22*max(0,cos(th)))*(1+depth*.35)
  v.z+=delta*(1 if is_lower else -1)
  return v
 pastL=arrL;pastU=arrU
 for depth in [.10,.29,.58,.98]:
  nL=[];nU=[]
  for i in ids:
   th=ang[i];nL.append(len(vs));vs.append(inner(railsL[i],th,depth,True));weights.append(jawW(th,True));nU.append(len(vs));vs.append(inner(railsU[i],th,depth,False));weights.append(jawW(th,False))
  for j in range(len(ids)-1):
   face((pastL[j],pastL[j+1],nL[j+1],nL[j]),1)
   face((pastU[j],nU[j],nU[j+1],pastU[j+1]),1)
  face((pastL[0],nL[0],nU[0],pastU[0]),1);face((pastL[-1],pastU[-1],nU[-1],nL[-1]),1)
  pastL,pastU=nL,nU
 for j in range(len(ids)-1):face((pastL[j],pastL[j+1],pastU[j+1],pastU[j]),1)
 ob=mesh('Head · broad maxilla',vs,fs,[skin,cavity],lambda i,p:weights[i],1,2,mids=matids)
 return ob,rails,inner
HEAD,oralrails,oralinner=continuous_head()
# Shallow tongue surface lies on the actual concave lower palate, fills the front oral volume,
# and is kept behind the true cyan lip in every angle. Both surfaces share Jaw ownership.
def tongue_pad():
 ts=[.085,.127,.21,.34,.47,.60,.72,.79];angw=[.15,.58,.73,.77,.75,.62,.39,.095];U=14;W=U+1;vs=[];fs=[]
 for bottom in [False,True]:
  for j,(t,wd) in enumerate(zip(ts,angw)):
   for k in range(W):
    u=k/U*2-1;th=wd*u;rail,upper=oralrails(th);q=oralinner(rail,th,t,True);ceiling=oralinner(upper,th,t,False).z;top=min((ceiling-q.z)*.86,.064+.126*(1-u*u)**.46*sin(pi*(j/(len(ts)-1)))**.68);q.z+=(-.010 if bottom else top)
    # Soft front edge, never ahead of the physical lower jaw rim.
    vs.append(q)
 G=len(ts)*W
 for off in (0,G):
  for j in range(len(ts)-1):
   for k in range(U):
    a=off+j*W+k;fs.append((a,a+1,a+1+W,a+W))
 edges=list(range(W))+[j*W+U for j in range(1,len(ts))]+list(range(G-2,G-W-1,-1))+[j*W for j in range(len(ts)-2,0,-1)]
 for u,v in zip(edges,edges[1:]+edges[:1]):fs.append((u,u+G,v+G,v))
 return mesh('Mouth · tongue',vs,fs,tongue,'Jaw',4,1)
tongue_pad();bpy.context.view_layer.update()
def tooth(n,base,tip,r,mat,b,g):
 a=V(base);d=V(tip)-a;u=d.normalized();x=u.cross(V((0,1,0))).normalized();y=u.cross(x).normalized();return strip(n,[[a+d*t+(x*cos(i*tau/9)+y*sin(i*tau/9))*r*rad for i in range(9)] for t,rad in [(0,.9),(.16,1),(.56,.76),(.86,.4),(1,.07)]],mat,b,g,1)
for s,si in [('L',1),('R',-1)]:
 # Teeth rooted into the lower/upper oral rails, not manually floating geometry.
 for j,(th,LEN,rad) in enumerate([(.81,.098,.043),(.56,.056,.029),(.72,.064,.031)]):
  low,high=oralrails(si*th);p=(high if j==0 else low);p.y+=.033;p.x*=.987
  tip=p+V((-si*.012,-.019,(-1 if j==0 else 1)*LEN))
  # tooth base sits inside gum, point protrudes into mouth, with simple tapered irregular width.
  tooth(f'Tooth.{s}.{j}',p+V((0,.008,.016 if j==0 else -.018)),tip,rad,claw,'Head' if j==0 else 'Jaw',4)
 # Nostril short slanted inset
 n=V((si*.21,-.92,.33)).normalized();r=V((1,si*.16,si*.23)).normalized();up=n.cross(r).normalized();src=V((si*.106,-1.30,.649))
 ok,pt,no,_=HEAD.ray_cast(src+n*.25,-n,depsgraph=bpy.context.evaluated_depsgraph_get())
 assert ok
 ell('Nostril.'+s,pt+no*.002,(.025,.006,.009),dark,'Head',4,[r,no,up],12,7)
 # Ears are tapered hollow triangular pinnae, not ellipsoid knobs; nested front rings generate a raised rim.
 base=V((si*.610,-.655,.940));R=V((si*.93,.28,.045));Z=V((0,.04,1))
 outline=[(-.119,-.025),(-.059,.095),(.109,.188),(.143,.193),(.126,.10),(.054,-.062),(-.044,-.07)]
 vs=[];fs=[];ms=[]
 for sca,dep in [(.74,.065),(1,.025),(1.0,-.018),(.73,-.034),(.57,.020),(.26,.041)]:
  for xx,zz in outline:vs.append(base+R*(xx*sca*1.26)+Z*((zz-.046)*sca*1.10+.046)+V((0,dep,0)))
 N=len(outline)
 for j in range(5):
  for i in range(N):a=j*N+i;q=j*N+(i+1)%N;fs.append((a,q,q+N,a+N));ms.append(1 if j>=3 else 0)
 fs+=[tuple(range(N)),tuple(range(5*N,6*N))];ms += [0,1];mesh('Ear · pinna.'+s,vs,fs,[skin,ear],'Ear.'+s,1,1,mids=ms)
 # Recess-following pupil, small round wedge sclera, deliberate dark upper and lower contours.
 n=V((si*.40,-.86,.31)).normalized();right=V((si*.91,.415,0)).normalized();up=(V((0,0,1))-n*n.z).normalized()
 center=V((si*.425,-1.108,.887));dg=bpy.context.evaluated_depsgraph_get()
 def project(x,y,depth):
  src=center+right*x+up*y
  ok,p,np_,idx=HEAD.ray_cast(src+n*.47,-n,depsgraph=dg)
  if not ok:raise RuntimeError(('eye projection',s,x,y))
  ev=HEAD.evaluated_get(dg)
  if ev.data.polygons[idx].material_index!=0:raise RuntimeError(('eye crossed inner mouth',s,x,y))
  return p+np_*depth,np_
 def contour(u):
  x=.158*u;top=.035+.052*u-.002*(1-u*u);bot=top-.166*sin(pi*(u+1)*.5)**.56*(1+.20*u);return x,top,bot
 vs=[];uv=[];fs=[];L=20;M=10
 for j in range(M+1):
  v=j/M
  for i in range(L+1):
   u=i/L*2-1;x,yt,yb=contour(u);y=yb+(yt-yb)*v;pt,nn=project(x,y,.006+.008*(1-u*u)*sin(pi*v))
   vs.append(pt);uv.append((.5+x/.345,.5+y/.262))
 for j in range(M):
  for i in range(L):a=j*(L+1)+i;fs.append((a,a+1,a+L+2,a+L+1))
 ob=mesh('Eye · iris and sclera.'+s,vs,fs,eye,'Eye.'+s,4,0,uv);sol=ob.modifiers.new('Lens thickness','SOLIDIFY');sol.thickness=.003
 # Thin physically traced upper lid and lower outline; integrated surface not extruded brow cylinder.
 for title,ma,border in [('Shadow',dark,'upper'),('Lower line',dark,'lower'),('Lid',skin,'hood')]:
  rs=[]
  for i in range(25):
   u=i/24*2-1;x,yt,yb=contour(u);v=(yt if border=='upper' else yb if border=='lower' else yt+.014*(1-u*u)+.010)
   p,nrm=project(x,v,.016 if border!='hood' else .004)
   rad=(.0084 if border=='upper' else .0072 if border=='lower' else .015)*max(.10,sqrt(max(.0001,1-u*u)))
   rs.append([p+nrm*(cos(tau*k/9)*rad*.58)+up*(sin(tau*k/9)*rad) for k in range(9)])
  strip('Eye.'+title+'.'+s,rs,ma,('Eye.'+s if border=='lower' else 'Eyelid.Upper.'+s),4,1)
 rs=[]
 for ii in range(24):
  u=-.94+1.84*ii/23;x,yt,yb=contour(u);pt,nrm=project(x,yt+.031+.049*sin(pi*ii/23),.002)
  rad=.0042*max(.15,sin(pi*ii/23)**.60)
  rs.append([pt+nrm*(cos(tau*k/8)*rad*.70)+up*(sin(tau*k/8)*rad) for k in range(8)])
 strip('Eye.Brow crease.'+s,rs,crease,'Head',4,1)

 for front in [True,False]:
  f='Fore' if front else 'Hind';cx=.73 if front else .80;cy=-.663 if front else .810;bn='End.'+f+'.'+s
  for j,an in enumerate([-.85,0,.85]):
   xx=si*(cx+.192*sin(an));dg=bpy.context.evaluated_depsgraph_get()
   ok,pt,no,idx=BODY.ray_cast(V((xx,cy-.59,.066)),V((0,1,0)),depsgraph=dg)
   if not ok:raise RuntimeError(('paw claw surface missing',f,s,j))
   # Fan out a little on the outer toes, otherwise face the paw's forward direction.
   forward=V((no.x*.74,-1,0)).normalized();right=V((-forward.y,forward.x,0));up=V((0,0,1))
   start=pt-forward*.031;rad=.061 if j==1 else .052;ln=.140 if j==1 else .128
   rs=[]
   for t,w,h,z in [(0,.68,.40,.007),(.14,1.0,1.,.017),(.47,.86,.88,.014),(.78,.50,.50,.004),(1,.045,.07,-.039)]:
    c=start+forward*(ln*t)+up*z
    rs.append([c+right*(rad*w*cos(tau*m/10))+up*(.062*h*sin(tau*m/10)) for m in range(10)])
   strip(f'Claw.{f}.{s}.{j}',rs,claw,bn,2,1)
  # Warts confined to lateral forearm / haunch, not invented flank stripes
  for j,(y,z,r) in enumerate(([(-.35,.70,.045),(-.64,.49,.046),(-.38,.37,.038),(-.60,.235,.026)] if front else [(.65,.66,.051),(.95,.54,.041),(.55,.40,.035),(.87,.24,.029)])):
   xx= ( .913 if front else 1.016 ) if j==0 else ((.99 if front else 1.053) if j==1 else (.948 if front else 1.032))
   ok,p,n,idx=BODY.ray_cast(V((si*2.0,y,z)),V((-si,0,0)),depsgraph=bpy.context.evaluated_depsgraph_get())
   if ok:
    v=n.cross(V((0,0,1))).normalized();h=n.cross(v).normalized()
    ell(f'Skin relief.{f}.{s}.{j}',p-n*.016,(.036,r,r*.89),bump,skinweights(p,idx),2,[n,v,h])
stemY=.20
def ringZ(rows,ns=24):
 return [[(r*cos(tau*i/ns),stemY+r*sin(tau*i/ns),z) for i in range(ns)] for z,r in rows]
trunk=strip('Bloom · tapered barrel trunk',ringZ([(1.015,.17),(1.085,.235),(1.24,.250),(1.44,.238),(1.63,.225),(1.78,.200),(1.83,.145)],32),bark,'Bloom.Stem',3,2)
# Cylindrical seam per face, rather than interpolating across the atlas at 0/1.
uv=trunk.data.uv_layers.new(name='Cylindrical paint')
for p in trunk.data.polygons:
 raw=[((math.atan2(trunk.data.vertices[trunk.data.loops[i].vertex_index].co.y-stemY,trunk.data.vertices[trunk.data.loops[i].vertex_index].co.x)/tau)%1) for i in p.loop_indices]
 for li,u in zip(p.loop_indices,raw):
  z=trunk.data.vertices[trunk.data.loops[li].vertex_index].co.z
  uv.data[li].uv=(u+(1 if max(raw)-min(raw)>.5 and u<.5 else 0),(z-1.045)/.785)
def blades(pet):
 # Six genuine radial leaf plates, not many independent leaflets; six upper petals.
 # Authored front central blade narrows toward its central tip and retains irregular, oblique lobes.
 for i in range(6):
  az=-pi/2+(i+.49 if pet else i)*tau/6
  dr=V((cos(az),sin(az),0));ac=V((-sin(az),cos(az),0));origin=V((0,stemY,0));key=('Petal' if pet else 'Leaf')+'.%02d'%(i+1)
  if pet:
   ts=[0,.055,.13,.23,.36,.48,.59,.71,.82,.91,.975,1.]
   wds=[.032,.042,.063,.092,.142,.208,.266,.320,.365,.379,.363,.324]
   marks=[1.016,1.045,1.000,.985,1.031,1.008];length=marks[i]
   factors=[1.]*len(ts);U=12
  else:
   ts=[0,.035,.095,.16,.24,.33,.39,.435,.475,.52,.565,.601,.64,.687,.73,.774,.82,.855,.895,.930,.968,1.]
   # Broad, almost sector-filling inner lamina, jagged sharply swept distal lobes; no repetitive round scallops.
   left=[1,1,1,1,1,1,1,.54,1,.99,.40,1,1,.37,1,1,.42,1,1,.45,1,1]
   right=[1,1,1,1,1,1,.86,1,1,.51,1,.95,.39,1,1,.38,1,1,.44,1,.83,1]
   if i in (2,5):left,right=right,left
   length=1.395 if i==0 else 1.265 if i==3 else 1.616 if i in (1,5) else 1.503
   base=[.035,.070,.120,.203,.284,.374,.447,.488,.528,.570,.594,.614,.635,.638,.632,.615,.568,.505,.399,.235,.109,.012]
   # Inward plate region reaches nearly the adjacent blade sector; small vertical phasing permits a natural tiered overlap.
   wds=[min(w*(.93 if i in (0,3) else 1.03),.064+.748*t*length) for t,w in zip(ts,base)];U=12
  T=len(ts);width=U+1;vs=[];uv=[];fs=[]
  for underside in [False,True]:
   for j,(t,w) in enumerate(zip(ts,wds)):
    for k in range(width):
     u=k/U*2-1;ab=abs(u)
     if pet:
      curve=1.798+.148*sin(pi*t*.91)-.257*t*t+.012*sin(i*1.8)*t
      # Broad asymmetric petal, both corners slightly swept and distal edge emarginate.
      reach=t*length-.045*t**7*ab**2-.052*t**8*math.exp(-((u-(.29 if i%2 else -.24))/.115)**2)
      z=curve-.047*u*u*sin(pi*(.10+.84*t))+.013*sin(i+u*2.2)*t
      lat=w*u+.018*sin(pi*t+i)*t
      xuv=(i%3+(u+1)*.5)/3.;yuv=((i//3)+t)/2.
     else:
      # Moderately arched blade. The irregular side teeth sweep out from the central midrib
      # and narrow toward the end. A row-local contour factor sets notch depth, not extra fingers.
      mod=(right if u>0 else left)[j];sw=.023*sin(t*7.7+i*1.4)
      # Each lateral tooth peaks forwards and is cut back towards the central lamina by its neighbouring notch.
      reach=t*length+(.168*(mod-.55)+.020)*ab*sin(pi*t)
      lat=w*u*(1-(1-mod)*ab**.9)+sw*sin(pi*t)
      # Limit angular spread outside the stalk. Leaves overlap visually in their own
      # vertical botanical tiers; a common radial doming function means two leaves
      # at the same plan position cannot cross solely because their lengths differ.
      lat=math.copysign(min(abs(lat),.026+.790*reach),lat)
      rho=math.hypot(reach,lat);rr=min(1.07,rho/1.59)
      def S(a,b,x):
       q=max(0,min(1,(x-a)/(b-a)));return q*q*(3-2*q)
      z=1.249+.074*sin(pi*rr)-.211*rr*rr-.028*ab**1.38*sin(pi*min(rr,1.))
      tier=(.033 if i in (0,2,4) else -.025)*S(.215,.39,rho)*(1-.55*S(1.19,1.55,rho))
      z+=tier
      if i==0:z-=.086*S(.97,1.40,rho)
      if i in (1,5):z-=.052*S(1.10,1.61,rho)
      if i in (2,3,4):z-=.035*S(1.04,1.51,rho)
      xuv=(u+1)*.5;yuv=t
     if underside:z-=(.018 if pet else .016)*(.60+.40*(1-u*u))
     pos=origin+dr*reach+ac*lat;pos.z=z;vs.append(pos);uv.append((xuv,yuv))
  G=T*width
  for off in [0,G]:
   for j in range(T-1):
    for k in range(U):
     h=off+j*width+k;fs.append((h,h+1,h+1+width,h+width))
  boundary=list(range(width))+[j*width+U for j in range(1,T)]+list(range(G-2,G-width-1,-1))+[j*width for j in range(T-2,0,-1)]
  for h,l in zip(boundary,boundary[1:]+boundary[:1]):fs.append((h,h+G,l+G,l))
  def W(idx,p):
   t=ts[(idx%G)//width];r=min(1.,max(0.,(t-.16)/.70));return {key:1-r,key+'.Tip':r}
  ob=mesh('Bloom · '+key,vs,fs,petal if pet else leaf,W,3,1,uv)
  # A lightly creased cut perimeter retains the actual deep lobes with one subdivision.
  if not pet:
   per=set(boundary);at=ob.data.attributes.new('crease_edge','FLOAT','EDGE')
   for ed in ob.data.edges:
    u,v=ed.vertices
    if ((u in per and v in per) or (u-G in per and v-G in per)):at.data[ed.index].value=.98
blades(False);blades(True)
# Observed raised skin nodules on the rump in the genuine rear reference. Project each onto the editable surface.
for si in [1,-1]:
 for j,(xx,zz,r) in enumerate([(.25,.53,.040),(.57,.63,.043),(.68,.40,.033),(.81,.43,.035),(.33,.35,.027)]):
  ok,p,n,idx=BODY.ray_cast(V((si*xx,2,zz)),V((0,-1,0)),depsgraph=bpy.context.evaluated_depsgraph_get())
  if ok:
   v=n.cross(V((0,0,1))).normalized();h=n.cross(v).normalized();bn=('Upper.Hind.'+('L' if si>0 else 'R')) if xx>.62 else 'Hips'
   ell(f'Skin relief.Rump.{si}.{j}',p-n*.013,(.034,r,r*.89),bump,skinweights(p,idx),0,[n,v,h])
# Stamen ring: notch silhouette and visible deeper bowl; no seed (male standard).
N=36;rs=[]
for z,r,sp in [(1.795,.075,0),(1.827,.135,0),(1.879,.181,0),(1.943,.215,.051),(1.946,.204,.049),(1.870,.149,.0),(1.844,.060,0)]:
 rs.append([(r*cos(tau*i/N),stemY+r*sin(tau*i/N),z+(sp if i%3==0 else 0.0)) for i in range(N)])
strip('Bloom · golden staminal cup',rs,yellow,'Bloom.Crown',3,0)
ell('Bloom · cup bottom',(0,stemY,1.851),(.112,.112,.023),gold,'Bloom.Crown',3,seg=18,nlat=7)

# Calibrate evaluated cage bounds and centre foot support, bake correction in geometry and edit bones.
def coordinates(obs):
 dg=bpy.context.evaluated_depsgraph_get();ar=[]
 for ob in obs:
  ev=ob.evaluated_get(dg);me=ev.to_mesh();v=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',v);ar.append(v.reshape(-1,3));ev.to_mesh_clear()
 return np.concatenate(ar)
# Pose-specific botanical inclination, and default slightly opened lower jaw. Apply BEFORE height calibration.
fl_origin=V((0,stemY,1.13));fl_rot=Matrix.Rotation(math.radians(-5.0),3,'X')
def floral(v):return fl_origin+fl_rot@(V(v)-fl_origin)
jawpivot=V((0,-.47,.52));jawrot=Matrix.Rotation(math.radians(0.),3,'X')
for ob in objects:
 for v in ob.data.vertices:
  if ob.name.startswith('Bloom ·'):v.co=floral(v.co)
  if 'Jaw' in ob.vertex_groups:
   jj=next((gg.weight for gg in v.groups if ob.vertex_groups[gg.group].name=='Jaw'),0.)
   if jj:v.co=v.co.lerp(jawpivot+jawrot@(v.co-jawpivot),jj)
bpy.context.view_layer.update()
solemin=float(coordinates([BODY])[:,2].min())
for o in objects:
 if o.name.startswith('Claw.'):
  dz=solemin+.00015-float(coordinates([o])[:,2].min())
  if dz>0:
   for v in o.data.vertices:v.co.z+=dz
bpy.context.view_layer.update()
pts=coordinates(objects);low=pts[:,2].min();scale=2/(pts[:,2].max()-low)
# Foot footprint centre = midpoint between planted fore/hind sole centers; ± X symmetrical.
dy=(.810-.663)/2
def pj(p):return (V(p)-V((0,dy,float(low))))*float(scale)
for ob in objects:
 for v in ob.data.vertices:v.co=pj(v.co)
arm=bpy.data.armatures.new('Creature.Rig');rig=bpy.data.objects.new('Creature.Rig',arm);rigcol.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
cats=['0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾 / 翼 / 饰','5 · IK 控制','6 · 辅助与极向'];BC=[arm.collections.new(k) for k in cats];info={}
def B(n,h,t,p=None,g=3,deform=True):
 b=arm.edit_bones.new(n);hh,tt=(floral(h),floral(t)) if n.startswith(('Bloom.','Petal.','Leaf.')) else (h,t);b.head=pj(hh);b.tail=pj(tt)
 if n=='Root':b.head=(0,0,0);b.tail=(0,0,.17)
 b.use_deform=deform
 if p:b.parent=arm.edit_bones[p]
 for bc in list(b.collections):bc.unassign(b)
 BC[g].assign(b);info[n]=(V(h),V(t));return n
B('Root',(0,dy,.005),(0,dy,.18),None,0)
B('Hips',(0,.70,.68),(0,.18,.71),'Root',1);B('Spine',(0,.18,.71),(0,-.18,.73),'Hips',1);B('Chest',(0,-.18,.73),(0,-.40,.76),'Spine',1);B('Neck',(0,-.40,.76),(0,-.57,.77),'Chest',1);B('Head',(0,-.57,.77),(0,-1.07,.66),'Neck',2);B('Jaw',(0,-.47,.52),(0,-1.11,.36),'Head',2)
for s,si in [('L',1),('R',-1)]:
 B('Ear.'+s,(si*.610,-.655,.940),(si*.773,-.609,1.155),'Head',2)
 B('Eye.'+s,(si*.425,-1.108,.887),(si*.425,-1.027,.887),'Head',2)
 B('Eyelid.Upper.'+s,(si*.425,-1.100,.936),(si*.425,-1.014,.936),'Head',2)
 for f,y,k,an in [('Fore',-.54,-.46,-.66),('Hind',.72,.61,.81)]:
  x=si*(.73 if f=='Fore' else .80);h=(x,y,.775);k=(x+si*(.12 if f=='Fore' else .16),k,.46);fn=f+'.'+s;e=(x,an,.116);tip=(x,an-.18,.075)
  B('Upper.'+fn,h,k,('Chest' if f=='Fore' else 'Hips'));B('Lower.'+fn,k,e,'Upper.'+fn);B('End.'+fn,e,tip,'Lower.'+fn)
  ctrl=(x,an,.038);B('IK.'+fn,ctrl,(x,an-.16,.038),'Root',5,False);B('Target.'+fn,e,tip,'IK.'+fn,6,False)
  axis=(V(e)-V(h)).normalized();pv=V(k)-V(h);bend=(pv-axis*pv.dot(axis)).normalized();pos=V(k)+bend*.61;B('Pole.'+fn,pos,pos+V((0,0,.1)),'Root',6,False)
B('Bloom.Stem',(0,stemY,1.075),(0,stemY,1.745),'Spine',4);B('Bloom.Crown',(0,stemY,1.745),(0,stemY,1.92),'Bloom.Stem',4)
for pet in [False,True]:
 for i in range(6):
  a=-pi/2+(i+.49 if pet else i)*tau/6;d=V((cos(a),sin(a),0));p=V((0,stemY,1.798 if pet else 1.255));m=p+d*(.48 if pet else .78)+V((0,0,.10));t=p+d*(1.00 if pet else (1.36 if i==0 else 1.41 if i==3 else 1.64))-V((0,0,.07));key=('Petal' if pet else 'Leaf')+'.%02d'%(i+1)
  B(key,p,m,'Bloom.Crown' if pet else 'Spine',4);B(key+'.Tip',m,t,key,4)
bpy.ops.object.mode_set(mode='OBJECT');rig['ik_fk']=1.;rig.id_properties_ui('ik_fk').update(min=0,max=1,description='1 = IK controls; 0 = direct FK');rig.show_in_front=True
def driver(con):
 f=con.driver_add('influence');v=f.driver.variables.new();v.name='ik';v.targets[0].id=rig;v.targets[0].data_path='["ik_fk"]';f.driver.expression='ik'
# Rest-calibrated pole angle chooses bend plane by searching for closest rest knee.
iks={}
for s in ['L','R']:
 for f in ['Fore','Hind']:
  n=f+'.'+s;lo=rig.pose.bones['Lower.'+n];e=rig.pose.bones['End.'+n];c=lo.constraints.new('IK');c.target=rig;c.subtarget='Target.'+n;c.pole_target=rig;c.pole_subtarget='Pole.'+n;c.chain_count=2;c.use_stretch=False;driver(c);cr=e.constraints.new('COPY_ROTATION');cr.target=rig;cr.subtarget='Target.'+n;cr.target_space=cr.owner_space='POSE';driver(cr)
  best=(1e9,0)
  for a in [i*pi/12 for i in range(-12,12)]:
   c.pole_angle=a;bpy.context.view_layer.update();v=(lo.head-arm.bones[lo.name].head_local).length
   if v<best[0]:best=(v,a)
  for res in [1.,.07,.004]:
   mid=best[1]
   for j in range(-12,13):
    a=mid+math.radians(res)*j;c.pole_angle=a;bpy.context.view_layer.update();v=(lo.head-arm.bones[lo.name].head_local).length
    if v<best[0]:best=(v,a)
  c.pole_angle=best[1];iks[n]=round(best[0],7)
for ob in objects:
 ob.parent=rig;m=ob.modifiers.new('Skin · Creature.Rig','ARMATURE');m.object=rig
for pb in rig.pose.bones:pb.rotation_mode='XYZ'
# Pack source photographs/illustration into the source project only, independently of runtime materials.
for path in (D/'references').glob('*.png'):
 im=bpy.data.images.load(str(path));im.name='REF · '+path.stem;im.pack();im.use_fake_user=True
def camera(n,az,el,target=(0,0,.99),ortho=3.55):
 ca=bpy.data.cameras.new(n);ob=bpy.data.objects.new(n,ca);studio.objects.link(ob);v=V((sin(math.radians(az))*cos(math.radians(el)),-cos(math.radians(az))*cos(math.radians(el)),sin(math.radians(el))));ob.location=V(target)+6*v;ob.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();ca.type='ORTHO';ca.ortho_scale=ortho;return ob
cams={n:camera(n,a,e) for n,a,e in [('front',0,0),('side',90,0),('rear',180,0),('three-quarter',45,7),('ref-home',0,17),('ref-bandai-1',49,5),('ref-bandai-2',83,5),('ref-bandai-3',180,6),('ref-unite',-31,24),('ref-xy-rear',215,4),('ref-go',-32,20),('ref-pro-front',0,-3),('ref-pro-side',-90,3),('ref-pro-rear',180,3),('ref-pro-three-quarter',45,7),('ref-pro-top',0,82),('home-elev24',0,24),('home-elev30',0,30),('home-calibrated',0,21),('pro-calibrated-oblique',55,10)]}
world=bpy.data.worlds.new('Review neutral');sc.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.86,.91,.96,1);world.node_tree.nodes['Background'].inputs[1].default_value=.85
def light(n,p,power,size):
 d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(n,d);studio.objects.link(o);o.location=p;o.rotation_euler=(V((0,0,.9))-o.location).to_track_quat('-Z','Y').to_euler()
light('Review key',(-3,-4,6),320,4);light('Review fill',(3,-4.5,2.8),205,4);light('Review rim',(2,4,5),250,3)
sc.render.engine='CYCLES';sc.cycles.samples=36;sc.cycles.max_bounces=4;sc.cycles.samples=(12 if '--draft' in sys.argv else 36);sc.cycles.use_denoising=False;sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA';sc.render.resolution_x=sc.render.resolution_y=660;sc.render.resolution_percentage=100;sc.camera=cams['three-quarter'];sc.view_settings.view_transform='Standard'
# Initial inspection of the neutral model is regenerated every build.
def render(n,cam,small=False):
 sc.camera=cams[cam];sc.render.resolution_percentage=64 if small else 100;sc.render.filepath=str(D/'renders'/(n+'.png'));bpy.ops.render.render(write_still=True)
sc.frame_set(1);bpy.context.view_layer.update()
if '--draft' in sys.argv:
 for n in ['front','side','rear','three-quarter','ref-home','home-elev24','home-elev30','ref-pro-front','ref-pro-side','ref-pro-rear','ref-pro-top','ref-go','ref-bandai-1','ref-bandai-2','ref-bandai-3']:render(n,n,True)
 print('DRAFT',iks);sys.exit()
exec(compile((D/'scripts'/'actions.py').read_text(),str(D/'scripts'/'actions.py'),'exec'))
