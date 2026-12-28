from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
from pathlib import Path
R=Path(__file__).resolve().parent.parent; import os; P=Path(os.environ.get('OUT',str(R/'renders')))
fo='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def font(n):return ImageFont.truetype(fo,n,index=2)
def im(f):
 a=Image.open(f).convert('RGBA');return a.crop(a.getbbox())
def rgb(a):return tuple(a)
def bkg(w,h):return Image.new('RGB',(w,h),(238,240,241))
def put(c,a,x,y,w,h):
 a=a.copy();a.thumbnail((w,h),Image.Resampling.LANCZOS);c.paste(a,(int(x+(w-a.width)/2),int(y+(h-a.height)/2)),a)
def text(c,x,y,s,n=17,fill=(28,42,51)):
 ImageDraw.Draw(c).text((x,y),s,font=font(n),fill=fill)
def r(n):return im(P/('004-小火龙-'+n+'.png'))
def ref(n):return im(R/'references'/n)
def lined(c,x,y,w):ImageDraw.Draw(c).line((x,y,x+w,y),fill=(191,199,202))
C=bkg(1560,1130);text(C,34,16,'004 小火龙  /  官方形象与工程中立姿态',35);text(C,35,73,'同组图等比缩放；镜头、姿态和渲染器不同。本表只比较中立形体，不代表动态审查；不将参考镜头视作精确标定。',19)
for j,(name,label) in enumerate([('dex-art.png','官方图鉴立绘'),('home.png','HOME 游戏形象（图像镜像）'),('renders','模型 · 斜前视图'),('clay','模型 · 同机位无色灰模')]):
 x=20+385*j;text(C,x+12,114,label,19);a=r('斜前裸渲') if name=='renders' else r('灰模斜前裸渲') if name=='clay' else ref(name);put(C,a,x+8,152,365,362)
lined(C,34,536,1488);text(C,35,553,'同一部《立体图鉴 3D Pro》录屏的四个方位  /  与模型直观比较',25)
cols=[('front','正面裸渲','近正面'),('quarter','斜前裸渲','斜前'),('side','侧面裸渲','近侧面'),('rear','背面裸渲','背面')]
for j,(src,dst,lab) in enumerate(cols):
 x=20+385*j;text(C,x+15,602,lab,18)
 if src=='rear':
  ri=ref('pro-draven-rear-25s.jpg').crop((52,7,105,83))
 else:
  ri=ref('pro-'+src+'-body-mask.png')
  if src=='side':ri=ImageOps.mirror(ri)
 put(C,ri,x+8,630,360,176)
 put(C,r(dst),x+7,825,360,220)
text(C,35,1064,'上排：同源游戏画面，非官方校准正交图；正／斜／侧采用去背景图，动态粒子已排除；背面保留遮挡。',17)
text(C,35,1095,'三维模型采用接近 HOME 的张臂姿态。侧面对照已左右翻转参照，仅比较外轮廓。没有导入游戏网格。',17)
C.save(P/'004-小火龙-官方多角度对照.png',optimize=True)
C=bkg(1460,680);text(C,30,16,'004  /  面部与材质分离检查',33)
rows=[('home',ref('home.png').crop((41,0,191,176)),'HOME 近景'),('game',ref('lets-go-face.jpg').crop((275,82,492,315)),'Let’s Go 官方实机截图局部'),('render',r('面部特写'),'面部裸渲'),('clay',r('灰模面部特写'),'同机位 · 灰模')]
for i,(k,a,lab) in enumerate(rows):
 x=i*360+12;text(C,x+12,104,lab,18);put(C,a,x+5,153,347,386)
text(C,30,575,'核对：眼沿颅面转侧、圆顶和颊吻、成对小鼻孔、上下口缘的厚度、四枚短牙、口内舌面。',20)
text(C,30,620,'HOME 为游戏形象镜像。Let’s Go 为宝可梦日本官网公开的带透视近景。角度未标定；四图未进行非等比形变。',17)
C.save(P/'004-小火龙-面部与灰模细节对照.png',optimize=True)
# Per-reference signed edge overlays. Same height, align head top center estimated from top band; no non-uniform scaling.
import numpy as np
def layers(a,sz=320):
 a=a.copy();newh=276;rat=newh/a.height;a=a.resize((int(a.width*rat),newh),Image.Resampling.LANCZOS)
 al=np.array(a.getchannel('A')); yy,xx=np.nonzero(al[:max(2,int(newh*.075))]>150);cx=np.median(xx) if len(xx) else a.width*.5
 out=Image.new('L',(405,320));out.paste(a.getchannel('A'),(int(185-cx),19));return out
C=bkg(1660,510);text(C,30,16,'004  /  实际轮廓叠线',34);text(C,30,74,'青线：参照；朱线：模型。按总高统一缩放并对齐头顶中央，无横向拉伸或局部二次配准。',18)
for i,(src,dst,lab) in enumerate([('home.png','斜前裸渲','HOME 斜前'),('pro-front-body-mask.png','正面裸渲','3DS 近正面'),('pro-side-body-mask.png','侧面裸渲','3DS 近侧面'),('pro-quarter-body-mask.png','斜前裸渲','3DS 斜前')]):
 aa=ref(src);aa=ImageOps.mirror(aa) if 'side' in src else aa;a=np.array(layers(aa))>127;b=np.array(layers(r(dst)))>127
 from scipy.ndimage import binary_erosion
 aa=a^binary_erosion(a,iterations=2);bb=b^binary_erosion(b,iterations=2);sh=np.full((320,405,3),[249,249,246],dtype='uint8');sh[a&b]=[221,224,220];sh[aa]=[21,130,141];sh[bb]=[207,75,43];sh[aa&bb]=[91,68,82]
 C.paste(Image.fromarray(sh),(15+411*i,142));text(C,27+411*i,106,lab,18)
text(C,30,465,'3DS 手臂自然下垂，正／斜／侧参照无火焰粒子。差异保留，不将不同动作和不同相机的重合率视为美术验收。',17)
C.save(P/'004-小火龙-参考轮廓叠图.png',optimize=True)
