"""Raster-only presentation. Registration is uniform scale + XY; never stretch or warp."""
from pathlib import Path
import os,json,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.ndimage import binary_erosion
D=Path(__file__).resolve().parents[1];tmp=Path(os.environ.get('DEST',D/'.cache-render'));rend=D/'renders';refs=D/'references';fit=json.loads((D/'reports/camera-fit.json').read_text());bg=(246,247,241);ink='#192e2b';muted='#50665e';green='#1c7960'
def font(n,b=False):
 p='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc'
 return ImageFont.truetype(p,n,index=2)
def tx(im,pos,t,sz=18,c=ink,b=False):ImageDraw.Draw(im).text(pos,t,font=font(sz,b),fill=c)
def crop(img):
 a=img.getchannel('A');return img.crop(a.point(lambda x:255 if x>110 else 0).getbbox())
def load(p):return crop(Image.open(p).convert('RGBA'))
def put(im,p,box):
 x,y,w,h=box;k=min(w/p.width,h/p.height);p=p.resize((round(p.width*k),round(p.height*k)),Image.Resampling.LANCZOS);im.paste(p,(int(x+(w-p.width)/2),int(y+(h-p.height)/2)),p)
def mat(src,n):return Image.alpha_composite(Image.new('RGBA',src.size,bg),src).convert('RGB')
def gallery():
 im=Image.new('RGB',(1300,916),bg);dr=ImageDraw.Draw(im);dr.rectangle((0,0,1300,9),fill='#7aa54f')
 tx(im,(48,29),'010  绿毛虫',42,ink,True);tx(im,(309,45),'CATERPIE   /   形象对照',21,muted)
 tx(im,(51,103),'官方图鉴立绘',21,ink,True);tx(im,(488,103),'Pokémon HOME 图像',21,ink,True);tx(im,(917,103),'独立重建 · Blender',21,green,True)
 for i,p in enumerate([refs/'japan.png',refs/'home.png',tmp/'home.png']):put(im,load(p),(38+430*i,160,361,309))
 dr.line((45,498,1255,498),fill='#bdd1bf',width=2)
 tx(im,(49,523),'正交转面',23,ink,True);tx(im,(205,531),'只改变相机；中立姿态、同一套网格、同一盏主光。',17,muted)
 for i,(fn,title) in enumerate([('front','正面  0°'),('quarter','斜前  45°'),('side','侧面  90°'),('rear','背面  180°')]):
  put(im,load(tmp/(fn+'.png')),(37+316*i,593,301,220));tx(im,(50+316*i,825),title,17,muted)
 dr.line((48,870,1252,870),fill='#cbd4c7')
 tx(im,(50,879),'图鉴高  0.30 m     /     标准非异色     /     源文件与游戏渲染为独立资产；官方图只作外形参照。',16,muted)
 im.save(rend/'010-绿毛虫-官方多角度对照.png',optimize=True)
 im=None
def overlays():
 W,H=450,270;R=198;N=len(fit);board=Image.new('RGB',(1125,116+N*155+55),bg)
 tx(board,(30,20),'轮廓配准 / 真实图像叠加',30,ink,True);tx(board,(31,72),'来源与视角',16,muted);tx(board,(245,72),'参考',16,muted);tx(board,(465,72),'重建',16,muted);tx(board,(680,72),'50% 混合',16,muted);tx(board,(897,72),'轮廓重合',16,muted)
 labels={'home':'HOME · 斜前','art':'日本图鉴 · 立绘','pro1':'3DS · 近侧','pro2':'3DS · 另一侧','pro3':'3DS · 正面','proQ':'3DS · 斜前','proback':'3DS · 背面'};metrics={}
 for ix,(k,v) in enumerate(fit.items()):
  a=load(refs/(v['source']+'.png'));b=load(tmp/(k+'.png'))
  def place(src,m,dx,dy):
   h=round(R*m);b=src.resize((round(src.width/src.height*h),h),Image.Resampling.LANCZOS);pic=Image.new('RGBA',(W,H));pic.paste(b,(round(W/2-b.width/2+dx),round(H/2-b.height/2+dy)));return pic
  a=place(a,1,0,0);am=np.asarray(a)[:,:,3]>120
  # Fine registration on actual rendered alpha rather than the provisional convex cage.
  from scipy.signal import fftconvolve
  best=(-1,None,None,None);aa=am.astype('f');m0=am.sum();window=round(.087*R)
  for scale in np.linspace(.90,1.12,45):
   trial=place(b,scale,0,0);bm=np.asarray(trial)[:,:,3]>120;corr=fftconvolve(aa,bm[::-1,::-1].astype('f'),mode='full');sub=corr[H-1-window:H+window,W-1-window:W+window];py,px=np.unravel_index(np.argmax(sub),sub.shape);ov=int(round(float(sub[py,px])));q=ov/(m0+bm.sum()-ov)
   if q>best[0]:best=(q,float(scale),int(px-window),int(py-window))
  _,zoom,dx,dy=best;b=place(b,zoom,dx,dy);bm=np.asarray(b)[:,:,3]>120;common=am&bm;alpha=am|bm;iou=common.sum()/alpha.sum()
  ma=mat(a,k);mb=mat(b,k);mg=Image.blend(ma,mb,.5);raw=np.zeros((H,W,3),np.uint8);raw[:]=[246,247,241];raw[am&~bm]=[55,150,198];raw[bm&~am]=[223,133,71];raw[common]=[118,159,130];out=Image.fromarray(raw)
  Y=105+ix*155
  tx(board,(32,Y+29),labels[k],20,ink,True);tx(board,(33,Y+68),'IoU   '+f'{iou:.3f}',16,green)
  for ix2,src in enumerate([ma,mb,mg,out]):
   box=src.crop((50,13,400,257));box.thumbnail((219,154),Image.Resampling.LANCZOS);board.paste(box,(209+ix2*227,Y))
  ImageDraw.Draw(board).line((26,Y+149,1099,Y+149),fill='#cbd4c9')
  metrics[k]={'reference':v['source'],'fine_uniform_scale':round(zoom,4),'fine_xy_px_at_height_198':[dx,dy],'silhouette_iou':round(float(iou),4),'official_px_masked_at_comparison':int(am.sum()),'model_px_masked_at_comparison':int(bm.sum()),'source_native_dimensions_px':list(load(refs/(v['source']+'.png')).size)}
 tx(board,(32,112+N*155),'绿＝交集，蓝＝仅参考，橙＝仅重建。3DS 为第三方实机录像静帧，机位与光源未标定；不作几何真值。',15,muted)
 board.save(rend/'010-绿毛虫-多视角实机叠图.webp',quality=93,method=6);(D/'reports/registration.json').write_text(json.dumps(metrics,indent=2))
def actions():
 clips={'Idle':(9,22),'Walk':(8,22),'Run':(7,17),'Jump':(9,15),'Attack':(8,15),'Hit':(6,12)}
 out=Image.new('RGB',(1200,660),bg);tx(out,(30,18),'绑定动作 / 运动切片',30,ink,True);tx(out,(480,29),'6 clips · 每格两帧；动作本体保存在 GLB 和工程。',16,muted)
 for i,(nm,(a,b)) in enumerate(clips.items()):
  x=22+i%3*395;y=84+i//3*280;tx(out,(x+9,y),nm,20,green,True)
  for j,f in enumerate((a,b)):
   img=Image.open(tmp/(nm+'-'+str(f)+'.png')).convert('RGBA');put(out,img,(x+194*j,y+40,190,164));tx(out,(x+16+194*j,y+210),f'F{f:02d}',14,muted)
  ImageDraw.Draw(out).line((x,y+249,x+377,y+249),fill='#cbd4c9')
 out.save(rend/'movement.webp',quality=91,method=6)
if __name__=='__main__':gallery();overlays();actions()
