"""Physical evidence boards, composed strictly from renders and cited rasters. No non-uniform changes."""
from PIL import Image,ImageFont,ImageDraw,ImageFilter
from pathlib import Path
import numpy as np,os,json
D=Path(__file__).resolve().parents[1];R=D/'renders';G=Path(os.environ.get('DEST',D/'.cache-render'));F=D/'references'
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-';BG='#f1f2ef';PL='#e6ebed';INK='#152e42';MUT='#4e6572';ACC='#92dbc9';OR='#ffad77'
def ft(z,b=False):return ImageFont.truetype(FONT+('Bold' if b else 'Regular')+'.ttc',z,index=2)
def text(im,x,y,a,z,cl=INK,b=False):ImageDraw.Draw(im).text((x,y),a,font=ft(z,b),fill=cl)
def header(w,h,k,t,st):
 im=Image.new('RGB',(w,h),BG);d=ImageDraw.Draw(im);d.rectangle((0,0,w,130),fill=INK);d.rounded_rectangle((28,26,35,101),radius=3,fill=ACC);text(im,53,18,'KANTO  FIELD  ATLAS     /     0008     •     '+k,15,ACC,True);text(im,50,35,t,36,'#fffef6',True);text(im,53,94,st,14,'#daebeb');return im
def rgba(p):return Image.open(p).convert('RGBA')
def cropped(a):
 m=a.getchannel('A').point(lambda x:255 if x>18 else 0);return a.crop(m.getbbox())
def align(a):
 a=cropped(a);h=165;w=round(h*a.width/a.height);a=a.resize((w,h),Image.Resampling.LANCZOS);m=np.array(a)[:,:,3]>127;xc=float(np.nonzero(m)[1].mean());bg=Image.new('RGBA',(302,175));bg.alpha_composite(a,(round(145-xc),4));return bg
def over(a):
 bg=Image.new('RGB',a.size,PL);bg.paste(a,mask=a.getchannel('A'));return bg
def fit(im,a,rect):
 a=cropped(a);x,y,w,h=rect;a.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(a,(x+(w-a.width)//2,y+(h-a.height)//2),a)
items=[('art','图鉴立绘','美国官网图鉴立绘；对照展开手臂、错开双足，非官方正交图。'),('home','HOME 游戏渲染','标准配色；游戏 HOME 渲染的社区镜像。'),('pro-front','3DS 实机  /  近正面','《Pokédex 3D Pro》录像中位缩略图，手臂姿态略有偏差。'),('pro-side','3DS 实机  /  近侧面','同一录像 35 秒分镜，模型前倾、摆尾；游戏分镜分辨率低。'),('pro-back','3DS 实机  /  近背面','同一录像 12 秒分镜，抬臂；尾下缘靠近画面下栏，不能反推足底深度。'),('pro-quarter','3DS 实机  /  前斜','同一录像后段缩略图；开足抬手，与标准静姿不同。'),('scale2','万代授权实物  /  侧前','同款 Scale World 1:20 实物转台，观察壳缘和卷尾，不作为游戏截图。'),('xyrear','游戏对战  /  后斜','游戏战斗标准色背向小图，社区镜像；不能判定精确相机姿态。')]
im=header(1270,170+len(items)*216+123,'COMPARISON  STUDY','卡咪龟   /   官方形象与模型对照','各列等比缩放，按总高度、剪影最低点及水平面积重心配准；不镜像、不拉伸。')
for j,t in enumerate(['01   参考原图','02   独立模型','03   真图各 50% 叠合','04   青：参考   橘：模型']):text(im,28+311*j,139,t,16,MUT,True)
metric={}
for i,(n,l,note) in enumerate(items):
 y=177+216*i;d=ImageDraw.Draw(im);d.line((24,y,1240,y),fill='#becbd0');text(im,26,y+4,l,16,INK,True);text(im,333,y+6,note,13,MUT);a=align(rgba(F/(n+'.png')));b=align(rgba(G/('match-'+n+'.png')));A=np.asarray(a)[:,:,3]>127;B=np.asarray(b)[:,:,3]>127;v=float((A&B).sum()/(A|B).sum());C=np.full((*A.shape,3),232,'uint8');C[A]=[49,159,148];C[B]=[226,134,89];C[A&B]=[79,95,104]
 for j,p in enumerate([over(a),over(b),Image.blend(over(a),over(b),.5),Image.fromarray(C)]):im.paste(p,(22+j*311,y+33))
 metric[n]={'alpha_silhouette_iou':round(v,4),'registration':'same height, silhouette bottom and horizontal area centroid; no warp/mirror. Not a calibrated official orthographic error.'}
y=177+216*len(items);text(im,27,y+8,'游戏机位来自公开视频；各代模型、透视、参考动作及摄影光源不同。色差仅用于观察，不能当作官方几何测量。',15,MUT);text(im,27,y+43,'© Pokémon / Nintendo / Creatures / GAME FREAK。官方图仅供核对；没有取用任何游戏网格、材质或 UV。',14,MUT)
im.quantize(245,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(R/'comparison.png',optimize=True);(D/'reports'/'overlay.json').write_text(json.dumps(metric,indent=2,ensure_ascii=False))
im=header(964,888,'MODEL  SHEET','卡咪龟   /   标准中立四视图','1.000 m     ·     正交相机     ·     −Y 正面、+Z 向上     ·     一套标准形态')
for i,(n,label) in enumerate([('front','FRONT   /   正面 0°'),('side','PROFILE   /   侧面 90°'),('back','REAR   /   背面 180°'),('three-quarter','THREE QUARTER   /   斜前 45°')]):
 x=18+467*(i%2);y=147+357*(i//2);ImageDraw.Draw(im).rounded_rectangle((x,y,x+450,y+339),radius=8,fill=PL);fit(im,rgba(G/(n+'.png')),(x+12,y+9,426,290));text(im,x+13,y+302,label,17,INK,True)
im.save(R/'turnaround.webp',quality=91,method=5)
im=header(1140,845,'MOTION  CHECK','卡咪龟   /   六类动作双帧','同一机位、同一缩放；待机的第二帧为闭眼，跳跃的第二帧为腾空。')
states={'Idle':[12,31],'Walk':[9,25],'Run':[7,18],'Jump':[7,18],'Attack':[8,17],'Hit':[10,19]};zh=['待机','行走','奔跑','跳跃','攻击','受击']
for i,(n,f,j) in enumerate([(n,f,j) for j,(n,fs) in enumerate(states.items()) for f in fs]):
 x=16+(i%4)*279;y=143+(i//4)*230;a=rgba(G/(n+'-'+str(f)+'.png'));a.thumbnail((203,203),Image.Resampling.LANCZOS);d=ImageDraw.Draw(im);d.rounded_rectangle((x,y,x+267,y+218),7,fill=PL);im.paste(a,(x+(267-a.width)//2,y),a);text(im,x+12,y+188,zh[j]+'    /    '+n+'   f'+str(f),15,INK,True)
im.save(R/'motion.webp',quality=90,method=5)
im=header(1072,473,'DEFORMATION  STUDY','眼睑、口腔与云尾   /   近景','前两列机位相同；左眼独立闭合时白色巩膜和虹膜隐没，保留上睑闭合线。')
for i,(n,t) in enumerate([('neutral','01     标准睁眼'),('wink','02     左眼闭合 / 右眼不变'),('attack','03     Attack f17 / 张颌'),('plume','04     单条云尾 / 双卷纹')]):
 a=rgba(G/('detail-'+n+'.png'));a.thumbnail((248,248));x=17+i*260;im.paste(over(a),(x,147));text(im,x,407,t,14,INK,True)
im.save(R/'detail.webp',quality=90,method=5)
