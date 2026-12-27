"""V1→V2 close anatomical comparisons using actual earlier/later renders, fixed review poses.
Manual pixel landmarks, not orthographic photography or official dimensional data.
"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from math import hypot
import json
P=Path(__file__).resolve().parents[1];T=P.parent/'tmp';R=P/'reports'
# Source-space projected endpoints for skull breadth excluding horns, cranial height
# excluding horns, neck transverse cut, and top shoulder/plantar vertical scale.
# A pair may use distinct y or x (horizontal/vertical projected extent), not anatomy lengths.
DATA={
'HOME': [('references/home.png',[(173,134),(259,161)],[(190,116),(225,185)],[(241,215),(278,215)],[(252,269),(235,470)]),
         ('reports/v1-projections/home-match.webp',[(188,94),(257,116)],[(205,79),(224,138)],[(220,176),(259,176)],[(240,220),(235,414)]),
         ('../tmp/home-match.png',[(169,94),(265,140)],[(186,77),(213,155)],[(217,181),(264,181)],[(238,220),(236,411)])],
'3DS 近侧': [('references/pro/side.png',[(1,46),(36,48)],[(23,34),(12,59)],[(46,67),(73,67)],[(56,92),(70,142)]),
          ('reports/v1-projections/pro-side.webp',[(22,176),(70,177)],[(47,160),(43,187)],[(82,209),(115,209)],[(116,236),(114,344)]),
          ('../tmp/pro-side.png',[(22,185),(84,192)],[(57,163),(46,202)],[(90,218),(124,218)],[(117,234),(117,340)])],
'3DS 正面': [('references/pro/front.png',[(79,26),(106,26)],[(91,17),(92,40)],[(84,51),(103,51)],[(93,69),(94,141)]),
          ('reports/v1-projections/pro-front.webp',[(212,137),(267,137)],[(239,113),(239,155)],[(219,175),(260,175)],[(240,211),(239,411)]),
          ('../tmp/pro-front.png',[(201,153),(278,153)],[(239,118),(239,182)],[(214,194),(266,194)],[(240,209),(239,407)])]
}
COLS=['真实参考','修正前 V1','修正后 V2']
def read(n):return Image.open(P/n).convert('RGBA')
def ft(s):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',s)
im=Image.new('RGB',(1420,1120),'#f9faf6');d=ImageDraw.Draw(im)
d.rectangle((0,0,1420,88),fill='#18383c');d.text((23,8),'006  头颈与胸肩定向修订  /  LANDMARK REVIEW',font=ft(32),fill='white');d.text((25,56),'真实相机方向比较；V1、V2 骨骼摆姿与相机方位参数完全一致。仅等比裱放，手工标点。',font=ft(15),fill='#d5e4db')
res={'method':'Manual approximate projected landmarks in original pixel coordinates. H=skull projected horizontal extent without horns; Z=cranial projected vertical extent including jaws; N=horizontal neck cross section; T=projected shoulder-to-plantar vertical reference. Ratios do not correct perspective, orientation, foreshortening, pose mismatch, and 3DS image low resolution; approximately ±2–4 px reference landmarks. V1 and V2 use identical pose script and camera angle but automatically fit full silhouette; all dimensions divided by T. No claim of measured official 3D dimensions.', 'views':{}}
for ri,(view,rows) in enumerate(DATA.items()):
 y=98+ri*334;d.text((23,y),view,font=ft(24),fill='#16343a'); rec={}
 for ci,(f,H,Z,N,Te) in enumerate(rows):
  x=22+ci*466; b=read(f)
  ww=abs(H[1][0]-H[0][0]);zz=abs(Z[1][1]-Z[0][1]);nn=abs(N[1][0]-N[0][0]);ts=abs(Te[1][1]-Te[0][1])
  rec[COLS[ci]]={'file':f,'skull_extent_px':H,'cranial_height_px':Z,'neck_cut_px':N,'shoulder_floor_px':Te,'H_T':round(ww/ts,3),'Z_T':round(zz/ts,3),'N_T':round(nn/ts,3),'H_N':round(ww/nn,3)}
  # Keep the head through torso and feet, on identical visual shoulder/plantar scale.
  sc=(100 if view=='3DS 近侧' else 136)/ts;outW,outH=448,256
  cx=(H[0][0]+H[1][0]+2*Te[0][0])/4
  xmin=round(cx-outW/(2*sc)); ymin=round(Te[1][1]-(outH-8)/sc)
  cropW=round(outW/sc);cropH=round(outH/sc)
  crop=b.crop((xmin,ymin,xmin+cropW,ymin+cropH)).resize((outW,outH),Image.Resampling.BICUBIC)
  c=Image.new('RGBA',(outW,outH),'#ffffff');c.alpha_composite(crop)
  dd=ImageDraw.Draw(c)
  def rem(q):return ((q[0]-xmin)*outW/cropW,(q[1]-ymin)*outH/cropH)
  for pts,color,label in [(H,'#c52d43','H'),(Z,'#ba6b11','Z'),(N,'#007787','N'),(Te,'#6b5480','T')]:
   aa,bb=map(rem,pts)
   if label in ('H','N'):bb=(bb[0],aa[1])
   else:bb=(aa[0],bb[1])
   dd.line([aa,bb],fill=color,width=2)
   for a in (aa,bb):dd.ellipse((a[0]-3,a[1]-3,a[0]+3,a[1]+3),fill=color,outline='white')
   dd.text(((aa[0]+bb[0])/2+4,(aa[1]+bb[1])/2-17),label,font=ft(16),fill=color,stroke_width=1,stroke_fill='white')
  d.text((x+180,y+3),COLS[ci],font=ft(17),fill='#16343a')
  im.paste(c.convert('RGB'),(x,y+40));d.rectangle((x,y+40,x+outW,y+296),outline='#d9e2df',width=1)
  d.text((x+8,y+298),f'H/T {ww/ts:.3f}   Z/T {zz/ts:.3f}   N/T {nn/ts:.3f}',font=ft(16),fill='#304f54')
 res['views'][view]=rec
d.text((23,1098),'H 吻至后脑投影宽（不计角）    Z 头颌投影高    N 颈部截宽    T 肩至足底垂直投影；均非官方实测数值。',font=ft(14),fill='#304f54')
im.save(P/'renders'/'head-neck-review.webp',quality=92,method=6)
(R/'reference-proportions-v2.json').write_text(json.dumps(res,indent=2,ensure_ascii=False))
