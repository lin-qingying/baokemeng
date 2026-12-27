from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
O=Path(__file__).resolve().parent.parent/'renders';R=O
im=Image.new('RGB',(1640,1310),'#f8f8f4');d=ImageDraw.Draw(im)
f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',31,index=2); h=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',43,index=2)
d.text((45,25),'精修局部 / DETAIL REVIEW',font=h,fill='#262922')
for i,(name,caption) in enumerate([('Face','五官与颌弧'),('EarRoot','双耳与头的连接'),('Forepaws','肩、前臂及趾'),('Hindpaws','足掌与趾'),('Tail','折角尾及背纹')]):
 src=Image.open(O/('detail-'+name.lower()+'.png')).convert('RGBA');src.thumbnail((505,505));x=38+(i%3)*534;y=115+(i//3)*590
 im.paste(src,(x,y),src);d.text((x+10,y+514),caption,font=f,fill='#323529')
im.save(R/'pikachu-refined-details.png',optimize=True)
im=Image.new('RGB',(1200,780),'#f8f8f4');d=ImageDraw.Draw(im)
d.text((45,20),'骨架形变实测 / POSE TEST',font=h,fill='#262922')
for i,(name,cap) in enumerate([('alert','歪头、扬臂、摆耳与尾'),('step','迈步与摆臂')]):
 src=Image.open(O/('pose-'+name+'.png')).convert('RGBA');src=src.crop(src.getbbox());src.thumbnail((540,625));x=40+i*590;y=86;im.paste(src,(x+(540-src.width)//2,y),src);d.text((x+10,716),cap,font=f,fill='#323529')
im.save(R/'pikachu-refined-poses.png',optimize=True)
