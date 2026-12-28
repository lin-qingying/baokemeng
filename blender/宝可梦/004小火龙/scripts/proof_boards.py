from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import json
R=Path(__file__).resolve().parents[1];O=R/'renders';M=O/'动作原帧';ref=R/'references';fo='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def f(n):return ImageFont.truetype(fo,n,index=2)
def words(im,xy,s,n=19):ImageDraw.Draw(im).text(xy,s,font=f(n),fill=(32,49,62))
def bg(w,h):return Image.new('RGB',(w,h),(238,240,241))
def put(im,src,x,y,w,h,crop=False):
 p=(src.copy() if isinstance(src,Image.Image) else Image.open(src)).convert('RGBA')
 if crop:p=p.crop(p.getbbox())
 p.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(p,(round(x+(w-p.width)*.5),round(y+(h-p.height)*.5)),p)
ground=json.load(open(M/'世界地面投影.json'))
def motionpic(key):
 a=Image.open(M/key).convert('RGBA');w,h=a.size;im=Image.new('RGBA',(w,h),(241,243,242,255))
 if key in ground:
  cx,cy=ground[key];cy=int(cy*h);d=ImageDraw.Draw(im);d.line([(0,cy),(w,cy)],fill=(116,130,129,255),width=2)
 im.alpha_composite(a);return im
q=bg(1275,1360);words(q,(28,15),'004 小火龙 / 六支运动与真实支撑',32)
for i,(ac,cn,frames) in enumerate([('Idle','待机',[1,13,22]),('Walk','步行',[1,9,25]),('Run','奔跑',[3,11,19]),('Jump','跳跃',[7,17,29]),('Attack','攻击',[6,15,23]),('Hit','受击',[1,7,15])]):
 x=22+(i%2)*628;y=80+(i//2)*405;words(q,(x,y),f'{cn}  ·  {ac}',22)
 for j,fr in enumerate(frames):put(q,motionpic(f'{cn}-{fr:02d}.png'),x+j*202,y+45,210,280);words(q,(x+j*202+48,y+329),f'第 {fr} 帧',17)
 ImageDraw.Draw(q).line((x,y+379,x+600,y+379),fill=(195,201,205))
words(q,(30,1300),'固定世界机位，横线是根骨处世界地面的真实投影。移步有根运动；起跳、腾空和落地不靠跟随镜头。',18);q.save(O/'004-小火龙-六支动作与支撑对照.png')
q=bg(1490,480);words(q,(24,13),'004 / 独立眨眼、转头、合唇与张口',30)
for i,(fr,lab) in enumerate([(1,'中立'),(7,'左侧眨眼'),(15,'右侧眨眼'),(29,'近闭唇'),(41,'张口')]):
 put(q,M/f'表情-{fr:02d}.png',i*296+4,83,290,290);words(q,(i*296+39,393),f'{lab} · 第{fr}帧',18)
q.save(O/'004-小火龙-面部表情与口腔动作对照.png');q=bg(1380,520);words(q,(24,13),'004 / 从真实骨骼矩阵投影的绑定证据',30)
J=json.load(open(M/'真实姿态骨架投影.json'))
for i,key in enumerate(['待机-01.png','步行-09.png','跳跃-17.png']):
 p=Image.open(M/key).convert('RGBA').resize((399,399));li=bg(399,399);li.paste(p,(0,0),p);d=ImageDraw.Draw(li)
 for n,pts in J[key].items():
  if n.startswith(('Dental','Mouth.','Finger.','Toe.')):continue
  c=(151,59,155) if n.startswith('IK.') else (175,109,21) if n.startswith('Pole.') else (31,137,154);a,b=[(int(u*399),int(v*399)) for u,v in pts];d.line([a,b],fill=c,width=2);d.ellipse((a[0]-2,a[1]-2,a[0]+2,a[1]+2),fill=c)
 q.paste(li,(i*455+18,67));words(q,(i*455+43,468),key[:-4]+' / 主链、四肢、尾链',17)
q.save(O/'004-小火龙-骨架与控制器实测对照.png')
C=bg(1600,1110);words(C,(32,16),'004 / 小火龙  ·  同源录屏参考与严格正交检查',32);words(C,(33,71),'下两排来自同一个最终 Blender 文件，摄像机无透视，仰角均为 0°。',19)
data=[('正面 0°','pro-front-body-mask.png','正面裸渲'),('侧面 90°','pro-side-body-mask.png','侧面裸渲'),('背面 180°','pro-draven-rear-25s.jpg','背面裸渲'),('斜前 45°','pro-quarter-body-mask.png','四十五度裸渲')]
for j,(label,s,n) in enumerate(data):
 x=j*397+10;words(C,(x+18,122),label,22);a=Image.open(ref/s).convert('RGBA')
 if j==1:a=ImageOps.mirror(a)
 if j==2:a=a.crop((50,7,108,84))
 put(C,a,x,166,365,171,True);put(C,O/('004-小火龙-'+n+'.png'),x,362,365,305,True);put(C,O/('004-小火龙-灰模'+n+'.png'),x,685,365,305,True)
words(C,(33,1015),'上排：《立体图鉴 3D Pro》同源公开视频的近似方位，无官方标定镜头；背面有遮挡，斜前并非实测 45°。',17);words(C,(33,1051),'中排实际材质；下排使用同机位无色灰模。只用图像辅助观察，未导入游戏网格或材质。',17)
C.save(O/'004-小火龙-同源参考与四向正交灰彩对照.png')
