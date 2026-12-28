from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'renders';old=R/'references'/'首轮动态复核实图';mo=O/'动作原帧';fg='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';f=lambda sz:ImageFont.truetype(fg,sz,index=2)
img=Image.new('RGB',(1600,1110),(242,244,243));d=ImageDraw.Draw(img);d.text((26,20),'004 小火龙 / 首轮动态与本轮重建实图',font=f(36),fill=(30,50,55));d.text((27,85),'每列上、下为同动作、同帧、相对头部同角度，按画幅等比适配；不是原作相机标定。右列均为空场景冷导入 GLB。',font=f(19),fill=(54,68,69))
items=[('眨眼 · Face 07',old/'首轮单眼眨合.png',mo/'表情-07.png'),('闭唇 · Face 29',old/'首轮正斜面闭口.png',mo/'表情-29.png'),('合口近侧 · 冷回读 Face 29',old/'首轮冷读近侧闭口.png',O/'004-小火龙-GLB冷回读合口近侧.png')]
for i,(s,a,b) in enumerate(items):
 x=78+i*505;d.text((x+10,142),s,font=f(24),fill=(33,56,58))
 for j,src in enumerate((a,b)):
  im=Image.open(src).convert('RGBA');im.thumbnail((488,405),Image.Resampling.LANCZOS);img.paste(im,(round(x+(488-im.width)*.5),round(196+j*435+(405-im.height)*.5)),im)
d.text((15,370),'首轮',font=f(22),fill=(84,86,86));d.text((15,803),'新版',font=f(22),fill=(32,85,81));d.text((31,1052),'原始首轮冻结文件不动；本版保留中立造型，分别重做了实体上下睑、闭合唇颏、刚性牙槽与各动作。',font=f(20),fill=(52,68,70));img.save(O/'004-小火龙-首轮与新版动态同机位对照.png',optimize=True)
