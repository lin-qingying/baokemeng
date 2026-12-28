from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_erosion
D=Path(__file__).resolve().parent.parent;L=D/'renders';q=Image.open(D/'references'/'home.png').convert('RGBA');a=Image.open(L/'008-卡咪龟-HOME地标机位真实裸渲.png').convert('RGBA').resize(q.size,Image.Resampling.LANCZOS)
canvas=Image.new('RGB',(391*3+40,510),'#eff1f2');d=ImageDraw.Draw(canvas);font=lambda s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',s)
for i,(im,label) in enumerate([(q,'HOME 普通色图像档'),(a,'重建模型｜唯一刚体拟合相机')]):
 b=Image.new('RGBA',q.size,'#eff1f2');b.alpha_composite(im);canvas.paste(b.convert('RGB'),(10+i*401,44));d.text((10+i*401,8),label,font=font(20),fill='#223440')
A=np.array(q)[:,:,3]>127;B=np.array(a)[:,:,3]>127;ad=np.empty(A.shape+(3,),np.uint8);ad[:]=[239,241,242];ad[A|B]=[203,207,209];ad[A&~B]=[132,200,196];ad[B&~A]=[239,170,116];ad[A&~binary_erosion(A)]=[34,119,117];ad[B&~binary_erosion(B)]=[155,85,32];canvas.paste(Image.fromarray(ad),(812,44));d.text((812,8),'青：仅参考　橙：仅实模',font=font(20),fill='#223440')
d.text((10,485),'固定同一模型，不做分部缩放或裁框自动对齐。参考姿态与相机未知，完整标志点残差见报告。',font=font(15),fill='#485b64');canvas.save(L/'008-卡咪龟-HOME地标轮廓对照.png')
