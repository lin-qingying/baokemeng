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
def motion():
 j=json.loads((D/'reports'/'verification.json').read_text());dims=json.loads((D/'reports'/'source_geometry.json').read_text())['motion_plate_projection_m'];c=Image.new('RGB',(1540,1090),PAPER);dr=ImageDraw.Draw(c);dr.rectangle((0,0,1540,120),fill=(27,64,60));t(c,(58,27),'002   /   动作与蒙皮检查',40,(243,246,235),True);t(c,(1100,48),'24 FPS  /  六段独立片段',21,(181,220,200))
 for i,(name,cn,fr,n) in enumerate([('Idle','呼吸与单次眨眼',34,49),('Walk','交替行走',9,33),('Run','奔跑离地',7,25),('Jump','起跳 / 收足',17,33),('Attack','前压 / 张嘴',13,25),('Hit','受击 / 压低',11,21)]):
  x=54+i%3*484;y=166+i//3*355;panel(c,x,y,459,335);bb=dims[name];k=185;ground=y+234
  # Same camera basis and px/m for all six test images, no per-image enlargement or vertical-centre reset.
  dr.line((x+40,ground,x+419,ground),fill=LINE,width=1);ph=trim(png('motion-'+name+'.png'));ph=ph.resize((round(k*(bb['u_max']-bb['u_min'])),round(k*(bb['h_max']-bb['h_min']))),Image.Resampling.LANCZOS);c.paste(ph,(round(x+230+k*bb['u_min']),round(ground-k*bb['h_max'])),ph);t(c,(x+18,y+264),name+'  /  '+cn,25,INK,True);t(c,(x+19,y+305),f'帧 {fr} / {n}    ·    最低点 {(0. if abs(bb["z_min"])<.00005 else bb["z_min"]):.3f} m',17,MUT)
 rule(c,920);t(c,(55,949),f"GLB 回读：{len(j['animation_reimport_comparison'])} 个采样姿势与源工程逐网格比对。四条 IK/FK 链、独立眨眼与归一化权重另有数值检查。",22,INK,True)
 t(c,(55,1001),'缩略图用于变形测试，不是游戏动作系统；完整检查结果见 reports/verification.json。',19,MUT);c.save(R/'002-妙蛙草-六动作检查.png',optimize=True)
if __name__=='__main__':motion()
