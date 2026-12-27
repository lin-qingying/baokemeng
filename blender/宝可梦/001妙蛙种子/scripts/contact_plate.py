from pathlib import Path
import json,io
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parents[1];data=json.load(open(D/'reports'/'contact_patch_geometry.json'))
def panel(rec,view):
 block=rec[view];A=np.asarray(block['triangles']);c=np.asarray(block['center_m']);A=(A-c)*1000
 fig=plt.figure(figsize=(5.0,3.8),dpi=120,facecolor='#fbfbf8');ax=fig.add_subplot(111,projection='3d');ax.set_facecolor('#fbfbf8')
 ctx=(np.asarray(block['context_triangles'])-c)*1000
 if len(ctx):
  # Gray surrounding primitives are actual local triangles. Context is transparent.
  ax.add_collection3d(Poly3DCollection(ctx,facecolor='#a6bdba',edgecolor='#8aa19c',alpha=.075,linewidth=.2))
 for t,col in zip(A,('#2177bc','#dc6927')):
  ax.add_collection3d(Poly3DCollection([t],facecolor=col,edgecolor='#17303b',linewidth=1.35,alpha=.8))
 delta=block['intersection'];seg=delta.get('segment')
 if delta['type']=='interior_crossing' and seg:
  ss=(np.asarray(seg)-c)*1000;ax.plot(ss[:,0],ss[:,1],ss[:,2],color='#c60079',linewidth=4.5)
 # Two orientations: choose same angle per before/after based on original triangle planes.
 normal=np.cross(A[0,1]-A[0,0],A[0,2]-A[0,0]);normal/=max(1e-8,np.linalg.norm(normal))
 if 'camera' not in rec:
  az=np.degrees(np.arctan2(normal[1],normal[0]))+25;el=float(np.degrees(np.arcsin(normal[2]))*.55+12);rec['camera']=(az,el)
 az,el=rec['camera'];ax.view_init(elev=el,azim=az)
 if 'lim' not in rec:rec['lim']=max(4.,float(np.max(np.abs(A)))+1.7)
 lim=rec['lim']
 ax.set(xlim=(-lim,lim),ylim=(-lim,lim),zlim=(-lim,lim));ax.set_box_aspect((1,1,1));ax.set_xlabel('X (mm)',fontsize=7);ax.set_ylabel('Y (mm)',fontsize=7);ax.set_zlabel('Z (mm)',fontsize=7);ax.tick_params(labelsize=6)
 ax.set_title(f"{rec['action']} f{rec['frame']}   {view.upper()}   {delta['type']}\n{1000*delta['extent']:.3f} mm crossing extent",fontsize=10)
 fig.subplots_adjust(left=.03,right=.98,bottom=.03,top=.88)
 f=io.BytesIO();fig.savefig(f,format='png');plt.close(fig);f.seek(0);return Image.open(f).convert('RGB')
W=1330;H=175+len(data)*455;im=Image.new('RGB',(W,H),'#f4f6f1');d=ImageDraw.Draw(im)
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def txt(x,y,t,s=22,b=False,fill='#183c32'):d.text((x,y),t,font=ImageFont.truetype(fb if b else f,s,index=2),fill=fill)
d.rectangle((0,0,W,112),fill='#183b35');txt(24,10,'001 妙蛙种子 · 动态交叉面逐类证据',32,True,'white');txt(25,62,'蓝橙真实三角片、紫红内部交线。V2→V2.1同顶点阶段；最终去除退化拓扑后的全轨迹另有复验。',18,False,'#e4f0e7')
labels={'Walk':'胸腹前缘 / 颈肩','Run':'内侧腿根沟','Jump':'前肩内侧','Attack':'侧颊与前肩','Hit':'侧颊或腰胯'}
for i,rec in enumerate(data):
 y=122+i*455;d.rounded_rectangle((12,y,1318,y+444),radius=10,fill='white',outline='#d1ddd7')
 txt(25,y+8,rec.get('region',labels.get(rec['action'],rec['action']))+'   '+rec['action']+' f'+str(rec['frame']),23,True)
 txt(490,y+12,'修正前（交线真实存在）',18,True);txt(1000,y+12,'修正后',18,True)
 for x,name in ((30,'before'),(680,'after')):
  a=panel(rec,name);a.thumbnail((625,393));im.paste(a,(x+(625-a.width)//2,y+42))
txt(22,H-35,'此图为实际选中的面片局部三维投影。全轨迹源和GLB均另有逐帧窄相位扫描报告；局部视图不能替代全量检查。',17)
im.save(D/'renders'/'001-妙蛙种子-动态交叉修复局部证据.png',optimize=True)
