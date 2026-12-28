import bpy,bmesh,math, os, sys, numpy as np, json
from math import sin,cos,pi,exp,sqrt,atan2
from mathutils import Vector
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
from pathlib import Path
D=Path(__file__).resolve().parent.parent; W=D/'work'; R=D/'renders'; T=D/'textures'
for q in (W,R,T):q.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene; s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.0
model=bpy.data.collections.new('模型 · Creature');s.collection.children.link(model)
cats=[]
for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']:
 c=bpy.data.collections.new(n);model.children.link(c);cats.append(c)
def lin(v):return ((v+.055)/1.055)**2.4 if v>.04045 else v/12.92
def rgb(h): return tuple(lin(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
def mat(n,h,rough=.76):
 m=bpy.data.materials.new(n);m.diffuse_color=rgb(h);m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=m.diffuse_color;m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=rough
 return m
skin=mat('皮肤 · 青蓝紫','8398D2');fin=mat('鳍及尾 · 雾蓝','9DB9C6');gold=mat('腹甲 · 奶黄','F0DA9E');brown=mat('背甲 · 暖棕','A8683F');rim=mat('壳缘 · 暖白','F3E6CD');white=mat('爪牙 · 象牙','F8F5EC');ink=mat('嘴线 · 深蓝','465176');spot=mat('颊斑 · 靛','506EA8');nose=mat('鼻孔','425073')
def interp(A):
 a=np.array(A,float);return PchipInterpolator(a[:,0],a[:,1:],axis=0,extrapolate=True)
def xyfn(A):
 p=np.array(A,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];return CubicSpline(t/t[-1],p,axis=0)
def nearest(A):return cKDTree(xyfn(A)(np.linspace(0,1,300)))
def mesh(n,vs,fs,m,cat=0,sub=1,uv=None):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(n,me);cats[cat].objects.link(ob);me.materials.append(m)
 if uv is not None:
  lay=me.uv_layers.new(name='色绘');lay.data.foreach_set('uv',np.asarray([uv[l.vertex_index] for l in me.loops],dtype=np.float32).ravel())
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 for p in me.polygons:p.use_smooth=True
 if sub:
  mod=ob.modifiers.new('可编辑四边笼 · 曲面','SUBSURF');mod.levels=sub;mod.render_levels=sub
 return ob
def ringmesh(n,rings,m,cat=0,sub=1):
 N=len(rings[0]);nr=len(rings); v=[tuple(p) for ring in rings for p in ring];f=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(nr-1) for j in range(N)]
 for k in [0,nr-1]:
  idx=len(v);v.append(tuple(np.mean(rings[k],axis=0)));f.extend((idx,k*N+(j+1)%N,k*N+j) for j in range(N))
 return mesh(n,v,f,m,cat,sub)
def tube(n,pts,m,cat=4,sub=1,N=10):
 # controls x,y,z,width,height; local width is transverse to tangent
 A=np.array(pts,float); rings=[]; old_axis=None
 for i,p in enumerate(A):
  a=Vector(A[min(len(A)-1,i+1),:3]-A[max(i-1,0),:3]).normalized();w=a.cross(Vector((0,0,1)))
  if w.length<.2:w=a.cross(Vector((0,1,0)))
  if old_axis is not None:
   w=old_axis-a*old_axis.dot(a)
  w.normalize();old_axis=w.copy();h=a.cross(w).normalized();rings.append([Vector(p[:3])+w*float(p[3]*cos(2*pi*j/N))+h*float(p[4]*sin(2*pi*j/N)) for j in range(N)])
 return ringmesh(n,rings,m,cat,sub)
def ga(x,a,spread):return exp(-((x-a)/spread)**2)
def lerp(a,b,t):return a*(1-t)+b*t
# Dome, face plane, beak and jaw share a continuous grid. Built as an asymmetric cranium from independent sections.
head=interp([(.487,.011,-.169,.008,.006),(.493,.065,-.16,.06,.041),(.505,.110,-.151,.100,.074),(.523,.152,-.147,.135,.115),(.539,.172,-.142,.149,.138),(.551,.180,-.14,.151,.151),(.565,.188,-.135,.158,.161),(.586,.196,-.13,.163,.167),(.608,.197,-.124,.163,.170),(.655,.197,-.116,.165,.175),(.704,.191,-.110,.168,.170),(.755,.167,-.102,.153,.157),(.798,.127,-.099,.12,.125),(.826,.077,-.098,.073,.082),(.838,.026,-.098,.023,.028),(.8398,.002,-.098,.002,.002)])
# Ocular sleeve parameter domain: recess only the skin underneath the separate convex cornea.
eye_outline_raw=np.array([[.315,.641],[.37,.652],[.45,.669],[.55,.689],[.641,.705],[.699,.691],[.745,.668],[.779,.642],[.789,.618],[.770,.598],[.670,.588],[.545,.583],[.471,.581],[.415,.583],[.382,.594],[.347,.617],[.32,.635],[.315,.641]])
eye_outline=xyfn(eye_outline_raw)(np.linspace(0,1,160,endpoint=False));eye_outline[:,0]=(.315+(eye_outline[:,0]-.315)*1.07)*.165
eye_tree=cKDTree(eye_outline)
def eye_sock(a,z):
 if not (.20<a<.91 and .554<z<.728):return 0.
 xx=a*.165;P=eye_outline;Q=np.roll(P,-1,axis=0);hit=((P[:,1]>z)!=(Q[:,1]>z))&(xx<(Q[:,0]-P[:,0])*(z-P[:,1])/(Q[:,1]-P[:,1]+1e-19)+P[:,0]);inside=int(hit.sum())%2
 dd=eye_tree.query((xx,z))[0]
 return (-.0016-.0045*min(1,dd/.010)) if inside else -.0016*exp(-(dd/.0035)**2)+.0019*exp(-((dd-.0050)/.0034)**2)
def HP(t,z,cap=False):
 t0=(t+pi)%(2*pi)-pi;at=abs(t0);ang2=at+.088*min(1,max(0,(at-.285)/.465))*ga(max(0,at-.77),0,.46)
 co=cos(ang2);si=math.copysign(sin(ang2),t0)
 u=max(-.99998,min(.99998,(z-.6634)/.1766));rx=.199*max(.00001,1-abs(u)**2.55)**.52
 # A single analytic skull dome with a slightly shifted crown and converging mandibular planes.
 cy=-.116+.023*u-.005*ga(u,-.68,.25);rf=.170*max(.00001,1-abs(u)**2.03)**.53;rb=.180*max(.00001,1-abs(u)**2.15)**.54
 # A broad but SHORT beak, with its maximum projection concentrated between the nares, fades at the cheeks.
 d=.031*ga(z,.560,.040)*exp(-(at/.77)**4)+.012*ga(at,.87,.32)*ga(z,.574,.034)+.006*ga(at,.63,.38)*ga(z,.524,.025)
 mouth=.537+.005*ga(at,0,.15)+.025*(min(at,1.27)/1.27)**2
 d-=.0022*ga(z,mouth,.0058)*ga(at,.60,.61)
 # Each brow is a short oblique overhang with a finite outer corner, never a ridge across the whole forehead.
 d+=.0042*ga(z,.633+.110*(at-.278)/.60,.014)*ga(at,.55,.245)
 if not cap:d+=eye_sock(at,z)
 x=rx*math.copysign(abs(si)**.96,si);y=cy-(rf if co>=0 else rb)*math.copysign(abs(co)**.86,co)
 return Vector((x+d*si,y-d*co,z+.004*ga(z,.489,.022)))
head_phi=np.array([0,.10,.18,.25,.30,.35,.40,.45,.50,.55,.60,.65,.70,.75,.80,.85,.91,1.0,1.10,1.23,1.38,1.56,1.74,1.94,2.18,2.41,2.68,2.92,pi]);head_phi=np.r_[-head_phi[-2:0:-1],head_phi]
exec(compile((D/'scripts'/'cranial_pocket.py').read_text(),'cranial_pocket.py','exec'))
zgrid=sorted(set([.487,.489,.492,.497,.503,.509,.515,.52]+list(np.arange(.524,.585,.004))+list(np.arange(.588,.714,.005))+list(np.arange(.718,.83,.012))+[.833,.837,.8398]))
oralmat=mat('口腔 · 唇腭内缘','654252');tongue=mat('口腔 · 舌面','A26572')
create_head(head_phi,zgrid,HP,mesh,skin,oralmat,tongue,mat('唇缘 · 渐变青紫','8794BA'))
def onhead(t,z,d,cap=False):
 return HP(t,z,cap)+Vector((d*sin(t),-d*cos(t),0))
def trace(n,TZ,d,w,m):
 pts=[(*onhead(t,z,d),r*w,r*w*.8) for t,z,r in TZ];return tube(n,pts,m,4,1,8)
for sg in [-1,1]:
 e='L' if sg>0 else 'R'
 trace('Naris.'+e,[(sg*a,z,r) for a,z,r in [(.098,.565,0.05),(.105,.57,.85),(.115,.574,1),(.12,.576,.08)]],.00075,.0028,nose)
 # cheek marking follows curvature, independent of ocular plate
 cen=.893;zc=.584; B=[]
 for row in range(1,8):
  u=row/8
  B.append([onhead(sg*(cen+.117*u*cos(2*pi*j/22)),zc+.008*u*sin(2*pi*j/22)+.003*u*cos(2*pi*j/22),.00085) for j in range(22)])
 B.insert(0,[onhead(sg*(cen+.0003*cos(2*pi*j/22)),zc+.00003*sin(2*pi*j/22),.00085) for j in range(22)])
 B.append([onhead(sg*(cen+.107*cos(2*pi*j/22)),zc+.007*sin(2*pi*j/22)+.0026*cos(2*pi*j/22),-.0017) for j in range(22)])
 ringmesh('CheekPigment.'+e,B,spot,4,1)
 # pigmented convex eye cap. Gaze occupies inner half and terminates at the lower lid rather than white ellipsoid.
 bound=np.array([[.315,.641],[.37,.652],[.45,.669],[.55,.689],[.641,.705],[.699,.691],[.745,.668],[.779,.642],[.789,.618],[.770,.598],[.670,.588],[.545,.583],[.471,.581],[.415,.583],[.382,.594],[.347,.617],[.32,.635],[.315,.641]])
 f2=xyfn(bound);out=f2(np.linspace(0,1,48,endpoint=False));out[:,0]=.315+(out[:,0]-.315)*1.07;ctr=np.array([.526,.635]);vs=[];fs=[];uv=[]
 def adde(p,d):
  vs.append(tuple(onhead(sg*p[0],p[1],d,True)));uv.append(((p[0]-.275)/.585,(p[1]-.57)/.148))
 radii=[.001,.2,.4,.60,.76,.88,.955,.982,1,1,.975,.75,.45,.2,.001]
 for rr in radii:
  for o in out:
   p=ctr+rr*(o-ctr); d=.0010+.0065*(1-rr*rr)
   if len(vs)>=48*9:d=-.013 if len(vs)>=48*10 else -.005
   adde(p,d)
 for k in range(len(radii)-1):
  fs += [(k*48+j,k*48+(j+1)%48,(k+1)*48+(j+1)%48,(k+1)*48+j) for j in range(48)]
 fs += [tuple(reversed(range(48))),tuple(range(48*(len(radii)-1),48*len(radii)))]
 if sg==-1:
  # color atlas in normalized (theta,z) plane, intentionally clips iris at inclined upper lid
  S=900;im=Image.new('RGB',(S,S),'#f3f4f4');dr=ImageDraw.Draw(im)
  def pix(a,b):return (int((a-.275)/.585*S),int((1-(b-.57)/.148)*S))
  def oval(a,b,rx,rz,color,tilt=0):
   P=[pix(a+rx*cos(t)+tilt*rz*sin(t),b+rz*sin(t)) for t in np.arange(0,2*pi,.02)];dr.polygon(P,fill=color)
  oval(.491,.636,.153,.074,'#322625',-.36);oval(.491,.636,.129,.068,'#a7692b',-.36);oval(.487,.643,.055,.050,'#16171a',-.33)
  oval(.474,.665,.043,.016,'#fffaf0',-.14)
  # darkest top line and external corner only; no uniform white-ringed outline
  dr.line([pix(*p) for p in out[:int(len(out)*.32)]],fill='#252638',width=44)
  dr.line([pix(*p) for p in out[int(len(out)*.28):int(len(out)*.55)]],fill='#394057',width=34)
  im.resize((512,512),Image.Resampling.LANCZOS).save(T/'eyes.png')
  eye=mat('眼 · 单侧巩膜琥珀虹膜','DCDBD7',.55);tex=eye.node_tree.nodes.new('ShaderNodeTexImage');tex.extension='EXTEND';tex.image=bpy.data.images.load(str(T/'eyes.png'));tex.image.pack();eye.node_tree.links.new(tex.outputs['Color'],eye.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 ob=mesh('Eye.'+e,vs,fs,eye,4,1,uv)
 trace('UpperLid.'+e,[(sg*a,z,r) for a,z,r in [(.258,.630,.04),(.290,.636,.48),(.317,.642,.95),(.404,.660,1),(.510,.682,1),(.604,.699,1),(.663,.706,.95),(.680,.710,.04)]],.0014,.00285,ink)
 # small fangs emitted down from mouth margin
 # A dental socket pierces the upper lip from its interior; the projecting crown follows the closed lower lip externally.
 tt=sg*.90;zm=.537+.005*ga(abs(tt),0,.15)+.025*(abs(tt)/1.27)**2;fq=[]
 tangent=Vector((cos(tt),sin(tt),0));normal=Vector((sin(tt),-cos(tt),0))
 for zd,wd,th,off in [(.005,.006,.003,-.0034),(.0025,.011,.0038,-.0013),(.0002,.012,.0034,.0018),(-.003,.010,.003,.0039),(-.009,.0063,.0021,.0048),(-.015,.0012,.001,.0042)]:
  c=onhead(tt,zm+zd,off)
  fq.append([c+tangent*float(wd*cos(a))+normal*float(th*sin(a)) for a in np.linspace(0,2*pi,14,endpoint=False)])
 ringmesh('Fang.'+e+' · 上唇牙槽',fq,white,4,1)
# Ear sails are twisted lenses rather than extruded feather outlines. Exterior scallops and cupped faces run through volume.
ep=interp([(0,.132,-.09,.683,.018,.014),(.045,.147,-.080,.704,.039,.024),(.12,.158,-.073,.722,.046,.026),(.22,.171,-.064,.748,.051,.025),(.33,.188,-.054,.781,.057,.023),(.405,.199,-.044,.805,.058,.022),(.445,.205,-.041,.817,.0585,.021),(.52,.214,-.032,.84,.059,.020),(.64,.225,-.019,.875,.058,.017),(.74,.236,-.005,.906,.051,.014),(.82,.246,.009,.931,.044,.012),(.855,.249,.016,.943,.040,.0105),(.885,.254,.020,.952,.036,.0085),(.935,.265,.028,.971,.024,.006),(.985,.274,.039,.99,.010,.003),(1,.277,.043,.995,.001,.001)])
earcolored=fin.copy();earcolored.name='羽鳍 · 内折微色';ec=earcolored.node_tree.nodes.new('ShaderNodeVertexColor');ec.layer_name='FoldDepth';earcolored.node_tree.links.new(ec.outputs['Color'],earcolored.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
for sg in [-1,1]:
 e='L' if sg>0 else 'R';rs=[];ecol=[]
 for u in np.linspace(0,1,42):
  x,y,z,w,h=ep(u);rootpad=ga(u,.21,.22);x+=.013*rootpad;y-=.093*rootpad;z-=.013*rootpad;w*=1+.045*rootpad;h*=1+.12*rootpad;angle=.47+.21*sin(pi*u);w*=1.20*(1+.09*ga(u,.55,.26));h*=1+.18*(1-u);y+=.080*u**1.22;wa=Vector((cos(angle),sin(angle),0));norm=Vector((sin(angle),-cos(angle),.04));P=Vector((x,y,z));ring=[]
  for t in np.linspace(0,2*pi,60,endpoint=False):
   v=cos(t);d=sin(t);along=v*w*(1+.12*v)-.0075*ga(u,.855,.038)*max(0,(v-.60)/.40)**2; depth=(h*(d*(.96 if d<0 else .82))-.026*max(0,d)**2.1*(1-v*v)*sin(pi*u)**.8+.014*max(0,d)*exp(-((v+.60)/.19)**2)*sin(pi*u)**.6)
   groove=max(0,d)*exp(-((v+.40+.090*sin(pi*u))/.12)**2)*sin(pi*u)**.82
   depth-=.009*groove;depth+=.0042*max(0,d)*exp(-((v+.57+.09*sin(pi*u))/.16)**2)*sin(pi*u)
   ecol.append(groove)
   pt=P+wa*float(along)+norm*float(depth);pt.z+=-.009*v*(.45+sin(pi*u))*min(1,w/.03);pt.x*=sg;ring.append(pt)
  rs.append(ring)
 ob=ringmesh('Ear.'+e+' · 双曲羽鳍',rs,earcolored,2,1);ecob=ob.data.color_attributes.new(name='FoldDepth',type='FLOAT_COLOR',domain='POINT');cc=[]
 for dv in ecol+[0,0]:cc.extend([*(np.array(rgb('9DB9C6'))[:3]*[1-.35*dv,1-.27*dv,1-.20*dv]),1])
 ecob.data.foreach_set('color',np.asarray(cc,'f'))
# Chest/arm and leg anatomy: smoothly lofted closed strips with digit articulation built into contours.
for sg in [-1,1]:
 e='L' if sg>0 else 'R'
 # width (perpendicular to forearm axis) and thickness, shoulder base hidden under shell, forearm reaches toward viewer
 exec(compile((D/'scripts'/'three_claw_arm.py').read_text(),'three_claw_arm.py','exec'))
 build_arm(sg,e,mesh,skin,white)
 exec(compile((D/'scripts'/'padded_foot.py').read_text(),'padded_foot.py','exec'))
 build_paw(sg,e,mesh,skin)
# Shell single closed manifold: real inward decompression on scute borders. Relief and pigment independent; seams follow surface including around the sides.
front_paths=[[(0,1.04),(-.012,.65),(.013,.32),(.018,.12),(.042,-.16),(.079,-.43)], [(-1.02,.09),(-.83,-.01),(-.48,-.104),(.042,-.16),(.45,-.114),(.82,-.004),(1.02,.115)],[(.079,-.43),(-.10,-.53),(-.42,-.63),(-.75,-.697),(-.95,-.74)],[(.079,-.43),(.30,-.53),(.62,-.64),(.85,-.71),(.96,-.73)]]
back_paths=[[(-.43,.61),(0,.47),(.43,.61)], [(-.43,.61),(-.50,.28),(-.46,.04),(-.37,-.17),(0,-.34),(.37,-.17),(.46,.04),(.50,.28),(.43,.61)],[(0,.47),(.007,.28),(.002,.06),(0,-.34)],[(-.43,.61),(-.57,.70),(-.70,.78)],[(.43,.61),(.57,.70),(.70,.78)],[(-.37,-.17),(-.60,-.32),(-.75,-.53),(-.78,-.65)],[(.37,-.17),(.60,-.32),(.75,-.53),(.78,-.65)]]
def mapped_material(n,h,paths,line):
 m=mat(n,h)
 S=860;im=Image.new('RGB',(S,S),'#'+h);dr=ImageDraw.Draw(im);ss=(S-1)/2
 for a in paths:
  pts=xyfn(a)(np.linspace(0,1,240))
  dr.line([(round((x+1)*ss),round((1-z)*ss)) for x,z in pts],fill='#'+line,width=11 if '腹' in n else 8,joint='curve')
 im=im.resize((640,640),Image.Resampling.LANCZOS);p=T/('plastron.png' if '腹' in n else 'carapace.png');im.save(p);img=bpy.data.images.load(str(p));img.pack();tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img;m.node_tree.links.new(tex.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);return m
mf=mapped_material('弧面腹甲与盾缝','EEDAA5',front_paths,'9D8956');mb=mapped_material('弓形背盾与分区','AD7248',back_paths,'805334')
trees=[cKDTree(np.concatenate([xyfn(a)(np.linspace(0,1,370)) for a in P])) for P in (front_paths,back_paths)]
V=[];F=[];uv=[];mids=[];N=64
# angle through whole carapace, pole at front or rear. Blanched side rim has softly sculpted anatomical rather than constant tubular curvature.
lat=np.unique(np.r_[np.linspace(-pi/2+.0001,pi/2-.0001,57),-.095,-.075,.080,.09])
for a in lat:
 r=cos(a);dy=sin(a)
 for t in np.linspace(0,2*pi,N,endpoint=False):
  px,pz=r*cos(t),r*sin(t);x=.224*px*(1+.085*pz-.035*pz*pz);z=.356+.230*pz+.019*max(0,-pz)**1.6;ys=.012+.027*pz+.016*pz*pz-.022*px*px
  z+=.037*max(0,pz)**1.8*(1-.85*max(0,-dy));ys+=.056*max(0,pz)**3-.049*ga(pz,.27,.45)*px**2+.035*ga(pz,-.66,.28)*abs(px)**.60
  rr=-.0025*exp(-(a/.16)**2)*(1-.32*abs(pz));cv=.118 if a<0 else .218
  dd=trees[0 if a<0 else 1].query((px,pz))[0];depth=.0070*exp(-(dd/.035)**2)*(1-exp(-(a/.16)**2));y=ys+(cv-depth)*dy+.015*pz*abs(dy)**2
  # slightly less sphere-like belly (larger/flatter front shield plane)
  if a<0:y-=.048*abs(dy)**.48
  x+=rr*cos(t);z+=rr*sin(t)
  V.append((x,y,z));uv.append(((px+1)/2,(pz+1)/2))
for i in range(len(lat)-1):
 for j in range(N):
  k=i*N+j;F.append((k,i*N+(j+1)%N,(i+1)*N+(j+1)%N,k+N));mids.append(0 if (lat[i]+lat[i+1])*.5<-.075 else 1 if (lat[i]+lat[i+1])*.5>.085 else 2)
F.extend([tuple(range(N)),tuple(range(len(V)-N,len(V)))]);mids +=[0,1]
so=mesh('Shell · 盾缝白缘一体甲',V,F,mf,0,1,uv);so.data.materials.append(mb);so.data.materials.append(rim)
for p,mid in zip(so.data.polygons,mids):p.material_index=mid
# Padded ivory return lip. A distinct solid ring wraps the seam of BOTH shields; visible undercuts and
# changing aperture thickness survive the monochrome pass. The oval joins the flared collar above the shoulders.
rs=[];nR=104
for i in range(nR):
 t=2*pi*i/nR;px,pz=cos(t),sin(t)
 x=.224*px*(1+.085*pz-.035*pz*pz);z=.356+.230*pz+.019*max(0,-pz)**1.6+.037*max(0,pz)**1.8
 yc=.012+.027*pz+.016*pz*pz-.022*px*px+.056*max(0,pz)**3-.049*ga(pz,.27,.45)*px**2+.035*ga(pz,-.66,.28)*abs(px)**.60
 rad=.0150*(1+.11*ga(pz,.33,.23)-.10*abs(pz));dep=.0215*(1+.11*abs(px)-.06*pz)
 ring=[]
 for a in np.linspace(0,2*pi,16,endpoint=False):
  dr=-.002+rad*cos(a);y=yc+dep*sin(a)+.10*dr*pz
  ring.append((x+dr*px,y,z+dr*pz))
 rs.append(ring)
nf=len(rs[0]);vs=sum(rs,[]);ff=[(i*nf+j,i*nf+(j+1)%nf,((i+1)%nR)*nf+(j+1)%nf,((i+1)%nR)*nf+j) for i in range(nR) for j in range(nf)]
mesh('ShellRim · 一体环抱甲唇',vs,ff,rim,0,1)
# Independent curling 3-D sweeps; the crest and tips physically travel through the spiral volume.
exec(compile((D/'scripts'/'rolled_cloud.py').read_text(),'rolled_cloud.py','exec'))
create_cloud(mesh,ringmesh,fin,rgb)
# Broader temples and a slightly higher head make the snout visible against the collar; change pigment and all fittings together.
for o in list(cats[1].objects)+list(cats[4].objects):
 for v in o.data.vertices:v.co.x*=1.050;v.co.z+=.010+.014*max(0,(v.co.z-.69)/.15)**1.35
for o in cats[2].objects:
 if o.name.startswith('Ear.'):
  for v in o.data.vertices:
   v.co.x*=1+.050*max(0,min(1,(1.0-v.co.z)/.30));v.co.z+=.010*max(0,min(1,(1.0-v.co.z)/.30))
# concealed short neck keeps nape and shell fused under rotations
ringmesh('Neck · 渐收颈座',[[((rx)*cos(t),y+ry*sin(t),z) for t in np.linspace(0,2*pi,26,endpoint=False)] for z,y,rx,ry in [(.470,.002,.043,.044),(.480,.000,.064,.049),(.493,-.014,.068,.055),(.511,-.032,.065,.052),(.527,-.047,.060,.049),(.550,-.061,.057,.051),(.555,-.061,.038,.040)]],skin,0,1)
# Neutral ready stance: a slight whole chest pitch, wider planted rear stance, no turntable-camera trick.
# Bone rest anchors use the same map in the rig stage.
for gcol in cats:
 for ob in gcol.objects:
  for v in ob.data.vertices:
   p=v.co.copy();z=p.z
   if ob.name.startswith('Leg.'):
    al=min(1,max(0,(z-.075)/.165));al=al*al*(3-2*al)
    p.x+=(1 if ob.name.startswith('Leg.L') else -1)*.014*(1-al)
   elif ob.name.startswith('Tail'):al=.18
   else:al=1.
   ang=np.radians(2.9)*al;yy=p.y;zz=p.z-.226
   p.y=yy*cos(ang)-zz*sin(ang);p.z=.226+yy*sin(ang)+zz*cos(ang);v.co=p
# Normalize actual evaluated neutral silhouette (cage and eventual bind anchors receive exactly the same affine).
def bounds():
 dg=bpy.context.evaluated_depsgraph_get();co=[]
 for ob in model.all_objects:
  if ob.type!='MESH':continue
  ev=ob.evaluated_get(dg);x=np.empty(len(ev.data.vertices)*3,np.float32);ev.data.vertices.foreach_get('co',x);co.append(x.reshape(-1,3))
 A=np.concatenate(co);return A.min(0),A.max(0)
lo,hi=bounds();scale=float(1/(hi[2]-lo[2]));oz=float(lo[2]);yoff=.014
# center of the physically supporting sole patches, area weighted in a 0.8-mm band.
dg=bpy.context.evaluated_depsgraph_get();plant=[]
for ob in [ob for ob in model.all_objects if ob.name.startswith('Leg.')]:
 me=ob.evaluated_get(dg).data;me.calc_loop_triangles();xx=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',xx);xx=xx.reshape(-1,3);ff=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',ff);pp=xx[ff.reshape(-1,3)];q=pp[pp[:,:,2].max(1)<oz+.0008/scale];v1=q[:,1]-q[:,0];v2=q[:,2]-q[:,0];ww=abs(np.cross(v1,v2)[:,2]);plant.append(np.average(q.mean(1),axis=0,weights=ww))
yoff=-float(np.mean(plant,axis=0)[1])
for ob in model.all_objects:
 for v in ob.data.vertices: v.co=Vector((v.co.x*scale,(v.co.y+yoff)*scale,(v.co.z-oz)*scale))
bpy.context.view_layer.update();L,H=bounds();(D/'reports'/'geometry.json').write_text(json.dumps({'version':'Art sculpt R23','min':L.tolist(),'max':H.tolist(),'factor':scale,'ground':oz,'yOffset':yoff},indent=2))
studio=bpy.data.collections.new('Studio · 校验不导出');s.collection.children.link(studio)
world=bpy.data.worlds.new('漫射');s.world=world;world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.74,.79,.86,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.62
def aim(ob,point):ob.rotation_euler=(Vector(point)-ob.location).to_track_quat('-Z','Y').to_euler()
for nm,loc,power,size in [('主光',(-2,-3,4),152,3),('侧光',(2.1,-1.3,2.8),81,2.5),('背光',(.8,2.3,3),86,2.4),('胸腹柔光',(.20,-1.55,.37),9.0,2.40)]:
 l=bpy.data.lights.new(nm,'AREA');l.energy=power;l.shape='DISK';l.size=size;ob=bpy.data.objects.new(nm,l);studio.objects.link(ob);ob.location=loc;aim(ob,(0,0,.45))
cam=bpy.data.objects.new('检视相机',bpy.data.cameras.new('检视相机'));studio.objects.link(cam);s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.13
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=2;s.render.film_transparent=True
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.resolution_x=s.render.resolution_y=640;s.render.resolution_percentage=100
def setup(cam,pos,aimpt,sz):
 cam.location=pos;aim(cam,aimpt);cam.data.ortho_scale=sz
setup(cam,(1.10,-2.45,1.02),(.025,.018,.50),1.14)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.environ.get('MODEL_OUT',str(D/'model.blend')),compress=True)
