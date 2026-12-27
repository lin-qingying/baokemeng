from pathlib import Path
import bpy,math,sys,os,numpy as np
from mathutils import Vector as V, Matrix
P=Path(__file__).resolve().parent;D=P.parent;sys.path.insert(0,str(P))
SPECS={'Idle':48,'Walk':24,'Run':18,'Jump':28,'Attack':28,'Hit':20}
def rigreset(r):
 r.animation_data_create().action=None
 for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
 for c in 'LR':r['blink_'+c]=0.
 r.update_tag();bpy.context.view_layer.update()
def points(o):
 d=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(d);m=e.to_mesh();a=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',a);a=a.reshape(-1,3);e.to_mesh_clear();return a
