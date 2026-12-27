"""Generate post-fix pose close-ups without sampling or editing official reference images."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os
D=Path(__file__).resolve().parents[1];R=D/'renders';font=os.environ.get('CJK_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def f(sz):return ImageFont.truetype(font,sz,index=2)
def draw(im,pos,t,size,col):ImageDraw.Draw(im).text(pos,t,font=f(size),fill=col)
def load(n):return Image.open(R/(n+'.png')).convert('RGBA')
W,H=1480,1260
canvas=Image.new('RGB',(W,H),'#edf0e8');d=ImageDraw.Draw(canvas);d.rectangle((0,0,W,120),fill='#22413a')
draw(canvas,(45,12),'妙蛙花  /  前叶与耳的穿插复修',42,'#fff7d8');draw(canvas,(48,80),'RUN · ATTACK · JUMP   /   原姿态实渲、局部放大     /     外观与绑定复验',19,'#c8decc')
def alpha_bounds(im):return im.getchannel('A').point(lambda x:255 if x>64 else 0).getbbox()
for i,(label,tag,note) in enumerate([('Run · 奔跑','pose-run','迈步时叶、耳仍分别随骨运动；不出现青色穿面。'),('Attack · 攻击','pose-attack','抬头张口时，完整前向叶从基部协调让开。'),('Jump · 跳跃','pose-jump','腾空同样检查头部与叶下方、耳根与头部接触。')]):
 a=load(tag);x0,y0,x1,y1=alpha_bounds(a);w=x1-x0;h=y1-y0;crop=a.crop((x0,y0,x1,y1));crop.thumbnail((490,303));y=142+i*345
 canvas.paste(crop,(47+(495-crop.width)//2,y+2),crop)
 # Expose the actual face/leaf interface; select from the original PNG, no geometry or alpha editing.
 # Uniform fit with same crop aspect ratio.
 zz=a.crop((x0,round(y0+.235*h),round(x0+.79*w),round(y0+.68*h)));fac=min(780/zz.width,264/zz.height);zz=zz.resize((round(zz.width*fac),round(zz.height*fac)),Image.Resampling.LANCZOS)
 canvas.paste(zz,(657+(780-zz.width)//2,y+23),zz);draw(canvas,(49,y+307),label,25,'#28453e');draw(canvas,(680,y+307),note,19,'#395349');d.line((47,y+340,W-45,y+340),fill='#b4c7b9',width=1)
draw(canvas,(46,H-77),'源 Blender 与新 GLB 回读：每套 190 整帧 + 184 半帧 + 中立帧；叶与头/耳/躯干/五官/上花瓣交叉数为零。',21,'#24433c')
draw(canvas,(46,H-41),'各图和局部均来自修订后同一个源工程渲染，不裁改模型。逐帧证据及源/导出哈希见 reports/clearance.json。',17,'#556f61')
canvas.save(R/'clearance-check.png',optimize=True)
