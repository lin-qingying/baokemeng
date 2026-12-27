import bpy
"""Geometry Nodes live post-Subdivision 4-influence pruning, shared by editor & runtime bake.
Float anonymous attributes capture normalized weights on the ORIGINAL evaluated field before any named layer is replaced."""
def add_limit4(obj):
 names=[g.name for g in obj.vertex_groups];N=len(names)
 tree=bpy.data.node_groups.new('Skin · normalized four strongest weights','GeometryNodeTree')
 for io in ['INPUT','OUTPUT']:tree.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
 nd=tree.nodes;ln=tree.links.new;inp=nd.new('NodeGroupInput');out=nd.new('NodeGroupOutput');inp.location=(-700,260)
 def put(dst,src):
  if isinstance(src,(float,int)):dst.default_value=src
  else:ln(src,dst)
 def fn(op,a,b,x,y):
  t=nd.new('ShaderNodeMath');t.operation=op;t.location=(x,y);t.hide=True;put(t.inputs[0],a);put(t.inputs[1],b);return t.outputs[0]
 W=[];score=[]
 for i,n in enumerate(names):
  v=nd.new('GeometryNodeInputNamedAttribute');v.data_type='FLOAT';v.inputs['Name'].default_value=n;v.label=n;v.location=(-680,-70*i);v.hide=True;W.append(v.outputs['Attribute']);score.append(fn('ADD',W[-1],(N-i)*.000001,-490,-70*i))
 # Descending insertion network, retaining four largest at each stage ( O(N*k) rather than sorting N² pairs ).
 top=[-1.]*4
 for i,e in enumerate(score):
  q=e
  for j in range(4):
   newtop=fn('MAXIMUM',top[j],q,-220+i*110,260-j*110);q=fn('MINIMUM',top[j],q,-220+i*110,216-j*110);top[j]=newtop
 x=50+N*110;keep=[]
 for i,w in enumerate(W):
  drop=fn('LESS_THAN',score[i],top[3],x,-i*80)
  mask=fn('SUBTRACT',1.,drop,x+100,-i*80);keep.append(fn('MULTIPLY',w,mask,x+200,-i*80))
 total=0
 for i,w in enumerate(keep):total=fn('ADD',w,total,x+320+i*45,240+i*25)
 x+=400+N*45;cap=nd.new('GeometryNodeCaptureAttribute');cap.domain='POINT';cap.location=(x+200,180);ln(inp.outputs['Geometry'],cap.inputs['Geometry'])
 for i,n in enumerate(names):
  cap.capture_items.new('FLOAT',n);ln(fn('DIVIDE',keep[i],total,x,-i*75),cap.inputs[n])
 geom=cap.outputs['Geometry']
 for i,n in enumerate(names):
  sn=nd.new('GeometryNodeStoreNamedAttribute');sn.domain='POINT';sn.data_type='FLOAT';sn.inputs['Name'].default_value=n;sn.label=n;sn.location=(x+430+i*155,200);sn.hide=True
  ln(geom,sn.inputs['Geometry']);ln(cap.outputs[n],sn.inputs['Value']);geom=sn.outputs['Geometry']
 out.location=(x+500+N*155,200);ln(geom,out.inputs['Geometry']);m=obj.modifiers.new('Game skin · four strongest after subdivision','NODES');m.node_group=tree
