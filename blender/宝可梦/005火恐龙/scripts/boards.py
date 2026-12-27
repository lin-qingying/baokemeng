"""Pillow/Numpy sheets from actual model render pixels and origin-preserving source pixels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,json,os,math
D=Path(__file__).resolve().parents[1];G=Path(os.environ.get('DEST',D/'.render-cache'));R=D/'renders';F=D/'references';R.mkdir(exist_ok=True)
BG='#eeefed';PAPER='#f7f6f0';INK='#25302e';MUT='#596864';LINE='#cdd1c9';GREEN='#80d3c0';RUST='#dc7959'
def font(size,bold=False):
 try:return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',size,index=2)
 except OSError:return ImageFont.truetype('DejaVuSans.ttf',size)
def txt(im,p,s,z,c=INK,b=False):ImageDraw.Draw(im).text(p,s,font=font(z,b),fill=c)
def load(p):return Image.open(p).convert('RGBA')
def crop(i):return i.crop(i.getchannel('A').point(lambda p:255 if p>16 else 0).getbbox())
def showfit(base,im,box,trim=True):
 if trim:im=crop(im)
 a,b,c,d=box;im.thumbnail((c-a,d-b),Image.Resampling.LANCZOS);base.paste(im,(a+(c-a-im.width)//2,b+(d-b-im.height)//2),im)
def head(W,H,k,title,desc):
 im=Image.new('RGB',(W,H),PAPER);d=ImageDraw.Draw(im);d.rectangle((0,0,W,125),fill=INK);d.rectangle((30,26,35,101),fill=RUST);txt(im,(52,18),k,14,GREEN,True);txt(im,(49,40),title,36,'#fffdf3',True);txt(im,(52,92),desc,15,'#dbe3db');return im
def plate(tile):out=Image.new('RGB',tile.size,BG);out.paste(tile,mask=tile.getchannel('A'));return out
def align(im,pixel=False):
 im=crop(im);height=147;nw=round(im.width*height/im.height);im=im.resize((nw,height),Image.Resampling.NEAREST if pixel else Image.Resampling.LANCZOS);m=np.asarray(im)[:,:,3]>126;feet=np.nonzero(m[int(height*.88):])[1];anc=float((feet.max()+feet.min())*.5)
 # Foot group at x=111 leaves extra space for the laterally projected tail. Both views share the identical transform rule.
 out=Image.new('RGBA',(310,158));out.alpha_composite(im,(round(125-anc),8));return out
def split_ref(row):
 im=load(F/'pmd_walk.png');return im.crop((0,row*32,24,(row+1)*32))
items=[
 ('官方图鉴立绘','日方图鉴；同姿态族，不宣称是零透视视图。','zukan','art-match',None),
 ('HOME 游戏形象','HOME 常规配色；第三方镜像保存的渲染图。','home','home-match',None),
 ('实机 · 近正面','3DS《立体图鉴 Pro》实机影像摘帧；不含背景。','pro-front','pro-front',None),
 ('实机 · 近侧面','同一游戏录制；对照时略后仰并舒展尾端，与画面姿态接近。','pro-side','pro-side',None),
 ('实机 · 前斜','同一 3DS 游戏的 14 秒前斜帧；观察头部转折和爪。','pro-quarter','pro-quarter',None),
 ('实机 · 近背面','同一 3DS 游戏的 32 秒近背帧；对照姿态降低并侧摆尾巴。','pro-back','pro-back',None),
 ('战斗 · 后斜','战斗背向低分辨率帧；独立模型抬尾、收臂对位。','xy_back','xy-back',None),
 ('授权实物 · 前侧','Bandai 实物照片；独立模型收臂、抬尾。','scale1','bandai-match',None)]
W=1302;H=217+len(items)*205+60
im=head(W,H,'NATIONAL DEX    /    0005     •     REFERENCE AUDIT','火恐龙  /  多角度实图对照','参考与模型统一投影高度，脚底对齐，以底部 12% 的支撑范围中点水平配准；不扭曲，不镜像。')
for j,(a,c) in enumerate([('参考原图','#1c786f'),('独立重建模型','#a44b34'),('实图叠合  50% + 50%',INK),('差异：青＝参考   橙＝模型',INK)]):txt(im,(27+320*j,144),a,18,c,True)
data={}
for i,(name,note,ref,mod,row) in enumerate(items):
 y=187+205*i;dr=ImageDraw.Draw(im);dr.line((20,y,W-20,y),fill=LINE);txt(im,(29,y+4),f'{i+1:02d}   '+name,17,INK,True);txt(im,(345,y+7),note,14,MUT)
 a=align(load(F/(ref+'.png')) if row is None else split_ref(row),row is not None or ref=='xy_back');b=align(load(G/(mod+'.png')))
 A=np.asarray(a)[:,:,3]>127;B=np.asarray(b)[:,:,3]>127;un=np.logical_or(A,B).sum();iou=float((A&B).sum()/un)
 dif=np.empty((*A.shape,3),'uint8');dif[:]=[237,239,233];dif[A]=[28,153,142];dif[B]=[218,119,82];dif[A&B]=[83,94,90]
 for j,tile in enumerate([plate(a),plate(b),Image.blend(plate(a),plate(b),.50),Image.fromarray(dif)]):im.paste(tile,(22+320*j,y+37))
 data[ref]={'render':mod,'intersection_over_union':round(iou,5),'source':name,'registration':'isotropic bbox height; floor; lateral centre of lowest 12% support bounds; no mirror, no deformation'}
txt(im,(28,H-69),'3DS 前、侧、前斜、近背均取自 Marriland 录制的同一图鉴转台；不是官方正交蓝图，尾火遮住的部分不补绘。',16,MUT)
txt(im,(28,H-39),'角色和原图权利归相应权利人；没有导入官方游戏网格、材质或 UV。',15,MUT)
im.quantize(colors=245,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(R/'comparison.png',optimize=True)
(D/'reports'/'overlay.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
im=head(984,870,'NATIONAL DEX    /    0005     •     NEUTRAL','火恐龙  /  标准四视图','1.100 m     ·     标准中立姿势     ·     正向 −Y     ·     同一编辑笼、骨架及材质')
for i,(key,label) in enumerate([('front','FRONT   /   正面  0°'),('side','SIDE   /   侧面  90°'),('back','BACK   /   背面  180°'),('three-quarter','THREE-QUARTER   /   斜前  45°')]):
 x=20+(i%2)*482;y=136+(i//2)*360;ImageDraw.Draw(im).rectangle((x,y,x+462,y+342),fill=BG);showfit(im,load(G/(key+'.png')),(x+12,y+8,x+452,y+298));txt(im,(x+12,y+306),label,16,INK,True)
im.save(R/'turnaround.webp',quality=89,method=5)
im=head(1176,858,'NATIONAL DEX    /    0005     •     RIG MOTION','动作验证  /  固定机位双帧','左右变步、起跳前压身与离地、开颌前挥、受击收身。相机和缩放保持不变；横线对应世界原点的投影高度。')
states={'Idle':[12,31],'Walk':[9,25],'Run':[7,19],'Jump':[7,18],'Attack':[8,18],'Hit':[10,19]}
labels={'Idle':'待机','Walk':'行走','Run':'奔跑','Jump':'跳跃','Attack':'攻击','Hit':'受击'}
for i,(n,f) in enumerate([(n,f) for n,fs in states.items() for f in fs]):
 x=17+i%4*287;y=140+i//4*237;dd=ImageDraw.Draw(im);dd.rectangle((x,y,x+275,y+225),fill=BG);tile=load(G/(n+'-'+str(f)+'.png'));tile.thumbnail((204,204));tx=x+(275-tile.width)//2;im.paste(tile,(tx,y),tile)
 # orthographic y(0): 0.5 + dot(camera target, camera up) / ortho_scale
 gy=y+int(tile.height*(.5+(.590*math.cos(math.radians(7))+.170*math.cos(math.radians(38))*math.sin(math.radians(7)))/1.53));dd.line((x+10,gy,x+262,gy),fill=LINE);txt(im,(x+12,y+197),labels[n]+'   /   '+n+'    f'+str(f),14,INK,True)
im.save(R/'motion.webp',quality=88,method=5)
im=head(1170,792,'NATIONAL DEX    /    0005     •     GAME STILL','五官和头部  /  实机近景','《朱／紫》蓝莓图鉴的游戏内图片（社区存档）与同向独立模型。左图角色正处于开口状态，不当作中立剪影测量。')
showfit(im,load(F/'sv-blueberry.jpg'),(20,136,690,482),False)
a=crop(load(G/'sv-close.png'));a=a.crop((0,0,int(a.width*.78),int(a.height*.52)));showfit(im,a,(704,141,1150,480),True)
txt(im,(25,484),'①  游戏内图鉴原画面',16,INK,True);txt(im,(710,484),'②  模型中立表情',16,INK,True)
ImageDraw.Draw(im).line((20,524,1149,524),fill=LINE)
for j,(nm,lab,desc) in enumerate([('wink','③  独立单眼闭合','blink_L = 1，右眼维持原视线。'),('strike-face','④  攻击动作开颌','运行中的 Attack / f18；可见齿尖与口内。')]):
 x=24+j*570;showfit(im,load(G/(nm+'.png')),(x,532,x+280,779),False);txt(im,(x+260,579),lab,18,INK,True);txt(im,(x+260,619),desc,13,MUT)
im.save(R/'game-detail.webp',quality=89,method=5)
