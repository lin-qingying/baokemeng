"""V3 actual references, C7/V3 fixed-camera images, overlays, and detail plates.
Set C7_DIR/V3_DIR/PROD_DIR to real renders; not a generative illustration renderer."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import json,os,math,numpy as np
P=Path(__file__).resolve().parents[1];R=P/'renders';F=P/'references'
A=Path(os.environ['C7_DIR']);B=Path(os.environ['V3_DIR']);G=Path(os.environ['PROD_DIR'])
BG='#f4f1e8'
def font(s,b=False):
 return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=2)
def txt(im,x,y,s,n=18,col='#292b32',b=False):ImageDraw.Draw(im).text((x,y),s,font=font(n,b),fill=col)
def get(path):return Image.open(path).convert('RGBA')
def crop(im):return im.crop(im.getchannel('A').point(lambda x:255 if x>72 else 0).getbbox())
def paper(a):b=Image.new('RGB',a.size,BG);b.paste(a,(0,0),a);return b
def fit(a,size,trim=False,raw=False):
 if trim:a=crop(a)
 if raw:
  f=min(size[0]/a.width,size[1]/a.height);a=a.resize((max(1,round(a.width*f)),max(1,round(a.height*f))),Image.Resampling.NEAREST if f>1 else Image.Resampling.LANCZOS)
 else:a.thumbnail(size,Image.Resampling.LANCZOS if min(a.size)>=90 else Image.Resampling.NEAREST)
 b=Image.new('RGBA',size);b.alpha_composite(a,((size[0]-a.width)//2,(size[1]-a.height)//2));return paper(b)
def reg(a,canvas,mid=None):
 a=crop(a);w,h=canvas;fac=(h-14)/a.height;sz=(round(a.width*fac),round(a.height*fac));a=a.resize(sz,Image.Resampling.NEAREST if min(a.size)<90 else Image.Resampling.LANCZOS);pix=np.array(a.getchannel('A'));ys,xs=np.where((pix>100)&(np.indices(pix.shape)[0]>a.height*.88));anchor=(xs.min()+xs.max())/2 if len(xs) else a.width/2
 out=Image.new('RGBA',canvas);x=round(w*(.5 if mid is None else mid)-anchor);out.alpha_composite(a,(x,h-a.height-6));return out
def landmarks(im):
 m=np.array(im.getchannel('A'))>101;y,x=np.where(m);base=y.min();h=y.max()-base
 lower=x[y>base+.88*h];upper=x[y<base+.35*h];support=(lower.min()+lower.max())/2
 return {'body_span_over_H':float((x.max()-x.min())/h),'top35_span_over_H':float((upper.max()-upper.min())/h),'top35_centroid_from_support_over_H':float((upper.mean()-support)/h)}
def overlap(a,b):
 am=np.array(a.getchannel('A'))>101;bm=np.array(b.getchannel('A'))>101;iou=(am&bm).sum()/(am|bm).sum()
 out=np.full((am.shape[0],am.shape[1],3),(245,241,233),dtype='uint8');out[am&~bm]=(31,154,168);out[bm&~am]=(227,100,57);out[am&bm]=(100,98,94)
 return Image.fromarray(out),float(iou)
def blend(a,b):
 out=Image.blend(paper(a),paper(b),.5)
 for im,c in [(a,'#168da3'),(b,'#b3462f')]:
  m=im.getchannel('A').point(lambda x:255 if x>101 else 0);edge=ImageChops.subtract(m,m.filter(ImageFilter.MinFilter(3)));out.paste(c,(0,0,*out.size),edge)
 return out
def title(w,h,headline,sub):
 im=Image.new('RGB',(w,h),BG);dr=ImageDraw.Draw(im);dr.rectangle((0,0,w,100),fill='#392e2c');txt(im,30,12,headline,34,'#fff9ed',True);txt(im,31,64,sub,16,'#ffd3a4');return im,dr
def png(im,name):im.quantize(colors=248,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(R/name,optimize=True)
# Locked-camera renders, no independently estimated scale or pose changes.
w=1170;h=740;im,dr=title(w,h,'004 小火龙  /  返工前后','C7 冻结返工候选与 V3 真实同机位、同尺度、同照明；中立姿态。')
for j,n in enumerate(['front','side','back','quarter']):
 x=100+j*265;txt(im,x+66,108,{'front':'正面 0°','side':'左侧 90°','back':'背面 180°','quarter':'斜前 45°'}[n],19,b=True)
 for i,folder in enumerate([A,B]):
  y=145+i*270;dr.rectangle((x,y,x+254,y+254),outline='#d7cfc0',width=1);im.paste(fit(get(folder/(n+'.png')),(253,253)),(x+1,y+1))
txt(im,22,242,'C7',28,b=True);txt(im,22,512,'V3',28,b=True);txt(im,20,697,'返工：厚肩肘腕掌与前下垂姿态，饱满腹膝胯、实形白爪、圆顶宽眼、口颌牙及更宽不等火舌。',18)
png(im,'004-小火龙-V3-返工前后对照.png')
# Authentic 3DS source photos and matched pose approximations, same-source neutral frames.
rows=[('正面','front','1J6dfNaaLT8-hq3.png','高分辨率公开 hq3；脚底靠 HUD。'),('右侧','side','1J6dfNaaLT8-hq2.png','公开 hq2；同一个角色和摄像机环绕。'),('斜前','quarter','1J6dfNaaLT8-hq1.png','公开 hq1；约 38°；非相机标定。'),('正背','back','pro-draven-rear-25s.jpg','25 秒公开 storyboard，尾焰粒子遮挡部分背部。')]
w=1430;rowh=235;im,dr=title(w,162+rowh*len(rows)+30,'004 小火龙  /  3DS 同源多角度','Gym Leader Draven · Pokémon #004: Charmander (Pokédex 3D Pro) · 游戏摄录的公开预览')
for x,text in [(28,'真实游戏截图'),(325,'C7 冻结中立'),(590,'V3 重建中立'),(855,'V3 身体叠图'),(1132,'V3 轮廓差')]:txt(im,x,116,text,20,b=True)
metrics={}
for i,(lab,n,ref,note) in enumerate(rows):
 y=154+i*rowh;dr.line((20,y,w-20,y),fill='#c6b8aa');txt(im,27,y+6,lab+'  ·  '+note,17,b=True)
 shot=get(F/ref)
 if shot.width>160:shot=shot.crop((0,44,480,316))
 else:shot=shot.resize((320,180),Image.Resampling.NEAREST)
 im.paste(fit(shot,(285,184)),(23,y+40))
 for j,folder in enumerate([A,B]):im.paste(fit(get(folder/('pro-'+n+'.png')),(253,184)),(315+j*265,y+40))
 if n!='back':
  body=reg(get(F/('pro-'+n+'-body-mask.png')),(267,184),.68 if n=='side' else None)
  av=reg(get(A/('pro-'+n+'-body.png')),(267,184),.68 if n=='side' else None)
  bv=reg(get(B/('pro-'+n+'-body.png')),(267,184),.68 if n=='side' else None)
  delta,i2=overlap(body,bv);_,i1=overlap(body,av)
  im.paste(blend(body,bv),(850,y+40));im.paste(delta,(1120,y+40));txt(im,1130,y+11,f'IoU C7 {i1:.3f} → V3 {i2:.3f}',16)
  metrics[n]={'source':ref,'camera_approx':{'front':[0,4],'side':[-90,3],'quarter':[38,4]}[n],'iou_c7_body_only':i1,'iou_v3_body_only':i2,'shape_landmarks':{'actual_reference':landmarks(get(F/('pro-'+n+'-body-mask.png'))),'C7':landmarks(get(A/('pro-'+n+'-body.png'))),'V3':landmarks(get(B/('pro-'+n+'-body.png')))},'registration':'exact pixels from rendered visible body; official photo approximate camera; isotropic height; lower 12% support bbox center; fire disabled only for body overlays'}
 else:txt(im,861,y+90,'尾焰遮挡，不制造背面轮廓。',18);txt(im,861,y+120,'参见同源 25s 与 26s 原帧。',18)
txt(im,25,im.height-28,'色差：青=实际参考身体，橙=模型；粒子火与 HUD 不计 IoU。对照参考视频为游戏画面，不是官方模型提取。',16)
png(im,'004-小火龙-V3-官方多角度对照.png')
(P/'reports'/'overlay.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False))
# Details, two other official representations with explicitly distinct pose and camera.
w=1200;im,dr=title(w,1070,'004 小火龙  /  局部校准','立绘与 HOME（镜像网站）确认识别性；3DS 游戏截图与重建的真渲染分列。')
entries=[('官方图鉴立绘',F/'dex-art.png','art-match',None),('HOME 非异色常规形态',F/'db-home.png','home-match',None),('游戏五官与嘴部',F/'1J6dfNaaLT8-hq3.png','face-detail',(193,88,280,177)),('3DS 手掌与前臂',F/'1J6dfNaaLT8-hq2.png','hand-detail',(245,170,313,216)),('3DS 尾末及粒子火',F/'1J6dfNaaLT8-hq2.png','flame-detail',(85,85,169,195)),('3DS 腿与双足',F/'1J6dfNaaLT8-hq3.png','foot-detail',(171,229,297,286))]
for i,(lab,file,n,box) in enumerate(entries):
 x=20+(i%3)*394;y=116+(i//3)*470;txt(im,x+8,y,lab,23,b=True)
 raw=get(file);raw=raw.crop(box) if box else crop(raw);m=get(G/(n+'.png'))
 # Two pictures one above one below, leave all visible; no image generation.
 im.paste(fit(raw,(370,197),not box,True),(x,y+38));txt(im,x+7,y+237,'来源参考',15);im.paste(fit(m,(370,190),False),(x,y+256));txt(im,x+7,y+447,'V3 实际渲染',15)
png(im,'004-小火龙-V3-局部细节复核.png')
# Generation comparison using original ordinary-color game assets mirrored by PokémonDB.
db=[('第1世代',F/'db-red-blue.png'),('第2世代',F/'db-gold.png'),('第3世代',F/'db-firered.png'),('第4世代',F/'db-diamond-pearl.png'),('第5世代',F/'db-black-white.png'),('第6世代',F/'db-x-y.png'),('第7世代',F/'db-lets-go-pikachu-eevee.png'),('第8世代',F/'db-sword-shield.png'),('第9世代',F/'db-scarlet-violet.png'),('HOME',F/'db-home.png'),('Bank',F/'db-bank.png'),('GO',F/'db-go.png')]
w=1140;im,dr=title(w,650,'004 小火龙  /  普通色跨代查阅','PokémonDB 游戏图像镜像；黑白初代和后续画面材质风格不同，不用于声称官方三维坐标。')
for i,(lab,f) in enumerate(db):
 x=20+(i%6)*184;y=113+(i//6)*244;im.paste(fit(get(f),(177,200),True,True),(x,y));txt(im,x+8,y+205,lab,19,b=True)
png(im,'004-小火龙-V3-历代普通色参照.png')
# Motion actual frames in a single common orientation and scale.
states={'Idle':[12,31],'Walk':[9,25],'Run':[7,18],'Jump':[7,18],'Attack':[8,17],'Hit':[10,19]}
w=1180;im,dr=title(w,810,'004 小火龙  /  六动作检查','每个动作两关键帧实渲；完整源/GLB 逐帧 BVH、自交、跨部件与足底接触见报告。')
for i,(n,f) in enumerate([(n,f) for n,fs in states.items() for f in fs]):
 x=15+(i%4)*291;y=112+(i//4)*224;im.paste(fit(get(G/(n+'-'+str(f)+'.png')),(281,190)),(x,y));txt(im,x+8,y+192,n+' / '+str(f),19,b=True)
png(im,'004-小火龙-V3-六动作检查.png')
crop(get(G/'three-quarter.png')).save(R/'三分之四视图.webp',quality=90,method=6)
# Close-up before/after plate: exact same pose, camera and scale within each column.
C7=Path(os.environ['C7_DETAILS']);V3=Path(os.environ['V3_DETAILS'])
w=1440;im,dr=title(w,825,'004 小火龙  /  二次返工局部同机位','形体真实性：同一机位尺度、同一中立姿态，C7 原候选与 V3 新候选。高光、面/脚趾/火焰均为真实几何渲染。')
for i,(n,label) in enumerate([('facefront','正面眼鼻口'),('facequarter','斜面吻与颌'),('handfront','正面厚掌与三指'),('handquarter','斜面前臂/指掌'),('footquarter','足趾原生白爪'),('flame','尾火不等舌')]):
 x=15+i*237;txt(im,x+9,115,label,17,b=True)
 for j,folder in enumerate([C7,V3]):
  y=152+j*320
  # Deliberately do not crop individual geometry; preserve identical camera framing.
  im.paste(fit(get(folder/(n+'.png')),(229,285)),(x,y));txt(im,x+10,y+290,'C7 冻结' if j==0 else 'V3 返工',16,b=True)
txt(im,26,789,'局部裁取是相机取景而非图像生成；所有手掌与躯干闭合拓扑，三指真正相连，白色爪尖为有深度的独立锥形网格。',17)
png(im,'004-小火龙-V3-局部返工前后对照.png')
