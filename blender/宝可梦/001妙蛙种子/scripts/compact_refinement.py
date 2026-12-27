"""One evidence-calibrated proportion correction: lower the overly high snout/shoulder
line, gently shorten sagittal span and broaden the stance at a fixed total height.
This is geometric cage shaping, not rendering or scaling an object in the viewport.
"""
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from math import exp,sqrt,pi,degrees,radians
import bpy,bmesh

def sm(a,b,x):
 t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3-2*t)
def gm(x,c,w):return exp(-((x-c)/w)**2)
def compact_head(p):
 x,y,z=p
 front=1-sm(-.205,-.110,y)
 # HOME-normalized actual lower mouth line and far foreleg exposure differed by ~15–20 px.
 # Lower only muzzle/cheek/chin, preserving the now-correct pointed ears and rounded forehead.
 z-=.019*gm(z,.290,.095)*front
 return Vector((x,y,z))
def compact_body_form(p,rig):
 x,y,z=compact_head(p);ax=abs(x+.004);side='L' if x>=-.004 else 'R'
 torso=sm(-.225,-.105,y)*(1-sm(.30,.43,y))
 z-=.008*gm(z,.25,.10)*torso
 # Outward shoulder/wrist swelling on the visible foreleg, inner groove left clear.
 if y<-.06 and z<.27 and z>.06:
  ep=rig.data.bones['End.Fore.'+side].head_local;up=rig.data.bones['Upper.Fore.'+side].head_local
  c=ep.lerp(up,sm(.05,.235,z));dx=x-c.x;dy=y-c.y;sgn=1 if side=='L' else -1
  d=sqrt((dx/.15)**2+(dy/.17)**2)
  x+=sgn*.011*gm(z,.169,.065)*sm(.010,.07,sgn*dx)*(1-sm(1.,1.55,d))
 return Vector((x,y,z))
def align_neutral_ik(rig):
 # The small sagittal correction is baked into armature rest coordinates.
 # Solve pole roll near the previous exact calibration rather than tolerating a rest-pose twist.
 arms={n.removeprefix('End.'):None for n in rig.data.bones.keys() if n.startswith('End.')}
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
 ad=rig.data;h0=ad.edit_bones['Root'].head.copy();ad.edit_bones['Root'].head=Vector();ad.edit_bones['Root'].tail-=h0
 for key in arms:
  a=ad.edit_bones['Upper.'+key].head.copy();b=ad.edit_bones['Lower.'+key].head.copy();c=ad.edit_bones['End.'+key].head.copy()
  v=(c-a).normalized();d=b-a-v*(b-a).dot(v);pole=ad.edit_bones['Pole.'+key];delta=b+d.normalized()*.22-pole.head;pole.head+=delta;pole.tail+=delta
  ad.edit_bones['Target.'+key].roll=ad.edit_bones['End.'+key].roll
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 # Only the four IK knees are solved; the geometry is preserved in the neutral FK rest.
 for key in arms:
  pb=rig.pose.bones['Lower.'+key];con=pb.constraints[0];j=pb.bone.head_local.copy();old=degrees(con.pole_angle)
  def cost(a):
   con.pole_angle=radians(max(-180.,min(180.,a)));bpy.context.view_layer.update();return (pb.head-j).length
  best=old
  for span,step in [(3.,.5),(.55,.08),(.09,.008),(.01,.001)]:
   n=int(span/step);best=min((cost(best+k*step),best+k*step) for k in range(-n,n+1))[1]
  con.pole_angle=radians(best);bpy.context.view_layer.update()
 return {k:(rig.pose.bones['Lower.'+k].head-rig.data.bones['Lower.'+k].head_local).length for k in arms}
def refine_compact(body,parts,rig):
 old=[v.co.copy() for v in body.data.vertices]
 for v in body.data.vertices:v.co=compact_body_form(v.co,rig)
 body.data.update()
 for o in parts:
  if o.name.startswith('Tooth.'):
   for v in o.data.vertices:v.co=compact_head(v.co)
   o.data.update()
 # Eliminate the one valence-2 sliver whose two adjacent quads triangulated over the
 # same diagonal (4 incident triangles). This actual defect is 1.2 mm in the rear inner skin.
 bm=bmesh.new();bm.from_mesh(body.data);bm.verts.ensure_lookup_table();v=bm.verts[2685];assert len(v.link_edges)==2 and len(v.link_faces)==2
 bmesh.ops.dissolve_verts(bm,verts=[v],use_face_split=False,use_boundary_tear=False);before=(len(old),len(body.data.polygons));after=(len(bm.verts),len(bm.faces));bm.to_mesh(body.data);bm.free();body.data.update()
 # Slight 2.5% compact sagittal, 2.5% wider stance. It is intentionally modest:
 # 3DS screenshot side ratio was already broadly similar, whereas HOME is visibly fuller.
 M=Matrix.Diagonal((1.025,.975,1.,1.));rig.data.transform(M)
 for o in parts:o.data.transform(M,shape_keys=True)
 # Re-seat eye geometry and all morph keys after the lower face sculpt.
 bpy.context.view_layer.update();eo=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh();tree=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);eo.to_mesh_clear()
 for o in parts:
  if not o.name.startswith('Eye.'):continue
  for j in range(len(o.data.vertices)):
   for i,key in enumerate(o.data.shape_keys.key_blocks):
    p=compact_head(key.data[j].co);loc,no,idx,dist=tree.find_nearest(p)
    pad=(.0012 if j<165 else -.0030) if i==0 else (-.0015 if j<165 else .00165);key.data[j].co=loc+no*pad
  o.data.update()
 ik=align_neutral_ik(rig)
 return {'body_cage_before':before,'body_cage_after':after,'removed_valence2_sliver':2685,'sagittal_scale_baked':.975,'width_scale_baked':1.025,'ik_neutral_knee_displacement_m':ik}

def dissolve_valence_two(body):
 """Eliminate pairwise adjacent two-edge sliver vertices from adaptive quad pairing.
 They are not meaningful deformation control vertices: two faces shared three
 vertices and their diagonal could produce four triangles on one evaluation edge.
 All removed vertices are tiny local valence-two boundaryless sliver junctions.
 """
 bm=bmesh.new();bm.from_mesh(body.data);bm.verts.ensure_lookup_table()
 ids=[v.index for v in bm.verts if len(v.link_edges)==2 and len(v.link_faces)==2]
 vv=[bm.verts[i] for i in ids];before=(len(bm.verts),len(bm.faces))
 bmesh.ops.dissolve_verts(bm,verts=vv,use_face_split=False,use_boundary_tear=False)
 after=(len(bm.verts),len(bm.faces));bad=sum(not e.is_manifold for e in bm.edges)
 assert bad==0,('sliver cleanup generated nonmanifold edges',bad)
 bm.to_mesh(body.data);bm.free();body.data.update()
 return {'base_before':before,'base_after':after,'valence_two_vertices_removed':len(ids),'cage_nonmanifold_edges':bad}
