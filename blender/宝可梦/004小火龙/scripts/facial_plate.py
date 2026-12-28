from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'renders';fo='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';F=lambda n:ImageFont.truetype(fo,n,index=2)
P=Image.new('RGB',(1560,1150),(243,245,242));d=ImageDraw.Draw(P);d.text((28,20),'004 小火龙 / 实体眼睑与有厚度的闭口下颏',font=F(37),fill=(30,50,55));d.text((30,80),'全为空场景重新导入运行时 GLB 的真实动作。并非缩放眼纹，也没有把牙冠隐藏或缩小。',font=F(21),fill=(57,72,72))
for n,(key,lab) in enumerate([('左眼眨合','Face 07 · 左眼'),('右眼眨合','Face 15 · 右眼'),('双眼眨合','Idle 22 · 双眼'),('合口近侧','Face 29 · 闭口近侧'),('合口斜前','Face 29 · 闭口斜前'),('斜前裸渲','中立 · 对照')]):
 x=17+(n%3)*515;y=146+(n//3)*489;img=Image.open(O/('004-小火龙-GLB冷回读'+key+'.png')).convert('RGBA');img.thumbnail((493,425),Image.Resampling.LANCZOS);d.text((x+13,y),lab,font=F(22),fill=(38,62,66));P.paste(img,(int(x+(505-img.width)/2),int(y+40+(425-img.height)/2)),img)
P.save(O/'004-小火龙-独立冷读取眼唇动作细节对照.png',optimize=True)
