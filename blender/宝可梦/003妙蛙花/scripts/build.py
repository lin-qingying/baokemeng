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
skin=mat('003 · Lagoon blue',(62,171,181)); lip=skin;dark=mat('003 · Mouth and nostril shadow',(62,39,54));tongue=mat('003 · Tongue',(221,120,127));cavity=mat('003 · Gums',(139,58,69));claw=mat('003 · Ivory',(244,237,212));ear=mat('003 · Inner ear',(173,64,72));lid=skin;eye=mat('003 · Eye',(226,230,218),'eye.png',.43);petal=mat('003 · Petal',(230,90,107),'petal.png');leaf=mat('003 · Leaf',(82,138,68),'leaf.png');bark=mat('003 · Flower trunk',(171,132,68),'bark.png');yellow=mat('003 · Staminal crown',(236,183,70));gold=mat('003 · Crown cup',(184,122,43));bump=mat('003 · Skin relief',(64,164,175));objects=[]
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
 # Interleaved bands and four bridge loops: torso and all four legs form a single closed branching cage.
 rings=[(-.78,.42,.73,.32),(-.68,.68,.73,.43),(-.55,.80,.71,.47),(-.36,.88,.71,.49),(-.12,.92,.70,.50),(.10,.91,.70,.51),(.31,.92,.72,.51),(.54,.95,.73,.51),(.77,.96,.67,.50),(.98,.83,.66,.465),(1.13,.69,.625,.39),(1.23,.38,.60,.24),(1.28,.09,.59,.09)]
 N=24;pos=[];weights=[];fs=[]; rr={}
 for j,(y,r,zc,h) in enumerate(rings):
  for i in range(N):
   a=tau*i/N;v=sin(a);c=cos(a);post=max(0,min(1,(y-.1)/.6));x=r*math.copysign(abs(v)**(1-.32*post),v);z=zc+h*math.copysign(abs(c)**(1-.32*post),c);z-=max(0,-cos(a))**1.3*(.030+.055*(abs(sin(a))**.8) - .020*max(0,y));rr[j,i]=len(pos);pos.append((x,y,z));weights.append(interpW(y,[(-.76,'Neck'),(-.42,'Chest'),(.05,'Spine'),(.58,'Hips')]))
 holes=[]
 for F,J0,J1,legx,yk,kneeY in [('Fore',1,4,.73,-.51,-.42),('Hind',6,10,.77,.72,.55)]:
  for sign,s in [(1,'L'),(-1,'R')]:
   i0,i1=(4,10) if sign==1 else (14,20)
   holes.append((J0,J1,i0,i1));J=J1-J0;I=i1-i0
   edge=[(J0,i) for i in range(i0,i1)]+[(j,i1) for j in range(J0,J1)]+[(J1,i) for i in range(i1,i0,-1)]+[(j,i0) for j in range(J1,J0,-1)]
   prev=[rr[j,i] for j,i in edge];uk,lk,ek=[f'{a}.{F}.{s}' for a in ('Upper','Lower','End')]
   for q in prev:
    ow=weights[q];weights[q]={**{k:v*.4 for k,v in ow.items()},uk:.6}
   for cx,cy,z,rx,ry,blend in [(legx,yk+(.075 if F=='Hind' else 0),.64,.305 if F=='Fore' else .39,.34 if F=='Fore' else .46,0),(legx+.055,kneeY+(.18 if F=='Hind' else 0),.405,.253 if F=='Fore' else .376,.294 if F=='Fore' else .451,0),(legx+.028,yk+(.04 if F=='Hind' else -.015),.25,.212 if F=='Fore' else .245,.24,0),(legx,yk+(.12 if F=='Hind' else -.09),.116,.196,.217,0),(legx,yk+(.10 if F=='Hind' else -.11),.045,.21,.232,0),(legx,yk+(.09 if F=='Hind' else -.115),.009,.193,.213,0),(legx,yk+(.09 if F=='Hind' else -.115),.007,.145,.162,0)]:
    new=[]
    for j,i in edge:
     u=1-(i-i0)/I*2 if sign==1 else (i-i0)/I*2-1;v=(j-J0)/J*2-1;den=math.hypot(u,v);xx=u/den;yy=v/den
     new.append(len(pos));pos.append((sign*(cx+rx*xx),cy+ry*yy,z));weights.append(interpW(z,[(.09,ek),(.22,lk),(.43,lk),(.61,uk)]))
    for a in range(len(prev)):b=(a+1)%len(prev);fs.append((prev[a],prev[b],new[b],new[a]))
    prev=new
   fs.append(tuple(prev))
 for j in range(len(rings)-1):
  for i in range(N):
   if any(j0<=j<j1 and i0<=i<i1 for j0,j1,i0,i1 in holes):continue
   fs.append((rr[j,i],rr[j,(i+1)%N],rr[j+1,(i+1)%N],rr[j+1,i]))
 fs += [tuple(rr[0,i] for i in range(N)),tuple(rr[len(rings)-1,i] for i in range(N))]
 # Excised patch interiors are removed, not left as isolated vertices.
 used=sorted({k for f in fs for k in f});rem={k:i for i,k in enumerate(used)}
 return mesh('Body · continuous shoulder hip and feet', [pos[k] for k in used],[tuple(rem[k] for k in f) for f in fs],skin,lambda i,p:weights[used[i]])
BODY=body()
# Geodesic four-neighbour relaxation across the shoulder/hip junction, not spatial proximity of unrelated limbs.
# The topological bridge spans the torso and foot; the ankle/soles remain anchored.
adj=[set() for _ in BODY.data.vertices]
for ed in BODY.data.edges:
 u,v=ed.vertices;adj[u].add(v);adj[v].add(u)
ws=[{BODY.vertex_groups[g.group].name:g.weight for g in v.groups} for v in BODY.data.vertices]
for it in range(8):
 nxt=[]
 for i,(v,w) in enumerate(zip(BODY.data.vertices,ws)):
  mix=min(.61,max(0,(v.co.z-.115)*2.6));ww={k:x*(1-mix) for k,x in w.items()}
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
# Head: separate upper muzzle and lower mobile jaw matching at commissures, with cavity behind.
def surf(t,rx,ry,yc,z,seam=0):
 x=sin(t);f=max(0,cos(t));return V((rx*x,yc-ry*cos(t)-.075*f**7-(.052*math.exp(-((z-.552)/.087)**2))*f**5,z+seam*(1-f**2)+.018*(abs(x)*f)**2))
def skinweights(p,idx):
 ev=BODY.evaluated_get(bpy.context.evaluated_depsgraph_get())
 vs=[ev.data.vertices[k] for k in ev.data.polygons[idx].vertices];ws={};q=0.
 for v in vs:
  w=1/max(.0001,(v.co-p).length);q+=w
  for gr in v.groups:
   n=BODY.vertex_groups[gr.group].name;ws[n]=ws.get(n,0.)+w*gr.weight
 top=sorted(ws.items(),key=lambda e:-e[1])[:4];sm=sum(x for n,x in top);return {n:x/sm for n,x in top if x/sm>1e-7}
def hpart(n,ls,material,b,sub=2):
 def shaped(theta,row):
  v=surf(theta,*row);front=max(0.,cos(theta));l=abs(sin(theta));h=row[3]
  if n.startswith(('Head · broad','Mouth · cavity')):
   v.z+=(.123*l**1.48-.039*max(0.,1-l/.58)**1.4)*front**.56*math.exp(-((h-.543)/.132)**4)
   v.x*=1+.024*front*(1-front)*4*math.exp(-((h-.582)/.120)**4)
  if n.startswith('Mouth · cavity'):v.y+=.058*front**3*math.exp(-((h-.44)/.14)**4)
  if n.startswith('Jaw · lower'):
   v.z+=.070*l**1.6*front**.36*math.exp(-((h-.348)/.10)**4)
  return v
 rs=[[shaped(tau*i/40,row) for i in range(40)] for row in ls];return strip(n,rs,material,b,1,sub)
hpart('Head · broad maxilla',[(.20,.18,-.65,.555,.01),(.64,.47,-.64,.528,.020),(.785,.52,-.65,.530,.050),(.863,.548,-.64,.551,.057),(.895,.565,-.623,.571,.068),(.862,.55,-.607,.691,.040),(.829,.475,-.575,.834,.018),(.74,.420,-.552,.981,.0),(.575,.356,-.53,1.075,.0),(.36,.22,-.48,1.112,.0),(.12,.11,-.47,1.118,.0)],skin,'Head')
hpart('Jaw · lower mandible',[(.15,.11,-.57,.272,.037),(.57,.352,-.59,.275,.030),(.746,.465,-.612,.297,.090),(.809,.523,-.635,.302,.14),(.827,.541,-.636,.331,.162),(.827,.535,-.634,.350,.178),(.73,.46,-.624,.359,.156),(.31,.22,-.60,.35,.08)],skin,'Jaw')
# Dark oral cavity cradles tongue, receding lateral ends; interior sheet has thickness.
hpart('Mouth · cavity',[(.17,.12,-.62,.325,.05),(.72,.435,-.623,.332,.12),(.81,.483,-.609,.365,.14),(.833,.449,-.597,.471,.09),(.81,.466,-.602,.55,.055),(.4,.27,-.62,.55,.02)],cavity,lambda i,p:interpW(p.z,[(.36,'Jaw'),(.54,'Head')]),1)
ell('Mouth · tongue',(0,-.995,.423),(.552,.212,.122),tongue,'Jaw',4,seg=24,nlat=8)
def tooth(n,base,tip,r,mat,b,g):
 a=V(base);d=V(tip)-a;u=d.normalized();x=u.cross(V((0,1,0))).normalized();y=u.cross(x).normalized();return strip(n,[[a+d*t+(x*cos(i*tau/9)+y*sin(i*tau/9))*r*rad for i in range(9)] for t,rad in [(0,.9),(.16,1),(.56,.76),(.86,.4),(1,.07)]],mat,b,g,1)
for s,si in [('L',1),('R',-1)]:
 # paired maxillary fangs and two lower teeth
 for j,(a,zb,zt,rb) in enumerate([(.89,.585,.477,.037),(.66,0,0,.026),(.80,0,0,.026)]):
  co=surf(si*a,(.819 if j==0 else .818),(.516 if j==0 else .509),(-.638 if j==0 else -.623),.350,.178)
  if j:zb=co.z-.013+.039;zt=co.z+.039+.040
  else:zb+=.062;zt+=.066
  tooth(f'Tooth.{s}.{j}',(co.x,co.y,zb),(co.x*.98,co.y-.011,zt),rb,claw,('Head' if j==0 else 'Jaw'),4)
 # Nostril short slanted inset
 n=V((si*.13,-.93,.35)).normalized();r=V((1,si*.15,si*.16)).normalized();up=n.cross(r).normalized()
 ell('Nostril.'+s,(si*.109,-1.292,.549),(.030,.008,.012),dark,'Head',4,[r,n,up],12,7)
 # Ears are tapered hollow triangular pinnae, not ellipsoid knobs; nested front rings generate a raised rim.
 base=V((si*.626,-.722,.997));R=V((si*.91,.40,.04));Z=V((0,.10,1))
 outline=[(-.125,-.03),(-.05,.120),(.131,.202),(.162,.204),(.144,.111),(.067,-.061),(-.04,-.07)]
 vs=[];fs=[];ms=[]
 for sca,dep in [(.74,.065),(1,.025),(1.0,-.018),(.73,-.034),(.57,.020),(.26,.041)]:
  for xx,zz in outline:vs.append(base+R*(xx*sca*1.40)+Z*((zz-.046)*sca*1.20+.046)+V((0,dep,0)))
 N=len(outline)
 for j in range(5):
  for i in range(N):a=j*N+i;q=j*N+(i+1)%N;fs.append((a,q,q+N,a+N));ms.append(1 if j>=3 else 0)
 fs+=[tuple(range(N)),tuple(range(5*N,6*N))];ms += [0,1];mesh('Ear · pinna.'+s,vs,fs,[skin,ear],'Ear.'+s,1,1,mids=ms)
 # Lens fitted on a tangent to upper muzzle, tapered at both corners. UV eye graphic is original.
 n=V((si*.42,-.84,.335)).normalized();right=V((si*.89,.447,0)).normalized();up=V((0,0,1));up=(up-n*up.dot(n)).normalized();center=V((si*.475,-1.061,.811))
 def lens(x,y,depth):return center+right*x+up*(y+.52*x)+n*depth
 vs=[];uv=[];fs=[];L=14;M=8
 for j in range(M+1):
  v=j/M
  for i in range(L+1):
   uu=i/L;u=2*uu-1;prof=sqrt(max(.0004,1-u*u));y=(-.12*(1-v)+.073*v)*prof
   vs.append(lens(u*.159,y,.004+.024*prof*sin(pi*v)));uv.append((uu,v))
 for j in range(M):
  for i in range(L):a=j*(L+1)+i;fs.append((a,a+1,a+L+2,a+L+1))
 ob=mesh('Eye · iris and sclera.'+s,vs,fs,eye,'Eye.'+s,4,0,uv);sol=ob.modifiers.new('Lens thickness','SOLIDIFY');sol.thickness=.003
 # physical hood and thin shadow rim following asymmetric arch
 for title,rad,ofs,ma in [('Shadow',.010,-.003,dark),('Lid',.058,.031,lid)]:
  rs=[]
  for i in range(16):
   u=i/15*2-1;pr=sqrt(max(.0001,1-u*u));p=lens(u*.161,.073*pr+ofs,.010 if title=='Shadow' else -.008);rs.append([p+n*(cos(tau*k/10)*rad*pr)+up*(sin(tau*k/10)*rad*pr) for k in range(10)])
  strip('Eye.'+title+'.'+s,rs,ma,'Eyelid.Upper.'+s,4,1)
 for front in [True,False]:
  f='Fore' if front else 'Hind';cx=.73 if front else .77;cy=-.625 if front else .811;bn='End.'+f+'.'+s
  for j,an in enumerate([-.81,0,.81]):
   st=V((si*(cx+.158*sin(an)),cy-.174*cos(an),.049));end=st+V((si*.065*sin(an),-.082*cos(an),-.037))
   # conical low claws, rounded ivory triangular tips
   tooth(f'Claw.{f}.{s}.{j}',st+V((0,0,.012)),end,.049 if j!=1 else .056,claw,bn,2)
  # Warts confined to lateral forearm / haunch, not invented flank stripes
  for j,(y,z,r) in enumerate(([(-.39,.59,.045),(-.65,.405,.049),(-.48,.285,.029)] if front else [(.56,.66,.052),(.84,.46,.046),(.62,.33,.035)])):
   xx= ( .913 if front else 1.016 ) if j==0 else ((.99 if front else 1.053) if j==1 else (.948 if front else 1.032))
   ok,p,n,idx=BODY.ray_cast(V((si*2.0,y,z)),V((-si,0,0)),depsgraph=bpy.context.evaluated_depsgraph_get())
   if ok:
    v=n.cross(V((0,0,1))).normalized();h=n.cross(v).normalized()
    ell(f'Skin relief.{f}.{s}.{j}',p-n*.013,(.029,r,r*.91),bump,skinweights(p,idx),2,[n,v,h])
stemY=.20
def ringZ(rows,ns=24):
 return [[(r*cos(tau*i/ns),stemY+r*sin(tau*i/ns),z) for i in range(ns)] for z,r in rows]
trunk=strip('Bloom · tapered barrel trunk',ringZ([(1.045,.16),(1.11,.23),(1.27,.234),(1.54,.208),(1.72,.192),(1.81,.152),(1.83,.09)],32),bark,'Bloom.Stem',3,2)
# Cylindrical seam per face, rather than interpolating across the atlas at 0/1.
uv=trunk.data.uv_layers.new(name='Cylindrical paint')
for p in trunk.data.polygons:
 raw=[((math.atan2(trunk.data.vertices[trunk.data.loops[i].vertex_index].co.y-stemY,trunk.data.vertices[trunk.data.loops[i].vertex_index].co.x)/tau)%1) for i in p.loop_indices]
 for li,u in zip(p.loop_indices,raw):
  z=trunk.data.vertices[trunk.data.loops[li].vertex_index].co.z
  uv.data[li].uv=(u+(1 if max(raw)-min(raw)>.5 and u<.5 else 0),(z-1.045)/.785)
def blades(pet):
 N=6 if pet else 6
 for i in range(N):
  a=-pi/2+(i+.49 if pet else i)*tau/N
  dr=V((cos(a),sin(a),0));ac=V((-sin(a),cos(a),0));origin=V((0,stemY,0));key=('Petal' if pet else 'Leaf')+'.%02d'%(i+1)
  if pet:
   ts=[0,.06,.15,.27,.40,.53,.65,.78,.88,.95,.985,1.]; wds=[.037,.074,.115,.183,.24,.285,.313,.324,.326,.318,.303,.28];length=1.01+(i%2)*.037
  else:
   ts=[0,.07,.19,.35,.54,.74,.88,.968,1.]
   wds=[.058,.13,.233,.323,.406,.450,.470,.477,.477]
   length=1.38*(.87 if i in [0,3] else 1.155)
  U=8 if pet else 40;T=len(ts);width=U+1;vs=[];uv=[];fs=[]
  for underside in [False,True]:
   for j,(t,w) in enumerate(zip(ts,wds)):
    for k in range(width):
     u=k/U*2-1
     # Petal exterior is broad and irregularly notched at the distal edge; no toy pedestal.
     if pet:
      curve=(1.74+.18*sin(pi*t*.92)-.25*t*t)+.012*sin(i*1.8)*t
      reach=t*length-.085*t**8*(abs(u)**2)-.05*t**9*(math.exp(-((u-.45)/.12)**2)+math.exp(-((u+.58)/.10)**2))
      z=curve-.093*u*u*sin(pi*(.10+.84*t))+.019*sin(i+u*2.2)*t
      lat=w*u+.025*sin(pi*t+i)*t
     else:
      # Broad palmate fan: deep, narrow incisions in its distal margin, not a fir-tree sawtooth along the midrib.
      cut=max(max(0.,min(1.,(.079-abs(abs(u)-v))/.043))*dep for v,dep in [(.25,.220),(.50,.242),(.75,.202)])
      reach=length*(t*(1.-.29*abs(u)**1.65)-t**2.8*cut)+.035*abs(u)*sin(pi*t)
      z=1.285+.165*sin(pi*t)-.10*t*t-.080*abs(u)**1.25*sin(pi*t)
      if i==0:z-=.048*t*t
      lat=w*u*1.095-math.copysign(cut*.32*t**2,u)+.028*sin(pi*t)*(1 if i%2 else -1)
     if underside:z-= (.020 if pet else .027)*(.55+.45*(1-u*u))
     pos=origin+dr*reach+ac*lat;pos.z=z;vs.append(pos);uv.append((((1-u)*.5 if pet and i%2 else (u+1)*.5),t))
  G=T*width
  for b in [0,G]:
   for j in range(T-1):
    for k in range(U):
     h=b+j*width+k;fs.append((h,h+1,h+1+width,h+width))
  boundary=list(range(width))+[j*width+U for j in range(1,T)]+list(range(G-2,G-width-1,-1))+[j*width for j in range(T-2,0,-1)]
  for h,l in zip(boundary,boundary[1:]+boundary[:1]):fs.append((h,h+G,l+G,l))
  def W(idx,p):
   t=ts[(idx%G)//width];return {key:1-min(1,t*1.45),key+'.Tip':min(1,t*1.45)}
  ob=mesh('Bloom · '+key,vs,fs,petal if pet else leaf,W,3,1,uv)
blades(False);blades(True)
# Observed raised skin nodules on the rump in the genuine rear reference. Project each onto the editable surface.
for si in [1,-1]:
 for j,(xx,zz,r) in enumerate([(.25,.53,.040),(.57,.63,.043),(.68,.40,.033),(.81,.43,.035),(.33,.35,.027)]):
  ok,p,n,idx=BODY.ray_cast(V((si*xx,2,zz)),V((0,-1,0)),depsgraph=bpy.context.evaluated_depsgraph_get())
  if ok:
   v=n.cross(V((0,0,1))).normalized();h=n.cross(v).normalized();bn=('Upper.Hind.'+('L' if si>0 else 'R')) if xx>.62 else 'Hips'
   ell(f'Skin relief.Rump.{si}.{j}',p-n*.011,(.025,r,r*.93),bump,skinweights(p,idx),0,[n,v,h])
# Stamen ring: notch silhouette and visible deeper bowl; no seed (male standard).
N=36;rs=[]
for z,r,sp in [(1.765,.072,0),(1.796,.125,0),(1.86,.162,0),(1.931,.199,.063),(1.935,.190,.062),(1.86,.138,.0),(1.824,.050,0)]:
 rs.append([(r*cos(tau*i/N),stemY+r*sin(tau*i/N),z+(sp if i%3==0 else 0.0)) for i in range(N)])
strip('Bloom · golden staminal cup',rs,yellow,'Bloom.Crown',3,0)
ell('Bloom · cup bottom',(0,stemY,1.831),(.106,.106,.029),gold,'Bloom.Crown',3,seg=18,nlat=7)

# Calibrate evaluated cage bounds and centre foot support, bake correction in geometry and edit bones.
def coordinates(obs):
 dg=bpy.context.evaluated_depsgraph_get();ar=[]
 for ob in obs:
  ev=ob.evaluated_get(dg);me=ev.to_mesh();v=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',v);ar.append(v.reshape(-1,3));ev.to_mesh_clear()
 return np.concatenate(ar)
# Pose-specific botanical inclination, and default slightly opened lower jaw. Apply BEFORE height calibration.
fl_origin=V((0,stemY,1.13));fl_rot=Matrix.Rotation(math.radians(-5.0),3,'X')
def floral(v):return fl_origin+fl_rot@(V(v)-fl_origin)
jawpivot=V((0,-.47,.52));jawrot=Matrix.Rotation(math.radians(5.8),3,'X')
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
dy=(.811-.625)/2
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
 B('Ear.'+s,(si*.626,-.722,.997),(si*.789,-.661,1.232),'Head',2)
 B('Eye.'+s,(si*.475,-1.061,.811),(si*.475,-.980,.811),'Head',2)
 B('Eyelid.Upper.'+s,(si*.475,-1.054,.851),(si*.475,-.967,.851),'Head',2)
 for f,y,k,an in [('Fore',-.51,-.42,-.60),('Hind',.72,.55,.83)]:
  x=si*(.73 if f=='Fore' else .77);h=(x,y,.817);k=(x+si*(.125 if f=='Fore' else .17),k,.45);fn=f+'.'+s;e=(x,an,.116);tip=(x,an-.18,.075)
  B('Upper.'+fn,h,k,('Chest' if f=='Fore' else 'Hips'));B('Lower.'+fn,k,e,'Upper.'+fn);B('End.'+fn,e,tip,'Lower.'+fn)
  ctrl=(x,an,.038);B('IK.'+fn,ctrl,(x,an-.16,.038),'Root',5,False);B('Target.'+fn,e,tip,'IK.'+fn,6,False)
  axis=(V(e)-V(h)).normalized();pv=V(k)-V(h);bend=(pv-axis*pv.dot(axis)).normalized();pos=V(k)+bend*.61;B('Pole.'+fn,pos,pos+V((0,0,.1)),'Root',6,False)
B('Bloom.Stem',(0,stemY,1.075),(0,stemY,1.745),'Spine',4);B('Bloom.Crown',(0,stemY,1.745),(0,stemY,1.92),'Bloom.Stem',4)
for pet in [False,True]:
 for i in range(6):
  a=-pi/2+(i+.49 if pet else i)*tau/6;d=V((cos(a),sin(a),0));p=V((0,stemY,1.74 if pet else 1.272));m=p+d*(.48 if pet else .66)+V((0,0,.12));t=p+d*(1.00 if pet else 1.35)-V((0,0,.07));key=('Petal' if pet else 'Leaf')+'.%02d'%(i+1)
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
cams={n:camera(n,a,e) for n,a,e in [('front',0,0),('side',90,0),('rear',180,0),('three-quarter',45,7),('ref-home',0,17),('ref-bandai-1',49,5),('ref-bandai-2',83,5),('ref-bandai-3',180,6),('ref-unite',-31,24),('ref-xy-rear',215,4)]}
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
 for n in ['ref-home','ref-bandai-1','ref-bandai-2','ref-bandai-3']:render(n,n,True)
 print('DRAFT',iks);sys.exit()
exec(compile((D/'scripts'/'actions.py').read_text(),str(D/'scripts'/'actions.py'),'exec'))
