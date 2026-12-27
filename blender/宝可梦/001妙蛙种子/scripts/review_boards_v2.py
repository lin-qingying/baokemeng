"""Actual reference + cold-open V1/V2 render comparisons. Never warp or relabel provenance."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,json
D=Path(__file__).resolve().parents[1];R=D/'renders';F=D/'references';V=F/'revision_v2'
fontf='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fontb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def tx(im,xy,t,s=19,b=False,c='#183b35'):
 ImageDraw.Draw(im).text(xy,t,font=ImageFont.truetype(fontb if b else fontf,s,index=2),fill=c)
def card(im,box):
 ImageDraw.Draw(im).rounded_rectangle(box,10,fill='white',outline='#cddbd6')
def header(im,title,sub):
 ImageDraw.Draw(im).rectangle((0,0,im.width,105),fill='#183b35');tx(im,(26,8),title,36,True,'#f0f9f0');tx(im,(28,61),sub,17,False,'#d4e8da')
def alpha(p):
 p=Path(p)
 if not p.exists() and p.suffix=='.png':p=p.with_suffix('.webp')
 return Image.open(p).convert('RGBA')
def crop(a):
 bb=a.getchannel('A').point(lambda q:255 if q>120 else 0).getbbox();return a.crop(bb) if bb else a
def place(im,a,box):
 x,y,w,h=box;scale=min(w/a.width,h/a.height);a=a.resize((max(1,round(a.width*scale)),max(1,round(a.height*scale))),Image.Resampling.LANCZOS);im.paste(a,(x+(w-a.width)//2,y+(h-a.height)//2),a)
def cell(im,p,box,label,sub=None,full=False):
 x,y,w,h=box;card(im,(x,y,x+w,y+h));tx(im,(x+11,y+6),label,19,True)
 if sub:tx(im,(x+11,y+32),sub,14)
 a=alpha(p);place(im,a if full else crop(a),(x+5,y+(58 if sub else 34),w-10,h-(64 if sub else 40)))
def normalized(p,w=340,h=235,target_h=None):
 a=crop(alpha(p));H=target_h or min(h-12,int((w-6)*a.height/a.width));s=H/a.height;neww=round(a.width*s)
 a=a.resize((neww,H),Image.Resampling.LANCZOS);b=Image.new('RGBA',(w,h));b.alpha_composite(a,((w-a.width)//2,(h-a.height)//2));return b
def overlay(f,g,target_h):
 a,b=normalized(f,target_h=target_h),normalized(g,target_h=target_h);A=np.array(a);B=np.array(b);aa=A[:,:,3]>120;bb=B[:,:,3]>120;c=np.full(A.shape[:2]+(3,),247,dtype=float)
 c[aa&bb]=(A[aa&bb,:3]*.5+B[aa&bb,:3]*.5);c[aa&~bb]=.25*A[aa&~bb,:3]+.75*np.array([214,87,140]);c[bb&~aa]=.25*B[bb&~aa,:3]+.75*np.array([46,145,198])
 return Image.fromarray(c.clip(0,255).astype('uint8')),float((aa&bb).sum()/(aa|bb).sum())
pairs=[('近正','pro-front.png','pro_front_match','5秒；闭口；足缘局部被UI挡','近正 -5°/5°'),
       ('近侧','pro-side.png','pro_side_match','8秒；右侧；树背景压暗','近侧 -92°/-2°'),
       ('近背','pro-rear.png','pro_rear_match','11秒；低位仰角；上下被UI裁','近背 180°/-48°'),
       ('前斜','pro-quarter.png','pro_quarter_match','75%公开预览；闭口','前斜 -34°/8°'),
       ('HOME','home_render.png','audit_home','普通色公开渲染；非游戏正交','前斜31°/6°')]
# Main comparison includes actual current source four orthogonal check views plus same-game close views.
im=Image.new('RGB',(1340,1550),'#f5f5ef');header(im,'001 妙蛙种子   ·   V2.1 紧凑精修 · 官方多角度对照','3DS同作品截图（真实画面）与重建模型；相机为手工估计，3DS黄昏照明并非配色基准。')
for i,(t,p,match,noteref,angle) in enumerate(pairs):
 y=120+i*250;card(im,(14,y,1326,y+238));tx(im,(27,y+9),t,25,True)
 tx(im,(28,y+47),noteref[:14],15);tx(im,(28,y+68),noteref[14:],15);tx(im,(28,y+101),angle,15)
 # actual source RGB alpha, Old/new at exactly same angle. 
 for x,fp,label in ((222,F/p,'实际作品图'),(588,V/(match+'.webp'),'V2 上次候选'),(954,R/(match+'.png'),'V2.1 精修后')):
  tx(im,(x+8,y+4),label,15,True);place(im,crop(alpha(fp)),(x+5,y+28,350,204))
tx(im,(24,1380),'官方立绘',23,True);place(im,crop(alpha(F/'dex_art.png')),(29,1411,194,122))
for i,(n,label) in enumerate([('front','正面'),('side','侧面'),('back','背面'),('three_quarter','45°')]):
 x=241+i*270;tx(im,(x+10,1377),label,18,True);place(im,crop(alpha(R/(n+'.png'))),(x,1406,256,132))
im.save(R/'001-妙蛙种子-官方多角度对照.png',optimize=True)
# Crop exact identical pre/post audit view regions; same camera, scale, lighting and unaltered RGB.
im=Image.new('RGB',(1340,1420),'#f5f5ef');header(im,'001 妙蛙种子   ·   美术返工前后细节','V2与V2.1同镜头同画幅真实渲染；官方HOME方向近似，3DS相位与光照有差别。')
for i,(name,label,note) in enumerate([('audit_home','整身与前肢','短身宽体、吻面下沉，减少直柱般露腿'),('audit_face','脸颊/眼睛/口角','眼白内尖缩短、红虹膜圆边和深边、上扬渐收笑口'),('audit_side','侧体与足爪','较低圆腕、较短纵向体型、圆化肩外弧'),('audit_back','后胯与种瓣','收圆瓣底，四瓣真实凸陷，背面持续闭合')]):
 y=118+i*309;card(im,(15,y,1325,y+301));tx(im,(29,y+8),label,22,True);tx(im,(29,y+39),note,15)
 olda=alpha(V/(name+'.webp'));newa=alpha(R/(name+'.png'))
 if name=='audit_face':bb=(55,95,580,510)
 else:
  a=olda.getchannel('A').point(lambda q:255 if q>120 else 0).getbbox();b=newa.getchannel('A').point(lambda q:255 if q>120 else 0).getbbox()
  bb=(min(a[0],b[0])-4,min(a[1],b[1])-4,min(600,max(a[2],b[2])+4),min(600,max(a[3],b[3])+4))
 for x,img,t in ((292,olda,'返工前 V2'),(810,newa,'紧凑精修 V2.1')):
  tx(im,(x+8,y+8),t,18,True);place(im,img.crop(bb),(x,y+30,500,265))
 # HOME reference in detail row and full body (original only, not edited generation).
 if i<2:
  a=crop(alpha(F/'home_render.png'))
  if i==1:
   # Crop only the visibly observed head from original image.
   a=a.crop((0,round(a.height*.16),round(a.width*.76),round(a.height*.77)))
  place(im,a,(28,y+77,252,211))
 else:
  a=crop(alpha(F/('band2.png' if i==2 else 'band3.png')))
  place(im,a,(28,y+77,252,199));tx(im,(29,y+276),'授权实体参照，不是游戏',14)
tx(im,(29,1370),'说明：HOME 与 3DS 并非同视角或同姿势；三维轮廓、可编辑笼及蒙皮由模型文件验证。',16)
im.save(R/'001-妙蛙种子-美术返工前后细节.png',optimize=True)
# Actual registered alpha overlays; raw source screenshot thumbnails retained for context.
im=Image.new('RGB',(1340,1390),'#f5f5ef');header(im,'001 妙蛙种子   ·   轮廓叠图与来源边界','按透明轮廓高度等比，居中；不拉伸，不镜像。玫红＝参考独有，蓝＝成品独有。3DS UI裁切区域不可认定。')
metrics={}
for i,(t,p,match,note,angle) in enumerate(pairs):
 y=120+i*246;card(im,(16,y,1324,y+238));tx(im,(27,y+13),t,24,True);tx(im,(28,y+50),note[:13],15);tx(im,(28,y+72),note[13:],15);tx(im,(28,y+102),angle,15)
 a=F/p;b=R/(match+'.png');v1=V/(match+'.webp');hs=min(223,*[int(334*crop(alpha(p)).height/crop(alpha(p)).width) for p in (a,v1,b)]);oa,iou1=overlay(a,v1,hs);ob,iou2=overlay(a,b,hs)
 for x,fp,l in [(230,a,'真实参考裁边'),(590,v1,'V2 叠图'),(952,b,'V2.1 叠图')]:
  tx(im,(x+5,y+7),l,16,True)
  if x==230:place(im,crop(alpha(a)),(x,y+31,330,198))
  else:place(im,(oa if x==590 else ob).convert('RGBA'),(x,y+27,340,207))
 metrics[t]={'reference':p,'own':match+'.png','v2_visual_overlap':iou1,'silhouette_iou':iou2,'estimated_camera':angle,'limits':note}
tx(im,(26,1358),'轮廓重合只帮助定位偏差，不是美术验收分数；尤其仰拍背面与裁切源不可定量宣称吻合。',15)
im.save(R/'001-妙蛙种子-轮廓叠图.png',optimize=True);(D/'reports'/'overlay_metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2))
# Fixed framing action witness sheets; actual motion still frames from cold-open source.
im=Image.new('RGB',(1260,1480),'#f5f5ef');header(im,'001 妙蛙种子   ·   六动作网格变形','真实原工程动作帧，相机与画幅固定。动作是蒙皮验证，不等同于正式游戏动画演出。')
poses={'Idle':(1,13,23),'Walk':(3,9,15),'Run':(3,7,11),'Jump':(5,13,21),'Attack':(5,13,19),'Hit':(3,9,13)}
for i,(n,fs) in enumerate(poses.items()):
 y=120+i*224;card(im,(16,y,1244,y+215));tx(im,(31,y+36),n,29,True)
 for j,f in enumerate(fs):
  x=230+j*331;a=alpha(R/f'pose_{n.lower()}_{f:02d}.png');place(im,a,(x,y+4,270,204));tx(im,(x+261,y+174),'f'+str(f),15)
im.save(R/'001-妙蛙种子-动作验证.png',optimize=True)
# Material palette observation only (lighting dependent).
out={}
for label,p in [('HOME',F/'home_render.png'),('V2',V/'audit_home.webp'),('V2.1',R/'audit_home.png')]:
 ar=np.array(alpha(p)).astype(float);r,g,b,a=ar.transpose(2,0,1);sm=(g>r*1.1)&(b>r*1.12)&(a>235)&(g>120);sd=(g>r*1.15)&(g>b*1.2)&(a>235)
 out[label]={'skin_median_rgb':np.median(ar[sm,:3],axis=0).tolist(),'seed_median_rgb':np.median(ar[sd,:3],axis=0).tolist()}
(D/'reports'/'palette.json').write_text(json.dumps(out,indent=2))
