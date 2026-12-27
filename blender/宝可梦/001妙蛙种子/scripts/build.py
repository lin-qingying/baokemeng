"""Blender 4.3.2. Fully procedural, character-specific quad cages. No game mesh input."""
import bpy,bmesh,sys,os,json,math,struct
from math import sin,cos,pi,radians,tau
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parents[1]; V=Vector
QUICK='--draft' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1;sc.render.fps=24;sc.frame_start=1;sc.frame_end=25
def collection(n,parent=None):
 c=bpy.data.collections.new(n); (parent or sc.collection).children.link(c);return c
mc=collection('模型 · Creature');groups=[collection(n,mc) for n in ('01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官')]
studio=collection('检查 · Studio'); refs=collection('参考 · References'); cr=collection('骨架 · Rig')
def lin(v):
 v=v/255.;return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def material(name,col,tex=None,alpha=False):
 m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF')
 c=tuple(lin(v) for v in col)+(1,);m.diffuse_color=c;b.inputs['Base Color'].default_value=c;b.inputs['Roughness'].default_value=.78;b.inputs['Specular IOR Level'].default_value=.20
 if tex:
  im=bpy.data.images.load(str(D/'textures'/tex),check_existing=True);im.pack();t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im
  m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
  if alpha:
   m.node_tree.links.new(t.outputs['Alpha'],b.inputs['Alpha']);m.surface_render_method='DITHERED';m.alpha_threshold=.37
 return m
skin=material('Skin | seafoam',(120,193,180));headmat=material('Skin | face marks',(120,193,180),'face_marks.png');bodymat=material('Skin | patterned back and legs',(120,193,180),'body_marks.png')
ink=material('Lid | closed eye crease',(51,76,74));eye=material('Eyes | vermilion',(163,48,50),'eye.png',True)
bulb=material('Seed | green',(49,127,19),'seed_folds.png');fold=material('Seed | fold',(63,133,35))
bulb.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.11
mouth=material('Mouth | recessed tongue and corners',(234,135,132),'oral_cavity.png');tongue=material('Mouth | tongue',(232,132,131));tooth=material('Claw and tooth | warm ivory',(241,237,220))
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def blend(a,b,t):
 t=min(1,max(0,t));return {a:1-t,b:t}
bones={}; arms={}
def bone(n,h,t,p=None,k=0,g=1):bones[n]=(V(h),V(t),p,k,g)
bone('Root',(0,0,0),(0,0,.08),None,0,0)
bone('Hips',(0,.22,.25),(0,.10,.27),'Root');bone('Spine',(0,.10,.27),(0,-.025,.29),'Hips');bone('Chest',(0,-.025,.29),(0,-.14,.32),'Spine');bone('Neck',(0,-.14,.32),(0,-.19,.35),'Chest')
bone('Head',(0,-.19,.35),(0,-.40,.37),'Neck',0,2);bone('Jaw',(0,-.165,.291),(0,-.426,.259),'Head',0,2)
for s,side in [(1,'L'),(-1,'R')]:
 bone('Ear.Base.'+side,(s*.201,-.196,.506),(s*.223,-.181,.548),'Head',0,2)
 bone('Ear.Tip.'+side,(s*.223,-.181,.548),(s*.244,-.17,.598),'Ear.Base.'+side,0,2)
 bone('Eye.'+side,(s*.166,-.399,.391),(s*.166,-.399,.455),'Head',0,2)
 for fore,limb in [(True,'Fore'),(False,'Hind')]:
  x=s*(.167 if fore else .174);y=-.171 if fore else .205;key=limb+'.'+side
  a=(x-s*.019,y+(.027 if fore else .003),.300);b=(x+s*.008,y+(.002 if fore else -.026),.161);c=(x+s*.020,y-(.060 if fore else .045),.052);e=(x+s*.021,y-(.115 if fore else .100),.024)
  arms[key]=(a,b,c,e);bone('Upper.'+key,a,b,'Chest' if fore else 'Hips',0,3);bone('Lower.'+key,b,c,'Upper.'+key,0,3);bone('End.'+key,c,e,'Lower.'+key,0,3)
  bone('IK.'+key,c,(x,c[1]+.08,c[2]),'Root',1,5);bone('Target.'+key,c,e,'IK.'+key,2,6)
  av,bv,cv=map(V,(a,b,c));v=(cv-av).normalized();bend=bv-av-v*(bv-av).dot(v);p=bv+bend.normalized()*.22;bone('Pole.'+key,p,p+V((0,.045,0)),'Root',1,6)
bone('Seed.Base',(0,.142,.349),(0,.157,.508),'Spine',0,4);bone('Seed.Crown',(0,.157,.508),(0,.226,.68),'Seed.Base',0,4)
ad=bpy.data.armatures.new('Creature.Rig'); rig=bpy.data.objects.new('Creature.Rig',ad);cr.objects.link(rig);rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p,k,g) in bones.items():
 eb=ad.edit_bones.new(n);eb.head=h;eb.tail=t;eb.use_deform=k==0
 if p:eb.parent=ad.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
cns=[ad.collections.new(n) for n in ('0 · 总控','1 · 躯干与颈','2 · 头部','3 · 四肢与附肢','4 · 尾 / 翼 / 饰','5 · IK 控制','6 · 辅助与极向')]
for n,(_,_,p,k,g) in bones.items():cns[g].assign(ad.bones[n]);ad.bones[n].color.palette='THEME04' if k==1 else 'THEME13' if k==2 else 'DEFAULT'
rig.show_in_front=True;ad.display_type='STICK';rig['ik_fk']=1.;rig.id_properties_ui('ik_fk').update(min=0.,max=1.,description='1 = IK / 0 = FK')
def drive(con):
 fc=con.driver_add('influence');d=fc.driver;d.type='AVERAGE';v=d.variables.new();v.name='mix';v.targets[0].id=rig;v.targets[0].data_path='["ik_fk"]'
def calibrate_pole(key):
 pb=rig.pose.bones['Lower.'+key];c=pb.constraints[0];j=pb.bone.head_local.copy()
 def test(a):
  c.pole_angle=radians(a);bpy.context.view_layer.update()
  return (pb.head-j).length
 candidates=[(test(a),a) for a in range(-180,181,15)];best=min(candidates)[1]
 for step in (1.,.08,.006):
  candidates=[(test(max(-180.,min(180.,best+k*step))),max(-180.,min(180.,best+k*step))) for k in range(-12,13)]
  best=min(candidates)[1]
 c.pole_angle=radians(best);bpy.context.view_layer.update()
for key in arms:
 pb=rig.pose.bones['Lower.'+key]; c=pb.constraints.new('IK');c.name='Two-link IK';c.target=rig;c.subtarget='Target.'+key;c.pole_target=rig;c.pole_subtarget='Pole.'+key;c.chain_count=2;c.use_stretch=False;drive(c)
 calibrate_pole(key)
 r=rig.pose.bones['End.'+key].constraints.new('COPY_ROTATION');r.name='IK ankle orientation';r.target=rig;r.subtarget='Target.'+key;r.target_space='POSE';r.owner_space='POSE';drive(r)
bpy.context.view_layer.update()
class Bag:
 def __init__(self): self.v=[];self.w=[];self.f=[];self.mi=[];self.uv=[]
 def vert(self,p,w):self.v.append(tuple(p));self.w.append({w:1} if isinstance(w,str) else w);return len(self.v)-1
 def face(self,inds,m=0,uv=None):self.f.append(inds);self.mi.append(m);self.uv.append(uv)
 def seal(self,name,grp,mats,sub=1):
  me=bpy.data.meshes.new(name+' | cage');me.from_pydata(self.v,[],self.f);me.update();ob=bpy.data.objects.new(name,me);groups[grp].objects.link(ob);ob.parent=rig
  for m in mats:me.materials.append(m)
  ul=me.uv_layers.new(name='Author UV')
  for pol,m,uv in zip(me.polygons,self.mi,self.uv):
   pol.material_index=m;pol.use_smooth=True
   if uv:
    for li,co in zip(pol.loop_indices,uv):ul.data[li].uv=co
  for i,w in enumerate(self.w):
   for n,a in w.items():
    if a>1e-7:(ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([i],a,'REPLACE')
  # weld-created subparts are closed by construction; recalc normals and discard unused hole-interior vertices.
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
  if sub:
   mod=ob.modifiers.new('Editable quad smoothing','SUBSURF');mod.levels=sub;mod.render_levels=sub
  mod=ob.modifiers.new('Creature skin','ARMATURE');mod.object=rig;return ob
def ring_faces(b,r1,r2,mat=0,uv=None):
 for k in range(len(r1)):
  l=(k+1)%len(r1);q=[r1[k],r1[l],r2[l],r2[k]];b.face(q,mat,None if not uv else uv(q))
def ringcap(b,r,p,w):
 i=b.vert(p,w)
 for k in range(len(r)):b.face([r[k],r[(k+1)%len(r)],i])
def perimeter(grid,i0,i1,j0,j1,n):
 return [grid[j0][i%n] for i in range(i0,i1)]+[grid[j][i1%n] for j in range(j0,j1)]+[grid[j1][i%n] for i in range(i1,i0,-1)]+[grid[j][i0%n] for j in range(j1,j0,-1)]
def uvwrap(vals,period=1):
 if max(i[0] for i in vals)-min(i[0] for i in vals)>period*.5:
  mi=min(i[0] for i in vals);vals=[(x+period if x<mi+period*.5 else x,v) for x,v in vals]
 return vals
# Head horizontal loops; front has TWO distinct lips and an actual recessed pink oral cavity.
N=48;b=Bag();G=[];uvd={}
# z, width radius, front Y, back Y (negative Y = face)
# Shallow lower jaw, convex cranial roof and broad chin. Every ring is measured in the same metric cage.
rows=[(.197,.071,-.312,-.16),(.211,.152,-.373,-.104),(.225,.213,-.419,-.074),(.240,.257,-.444,-.060),
      (.250,.270,-.458,-.052),(.257,.277,-.463,-.046),(.264,.272,-.454,-.043),(.274,.261,-.433,-.041),
      (.285,.260,-.432,-.040),(.294,.269,-.447,-.039),(.301,.277,-.464,-.039),(.312,.282,-.475,-.038),
      (.335,.282,-.474,-.034),(.363,.280,-.462,-.032),(.410,.275,-.443,-.034),(.462,.259,-.417,-.047),
      (.501,.245,-.390,-.060),(.532,.219,-.359,-.081),(.558,.178,-.323,-.110),(.580,.110,-.279,-.145),(.589,.048,-.238,-.169)]
for j,(z,rx,yf,yb) in enumerate(rows):
 rr=[]
 for i in range(N):
  z,rx,yf,yb=rows[j]
  t=(i/N-.5)*tau;a=abs(t)/pi*180;c=cos(t);sn=sin(t)
  # Lips wrap a curved snout, terminate in dimples, and converge from a truly recessed oral surface.
  slot=1-smooth(35,76,a)
  angleweight=1-smooth(62,118,a)
  smile=.043*(min(1,a/71)**1.80)*angleweight
  mouthweight=max(0.,1-abs(z-.283)/.110)
  # Aperture is broadest centre-left/right and narrows toward curved corners. Lower jaw is shallow.
  zz=z+smile*mouthweight
  if 4<=j<=11:
   zz=.282+(z-.282)*(.22+.78*slot)+smile
   if a>73:
    zz=(z+.012*angleweight)*smooth(73,107,a)+zz*(1-smooth(73,107,a))
  cy=-.216
  if 4<=j<=11:
   neutral_y=-.451-.0022*(j-4);yf=yf*slot+neutral_y*(1-slot)
   # round outer cheek extends further than the snout behind the mouth corner. Avoid the V1 angular flange.
   natural_rx=.268+.012*smooth(.254,.323,z)
   rx=rx*slot+natural_rx*(1-slot)
  yb=yb-.072*smooth(0,.8,-c)*(1-.20*smooth(.45,.58,z))
  ry=cy-yf if c>=0 else yb-cy
  py=cy-math.copysign(abs(c)**.87,c)*ry;px=rx*math.copysign(abs(sn)**.88,sn)
  # Volumetric brow and rounded cheek; local orbital saddle is recessed rather than a texture on flat plane.
  cheek=math.exp(-((a-53)/21)**2-((z-.341)/.066)**2)
  brow=math.exp(-((a-37)/24)**2-((z-.464)/.060)**2)
  orbit=math.exp(-((a-41)/22)**2-((z-.402)/.047)**2)
  px+=math.copysign(.014*cheek+.010*brow-.004*orbit,sn)
  py-=.008*cheek+.009*brow-.007*orbit
  if c<0: px*=1+.07*smooth(.10,.92,-c)
  if a>70:
   py+=.024*math.exp(-((a-115)/29)**2-((z-.353)/.095)**2)
  zz+=.033*max(0.,c)**1.8*smooth(.415,.53,z)
  px*=1+.027*smooth(.29,.36,z)*(1-smooth(.53,.61,z))
  jt=(1-smooth(.267,.302,z))*(.03+.94*slot)*smooth(.08,.66,(1+c)/2)
  w=blend('Head','Jaw',jt);idx=b.vert((px,py,zz),w);rr.append(idx);uvd[idx]=(i/N,zz/.7)
 G.append(rr)
holes=[(29,39,16,19,'L'),(9,19,16,19,'R')]
for j in range(len(rows)-1):
 for i in range(N):
  if any(i0<=i<i1 and j0<=j<j1 for i0,i1,j0,j1,_ in holes):continue
  if (i>=42 or i<6) and 8<=j<17:continue
  q=[G[j][i],G[j][(i+1)%N],G[j+1][(i+1)%N],G[j+1][i]];a=abs(((i+.5)/N-.5)*360)
  mi=1 if 6<=j<=9 and a<67 else 0
  if mi:
   lu=((i/N-.5)*360/138)+.5;ru=(((i+1)/N-.5)*360/138)+.5;v=(j-6)/4;vn=(j-5)/4
   b.face(q,1,[(lu,v),(ru,v),(ru,vn),(lu,vn)])
  else:b.face(q,0,uvwrap([uvd[v] for v in q]))
ringcap(b,G[0],(0,-.239,.196),'Jaw');ringcap(b,G[-1],(0,-.209,.591),'Head')
# Ear holes extruded from existing skull topology instead of intersecting cones.
for i0,i1,j0,j1,side in holes:
 s=1 if side=='L' else -1;r=perimeter(G,i0,i1,j0,j1,N);verts=[V(b.v[i]) for i in r];cen=sum(verts,V((0,0,0)))/len(r);tip=V((s*.247,-.180,.598))
 for t,f in [(.18,.96),(.54,.69),(.80,.40),(.965,.12)]:
  nr=[]
  for p in verts:
   off=p-cen
   q=cen.lerp(tip,t)+V((off.x*f,off.y*f,off.z*f*.84));nr.append(b.vert(q,blend('Ear.Base.'+side,'Ear.Tip.'+side,smooth(.26,.78,t)) if t>.30 else blend('Head','Ear.Base.'+side,.68)))
  ring_faces(b,r,nr,2);r=nr
 ringcap(b,r,tip,'Ear.Tip.'+side)
head_bag=b; head_ring=perimeter(G,42,54,8,17,N)
# Body topology: remove four parametric patches and extrude four real connected, tapered limbs.
N=56;b=Bag();G=[];uvd={};rowsB=[(.070,.048,.097),(.085,.140,.181),(.117,.178,.232),(.153,.201,.255),(.188,.218,.272),(.224,.225,.280),(.262,.234,.285),(.300,.239,.285),(.331,.236,.278),(.359,.227,.264),(.407,.196,.239),(.441,.145,.176),(.460,.078,.086)]
def torso(y):
 if y>.176:return blend('Spine','Hips',smooth(.176,.276,y))
 if y>.045:return {'Spine':1.}
 if y>-.08:return blend('Chest','Spine',smooth(-.08,.045,y))
 return blend('Chest','Neck',1-smooth(-.18,-.08,y))
for j,(z,rx,ry) in enumerate(rowsB):
 r=[]
 for i in range(N):
  t=(i/N-.5)*tau;x=rx*sin(t)*(1+.065*cos(t));y=.039-.036*(1-smooth(.10,.24,z))-ry*cos(t)-.028*max(0.,cos(t))*smooth(.20,.36,z)*(1-smooth(.40,.48,z));y+=.122*max(0.,cos(t))**3*smooth(.10,.25,z);z0=z-.018*max(0.,-cos(t))**1.4*smooth(.15,.42,z);idx=b.vert((x,y,z0),torso(y));r.append(idx);uvd[idx]=(i/N,.5+z/.55*.48)
 G.append(r)
bh=[(34,43,1,9,'Fore.L'),(13,22,1,9,'Fore.R'),(44,54,1,9,'Hind.L'),(2,12,1,9,'Hind.R')]
for j in range(len(G)-1):
 for i in range(N):
  if any(i0<=i<i1 and j0<=j<j1 for i0,i1,j0,j1,key in bh):continue
  if 22<=i<34 and 2<=j<11:continue
  q=[G[j][i],G[j][(i+1)%N],G[j+1][(i+1)%N],G[j+1][i]];b.face(q,0,uvwrap([uvd[x] for x in q]))
ringcap(b,G[0],(0,.038,.066),'Spine');ringcap(b,G[-1],(0,.039,.465),'Spine')
body_ring=perimeter(G,22,34,2,11,N)
for isle,(i0,i1,j0,j1,key) in enumerate(bh):
 r=perimeter(G,i0,i1,j0,j1,N);pts=[V(b.v[i]) for i in r];s=1 if key.endswith('.L') else -1;fore='Fore' in key
 center=sum(pts,V((0,0,0)))/len(pts);a,k,c,e=[V(p) for p in arms[key]];out=V((s*.75,(-.66 if fore else .66),0)).normalized()
 # Oriented coordinates around oblique outlet; along surface/toward top maps to radial outward side of lower rings.
 tang=V((-out.y,out.x,0));w=[p-center for p in pts];ua=[p.dot(tang) for p in w];va=[p.z for p in w];amp=max(abs(x) for x in ua);az=max(abs(x) for x in va)
 dirs=[(tang*(u/amp)+out*(v/az)).normalized() for u,v in zip(ua,va)]
 assert all(uv.length>.9 for uv in dirs)
 def leg_uv(indices):
  vals=[uvd[x] for x in indices];return [(isle*.25+u*.247+.001,.006+v/.40*.465) for u,v in uvwrap(vals)]
 for idx,d,p in zip(r,dirs,pts):
  uvd[idx]=(.5+math.atan2(d.x,-d.y)/tau,p.z)
  # localized shoulder falloff, limb movement also propagates to socket rim.
  old=b.w[idx];b.w[idx]={n:v*.68 for n,v in old.items()};b.w[idx]['Upper.'+key]=.32
 # Organic shoulder/haunch to metapodial volume: upper rings broad and biased into the body,
 # diagonal lean, narrow lower wrist, broadened rounded paw with three scalloped toe pads.
 if fore:
  legrows=[(.254,.010,-.008,.111,.115,.73),(.213,.027,-.025,.109,.112,.34),(.169,.036,-.041,.108,.108,.08),(.126,.044,-.060,.095,.099,0.),(.085,.049,-.075,.084,.089,0.),(.051,.050,-.087,.080,.086,0.),(.025,.049,-.096,.076,.086,0.),(.009,.049,-.099,.063,.073,0.),(0.,.049,-.099,.041,.049,0.),(0.,.049,-.099,.020,.024,0.)]
 else:
  legrows=[(.242,.005,.008,.111,.127,.75),(.200,.015,-.012,.108,.118,.36),(.170,.026,-.030,.096,.107,.10),(.127,.035,-.045,.083,.096,0.),(.086,.038,-.057,.072,.083,0.),(.050,.040,-.066,.072,.080,0.),(.025,.041,-.078,.074,.081,0.),(.009,.041,-.080,.061,.069,0.),(0.,.041,-.080,.040,.045,0.),(0.,.041,-.080,.018,.020,0.)]
 for zz,dx,dy,rx,ry,tw in legrows:
  x=a.x+s*dx;y=a.y+dy;nr=[]
  for d,p in zip(dirs,pts):
   # For contact rings front of paw is lobed, not a flat rectangular pad.
   th=math.atan2(d.x,-d.y);outward=radians(10)*s
   ft=V((cos(outward)*d.x-sin(outward)*d.y,sin(outward)*d.x+cos(outward)*d.y,0))
   toeweight=(1-smooth(.035,.078,zz))*smooth(.05,.75,-d.y)*smooth(.020,.033,zz)
   scallop=(.006+.006*cos(3.4*pi*max(-.5,min(.5,d.x))))*toeweight
   pos=V((x+(rx+scallop)*ft.x,y+(ry+scallop)*ft.y,zz))
   pos=pos.lerp(p,.40*tw)
   pos.z+=tw*.082*d.dot(out)
   if zz>=.16:wg=blend('Upper.'+key,'Lower.'+key,1-smooth(.13,.202,zz))
   else:wg=blend('End.'+key,'Lower.'+key,smooth(.028,.149,zz))
   idx=b.vert(pos,wg);nr.append(idx);uvd[idx]=(.5+math.atan2(d.x,-d.y)/tau,pos.z)
  for i in range(len(r)):
   l=(i+1)%len(r);q=[r[i],r[l],nr[l],nr[i]];b.face(q,0,leg_uv(q))
  r=nr
 ringcap(b,r,(x,y,.000),'End.'+key)
# Bridge the two open quadded boundaries into a single manifold head/neck/torso/limb surface.
body_bag=b;b=head_bag;offset=len(b.v)
for v,w in zip(body_bag.v,body_bag.w):b.vert(v,w)
for f,m,u in zip(body_bag.f,body_bag.mi,body_bag.uv):b.face([k+offset for k in f],m+3,u)
rb=[body_ring[(12-i)%len(body_ring)]+offset for i in range(len(body_ring))]
rh=head_ring
assert len(rb)==len(rh)
for h,k in zip(rh,rb):
 b.w[h]=blend('Head','Neck',.32)
 old=b.w[k];old={n:v*.64 for n,v in old.items()};old['Neck']=old.get('Neck',0)+.36;b.w[k]=old
last=rh
for f in (.28,.61):
 cur=[]
 for h,k in zip(rh,rb):
  a,p=V(b.v[h]),V(b.v[k]);pos=a.lerp(p,f)
  # A rounded, slightly wider bridge merges into high shoulder and chest.
  pos.x*=1+.075*sin(pi*f)
  if f<.5:w=blend('Head','Neck',.69)
  else:w=blend('Neck','Chest',.42)
  cur.append(b.vert(pos,w))
 ring_faces(b,last,cur,2);last=cur
ring_faces(b,last,rb,2)
body=head=b.seal('Body | continuous head, neck, shoulder and limbs',0,[headmat,mouth,skin,bodymat],1)
# Back seed: one closed onion-shaped volume. Its broad helical folds converge into four curled lip tips.
b=Bag();N=56;previous=None
seed_rows=[(.314,.058),(.326,.135),(.351,.200),(.384,.226),(.423,.240),(.466,.247),(.505,.238),(.543,.224),(.577,.199),(.607,.164),(.633,.127),(.652,.083),(.665,.049),(.678,.033),(.680,.024),(.666,.012)]
# Petal edges have asymmetric curvature and distinctly staggered crown tips. Broad lobes reach
# down to the seated base, rather than a symmetric pinched sphere sitting high on the spine.
for j,(zz,rr) in enumerate(seed_rows):
 f=max(0,min(1,(zz-.314)/.37));cur=[];w=blend('Seed.Base','Seed.Crown',smooth(.43,.646,zz))
 for i in range(N):
  t=i/N*tau;phase=4*(t+.12+.69*f+.035*sin(2*t+f));l=(1+cos(phase))/2;groove=(1-l)**7
  width=1+.070*cos(t+.55)+.035*sin(3*t-.45)
  R=rr*width*(1+.136*l-.115*groove)
  x=R*sin(t)+.012*f*f
  rear=smooth(.05,.90,cos(t));mid=smooth(.04,.20,f)*(1-smooth(.42,.68,f))
  y=.148+.073*f**1.53+.99*R*cos(t)+.018*f**6+.025*rear*mid
  z=zz - .025*(1-f)**2*l + .045*smooth(.645,.678,zz)*l**2.7*(.86+.25*sin(t+.45)+.09*cos(3*t))
  z+=.010*(1-f)**2*cos(t+.3)-.066*rear*mid
  cur.append(b.vert((x,y,z),w))
 if previous:
  for i in range(N):
   q=[previous[i],previous[(i+1)%N],cur[(i+1)%N],cur[i]];pf=max(0,min(1,(seed_rows[j-1][0]-.314)/.37));b.face(q,0,[(i/N,pf),((i+1)/N,pf),((i+1)/N,f),(i/N,f)])
 else:ringcap(b,cur,(0,.153,.312),'Seed.Base')
 previous=cur
ringcap(b,cur,(.012,.239,.664),'Seed.Crown');seed=b.seal('Seed | overlapping closed bud',3,[bulb],1)
# Tapered point profiles with non-circular widths, used for tiny claws and two upper milk teeth.
def point(name,p0,p1,r,mat,w,grp):
 b=Bag();p0=V(p0);p1=V(p1);v=(p1-p0).normalized();u=V((1,0,0));u=(u-v*u.dot(v)).normalized();n=v.cross(u);last=None
 for t,rr in [(0,.65),(.16,.96),(.40,.94),(.75,.57),(.92,.20)]:
  cur=[b.vert(p0.lerp(p1,t)+r*rr*(u*cos(i*pi/4)+n*sin(i*pi/4)),w) for i in range(8)]
  if last:ring_faces(b,last,cur)
  else:ringcap(b,cur,p0-v*.003,w)
  last=cur
 ringcap(b,last,p1,w);return b.seal(name,grp,[mat],1)
def claw(name,centre,ang,w):
 # Three-dimensional broad triangular ivory tips: a low seated arch and a raised forward
 # point expose an actual triangular outline in front inspection, not a dotted hemispherical bead.
 b=Bag();c=V(centre);sn,cx=sin(ang),cos(ang)
 A=V((cx,sn,0));F=V((sn,-cx,0));Z=V((0,0,1));last=None
 for z,dy,rx,ry in [(.001,-.005,.013,.008),(.006,-.001,.017,.013),(.013,.003,.015,.013),(.022,.007,.009,.009),(.030,.009,.0035,.0040)]:
  q=[b.vert(c+F*(dy+ry*sin(i*tau/8))+A*(.86*rx*cos(i*tau/8))+Z*(.80*z),w) for i in range(8)]
  if last:ring_faces(b,last,q)
  else:ringcap(b,q,c+F*dy+Z*.001,w)
  last=q
 ringcap(b,last,c+F*.011+Z*.0264,w)
 return b.seal(name,2,[tooth],1)
for key,(a,bj,c,e) in arms.items():
 side=1 if key.endswith('.L') else -1;fore='Fore' in key
 x=a[0]+side*(.049 if fore else .041);y=a[1]-(.099 if fore else .080);ang=radians(side*10)
 A=V((cos(ang),sin(ang),0));F=V((sin(ang),-cos(ang),0))
 for j,dx in enumerate([-.042,0,.042]):
  q=V((x,y,0))+A*dx+F*(.065 if j!=1 else .078)
  claw('Claw.'+key+'.'+str(j+1),q,ang,'End.'+key)
# Raycast the smoothed head to seat visual features accurately without floating outlines.
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();h=head.evaluated_get(dg);temp=h.to_mesh();tree=BVHTree.FromPolygons([v.co.copy() for v in temp.vertices],[tuple(p.vertices) for p in temp.polygons]);h.to_mesh_clear()
def onhead(s,t,z,pad):
 t=radians(s*t);d=V((.273*sin(t),-.222*cos(t),0)).normalized();c=V((0,-.2,z));loc,no,ind,dist=tree.ray_cast(c+d*.7,-d,1.);assert loc is not None,(s,t,z);return loc+no*pad
for s,side in [(1,'L'),(-1,'R')]:
 b=Bag();G=[];uvs={}
 for j in range(11):
  v=j/10;r=[]
  for i in range(15):
   u=i/14;theta=19+42*u;z=.349+.152*v+.011*u
   # Transparent eye card follows the curved cheek. Tiny clearance survives blink motion.
   p=onhead(s,theta,z,.0012);idx=b.vert(p,'Eye.'+side);r.append(idx);uvs[idx]=(u,v)
  G.append(r)
 for j in range(10):
  for i in range(14):
   q=[G[j][i],G[j][i+1],G[j+1][i+1],G[j+1][i]];b.face(q,0,[uvs[k] for k in q])
 lid_entries=[];prev=None
 for i in range(23):
  u=i/22;th=23+37*u;zz=.358+.010*(2*u-1)**2+.013*u;wid=.00012+.0033*sin(pi*u)**.67
  rr=[]
  for v in (-1,0,1):
   z=zz+v*wid;idx=b.vert(onhead(s,th,z,-.003),'Eye.'+side);rr.append(idx);lid_entries.append((idx,onhead(s,th,z,.00165)))
  if prev:
   for l in range(2):b.face([prev[l],prev[l+1],rr[l+1],rr[l]],1)
  prev=rr
 ob=b.seal('Eye.'+side+' | independent eyelid',4,[eye,ink],0)
 basis=ob.shape_key_add(name='Basis');sh=ob.shape_key_add(name='Blink.'+side)
 for j in range(11):
  for i in range(15):
   u=i/14;v=j/10;z=.359+.010*(2*u-1)**2+.0028*v+.013*u
   sh.data[j*15+i].co=onhead(s,19+42*u,z,-.0015)
 for idx,pos in lid_entries:sh.data[idx].co=pos
 p='blink_'+side;rig[p]=0.;rig.id_properties_ui(p).update(min=0.,max=1.,description='Independent curved lid closure / 0 open, 1 closed');drv=sh.driver_add('value').driver;drv.type='AVERAGE';v=drv.variables.new();v.name='blink';v.targets[0].id=rig;v.targets[0].data_path='["'+p+'"]'
 # Explicit, independently editable/projected lid morph; no game texture input.
 # Rigid UV band follows lid squash; damp radial protrusion by curving through the resting shell.
 p=onhead(s,44,.327,-.0010)
 point('Tooth.'+side,(p.x,p.y+.005,.329),(p.x-s*.004,p.y+.003,.306),.0080,tooth,'Head',4)
# Align art bounds and foot-contact centre by applying the correction to vertices AND armature rest data.
parts=[ob for gr in groups for ob in gr.objects if ob.type=='MESH']
def bounds(parts):
 dg=bpy.context.evaluated_depsgraph_get();a=V((9,9,9));b=V((-9,-9,-9))
 for ob in parts:
  eo=ob.evaluated_get(dg);me=eo.to_mesh()
  for vv in me.vertices:
   p=eo.matrix_world@vv.co
   for k in range(3):a[k]=min(a[k],p[k]);b[k]=max(b[k],p[k])
  eo.to_mesh_clear()
 return a,b
a,hi=bounds(parts);f=.7/(hi.z-a.z)
def sole_centres():
 e=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();out={}
 for n in arms:
  idx=body.vertex_groups['End.'+n].index;pts=[v.co.copy() for v in me.vertices if any(g.group==idx and g.weight>.98 for g in v.groups)];zmin=min(v.z for v in pts);pad=[p for p in pts if p.z<zmin+.00001];out[n]=V(tuple((min(v[k] for v in pad)+max(v[k] for v in pad))*.5 for k in range(3)))
 e.to_mesh_clear();return out
centre=sum(sole_centres().values(),V((0,0,0)))/4
M=Matrix.Diagonal((1.055*f,1.02*f,f,1))@Matrix.Translation((-centre.x,-centre.y,-a.z));ad.transform(M)
for o in parts:o.data.transform(M,shape_keys=True)
# Re-anchor pole positions in the baked coordinate system and solve the neutral IK plane to sub-millimeter precision.
def root_origin_and_poles():
 bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
 root=ad.edit_bones['Root'];h0=root.head.copy();root.head=V((0,0,0));root.tail-=h0
 for key in arms:
  a=ad.edit_bones['Upper.'+key].head.copy();b=ad.edit_bones['Lower.'+key].head.copy();c=ad.edit_bones['End.'+key].head.copy()
  v=(c-a).normalized();d=b-a-v*(b-a).dot(v);pole=ad.edit_bones['Pole.'+key];delta=b+d.normalized()*.22-pole.head;pole.head+=delta;pole.tail+=delta
  end=ad.edit_bones['End.'+key];target=ad.edit_bones['Target.'+key];target.roll=end.roll
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 for key in arms:calibrate_pole(key)
root_origin_and_poles()
# Final isotropic dimensional correction using evaluated geometry after solver recalibration.
for repeat in range(2):
 low,high=bounds(parts);center=sum(sole_centres().values(),V((0,0,0)))/4;f2=.7/(high.z-low.z)
 M2=Matrix.Diagonal((f2,f2,f2,1))@Matrix.Translation((-center.x,-center.y,-low.z));ad.transform(M2)
 for o in parts:o.data.transform(M2,shape_keys=True)
 root_origin_and_poles()
# Small sole-only leveling compensates for the evaluated IK solver/skin round-off.
# Apply corrections to the editable contact cage and its claws, never by object transforms.
for _ in range(2):
 pads=sole_centres()
 for ob in [body]+[o for o in parts if o.name.startswith('Claw.')]:
  ids={g.index:g.name.removeprefix('End.') for g in ob.vertex_groups if g.name.startswith('End.')}
  for vv in ob.data.vertices:
   dz=sum(g.weight*pads[ids[g.group]].z for g in vv.groups if g.group in ids)
   vv.co.z-=dz
  ob.data.update()
 bpy.context.view_layer.update()
low,high=bounds(parts);f2=.7/(high.z-low.z)
M2=Matrix.Diagonal((f2,f2,f2,1))@Matrix.Translation((0,0,-low.z));ad.transform(M2)
for o in parts:o.data.transform(M2,shape_keys=True)
bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
root=ad.edit_bones['Root'];h0=root.head.copy();root.head=V((0,0,0));root.tail-=h0
for key in arms:ad.edit_bones['Target.'+key].roll=ad.edit_bones['End.'+key].roll
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
# Neutral shader inspection: broad soft lighting, orthographic cameras, transparent film. No floor/pedestal in source render.
sc.render.engine='CYCLES';sc.cycles.samples=8 if QUICK else 40;sc.cycles.use_denoising=False;sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.film_transparent=True
sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=-.15
sc.world=bpy.data.worlds.new('Neutral fill');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.82,.86,.90,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.77
def aim(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,loc,energy,size):
 d=bpy.data.lights.new(n,'AREA');d.energy=energy;d.shape='DISK';d.size=size;ob=bpy.data.objects.new(n,d);studio.objects.link(ob);ob.location=loc;aim(ob,(0,0,.34))
light('Key | left front',(-1.6,-2.1,2.7),110,2.0);light('Fill | face',(1.6,-1.8,1.1),42,2.0);light('Rim | back',(.40,1.9,2.1),82,1.8)
cd=bpy.data.cameras.new('Orthographic');camera=bpy.data.objects.new('Camera | orthographic',cd);studio.objects.link(camera);sc.camera=camera;cd.type='ORTHO';cd.ortho_scale=.99
def cam(az,el,target=(0,0,.345)):
 a,e=radians(az),radians(el);camera.location=V(target)+V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))*2.7;aim(camera,target)
def shot(name,az,el,res=600,scale=.99,target=(0,0,.345)):
 if '--skip-renders' in sys.argv:return
 sc.render.resolution_x=res;sc.render.resolution_y=res;sc.render.resolution_percentage=100;cam(az,el,target);cd.ortho_scale=scale;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.filepath=str(D/'renders'/(name+'.png'));bpy.ops.render.render(write_still=True)
if not QUICK:
 exec(compile((D/'scripts'/'retopology.py').read_text(),str(D/'scripts'/'retopology.py'),'exec'))
if QUICK:
 for n,a,e in [('draft',31,6),('draft_front',0,1),('draft_side',90,1),('draft_back',180,1)]:shot(n,a,e,380)
 sys.exit(0)
exec(compile((D/'scripts'/'finish.py').read_text(),str(D/'scripts'/'finish.py'),'exec'))
