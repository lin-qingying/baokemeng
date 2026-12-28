from pathlib import Path
import bpy,numpy as np,json,os,math
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];sc=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];s=next(o for o in sc.objects if o.name.startswith('皮肤'));dg=bpy.context.evaluated_depsgraph_get()
def points():
 m=s.evaluated_get(dg).data;x=np.zeros(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',x);return x.reshape(-1,3)
v0=points();m=s.evaluated_get(dg).data;m.calc_loop_triangles();f=np.array([a.vertices[:] for a in m.loop_triangles]);soles={st:np.flatnonzero((v0[:,2]<.014)&(sg*v0[:,0]>0)) for st,sg in [('L',1),('R',-1)]};g=json.load(open(R/'technical'/'地面目标与实测.json'));out={}
for ac in ['Walk','Run','Jump','Attack','Hit']:
 from mathutils import Matrix
 r.animation_data.action=None
 for bone in r.pose.bones:bone.matrix_basis=Matrix.Identity(4)
 for key in ['blink_L','blink_R','mouth_seal']:r[key]=0.
 r.animation_data.action=bpy.data.actions[ac];rows=[]
 for fr in np.arange(1,len(g[ac])+.01,.5):
  sc.frame_set(int(fr),subframe=fr%1);bpy.context.view_layer.update();dg.update();v=points();bb=BVHTree.FromPolygons(v,f,all_triangles=True);a=np.array(bb.overlap(bb),dtype='i').reshape(-1,2);a=a[a[:,0]<a[:,1]];a=a[~(f[a[:,0],:,None]==f[a[:,1],None,:]).any((1,2))]
  rows.append(dict(f=fr,soles=[float(v[soles[ss],2].min()) for ss in 'LR'],self=len(a),where=[v0[f[i]].mean(1).tolist() for i in a[:4]]))
 out[ac]=rows;(R/'technical'/'新版步态自交实测.json').write_text(json.dumps(out,ensure_ascii=False));print(ac,sum(q['self']>0 for q in rows),max(q['self'] for q in rows),max(min(q['soles']) for q in rows),flush=True)
(R/'technical'/'新版步态自交实测.json').write_text(json.dumps(out,ensure_ascii=False))
