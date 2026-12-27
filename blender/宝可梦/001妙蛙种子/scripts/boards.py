"""Reproducible visual sheets. Register by uniform height and horizontal bbox centre only, never warp."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
from pathlib import Path
import json
D=Path(__file__).resolve().parents[1];R=D/'renders';F=D/'references'
NAV='#193c38';INK='#1e3834';MUT='#516d66';PAPER='#f5f5ec';WHITE='#ffffff';LIME='#cde79f';ACC='#397a66';BORDER='#d6e1d6'
ff='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def font(size,bold=False):return ImageFont.truetype(fb if bold else ff,size,index=2)
def txt(im,xy,t,size=23,bold=False,c=INK):ImageDraw.Draw(im).text(xy,t,font=font(size,bold),fill=c,stroke_width=0)
def head(im,title,subtitle,eyebrow):
 d=ImageDraw.Draw(im);d.rectangle((0,0,im.width,153),fill=NAV);txt(im,(38,14),eyebrow,17,True,LIME);txt(im,(35,40),title,47,True,WHITE);txt(im,(38,110),subtitle,19,False,'#d3e5db')
def card(im,rect):ImageDraw.Draw(im).rounded_rectangle(rect,radius=16,fill=WHITE,outline=BORDER,width=2)
def rgba(f):
 im=Image.open(f).convert('RGBA');bbox=im.getchannel('A').point(lambda x:255 if x>32 else 0).getbbox();return im.crop(bbox) if bbox else im
def centerput(im,a,box,margin=0):
 x,y,w,h=box;a=a.copy();sc=min((w-2*margin)/a.width,(h-2*margin)/a.height);a=a.resize((max(1,round(a.width*sc)),max(1,round(a.height*sc))),Image.Resampling.LANCZOS);im.paste(a,(int(x+(w-a.width)/2),int(y+(h-a.height)/2)),a)
def drawcell(im,box,f,label,sub=None):
 x,y,w,h=box;card(im,(x,y,x+w,y+h));txt(im,(x+16,y+8),label,23,True);txt(im,(x+16,y+43),sub,16,False,MUT) if sub else None
 centerput(im,rgba(f),(x+8,y+(66 if sub else 46),w-16,h-(79 if sub else 59)),1)
def normalized(f,w=360,h=240,pad=9):
 a=rgba(f);ch=h-pad*2;cw=round(a.width*ch/a.height)
 if cw>w-4:raise ValueError((f,cw,w))
 a=a.resize((cw,ch),Image.Resampling.LANCZOS);p=Image.new('RGBA',(w,h));p.alpha_composite(a,((w-cw)//2,pad));return p
def reg(f,g):
 a,b=[normalized(u) for u in [f,g]];A=np.asarray(a)[:,:,3]>120;B=np.asarray(b)[:,:,3]>120
 oa=np.asarray(a.convert('RGB'),float);ob=np.asarray(b.convert('RGB'),float);o=np.full_like(oa,250)
 # Color overlay uses actual source and model pixels in their overlap; reference-only magenta and own-only blue.
 o[A&B]=oa[A&B]*.48+ob[A&B]*.52;o[A&~B]=.64*np.array([219,104,146])+.36*oa[A&~B];o[B&~A]=.60*np.array([44,160,204])+.4*ob[B&~A]
 return Image.fromarray(np.uint8(o)),float((A&B).sum()/(A|B).sum()),A,B
def paste_reg(im,xy,f,g):
 out,iou,A,B=reg(f,g);im.paste(out,xy);return iou
def labeltxt(im,xy,t):txt(im,xy,t,17,False,MUT)
# polished canonical four-view sheet: no reference material in own-asset preview.
im=Image.new('RGB',(1280,1070),PAPER);head(im,'妙蛙种子   Bulbasaur','标准中立姿态    /    源工程实渲    /    统一正交投影    /    图鉴身高 0.700 m','NATIONAL DEX   001      ·      MODEL SHEET')
for i,(n,title,sub) in enumerate([('front','01  正面','−Y 方向 · 水平'),('three_quarter','02  前方 45°','水平偏角 45° · 俯角 10°'),('side','03  侧面','+X 方向 · 水平'),('back','04  背面','+Y 方向 · 水平')]):
 x=24+(i%2)*626;y=175+(i//2)*430;drawcell(im,(x,y,605,412),R/(n+'.png'),title,sub)
txt(im,(30,1035),'原创建模 / 官方标准形态     •     无台座、镜头、灯光或控制器进入运行时模型',18,False,MUT);im.save(R/'model_sheet.png',optimize=True)
# Reference registration board; orientation variants are documented individually.
fronts=[(R/f'front_e{i}.png',i) for i in (28,33,39) if (R/f'front_e{i}.png').exists()]
if not fronts:fronts=[(R/'pmd_front_match.png',37)]
front,angle=max(fronts,key=lambda q:reg(F/'go_front_mask.png',q[0])[1])
rears=[R/n for n in ['rear_game_match.png','rear_e160.png','rear_e151.png'] if (R/n).exists()];rear=max(rears,key=lambda q:reg(F/'xy_rear.gif',q)[1]);pairs=[
 ('正面','Pokémon GO 遭遇实机 / 闭嘴','对照为俯视透视，模型以 '+str(angle)+'° 俯角正交匹配。',F/'go_front_mask.png',front),
 ('侧面','Scale World / 授权实体摄影','同向左侧轮廓，闭嘴实物；非游戏模型正交。',F/'band2.png',R/'band_side_match.png'),
 ('背面','Scale World / 授权实体摄影','同为背面。比对种底分瓣和肩宽，不校准材质。',F/'band3.png',R/'band_back_match.png'),
 ('前斜','Pokémon HOME / 3D 渲染','同向前斜，31°为手工估计；非精确机位。',F/'home_render.png',R/'home_match.png'),
 ('背斜','XY / 战斗背面模型捕获','低分辨率游戏帧；保留原方向，未镜像参照。',F/'xy_rear.gif',rear)]
im=Image.new('RGB',(1420,1555),PAPER);head(im,'造型核对   /   五组实际轮廓叠图','同一高度、中心对齐，未单独缩放宽度。玫红＝只在参考内，蓝＝只在自建模型内，重合区为图像混合。','NATIONAL DEX   001      ·      SILHOUETTE REGISTRATION')
for x,t in [(27,'视角 / 参考类别'),(335,'已有参考'),(680,'源模型实渲'),(1054,'实际叠图')]:txt(im,(x,162),t,19,True)
metrics={}
for i,(title,source,note,f,g) in enumerate(pairs):
 y=203+i*257;card(im,(20,y,1399,y+245));txt(im,(37,y+23),f'{i+1:02d}   {title}',31,True);txt(im,(37,y+76),source.split(' / ')[0],18,True,ACC);txt(im,(37,y+101),source.split(' / ')[-1],17,False,MUT)
 for n,line in enumerate([note[:16],note[16:]]):txt(im,(37,y+150+n*25),line,15,False,MUT)
 for x,fp in [(280,f),(650,g)]:p=normalized(fp);im.paste(p,(x,y+3),p)
 iou=paste_reg(im,(1025,y+3),f,g);metrics[title]={'silhouette_iou':round(iou,4),'reference':f.name,'own':g.name}
txt(im,(30,1497),'提示：主配色和面部以 HOME 与图鉴立绘为准；授权手办、GO 闭口与 XY 不同世代只用于交叉核对。没有完整同一官方游戏正交三视图。',16,False,MUT);im.save(R/'reference_overlay.png',optimize=True)
# introduction / all three forms side by side, then own four orthogonal channels.
im=Image.new('RGB',(1480,1250),PAPER);head(im,'妙蛙种子   /   对照总览','官方立绘   ×   官方作品 3D 渲染   ×   独立制作的 Blender 模型','MODEL REVIEW     ·     BULBASAUR   /   #001')
for i,(f,t,sub) in enumerate([(F/'dex_art.png','01  官方图鉴立绘','美国官方图鉴 · 不作工程正交图'),(F/'home_render.png','02  Pokémon HOME','普通色游戏渲染 · 社区镜像图像'),(R/'home_match.png','03  独立制作','本工程 · 与 HOME 接近的前斜角')]):drawcell(im,(20+i*488,173,468,390),f,t,sub)
txt(im,(28,585),'源模型   /   四个标准检查视角',28,True)
for i,(n,t) in enumerate([('front','正面'),('side','侧面'),('back','背面'),('three_quarter','45° 前斜')]):drawcell(im,(20+i*365,641,345,292),R/(n+'.png'),t)
txt(im,(29,953),'实际叠图   /   统一高度、保留宽高比',24,True)
for i,(title,s,note,f,g) in enumerate(pairs[:4]):
 p=reg(f,g)[0];p.thumbnail((260,185));im.paste(p,(45+i*365,1002));txt(im,(36+i*365,1189),title+' · '+s.split(' / ')[0],17,True)
im.save(R/'comparison.png',optimize=True);(D/'reports'/'overlay_metrics.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False))
# All motion witness frames. Preserve screen framing rather than recentering each silhouette: true travel is visible.
poses={'Idle':(1,13,23),'Walk':(3,9,15),'Run':(3,7,11),'Jump':(5,13,21),'Attack':(5,13,19),'Hit':(3,9,13)}
im=Image.new('RGB',(1350,1610),PAPER);head(im,'动作与蒙皮   /   六类姿态检查','每行是同一动作的三个实际采样帧。固定相机和画幅，不按姿态分别缩放。','NATIONAL DEX   001      ·      DEFORMATION STUDY')
for i,(n,frs) in enumerate(poses.items()):
 y=174+i*233;card(im,(22,y,1327,y+222));txt(im,(40,y+62),n,30,True);txt(im,(43,y+111),str(i+1).zfill(2)+' / 06',18,False,MUT)
 for j,fr in enumerate(frs):
  a=Image.open(R/f'pose_{n.lower()}_{fr:02d}.png').convert('RGBA');a=a.resize((220,220),Image.Resampling.LANCZOS);x=235+j*366;im.paste(a,(x,y+2),a);txt(im,(x+209,y+174),'f'+str(fr),16,False,MUT)
txt(im,(26,1577),'绑定测试动作，并非正式游戏演出。左右眼有独立闭合控制；另见 GLB 回读蒙皮误差表。',17,False,MUT);im.save(R/'motion_sheet.png',optimize=True)
print(json.dumps(metrics,ensure_ascii=False))

# Visible PBR colour check, not a claim that the reference image publishes a fixed base-colour swatch.
masks={}
for label,fi in [('HOME',F/'home_render.png'),('MODEL',R/'home_match.png')]:
 pix=np.asarray(Image.open(fi).convert('RGBA')).astype(float);red,green,blue,alpha=pix.transpose(2,0,1)
 sel=(green>red*1.10)&(blue>red*1.12)&(alpha>235)&(green>120)
 plant=(green>red*1.15)&(green>blue*1.20)&(alpha>235)
 masks[label]={'skin_median_rgb':np.median(pix[sel,:3],axis=0).tolist(),'seed_median_rgb':np.median(pix[plant,:3],axis=0).tolist(),'skin_pixels':int(sel.sum()),'seed_pixels':int(plant.sum())}
(D/'reports'/'palette.json').write_text(json.dumps(masks,indent=2))
