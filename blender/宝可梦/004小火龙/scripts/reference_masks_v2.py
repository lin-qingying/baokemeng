from PIL import Image,ImageFilter,ImageDraw
from pathlib import Path
import numpy as np,json
r=Path(__file__).resolve().parents[1]/'references'
data={}
for n,fn,box in [('front','1J6dfNaaLT8-hq3.png',(144,82,330,284)),('quarter','1J6dfNaaLT8-hq1.png',(145,82,315,284)),('side','1J6dfNaaLT8-hq2.png',(94,88,330,284))]:
 im=Image.open(r/fn).convert('RGB').crop(box);a=np.array(im).astype(float);R,G,B=a[:,:,0],a[:,:,1],a[:,:,2];mask=(R>G*1.045)&(G>B*1.06)&(R-B>15)&(R>42);raw=Image.fromarray((mask*255).astype('uint8'))
 if n=='front':ImageDraw.Draw(raw).ellipse((202-box[0],113-box[1],211-box[0],144-box[1]),fill=255)
 raw=raw.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3));# fill eye/mouth/internal gaps without inventing outline
 tmp=raw.copy();ImageDraw.floodfill(tmp,(0,0),127,thresh=0);m=np.array(tmp)!=127
 # remove tiny disconnected highlights, retain largest connected area
 h,w=m.shape;seen=set();comps=[]
 for y,x in np.argwhere(m):
  if (y,x) in seen:continue
  todo=[(y,x)];seen.add((y,x));comp=[]
  while todo:
   yy,xx=todo.pop();comp.append((yy,xx))
   for dy,dx in [(-1,0),(1,0),(0,-1),(0,1)]:
    i,j=yy+dy,xx+dx
    if 0<=i<h and 0<=j<w and m[i,j] and (i,j) not in seen:seen.add((i,j));todo.append((i,j))
  comps.append(comp)
 best=max(comps,key=len);ma=np.zeros((h,w),dtype='uint8')
 for y,x in best:ma[y,x]=255
 mask=Image.fromarray(ma);im=im.convert('RGBA');im.putalpha(mask);im=im.crop(im.getbbox());im.save(r/f'pro-{n}-body-mask.png',optimize=True)
 data[n]={'image':fn,'crop_ltrb':box,'original_crop_alpha_bbox':mask.getbbox(),'body_mask_width_height':list(im.size),'render_no_fire':True,'note':'Warm body segmentation; closes internal eyes/mouth; removes smaller blobs. HUD clips low foot margin in front/side. Particle flame deliberately excluded.'}
(r/'pro-mask-method.json').write_text(json.dumps(data,indent=2))
b=Image.new('RGB',(600,260),'#f0ede5')
for i,n in enumerate(['front','quarter','side']):
 im=Image.open(r/f'pro-{n}-body-mask.png');im.thumbnail((198,254));b.paste(im,(i*200+(200-im.width)//2,0),im)

