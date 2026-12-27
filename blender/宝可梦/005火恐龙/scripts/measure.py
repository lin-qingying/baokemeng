"""Read actual neutral evaluated meshes, named anatomical weights and articulation, in meters."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from motion import rot
r=bpy.data.objects['Creature.Rig'];s=bpy.context.scene;rigreset(r);s.frame_set(0);dg=bpy.context.evaluated_depsgraph_get();body=next(o for o in s.objects if o.name.startswith('Skin ·'))
def geom(o,labels=False):
 dg.update();ev=o.evaluated_get(dg);me=ev.to_mesh();a=np.array([v.co[:] for v in me.vertices]);tags=np.array([max([(g.weight,o.vertex_groups[g.group].name) for g in v.groups])[1] for v in me.vertices]) if labels else None;ev.to_mesh_clear();return (a,tags) if labels else a
def dims(pts):return {'min':np.min(pts,0).round(6).tolist(),'max':np.max(pts,0).round(6).tolist(),'XYZ':np.ptp(pts,0).round(6).tolist()}
xyz,t=geom(body,True);dd={};parts=[o for o in s.objects if o.parent==r and o.type=='MESH'];dd['whole']=dims(np.vstack([geom(o) for o in parts]))
for k,mask in {'head+crest':np.isin(t,['Head','Jaw']),'trunk':np.isin(t,['Hips','Spine','Chest']),'neck':t=='Neck','arm.L':np.char.endswith(t,'Arm.L'),'leg.L':np.char.endswith(t,'Leg.L'),'tail_skin':np.char.startswith(t,'Tail.')}.items():dd[k]=dims(xyz[mask])
for k,b in [('flame','Tail flame'),('left_eye','Eye.Pigment.L'),('right_eye','Eye.Pigment.R')]:dd[k]=dims(geom(next(o for o in parts if o.name.startswith(b))))
def chain(ns):return sum(r.data.bones[n].length for n in ns)
out={'m':dd,'method':'neutral evaluated primary-weight territories. W/D/H = X/Y/Z. Head includes crest; limb box excludes separate digits. Boundaries depend on primary weight and do not imply an official anatomical joint boundary.','bone_chain_lengths_m':{'tail_base_to_flame':chain(['Tail.%02d'%i for i in range(1,7)]),'arm':chain([n+'.Arm.L' for n in ('Upper','Lower','End')]),'leg':chain([n+'.Leg.L' for n in ('Upper','Lower','End')]),'neck':chain(['Neck'])}}
eyeL=np.array(dd['left_eye']['min'])+np.array(dd['left_eye']['XYZ'])/2;eyeR=np.array(dd['right_eye']['min'])+np.array(dd['right_eye']['XYZ'])/2;out['eye_centers_distance_m']=float(np.linalg.norm(eyeL-eyeR));tests={}
for bone,angle,obj,prefix in [('Jaw',12,body,'Jaw'),('Tail.03',12,body,'Tail.06'),('Flame.Tip',16,next(o for o in parts if o.name.startswith('Tail flame')),'Flame.Tip'),('Eye.L',3,next(o for o in parts if o.name=='Eye.Pigment.L'),'Eye.L')]:
 rigreset(r);s.frame_set(0);base,lab=geom(obj,True);other=geom(next(o for o in parts if o.name=='Eye.Pigment.R'));rot(r,bone,x=angle);bpy.context.view_layer.update();curr=geom(obj);d=np.linalg.norm(curr-base,axis=1);tests[bone]={'rotation_deg':angle,'max_target_vertex_delta_m':float(np.max(d[lab==prefix])),'unrelated_right_eye_delta_m':float(np.max(np.abs(geom(next(o for o in parts if o.name=='Eye.Pigment.R'))-other)))}
out['independent_articulation']=tests;out['passed']=all(k['max_target_vertex_delta_m']>.00025 and k['unrelated_right_eye_delta_m']<.00001 for k in tests.values());(D/'reports'/'dimensions.json').write_text(json.dumps(out,indent=2));print('DIMENSIONS',out['passed'],dd['whole'],tests);assert out['passed']
