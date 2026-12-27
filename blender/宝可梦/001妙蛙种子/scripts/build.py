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
 bone('Ear.Base.'+side,(s*.191,-.20,.472),(s*.222,-.181,.519),'Head',0,2)
 bone('Ear.Tip.'+side,(s*.222,-.181,.519),(s*.246,-.17,.568),'Ear.Base.'+side,0,2)
 bone('Eye.'+side,(s*.166,-.391,.377),(s*.166,-.391,.445),'Head',0,2)
 for fore,limb in [(True,'Fore'),(False,'Hind')]:
  x=s*(.17 if fore else .184);y=-.16 if fore else .203;key=limb+'.'+side
  a=(x,y,.296);b=(x,y+(.027 if fore else -.038),.162);c=(x,y-.004,.052);e=(x,y-.055,.032)
  arms[key]=(a,b,c,e);bone('Upper.'+key,a,b,'Chest' if fore else 'Hips',0,3);bone('Lower.'+key,b,c,'Upper.'+key,0,3);bone('End.'+key,c,e,'Lower.'+key,0,3)
  bone('IK.'+key,c,(x,c[1]+.08,c[2]),'Root',1,5);bone('Target.'+key,c,e,'IK.'+key,2,6)
  p=(x,y+(.24 if fore else -.24),.16);bone('Pole.'+key,p,(x,p[1]+.045,.16),'Root',1,6)
bone('Seed.Base',(0,.15,.345),(0,.168,.505),'Spine',0,4);bone('Seed.Crown',(0,.168,.505),(0,.246,.68),'Seed.Base',0,4)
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
for key in arms:
 pb=rig.pose.bones['Lower.'+key]; c=pb.constraints.new('IK');c.name='Two-link IK';c.target=rig;c.subtarget='Target.'+key;c.pole_target=rig;c.pole_subtarget='Pole.'+key;c.chain_count=2;c.use_stretch=False;drive(c)
 # Minimise neutral joint displacement (pole calibration as in quadruped template).
 j=V(arms[key][1]);best=None
 for a in range(-180,181,15):
  c.pole_angle=radians(a);bpy.context.view_layer.update()
  err=(pb.head-j).length+(pb.bone.matrix_local.to_quaternion().rotation_difference(pb.matrix.to_quaternion()).angle*.01)
  if best is None or err<best[0]:best=err,a
 c.pole_angle=radians(best[1]);r=rig.pose.bones['End.'+key].constraints.new('COPY_ROTATION');r.name='IK ankle orientation';r.target=rig;r.subtarget='Target.'+key;r.target_space='POSE';r.owner_space='POSE';drive(r)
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
rows=[(.181,.058,-.295,-.17),(.195,.132,-.353,-.111),(.213,.191,-.392,-.075),(.239,.241,-.429,-.047),(.250,.256,-.444,-.034),(.258,.263,-.450,-.027),(.265,.264,-.443,-.025),(.272,.263,-.440,-.025),(.278,.263,-.437,-.025),(.284,.265,-.441,-.024),(.291,.270,-.454,-.022),(.302,.275,-.461,-.021),(.322,.281,-.461,-.018),(.352,.280,-.448,-.016),(.397,.270,-.422,-.022),(.442,.254,-.393,-.032),(.475,.239,-.365,-.046),(.501,.212,-.343,-.071),(.529,.176,-.319,-.094),(.549,.117,-.288,-.12),(.556,.050,-.249,-.157)]
for j,(z,rx,yf,yb) in enumerate(rows):
 rr=[]
 for i in range(N):
  t=(i/N-.5)*tau;a=abs(t)/pi*180;c=cos(t);s=sin(t)
  # Mouth slot and smile line blend out at corners; back strips share normal ring spacing.
  smile=.064*(min(1,a/69)**1.88)*max(0,1-abs(z-.274)/.13)
  slot=1-smooth(56,77,a)
  cy=-.20;ry=cy-yf if c>=0 else yb-cy
  if 4<=j<=11 and c>0:
   smY=-.444-(j-4)*.0018;ry=(cy-yf)*slot+(cy-smY)*(1-slot)
  if 3<=j<=12:
   rr0=.241+(.281-.241)*((z-.239)/(.322-.239))**.70;rx=rows[j][1]*slot+rr0*(1-slot)
  py=cy-math.copysign(abs(c)**.82,c)*ry;px=rx*math.copysign(abs(s)**.85,s)
  zz=z+smile-.027*(1-smooth(.242,.294,z))*(1-smooth(40,95,a))-(z-.276)*.98*smooth(17,69,a)*max(0,1-abs(z-.276)/.076)
  jt=(1-smooth(.259,.291,z))*(.025+.90*slot)*smooth(.08,.66,(1+c)/2)
  w=blend('Head','Jaw',jt);idx=b.vert((px,py,zz),w);rr.append(idx);uvd[idx]=(i/N,zz/.7)
 G.append(rr)
holes=[(28,39,16,19,'L'),(9,20,16,19,'R')]
for j in range(len(rows)-1):
 for i in range(N):
  if any(i0<=i<i1 and j0<=j<j1 for i0,i1,j0,j1,_ in holes):continue
  q=[G[j][i],G[j][(i+1)%N],G[j+1][(i+1)%N],G[j+1][i]];a=abs(((i+.5)/N-.5)*360)
  mi=1 if 6<=j<=9 and a<67 else 0
  if mi:
   lu=((i/N-.5)*360/138)+.5;ru=(((i+1)/N-.5)*360/138)+.5;v=(j-6)/4;vn=(j-5)/4
   b.face(q,1,[(lu,v),(ru,v),(ru,vn),(lu,vn)])
  else:b.face(q,0,uvwrap([uvd[v] for v in q]))
ringcap(b,G[0],(0,-.235,.178),'Jaw');ringcap(b,G[-1],(0,-.205,.557),'Head')
# Ear holes extruded from existing skull topology instead of intersecting cones.
for i0,i1,j0,j1,side in holes:
 s=1 if side=='L' else -1;r=perimeter(G,i0,i1,j0,j1,N);verts=[V(b.v[i]) for i in r];cen=sum(verts,V((0,0,0)))/len(r);tip=V((s*.252,-.165,.575))
 for t,f in [(.22,.91),(.62,.58),(.90,.236),(.985,.078)]:
  nr=[]
  for p in verts:
   off=p-cen
   q=cen.lerp(tip,t)+V((off.x*f,off.y*f,off.z*f*.8));nr.append(b.vert(q,blend('Ear.Base.'+side,'Ear.Tip.'+side,smooth(.26,.78,t)) if t>.30 else blend('Head','Ear.Base.'+side,.68)))
  ring_faces(b,r,nr,2);r=nr
 ringcap(b,r,tip,'Ear.Tip.'+side)
head=b.seal('Head | cheeks, lips and grown ears',1,[headmat,mouth,skin],1)
# Body topology: remove four parametric patches and extrude four real connected, tapered limbs.
N=40;b=Bag();G=[];uvd={};rowsB=[(.074,.036,.07),(.095,.155,.17),(.132,.201,.234),(.194,.222,.259),(.267,.236,.279),(.322,.235,.280),(.382,.209,.256),(.421,.173,.217),(.453,.100,.138),(.463,.043,.074)]
def torso(y):
 if y>.1:return blend('Spine','Hips',smooth(.08,.23,y))
 if y>-.08:return blend('Chest','Spine',smooth(-.08,.095,y))
 return blend('Chest','Neck',1-smooth(-.18,-.08,y))
for j,(z,rx,ry) in enumerate(rowsB):
 r=[]
 for i in range(N):
  t=(i/N-.5)*tau;x=rx*sin(t);y=.039-.055*(1-smooth(.11,.25,z))-ry*cos(t);idx=b.vert((x,y,z),torso(y));r.append(idx);uvd[idx]=(i/N,.5+z/.55*.48)
 G.append(r)
bh=[(22,29,1,5,'Fore.L'),(11,18,1,5,'Fore.R'),(31,38,1,5,'Hind.L'),(2,9,1,5,'Hind.R')]
for j in range(len(G)-1):
 for i in range(N):
  if any(i0<=i<i1 and j0<=j<j1 for i0,i1,j0,j1,key in bh):continue
  q=[G[j][i],G[j][(i+1)%N],G[j+1][(i+1)%N],G[j+1][i]];b.face(q,0,uvwrap([uvd[x] for x in q]))
ringcap(b,G[0],(0,.039,.096),'Spine');ringcap(b,G[-1],(0,.039,.468),'Spine')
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
 for zz,dx,dy,rx,ry,tw in [(.205,.006,.0,.086,.094,.50),(.170,.012,.0,.085,.090,.20),(.135,.015,-.004,.080,.083,.0),(.094,.015,-.014,.073,.079,.0),(.055,.011,-.024,.067,.072,.0),(.025,.007,-.035,.064,.065,.0),(.009,.004,-.041,.057,.057,.0),(.000,.003,-.041,.038,.038,.0),(.000,.003,-.041,.018,.018,.0)]:
  # first ring flows forward from dorsal socket, higher outer and lower inner thigh.
  x=a.x+s*dx;y=a.y+dy
  if fore:rx*=1.17+.15*smooth(.10,.19,zz);ry*=1.11+.12*smooth(.10,.19,zz)
  if not fore:rx*=1.17;ry*=1.08;y+=.014-.026*(1-smooth(.07,.30,zz))
  nr=[]
  for d,p in zip(dirs,pts):
   pos=V((x+rx*d.x,y+ry*d.y,zz));pos=pos.lerp(p,.4*tw)
   pos.z+=tw*.084*d.dot(out)
   if zz>=.16:wg=blend('Upper.'+key,'Lower.'+key,1-smooth(.13,.202,zz))
   else:wg=blend('End.'+key,'Lower.'+key,smooth(.029,.146,zz))
   idx=b.vert(pos,wg);nr.append(idx);uvd[idx]=(.5+math.atan2(d.x,-d.y)/tau,pos.z)
  for i in range(len(r)):
   l=(i+1)%len(r);q=[r[i],r[l],nr[l],nr[i]];b.face(q,0,leg_uv(q))
  r=nr
 ringcap(b,r,(x,y,.000),'End.'+key)
body=b.seal('Body | continuous shoulder, thigh and foot loops',0,[bodymat],1)
# Back seed: one closed onion-shaped volume. Its broad helical folds converge into four curled lip tips.
b=Bag();N=56;previous=None
seed_rows=[(.325,.070),(.342,.147),(.361,.195),(.392,.223),(.438,.243),(.486,.245),(.535,.224),(.58,.194),(.617,.157),(.646,.112),(.658,.080),(.673,.059),(.693,.041),(.677,.029),(.668,.015)]
for j,(zz,rr) in enumerate(seed_rows):
 f=max(0,min(1,(zz-.325)/.36));cur=[];w=blend('Seed.Base','Seed.Crown',smooth(.45,.649,zz))
 for i in range(N):
  t=i/N*tau;phase=4*(t+.15+.70*f);l=(1+cos(phase))/2;groove=(1-l)**5;R=rr*(1+.145*l-.105*groove)
  x=R*sin(t)+.006*f*f;y=.15+.123*f**1.64+1.04*R*cos(t)+.070*f**6;z=zz + (.001+.026*(1-f)**2)*(1-l) + .041*smooth(.645,.692,zz)*l**2.4*(.85+.26*sin(t+.45))
  cur.append(b.vert((x,y,z),w))
 if previous:
  for i in range(N):
   q=[previous[i],previous[(i+1)%N],cur[(i+1)%N],cur[i]];pf=max(0,min(1,(seed_rows[j-1][0]-.325)/.36));b.face(q,0,[(i/N,pf),((i+1)/N,pf),((i+1)/N,f),(i/N,f)])
 else:ringcap(b,cur,(0,.15,.315),'Seed.Base')
 previous=cur
ringcap(b,cur,(0,.273,.666),'Seed.Crown');seed=b.seal('Seed | overlapping closed bud',3,[bulb],1)
# Tapered point profiles with non-circular widths, used for tiny claws and two upper milk teeth.
def point(name,p0,p1,r,mat,w,grp):
 b=Bag();p0=V(p0);p1=V(p1);v=(p1-p0).normalized();u=V((1,0,0));u=(u-v*u.dot(v)).normalized();n=v.cross(u);last=None
 for t,rr in [(0,.65),(.16,.96),(.40,.94),(.75,.57),(.92,.20)]:
  cur=[b.vert(p0.lerp(p1,t)+r*rr*(u*cos(i*pi/4)+n*sin(i*pi/4)),w) for i in range(8)]
  if last:ring_faces(b,last,cur)
  else:ringcap(b,cur,p0-v*.003,w)
  last=cur
 ringcap(b,last,p1,w);return b.seal(name,grp,[mat],1)
for key,(a,bj,c,e) in arms.items():
 s=1 if key.endswith('.L') else -1;fore='Fore' in key;y=a[1]-.042+(0 if fore else -.012);x=a[0]+s*.003
 for j,dx in enumerate([-.037,0,.037]):
  ys=y-(.04 if j!=1 else .052)
  point('Claw.'+key+'.'+str(j+1),(x+dx,ys+.004,.022),(x+dx*1.20,ys-.034,.005),.0148,tooth,'End.'+key,2)
# Raycast the smoothed head to seat visual features accurately without floating outlines.
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();h=head.evaluated_get(dg);temp=h.to_mesh();tree=BVHTree.FromPolygons([v.co.copy() for v in temp.vertices],[tuple(p.vertices) for p in temp.polygons]);h.to_mesh_clear()
def onhead(s,t,z,pad):
 t=radians(s*t);d=V((.273*sin(t),-.222*cos(t),0)).normalized();c=V((0,-.2,z));loc,no,ind,dist=tree.ray_cast(c+d*.7,-d,1.);assert loc is not None,(s,t,z);return loc+no*pad
for s,side in [(1,'L'),(-1,'R')]:
 b=Bag();G=[];uvs={}
 for j in range(11):
  v=j/10;r=[]
  for i in range(15):
   u=i/14;theta=19+43*u;z=.341+.148*v+.009*u
   # Transparent eye card follows the curved cheek. Tiny clearance survives blink motion.
   p=onhead(s,theta,z,.0012);idx=b.vert(p,'Eye.'+side);r.append(idx);uvs[idx]=(u,v)
  G.append(r)
 for j in range(10):
  for i in range(14):
   q=[G[j][i],G[j][i+1],G[j+1][i+1],G[j+1][i]];b.face(q,0,[uvs[k] for k in q])
 lid_entries=[];prev=None
 for i in range(23):
  u=i/22;th=23+38*u;zz=.350+.009*(2*u-1)**2+.013*u;wid=.00012+.0033*sin(pi*u)**.67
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
   u=i/14;v=j/10;z=.351+.008*(2*u-1)**2+.0028*v+.013*u
   sh.data[j*15+i].co=onhead(s,19+43*u,z,-.0015)
 for idx,pos in lid_entries:sh.data[idx].co=pos
 p='blink_'+side;rig[p]=0.;rig.id_properties_ui(p).update(min=0.,max=1.,description='Independent curved lid closure / 0 open, 1 closed');drv=sh.driver_add('value').driver;drv.type='AVERAGE';v=drv.variables.new();v.name='blink';v.targets[0].id=rig;v.targets[0].data_path='["'+p+'"]'
 # Explicit, independently editable/projected lid morph; no game texture input.
 # Rigid UV band follows lid squash; damp radial protrusion by curving through the resting shell.
 p=onhead(s,46,.313,.0020)
 point('Tooth.'+side,(p.x,p.y+.002,.316),(p.x-s*.006,p.y+.001,.299),.0075,tooth,'Head',4)
# Enlarge the head's vertical envelope about its mouth plane, including its control pivots and true blink deltas.
HM=Matrix.Translation((0,0,.270))@Matrix.Diagonal((1.,1.,1.11,1.))@Matrix.Translation((0,0,-.270))
for ob in list(groups[1].objects)+list(groups[4].objects):ob.data.transform(HM,shape_keys=True)
bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for eb in ad.edit_bones:
 if eb.name=='Head' or eb.name=='Jaw' or eb.name.startswith(('Ear.','Eye.')):eb.head=HM@eb.head;eb.tail=HM@eb.tail
bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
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
M=Matrix.Diagonal((1.105*f,1.04*f,f,1))@Matrix.Translation((-centre.x,-centre.y,-a.z));ad.transform(M)
for o in parts:o.data.transform(M,shape_keys=True)
# The top-level ARMATURE object AND the first runtime joint are placed at the four-pad origin.
bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT');root=ad.edit_bones['Root'];h0=root.head.copy();root.head=V((0,0,0));root.tail-=h0;bpy.ops.object.mode_set(mode='OBJECT')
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
if QUICK:
 for n,a,e in [('draft',34,10),('draft_front',0,1),('draft_side',90,1),('draft_back',180,1)]:shot(n,a,e,380)
 sys.exit(0)
exec(compile((D/'scripts'/'finish.py').read_text(),str(D/'scripts'/'finish.py'),'exec'))
