from pathlib import Path
import sys,bpy,numpy as np,hashlib,json
D=bpy.context.evaluated_depsgraph_get()
out={}
for o in bpy.data.objects:
 if o.type!='MESH':continue
 out[o.name]={}
 for level,m in [('cage',o.data),('subdivision',o.evaluated_get(D).data)]:
  x=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',x);x=x.reshape(-1,3)
  out[o.name][level]={'vertices':len(x),'faces':len(m.polygons),'hash':hashlib.sha256(x.tobytes()).hexdigest(),'min':x.min(0).tolist(),'max':x.max(0).tolist()}
Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(out,ensure_ascii=False,indent=2))
