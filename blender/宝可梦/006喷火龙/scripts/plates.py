"""Review plates, true alpha overlays. No mirroring, anisotropic scaling or synthetic refs."""
from PIL import Image as I,ImageDraw as D,ImageFont as F,ImageFilter,ImageOps
import numpy as np
from scipy import ndimage as ndi
from pathlib import Path
import json, math
P=Path(__file__).resolve().parents[1];T=P.parent/'tmp';R=P/'references';out=P/'renders';out.mkdir(exist_ok=True)
fontpath=next(p for p in [Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')] if p.exists())
def ft(s):return F.truetype(str(fontpath),s)
ink='#162B33';mut='#50666C';iv='#FAFAF6';grid='#D7E1DE';teal=(0,126,142);scar=(215,99,43)
def text(im,xy,s,sz=16,color=ink):D.Draw(im).text(xy,s,fill=color,font=ft(sz),stroke_width=0)
def trim(im):
 im=im.convert('RGBA');bb=im.getchannel('A').point(lambda a:255 if a>38 else 0).getbbox();return im.crop(bb) if bb else im
def reduce_noise(im):
 # Only RGB denoising on rendered display copies, never changes alpha/silhouette.
 im=im.convert('RGBA');a=im.getchannel('A');rgb=im.convert('RGB');soft=rgb.filter(ImageFilter.MedianFilter(3));im=I.blend(rgb,soft,.68).convert('RGBA');im.putalpha(a);return im
def img(p):
 im=I.open(p).convert('RGBA');return trim(reduce_noise(im) if p.parent==T else im)
def contained(im,w,h,sp=0):
 c=I.new('RGBA',(w,h),(0,0,0,0));scale=min((w-2*sp)/im.width,(h-2*sp)/im.height);b=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),I.Resampling.LANCZOS);c.alpha_composite(b,((w-b.width)//2,(h-b.height)//2));return c
def paste(c,im,xy):c.paste(im,xy,im.getchannel('A'))
def plate(head,sub,w,h):
 c=I.new('RGB',(w,h),iv);d=D.Draw(c);d.rectangle((0,0,w,91),fill='#18383C');text(c,(25,7),head,33,'#F8F7EF');text(c,(27,54),sub,16,'#D5E4DB');return c
def register(ref,mod,dim=239):
 # Independent pose projections. Uniform scale + x/y translation only, identical camera for image & mask.
 a=contained(ref,dim,dim,10); b=contained(mod,dim,dim,10)
 mA=np.array(a)[:,:,3]>96;mB=np.array(b)[:,:,3]>96
 def makeB(s,dx,dy):
  size=int(round(dim*s));bb=b.resize((size,size),I.Resampling.BILINEAR);dst=I.new('RGBA',(dim,dim));dst.alpha_composite(bb,(round((dim-size)/2)+dx,round((dim-size)/2)+dy));return dst
 best=(-1,0,0,0)
 for s in np.arange(.88,1.121,.025):
  tmp=makeB(s,0,0);msk=(np.asarray(tmp)[:,:,3]>96)
  for x in range(-12,13,3):
   for y in range(-12,13,3):
    k=np.roll(msk,(y,x),(0,1))
    if y>0:k[:y]=0
    elif y<0:k[y:]=0
    if x>0:k[:,:x]=0
    elif x<0:k[:,x:]=0
    val=(k&mA).sum()/(k|mA).sum()
    if val>best[0]:best=(val,float(s),x,y)
 iou,sc,dx,dy=best;b=makeB(sc,dx,dy);B=np.array(b)[:,:,3]>96
 ar=np.full((dim,dim,3),(244,246,241),np.uint8);ar[mA&B]=(149,172,164);ar[mA&~B]=(248,188,145);ar[B&~mA]=(118,205,208)
 ar[mA^ndi.binary_erosion(mA)]=scar;ar[B^ndi.binary_erosion(B)]=teal
 return a,b,I.fromarray(ar),dict(iou=round(iou,4),relative_uniform_scale=round(sc,4),offset_xy_px=[dx,dy],registration_width_px=dim)
# Primary plate contains unmodified official artwork alongside the neutral four-view strip and real overlays.
cols=[('官方图鉴立绘','art.png','art-match','图鉴低仰角 · 约正面'),('HOME / 游戏形象','home.png','home-match','低仰角 · 近正面'),('XY 战斗 / 前斜','xyfront.png','game-quarter','游戏低清镜像 · 飞行'),('XY 战斗 / 后斜','xyback.png','game-rear','游戏低清镜像 · 飞行'),('万代授权实物摄影','b1.png','figure-side','飞行侧貌 · 非游戏渲染')]
w=1460;c=plate('#006  喷火龙  /  CHARIZARD','原始参考  ·  独立重建  ·  真实轮廓相叠     /     普通形态   1.700 m',w,1091);d=D.Draw(c);metrics={};step=284;xx=23;dim=245
for col,(label,rn,on,detail) in enumerate(cols):
 x=xx+col*step;text(c,(x+4,103),label,22);text(c,(x+4,139),detail,14,mut)
 aa,bb,oo,m=register(img(R/rn),img(T/(on+'.png')),dim);metrics[rn]=m
 for i,(tile,caption) in enumerate([(aa,'A  参考'),(bb,'B  同向渲染'),(oo,'C  轮廓叠图')]):
  y=170+i*273;d.rounded_rectangle((x,y,x+step-10,y+260),radius=8,outline=grid,fill='white');text(c,(x+8,y+5),caption,13,mut)
  if tile.mode=='RGBA':paste(c,tile,(x+(step-10-dim)//2,y+19))
  else:c.paste(tile,(x+(step-10-dim)//2,y+19))
 text(c,(x+6,995),'轮廓交并比  %.3f'%m['iou'],15,mut)
d.line((26,1029,w-26,1029),fill=grid,width=1);text(c,(26,1043),'橙：仅参考    青：仅模型    灰绿：重叠    ｜    每对只做等比缩放、平移；立绘、游戏与商品的透视和姿态不同，交并比不是还原度分数。',16)
c.save(out/'official-comparison.png',optimize=True)
# Neutral ortho/face anatomy sheet at useful higher per-angle resolution.
v=plate('形体校样  /  NEUTRAL','标准站姿 · 正交相机   ｜   Blender −Y 朝前 / +Z 向上   ｜   翼后为橙色，内侧为蓝绿；只使用中立姿态测量身高。',1200,826);dv=D.Draw(v)
for i,(n,l) in enumerate([('front','01  正面 / 0°'),('side','02  右视图 / 90°'),('back','03  背面 / 180°'),('three','04  斜前 / 45°'),('face-open','05  双角、眉嵴与上犬齿'),('face-blink','06  待机眨眼 / F26')]):
 x=18+(i%3)*394;y=105+(i//3)*354;dv.rounded_rectangle((x,y,x+378,y+334),radius=8,outline=grid,fill='white');text(v,(x+13,y+7),l,17);paste(v,contained(img(T/(n+'.png')),360,297,8),(x+9,y+29))
v.save(out/'anatomy.webp',quality=92,method=6)
EV=json.loads((P/'reports'/'pose-evidence.json').read_text());moves=plate('动作校样  /  MOTION','同一动作两帧锁定相机和缩放；足底高度为实际测量。灰刻度指标准根部地面；行走／奔跑采用侧斜视角。',1340,1003);dm=D.Draw(moves)
for i,(n,l,fs) in enumerate([('Idle','待机',[12,26]),('Walk','行走',[7,19]),('Run','奔跑',[5,13]),('Jump','蓄力 / 腾空',[6,16]),('Attack','蓄力 / 张颌攻击',[7,14]),('Hit','受击 / 后仰',[6,11]),('WingFold','翼展 / 收翼',[1,17])]):
 col=i%2;row=i//2;x=16+col*663;y=103+row*220;dm.rounded_rectangle((x,y,x+646,y+208),radius=7,fill='white',outline=grid);text(moves,(x+12,y+8),n+'  /  '+l,18)
 for k,f in enumerate(fs):
  raw=reduce_noise(I.open(T/f'{n}-{f}.png'));ev=EV[f'{n}-{f}'];g=I.new('RGBA',raw.size,(0,0,0,0));dr=D.Draw(g);yy=round(ev['projected_floor_center_pixel_y'])
  if 0<=yy<raw.height:
   for gx in range(30,raw.width-30,12):dr.line((gx,yy,gx+4,yy),fill=(165,176,171,130),width=1)
  g.alpha_composite(raw);paste(moves,contained(g,285,166,2),(x+20+k*317,y+29));text(moves,(x+9+k*317,y+180),f'F{f:02}  ·  足底 {ev["lowest_foot_m"]:.2f} m'.replace('-0.00','0.00'),12,mut)
moves.save(out/'motion.webp',quality=91,method=6)
(P/'reports'/'silhouette-registration.json').write_text(json.dumps(metrics,indent=2))
# Four directions from ONE real in-game turntable, with small original captures shown above mattes.
# The background separation is reproducible (pro_refs.py). Pose differences are retained, not retouched.
turn=plate('实机转台  /  FOUR-VIEW REGISTRATION','同一物种、同一《Pokédex 3D Pro》画面来源   ｜   公开实机录像的静态预览 / Marriland   ｜   摄像机内参未知，方向为估计。',1440,1046);d=D.Draw(turn)
for col,(n,l,t) in enumerate([('front','正面',46),('side','近侧面',17),('back','近背面',27),('three','斜前',11)]):
 x=20+col*354;text(turn,(x+6,101),l,25);text(turn,(x+6,140),f'转台预览  {t:02d} s  /  原始帧',15,mut)
 orig=I.open(R/'pro'/(n+'.jpg')).convert('RGB').resize((328,185),I.Resampling.LANCZOS);turn.paste(orig,(x+4,171))
 a,b,ov,m=register(img(R/'pro'/(n+'.png')),img(T/('pro-'+n+'.png')),277);metrics['pro/'+n+'.jpg']=m
 for row,(im,cap) in enumerate([(b,'同向模型 · 仅用骨骼摆姿'),(ov,'实机轮廓 / 模型轮廓')]):
  y=366+row*306;d.rounded_rectangle((x,y,x+336,y+299),radius=7,outline=grid,fill='white');text(turn,(x+8,y+5),cap,14,mut)
  if im.mode=='RGBA':paste(turn,im,(x+30,y+24))
  else:turn.paste(im,(x+30,y+24))
 text(turn,(x+6,986),'轮廓交并比  %.3f'%m['iou'],15,mut)
text(turn,(23,1014),'橙：仅实机    青：仅模型    灰绿：重叠。实机尾焰为动态效果；低清压缩、透视、抠像和动作相位均影响边界。',15)
turn.save(out/'game-turntable.png',optimize=True)
(P/'reports'/'silhouette-registration.json').write_text(json.dumps(metrics,indent=2))
