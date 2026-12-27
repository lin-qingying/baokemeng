"""Produce the inspection plates from actual saved renders and credited reference rasters.
Pillow >=9, NumPy. No generative fill, nonuniform warping or invented missing views.
"""
from PIL import Image,ImageDraw,ImageFont,ImageOps
from pathlib import Path
import numpy as np,json,os,math
D=Path(__file__).resolve().parents[1];R=Path(os.environ.get('RENDER_DEST',D/'renders'));F=D/'references'
PAPER=(245,247,243);INK=(27,50,49);MUT=(75,99,94);LINE=(204,216,206);ACC=(26,118,103);ROSE=(224,112,137);TEAL=(41,149,151)
def font(sz,b=False):
 fn=f"/usr/share/fonts/opentype/noto/NotoSansCJK-{'Bold' if b else 'Regular'}.ttc"
 if not Path(fn).exists():fn=os.getenv('CJK_FONT','DejaVuSans.ttf')
 return ImageFont.truetype(fn,sz)
def t(im,xy,txt,sz=24,col=INK,b=False):ImageDraw.Draw(im).text(xy,txt,font=font(sz,b),fill=col,anchor='lt')
def rule(im,y,x=64,to=None):ImageDraw.Draw(im).line((x,y,to or im.width-64,y),fill=LINE,width=2)
def cap(im,x,y,n,txt):t(im,(x,y),n,18,ACC,True);t(im,(x+54,y-3),txt,26,INK,True)
def png(name,ref=False):return Image.open((F if ref else R)/name).convert('RGBA')
def trim(im):
 alpha=im.getchannel('A');bb=alpha.point(lambda x:255 if x>=40 else 0).getbbox()
 return im.crop(bb or (0,0,*im.size))
def fit(im,size,raise_size=True,trim_=True):
 if trim_:im=trim(im)
 w,h=size;k=min(w/im.width,h/im.height,100 if raise_size else 1)
 return im.resize((max(1,round(k*im.width)),max(1,round(k*im.height))),Image.Resampling.LANCZOS)
def place(can,img,box,trim_=True):
 x,y,w,h=box;i=fit(img,(w,h),trim_=trim_);can.paste(i,(round(x+(w-i.width)/2),round(y+(h-i.height)/2)),i)
def panel(im,x,y,w,h):
 ImageDraw.Draw(im).rounded_rectangle((x,y,x+w,y+h),radius=15,fill=(252,252,248),outline=LINE,width=2)
def register(ref,model,box=(270,194)):
 # Same displayed height, centred on silhouette mid-x / bottom. Uniform scale only.
 W,H=box;A,B=trim(ref),trim(model);hh=min(H-12,(W-14)/max(A.width/A.height,B.width/B.height));can=[]
 for im in (A,B):
  a=Image.new('RGBA',box);w=round(hh*im.width/im.height);h=round(hh);im=im.resize((w,h),Image.Resampling.LANCZOS);a.alpha_composite(im,((W-w)//2,H-6-h));can.append(a)
 A,B=can;aa=np.array(A.getchannel('A'))/255;bb=np.array(B.getchannel('A'))/255;ma=aa>.5;mb=bb>.5
 col=np.full((H,W,3),PAPER,dtype=float)
 for m,h in ((ma&~mb,ROSE),(mb&~ma,TEAL),(ma&mb,(123,153,143))):col[m]=h
 overlay=Image.new('RGB',box,PAPER)
 # Colour blend averages RGB over overlap, printing nonoverlap as a translucent full colour.
 aa=aa[:,:,None];bb=bb[:,:,None];qa=np.array(A)[:,:,:3];qb=np.array(B)[:,:,:3];bg=np.array(PAPER)
 ar=np.where((aa>0)&(bb>0),(qa*aa+qb*bb+bg*(2-aa-bb))/2,np.where(aa>0,qa*aa*.70+bg*(1-aa*.70),qb*bb*.70+bg*(1-bb*.70)))
 return A,B,Image.fromarray(np.clip(ar,0,255).astype('uint8')),Image.fromarray(col.astype('uint8')),float(np.count_nonzero(ma&mb)/np.count_nonzero(ma|mb))
def board():
 width=1632;c=Image.new('RGB',(width,2184),PAPER);d=ImageDraw.Draw(c)
 d.rectangle((0,0,width,144),fill=(27,64,60));t(c,(63,27),'全国图鉴   /   KANTO     •     002',22,(172,214,181),True);t(c,(64,66),'妙蛙草    IVYSAUR',52,(247,249,240),True);t(c,(1118,67),'标准形态  /  1.000 m',34,(236,241,218),True)
 cap(c,64,184,'01','主要形象依据');t(c,(816,191),'原图只作参考，未用于网格或材质。',21,MUT)
 hero=[('官方图鉴立绘','dex-art.png',1),('《Pokémon HOME》游戏渲染','home-render.png',1),('本模型 · 对应视角','home-match.png',0)]
 for j,(n,p,ref) in enumerate(hero):
  x=64+j*507;panel(c,x,233,490,385);place(c,png(p,ref),(x+23,253,444,292));t(c,(x+22,568),n,25,INK,True)
 cap(c,64,660,'02','本模型标准中立姿态');t(c,(832,665),'均为本模型，不是官方多视图。',21,MUT)
 for j,(n,p) in enumerate([('正面   0°','front'),('侧面   90°','side'),('背面   180°','back'),('斜前   45°','three-quarter')]):
  x=64+j*380;panel(c,x,709,362,242);place(c,png(p+'.png'),(x+12,722,336,177));t(c,(x+19,917),n,20,INK,True)
 cap(c,64,994,'03','实拍 / 游戏参考与模型叠图');t(c,(669,998),'按轮廓等高、水平居中；禁用非等比缩放、变形或补画。',21,MUT)
 X=[318,620,922,1224]
 for x,n in zip(X,['参考图','本模型 · 近机位','50% 彩色重影','轮廓差异']):t(c,(x+8,1060),n,22,INK,True)
 rows=[('近正面','Pokémon GO 游戏图','机位估计 +24° / +17°','go-render.png','go-match.png'),('侧面参照','万代授权手办 #2','机位估计 +80° / +7°','bandai-2.png','figure-side.png'),('背面参照','万代授权手办 #3','机位估计 +177° / +7°','bandai-3.png','figure-back.png'),('斜前参照','HOME 游戏渲染','机位估计 −42° / +5°','home-render.png','home-match.png')]
 vals={}
 for j,(label,kind,angle,p,q) in enumerate(rows):
  y=1109+j*235;rule(c,y-9);t(c,(67,y+43),label,28,INK,True);t(c,(67,y+92),kind,18,MUT);t(c,(67,y+125),angle,16,MUT)
  a,b,col,delta,score=register(png(p,True),png(q),(279,199));vals[label]=score
  for i,ph in enumerate((a,b,col,delta)):
   x=X[i];c.paste(ph,(x,y+8),ph if ph.mode=='RGBA' else None)
 rule(c,2052);t(c,(64,2078),'玫红：仅参考    青绿：仅本模型    灰绿：重合',22,ACC,True)
 t(c,(64,2125),'未取得同一官方游戏模型的标定四向正交图；手办为不同姿势，叶展差异不是镜头误差。详见 references/sources.md 与 reports/。',19,MUT)
 c.save(R/'002-ivysaur-comparison.png',optimize=True)
 return vals
def detail():
 c=Image.new('RGB',(1500,1210),PAPER);d=ImageDraw.Draw(c);d.rectangle((0,0,1500,112),fill=(27,64,60));t(c,(50,25),'002   /   参考细查',39,(245,248,239),True);t(c,(900,43),'游戏实机、出版立绘与实体参照分别标明',20,(186,221,202))
 cap(c,50,145,'A','任天堂官网实机画面 · 张嘴 / 犬齿 / 眼形')
 sc=png('ultimate-ss3.jpg',True);sm=png('official-game-face.png');place(c,sc,(52,197,657,350),False);place(c,sm,(778,197,640,350))
 t(c,(53,567),'《任天堂明星大乱斗 SPECIAL》官网图 3',22,INK,True);t(c,(778,567),'本模型 Attack · 取帧 13',22,INK,True)
 t(c,(53,608),'实机含透视、藤鞭和角色歪头；不将此画面充当轴向中立模板。',19,MUT)
 cap(c,50,679,'B','近角度的真实轮廓差异')
 for j,(kind,p,q) in enumerate([('图鉴立绘 / 斜前','dex-art.png','art-match.png'),('游戏战斗栅格 / 斜后','vxy-back.gif.png','xy-back.png'),('授权手办 / 斜前','bandai-1.png','figure-quarter.png')]):
  x=50+j*480;panel(c,x,739,456,368);a,b,mix,de,scor=register(png(p,True),png(q),(208,194));c.paste(a,(x+10,777),a);c.paste(de,(x+228,777))
  t(c,(x+16,991),kind,23,INK,True);t(c,(x+16,1035),'左：参考原图   右：实际叠合轮廓',17,MUT)
 t(c,(50,1150),'游戏栅格镜像、实机截图与授权手办均不等同于获得角色或参考图的转载授权。',18,MUT);c.save(R/'reference-details.png',optimize=True)
def motion():
 j=json.loads((D/'reports'/'verification.json').read_text());dims=json.loads((D/'reports'/'source_geometry.json').read_text())['motion_plate_projection_m'];c=Image.new('RGB',(1540,1090),PAPER);dr=ImageDraw.Draw(c);dr.rectangle((0,0,1540,120),fill=(27,64,60));t(c,(58,27),'002   /   动作与蒙皮检查',40,(243,246,235),True);t(c,(1100,48),'24 FPS  /  六段独立片段',21,(181,220,200))
 for i,(name,cn,fr,n) in enumerate([('Idle','呼吸与单次眨眼',34,49),('Walk','交替行走',9,33),('Run','奔跑离地',7,25),('Jump','起跳 / 收足',17,33),('Attack','前压 / 张嘴',13,25),('Hit','受击 / 压低',11,21)]):
  x=54+i%3*484;y=166+i//3*355;panel(c,x,y,459,335);bb=dims[name];k=185;ground=y+234
  # Same camera basis and px/m for all six test images, no per-image enlargement or vertical-centre reset.
  dr.line((x+40,ground,x+419,ground),fill=LINE,width=1);ph=trim(png('motion-'+name+'.png'));ph=ph.resize((round(k*(bb['u_max']-bb['u_min'])),round(k*(bb['h_max']-bb['h_min']))),Image.Resampling.LANCZOS);c.paste(ph,(round(x+230+k*bb['u_min']),round(ground-k*bb['h_max'])),ph);t(c,(x+18,y+264),name+'  /  '+cn,25,INK,True);t(c,(x+19,y+305),f'帧 {fr} / {n}    ·    最低点 {(0. if abs(bb["z_min"])<.00005 else bb["z_min"]):.3f} m',17,MUT)
 rule(c,920);t(c,(55,949),f"GLB 回读：{len(j['animation_reimport_comparison'])} 个采样姿势与源工程逐网格比对。四条 IK/FK 链、独立眨眼与归一化权重另有数值检查。",22,INK,True)
 t(c,(55,1001),'缩略图用于变形测试，不是游戏动作系统；完整检查结果见 reports/verification.json。',19,MUT);c.save(R/'motion-contact.png',optimize=True)
if __name__=='__main__':
 v=board();detail();motion();(D/'reports'/'overlay_metrics.json').write_text(json.dumps({'registration':'uniform height; bbox centre X + bottom anchor; no warp','metric':'binary silhouette intersection / union at 279 × 199; not a calibrated acceptance threshold','pairs':v},indent=2,ensure_ascii=False))
