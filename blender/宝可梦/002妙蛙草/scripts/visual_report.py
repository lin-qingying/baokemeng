"""V2.1 actual R10-vs-current visual analysis. No modified reference pixels beyond crop/uniform rescale."""
import json,math,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from collections import deque
from projected_metrics import *
from boards import PAPER,INK,MUT,ACC,ROSE,font,t,rule,panel,place
D=Path(__file__).resolve().parents[1];G=D/'reports';R=D/'renders'
read=lambda f:json.loads((G/f).read_text())
old=read('revision_prior_geometry.json');new=read('revision_current_geometry.json')
anno=read('projected_landmarks.json');H=420
labels=anno['definitions'];data=anno['images'];keys=['HOME','R10','V21'];names={'HOME':'HOME 官方参考','R10':'R10 上一候选','V21':'V2.1 精修'}
def poly(i):
 a=trim(D/files[i]);return a.resize((round(a.width*H/a.height),H),Image.Resampling.LANCZOS)
def dd(points,axis):
 (x1,y1),(x2,y2)=points;return abs(x2-x1) if axis=='x' else abs(y2-y1) if axis=='y' else math.hypot(x2-x1,y2-y1)
def eye_regions(im,entry):
 x,y,x2,y2=entry['eye_box'];a=np.asarray(im.crop((x,y,x2,y2))).astype(float);r,g,b,aa=np.moveaxis(a,-1,0)
 red=(r>g+35)&(r>b+22)&(aa>128)
 white=(r>169)&(g>169)&(b>154)&(np.maximum(np.maximum(r,g),b)-np.minimum(np.minimum(r,g),b)<53)&(aa>128)
 dark=(r<95)&(g<95)&(b<95)&(aa>128)
 colored=red|white;ys,xs=np.where(colored);xmin,xmax=int(xs.min()),int(xs.max())
 medial=(np.arange(a.shape[1])[None,:]>=xmin+.75*(xmax-xmin))
 # Isolated dark connected component seeded in the actual visible pupil.
 # A clipped old pupil cannot be treated as a complete ellipse.
 py=entry['pupil_seed'][1]-y;px=entry['pupil_seed'][0]-x
 # Screen illumination differs; use a local, seed-adaptive dark/chroma mask
 # restricted to a small pupil neighborhood, excluding dark cyan frame.
 seedrgb=np.median(a[max(0,py-2):py+3,max(0,px-2):px+3,:3].reshape(-1,3),axis=0);limit=float(max(seedrgb)+13)
 YY,XX=np.mgrid[:dark.shape[0],:dark.shape[1]]
 pupilmask=(np.maximum(np.maximum(r,g),b)<limit)&(r>=g-5)&(abs(XX-px)<=10)&(abs(YY-py)<=18)&(aa>128)
 options=[(int(yy),int(xx)) for yy,xx in zip(*np.where(pupilmask)) if abs(int(yy)-py)<=4 and abs(int(xx)-px)<=4]
 pupil=None
 if options:
  seed=min(options,key=lambda uv:(uv[0]-py)**2+(uv[1]-px)**2);Q=deque([seed]);component={seed}
  while Q:
   j,i=Q.popleft()
   for dy,dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
    yy,xx=j+dy,i+dx
    if 0<=yy<pupilmask.shape[0] and 0<=xx<pupilmask.shape[1] and pupilmask[yy,xx] and (yy,xx) not in component:component.add((yy,xx));Q.append((yy,xx))
  yy,xx=zip(*component);pw=max(xx)-min(xx)+1;ph=max(yy)-min(yy)+1
  pupil={'bbox_px':[int(pw),int(ph)],'width_over_eye_width':pw/(xmax-xmin+1),'height_over_eye_height':ph/(ys.max()-ys.min()+1),'area_px':len(component),'seed_adaptive_max_rgb':limit,'seed_rgb_median':[float(v) for v in seedrgb],'valid_complete_ellipse':not entry['pupil_top_clipped']}
 return {'white_px':int(white.sum()),'red_px':int(red.sum()),'white_share_of_red_white':float(white.sum()/(colored.sum() or 1)),'medial_quarter_white_px':int((white&medial).sum()),'medial_white_share_of_red_white':float((white&medial).sum()/(colored.sum() or 1)),'dark_px_outline_and_pupil':int(dark.sum()),'pupil_component':pupil,'pupil_top_clipped_observed':entry['pupil_top_clipped'],'box_in_420h_crop':entry['eye_box']}

samples={}
for k in keys:
 v=data[k];im=poly(k);a=np.asarray(im);res={}
 for tag,points in v['points'].items():res[tag]={'endpoints_px':points,'projected_length_px':dd(points,labels[tag]['axis']),'length_over_total_height':dd(points,labels[tag]['axis'])/H}
 x,y=v['colour_sample_px'];res['screen_skin_patch_RGB_median']=[int(z) for z in np.median(a[y-3:y+4,x-3:x+4,:3].reshape(-1,3),axis=0)]
 res['near_eye']=eye_regions(im,v);mt=np.asarray(v['mouth'],dtype=float);line=mt[0,1]+(mt[:,0]-mt[0,0])*(mt[-1,1]-mt[0,1])/(mt[-1,0]-mt[0,0])
 res['mouth_line_points_px']=v['mouth'];res['mouth_max_linear_residual_px']=float(np.max(abs(mt[:,1]-line)));res['mouth_vertical_range_px']=float(np.ptp(mt[:,1]));samples[k]=res
(G/'projected_landmark_measured.json').write_text(json.dumps({'height_px':420,'source':'actual images, manually identified near eye and mouth; ±3–6px; colour threshold screen pixels are not material albedo','samples':samples},indent=2,ensure_ascii=False))
out={k:analyze(D/p) for k,p in files.items()}
(G/'projected_metrics.json').write_text(json.dumps({'definition':'largest separated upper pink pigment component; visible green leaf pigment; normalized by actual alpha-trim height; not official part dimensions','values':out},ensure_ascii=False,indent=2))
colors={'A':(207,56,89),'B':(36,110,169),'C':(223,137,33),'D':(36,125,80),'E':(115,72,166)}
c=Image.new('RGB',(1580,930),PAPER);dr=ImageDraw.Draw(c);dr.rectangle((0,0,1580,106),fill=(27,64,60));t(c,(44,27),'002 妙蛙草 V2.1 · 比例测点',40,(245,248,240),True);t(c,(988,70),'420px 统一等高 / 非标定相机',21,(183,218,199))
for i,k in enumerate(keys):
 x=48+i*508;panel(c,x,142,490,546);im=poly(k);xx=x+(490-im.width)//2;yy=204;c.paste(im,(xx,yy),im);t(c,(x+15,160),names[k],25,INK,True)
 for tag,points in data[k]['points'].items():
  cc=colors[tag];a,b=[(xx+z[0],yy+z[1]) for z in points];dr.line([a,b],fill=cc,width=3)
  for px,py in [a,b]:dr.ellipse((px-4,py-4,px+4,py+4),fill=cc,outline='white',width=1)
  t(c,((a[0]+b[0])//2+7,(a[1]+b[1])//2-20),tag,17,cc,True)
 t(c,(x+17,644),'等比裁切、真实可见地标',17,MUT)
for i,(tag,entry) in enumerate(labels.items()):
 y=713+i*37;t(c,(51,y),tag+'  '+entry['label'],20,colors[tag],True)
 vals='　　'.join(names[k].split()[0]+' '+f'{samples[k][tag]["length_over_total_height"]:.3f}' for k in keys);t(c,(600,y),vals,18,MUT)
t(c,(47,902),'人工选点，误差 ±3–6 px；不是官方骨架或精确三维尺寸。',17,MUT)
c.save(R/'002-妙蛙草-比例测点.png',optimize=True)
# Raw eye crop and actual lip points, enlarged uniformly for readability.
c=Image.new('RGB',(1580,1080),PAPER);dr=ImageDraw.Draw(c);dr.rectangle((0,0,1580,106),fill=(27,64,60))
t(c,(44,27),'002 妙蛙草 V2.1 · 五官精修实测',40,(245,248,240),True);t(c,(1020,72),'原画面局部等比放大',20,(183,218,199))
for i,k in enumerate(keys):
 x=48+i*508;v=data[k];im=poly(k);ex,ey,ex2,ey2=v['eye_box'];panel(c,x,145,490,358);t(c,(x+17,163),names[k]+' · 近眼',25,INK,True)
 crop=im.crop((ex-5,ey-5,ex2+5,ey2+5));place(c,crop,(x+14,204,462,217),False)
 e=samples[k]['near_eye']
 t(c,(x+18,425),f'可见白 / 红白合计：{e["white_share_of_red_white"]:.1%}',19,INK,True)
 t(c,(x+18,452),f'内尖白像素：{e["medial_quarter_white_px"]}  ·  瞳孔'+('上缘截断' if e['pupil_top_clipped_observed'] else '完整椭圆'),18,MUT)
 pc=e['pupil_component'];ratio='完整椭圆不可测' if not pc or not pc['valid_complete_ellipse'] else f'黑瞳宽/眼宽 {pc["width_over_eye_width"]:.2f}，高/眼高 {pc["height_over_eye_height"]:.2f}'
 t(c,(x+18,479),ratio,16,MUT)
 panel(c,x,530,490,419);t(c,(x+17,550),names[k]+' · 鼻唇与下颏',25,INK,True)
 sx=max(0,v['mouth'][0][0]-13);sy=min(y for x,y in v['mouth'])-34;ex=min(im.width,v['mouth'][-1][0]+7);ey=min(im.height,v['points']['E'][1][1]+21)
 crop=im.crop((sx,sy,ex,ey));scale=min(454/crop.width,294/crop.height);sz=(round(crop.width*scale),round(crop.height*scale));ph=crop.resize(sz,Image.Resampling.LANCZOS);xx=x+(490-sz[0])//2;yy=591;c.paste(ph,(xx,yy),ph)
 path=[(xx+round((u-sx)*scale),yy+round((w-sy)*scale)) for u,w in v['mouth']]
 dr.line(path,fill=(244,181,72),width=3)
 for u,w in path:dr.ellipse((u-3,w-3,u+3,w+3),fill=(244,181,72),outline='white')
 t(c,(x+18,903),f'唇线人工测点最大偏离端点直线：{samples[k]["mouth_max_linear_residual_px"]:.1f}px',17,MUT)
rule(c,971,48,c.width-48)
t(c,(48,992),'白色/红色是眼框内实际屏幕像素阈值；内尖为该眼可见彩色宽度鼻端四分之一。瞳孔闭合状态和金色唇线均来自实际观察。',18,MUT)
t(c,(48,1030),'非标定参考、遮挡和照明影响数字；不把这些数值当官方材质或美术通过率。',18,MUT)
c.save(R/'002-妙蛙草-五官精修实测.png',optimize=True)
def ext(v,k):return ' × '.join(f'{x:.3f}' for x in v['regions'][k]['extents_m'])
rows=[]
for k,tag in [('head','头骨＋颌'),('jaw_weighted','下颌权重≥0.5'),('posterior_head_quarter','头后1/4区域'),('cervical_slice','颈轴向切片（躯干前段）'),('eye_L','近眼贴面'),('ear_L','近耳壳'),('bud','闭合花苞'),('bud_upper_quarter','花苞上1/4'),('thigh_Hind_L','后髋上肢权重区域'),('shank_Hind_L','后胫骨权重区域'),('foot_Fore_L','前足权重区域')]:
 rows.append(f'|{tag}|{ext(old,k)}|{ext(new,k)}|')
leaves=[]
for k,label in [('Lateral.L','左侧叶'),('Lateral.R','右侧叶'),('Axial.Fore','前叶'),('Axial.Hind','后叶')]:
 a=old['leaves'][k];b=new['leaves'][k];leaves.append(f"|{label}|{a['longitudinal_projected_span_m']:.3f} / {a['transverse_projected_span_m']:.3f} / {a['base_to_tip_pitch_deg']:+.1f}°|{b['longitudinal_projected_span_m']:.3f} / {b['transverse_projected_span_m']:.3f} / {b['base_to_tip_pitch_deg']:+.1f}°|")
pxrows=[]
for tag,v in labels.items():pxrows.append('|'+v['label']+'|'+'|'.join(f"{samples[k][tag]['projected_length_px']:.0f} / {samples[k][tag]['length_over_total_height']:.3f}" for k in keys)+'|')
eyrows=[]
for k in keys:
 e=samples[k]['near_eye'];pc=e['pupil_component'];ratio='不可作完整椭圆' if not pc or not pc['valid_complete_ellipse'] else f"{pc['width_over_eye_width']:.2f} / {pc['height_over_eye_height']:.2f}";eyrows.append(f"|{names[k]}|{e['white_share_of_red_white']:.1%}|{e['medial_quarter_white_px']}|{'截断' if e['pupil_top_clipped_observed'] else '完整'}|{ratio}|{samples[k]['mouth_max_linear_residual_px']:.1f}|")
regrows=[]
for tag in ['bud_visible','leaf_visible']:
 regrows.append('|'+('花苞可见色域宽 / 高' if tag=='bud_visible' else '叶片可见色域宽 / 高')+'|'+'|'.join(f"{out[k][tag]['w_over_height']:.3f} / {out[k][tag]['h_over_height']:.3f}" for k in ['HOME','R10','V21','V21_pose'])+'|')
contact=read('attachment_contact_gate.json');minimum={}
for clip,row in contact['pairs'].items():
 for k,item in row.items():minimum[k]=min(minimum.get(k,item['minimum']),item['minimum'])
contactrows='\n'.join(f'|{k.replace(" / "," → ")}|{v}|0|' for k,v in minimum.items())
s=f"""# 002 妙蛙草 · V2.1 美术再复核
R10 是上一候选，不是最终验收通过版；本次保持独立源工程，保留 R10 的真 Blender 同机位原始图作对照。用户指定的 PokémonDB 各代实际图像、官方图鉴、HOME 渲染以及同一《Pokédex 3D Pro》实机转台来源见 [references/sources.md](../references/sources.md)。**不从任何官方网格、动画、纹理提取数据。**

## 高价值结构返工（有真实图像依据）
- HOME 近眼局部可见：鼻端全红，外侧单条白巩膜、瞳孔完整短黑椭圆、暗色外缘连续。R10 鼻端冒出白色三角，瞳孔上侧截断。V2.1 重新定义曲面眼轮廓高低、重绘纹理与闭眼键；保留外缘白带，鼻端不再生成白三角，瞳孔不贴上缘。见实际 [五官精修实测](../renders/002-妙蛙草-五官精修实测.png)。
- 鼻梁从规则宽圆截面改成局部凸起、鼻窝实际凹陷；上唇有鼻中央抬扬及牙侧回落，角部渐收。原 R10 密集唇缘环贯通至后颊的折角改为侧后颊外表面连续分布环；下颏前部轮廓略加深但后颊横向更薄，不追加独立颏块。两犬齿通过新头表面射线定位根部，保留真实张口闭口、内唇/舌与口腔。
- 后头壳从球状突变改为向后缩窄；胸颈切面前下部拓宽/延伸到颊背，缩小侧头—肩折角。耳尖侧剖面缩薄为三角薄耳。后胯上段肌肉真实加厚、胫踝收窄，足趾小起伏加强；未改成单纯椭球拼装。
- 依据 HOME 可见花苞宽高关系和3DS闭合瓣轮廓：增加宽肩及上部折瓣体积、压钝集中尖顶为多瓣短尖，保留真实浅瓣缝以及原有8片尖萼。中立总高仍烘焙到官方1.0m。
- 各叶重新定义独立裂深、宽肩、斜切、非等间隔开口；四类不等形裂口，中心轴沿真实方向弯曲。中脉与分枝采用四个独立UV图块、疏密非周期点位，不再重复同一中脉模板；每片仍是单调横轨的连续闭合薄壳，避免R10之前深裂导致的翻面。
- 真实中立、较平展叶姿，以3DS实际同作品录像为约束；HOME 抬扬叶姿使用现有叶骨明确摆姿单独显示，并非第二套标准模型。

## 实际几何计量（中立，米，X宽 × Y深 × Z高）
从原R10和V2.1的真实评估网格，用同一脚本计算。**官方只提供总高/体重，不提供以下部件绝对长度。**
|区域|R10|V2.1|
|---|---|---|
{chr(10).join(rows)}

|叶片|R10 轴向投影长m / 横向展宽m / 骨基到尖俯仰|V2.1|
|---|---|---|
{chr(10).join(leaves)}

实际笼的口缘第5/9环站点距离（毫米，方位从鼻前转向后侧）：正前 R10 {old['lip_station_distance_m']['0']*1000:.2f} → V2.1 {new['lip_station_distance_m']['0']*1000:.2f}；90°侧颊 R10 {old['lip_station_distance_m']['90']*1000:.2f} → V2.1 {new['lip_station_distance_m']['90']*1000:.2f}。这不是“放宽口缝”：侧/后端重排成连续颊面环、正前闭合唇缘仍紧密，实机嘴角淡化；局部图同时保留真正开合动作。

## 屏幕像素与比例实测
[比例测点](../renders/002-妙蛙草-比例测点.png)：等高420px的透明轮廓裁切，人工选点±3–6px。不是物理尺寸或官方标定相机。
|测点（像素 / 总可见高度）|HOME|R10|V2.1中立|
|---|---|---|---|
{chr(10).join(pxrows)}
[五官局部](../renders/002-妙蛙草-五官精修实测.png)：实际近眼色域，不把不同游戏的光照当材质色。鼻端为眼宽鼻侧四分之一，白色与红色从实际像素阈值提取；眼框黑线与瞳孔不混作虹膜。瞳孔边界用实际中心种子附近、种子亮度自适应暗色和色差阈值限制在小局部，避免把上方深青外框错误计入黑瞳（仅近似边界，R10有截断故不作完整椭圆比）。
|图|白色占红白色域|鼻端白色像素|瞳孔上缘|黑瞳宽/眼宽 · 高/眼高|唇线点到两端直线最大偏离px|
|---|---|---|---|---|---|
{chr(10).join(eyrows)}

|实际可见色域 / 总表观高|HOME|R10中立|V2.1中立|V2.1叶骨摆姿|
|---|---|---|---|---|
{chr(10).join(regrows)}
花苞计算最大独立粉色组件，排除眼红色；叶域不同姿态遮挡影响可见百分比。不是美术通过率。

## 实际形变与接触附加门
完整工程仍有45源骨、33运行时骨、六片段、独立眼键。16个闭合结构共187帧固定三角BVH自交门与GLB回读另在 [acceptance](acceptance.md)；增加头颈与双耳根、双犬齿的刻意接触界面全187帧BVH门。
|有意皮肤交接区域|各帧最低相交三角对|完全无接触帧|
|---|---:|---:|
{contactrows}
正数说明这五处壳体始终接触，并非把有意贴合错误计作穿模，也不证明表面完美切线连续；[局部检查](../renders/002-妙蛙草-局部细节复核.png)另有实际攻击/受击颈脸侧视。专项HOME叶姿实际只移动叶网格、四叶零自交。

## 尚存视觉差异（不以门限或指标替代美术）
- HOME 的鼻唇软组织、耳内形状、近眼高度/眉弧和颏处遮挡仍有手工重建细小差异。最终外白带实测约41%（HOME约36%，R3仅29%），鼻端白像素为零但外侧白带仍略宽；瞳孔屏幕暗度也仍比HOME近黑像素浅，照明不完全相同；不为小数匹配强行再拉伸眼形。图像的嘴角阴影和参考的青色浅影不能声称完全一致；V2.1颈肩已重雕，但头、躯干仍是贴合的两个可编辑闭合壳，不宣称一体像素级无缝。
- 游戏版本的植株实际姿势和视向不同；HOME 可见下垂叶和叶冠仍有形态/角度残差。3DS近轴分镜 160×90 暗景有裁切，不能可靠量出分部米数。没有复制、补画官方轮廓或借用任何游戏资产。
- [官方多角度对照](../renders/002-妙蛙草-官方多角度对照.png)、[R10→V2.1固定机位](../renders/002-妙蛙草-返工前后对照.png) 均可独立检查。真正四轴正交原帧、关键局部原帧、实际同游戏近轴分镜已保存；非关键重复全模型高分辨率旧帧不再重复打包。源/GLB验证与实际美术仍应分别判断。本候选待独立美术复审，不自动推送或游戏接入。
"""
(G/'visual-review.md').write_text(s)
