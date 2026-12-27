import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from geometry import *;from motion import reset
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];reset(r);s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get();details={};allp=[];sourceparts={};shader=[]
def bbox(a):
 a=np.array(a,dtype='f');mn=a.min(axis=0);mx=a.max(axis=0);return {'min':mn.tolist(),'max':mx.tolist(),'xyz':(mx-mn).tolist(),'centre':((mx+mn)/2).tolist()}
for o in s.objects:
 if o.type!='MESH' or o.parent!=r:continue
 bm=bmesh.new();bm.from_mesh(o.data);bd=sum(1 for e in bm.edges if e.is_boundary);non=sum(1 for e in bm.edges if len(e.link_faces)>2 or len(e.link_faces)==0);bad=sum(f.calc_area()<1e-13 for f in bm.faces);loose=sum(len(v.link_edges)==0 for v in bm.verts);bm.free()
 ev=o.evaluated_get(dg);me=ev.to_mesh();a=np.array([list(v.co) for v in me.vertices]);allp+=list(a);details[o.name]={'bounds':bbox(a),'cage_edges_boundary':bd,'cage_overconnected_or_loose_edges':non,'zero_area_faces':bad,'cage_loose_vertices':loose}
 if o.name=='Body.Continuous':
  for key,gr in [('trunk',['Hips','Chest','Spine']),('fore_left',['Upper.Fore.L','Lower.Fore.L','End.Fore.L']),('hind_left',['Upper.Hind.L','Lower.Hind.L','End.Hind.L'])]:
   ids={o.vertex_groups[g].index for g in gr};b=[list(v.co) for v in me.vertices if sum(w.weight for w in v.groups if w.group in ids)>=.5];sourceparts[key]=bbox(b)
 ev.to_mesh_clear()
out={'source_objects':details,'whole':bbox(allp),'weighted_body_regions':sourceparts,'tallest_object':max(details,key=lambda k:details[k]['bounds']['max'][2]),'guide_images':[o.name for o in bpy.data.collections['参考 · 非导出'].objects],'packed_images':{im.name:im.filepath for im in bpy.data.images if im.packed_file}}
out['bone_length_m']={b.name:float(b.length) for b in r.data.bones};e=r.data.bones['Ear.Base.L'];vec=(e.tail_local-e.head_local).normalized();out['ear_tilt_deg_from_Z']=math.degrees(math.acos(vec.z));out['eye_centres_distance_m']=float(np.linalg.norm(np.array(details['Eye.Paint.L']['bounds']['centre'])-np.array(details['Eye.Paint.R']['bounds']['centre'])))
# Calibrate the six contact-sheet frames back into a common projected metre scale. Blender renders are otherwise auto-centred.
motion_dims={};az=math.radians(-40);el=math.radians(8);right=np.array([cos(az),sin(az),0]);up=np.array([-sin(az)*sin(el),cos(az)*sin(el),cos(el)])
for nm,frame in [('Idle',34),('Walk',9),('Run',7),('Jump',17),('Attack',13),('Hit',11)]:
 reset(r);r.animation_data.action=bpy.data.actions[nm];s.frame_set(frame);xyz=[]
 for ob in s.objects:
  if ob.type!='MESH' or ob.parent!=r:continue
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);xyz.append(a.reshape(-1,3));ev.to_mesh_clear()
 xyz=np.concatenate(xyz);u=xyz@right;h=xyz@up;motion_dims[nm]={'frame':frame,'u_min':float(u.min()),'u_max':float(u.max()),'h_min':float(h.min()),'h_max':float(h.max()),'z_min':float(xyz[:,2].min())}
out['motion_plate_projection_m']=motion_dims;reset(r);s.frame_set(0)
(D/'reports'/'source_geometry.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
bad={n:x for n,x in details.items() if x['cage_overconnected_or_loose_edges'] or x['cage_loose_vertices'] or x['zero_area_faces'] or (x['cage_edges_boundary'] and not n.startswith(('Eye.Paint.','Nostril.','Brow.Crease.')))};print('bad',list(bad),'highest',out['tallest_object'],flush=True)
if bad:raise RuntimeError('invalid cage')
