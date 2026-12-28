import bpy,numpy as np,itertools,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
R=Path(__file__).resolve().parent.parent;g=bpy.context.evaluated_depsgraph_get();d={};report={'objects':{},'contacts':{}}
for o in bpy.data.collections['模型 · Creature'].all_objects:
 if o.type!='MESH':continue
 me=o.evaluated_get(g).data;me.calc_loop_triangles();x=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',x);x=x.reshape(-1,3);f=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',f);f=f.reshape(-1,3);bt=BVHTree.FromPolygons(x,f,all_triangles=True);hits=np.array(bt.overlap(bt),'i').reshape(-1,2);hits=hits[hits[:,0]<hits[:,1]]
 if len(hits):a,b=hits.T;hits=hits[~(f[a,:,None]==f[b,None,:]).any((1,2))]
 d[o.name]=(bt,x,f);es=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1);ee,ct=np.unique(es,axis=0,return_counts=True)
 report['objects'][o.name]={'vertices':len(x),'triangles':len(f),'nonadjacent':len(hits),'closed':bool(np.all(ct==2)),'bad_sample':[[x[f[i]].mean(0).tolist(),x[f[j]].mean(0).tolist()] for i,j in hits[:3]]}
for a,b in itertools.combinations(d,2):
 av,ax,af=d[a];bv,bx,bf=d[b]
 if np.any(ax.max(0)<bx.min(0)) or np.any(bx.max(0)<ax.min(0)):continue
 p=av.overlap(bv)
 if p:report['contacts'][a+' / '+b]=len(p)
(R/'reports'/'静态几何检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('静态审查',[(k,v['nonadjacent']) for k,v in report['objects'].items() if v['nonadjacent']],'CONTACTS',report['contacts'],flush=True)
