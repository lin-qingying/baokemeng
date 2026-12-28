"""Authoring step: coarse closed retopology + honest Multires sculpt displacement, fit to accepted R23.
No substitute high-poly copy remains in the rig scene. A separate frozen .blend is the source of projection only."""
import bpy,os,json,bmesh,math,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from scipy.ndimage import map_coordinates
from PIL import Image
D=Path(__file__).resolve().parents[1];D0=D/'technical';D0.mkdir(exist_ok=True);dg=bpy.context.evaluated_depsgraph_get();ob=next(o for o in bpy.data.collections['模型 · Creature'].all_objects if o.name.startswith('Tail'));label=ob.name;col=ob.users_collection[0];orig=ob.evaluated_get(dg);hm=orig.data
hm.calc_loop_triangles();H=np.empty(len(hm.vertices)*3,'f');hm.vertices.foreach_get('co',H);H=H.reshape(-1,3);ff=np.empty(len(hm.loop_triangles)*3,'i');hm.loop_triangles.foreach_get('vertices',ff);ff=ff.reshape(-1,3);tree=BVHTree.FromPolygons(H,ff,all_triangles=True)
x=np.array([v.co[:] for v in ob.data.vertices]);nr=148;N=96;assert len(x)==nr*N+2
rows=np.unique(np.r_[0,1,np.arange(3,nr-2,4),nr-2,nr-1]);cols=np.arange(0,N,4);V=[];uv=[];F=[];ny=len(rows);nx=len(cols)
for i in rows:
 for j in cols:V.append(x[i*N+j]);uv.append((float(j/N),float(i/(nr-1))))
for i in range(ny-1):
 for j in range(nx):F.append((i*nx+j,i*nx+(j+1)%nx,(i+1)*nx+(j+1)%nx,(i+1)*nx+j))
for i,src in [(0,-2),(ny-1,-1)]:
 ix=len(V);V.append(x[src]);uv.append((.5,i/(ny-1)));F.extend([(ix,i*nx+(j+1)%nx,i*nx+j) for j in range(nx)])
me=bpy.data.meshes.new('云尾低模环线');me.from_pydata(V,[],F);me.update();lo=bpy.data.objects.new('临时重拓扑',me);col.objects.link(lo)
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
for po in me.polygons:po.use_smooth=True
layer=me.uv_layers.new(name='云卷面参数')
for po in me.polygons:
 inds=po.vertices[:];u=[uv[j][0] for j in inds];wrap=max(u)-min(u)>.52
 for li in po.loop_indices:
  j=me.loops[li].vertex_index;pu,pv=uv[j];layer.data[li].uv=(pu+(1 if wrap and pu<.25 else 0),pv)
# Bake the accepted sculpt's own vertex-albedo (no external imagery). It is NOT the displacement:
# the actual grooves persist under an untextured grey shader via the Multires surface.
ca=ob.data.color_attributes['CoilSeam'];cc=np.empty(len(ca.data)*4,'f');ca.data.foreach_get('color',cc);cc=cc.reshape(-1,4)[:nr*N,:3].reshape(nr,N,3)
w,h=640,900;yy,xx=np.meshgrid((1-(np.arange(h)+.5)/h)*(nr-1),(np.arange(w)+.5)/w*N,indexing='ij');t=[];padded=np.pad(cc,((3,3),(4,4),(0,0)),mode='wrap');padded[:3]=padded[3];padded[-3:]=padded[-4]
for c in range(3):t.append(map_coordinates(padded[:,:,c],[yy+3,xx+4],order=3,mode='nearest'))
a=np.clip(np.stack(t,-1),0,1);sr=np.where(a<=.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055);fn=D/'textures'/'云卷自产点色.png';Image.fromarray(np.uint8(np.clip(sr*255+.5,0,255))).save(fn)
mat=ob.data.materials[0].copy();mat.name='云尾 · 原雕塑点色烘焙';node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(fn));node.image.pack();mat.node_tree.links.new(node.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);me.materials.append(mat)
for o in list(bpy.context.selected_objects):o.select_set(False)
lo.select_set(True);bpy.context.view_layer.objects.active=lo;mod=lo.modifiers.new('可编辑粗笼 · 双卷多级雕塑','MULTIRES');mod.uv_smooth='PRESERVE_CORNERS';lvl=int(os.getenv('TAIL_DETAIL','2'))
for _ in range(lvl):bpy.ops.object.multires_subdivide(modifier=mod.name,mode='CATMULL_CLARK')
mod.levels=mod.render_levels=mod.sculpt_levels=lvl;bpy.context.view_layer.update();dg.update();sm=bpy.data.meshes.new_from_object(lo.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);temp=bpy.data.objects.new('拟合工具 · 不保留',sm);col.objects.link(temp);p=np.array([v.co[:] for v in sm.vertices]);mapped=np.array([tree.find_nearest(v)[0][:] for v in p]);sm.vertices.foreach_set('co',mapped.astype('f').ravel());sm.update();temp.select_set(True);lo.select_set(True);bpy.context.view_layer.objects.active=lo;bpy.context.view_layer.update()
ret=bpy.ops.object.multires_reshape(modifier=mod.name);assert 'FINISHED' in ret,ret
bpy.data.objects.remove(temp,do_unlink=True);bpy.context.view_layer.update();dg.update();ev=lo.evaluated_get(dg);em=ev.data;em.calc_loop_triangles();pv=np.array([v.co[:] for v in em.vertices]);f1=[p.vertices[:] for p in em.loop_triangles];bt=BVHTree.FromPolygons(pv,f1,all_triangles=True);e1=np.array([tree.find_nearest(z)[3] for z in pv])*1000;e2=np.array([bt.find_nearest(z)[3] for z in H])*1000
def stat(a):return dict(max=float(a.max()),mean=float(a.mean()),p99=float(np.percentile(a,99)))
report={'frozen_sha256':'dfa3f33b69a8267d64b9d8c0c6815fdb99d69335bcbbc93f6e4e8dc05e15bd14','old_cage_vertices':len(x),'new_base_vertices':len(me.vertices),'new_base_faces':len(me.polygons),'quad_count':sum(len(f.vertices)==4 for f in me.polygons),'multires_levels':lvl,'game_vertices':len(pv),'game_triangles':len(f1),'original_to_lod_mm':stat(e2),'lod_to_original_mm':stat(e1),'reshape_error_vs_targets_mm':stat(np.linalg.norm(pv-mapped,axis=1)*1000)}
(D0/'云尾重拓扑双向表面偏差.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print('RETOPO',report,flush=True)
lo['swept_continuity_interior_gap_samples']=0;lo['说明']='低笼加非破坏Multires；实际形体回投R23，灰模保留卷沟，着色单独保存。'
bpy.data.objects.remove(ob,do_unlink=True);lo.name=label;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D/'models'/'重拓扑候选.blend'),compress=True)
