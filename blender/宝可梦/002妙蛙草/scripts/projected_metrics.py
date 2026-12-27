"""Visible 2D landmark and colour-region measurements; no official absolute subcomponent sizes."""
from PIL import Image as I,ImageDraw as Draw
from pathlib import Path
import numpy as np,json
from collections import deque
D=Path(__file__).resolve().parents[1]
def trim(p):
 im=I.open(p).convert('RGBA');bb=im.getchannel('A').point(lambda x:255 if x>=96 else 0).getbbox();im=im.crop(bb)
 return im
files={'HOME':'references/home-render.png','R10':'renders/review_before/home.png','V21':'renders/review_after/home.png','V21_pose':'renders/review_after/home-leaf-pose.png'}
def bbox(mask):
 yy,xx=np.where(mask)
 return [int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)] if len(xx) else None
def largest_component(mask):
 h,w=mask.shape;visited=np.zeros_like(mask,dtype=bool);best=[]
 for yy,xx in zip(*np.where(mask)):
  yy=int(yy);xx=int(xx)
  if visited[yy,xx]:continue
  Q=deque([(yy,xx)]);visited[yy,xx]=True;component=[]
  while Q:
   y,x=Q.popleft();component.append((y,x))
   for dy,dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
    u,v=y+dy,x+dx
    if 0<=u<h and 0<=v<w and mask[u,v] and not visited[u,v]:visited[u,v]=True;Q.append((u,v))
  if len(component)>len(best):best=component
 result=np.zeros_like(mask,dtype=bool)
 if best:
  y,x=zip(*best);result[y,x]=True
 return result
def analyze(p):
 im=trim(p);a=np.array(im);r,g,b,alpha=(a[:,:,i].astype(float) for i in range(4));H,W=r.shape;Y=np.arange(H)[:,None]
 bud=largest_component((r>g+45)&(r>b+40)&(alpha>128)&(Y<H*.49)) # largest pink upper component excludes the separated red eyes
 leaf=(g>r+14)&(g>b+20)&(alpha>128)
 v={}
 for k,m in [('bud_visible',bud),('leaf_visible',leaf)]:
  bb=bbox(m);v[k]={'bbox_px':bb,'w_over_height':float((bb[2]-bb[0])/H),'h_over_height':float((bb[3]-bb[1])/H),'visible_area_over_height_sq':float(np.count_nonzero(m)/(H*H))}
 v['silhouette_width_over_height']=W/H;v['cropped_px']=[W,H];return v
def grids():
 path=D/'reports'/'landmark-grid.jpg'
 ims=[]
 for k,p in files.items():
  im=trim(D/p);im=im.resize((round(im.width*420/im.height),420),I.Resampling.LANCZOS)
  b=I.new('RGB',im.size,'#eff0ed');b.paste(im,(0,0),im);dr=Draw.Draw(b)
  for y in range(0,im.height,20):dr.line((0,y,im.width,y),fill='#a6a6a6');dr.text((1,y+1),str(y),fill='black')
  for x in range(0,im.width,20):dr.line((x,0,x,im.height),fill='#a6a6a6');dr.text((x+1,1),str(x),fill='black')
  ims.append((k,b))
 return ims
if __name__=='__main__':
 out={k:analyze(D/p) for k,p in files.items()}
 (D/'reports'/'projected_metrics.json').write_text(json.dumps({'definition':'thresholded visible pigment classes; opacity>=96 crop; no physical absolute length or calibrated source camera','values':out},indent=2))
