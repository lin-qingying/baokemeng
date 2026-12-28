from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json, numpy as np
R=Path(__file__).resolve().parents[1];P=R/'reports';O=R/'renders';out={};g=json.loads((R/'technical'/'地面目标与实测.json').read_text())
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def f(n):return ImageFont.truetype(font,n,index=2)
for s in ('source','cold'):
 a=json.loads((P/'运动检查'/(s+'-allframes.json')).read_text());out[s]={}
 for act in ('Idle','Walk','Run','Jump','Attack','Hit','Face'):
  rows=[i for i in a if i['action']==act];steps=[];err=0.;minimum=100.
  for row in rows:
   err=max(err,max(abs(z-h) for z,h in row['ground']));minimum=min(minimum,min(z for z,h in row['ground']))
  for p,q in zip(rows,rows[1:]):
   for j,l in enumerate('LR'):
    if abs(p['ground'][j][1])<1e-6 and abs(q['ground'][j][1])<1e-6:steps.append(float(1000*np.linalg.norm(np.array(p['plant'][l])[:2]-np.array(q['plant'][l])[:2])))
  out[s][act]={'实际支撑相邻采样段数':len(steps),'最大同段足底质心水平滑移毫米':max(steps or [0]),'最大目标脚底高度误差毫米':err*1000,'最低脚掌毫米':minimum*1000,'最大单足离地毫米':1000*max(z for i in rows for z,h in i['ground']),'双足同时离地最大毫米':max(min(x[0] for x in i['ground']) for i in rows)*1000}
(P/'足底支撑实测.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
a=json.loads((P/'运动检查/cold-allframes.json').read_text());im=Image.new('RGB',(1340,855),(241,242,241));d=ImageDraw.Draw(im);d.text((26,17),'004 / GLB 冷回读 · 左右足真实离地曲线',font=f(32),fill=(28,45,52));d.text((27,73),'每一点来自该帧整片对应足掌的最低顶点；两足分色。位于水平零线代表触地。',font=f(18),fill=(37,50,55))
for j,(ac,lab) in enumerate([('Walk','步行'),('Run','奔跑'),('Jump','跳跃')]):
 rows=[q for q in a if q['action']==ac];maxz=max(z for i in rows for z,h in i['ground'])*1000;scale=40 if j<2 else 150;x0=145;x1=1280;y0=278+j*231
 d.text((29,y0-100),lab,font=f(24),fill=(32,45,50));d.text((29,y0-58),f'{scale} mm',font=f(17),fill=(36,52,58));d.line([(x0,y0),(x1,y0)],fill=(105,115,118),width=2);d.line([(x0,y0-122),(x1,y0-122)],fill=(201,209,206),width=1)
 for k,c in enumerate([(15,132,145),(207,98,56)]):
  coords=[(x0+(x1-x0)*i/(len(rows)-1),y0-row['ground'][k][0]*1000/scale*122) for i,row in enumerate(rows)];d.line(coords,fill=c,width=3)
  for x,y in coords:d.ellipse((x-2,y-2,x+2,y+2),fill=c)
 d.text((x0,y0+10),f'第 1 帧',font=f(16),fill=(52,65,64));d.text((x1-103,y0+10),f'第 {rows[-1]["frame"]:g} 帧',font=f(16),fill=(52,65,64))
d.text((25,805),'青：左足　橙：右足　　独立世界空间的着地区间水平滑移数值见 reports/足底支撑实测.json。',font=f(18),fill=(37,50,55));im.save(O/'004-小火龙-动作足底实测轨迹.png',optimize=True)
