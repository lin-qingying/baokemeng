# Editor-only 3D manipulation shapes. Dedicated collection is never selected for glTF.
widgets=coll('Widgets · editor only',sc.collection);widgets.hide_render=True
def widget(n,points,edges):
 me=bpy.data.meshes.new('widget.'+n);me.from_pydata(points,edges,[]);me.update();o=bpy.data.objects.new('Widget.'+n,me);widgets.objects.link(o);o.hide_render=True;o.hide_set(True);return o
pts=[(cos(i*pi/16),sin(i*pi/16),0) for i in range(32)];rim=widget('Control',pts,[(i,(i+1)%32) for i in range(32)])
dmd=widget('Pole',[(1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,1,0),(0,-1,0)],[(a,b) for a in range(6) for b in range(a+1,6) if a//2!=b//2])
master=widget('Ground',[(cos(i*pi/24),0,sin(i*pi/24)) for i in range(48)],[(i,(i+1)%48)for i in range(48)])
for pb in rig.pose.bones:
 if pb.name.startswith(('IK.','Pole.')) or pb.name=='Root':
  pb.custom_shape=master if pb.name=='Root' else (dmd if pb.name.startswith('Pole.') else rim);pb.use_custom_shape_bone_size=False
  k=.18 if pb.name=='Root' else (.033 if pb.name.startswith('Pole.') else .083);pb.custom_shape_scale_xyz=(k,k,k)
for eb in rig.data.bones:eb.bbone_x=eb.bbone_z=.013
