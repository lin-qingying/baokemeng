"""Render-contact sheets and genuinely registered overlays from real reference RGB/alpha and model pixels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import json,os,math,numpy as np
P=Path(__file__).resolve().parents[1];R=P/'renders';G=Path(os.getenv('DEX_RENDER_RAW',P/'.cache-render'));F=P/'references'
def font(s,b=False):
 try:return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=2)
 except OSError:return ImageFont.truetype('DejaVuSans.ttf',s)
def txt(im,x,y,s,n,col='#292b32',b=False):
 ImageDraw.Draw(im).text((x,y),s,font=font(n,b),fill=col)
def get(path):return Image.open(path).convert('RGBA')
def crop(a):
 q=a.getchannel('A').point(lambda x:255 if x>72 else 0).getbbox();return a.crop(q)
def view(a,canvas,anchor='central'):
 a=crop(a);w,h=canvas;fac=(h-14)/a.height;sz=(round(a.width*fac),round(a.height*fac));a=a.resize(sz,Image.Resampling.NEAREST if min(a.size)<90 else Image.Resampling.LANCZOS);pix=np.array(a.getchannel('A'));ys,xs=np.where((pix>100)&(np.indices(pix.shape)[0]>a.height*.88));mid=(xs.min()+xs.max())/2 if len(xs) else a.width/2
 out=Image.new('RGBA',canvas);x=round(w*(.40 if anchor=='tail' else .50)-mid);out.alpha_composite(a,(x,h-a.height-6));return out
def paper(a,color='#f4f1e8'):
 b=Image.new('RGB',a.size,color);b.paste(a,(0,0),a);return b
def residual(a,b):
 am=np.array(a.getchannel('A'))>101;bm=np.array(b.getchannel('A'))>101;im=np.full((am.shape[0],am.shape[1],3),(245,241,233),dtype='uint8');im[am&~bm]=(30,146,160);im[bm&~am]=(221,101,66);im[am&bm]=(105,103,101)
 return Image.fromarray(im),float((am&bm).sum()/(am|bm).sum())
def overlay(a,b):
 i=Image.blend(paper(a),paper(b),.5)
 for im,c in [(a,'#1e8496'),(b,'#c45134')]:
  m=im.getchannel('A').point(lambda x:255 if x>101 else 0);edge=ImageChops.subtract(m,m.filter(ImageFilter.MinFilter(3)));i.paste(c,(0,0,*i.size),edge)
 return i
rows=[('01','官方图鉴立绘','立绘透视；双臂张开，尾向右后方。','dex-art','art-match','tail'),('02','HOME  近正面','官方作品渲染 / PokéAPI 镜像；本模型同向张臂、张颌。','home','home-match','tail'),('03','X/Y  实机近正面','游戏官网公开的草地遭遇帧；分离背景，低分辨率、非标定镜头。','xy-near-front-mask','xy-game','central'),('04','正面  方向辅助','不思议迷宫正向像素帧，存档 Walk 署名 CHUNSOFT。仅查真正朝向，不以像素比例作 3D 标准。','pmd-south','front','central'),('05','斜前  授权实物','Bandai Scale World，约 51°；观察头/肩厚度、尾根和黄腹。','scale-1','figure-quarter','tail'),('06','正侧  授权实物','同组产品侧照，约 86°；肩腕比、吻部深度、尾的上扬曲线。','scale-2','figure-side','tail'),('07','正背  授权实物','同组产品背照，约 180°；尾火和脚的位置随造型姿势不同。','scale-3','figure-back','central')]
W=1230;H=238+len(rows)*210+55;im=Image.new('RGB',(W,H),'#f4f1e8');d=ImageDraw.Draw(im);d.rectangle((0,0,W,115),fill='#392e2c');txt(im,32,17,'004  /  小火龙',43,'#fff8eb',True);txt(im,35,77,'CHARMANDER     /     FORM AND SILHOUETTE',17,'#ffc78e',True)
txt(im,33,129,'实图配准：统一头顶至脚底投影高度、对齐脚底基线与下方 12% 支撑区外缘中点；不拉伸，不镜像。镜头角度为估计。',19)
for x,label,col in [(36,'参考原图','#177b88'),(350,'本次建模','#b3563b'),(650,'50% 真实叠图','#403e49'),(950,'轮廓差：青=参考  橙=模型','#4f575a')]:txt(im,x,184,label,17,col,True)
data={}
for i,(idx,name,note,ref,mod,anchor) in enumerate(rows):
 y=218+i*210;d.line((26,y,W-26,y),fill='#c4bab0');txt(im,32,y+4,idx+'  '+name,19,'#44352f',True);txt(im,312,y+8,note,14,'#5a5855')
 a=view(get(F/(ref+'.png')),(287,172),anchor);b=view(get(G/(mod+'.png')),(287,172),anchor);cc,iou=residual(a,b)
 for j,tile in enumerate([paper(a),paper(b),overlay(a,b),cc]):im.paste(tile,(26+j*300,y+33))
 data[ref]={'render':mod,'full_silhouette_iou':round(iou,4),'registration':'isotropic height; baseline; midpoint of X extrema within lower 12% support silhouette; not assumed anatomical foot centres; no warping or mirroring'}
txt(im,32,H-47,'版权归相应权利人；未导入官方游戏网格、UV 或纹理。真实游戏、立绘与授权商品差异不计为官方尺寸误差。',16,'#5b5452')
im.quantize(colors=245,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(R/'comparison.png',optimize=True)
(P/'reports'/'overlay.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
def contact(entries,title,sub,path,cols,H):
 width=1150;h=H;hg=122+math.ceil(len(entries)/cols)*h+22;out=Image.new('RGB',(width,hg),'#f4f1e8');dd=ImageDraw.Draw(out);dd.rectangle((0,0,width,96),fill='#392e2c');txt(out,25,12,title,31,'#fff6e8',True);txt(out,27,62,sub,15,'#ffcc9c');cw=(width-42)//cols
 for n,(label,fp) in enumerate(entries):
  tile=get(fp) if path=='motion.webp' else crop(get(fp));tile.thumbnail((cw-15,h-48),Image.Resampling.LANCZOS);x=21+(n%cols)*cw;y=112+(n//cols)*h;out.paste(tile,(x+(cw-tile.width)//2,y+(h-48-tile.height)//2),tile)
  if path=='motion.webp':
   groundY=y+(h-48-tile.height)//2+int(.935*tile.height);dd.line((x+10,groundY,x+cw-10,groundY),fill='#b0a18f',width=1)
  txt(out,x+12,y+h-38,label,17,'#513c33',True)
 out.save(R/path,quality=87,method=6)
contact([(l,G/(n+'.png')) for l,n in [('正面  0°','front'),('侧面  90°','side'),('背面  180°','back'),('斜前  45°','three-quarter')]],'标准中立姿态  /  四向正交','0.600 m     正面 −Y     上 +Z     标准形态，非异色', 'turnaround.webp',2,282)
states={'Idle':[12,31],'Walk':[9,25],'Run':[7,18],'Jump':[7,18],'Attack':[8,17],'Hit':[10,19]}
contact([(n+'   /   f'+str(f),G/(n+'-'+str(f)+'.png')) for n,fs in states.items() for f in fs],'形变检查  /  六动作双帧','实际约束动作采样；固定同一机位和尺度，细线标示原点地平。逐帧足底、面交与回读详见报告。','motion.webp',4,219)
contact([('Let’s Go  官网全身画面',F/'lets-go-game.jpg'),('独立重建  /  同向',G/'letsgo-match.png'),('Let’s Go  官网面部近景',F/'lets-go-face.jpg'),('本模型  /  吻部和眼',G/'face-detail.png')],'形象核对  /  正式游戏画面','官网展示中的游戏相机、景物和动作与中立模型不同。面部比较不假称精确正交套图。','game-study.webp',2,252)
crop(get(G/'three-quarter.png')).save(R/'three-quarter.webp',quality=90,method=6)
