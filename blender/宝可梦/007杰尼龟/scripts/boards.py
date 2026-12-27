"""Assemble genuine render plates; same height, centered at silhouette midpoint. No nonuniform warp."""
from pathlib import Path
import os,json,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.ndimage import binary_erosion,binary_dilation
D=Path(__file__).resolve().parents[1];R=D/'renders';raw=Path(os.environ.get('DEST',D/'.cache-render'));ref=D/'references'
cfont='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bfont=cfont.replace('Regular','Bold');latin='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(sz,b=False):
 for path in [os.getenv('CJK_BOLD_FONT') if b else os.getenv('CJK_FONT'),bfont if b else cfont,latin]:
  if path and Path(path).exists():return ImageFont.truetype(path,sz)
 return ImageFont.load_default()
bg='#f3f3ed';text='#132e34';gray='#405b60';teal='#206969';amber='#d28b3a';white='#fcfcf8'
def tx(d,pos,msg,sz=15,color=text,b=False):d.text(pos,msg,font=font(sz,b),fill=color,stroke_width=0)
def rgba(path):a=Image.open(path).convert('RGBA');return a.crop(a.getchannel('A').point(lambda x:255 if x>100 else 0).getbbox())
def normalized(a,W,H,h=None):
 h=h or H-8;w=max(1,round(a.width/a.height*h));a=a.resize((w,h),Image.Resampling.LANCZOS);im=Image.new('RGBA',(W,H));im.alpha_composite(a,((W-w)//2,H-h-3));return im
def paste(pic,a,xy):pic.paste(a,xy,a)
def metrics(aa,bb):
 m=np.array(aa.getchannel('A'))>127;n=np.array(bb.getchannel('A'))>127;return [m,n,float((m&n).sum()/(m|n).sum())]
def overlap(a,b):
 m,n,iou=metrics(a,b);im=Image.new('RGBA',b.size,(0,0,0,0));im.alpha_composite(b)
 edge=(binary_dilation(m,iterations=1)^binary_erosion(m,iterations=1));ol=np.zeros((m.shape[0],m.shape[1],4),dtype=np.uint8);ol[edge]=[179,72,30,255];im.alpha_composite(Image.fromarray(ol));return im,iou
pairs=[('官方图鉴立绘','艺术姿态 / 斜前','art','art'),('Pokémon HOME','游戏渲染 / 斜前','home','home'),('3DS · 近正面','实机画面 / 双臂横展','pro-front','pro-front'),('3DS · 近侧面','实机画面 / 低分辨率','pro-side','pro-side'),('3DS · 背面','实机俯拍 / 尾遮部分脚','pro-back','pro-back'),('3DS · 斜前方','实机画面 / 反向斜前','pro-quarter','pro-quarter'),('授权实物 · 侧视','Scale World / 同款站姿','scale4','bandai-side'),('授权实物 · 背视','Scale World / 非游戏画面','scale3','figure-back')]
W=1360;H=1280;im=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(im)
tx(d,(30,14),'KANTO   /   NATIONAL 007',16,teal,True);tx(d,(28,35),'杰尼龟   Squirtle',42,text,True);tx(d,(620,31),'形体对照  /  官方原图、独立网格、真实轮廓叠合',22,text,True);tx(d,(621,67),'橙线＝参考轮廓    ·    同高、水平居中对齐；不拉伸单独部位。',17,gray)
rep={}
cw=644;ch=275;dx=22
for i,(title,subtitle,n,m) in enumerate(pairs):
 x=25+(i%2)*(cw+dx);y=115+(i//2)*(ch+11);d.rounded_rectangle((x,y,x+cw,y+ch),radius=12,fill=white,outline='#d2dcd6',width=1)
 tx(d,(x+14,y+8),title,22,text,True);tx(d,(x+245,y+14),subtitle,15,gray)
 A=rgba(ref/(n+'.png'));B=rgba(raw/(m+'.png'));WD,HT=202,195;ht=min(185,int(195/max(A.width/A.height,B.width/B.height)));a=normalized(A,WD,HT,ht);b=normalized(B,WD,HT,ht);ol,io=overlap(a,b);rep[n]={'silhouette_IoU':round(io,4),'reference':n+'.png','model_view':m,'method':'same height / midpoint-X / bottom alignment, uniform scale only'}
 for j,(g,l) in enumerate([(a,'原始参考'),(b,'Blender 渲染'),(ol,'轮廓叠合')]):
  xx=x+12+j*209;paste(im,g,(xx,y+45));tx(d,(xx+57,y+242),l,15,gray)
tx(d,(30,H-35),'3DS：Pokédex 3D Pro · Gym Leader Draven 录制。两张逐秒静帧较小，且非标定正交相机；重建结果非官方网格。',16,gray)
im.save(R/'comparison.png',optimize=True)
(D/'reports'/'overlays.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2))
# Neutral turntable: identical camera scale across the four cells (half-meter neutral pose).
z=Image.new('RGB',(1400,472),bg);d=ImageDraw.Draw(z);tx(d,(20,10),'007 / 杰尼龟',31,text,True);tx(d,(360,22),'STANDARD FORM     /     ORTHOGRAPHIC VIEWS     /     H 0.500 m',17,teal)
for j,(n,t) in enumerate([('front','01　正面'),('three-quarter','02　斜前 45°'),('side','03　侧面'),('back','04　背面')]):
 x=14+345*j;d.rounded_rectangle((x,70,x+334,449),radius=12,fill=white);a=normalized(rgba(raw/(n+'.png')),330,310,285);paste(z,a,(x+2,92));tx(d,(x+16,407),t,20,gray,True)
z.save(R/'turnaround.webp',quality=91,method=6)
# Two actual samples per action; Jump uses a world-locked camera in render.py.
z=Image.new('RGB',(1272,748),bg);d=ImageDraw.Draw(z);tx(d,(20,12),'骨架动作抽查 / 24 fps',31,text,True);tx(d,(553,25),'两帧并列为姿态举例；逐帧碰撞与导出检查见 reports/',16,gray)
for i,(n,frames,cn) in enumerate([('Idle',[12,31],'待机 / 眨眼'),('Walk',[9,25],'步行'),('Run',[7,18],'奔跑'),('Jump',[7,18],'跳跃'),('Attack',[8,17],'攻击 / 蓄力吐水'),('Hit',[10,19],'受击')]):
 x=15+(i%3)*419;y=71+(i//3)*329;d.rounded_rectangle((x,y,x+406,y+313),radius=10,fill=white);tx(d,(x+12,y+7),n+'   /   '+cn,20,text,True)
 # Keep complete frames (not trimmed to the silhouette), preserving jump elevation.
 for k,f in enumerate(frames):
  a=Image.open(raw/(n+'-'+str(f)+'.png')).convert('RGBA');a=a.resize((204,204),Image.Resampling.LANCZOS);paste(z,a,(x+k*199,y+62));tx(d,(x+67+k*198,y+269),'F '+str(f),15,teal)
z.save(R/'actions.webp',quality=92,method=6)
print('BOARD',rep)
ff=['open','blink-L','blink-R','jaw']
if all((raw/('glb-face-'+n+'.png')).is_file() for n in ff):
 z=Image.new('RGB',(1090,357),bg);d=ImageDraw.Draw(z);tx(d,(17,8),'GLB 回读 / 面部控制',27,text,True);tx(d,(511,21),'同一相机，独立调节两个形态键及 Jaw。',15,gray)
 for i,(n,tit) in enumerate(zip(ff,['中立','仅闭左眼','仅闭右眼','颌骨张口'])):
  x=12+268*i;d.rounded_rectangle((x,64,x+258,342),radius=9,fill=white);a=Image.open(raw/('glb-face-'+n+'.png')).convert('RGBA').resize((222,222),Image.Resampling.LANCZOS);paste(z,a,(x+18,68));tx(d,(x+17,295),tit,17,text,True)
 z.save(R/'face-roundtrip.webp',quality=92,method=6)
