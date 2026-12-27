"""Publish true reference overlays: one isotropic scale to common whole silhouette height; centre & sole registration only."""
from pathlib import Path
from PIL import Image as I,ImageDraw as Draw,ImageFont as F,ImageFilter, ImageChops as C
import numpy as np,json,os,math
P=Path(__file__).resolve().parents[1];R=P/'renders';D=P/'references'
fonts=Path('/usr/share/fonts/opentype/noto'); reg=os.environ.get('CJK_FONT',str(fonts/'NotoSansCJK-Regular.ttc'));bold=os.environ.get('CJK_FONT_BOLD',str(fonts/'NotoSansCJK-Bold.ttc'))
def ft(s,b=False):
 try:return F.truetype(bold if b else reg,s,index=2)
 except OSError:return F.truetype('DejaVuSans.ttf',s)
def T(im,xy,t,size,color='#213632',b=False):Draw.Draw(im).text(xy,t,font=ft(size,b),fill=color,stroke_width=0)
def get(dir,n):return I.open(dir/(n+'.png')).convert('RGBA')
def cropped(a):
 alpha=a.getchannel('A');box=alpha.point(lambda x:255 if x>42 else 0).getbbox();return a.crop(box)
def cropfit(a,w,h):
 a=cropped(a);s=min(w/a.width,h/a.height);return a.resize((max(1,round(a.width*s)),max(1,round(a.height*s))),I.Resampling.LANCZOS)
def fixed(a,w,h,H):
 a=cropped(a);factor=H/a.height;aa=a.resize((max(1,round(a.width*factor)),H),I.Resampling.LANCZOS);o=I.new('RGBA',(w,h));o.alpha_composite(aa,((w-aa.width)//2,h-H-8));return o
def compose(a,b):
 # Teal = official source-only; coral = independently built model-only; dark = overlap. No reflection or warp.
 aa=np.array(a.getchannel('A'))>110;bb=np.array(b.getchannel('A'))>110
 x=np.zeros((aa.shape[0],aa.shape[1],3),dtype='uint8');x[:]=[242,244,236];x[aa&~bb]=[28,167,145];x[bb&~aa]=[228,105,87];x[bb&aa]=[83,100,93]
 aaEdge=C.subtract(I.fromarray(aa.astype('uint8')*255),I.fromarray(aa.astype('uint8')*255).filter(ImageFilter.MinFilter(3)));bbEdge=C.subtract(I.fromarray(bb.astype('uint8')*255),I.fromarray(bb.astype('uint8')*255).filter(ImageFilter.MinFilter(3)))
 o=I.fromarray(x);o.paste('#05665d',(0,0,o.width,o.height),aaEdge);o.paste('#aa382b',(0,0,o.width,o.height),bbEdge);return o,float((aa&bb).sum()/(aa|bb).sum())
rows=[
 ('01','图鉴立绘','图鉴官方立绘；正前略俯，张口姿态与中立姿势不同。','art','ref-home'),
 ('02','HOME 游戏渲染','游戏画面，PokéAPI 镜像；正前略俯。看眼距、前叶切口、口内结构和花冠。','home-front','ref-home'),
 ('03','斜前 · 约 49°','Bandai 官方授权立体商品：不是游戏截图。参考角度为估计，主要核对肩/头、前后足和花柱。','scale-1','ref-bandai-1'),
 ('04','侧向 · 约 83°','同一组官方授权立体商品；稍见远侧前足，非正交纯侧。看花干后倾、吻端、腹底和臀腿。','scale-2','ref-bandai-2'),
 ('05','正后 · 约 180°','同组官方授权立体商品；核对后侧叶冠及臀部。高光与相机俯仰会影响视觉深度。','scale-3','ref-bandai-3'),
 ('06','游戏背面帧','第六世代对战模型，WikiDex 保存的首帧；后斜投影与动作有差异，不是后正交。','xy-rear','ref-xy-rear')]
W,H=1620,285+len(rows)*322+100;im=I.new('RGB',(W,H),'#f4f4eb');dr=Draw.Draw(im);dr.rectangle((0,0,W,142),fill='#203d38')
T(im,(50,22),'003  /  妙蛙花',53,'#fff9df',True);T(im,(53,95),'VENUSAUR    /    FORM STUDY    01–06',20,'#bbd9c1',True)
T(im,(50,162),'同向轮廓配准  /  一次等比缩放到同高，底线与水平中心对齐；不镜像，不做非等比变形。',23)
T(im,(54,212),'参考：游戏 / 立绘 / 授权手办',20,'#147e70',True);T(im,(580,212),'本次建模：匹配方位渲染',20,'#aa5143',True);T(im,(1092,212),'叠图：青＝参考，珊瑚＝本模型，灰＝重合',18,'#41504a',True)
metric={}
for j,(i,title,note,ref,cam) in enumerate(rows):
 y=259+j*322;dr.line((45,y,1570,y),fill='#b4c7b9',width=2);T(im,(50,y+4),i+'   '+title,24,'#24433c',True);T(im,(430,y+9),note,17,'#596b62')
 ow,oh,hh=485,259,244;a=fixed(get(D,ref),ow,oh,hh);b=fixed(get(R,cam),ow,oh,hh);o,iou=compose(a,b)
 for x,z in [(55,a),(568,b)]:
  field=I.new('RGB',(ow,oh),'#f2f4ec');field.paste(z,(0,0),z);im.paste(field,(x,y+46))
 im.paste(o,(1080,y+46));metric[ref]={'camera':cam,'projected_silhouette_IoU':round(iou,4),'registration':'isotropic total height, aligned alpha-bbox horizontal midpoint & bottom; estimated view, not certified camera'}
T(im,(53,H-74),'计量边界  /  游戏官方未发布本项目所需的标定正、侧、背、45°正交图；上述摄影和游戏图都未被冒充标定三视。',21)
T(im,(53,H-40),'参考保留原权利；没有导入官方网格与纹理。更多原始图、元数据和渲染方位见 references/ 与 reports/。',16,'#64756e')
im.save(R/'comparison.png',optimize=True)
(P/'reports'/'overlay.json').write_text(json.dumps(metric,indent=2,ensure_ascii=False))
# Art/game sheet includes UNITE high-angle pose but does not represent neutral static vines as missing anatomy.
im=I.new('RGB',(1550,990),'#eef1e9');dr=Draw.Draw(im);dr.rectangle((0,0,1550,112),fill='#243d39');T(im,(47,17),'官方作品参考  /  游戏画面与立绘',42,'#fff6df',True);T(im,(50,75),'003     VENUSAUR     /     POSE AND MEDIUM COMPARISON',16,'#c3d7c4')
entries=[('图鉴立绘','art',D),('HOME 正前渲染','home-front',D),('建模正前略俯','ref-home',R),('X/Y 战斗画面','xy-front',D),('UNITE 官方动态形象','unite',D),('建模斜前俯视（无特效）','ref-unite',R)]
for i,(tx,n,d) in enumerate(entries):
 x=35+510*(i%3);y=136+386*(i//3);a=cropfit(get(d,n),464,305);im.paste(a,(x+(475-a.width)//2,y+(308-a.height)//2),a);T(im,(x+15,y+312),tx,24,'#28453e',True)
T(im,(49,933),'UNITE 的藤鞭为动作参考，不是永久站姿饰件；不同作品的打光、透视、口型不能作为同角正交轮廓。',21);im.save(R/'official-study.png',optimize=True)
def contact(entries,title,sub,filename,W=1510):
 cols=3 if len(entries)==6 else 2;rows=math.ceil(len(entries)/cols);w=(W-100)//cols;h=341;H=178+rows*h+45;o=I.new('RGB',(W,H),'#eef1e9');d=Draw.Draw(o);d.rectangle((0,0,W,121),fill='#203e38');T(o,(48,11),title,42,'#fff6df',True);T(o,(50,76),sub,19,'#c1d9c9')
 for i,(label,n) in enumerate(entries):
  x=46+i%cols*w;y=145+i//cols*h;a=cropfit(get(R,n),w-30,270);o.paste(a,(x+(w-a.width)//2,y+(270-a.height)//2),a);T(o,(x+14,y+276),label,23,'#324b41',True)
 o.save(R/(filename+'.png'),optimize=True)
contact([('01   正前  /  FRONT','front'),('02   正侧  /  SIDE','side'),('03   正后  /  REAR','rear'),('04   45°  /  THREE QUARTER','three-quarter')],'妙蛙花  /  标准四视图','中立姿态、正交相机  /  身高 2.000 m  /  四足结构、宽吻与背部花冠','turnaround')
contact([('Idle  ·  待机 / 眨眼','pose-idle'),('Walk  ·  交替迈步','pose-walk'),('Run  ·  前后肢推进','pose-run'),('Jump  ·  腾空','pose-jump'),('Attack  ·  前顶 / 张口','pose-attack'),('Hit  ·  回缩受击','pose-hit')],'绑定测试  /  六组动作','同一骨架，实际播放中的抽帧；各图按外框显示，腾空量及关节位移请见报告。','actions')
