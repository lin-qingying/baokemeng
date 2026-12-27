import bpy, os, math, json, numpy as np
from mathutils import Vector,Quaternion
from scipy.spatial import cKDTree
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));O=os.path.join(D,'reports')
with open(os.path.join(O,'pose_validation.json')) as f:defs=json.load(f)
def coords(ob):
 dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg);m=e.to_mesh();v=np.array([tuple(e.matrix_world@p.co) for p in m.vertices]);e.to_mesh_clear();return v
def reset(rig):
 for b in rig.pose.bones:b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0)
 bpy.context.view_layer.update()
def posed(rig,pose):
 reset(rig)
 for n,(axis,deg) in defs[pose]['bone_world_rest_axes_and_degrees'].items():
  b=rig.pose.bones[n];a=(b.bone.matrix_local.to_quaternion().inverted()@Vector(axis)).normalized();b.rotation_quaternion=Quaternion(a,math.radians(deg))
 bpy.context.view_layer.update()
bpy.ops.wm.open_mainfile(filepath=os.path.join(D,'model.blend'))
rig=bpy.data.objects['Creature.Rig'];objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
source={name:coords(o) for name,o in objects.items()}
S={}
for pose in defs:
 posed(rig,pose);S[pose]={n:coords(o) for n,o in objects.items()}
bpy.ops.wm.read_factory_settings(use_empty=True)
# Blender's glTF importer adds orphan helper objects for bone representation when using default bone settings;
# only named character meshes are compared. Skin nodes are the imported Creature.Rig.
bpy.ops.import_scene.gltf(filepath=os.path.join(D,'exports','pikachu_deform.glb'),bone_heuristic='TEMPERANCE')
rig=bpy.data.objects['Creature.Rig'];objects={o.name:o for o in bpy.context.scene.objects if o.name in source};assert len(objects)==len(source)
cor={}
for n,o in objects.items():
 v=coords(o);distance,ids=cKDTree(source[n]).query(v,k=1);assert np.max(distance)<1e-6,(n,np.max(distance));cor[n]=ids
reports={}
for pose in defs:
 posed(rig,pose);stats={}
 for n,o in objects.items():
  v=coords(o);want=S[pose][n][cor[n]]
  d=np.linalg.norm(v-want,axis=1);stats[n]={'max_error_m':float(np.max(d)),'median_error_m':float(np.median(d)),'p99_error_m':float(np.percentile(d,99))}
 reports[pose]=stats
print('GLB_POSE',json.dumps(reports,ensure_ascii=False))
json.dump(reports,open(os.path.join(O,'glb_pose_validation.json'),'w'),indent=2,ensure_ascii=False)
