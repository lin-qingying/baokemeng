from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
O=Path(__file__).resolve().parent.parent/'renders';W,H=1920,1030
sheet=Image.new('RGB',(W,H),'#f8f8f5');d=ImageDraw.Draw(sheet)
def font(size,bold=False):
 p='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc';return ImageFont.truetype(p,size,index=2)
mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
def txt(x,y,s,f,c='#272824'):d.text((x,y),s,font=f,fill=c,anchor='la',stroke_width=0)
def fig(n,box):
 im=Image.open(O/(n+'.png')).convert('RGBA');bb=im.getchannel('A').getbbox();im=im.crop(bb);im.thumbnail((box[2],box[3]),Image.Resampling.LANCZOS)
 xx=box[0]+(box[2]-im.width)//2; yy=box[1]+box[3]-im.height
 sheet.paste(im,(xx,yy),im)
txt(70,35,'#0025',ImageFont.truetype(mono,24),'#6c695d');txt(65,61,'皮卡丘',font(64,True));txt(279,88,'PIKACHU',ImageFont.truetype(mono,37),'#58584d')
txt(1475,75,'标准形态 · 雄性',font(27,False),'#43453b');txt(1476,117,'BLENDER   /   0.400 m',ImageFont.truetype(mono,20),'#65665e')
d.line((65,165,1855,165),fill='#c6c6ba',width=2)
# Hero panel plus three orthographic projections; each orthographic panel is displayed at the same creature height.
fig('threequarter',(55,218,594,620))
for n,cap,x in [('front','正视',703),('side','侧视',1090),('back','背视',1480)]:
 fig(n,(x,350,355,415));txt(x+10,802,cap,font(26,True))
txt(77,870,'前侧视角',font(26,True));d.line((674,217,674,876),fill='#d9d9cf',width=2)
d.line((65,941,1855,941),fill='#c6c6ba',width=2)
txt(70,959,'脚底中心为原点  ·  耳尖总高 0.400 m  ·  无形态键',font(22),'#535449')
txt(1467,962,'BLENDER   −Y / +Z',ImageFont.truetype(mono,22),'#535449')
sheet.save(O/'pikachu-views.png',optimize=True)
