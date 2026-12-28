from PIL import Image,ImageFont,ImageDraw,ImageOps
from pathlib import Path
import os
D=Path(__file__).resolve().parent.parent;P=Path(os.environ.get('VIEW_OUT',str(D/'renders')));sz=300
o=Image.new('RGB',(4*sz+20,2*sz+92),'#f0f2f4');d=ImageDraw.Draw(o);font=lambda s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',s)
d.text((12,5),'卡咪龟｜同一中立尾部的实体曲面',fill='#203340',font=font(21));d.text((12,36),'只为露出尾根，此板暂时隐藏壳与四肢。上：原材质　下：移除颜色后的灰模。各视图不修改尾部几何。',fill='#445661',font=font(14))
for x,n in enumerate(['前斜','正侧','侧后','正后']):
 d.text((9+sz*x,60),n,fill='#344851',font=font(15))
 for k,key in enumerate(['裸彩','灰模']):
  im=Image.open(P/f'008-卡咪龟-单独云尾{key}{n}.png').convert('RGBA');im=ImageOps.contain(im,(sz,sz));bg=Image.new('RGBA',im.size,'#e9edf0');bg.alpha_composite(im);o.paste(bg,(10+x*sz,82+k*sz))
o.save(P/'008-卡咪龟-云尾连续体积四色灰对照.png')
