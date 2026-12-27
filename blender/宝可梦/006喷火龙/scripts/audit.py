from pathlib import Path
import sys,bmesh,itertools
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
reset(); a=allpts(); lo=a.min(0);hi=a.max(0)
audit={'source_meshes':len(objs),'cage_vertices':0,'cage_quads':0,'cage_faces':0,'cage_ngons':0,'evaluated_triangles':0,'nonmanifold_edges':{},'zero_area_cage_faces':{},'material_count':len(set(m.name for o in objs for m in o.data.materials)),'bones':len(rig.data.bones),'deform_bones':len(defs),'controllers':len([n for n in rig.pose.bones.keys() if n.startswith('IK.')]),'mechanisms':len([n for n in rig.pose.bones.keys() if n.startswith('Target.')]),'pole_helpers':len([n for n in rig.pose.bones.keys() if n.startswith('Pole.')]),'subdivision_meshes':sum(any(m.type=='SUBSURF' for m in o.modifiers) for o in objs),'morph_keys':0,'expressions':'Iris gaze and weighted opening with independently driven Lid.L/R; hinged Jaw','bounds_m':[list(map(float,lo)),list(map(float,hi))],'dimensions_m':list(map(float,hi-lo)),'root_matrix':list(map(list,rig.matrix_world)),'unbound_vertices':0}
base={};indices={};groups={};reg={}
for o in objs:
 me=o.data;bm=bmesh.new();bm.from_mesh(me);bad=sum(not e.is_manifold for e in bm.edges);badf=sum(f.calc_area()<1e-12 for f in bm.faces);bm.free()
 if bad:audit['nonmanifold_edges'][o.name]=bad
 if badf:audit['zero_area_cage_faces'][o.name]=badf
 audit['cage_vertices']+=len(me.vertices);audit['cage_faces']+=len(me.polygons);audit['cage_quads']+=sum(len(f.vertices)==4 for f in me.polygons);audit['cage_ngons']+=sum(len(f.vertices)>4 for f in me.polygons)
 audit['unbound_vertices']+=sum(not any(g.weight>0 and o.vertex_groups[g.group].name in defs for g in v.groups) for v in me.vertices)
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.data;mesh.calc_loop_triangles();idx=np.array([list(t.vertices) for t in mesh.loop_triangles],dtype=int);base[o.name]=points(o);indices[o.name]=idx;audit['evaluated_triangles']+=len(idx)
def surface_mask(n,typ):
 v=base[n];idx=indices[n];p=v[idx].mean(1);x,y,z=p.T
 if typ=='trunk':return (abs(x)<.272)&(z>.225)&(z<1.39)&(y<.45) # exclude intentional limb / wing integration
 if typ=='head':return (z>1.39)&(y<.30)
 if typ=='headneck':return (z>1.14)&(y<.30)
 if typ=='fleg':return (abs(x)>.31)&(z<.35)&(y<.30)
 if typ=='whole':return np.ones(len(idx),dtype=bool)
 if typ=='distalwing':return abs(x)>.31
 if typ=='wingbase':return (abs(x)>.22)&(abs(x)<.31)
 if typ=='tail':return (y>.66)&(z<1.30)
 if typ=='arm':return (abs(x)>.355)&(z>.68)&(z<1.0)&(y<.25)
checks={'wing.distal_vs_trunk':([('Patagium.L','distalwing'),('Patagium.R','distalwing')],[('Skin.Continuous','trunk')]),'wing.root_free_vs_trunk':([('Patagium.L','wingbase'),('Patagium.R','wingbase')],[('Skin.Continuous','trunk')]),'wing.wings_each_other':([('Patagium.L','whole')],[('Patagium.R','whole')]),'hands_vs_trunk':([(o.name,'whole') for o in objs if o.name.startswith(('Finger.','Claw.Finger.'))],[('Skin.Continuous','trunk')]),'elbows_vs_trunk':([('Skin.Continuous','arm')],[('Skin.Continuous','trunk')]),'flame_vs_body':([(o.name,'whole') for o in objs if o.name.startswith('Flame.')],[('Skin.Continuous','trunk'),('Skin.Continuous','head'),('Skin.Continuous','fleg')]),'flame_vs_wings':([(o.name,'whole') for o in objs if o.name.startswith('Flame.')],[('Patagium.L','whole'),('Patagium.R','whole')]),'wings_vs_distal_tail':([('Patagium.L','distalwing'),('Patagium.R','distalwing')],[('Skin.Continuous','tail')]),'wing_vs_forearms':([('Patagium.L','distalwing'),('Patagium.R','distalwing')],[('Skin.Continuous','arm')]),'tail_vs_hindfeet':([('Skin.Continuous','tail')],[('Skin.Continuous','fleg')]),'hands_vs_hindfeet':([(o.name,'whole') for o in objs if o.name.startswith('Finger.')],[('Skin.Continuous','fleg')])}
checks['upper_neck_and_head_vs_wings']=([('Skin.Continuous','headneck')]+[(o.name,'whole') for o in objs if o.name.startswith(('Horn.','Mandible','Brow.','Nostril.','Sclera.','Iris.','Canine.','Tongue'))],[('Patagium.L','whole'),('Patagium.R','whole')])
allsets=set(tuple(x) for pair in checks.values() for group in pair for x in group)
# compact each subset, reuse topology to evaluate every integer frame of every exported action.
for n,tp in allsets:
 idcs=indices[n][surface_mask(n,tp)];uniq,inv=np.unique(idcs,return_inverse=True);reg[n,tp]=(uniq,inv.reshape((-1,3)).tolist())
def BV(vs,ts):return BVHTree.FromPolygons(vs,ts,all_triangles=True,epsilon=0)
def measure(rows,lo,hi):return [int(np.count_nonzero(np.array(rows)<lo)),int(np.count_nonzero(np.array(rows)>hi))]
def seg(n):return rig.pose.bones[n].head.copy()
IKreports={}
for limb,side in itertools.product(('Arm','Leg','Wing'),('L','R')):
 k=limb+'.'+side;ctr='IK.'+k;en=('Hand.' if limb!='Leg' else 'Foot.')+k
 reset();p0=seg(en);delta=V((.012 if side=='L' else -.012,-.025,.033));loc(ctr,delta);bpy.context.view_layer.update();move=(seg(en)-p0).length
 rig['ik_fk']=0.;rig.update_tag();bpy.context.view_layer.update();fkno=(seg(en)-p0).length;rot('Upper.'+k,(1,0,0),13);bpy.context.view_layer.update();fkm=(seg(en)-p0).length
 IKreports[k]={'IK_motion_m':move,'FK_ignores_target_m':fkno,'FK_rotation_motion_m':fkm}
reset();audit['ik_fk']=IKreports;dump('source.json',audit)
# geometry ratio metric of the primary continuous cage evaluated surface; authored sockets excluded only from unrelated collision test
core='Skin.Continuous';ids=indices[core];ref=base[core][ids];a0=np.linalg.norm(np.cross(ref[:,1]-ref[:,0],ref[:,2]-ref[:,0]),axis=1);greatest={}
summary={};ranges={}
for n,end in SPECS.items():
 start(n);hits={nm:[] for nm in checks};minra=1;maxra=1;mins=[];maxs=[];wingspan=[];jawloc=[];lidloc=[]
 for fr in range(1,end+1):
  sc.frame_set(fr);v={ob.name:points(ob) for ob in objs if ob.name in {x[0] for x in allsets}};boxes={};trees={}
  for key,(ix,tri) in reg.items():
   ar=v[key[0]][ix];boxes[key]=(ar.min(0),ar.max(0));trees[key]=(ar,tri,None)
  def ov(ak,bk):
   al,ah=boxes[ak];bl,bh=boxes[bk]
   if np.any(al>bh) or np.any(bl>ah):return 0
   for k in (ak,bk):
    ar,tr,tree=trees[k]
    if tree is None:trees[k]=(ar,tr,BV(ar,tr))
   return len(trees[ak][2].overlap(trees[bk][2]))
  for name,(lhs,rhs) in checks.items():
   count=sum(ov(ak,bk) for ak in lhs for bk in rhs)
   if count:hits[name].append([fr,count])
  de=v[core][ids];ar=np.linalg.norm(np.cross(de[:,1]-de[:,0],de[:,2]-de[:,0]),axis=1);f=ar[a0>1e-9]/a0[a0>1e-9];minra=min(minra,float(f.min()));maxra=max(maxra,float(f.max()))
  legs=v[core];mins.append(float(legs[:,2].min()));wingspan.append(float(v['Patagium.L'][:,0].max()-v['Patagium.R'][:,0].min()));jawloc.append(tuple(rig.pose.bones['Jaw'].tail));lidloc.append(tuple(rig.pose.bones['Lid.L'].head))
 summary[n]={'frames':end,'crossings':{k:v for k,v in hits.items() if v},'body_triangle_area_ratios':[minra,maxra],'wing_span_range_m':[min(wingspan),max(wingspan)],'low_core_range_m':[min(mins),max(mins)],'jaw_tip_travel_extents_m':list(np.ptp(jawloc,axis=0)),'upper_lid_travel_extents_m':list(np.ptp(lidloc,axis=0))}
 print('QA',n,summary[n]['crossings'],flush=True)
dump('animation-clearance.json',{'method':'Every integer frame; evaluated triangle BVH against named non-adjacent anatomical sets. Intended root joins, fingers/nail roots, eyeball contact, lip and eyelid soft-tissue contact are excluded. Not a guarantee between frames. Triangle area ratio is only a stability indicator, not an orientation proof.','checks':list(checks),'results':summary})
