"""Measure editable/evaluated geometry in either V1 or V2; no official mesh.
REVIEW_MEASURE=... blender -b model.blend -t 2 --python scripts/measure_revision.py
"""
import bpy,json,sys,math,os
from pathlib import Path
from mathutils import Vector
import numpy as np
s=bpy.context.scene;r=bpy.data.objects['Creature.Rig']
if r.animation_data:r.animation_data.action=None
for p in r.pose.bones:p.location=(0,0,0);p.rotation_euler=(0,0,0);p.scale=(1,1,1)
for side in ('L','R'):r['blink_'+side]=0.
r['ik_fk']=1.;r.update_tag();s.frame_set(0);bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def region(obj,groupnames=None):
 o=bpy.data.objects[obj];ev=o.evaluated_get(dg);me=ev.to_mesh()
 ids=None if groupnames is None else {o.vertex_groups[n].index for n in groupnames};a=np.array([list(o.matrix_world@v.co) for v in me.vertices if ids is None or sum(g.weight for g in v.groups if g.group in ids)>=.5]);ev.to_mesh_clear()
 return a
def bb(a):
 mi=a.min(0);ma=a.max(0);return {'extents_m':list(ma-mi),'min_m':list(mi),'max_m':list(ma),'centre_m':list((mi+ma)/2)}
out={'model_file':Path(bpy.data.filepath).name,'regions':{},'leaves':{}}
out['regions']['head']=bb(region('Head.Cranium'));out['regions']['jaw_weighted']=bb(region('Head.Cranium',['Jaw']))
out['regions']['bud']=bb(region('Bud.Overlap'))
ba=region('Bud.Overlap');z0=ba[:,2].min();z1=ba[:,2].max();out['regions']['bud_upper_quarter']=bb(ba[ba[:,2]>(z0+.74*(z1-z0))])
# Upper neck slice located relative to the actual skeleton in this revision.
body_xyz=region('Body.Continuous');yref=r.data.bones['Neck'].head_local.y-.022
neckmask=(abs(body_xyz[:,1]-yref)<.027)&(body_xyz[:,2]>.235)
out['regions']['cervical_slice']=bb(body_xyz[neckmask]);out['cervical_slice_y_m']=float(yref)
hr=region('Head.Cranium');posterior=hr[hr[:,1]>(hr[:,1].max()-.26*np.ptp(hr[:,1]))]
out['regions']['posterior_head_quarter']=bb(posterior)
# Lip cage stations are kept anatomically indexed in the source. Rings 5 and 9
# measure the neutral outer lip seam, versus the deliberately spread side cheek flow.
head=bpy.data.objects['Head.Cranium'];N=48
out['lip_station_distance_m']={str(j*360//N):float((head.data.vertices[5*N+j].co-head.data.vertices[9*N+j].co).length) for j in (0,4,8,12,16,20,24)}

for side in ('L','R'):
 out['regions']['eye_'+side]=bb(region('Eye.Paint.'+side));out['regions']['ear_'+side]=bb(region('Ear.Shell.'+side))
 for part in ('Fore','Hind'):
  out['regions']['limb_'+part+'_'+side]=bb(region('Body.Continuous',[g+'.'+part+'.'+side for g in ('Upper','Lower','End')]))
  out['regions']['foot_'+part+'_'+side]=bb(region('Body.Continuous',['End.'+part+'.'+side]));out['regions']['thigh_'+part+'_'+side]=bb(region('Body.Continuous',['Upper.'+part+'.'+side]));out['regions']['shank_'+part+'_'+side]=bb(region('Body.Continuous',['Lower.'+part+'.'+side]))
for name in ('Lateral.L','Lateral.R','Axial.Fore','Axial.Hind'):
 a=region('Leaf.'+name)
 b0=r.data.bones['Leaf.Base.'+name];b1=r.data.bones['Leaf.Tip.'+name];direction=b1.tail_local-b0.head_local;along=np.array((direction.x,direction.y));along/=np.linalg.norm(along);perp=np.array((-along[1],along[0]))
 u=a[:,:2]@along;v=a[:,:2]@perp
 out['leaves'][name]={'extents_m':bb(a)['extents_m'],'longitudinal_projected_span_m':float(np.ptp(u)),'transverse_projected_span_m':float(np.ptp(v)),'base_to_tip_pitch_deg':math.degrees(math.atan2(direction.z,math.hypot(direction.x,direction.y)))}
out['calyx_mesh_count']=sum(o.type=='MESH' and o.parent==r and o.name.startswith('Bud.Calyx') or o.type=='MESH' and o.parent==r and o.name.startswith('Bud.Sepal.') for o in s.objects)
Path(os.environ['REVIEW_MEASURE']).write_text(json.dumps(out,indent=2,ensure_ascii=False))
print('MEASURED',out['regions']['jaw_weighted'],flush=True)
