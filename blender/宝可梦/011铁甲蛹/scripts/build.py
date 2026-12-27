import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from surface import shape,R
from math import pi,sin,cos,sqrt,radians
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.;s.render.fps=24
def coll(n,p):
 c=bpy.data.collections.new(n);p.children.link(c);return c
base=coll('模型 · Creature',s.collection);sub=[coll(n,base) for n in ['01 · 主体','02 · 头部','03 · 四肢与翼','04 · 饰件','05 · 五官']];rc=coll('骨架 · Rig',s.collection);studio=coll('检查 · Studio',s.collection)
def linear(n):
 v=n/255;return v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4
def material(n,rgb,tex=None):
 m=bpy.data.materials.new(n);m.use_nodes=True;pr=m.node_tree.nodes.get('Principled BSDF');v=[linear(x) for x in rgb]+[1.];pr.inputs['Base Color'].default_value=v;m.diffuse_color=v;pr.inputs['Roughness'].default_value=.69;pr.inputs['Specular IOR Level'].default_value=.06
 if tex:
  im=bpy.data.images.load(str(D/'textures'/tex));im.pack();tn=m.node_tree.nodes.new('ShaderNodeTexImage');tn.image=im;m.node_tree.links.new(tn.outputs['Color'],pr.inputs['Base Color'])
 return m
green=material('Cuticle · apple green',(111,183,18),'cocoon-color.png');ey=material('Iris · half-lidded',(242,244,230),'iris.png');lid=material('Upper lid · cuticle',(108,172,24));rim=material('Eyelid edge · olive',(60,88,27))
parts=[]
def mesh(n,verts,faces,mat,col):
 me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(n,me);col.objects.link(o)
 for m in mat:me.materials.append(m)
 for p in me.polygons:p.use_smooth=True
 parts.append(o);return o
def uvs(o,uf):
 u=o.data.uv_layers.new(name='UVMap')
 for p,coords in zip(o.data.polygons,uf):
  for ix,c in zip(p.loop_indices,coords):u.data[ix].uv=c
# Extra longitudinal support of the three lower scutes and the dorsal shoulder is local only.
ts=sorted(set([0,.25,.65]+[float(i) for i in range(1,19)]+[4.5,5.6,6.25,7.48,8.82,9.23,11.5,12.35,12.55,12.77,14.15,14.36,14.60,15.68,15.89,16.13,17.6]))
N=40;vert=[];fs=[];uv=[];tv=[]
for j,t in enumerate(ts):
 for k in range(N):vert.append(shape(t,k/N));tv.append(t)
 if j:
  for k in range(N):
   a=(j-1)*N+k;b=(j-1)*N+(k+1)%N;c=j*N+(k+1)%N;d=j*N+k
   fs.append((a,d,c,b));uv.append(((k/N,1-ts[j-1]/18),(k/N,1-t/18),((k+1)/N,1-t/18),((k+1)/N,1-ts[j-1]/18)))
# near-zero ring tips; cap as triangles with locked poles.
for j in [0,len(ts)-1]:
 pp=[sum(vert[j*N+k][h] for k in range(N))/N for h in range(3)];pp[2]+=.0006 if j==0 else 0.;vi=len(vert);vert.append(pp);tv.append(ts[j])
 for k in range(N):
  a=j*N+k;b=j*N+(k+1)%N
  fs.append((a,b,vi) if j==0 else (b,a,vi));uv.append(((.2,1-ts[j]/18),(.2,1-ts[j]/18),(.2,1-ts[j]/18)))
shell=mesh('Shell • continuous crescent',vert,fs,[green],sub[0]);uvs(shell,uv);mod=shell.modifiers.new('Cage smoothing • 1','SUBSURF');mod.levels=1;mod.render_levels=1
# Structural and surface dimensions are set against the evaluated shell, not viewport modifiers alone.
bpy.context.view_layer.update();ar=points(shell);lo,hi=ar.min(0),ar.max(0);fac=.7/(hi[2]-lo[2]);foot=ar[ar[:,2]<lo[2]+.000004];center=(foot.min(0)+foot.max(0))*.5;sh=V((-center[0],-center[1],-lo[2]))
def transform(p):return (V(p)+sh)*float(fac)
for v in shell.data.vertices:v.co=transform(v.co)
bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get();es=shell.evaluated_get(dep)
def surfaceX(y,z,side):
 hit,co,n,idx=es.ray_cast((side*.55,y,z),(-side,0,0))
 assert hit,('off shell',y,z)
 return co.x
# Fitted conjunctiva and heavy lids form one continuous mesh per side. Boundary and pupil UV
# remain on their own native surface rather than reading the shell image.
for sign,sd in [(1,'L'),(-1,'R')]:
 ev=[];closed=[];f=[];q=[];idx=[]
 for i in range(33):
  u=i/32;e=2*u-1; chord=sqrt(max(.00012,1-e*e))
  # slight caudal fall of upper lid matches the in-game unexcited gaze.
  y=transform((0,(179.5-262)*.00382,0)).y+e*.058*fac
  central=transform((0,0,(279-158)*.00382)).z-e*.011*fac
  low=-chord*.043*fac;high=chord*.051*fac;cut=chord*.002*fac
  def row(cut):
   return [low,low+chord*.0016*fac, (low+chord*.0016*fac+cut)*.5,cut,cut+chord*.0028*fac,(high+cut)*.5,high]
  for k,(z,zz) in enumerate(zip(row(cut),row(low+chord*.0018*fac))):
   def co(off):
    vz=central+off;d=(off/(.048*fac))**2+e*e;bulge=.00125+.0071*max(0,1-d)
    if k in [3,4,5]:bulge+=[.0019,.0037,.0045][k-3]*chord
    return (surfaceX(y,vz,sign)+sign*bulge,y,vz)
   ev.append(co(z));closed.append(co(zz))
  if i:
   for k in range(6):
    a=(i-1)*7+k;b=i*7+k;c=b+1;d=a+1;vs=(a,b,c,d);sct=[0,0,.5,1,1,1,1]
    qq=(((i-1)/32,sct[k]),(i/32,sct[k]),(i/32,sct[k+1]),((i-1)/32,sct[k+1]))
    f.append(vs if sign>0 else vs[::-1]);q.append(qq if sign>0 else qq[::-1]);idx.append([2,0,0,2,1,1][k])
 ob=mesh('Eye.Pigment.'+sd,ev,f,[ey,lid,rim],sub[4]);uvs(ob,q)
 for p,j in zip(ob.data.polygons,idx):p.material_index=j
 ob.shape_key_add(name='Basis');sk=ob.shape_key_add(name='Blink.'+sd)
 for v,p in zip(sk.data,closed):v.co=p
arm=bpy.data.armatures.new('Pupa • skeleton');r=bpy.data.objects.new('Creature.Rig',arm);rc.objects.link(r);r.show_in_front=True;r.data.display_type='BBONE';bpy.context.view_layer.objects.active=r;r.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,parent=None,deform=True):
 b=arm.edit_bones.new(n);b.head=h;b.tail=t;b.use_deform=deform
 if parent:b.parent=arm.edit_bones[parent]
 return b
bone('Root',(0,0,0),(0,0,.12));bone('Target.Rock',(0,0,0),(0,0,.12),None,False)
def pix(y,z):return transform((0,(y-262)*.00382,(279-z)*.00382))
bone('Shell.Crown',pix(230,258),pix(180,101),'Root');bone('Abdomen.Tip',pix(280,254),pix(339,249),'Root')
bpy.ops.object.mode_set(mode='OBJECT');con=r.pose.bones['Root'].constraints.new('COPY_TRANSFORMS');con.name='Overall rock / test locomotion';con.target=r;con.subtarget='Target.Rock';con.owner_space='LOCAL';con.target_space='LOCAL'
for nm,bs in [('0 · 总控',['Target.Rock']),('1 · 蛹壳',['Root','Shell.Crown']),('4 · 腹尖',['Abdomen.Tip'])]:
 bc=arm.collections.new(nm)
 for name in bs:
  b=arm.bones[name]
  for old in list(b.collections):old.unassign(b)
  bc.assign(b);b.color.palette='THEME04' if name=='Target.Rock' else 'THEME03'
for o in parts:
 o.parent=r
 if o==shell:
  groups={n:o.vertex_groups.new(name=n) for n in ('Root','Shell.Crown','Abdomen.Tip')}
  for i,t in enumerate(tv):
   crown=min(1,max(0,(11.4-t)/2.4));tail=min(1,max(0,(t-12)/2.4));w=[1-crown-tail,crown,tail]
   for g,v in zip(groups.values(),w):
    if v>0:g.add([i],v,'REPLACE')
 else:
  g=o.vertex_groups.new(name='Shell.Crown');g.add(list(range(len(o.data.vertices))),1.,'REPLACE');sd=o.name[-1]
  r['blink_'+sd]=0.;r.id_properties_ui('blink_'+sd).update(min=0,max=1)
  fc=o.data.shape_keys.key_blocks[1].driver_add('value');dr=fc.driver;dr.expression='min(max(blink,0.0),1.0)';v=dr.variables.new();v.name='blink';v.type='SINGLE_PROP';v.targets[0].id=r;v.targets[0].data_path='["blink_'+sd+'"]'
 a=o.modifiers.new('Creature.Rig • normalised skin','ARMATURE');a.object=r
# Each action is a bounded binding test; the immobile pupa has no gait or mouth.
s.render.fps=24
for name,nfr in SPECS.items():
 rigreset(r);act=bpy.data.actions.new(name);act.use_fake_user=True;r.animation_data.action=act
 for frame in range(1,nfr+1):
  t=(frame-1)/(nfr-1);one=sin(pi*t)**2;two=sin(2*pi*t);trip=sin(4*pi*t);rock,crown,tail,roll,hop,cy,blink=0,0,0,0,0,0,0
  if name=='Idle':rock=1.15*two;crown=.68*two;tail=-.75*two;blink=max(0,1-abs(t-.64)/.065)
  elif name=='Walk':rock=4.6*two;roll=2.0*two;crown=1.6*two;tail=-3.6*two;cy=-.010*one
  elif name=='Run':rock=6.4*trip;roll=2.2*two;tail=-5.2*trip;crown=2.4*trip;hop=.010*one;cy=-.016*one
  elif name=='Jump':rock=8.*two;crown=-2.6*one;tail=-4.8*two;hop=.086*one
  elif name=='Attack':crown=2.9*one;rock=-3.6*one;tail=4.9*one;blink=.68*one
  else:rock=8.4*two*(1-t);roll=-5.4*one;tail=-7*two;crown=-3.2*two;blink=.91*one
  for bn,x,z in [('Target.Rock',rock,roll),('Shell.Crown',crown,0),('Abdomen.Tip',tail,0)]:
   p=r.pose.bones[bn];p.rotation_mode='XYZ';p.rotation_euler=(radians(x),0,radians(z));p.keyframe_insert('rotation_euler',frame=frame,group=bn)
  ctrl=r.pose.bones['Target.Rock'];ctrl.location=(0,0,-cy);bpy.context.view_layer.update();lowest=points(shell)[:,2].min();ctrl.location.y=hop-float(lowest);ctrl.keyframe_insert('location',frame=frame,group='Target.Rock')
  for sd in 'LR':
   pn='blink_'+sd;r[pn]=min(1,blink);r.keyframe_insert('["'+pn+'"]',frame=frame,group='Lids')
rigreset(r);s.frame_set(0)
def camera():
 cam=bpy.data.objects.new('Inspection.Camera',bpy.data.cameras.new('Ortho plates'));studio.objects.link(cam);s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.83;off=V((.94,-.48,.18));cam.location=V((0,-.06,.34))+off*2;cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler()
 def light(n,loc,en,size):
  d=bpy.data.lights.new(n,'AREA');d.energy=en;d.shape='DISK';d.size=size;ob=bpy.data.objects.new(n,d);studio.objects.link(ob);ob.location=lo=V(loc);ob.rotation_euler=(V((0,-.04,.32))-lo).to_track_quat('-Z','Y').to_euler()
 light('Key',(.94,-1.35,1.64),38,1.4);light('Fill',(-1,-.45,.68),20,1.3);light('Rim',(.20,1.25,1.35),24,1.1)
camera();s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.world=bpy.data.worlds.new('Soft ambient');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.78,.86,.91,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.65
s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.view_settings.view_transform='Standard';s.render.resolution_percentage=100;s.render.resolution_x=s.render.resolution_y=600
# Source-only documentation images, packed without introducing reference nodes in the runtime scene.
for fn in ['art.png','home.png','pro-1-source.jpg']:
 img=bpy.data.images.load(str(D/'references'/fn));img.name='REFERENCE • '+fn;img.pack();img.use_fake_user=True
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.overlay.show_overlays=False;sp.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion();sp.region_3d.view_location=(0,-.02,.34);sp.region_3d.view_distance=1.28;sp.shading.color_type='MATERIAL'
s.frame_start=1;s.frame_end=48;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'model.blend'),compress=True)
