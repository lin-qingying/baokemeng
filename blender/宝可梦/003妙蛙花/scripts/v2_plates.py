"""Chinese review plates backed by real frozen V1/V2 renders and public reference rasters.
Only isotropic scaling, cropping and alpha-mask overlays; official screenshots keep their actual backdrop.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import numpy as np,json,math,os,hashlib
D=Path(__file__).resolve().parents[1];R=D/'renders';S=D/'references';O=S/'v1-frozen-renders'
BG='#f1f3ed';INK='#263f39';MUT='#566f64';DEEP='#213d36';LIME='#d9edd3';FONT=os.environ.get('CJK_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');BOLD=os.environ.get('CJK_FONT_BOLD','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
def font(sz,b=False):return ImageFont.truetype(BOLD if b else FONT,sz,index=2)
def txt(im,x,y,t,sz=24,col=INK,b=False):ImageDraw.Draw(im).text((x,y),t,font=font(sz,b),fill=col)
def plate(w,h,title,sub):
 im=Image.new('RGB',(w,h),BG);ImageDraw.Draw(im).rectangle((0,0,w,126),fill=DEEP);txt(im,45,15,title,43,'#fff8e3',True);txt(im,49,86,sub,19,LIME,True);return im
def read(folder,n):return Image.open(folder/n).convert('RGBA')
def cut(im):
 b=im.getchannel('A').point(lambda v:255 if v>=64 else 0).getbbox()
 return im.crop(b)
def fit(im,w,h,alpha=True,nearest=False):
 a=cut(im) if alpha else im;s=min(w/a.width,h/a.height);a=a.resize((max(1,round(a.width*s)),max(1,round(a.height*s))),Image.Resampling.NEAREST if nearest else Image.Resampling.LANCZOS)
 out=Image.new('RGBA',(w,h));out.alpha_composite(a,((w-a.width)//2,(h-a.height)//2));return out
def fixed(im,w,h,H):
 a=cut(im);ss=H/a.height;a=a.resize((round(a.width*ss),H),Image.Resampling.LANCZOS);out=Image.new('RGBA',(w,h));out.alpha_composite(a,((w-a.width)//2,h-H-8));return out
def paste(dst,im,x,y):dst.paste(im,(x,y),im)
def group_common(a,b,w,h):
 aa=a.getchannel('A').point(lambda x:255 if x>32 else 0).getbbox();bb=b.getchannel('A').point(lambda x:255 if x>32 else 0).getbbox()
 m=(min(aa[0],bb[0]),min(aa[1],bb[1]),max(aa[2],bb[2]),max(aa[3],bb[3]))
 aa=a.crop(m);bb=b.crop(m);rat=min(w/aa.width,h/aa.height);wh=(round(aa.width*rat),round(aa.height*rat));res=[]
 for d in [aa,bb]:
  c=d.resize(wh,Image.Resampling.LANCZOS);im=Image.new('RGBA',(w,h));im.alpha_composite(c,((w-wh[0])//2,(h-wh[1])//2));res.append(im)
 return res
def overlay(a,b):
 aa=np.array(a.getchannel('A'))>110;bb=np.array(b.getchannel('A'))>110
 v=np.zeros((*aa.shape,3),dtype='uint8');v[:]=[238,241,233];v[aa&~bb]=[15,158,142];v[bb&~aa]=[232,111,88];v[aa&bb]=[76,101,95]
 return Image.fromarray(v),round(float(np.logical_and(aa,bb).sum()/np.logical_or(aa,bb).sum()),4)
def mask_bbox(ar):
 yy,xx=np.where(ar)
 if not len(yy):return None
 return (int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1))
def measure(im):
 a=np.array(im);alpha=a[:,:,3]>100;b=mask_bbox(alpha);x0,y0,x1,y1=b;W=x1-x0;H=y1-y0
 hsv=np.array(im.convert('RGB').convert('HSV'));h=hsv[:,:,0]/255.;s=hsv[:,:,1]/255.;v=hsv[:,:,2]/255.;Y=(np.indices(h.shape)[0]-y0)/H;X=(np.indices(h.shape)[1]-x0)/W
 ma={'leaf':alpha&(h>.20)&(h<.43)&(s>.22)&(v>.20),'petal':alpha&((h>.86)|(h<.018))&(s>.43)&(v>.34)&(Y<.45),'cyan':alpha&(h>.43)&(h<.65)&(s>.27)&(v>.19),'bark':alpha&(h>.065)&(h<.19)&(s>.31)&(v>.23)&(Y>.11)&(Y<.54)&(X>.33)&(X<.67)}
 boxes={k:mask_bbox(z) for k,z in ma.items()}
 N={k:[round((b[0]-x0)/W,4),round((b[1]-y0)/H,4),round((b[2]-x0)/W,4),round((b[3]-y0)/H,4)] for k,b in boxes.items() if b}
 out={'alpha_bbox_px':list(b),'aspect':round(W/H,4),'visible_projected_color_bounds_normalized':N}
 for k in ['leaf','petal','cyan']:
  if k in N:
   q=N[k];out[k+'_width_over_model']=round(q[2]-q[0],4)
 if 'leaf' in N:out['leaf_tip_y_over_height']=N['leaf'][3];out['leaf_upper_y_over_height']=N['leaf'][1]
 if 'bark'in N:out['visible_bark_height_over_model']=round(N['bark'][3]-N['bark'][1],4)
 return out
# True same-camera comparison; common crop and one shared scale per viewing direction.
views=[('正前','front'),('正侧','side'),('正后','rear'),('斜前45°','three-quarter')]
im=plate(1450,1600,'妙蛙花 / 形体重建 V1 与 V2','相同世界正交相机、相同目标点、正交标尺 3.55 米、相同灯光  /  没有相机偷换')
for x,label in [(96,'V1　冻结版本'),(803,'V2　重建版本')]:txt(im,x,144,label,26,INK,True)
for j,(label,n) in enumerate(views):
 y=190+j*346;aa,bb=group_common(read(O,n+'.png'),read(R,n+'.png'),650,298)
 paste(im,aa,55,y);paste(im,bb,745,y);txt(im,70,y+298,label,22,MUT,True);ImageDraw.Draw(im).line((45,y+334,1405,y+334),fill='#bfcec2',width=1)
txt(im,47,1570,'V2：连续头面与真实口腔、厚重一体躯干与足掌、深裂叶片及分瓣自绘斑纹。',20,MUT)
im.save(R/'妙蛙花_V1与V2_同机位四视图.png',optimize=True)
# Official art/HOME and authorized photo real alpha overlays. Use same exact authored camera for V1,V2.
rows=[('01 HOME 正前略俯','home-front.png','home-calibrated','公开 HOME 游戏渲染；同向正前、估计俯角21°。'),
 ('02 公式立绘','art.png','home-calibrated','官方图鉴立绘；画稿不是相机标定截图。'),
 ('03 授权立体斜前','scale-1.png','ref-bandai-1','Bandai 官方授权商品约49°；补足局部，不冒称游戏原图。'),
 ('04 授权立体侧向','scale-2.png','ref-bandai-2','同组商品约83°；口姿与静止模型有差异。'),
 ('05 授权立体正后','scale-3.png','ref-bandai-3','同组商品约180°；关注后躯体积与叶片根部。')]
W=1790;H=255+len(rows)*327+100;im=plate(W,H,'妙蛙花 / 真实参考与轮廓叠图','等比同高、水平中心及底边配准；画面没有镜像、非等比变形，青＝参考，珊瑚＝V2，灰＝重合')
for x,label in [(55,'公开参考'),(500,'V1 同向'),(945,'V2 同向'),(1390,'参考与V2实际掩膜')]:txt(im,x,155,label,23,INK,True)
metrics={}
for j,(title,ref,cam,note) in enumerate(rows):
 y=218+j*327;a=fixed(read(S,ref),410,265,243);v1=fixed(read(O,cam+'.png'),410,265,243);v2=fixed(read(R,cam+'.png'),410,265,243);ov1,i1=overlay(a,v1);ov2,i2=overlay(a,v2)
 for x,z in [(50,a),(490,v1),(930,v2)]:paste(im,z,x,y+43)
 im.paste(ov2,(1370,y+43));txt(im,54,y,title,24,INK,True);txt(im,545,y+3,note,17,MUT)
 txt(im,1390,y+294,f'轮廓交并比 V1 {i1:.3f} → V2 {i2:.3f}',15,MUT)
 ImageDraw.Draw(im).line((45,y+318,W-45,y+318),fill='#bdcabe')
 metrics[ref]={'camera':cam,'V1_iou':i1,'V2_iou':i2,'reference':measure(read(S,ref)),'V1':measure(read(O,cam+'.png')),'V2':measure(read(R,cam+'.png')),'note':note}
txt(im,54,H-75,'交并比只描述所示投影，不是官方还原百分比。实机图鉴正侧背与顶面另列，商品摄影不替代它们。',21)
txt(im,54,H-40,'不同媒体的口型、照明、俯仰各异；未修改参考画面或提取游戏模型。',17,MUT)
im.save(R/'妙蛙花_HOME与立绘及授权参考_轮廓叠图.png',optimize=True)
# Real game multiview frames: show unmodified published screenshot and matched V1/V2 cameras.
pro=[
 ('低位正前','pro-front-003s.jpg','ref-pro-front','MoRHOJNB_N4 3s','正面眼窝、宽吻和前掌；实机闭/半闭口，V1/V2中立口型另外标注。'),
 ('右侧','pro-right-side-017s.jpg','ref-pro-side','MoRHOJNB_N4 17s','侧向头、肩、腹部与宽后髋。'),
 ('正背','pro-rear-024s.jpg','ref-pro-rear','MoRHOJNB_N4 24s','同一真实录制的后视，检查背部的总宽和臀腿组合。'),
 ('左斜前','pro-left-oblique-031s.jpg','pro-calibrated-oblique','MoRHOJNB_N4 31s','约55°、10°估计机位，叶冠下方到前肩、花干及掌部。'),
 ('高俯近顶','pro-top-038s.jpg','ref-pro-top','MoRHOJNB_N4 38s','清楚显示六花瓣、每瓣宽窄分布及叶冠覆盖；不是由模型提取。')]
im=plate(1680,260+len(pro)*318+104,'妙蛙花 / Pokémon 3D Pro 实机多角','同一部公开真实 3DS 图鉴录屏 storyboard，逐帧标注视频和时间，160×90原帧；仅等比放大')
txt(im,62,151,'真正游戏画面',23,INK,True);txt(im,640,151,'V1 同向渲染',23,INK,True);txt(im,1190,151,'V2 同向渲染',23,INK,True)
for j,(label,ref,cam,src,note) in enumerate(pro):
 y=214+j*318;txt(im,53,y,label+'   /   '+src,23,INK,True);txt(im,600,y+3,note,17,MUT)
 g=fit(read(S,ref),535,246,alpha=False,nearest=True);a,b=group_common(read(O,cam+'.png'),read(R,cam+'.png'),494,247)
 for x,z in [(48,g),(606,a),(1133,b)]:paste(im,z,x,y+45)
 ImageDraw.Draw(im).line((46,y+307,1634,y+307),fill='#bfccc0')
txt(im,48,im.height-80,'https://www.youtube.com/watch?v=MoRHOJNB_N4   ·   真实帧、方向、日期来源见 references/v2-study.md。',18,MUT)
txt(im,48,im.height-42,'渲染相机在 V1/V2 中严格相同；相对实机为明确估计方位。不开口的实机帧用于轮廓，不能要求表情像素重合。',20,INK)
im.save(R/'妙蛙花_真实3D图鉴实机_多角对照.png',optimize=True)
# Matched visual closeups: normalize whole silhouette once, then crop the same region relative to body.
detail=[('五官与真实内凹口腔','home-front.png','home-calibrated',(.17,.47,.83,.96),'由上下封闭叠壳改为连续口面笼；红瞳嵌入实际眼窝，轮廓落在脸部。'),
('六叶尖裂、花瓣白斑与花干','home-front.png','home-calibrated',(0,.04,1,.67),'前中叶实际低垂，侧缘物理深缺口；六朵花瓣白斑分布分别绘制。'),
('前腿、后胯与掌','scale-2.png','ref-bandai-2',(0,.46,1,1),'新连续躯干由原创体积场生成可编辑四边形；白色趾爪座在实际足掌外表面。')]
im=plate(1580,1220,'妙蛙花 / 局部精修放大','公开参考与 V1/V2 先整体系对齐，再用同一裁切区域放大；未编辑原参考')
for x,t in [(58,'参考'),(570,'V1'),(1082,'V2')]:txt(im,x,145,t,24,INK,True)
for j,(label,ref,cam,crop,note) in enumerate(detail):
 y=199+j*328;txt(im,53,y,label,24,INK,True);txt(im,460,y+4,note,18,MUT)
 for i,(folder,n) in enumerate([(S,ref),(O,cam+'.png'),(R,cam+'.png')]):
  a=cut(read(folder,n));x0,y0,x1,y1=crop;aa=a.crop((round(x0*a.width),round(y0*a.height),round(x1*a.width),round(y1*a.height)))
  # Crop is in normalized silhouette coordinates; no per-axis image stretching.
  b=fit(aa,488,267,alpha=False);paste(im,b,47+i*514,y+45)
 ImageDraw.Draw(im).line((45,y+318,1535,y+318),fill='#c2cfc5')
im.save(R/'妙蛙花_五官叶缘及四肢_精修细节.png',optimize=True)
# Simple preview sheet, six genuine source action frames.
def montage(items,title,subtitle,name,cols):
 w=1460;rw=(w-98)//cols;rh=337;rows=math.ceil(len(items)/cols);im=plate(w,171+rows*rh+45,title,subtitle)
 for j,(label,n) in enumerate(items):
  x=45+j%cols*rw;y=157+j//cols*rh;paste(im,fit(read(R,n+'.png'),rw-22,278),x,y);txt(im,x+12,y+285,label,22,INK,True)
 im.save(R/(name+'.png'),optimize=True)
montage(views,'妙蛙花 / V2 标准四视','图鉴标准身高 2.000 m  /  低位四足主体与六片花冠及裂叶','妙蛙花_V2四视图',2)
# Action tiles retain one common camera crop/scale, so Jump height remains visible.
action_items=[('Idle 待机 / 13帧','pose-idle'),('Walk 行走 / 9帧','pose-walk'),('Run 奔跑 / 7帧','pose-run'),('Jump 腾空 / 17帧','pose-jump'),('Attack 张口 / 14帧','pose-attack'),('Hit 受击 / 9帧','pose-hit')]
raw=[read(R,n+'.png') for _,n in action_items];bounds=[x.getchannel('A').point(lambda t:255 if t>32 else 0).getbbox() for x in raw]
bbox=(max(0,min(v[0] for v in bounds)-10),max(0,min(v[1] for v in bounds)-10),min(raw[0].width,max(v[2] for v in bounds)+10),min(raw[0].height,max(v[3] for v in bounds)+10))
cw,ch=bbox[2]-bbox[0],bbox[3]-bbox[1];dw,dh=442,308;scale=min(dw/cw,dh/ch);wh=(round(cw*scale),round(ch*scale));offx=(dw-wh[0])//2;offy=(dh-wh[1])//2
im=plate(1460,930,'妙蛙花 / V2 六动作实渲','实际 source Action 抽帧，共用相机、共用裁剪与同一比例；虚线经过世界原点的投影，用于对照腾空')
ground=raw[0].height*(.5+.99*math.cos(math.radians(7))/3.55);line=round((ground-bbox[1])*scale)+offy
for j,((title,_),a) in enumerate(zip(action_items,raw)):
 x=48+j%3*465;y=148+j//3*376
 if 0<=line<dh:
  d=ImageDraw.Draw(im)
  for q in range(10,dw-10,14):d.line((x+q,y+line,x+q+7,y+line),fill='#a5b9a8',width=2)
 paste(im,a.crop(bbox).resize(wh,Image.Resampling.LANCZOS),x+offx,y+offy);txt(im,x+10,y+321,title,22,INK,True)
im.save(R/'妙蛙花_V2六动作验证.png',optimize=True)
out={'method':'Whole-subject isotropic height alignment; common exact orthographic V1/V2 camera pairs. Visible color segmentation is image-space, not hidden anatomy or actual official dimensions. Y values measure from observed silhouette top.','comparisons':metrics,
'pro_manual_landmarks_px':{'frame003 front':{'total_height':55,'leaf_width':77,'flower_width':62,'body_width':60},'frame017 side':{'total_height':55,'leaf_width':90,'flower_width':60,'body_width':80},'frame024 rear':{'total_height':56,'leaf_width':90,'flower_width':62,'body_width':72},'method':'Approximate manual landmarks ±2 px on original 160×90 storyboard. Camera angle estimates, no alpha segmentation of JPEG background. These serve as constraints, not numerical ground truth.'}}
(D/'reports'/'v2_projection_comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('HOME ratios',json.dumps(metrics['home-front.png'],ensure_ascii=False),flush=True)

# The previous rejected art candidate R10 is never treated as V1. A limited set
# of its exact same-camera true source renders evidences the second focused rebuild.
Q=S/'v2-r10-review-samples'
if Q.exists():
 im=plate(1530,1545,'妙蛙花 / 二次实体返工前后','实际同相机 R10（前次未签收）与本轮；左右各按同方向共同裁切，无改图或相机替换')
 txt(im,70,145,'前次 R10',25,INK,True);txt(im,785,145,'新实体重建',25,INK,True)
 for j,(label,cam) in enumerate([('HOME正前略俯：唇角、舌、前叶','home-calibrated'),('近侧83°：前肩、后髋、短掌','ref-bandai-2'),('正后：后腹圆体与后足','rear'),('高俯近顶：尖切与成冠宽叶','ref-pro-top')]):
  y=185+j*326;a,b=group_common(read(Q,cam+'.png'),read(R,cam+'.png'),697,272)
  paste(im,a,61,y);paste(im,b,770,y);txt(im,60,y+276,label,20,MUT,True)
  ImageDraw.Draw(im).line((51,y+306,1479,y+306),fill='#bdcabe')
 txt(im,52,1503,'资料索引：references/v2-r10-review-samples/camera-source.json；R10为真实旧渲染，不是最终模型。',18,MUT)
 im.save(R/'妙蛙花_二次实体返工前后_同机位精修.png',optimize=True)
# Same alignment computes the prior rejected R10 HOME score as a transparent baseline.
if Q.exists():
 prev=overlay(fixed(read(S,'home-front.png'),410,265,243),fixed(read(Q,'home-calibrated.png'),410,265,243))[1]
 out['previous_review_R10_home_iou']=prev
 (D/'reports'/'v2_projection_comparison.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
