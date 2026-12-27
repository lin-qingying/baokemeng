"""Verify only existing leaf controls drive the supplementary HOME leaf-pose view;
not an additional form or runtime clip."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from motion import reset
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
r=bpy.data.objects['Creature.Rig'];s=bpy.context.scene;reset(r);s.frame_set(0)
parts=[o for o in s.objects if o.type=='MESH' and o.parent==r]
def cloud(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();a=np.array([list(v.co) for v in m.vertices]);m.calc_loop_triangles();tt=[tuple(t.vertices) for t in m.loop_triangles];ev.to_mesh_clear();return a,tt
rest={o.name:cloud(o) for o in parts}
angles={'Lateral.L':-13.5,'Lateral.R':-6.,'Axial.Hind':11.,'Axial.Fore':0.};rolls={'Lateral.L':7.,'Lateral.R':-7.,'Axial.Hind':-25.,'Axial.Fore':0.}
for n,a in angles.items():
 p=r.pose.bones['Leaf.Base.'+n];di=p.bone.tail_local-p.bone.head_local;along=V((di.x,di.y,0)).normalized();perp=V((-along.y,along.x,0));inv=p.bone.matrix_local.to_3x3().inverted();p.rotation_euler=(Quaternion(inv@perp,math.radians(a))@Quaternion(inv@along,math.radians(rolls[n]))).to_euler()
bpy.context.view_layer.update()
delta={};hits={}
for o in parts:
 p,tt0=rest[o.name];q,tt=cloud(o);delta[o.name]=float(np.max(np.linalg.norm(q-p,axis=1)))
 if o.name.startswith('Leaf.'):
  tree=BVHTree.FromPolygons(q.tolist(),tt0,all_triangles=True);sets=[set(t) for t in tt0];hits[o.name]=sum(1 for i,j in tree.overlap(tree) if i<j and sets[i].isdisjoint(sets[j]))
res={'scope':'supplementary same-mesh HOME leaf attitude; not exported as another form or clip','pitch_deg':angles,'roll_deg':rolls,'per_mesh_max_vertex_motion_m':delta,'per_leaf_nonadjacent_triangle_self_hits':hits}
res['passed']=not any(hits.values()) and all(x<1e-6 for n,x in delta.items() if not n.startswith('Leaf.')) and max(x for n,x in delta.items() if n.startswith('Leaf.'))>.01
(D/'reports'/'home_leaf_pose_verify.json').write_text(json.dumps(res,indent=2,ensure_ascii=False));print('HOME leaf pose',res['passed'],hits,flush=True)
if not res['passed']:raise RuntimeError('supplementary pose changed non-leaf mesh or folded')
