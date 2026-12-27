from pathlib import Path
import sys,os,json
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
r=bpy.data.objects['Creature.Rig'];rigreset(r);bpy.context.scene.frame_set(0);P={o.name:meshpts(o) for o in bpy.context.scene.objects if o.parent==r and o.type=='MESH'}
def info(v):return {'dimensions_XYZ_m':np.ptp(v,axis=0).astype(float).tolist(),'min':v.min(0).astype(float).tolist(),'max':v.max(0).astype(float).tolist(),'center':((v.min(0)+v.max(0))/2).astype(float).tolist()}
inf={n:info(v) for n,v in P.items()};inf['BilateralEyeCenterDistance_m']=float(np.linalg.norm(np.array(inf['Eye.Iris.L']['center'])-inf['Eye.Iris.R']['center']))
(D/'reports'/'dimensions.json').write_text(json.dumps(inf,indent=2))
