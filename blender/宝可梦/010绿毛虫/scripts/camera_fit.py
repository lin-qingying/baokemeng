"""Search a bounded camera pose at uniform scale only; silhouettes from independent reference masks."""
from PIL import Image,ImageDraw
import numpy as np,sys,os,json
from scipy.spatial import ConvexHull
from scipy.optimize import differential_evolution
from pathlib import Path
D=Path(__file__).resolve().parents[1];tmp=Path(os.environ.get('DEST',D/'.cache-render'))
F=np.load(tmp/'camera-cloud.npz');cloud=[]
for k in F:
 v=F[k];cloud.append(v[ConvexHull(v,qhull_options='QJ').vertices])
lookup={'home':('home',18,58,-1,20),'art':('japan',19,60,-1,24),'pro1':('frame1-cut',84,125,-5,32),'pro2':('frame2-cut',-87,-42,-12,19),'pro3':('frame3-cut',-8,8,-21,1),'proQ':('quarter21-cut',22,62,-5,25),'proback':('rear9-cut',153,205,-4,32)}
result={}
for l,(name,alo,ahi,elo,ehi) in lookup.items():
 a=Image.open(D/'references'/(name+'.png')).convert('RGBA').getchannel('A');bb=a.point(lambda v:255 if v>100 else 0).getbbox();a=a.crop(bb);n=96;rs=72/a.height;a=a.resize((round(a.width*rs),72),Image.Resampling.LANCZOS);z=Image.new('L',(n*2,n));z.paste(a,(round((n*2-a.width)/2),12));ref=np.array(z)>110
 def test(x):
  az,el,zoom,dx,dy=x;az,el=np.deg2rad((az,el));right=np.array([np.cos(az),np.sin(az),0]);up=np.array([-np.sin(az)*np.sin(el),np.cos(az)*np.sin(el),np.cos(el)])
  polys=[np.stack([v@right,-v@up],1) for v in cloud];whole=np.vstack(polys);bb=np.stack([whole.min(0),whole.max(0)]);scale=72/np.ptp(bb[:,1])*zoom;off=np.array([n+dx,n/2+dy])-bb.mean(0)*scale;m=Image.new('1',(n*2,n));dr=ImageDraw.Draw(m)
  for v in polys:
   vv=v[ConvexHull(v).vertices]*scale+off;dr.polygon(list(map(tuple,vv)),fill=1)
  arr=np.asarray(m);return 1-np.count_nonzero(arr&ref)/np.count_nonzero(arr|ref)
 opt=differential_evolution(test,[(alo,ahi),(elo,ehi),(.91,1.1),(-3,3),(-3,3)],seed=10,maxiter=8,popsize=4,polish=False,tol=.002)
 result[l]={'source':name,'azimuth_deg':round(opt.x[0],2),'elevation_deg':round(opt.x[1],2),'uniform_scale':round(opt.x[2],3),'xy_offset_relative_height':list((opt.x[3:]/72).round(4)),'planning_silhouette_iou':round(1-opt.fun,4)};print(l,result[l],flush=True)
(D/'reports/camera-fit.json').write_text(json.dumps(result,indent=2))
