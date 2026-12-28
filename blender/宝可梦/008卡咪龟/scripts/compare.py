from PIL import Image,ImageDraw,ImageFont, ImageFilter
import numpy as np
from pathlib import Path
from scipy.ndimage import binary_erosion
D=Path(__file__).resolve().parent.parent;R=D/'renders';ref=D/'references'
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def ft(x):return ImageFont.truetype(font,x)
def tile(p,size=282,flip=False):
 a=Image.open(p).convert('RGBA');a=a.crop(a.getbbox())
 if flip:a=a.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 a.thumbnail((size-8,size-12),Image.Resampling.LANCZOS) if a.height>size-12 or a.width>size-8 else None
 # enlarge true low resolution refs using nearest-neighbour to leave actual detail readable
 sc=min((size-10)/a.width,(size-14)/a.height)
 a=a.resize((round(a.width*sc),round(a.height*sc)), Image.Resampling.NEAREST if a.height<110 else Image.Resampling.LANCZOS)
 b=Image.new('RGBA',(size,size));b.alpha_composite(a,((size-a.width)//2,size-7-a.height));return b
def panel(i):
 bg=Image.new('RGBA',i.size,'#eef1f4');bg.alpha_composite(i);return bg.convert('RGB')
def pal(refm,ours):
 A=np.array(refm)[:,:,3]>127;B=np.array(ours)[:,:,3]>127
 out=np.zeros(A.shape+(3,),dtype=np.uint8);out[:]=[239,241,244];out[A|B]=[214,216,218];out[A&~B]=[168,213,207];out[B&~A]=[243,193,143];out[A&~binary_erosion(A,iterations=1)]=[39,123,118];out[B&~binary_erosion(B,iterations=1)]=[172,89,43]
 return Image.fromarray(out)
def write(pl,name,sub):
 sz=282;pad=20;h=97+3*(sz+6)+50
 out=Image.new('RGB',(len(pl)*(sz+12)+pad*2,h),'#f8f9fa');dr=ImageDraw.Draw(out);dr.text((pad,5),name,fill='#182c38',font=ft(28));dr.text((pad,47),sub,fill='#56636d',font=ft(16))
 for i,(label,rfile,view,flip) in enumerate(pl):
  x=pad+i*(sz+12);a=tile(ref/rfile,sz,flip);b=tile(R/('008-卡咪龟-裸彩'+view+'.png'),sz)
  dr.text((x,70),label,fill='#182c38',font=ft(17))
  for j,img in enumerate((panel(a),panel(b),pal(a,b))):out.paste(img,(x,97+j*(sz+6)))
 dr.text((pad,h-34),'上：参考　中：实模　下：青色仅参考，橙色仅实模。仅对齐包围范围和足底；姿态及相机不同不等于误差为零。',fill='#344951',font=ft(15));out.save(R/(name+'.png'))
write([('3DS 近正','pro-front.png','正面',False),('3DS 斜前','pro-quarter.png','斜前',True),('3DS 近侧','pro-side.png','侧面',True),('3DS 近背','pro-back.png','背面',False)],'008-卡咪龟-官方多角度对照','同一《立体图鉴 3D Pro》公开实机录像；来源为非官方上传者。界面裁去，侧与斜前水平镜像以统一朝向，不是标定正交图。')
write([('图鉴立绘','art.png','斜前',False),('HOME 渲染存档','home.png','斜前',False),('授权实体侧面','scale2.png','侧面',False)],'008-卡咪龟-立绘与家园及实体侧面对照','官方图鉴立绘与 HOME 存档优先；授权周边实体图片仅用于耳尾与甲壳侧面交叉判断，不等同游戏模型。')
