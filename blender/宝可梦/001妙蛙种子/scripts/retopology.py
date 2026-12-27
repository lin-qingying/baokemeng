"""Internal post-construction retopology stage (exec from build.py).
Only reconstructs the surface authored by build.py, never uses a game mesh or texture.
V7's authoring surface had some self-crossing at the merged head/shoulder. A watertight
surface reconstruction, adaptive simplification and quad pairing remove the crossings.
The original hand-painted material is transferred to a new atlas by colour-only baking.
"""
from mathutils.geometry import barycentric_transform
from collections import Counter
original=body
dg=bpy.context.evaluated_depsgraph_get();origmesh=bpy.data.meshes.new_from_object(original.evaluated_get(dg),depsgraph=dg);origmesh.calc_loop_triangles()
r=bpy.data.objects.new('Body | final retopology',origmesh.copy());groups[0].objects.link(r)
def activate(ob):
 bpy.ops.object.select_all(action='DESELECT');ob.hide_set(False);ob.select_set(True);bpy.context.view_layer.objects.active=ob
def islands_clean():
 bm=bmesh.new();bm.from_mesh(r.data);seen=set();sets=[]
 for v in bm.verts:
  if v in seen:continue
  st=[v];seen.add(v);ss=[]
  while st:
   v=st.pop();ss.append(v)
   for e in v.link_edges:
    w=e.other_vert(v)
    if w not in seen:seen.add(w);st.append(w)
  sets.append(ss)
 keep=max(sets,key=len);bmesh.ops.delete(bm,geom=[v for a in sets if a is not keep for v in a],context='VERTS')
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(r.data);bm.free()
activate(r)
for size in (.0028,.004):
 r.data.remesh_voxel_size=size;r.data.use_remesh_preserve_volume=True;bpy.ops.object.voxel_remesh();islands_clean()
m=r.modifiers.new('Adaptive shape simplification','DECIMATE');m.ratio=.038;m.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=m.name)
bm=bmesh.new();bm.from_mesh(r.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.join_triangles(bm,faces=list(bm.faces),angle_face_threshold=pi,angle_shape_threshold=pi)
# Local topology cleanup at skull cap and underside only; preserve the authored lips, eyes and foot shape.
roi=[v for v in bm.verts if (abs(v.co.x)<.139 and v.co.z>.535 and v.co.y<-.10) or (abs(v.co.x)<.26 and .04<v.co.z<.18 and v.co.y>.055)]
for i in range(9):bmesh.ops.smooth_vert(bm,verts=roi,factor=.39,use_axis_x=True,use_axis_y=True,use_axis_z=True)
stat={'method':'two watertight voxel reconstruction passes, adaptive decimation, non-destructive smoothing of quad-paired edited cage','vertices':len(bm.verts),'faces':len(bm.faces),'quads':sum(len(f.verts)==4 for f in bm.faces),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)}
assert stat['nonmanifold_edges']==0 and stat['quads']/stat['faces']>.73,stat
bm.to_mesh(r.data);bm.free()
r.data.update();verts=[v.co.copy() for v in origmesh.vertices];tris=[tuple(t.vertices) for t in origmesh.loop_triangles];tree=BVHTree.FromPolygons(verts,tris,all_triangles=True)
# Transfer authored deformation weights from nearest point on our own continuous source.
weights=[]
for v in r.data.vertices:
 loc,n,ind,d=tree.find_nearest(v.co);t=origmesh.loop_triangles[ind];a,b,c=[verts[i] for i in t.vertices];q=barycentric_transform(loc,a,b,c,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)));w={}
 for k,vi in enumerate(t.vertices):
  for g in origmesh.vertices[vi].groups:w[g.group]=w.get(g.group,0)+max(0,q[k])*g.weight
 ww=[(k,a) for k,a in sorted(w.items(),key=lambda x:-x[1])[:4] if a>1e-5];total=sum(a for k,a in ww);weights.append({k:a/total for k,a in ww})
# A Catmull–Clark subdivision vertex may combine the union of nearby cage weights.
# Prune only the least contributing groups from overlapping 1-ring face neighbourhoods,
# ensuring the EDITABLE low cage + Subsurf produces an actual <=4-weight runtime surface.
neighbors=[{v.index} for v in r.data.vertices]
for f in r.data.polygons:
 for v in f.vertices:neighbors[v].update(f.vertices)
removed=0
for repeat in range(30):
 changed=False
 for hood in neighbors:
  keys=set().union(*(weights[k].keys() for k in hood))
  while len(keys)>4:
   valid=[g for g in keys if all(len(weights[k])>1 for k in hood if g in weights[k])]
   if not valid:raise RuntimeError(('incompatible influence neighbourhood',hood,keys))
   g=min(valid,key=lambda g:sum(weights[k].get(g,0.) for k in hood))
   for k in hood:
    if g not in weights[k]:continue
    a=weights[k].pop(g);total=sum(weights[k].values());weights[k]={n:v/total for n,v in weights[k].items()};removed+=1
   keys=set().union(*(weights[k].keys() for k in hood));changed=True
 if not changed:break
assert max(len(set().union(*(weights[k].keys() for k in hood))) for hood in neighbors)<=4
for g in list(r.vertex_groups):r.vertex_groups.remove(g)
used=sorted(set().union(*(w.keys() for w in weights)));vg={i:r.vertex_groups.new(name=original.vertex_groups[i].name) for i in used}
for i,w in enumerate(weights):
 for n,a in w.items():vg[n].add([i],a,'REPLACE')
stat['pruned_small_local_weights']=removed
# Bake only author-created face/body/inner-mouth colour layers into a new editable image atlas,
# avoiding saw-tooth lip borders that arose from assigning material IDs per retopology face.
activate(r)
while len(r.data.uv_layers):r.data.uv_layers.remove(r.data.uv_layers[0])
r.data.uv_layers.new(name='Retopology skin UV');bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=radians(72),island_margin=.012);bpy.ops.object.mode_set(mode='OBJECT')
r.data.materials.clear();mat=bpy.data.materials.new('Skin | retopology baked author colors');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.78;bs.inputs['Specular IOR Level'].default_value=.20
im=bpy.data.images.new('Body skin atlas',2048,2048,alpha=False);im.generated_color=(.19,.52,.45,1);tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im;mat.node_tree.nodes.active=tex;tex.select=True;r.data.materials.append(mat)
for f in r.data.polygons:f.material_index=0;f.use_smooth=True
# Subdivision is retained on the actual low-resolution cage.
r.parent=rig;mod=r.modifiers.new('Editable quad surface','SUBSURF');mod.levels=1;mod.render_levels=1;mod=r.modifiers.new('Creature skin','ARMATURE');mod.object=rig
original.hide_render=False;original.hide_set(False);original.select_set(True);r.select_set(True);bpy.context.view_layer.objects.active=r
old_samples=sc.cycles.samples;sc.cycles.samples=4
sc.render.bake.use_selected_to_active=True;sc.render.bake.cage_extrusion=.013;sc.render.bake.max_ray_distance=.030;sc.render.bake.margin=10;sc.render.bake.use_clear=False
bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'},use_selected_to_active=True,cage_extrusion=.013,max_ray_distance=.030,margin=10,use_clear=False)
sc.cycles.samples=old_samples;im.filepath_raw=str(D/'textures'/'body_skin_atlas.png');im.file_format='PNG';im.save();im.pack();mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
bpy.data.objects.remove(original,do_unlink=True);bpy.data.meshes.remove(origmesh,do_unlink=True)
r.name='Body | watertight head neck and limbs';body=head=r;parts=[o for gr in groups for o in gr.objects if o.type=='MESH'];bpy.context.view_layer.update()
# Reseat the eye skin patches onto the final smoothed skull while retaining independent blink morphs.
eo=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();tree=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);eo.to_mesh_clear()
for ob in [o for o in parts if o.name.startswith('Eye.')]:
 sk=ob.data.shape_keys
 for j in range(len(ob.data.vertices)):
  for i,k in enumerate(sk.key_blocks):
   co=k.data[j].co.copy();loc,no,idx,dist=tree.find_nearest(co)
   pad=(.0012 if j<165 else -.0030) if i==0 else (-.0015 if j<165 else .00165)
   k.data[j].co=loc+no*pad
 ob.data.update()
# Level the four actual weight-bearing contacts after watertight reconstruction, keep exact metres.
for iteration in range(3):
 bpy.context.view_layer.update();pads=sole_centres()
 for ob in [body]+[o for o in parts if o.name.startswith('Claw.')]:
  ids={g.index:g.name.removeprefix('End.') for g in ob.vertex_groups if g.name.startswith('End.')}
  for v in ob.data.vertices:
   dz=sum(g.weight*pads[ids[g.group]].z for g in v.groups if g.group in ids)
   # Only contact neighbourhood, no distortion of the rest of the leg.
   v.co.z-=dz*(1-smooth(.025,.085,v.co.z))
  ob.data.update()
bpy.context.view_layer.update();low,high=bounds(parts);center=sum(sole_centres().values(),V((0,0,0)))/4;scale=.7/(high.z-low.z)
M3=Matrix.Diagonal((scale,scale,scale,1))@Matrix.Translation((-center.x,-center.y,-low.z));ad.transform(M3)
for ob in parts:ob.data.transform(M3,shape_keys=True)
activate(rig);bpy.ops.object.mode_set(mode='EDIT')
root=ad.edit_bones['Root'];h0=root.head.copy();root.head=V((0,0,0));root.tail-=h0
for key in arms:ad.edit_bones['Target.'+key].roll=ad.edit_bones['End.'+key].roll
bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
# Reweight from the continuous spatial field, not from formerly intersecting authoring sheets.
import sys
sys.path.insert(0,str(D/'scripts'))
from skin_field_v2_base import spatial_skin
stat.update(spatial_skin(body,rig))
bpy.context.view_layer.update()
# The final neutral foot centre is measured on the reweighted sole surface.
low,high=bounds(parts);center=sum(sole_centres().values(),V((0,0,0)))/4;scale=.7/(high.z-low.z)
M4=Matrix.Diagonal((scale,scale,scale,1))@Matrix.Translation((-center.x,-center.y,-low.z));ad.transform(M4)
for ob in parts:ob.data.transform(M4,shape_keys=True)
activate(rig);bpy.ops.object.mode_set(mode='EDIT')
root=ad.edit_bones['Root'];h0=root.head.copy();root.head=V((0,0,0));root.tail-=h0
for key in arms:ad.edit_bones['Target.'+key].roll=ad.edit_bones['End.'+key].roll
bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
(D/'reports'/'retopology.json').write_text(json.dumps(stat,ensure_ascii=False,indent=2))
