"""glTF has no per-vertex emissive color channel. Rasterize our own POINT colors by
triangle to an embedded emissive texture, so GLB does not replace red tips with white light."""
import numpy as np,bpy,math,json
from PIL import Image
def emissive_atlas(ob,root):
 me=ob.data;att=me.color_attributes.get('焰彩');assert att and att.domain=='POINT'
 co=np.array([list(a.color)[:3] for a in att.data]);f=[tuple(pp.vertices) for pp in me.polygons];assert all(len(a)==3 for a in f)
 W=1024;n=math.ceil(math.sqrt(len(f)));side=W//n;pad=2;lim=side-2*pad-1
 uv=me.uv_layers.active or me.uv_layers.new(name='原绘 UV')
 atlas=np.zeros((W,W,3),np.uint8);xx,yy=np.meshgrid(np.arange(side),np.arange(side));a=np.maximum(0,(xx-pad)/lim);b=np.maximum(0,(yy-pad)/lim);den=np.maximum(1,a+b);a/=den;b/=den;weights=np.stack((1-a-b,a,b),axis=-1)
 for i,(pp,ids0) in enumerate(zip(me.polygons,f)):
  x=(i%n)*side;y=(i//n)*side;rgb=weights@co[list(ids0)]
  pix=np.where(rgb<.0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055);atlas[y:y+side,x:x+side]=np.clip(np.rint(pix*255),0,255).astype('B')
  pts=[(x+pad+.5,y+pad+.5),(x+pad+lim+.5,y+pad+.5),(x+pad+.5,y+pad+lim+.5)]
  for lp,pt in zip(pp.loop_indices,pts):uv.data[lp].uv=(pt[0]/W,pt[1]/W)
 path=root/'textures'/'尾焰原绘自发光.png';Image.fromarray(np.flipud(atlas)).save(path,optimize=True)
 im=bpy.data.images.load(str(path));im.pack();ma=ob.data.materials[0].copy();ob.data.materials[0]=ma;nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF');tex=nt.nodes.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Linear';tex.extension='EXTEND';tc=nt.nodes.new('ShaderNodeUVMap');tc.uv_map=uv.name;nt.links.new(tc.outputs['UV'],tex.inputs['Vector']);nt.links.new(tex.outputs['Color'],bs.inputs['Emission Color'])
 return {'triangles':len(f),'atlas':[W,W],'tile_px':side,'margins_px':pad,'source':'original point colors, barycentric RGB in linear space','GLB_file':path.name}
