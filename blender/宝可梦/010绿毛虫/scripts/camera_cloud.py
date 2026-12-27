from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
r=bpy.data.objects['Creature.Rig'];rigreset(r);part=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.parent==r];cloud={}
for o in part:
 a=meshpts(o)
 if o.name=='Body.Mantle':
  for i,c in enumerate(np.array_split(a,1)):pass
  # Generate small overlapping convex sections along the body diagonal.
  value=(a[:,1]-a[:,2]*.52);low=value.min();high=value.max()
  for j in range(22):
   b=a[(value>=low+(high-low)*(j-.40)/22)&(value<=low+(high-low)*(j+1.40)/22)]
   if len(b)>3:cloud['Mantle.'+str(j)]=b
 else:cloud[o.name]=a[::2]
np.savez_compressed(Path(os.environ.get('DEST',D/'.cache-render'))/'camera-cloud.npz',**cloud)
