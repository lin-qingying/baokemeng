"""Refine comparison poses by finite bounded rig controls only. No mesh fitting, camera shear, or per-axis scale.
raster score here uses a sampled silhouette; the published score is recalculated from actual final render alpha."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *;from motion import loc,rot
from scipy import ndimage as nd
from PIL import Image
from reference_pose import SHOTS,matched
r=bpy.data.objects['Creature.Rig'];s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();parts=[o for o in s.objects if o.type=='MESH' and o.parent==r and not o.name.startswith(('Eye.','Cheek.','Fang.','Nostril.'))];S=83;W=180
def model():
 ar=[]
 for o in parts:
  e=o.evaluated_get(dg);m=e.to_mesh();v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);ar.append(v.reshape(-1,3));e.to_mesh_clear()
 return np.vstack(ar)
def mask(m):
 y,x=np.nonzero(m);m=m[y.min():y.max()+1,x.min():x.max()+1];a=Image.fromarray(m);a=a.resize((round(a.width*S/a.height),S),Image.Resampling.NEAREST);m=np.array(a);off=round(W/2-np.nonzero(m)[1].mean());out=np.zeros((S,W),bool);out[:,off:off+m.shape[1]]=m;return out
def px(V,a,e):
 a,e=a*pi/180,e*pi/180;x=V[:,0]*cos(a)+V[:,1]*sin(a);y=(-V[:,0]*sin(a)+V[:,1]*cos(a))*sin(e)+V[:,2]*cos(e);sc=S/np.ptp(y);X=np.rint((x-x.min())*sc).astype('i')+4;Y=np.rint((y.max()-y)*sc).astype('i')+4;M=np.zeros((Y.max()+5,X.max()+5),bool);M[Y,X]=True;return mask(nd.binary_fill_holes(nd.binary_closing(M,np.ones((5,5)))))
def pose(n,h,tz,tx,ear,aY,aZ,sp):
 rigreset(r);s.frame_set(0);matched(r,n)
 # Relative changes from the explicitly authored comparison posture.
 def addr(k,x=0,y=0,z=0):
  p=r.pose.bones[k];q=p.rotation_quaternion.copy();rot(r,k,x,y,z);p.rotation_quaternion=q@p.rotation_quaternion
 addr('Head',z=h);addr('Spine',x=sp)
 for j,w in enumerate([.60,.27,.13]):addr('Tail.%02d'%(j+1),x=tx*w,z=tz*w)
 for sd,sg in [('L',1),('R',-1)]:
  addr('Ear.Base.'+sd,y=sg*ear);q=r.pose.bones['IK.Arm.'+sd].location.copy();loc(r,'IK.Arm.'+sd,(0,aY,aZ));r.pose.bones['IK.Arm.'+sd].location+=q
 bpy.context.view_layer.update()
out={}
for n in ['art','home','pro-front','pro-side','pro-back','pro-quarter','xyrear','scale2']:
 A=mask(np.array(Image.open(D/'references'/(n+'.png')).convert('RGBA'))[:,:,3]>127)
 def evalcam(V,a,e):
  B=px(V,a,e);return float((A&B).sum()/(A|B).sum())
 rg={'art':(6,48,-1,22),'home':(6,45,-1,23),'pro-front':(-8,26,-9,12),'pro-side':(-106,-73,-8,18),'pro-back':(-185,-154,4,26),'pro-quarter':(-57,-30,-12,11),'xyrear':(-163,-114,0,24),'scale2':(62,86,0,16)}[n];a,e=SHOTS[n];v=[0.]*7;pose(n,*v);V=model();v0=evalcam(V,a,e)
 for stage in range(2):
  step=(8,4)[stage];_,a,e=max((evalcam(V,aa,ee),aa,ee) for aa in np.arange(rg[0],rg[1]+.1,step) for ee in np.arange(rg[2],rg[3]+.1,step))
  for k,bounds in enumerate([(-20,22,10),(-50,52,17),(-28,27,12),(-15,16,7),(-.038,.045,.02),(-.040,.027,.017),(-8,10,5)]):
   lo,hi,st=bounds;values=list(np.arange(lo,hi,st)) if stage==0 else [v[k]+j*st*.40 for j in [-2,-1,0,1,2]];best=(-1,None)
   for z in [v[k]]+values:
    if not lo<=z<=hi:continue
    vv=v.copy();vv[k]=float(z);pose(n,*vv);p=model();score=evalcam(p,a,e)
    if score>best[0]:best=(score,float(z))
   v[k]=best[1]
  pose(n,*v);V=model()
 out[n]=dict(camera=[round(float(a),3),round(float(e),3)],control_adjustments=v,initial_surrogate=round(v0,4),final_surrogate=round(evalcam(V,a,e),4));print(n,out[n],flush=True);(D/'reports'/'comparison_poses.json').write_text(json.dumps(out,indent=2))
