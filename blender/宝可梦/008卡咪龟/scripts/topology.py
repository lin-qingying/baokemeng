"""Editable/render-mesh audit. Main skin and flame solids are tested for separate-face self intersection."""
import sys,bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];rigreset(r);s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get();out={}
for o in bpy.context.scene.objects:
 if o.parent!=r or o.type!='MESH':continue
 tag=o.name.startswith(('Head ·','Shell ·','Tail ·','Flipper.','Foot.','Neck ·','Ear.Pinna.','Fang.','Claw.'))
 bm=bmesh.new();bm.from_mesh(o.data);boundary=sum(e.is_boundary for e in bm.edges);zero=len([f for f in bm.faces if f.calc_area()<1e-13]);invalid=sum(len(e.link_faces)>2 or len(e.link_faces)==0 for e in bm.edges);volume=bm.calc_volume(signed=True) if boundary==0 else None;bm.free()
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();tri=[tuple(t.vertices) for t in me.loop_triangles];x=[v.co.copy() for v in me.vertices];over=[]
 if tag:
  bv=BVHTree.FromPolygons(x,tri,all_triangles=True);over=[(i,j) for i,j in bv.overlap(bv) if i<j and not set(tri[i]).intersection(tri[j])]
 row={'edit_boundary_edges':boundary,'signed_closed_cage_volume_m3':volume,'multi_or_zero_faces_per_edge':invalid,'zero_area_cage_faces':zero,'evaluated_triangles':len(tri),'nonadjacent_self_intersections_checked':tag,'nonadjacent_self_intersections':len(over)}
 if over:row['examples']=[[(sum((x[k] for k in tri[i]),V((0,0,0)))/3).to_tuple(4) for i in pair] for pair in over[:12]]
 out[o.name]=row;ev.to_mesh_clear()
rpt={'meshes':out,'passed':all(x['multi_or_zero_faces_per_edge']==0 and x['zero_area_cage_faces']==0 and x['nonadjacent_self_intersections']==0 and (x['signed_closed_cage_volume_m3'] is None or x['signed_closed_cage_volume_m3']>0) and (not x['nonadjacent_self_intersections_checked'] or x['edit_boundary_edges']==0) for x in out.values())};(D/'reports'/'topology.json').write_text(json.dumps(rpt,indent=2,ensure_ascii=False));print('TOPO',rpt['passed'],[(n,x) for n,x in out.items() if x['nonadjacent_self_intersections'] or x['zero_area_cage_faces']]);assert rpt['passed']
