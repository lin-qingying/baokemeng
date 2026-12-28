"""Side-by-side PNGs at identical WORLD orientation, position, projection, scale and lighting.
A second directory is rendered without reading any source .blend."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np,json
D=Path(__file__).resolve().parents[1];R=D/'renders';ft=lambda z:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',z)
def composite(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,'#e5e9ee');bg.alpha_composite(im);return bg.convert('RGB')
def sheet(src,target,out,names,labels,opening):
 sz=245;hh=60;w=3;rows=(len(names)+w-1)//w;img=Image.new('RGB',(w*(2*sz+12)+12,hh+rows*(sz+43)+12),'#f1f3f3');dr=ImageDraw.Draw(img);dr.text((12,3),out.stem,fill='#193843',font=ft(25));dr.text((12,37),opening,fill='#384e57',font=ft(15));errs={}
 for j,n in enumerate(names):
  p=src/n;q=target/n
  if not p.exists() or not q.exists():continue
  ims=[composite(y) for y in (p,q)];px=(j%w)*(2*sz+12)+8;py=hh+(j//w)*(sz+43)
  for k,im in enumerate(ims):
   img.paste(im.resize((sz,sz),Image.Resampling.LANCZOS),(px+k*sz,py));dr.text((px+k*sz+3,py+sz+1),labels[k]+' | '+n.replace('008-卡咪龟-','').removesuffix('.png'),font=ft(13),fill='#2f4852')
  aa=np.asarray(ims[0].resize((sz,sz)),float);bb=np.asarray(ims[1].resize((sz,sz)),float);errs[n]=float(abs(aa-bb).mean()/255)
 img.save(out);return errs
raw=R/'动作裸渲';cold=R/'冷GLB裸渲';raw.mkdir(exist_ok=True);cold.mkdir(exist_ok=True);names=[i.name for i in sorted(cold.glob('*.png')) if (raw/i.name).exists()]
order={'Idle':0,'Walk':1,'Run':2,'Jump':3,'Attack':4,'Hit':5,'Face':6}
for title,kinds in [('颜面',{'颜面'}),('六动作',{'动作'}),('足底与双卷',{'足底','云尾'}),('战斗与跑步侧面',{'定侧全身','收掌与受击'})]:
 li=[n for n in names if n.split('-')[0] in kinds];li.sort(key=lambda n:(n.split('-')[0],order.get(n.split('-')[1],99),float(Path(n).stem.split('-')[-1])))
 if li:sheet(raw,cold,R/('008-卡咪龟-'+title+'源与冷GLB同帧原渲对照.png'),li,['源','冷回读'],'相同世界机位与时间点：左为实际 Blender 约束/表情，右为空场景从GLB独立读回，标注为源24 fps。')
if (R/'绑定中立').exists():
 names=[i.name for i in sorted((R/'绑定中立').glob('*.png'))];sheet((R/'审定雕塑R23') if (R/'审定雕塑R23').is_dir() else R,R/'绑定中立',R/'008-卡咪龟-已审静态与绑定同机位对照.png',names,['审定静态','绑定后'],'相机位置、比例和方向不变。大云卷保留多级雕塑；牙冠末端往外避开张嘴时扫过的下唇。')
