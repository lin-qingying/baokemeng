"""Edit-only visualization. Never parent a widget/reference to the runtime rig."""
from common import *
def install(r):
 s=bpy.context.scene;cc=bpy.data.collections.new('Widgets · hidden / edit handles');s.collection.children.link(cc);cc.hide_render=True
 def wire(n,pts,edges):
  me=bpy.data.meshes.new(n);me.from_pydata(pts,edges,[]);o=bpy.data.objects.new(n,me);cc.objects.link(o);o.hide_set(True);o.hide_render=True;return o
 def loop(n,N,axis='XY'):
  pts=[(cos(2*pi*i/N),sin(2*pi*i/N),0) if axis=='XY' else (cos(2*pi*i/N),0,sin(2*pi*i/N)) for i in range(N)]
  return wire(n,pts,[(i,(i+1)%N) for i in range(N)])
 circle=loop('Widget.IK.circlet',36,'XZ');master=loop('Widget.master.ring',52);pts=[(-1,0,0),(0,1,0),(1,0,0),(0,-1,0),(0,0,1),(0,0,-1)]
 pole=wire('Widget.pole.diamond',pts,[(0,1),(1,2),(2,3),(3,0)]+[(i,j) for i in range(4) for j in [4,5]])
 for p in r.pose.bones:
  if p.name=='Root':o,k=master,.26;p.color.palette='THEME04'
  elif p.name.startswith('IK.'):o,k=circle,.057 if 'Arm' in p.name else .085;p.color.palette='THEME03' if p.name.endswith('.L') else 'THEME01'
  elif p.name.startswith('Pole.'):o,k=pole,.032;p.color.palette='THEME09'
  else:continue
  p.custom_shape=o;p.use_custom_shape_bone_size=False;p.custom_shape_scale_xyz=(k,)*3
 refs=next(cc for cc in s.collection.children if cc.name.startswith('观察依据'))
 for ix,(n,label) in enumerate([('pro-front','Pokédex 3D Pro front / gameplay capture'),('pro-side','Pokédex 3D Pro side / gameplay capture'),('pro-back','Pokédex 3D Pro back / gameplay capture')]):
  p=D/'references'/(n+'.png')
  if not p.exists():continue
  im=bpy.data.images.load(str(p),check_existing=True);im.filepath='//references/'+p.name;o=bpy.data.objects.new('REF '+label,None);refs.objects.link(o);o.empty_display_type='IMAGE';o.data=im;o.empty_display_size=.7;o.rotation_euler=(pi/2,0,0);o.location=(.72*(ix-1),1.2,1.3);o.hide_render=True
