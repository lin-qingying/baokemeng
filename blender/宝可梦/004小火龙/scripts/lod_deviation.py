import bpy,numpy as np,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];dg=bpy.context.evaluated_depsgraph_get();skin=next(o for o in bpy.context.scene.objects if o.name.startswith('皮肤'))
def get():
 bpy.context.view_layer.update();dg.update();m=skin.evaluated_get(dg).data;pts=[v.co.copy() for v in m.vertices];tr=BVHTree.FromPolygons(pts,[p.vertices[:] for p in m.polygons])
 return pts,tr
skin.modifiers[0].levels=2;x2,t2=get();skin.modifiers[0].levels=1;x1,t1=get()
r={}
for name,p,t in [('精细至游戏',x2,t1),('游戏至精细',x1,t2)]:
 ar=np.array([t.find_nearest(v)[3] for v in p])*1000
 r[name]=dict(n=len(p),maximum_mm=float(ar.max()),p99_mm=float(np.percentile(ar,99)),mean_mm=float(ar.mean()),worst_m=list(p[ar.argmax()]))
(R/'technical'/'细分表面误差.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
