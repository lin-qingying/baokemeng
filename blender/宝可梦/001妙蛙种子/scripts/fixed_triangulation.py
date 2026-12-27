"""Non-destructive fixed face-diagonal topology, evaluated after Subsurf and before skinning.
The assignment is derived across every actual pose by fixed_topology_solver.py. Source cage
remains quads; the same evaluated triangles are applied to the independent runtime export.
"""
import bpy,json
from pathlib import Path
def create_fixed_modifier(body,solution):
 assert solution['satisfiable']
 dg=bpy.context.evaluated_depsgraph_get();eo=body.evaluated_get(dg);m=eo.to_mesh()
 quads=[tuple(p.vertices) for p in m.polygons];assert len(quads)==solution['evaluated_quad_count'] and all(len(q)==4 for q in quads)
 ao=set(solution['alternate_faces']);expected=set()
 for i,(a,b,c,d) in enumerate(quads):
  t=((a,b,d),(b,c,d)) if i in ao else ((a,b,c),(a,c,d))
  expected.update(tuple(sorted(x)) for x in t)
 eo.to_mesh_clear()
 ng=bpy.data.node_groups.new('Watertight static diagonals | all pose constraint solution','GeometryNodeTree')
 ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 nodes,links=ng.nodes,ng.links
 nn=nodes.new('NodeGroupInput');nn.location=(-750,0)
 oo=nodes.new('NodeGroupOutput');oo.location=(450,0)
 fixed=nodes.new('GeometryNodeTriangulate');fixed.quad_method='FIXED';fixed.ngon_method='BEAUTY';fixed.location=(210,0)
 fixed.label='Default invariant q0-q2'
 if ao:
  ix=nodes.new('GeometryNodeInputIndex');ix.location=(-720,-160);sel=None
  alt=nodes.new('GeometryNodeTriangulate');alt.quad_method='FIXED_ALTERNATE';alt.ngon_method='BEAUTY';alt.location=(-20,0);alt.label='Only constrained alternate q1-q3'
  for j,num in enumerate(sorted(ao)):
   cmp=nodes.new('FunctionNodeCompare');cmp.data_type='INT';cmp.operation='EQUAL';cmp.location=(-490,-140-140*j)
   cmp.inputs[3].default_value=num;links.new(ix.outputs['Index'],cmp.inputs[2]);cmp.label='Rest quad '+str(num)
   if sel is None:sel=cmp.outputs['Result']
   else:
    b=nodes.new('FunctionNodeBooleanMath');b.operation='OR';b.location=(-260,-140-140*j);links.new(sel,b.inputs[0]);links.new(cmp.outputs['Result'],b.inputs[1]);sel=b.outputs[0]
  links.new(nn.outputs['Geometry'],alt.inputs['Mesh']);links.new(sel,alt.inputs['Selection']);links.new(alt.outputs['Mesh'],fixed.inputs['Mesh'])
 else:links.new(nn.outputs['Geometry'],fixed.inputs['Mesh'])
 links.new(fixed.outputs['Mesh'],oo.inputs['Geometry'])
 mod=body.modifiers.new('Invariant safe diagonals before rig','NODES');mod.node_group=ng
 bpy.context.view_layer.objects.active=body;bpy.ops.object.modifier_move_up(modifier=mod.name)
 assert [x.type for x in body.modifiers]==['SUBSURF','NODES','ARMATURE']
 bpy.context.view_layer.update()
 eo=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=eo.to_mesh();m.calc_loop_triangles();actual={tuple(sorted(t.vertices)) for t in m.loop_triangles}
 check={'expected_triangles':len(expected),'actual_triangles':len(actual),'exact_invariant_triangle_sets':actual==expected,'alternate_faces':sorted(ao),'modifier_order':[x.type for x in body.modifiers]}
 assert actual==expected,('GN triangulation differs from solver',len(expected-actual),len(actual-expected),list(expected-actual)[:4],list(actual-expected)[:4])
 eo.to_mesh_clear();return check
