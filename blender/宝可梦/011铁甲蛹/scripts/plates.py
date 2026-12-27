"""Make compact review plates. Silhouettes: height-scale/centre only, no axis stretching, no recolouring
of reference pixels in colour columns; outline overlay is measured independently from render alpha."""
from pathlib import Path
from PIL import Image as I,ImageDraw as DD,ImageFont as F, ImageFilter,ImageOps
import numpy as np,json,sys,os
P=Path(__file__).resolve().parent;D=P.parent;out=D/'renders';raw=Path(os.getenv('DEST',D/'.render-cache'));refs=D/'references';out.mkdir(exist_ok=True)
fonts=['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
def font(n):return F.truetype(next(p for p in fonts if Path(p).exists()),n)
bg='#f4f4ed';ink='#193a32';muted='#51645b';dark='#19392f';lime='#bbe27d';yellow='#dbb969'
def txt(o,pos,s,px,c=ink):DD.Draw(o).text(pos,s,font=font(px),fill=c,stroke_width=0)
def crop(im):
 im=im.convert('RGBA');b=im.getchannel('A').point(lambda a:255 if a>127 else 0).getbbox();return im.crop(b)
def norm(im,H,CW=None):
 a=crop(im);w=round(H*a.width/a.height);a=a.resize((w,H),I.Resampling.LANCZOS);c=I.new('RGBA',(CW or H*2,H));c.alpha_composite(a,((c.width-w)//2,0));return c
def drawfit(o,im,box):
 x,y,w,h=box;a=crop(im);scale=min(w/a.width,h/a.height);a=a.resize((max(1,int(a.width*scale)),max(1,int(a.height*scale))),I.Resampling.LANCZOS);o.paste(a,(int(x+(w-a.width)/2),int(y+(h-a.height)/2)),a)
def card(o,box,c='#fbfcf5'):
 DD.Draw(o).rounded_rectangle(box,14,fill=c,outline='#dce2d5',width=2)
def hdr(o,n,title,sub):
 DD.Draw(o).rectangle((0,0,o.width,105),fill=dark);txt(o,(24,11),'FIELD ATLAS  /  NO. 0011     '+n,15,lime);txt(o,(24,35),title,32,'#f5f8e9');txt(o,(25,78),sub,14,'#ccdbc9')
def pct(a):return '%.1f%%'%(100*a)
def metric(r,m):
 a=np.array(r)[:,:,3]>127;b=np.array(m)[:,:,3]>127;i=(a&b).sum();u=(a|b).sum();return float(i/u),a,b
met={};cams=json.loads((D/'reports'/'matched-cameras.json').read_text())
allv=[('pro-front','近正面','3DS 分镜 06 秒'),('pro-side','近侧面','3DS 缩略图 25%'),('pro-back','近背面','3DS 分镜 04 秒'),('pro-quarter','前斜面','3DS 缩略图 75%'),('home','HOME','官方渲染 / 档案镜像'),('art','图鉴立绘','官方 Pokémon 图鉴')]
# A single board that is practical to inspect at 1:1. Every one of the six rows is a separate
# viewpoint; all source pixels remain unchanged in the reference column, no fake orthographic labels.
o=I.new('RGB',(1024,110+6*199+98),bg);hdr(o,'REFERENCE STUDY','铁甲蛹  /  原作视角对照','普通形态  ·  蛹壳无足  ·  独立网格重建  ·  薄荷线 = 本模型，金线 = 参考，重合轮廓 = 深色')
for i,(n,cn,sub) in enumerate(allv):
 y=114+i*199;card(o,(12,y,1012,y+188));ref=I.open(refs/(n+'.png'));model=I.open(raw/(n+'.png'));R=norm(ref,163,262);M=norm(model,163,262);val,a,b=metric(R,M)
 col=I.new('RGB',R.size,'#f1f2e8');rr=I.new('RGBA',R.size);rr.alpha_composite(R);base=np.array(col);rpic=np.array(R)[:,:,:3].astype(float);mpic=np.array(M)[:,:,:3].astype(float);ov=rpic*.5+mpic*.5
 base[a&b]=(ov[a&b]*.76+np.array([246,247,234])*.24).astype('uint8');base[a&~b]=(rpic[a&~b]*.38+np.array([238,206,150])*.62).astype('uint8');base[b&~a]=(mpic[b&~a]*.38+np.array([178,224,191])*.62).astype('uint8')
 aa=I.fromarray(a.astype('uint8')*255);bb=I.fromarray(b.astype('uint8')*255)
 def boundary(im):return np.array(im.filter(ImageFilter.MaxFilter(3)))>np.array(im.filter(ImageFilter.MinFilter(3)))
 ea=boundary(aa);eb=boundary(bb);base[ea]=[172,119,51];base[eb]=[47,126,103];base[ea&eb]=[43,60,45]
 o.paste(R,(192,y+18),R);o.paste(M,(445,y+18),M);o.paste(I.fromarray(base),(722,y+15));txt(o,(30,y+17),f'{i+1:02d}   '+cn,22);txt(o,(30,y+58),sub,14,muted);txt(o,(30,y+94),'轮廓 IoU   '+pct(val),15);txt(o,(30,y+123),'估算方位   %.0f°'%cams[n][0],13,muted)
 # height-normalized landmarks/check descriptors, with no hand-scaling a reference in X.
 br, bm=crop(ref),crop(model);met[n]={'source_w_over_h':round(br.width/br.height,4),'model_w_over_h':round(bm.width/bm.height,4),'height_normalized_silhouette_IoU':round(val,4),'actual_source_bbox_px':[br.width,br.height],'camera_yaw_elev_roll_deg':cams[n]}
txt(o,(23,o.height-88),'左：来源原貌（3DS 保留当时灯光）    中：同估算相机独立重建    右：同高平移，两张原图各 50% 叠合＋轮廓',17)
txt(o,(23,o.height-55),'录制 Gym Leader Draven · Nintendo 3DS《Pokédex 3D Pro》；低清边界为手工蒙版，局部下缘接近 UI。',14,muted)
txt(o,(23,o.height-31),'非标定正交图；IoU 仅衡量投影轮廓，不能代表角色或内部细节的“还原百分比”。',13,muted)
o.save(out/'011-铁甲蛹-官方多角度对照.png',optimize=True)
# Four true orthographic views.
o=I.new('RGB',(1120,524),bg);hdr(o,'ORTHOGRAPHIC','铁甲蛹  /  模型转面','同一中立姿势  ·  0.700 m  ·  正面 −Y / 上方 +Z  ·  图中无额外装饰、地台、环境或游戏接入')
for j,(n,cn,en) in enumerate([('front','正','ANTERIOR  /  0°'),('three-quarter','斜前','THREE-QUARTER  /  45°'),('side','侧','LATERAL  /  90°'),('back','背','POSTERIOR  /  180°')]):
 x=12+j*277;card(o,(x,118,x+265,503));drawfit(o,I.open(raw/(n+'.png')),(x+9,137,247,296));txt(o,(x+13,441),cn,23);txt(o,(x+14,478),en,13,muted)
o.save(out/'turnaround.webp',quality=94,method=6)
# Fixed camera so action displacements are visible and not removed by per-frame centering.
o=I.new('RGB',(960,774),bg);hdr(o,'MOTION CHECK','铁甲蛹  /  绑定检验动作','左右侧眼可独立眨眼  ·  蛹体无足，Walk / Run 指定为摇摆微蹭测试，不是游戏中的跑跳步态')
for j,(n,cn) in enumerate([('Idle','呼吸摇晃・眨眼'),('Walk','缓慢微蹭'),('Run','快节奏摆动'),('Jump','整体弹起'),('Attack','硬化收紧'),('Hit','受击偏转')]):
 x=14+(j%3)*313;y=117+(j//3)*319;card(o,(x,y,x+305,y+309));im=I.open(raw/(n+'.png')).resize((268,268),I.Resampling.LANCZOS);o.paste(im,(x+18,y+1),im);txt(o,(x+14,y+259),n.upper(),19);txt(o,(x+110,y+259),cn,16,muted)
o.save(out/'actions.webp',quality=91,method=6)
im=crop(I.open(raw/'home.png'));im.thumbnail((600,600));im.save(out/'portrait.webp',quality=95,method=6)
(D/'reports'/'silhouettes.json').write_text(json.dumps(met,ensure_ascii=False,indent=2))
