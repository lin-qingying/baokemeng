from PIL import Image,ImageOps,ImageFont,ImageDraw
from pathlib import Path
import os,glob
D=Path(__file__).resolve().parents[1];R=Path(os.getenv('VIEW_OUT',str(D/'renders'/'动作裸渲')));ft=lambda s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',s)
for ty,nm in [('颜面','008-卡咪龟-闭眼开颌实模表情'),('动作','008-卡咪龟-六类动作固定世界机位'),('足底','008-卡咪龟-步跑跳足底真实支撑'),('云尾','008-卡咪龟-双卷动态体积'),('定侧全身','008-卡咪龟-定侧全身步跑跳与战斗分解'),('收掌与受击','008-卡咪龟-收掌出击及受击反应固定侧斜近景')]:
 ps=list(R.glob(ty+'-*.png'))
 if not ps:continue
 names=[x for x in ['Idle','Walk','Run','Jump','Attack','Hit','Face'] if any(y.name.split('-')[1]==x for y in ps)];sz=204;xx=5;out=Image.new('RGB',(xx*sz+22,len(names)*(sz+26)+60),'#f2f4f5');dr=ImageDraw.Draw(out);dr.text((13,7),nm,fill='#253b46',font=ft(22));dr.text((13,38),'同组固定世界机位与比例，网格真实求值。标注为源动作帧，24 fps。',fill='#506772',font=ft(13))
 for row,n in enumerate(names):
  rr=sorted([p for p in ps if p.name.split('-')[1]==n],key=lambda p:float(p.stem.split('-')[-1]));y=59+row*(sz+26)
  for j,p in enumerate(rr):
   im=Image.open(p).convert('RGBA');im=ImageOps.contain(im,(sz,sz));bg=Image.new('RGBA',im.size,'#e4e9ee');bg.alpha_composite(im);out.paste(bg,(11+j*sz,y));dr.text((13+j*sz,y+sz),n+' | '+p.stem.split('-')[-1],fill='#32444d',font=ft(13))
 out.save(R.parent/(nm+'.png'))
