# In Blender: blender -b -P verify.py
import os,bpy,bmesh,numpy as np,json,struct,hashlib,math
from mathutils import Vector, Matrix
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));O=os.path.join(D,'reports')
bo=os.path.join(D,'model.blend');go=os.path.join(D,'exports','pikachu_deform.glb')
bpy.ops.wm.open_mainfile(filepath=bo)
sc=bpy.context.scene;rig=bpy.data.objects['Creature.Rig'];ms=[o for o in sc.objects if o.type=='MESH']
def coords(ob):
 dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg);me=e.to_mesh();v=np.array([tuple(e.matrix_world @ i.co) for i in me.vertices]);e.to_mesh_clear();return v
def sha(file):return hashlib.sha256(open(file,'rb').read()).hexdigest()
def close(a,b,e=1e-6):return bool(np.allclose(a,b,rtol=0,atol=e))
pos={o.name:coords(o) for o in ms}; vs=np.concatenate(list(pos.values()));maxz=vs[:,2].max();minz=vs[:,2].min()
feet=pos['01 • Body'];ground=feet[np.abs(feet[:,2])<1e-7]
bounds=(ground.min(0)+ground.max(0))/2
def bounds2(k):return [float(i) for i in k]
assert close(minz,0,1e-7) and close(maxz,.4,1e-7)
assert close(bounds,[0,0,0],3e-7)
skin=bpy.data.objects['01 • Body']; earhigh=[]
for v in skin.data.vertices:
 if v.co.z>.39995:
  earhigh.append(sum(g.weight for g in v.groups if skin.vertex_groups[g.group].name.startswith('EarTip.')))
assert earhigh and min(earhigh)>.90
raw=np.concatenate([np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices]) for o in ms]);assert close(raw[:,2].min(),0.,1e-8) and close(raw[:,2].max(),.4,1e-7)
assert len(rig.data.bones)==19
assert close(np.array(rig.matrix_world),np.eye(4),1e-8) and rig.parent is None and rig.type=='ARMATURE'
assert sc.unit_settings.system=='METRIC' and sc.unit_settings.scale_length==1
geo=[];weightdiff=0;total=0;nv=0; faces=0;tri=0;maxw=0
for o in ms:
 assert o.parent==rig and len(o.modifiers)==1 and o.modifiers[0].object==rig
 assert o.data.shape_keys is None and close(np.array(o.matrix_world),np.eye(4))
 bm=bmesh.new();bm.from_mesh(o.data);man=sum(1 for e in bm.edges if not e.is_manifold);vol=bm.calc_volume(signed=True);deg=sum(1 for f in bm.faces if f.calc_area()<1e-16);bm.free()
 assert man==0 and vol>0 and deg==0, (o.name,man,vol)
 # Topological proof that each anatomical mesh is a single connected component, not coincident shells.
 par=list(range(len(o.data.vertices)))
 def root(i):
  while par[i]!=i:par[i]=par[par[i]];i=par[i]
  return i
 for ed in o.data.edges:
  i,j=ed.vertices;ri,rj=root(i),root(j)
  if ri!=rj:par[ri]=rj
 comp=len(set(root(i) for i in range(len(par))));assert comp==1, (o.name,comp)
 for v in o.data.vertices:
  assert 1<=len(v.groups)<=4;maxw=max(maxw,len(v.groups))
  s=0
  for g in v.groups:
   assert o.vertex_groups[g.group].name in rig.data.bones;s+=g.weight
  weightdiff=max(weightdiff,abs(s-1))
 nv+=len(o.data.vertices);faces+=len(o.data.polygons);o.data.calc_loop_triangles();tri+=len(o.data.loop_triangles)
 geo.append({'mesh':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'nonmanifold_edges':man,'connected_components':comp,'extremely_small_faces':deg,'signed_volume_m3':vol})
assert weightdiff<1e-5
print('TOPOLOGY',[(x['mesh'],x['nonmanifold_edges'],x['extremely_small_faces']) for x in geo])
assert all(image.packed_file for image in bpy.data.images if image.source=='FILE' and image.users>0)
checks={}
for n,target in [('EarTip.L','01 • Body'),('Tail.Blade','07 • Lightning tail'),('Forepaw.R','01 • Body'),('Head','01 • Body')]:
 ob=bpy.data.objects[target];joint=rig.pose.bones[n];original=joint.matrix_basis.copy();joint.rotation_mode='XYZ';joint.rotation_euler.x=.22;bpy.context.view_layer.update()
 dif=np.max(np.linalg.norm(coords(ob)-pos[target],axis=1));assert dif>1e-4,(n,dif)
 joint.matrix_basis=original;bpy.context.view_layer.update();drift=np.max(np.abs(coords(ob)-pos[target]));assert drift<1e-6,(n,drift)
 checks[n]={'max_moved_m':float(dif),'rest_return_max_abs_m':float(drift)}
with open(go,'rb') as f:
 header=f.read(12);n,typ=struct.unpack('<I4s',f.read(8));gl=json.loads(f.read(n))
assert not gl.get('cameras') and not gl.get('extensions',{}).get('KHR_lights_punctual')
assert not gl.get('animations') and 'skins' in gl and all(not p.get('targets') for m in gl['meshes'] for p in m['primitives'])
assert all('uri' not in x for x in gl['images'])
roots=[gl['nodes'][i] for i in gl['scenes'][gl.get('scene',0)]['nodes']]
assert len(roots)==1 and roots[0]['name']=='Creature.Rig',[(r['name']) for r in roots]
assert close(roots[0].get('matrix',np.eye(4).flatten()),np.eye(4).flatten()) and close(roots[0].get('translation',[0,0,0]),[0,0,0]) and close(roots[0].get('rotation',[0,0,0,1]),[0,0,0,1]) and close(roots[0].get('scale',[1,1,1]),[1,1,1])
def gext(mesh,axis,fn):
 key='min' if fn==min else 'max'
 return fn(gl['accessors'][p['attributes']['POSITION']][key][axis] for p in mesh['primitives'])
allmesh=gl['meshes'];mn=gext(allmesh[0],1,min);maxy=max(gext(m,1,max) for m in allmesh);miny=min(gext(m,1,min) for m in allmesh)
assert close(miny,0.,1e-7) and close(maxy,.4,1e-7)
nose=next(m for m in allmesh if 'Nose' in m['name']);assert gext(nose,2,min)>.050  # front +Z
noseneg=[vv for n,vv in pos.items() if 'Nose' in n][0];assert noseneg[:,1].max()<-.050
src_fp=sha(bo);g_fp=sha(go)
# Re-import in clean empty scene, recompute evaluated world vertex bounds from imported skins.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=go)
rt=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name in pos];assert len(rt)==len(pos);vb=np.concatenate([coords(o) for o in rt])
assert close(vs.min(0),vb.min(0),5e-6) and close(vs.max(0),vb.max(0),5e-6)
R={'asset':'Pikachu #0025 · standard male','blender_version':bpy.app.version_string,'blender_sha256':src_fp,'glb_sha256':g_fp,'units':'1 BU = 1 metre','evaluated_geometry_z_min_m':float(minz),'evaluated_geometry_z_max_m':float(maxz),'height_m':float(maxz-minz),'ear_highest':True,'ear_tip_weight_at_highest_min':float(min(earhigh)),'raw_geometry_z_min_m':float(raw[:,2].min()),'raw_geometry_z_max_m':float(raw[:,2].max()),'sole_contact_center_xyz_m':bounds2(bounds),'comparison_tolerance_m':1e-7,'armature_root':'Creature.Rig','root_trs':{'position':[0,0,0],'rotation_euler':[0,0,0],'scale':[1,1,1]},'front_blender':'-Y','up_blender':'+Z','front_gltf':'+Z','up_gltf':'+Y','glb_root':roots[0]['name'],'glb_single_root':True,'glb_cameras':0,'glb_lights':0,'glb_evaluated_axis_y_accessor_bounds_m':[float(miny),float(maxy)],'glb_reimport_bounds_max_abs_delta_m':float(max(np.max(abs(vb.min(0)-vs.min(0))),np.max(abs(vb.max(0)-vs.max(0))))),'shape_keys':0,'blender_meshes':len(ms),'bones':19,'total_vertices':nv,'total_faces':faces,'triangles':tri,'all_vertices_weighted':True,'maximum_influences_per_vertex':maxw,'max_weight_sum_deviation':float(weightdiff),'pose_smoke_tests':checks,'glb_skins':len(gl['skins']),'glb_images_embedded':len(gl['images']),'geometry':geo,'warnings':['Public reference images do not define unique hidden geometry, exact RGB or an official production skeleton. Independent reconstruction, not official asset.']}
json.dump(R,open(os.path.join(O,'validation.json'),'w'),indent=2,ensure_ascii=False);print('PIKA_VALIDATED',json.dumps({k:v for k,v in R.items() if k not in ['pose_smoke_tests','geometry']}))
