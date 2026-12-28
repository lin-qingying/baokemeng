"""Four genuine orthographic overlays, including uncertain/occluded 3DS rear; actual cold & locked-vs-rigged comparison."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
from scipy import ndimage as nd
import numpy as np,json
R=Path(__file__).resolve().parents[1];O=R/'renders';ref=R/'references';persist=R/'technical'/'冻结造型';font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def canvas(w,h):return Image.new('RGB',(w,h),(241,243,242))
def lab(canvas,x,y,text,n=19):ImageDraw.Draw(canvas).text((x,y),text,font=ImageFont.truetype(font,n,index=2),fill=(40,48,55))
def raw(n,where=O):return Image.open(where/('004-小火龙-'+n+'.png')).convert('RGBA')
def place(im,src,x,y,w,h,trim=False):
 p=src.copy().convert('RGBA')
 if trim:p=p.crop(p.getbbox())
 p.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(p,(int(x+(w-p.width)/2),int(y+(h-p.height)/2)),p)
orig=Image.open(ref/'pro-draven-rear-25s.jpg').convert('RGB');p=np.array(orig,dtype=int);labmask=np.zeros(p.shape[:2],bool);y0,y1,x0,x1=14,80,52,108
r,g,b=p[y0:y1,x0:x1].transpose(2,0,1);labmask[y0:y1,x0:x1]=(r>g+12)&(r>b+15)
# Compress noise, retain single largest connected character+fire mass, never extrapolate hidden anatomy.
l,n=nd.label(labmask);sizes=np.bincount(l.ravel());sizes[0]=0;mask=(l==sizes.argmax());rear=orig.convert('RGBA');rear.putalpha(Image.fromarray((mask*255).astype('B')));rear.crop(rear.getbbox()).save(ref/'3DS背面可见轮廓提取.png')
def fitted(a,w=385,h=290):
 a=a.crop(a.getbbox());sz=h-20;q=a.getchannel('A').resize((int(round(a.width*sz/a.height)),sz),Image.Resampling.LANCZOS)
 q0=np.array(q);v,u=np.nonzero(q0[:int(.09*sz)]>127);cx=np.mean(u) if len(u) else q.width/2;bg=Image.new('L',(w,h));bg.paste(q,(round(w*.50-cx),10));return np.array(bg)>127
A=canvas(1560,1100);lab(A,22,12,'004 / 同作品四向轮廓叠图',32);lab(A,22,64,'上：游戏原始画格局部。中：提取的可见外轮廓。下：青色参考、朱色模型；同高、头顶对中、无非等比拉伸。',18)
for i,(zh,rawref,sil,view) in enumerate([('正面','pro-draven-front-35s.jpg','pro-front-body-mask.png','正面裸渲'),('侧面','pro-draven-side-left-10s.jpg','pro-side-body-mask.png','侧面裸渲'),('背面','pro-draven-rear-25s.jpg','3DS背面可见轮廓提取.png','背面裸渲'),('斜前','pro-draven-front-quarter-07s.jpg','pro-quarter-body-mask.png','四十五度裸渲')]):
 x=10+i*387;lab(A,x+15,124,zh,24);orig0=Image.open(ref/rawref).convert('RGBA');orig0=orig0.crop((46,9,119,83));orig0=orig0.resize((230,230));place(A,orig0,x,162,370,217)
 a=Image.open(ref/sil).convert('RGBA')
 if i==1:a=ImageOps.mirror(a)
 place(A,a,x,405,370,217,True);m1=fitted(a);m2=fitted(raw(view));e1=m1^nd.binary_erosion(m1,iterations=2);e2=m2^nd.binary_erosion(m2,iterations=2);pic=np.zeros((*m1.shape,3),dtype='B')+[247,248,246];pic[m1&m2]=[222,227,223];pic[e1]=[23,143,148];pic[e2]=[206,75,52];pic[e1&e2]=[82,69,84];A.paste(Image.fromarray(pic.astype('B')),(x,678))
lab(A,24,992,'游戏画格不是标定正交图；原录屏仅 160×90。背面含遮在躯干前的火焰，只提取可见外轮廓，无法区分被遮挡部分。',18)
lab(A,24,1033,'模型镜头为正交 0°、90°、180°、45°；录屏斜前仅近似方位。不同站姿、尾姿和机位会改变映射，不报告像素贴合率。',18)
A.save(O/'004-小火龙-同源四向实际轮廓叠图.png',optimize=True)
B=canvas(1450,930);lab(B,23,10,'004 / 十二稿冻结裸模与最终绑定的同机位核对',30);lab(B,23,62,'上：冻结造型。下：绑定后中立姿态。斜前及侧面机位与视野一致，面部保留同机位；按图鉴身高归一化。',17)
for i,v in enumerate(['斜前裸渲','侧面裸渲','面部特写']):
 x=i*475+10;lab(B,x+20,102,v,19);place(B,raw(v,persist),x,136,465,341);place(B,raw(v),x,481,465,363)
lab(B,23,864,'基础笼点坐标已用指纹复核。角色躯干的两级细分检视对一级游戏细分的差异单独测量，不声称两种最终表面逐点相同。',17)
B.save(O/'004-小火龙-冻结造型与绑定后同机位对照.png',optimize=True)
C=canvas(1450,585);lab(C,22,12,'004 / 工程与真正的 GLB 冷导入',33)
for i,(im,n) in enumerate([(raw('斜前裸渲'),'源工程 · 中立'),(raw('GLB冷回读斜前裸渲'),'GLB 冷导入 · 中立'),(raw('GLB冷回读合口近侧'),'GLB 冷导入 · 面部动作第29帧')]):
 x=i*475+12;lab(C,x+15,85,n,20);place(C,im,x,135,463,371)
lab(C,22,529,'不是两张源工程渲染：后两幅确实由另起空场景的 GLB 文件出图。根、骨架、眼纹、胸腹纹和焰色均从 GLB 读取。',17)
C.save(O/'004-小火龙-源与独立冷回读实图对照.png',optimize=True)
