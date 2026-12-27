"""Human-review boards, using only unchanged renderer output and credited raster references."""
from boards import *
A=R/'review_after';B=R/'review_before'
def readp(folder,n):return Image.open(folder/n).convert('RGBA')
def head(c,title,sub):
 d=ImageDraw.Draw(c);d.rectangle((0,0,c.width,116),fill=(27,64,60))
 t(c,(48,24),title,42,(249,251,245),True);t(c,(c.width-48-len(sub)*19,77),sub,19,(183,218,199))
def fullplace(c,i,box):place(c,i,box,False)
def hdr(c,y,number,title,caption=None):
 cap(c,48,y,number,title)
 if caption:t(c,(650,y+4),caption,19,MUT)
def model(n,before=False):return readp(B if before else A,n+'.png')
def main():
 c=Image.new('RGB',(1650,2630),PAPER);head(c,'002 妙蛙草 · 官方多角度对照','返工 V2.1  /  标准形态 1.000 m')
 hdr(c,148,'01','官方形象与模型同方向','主依据为 HOME 游戏渲染和官方游戏实际影像。')
 for i,(n,im) in enumerate([('官方图鉴标准立绘',png('dex-art.png',True)),('Pokémon HOME 游戏渲染',png('home-render.png',True)),('V2.1 中立 · HOME 近机位',model('home'))]):
  x=48+i*519;panel(c,x,201,502,363);place(c,im,(x+13,215,476,291));t(c,(x+19,530),n,24,INK,True)
 hdr(c,605,'02','V2.1 标准中立四向','同一世界相机正交 1.55 m；未经重采形体。')
 for i,(n,src) in enumerate([('正面 0°','front'),('侧面 90°','side'),('背面 180°','back'),('斜前 45° / 0°','quarter')]):
  x=48+i*390;panel(c,x,654,375,266);place(c,model(src),(x+8,663,358,212));t(c,(x+14,890),n,21,INK,True)
 hdr(c,963,'03','同一游戏：Pokédex 3D Pro','Gym Leader Draven 实机录制；公开每秒分镜，非标定正交。')
 games=[('近正面 20s','3ds-front-20s.jpg','game-front','估计 0°/+2°'),('近侧面 30s','3ds-side-30s.jpg','game-side','估计 −85°/+6°'),('近背面 12s','3ds-back-12s.jpg','game-back','估计 +175°/+5°'),('近斜前 21s','3ds-quarter-21s.jpg','game-quarter','估计 −35°/+3°')]
 for i,(label,ref,mod,angle) in enumerate(games):
  x=48+(i%2)*783;y=1015+(i//2)*294;panel(c,x,y,764,278)
  t(c,(x+17,y+13),label,24,INK,True);t(c,(x+385,y+15),'V2.1 '+angle,19,MUT)
  fullplace(c,png(ref,True),(x+14,y+54,365,201));place(c,model(mod),(x+390,y+42,354,218))
 t(c,(52,1612),'录制实际暗景、脚底部分裁切；保留原UI与原帧，不把缺失像素补成轮廓，也不从暗景抽取皮肤色。',20,MUT)
 hdr(c,1666,'04','可透明分离的参考 · 等比实际重影','包括 HOME、GO 以及授权实体；手办不当游戏截图。')
 cols=[320,641,962,1283]
 for x,n in zip(cols,['参考原图','V2.1近角度','50% 重影','轮廓差异']):t(c,(x+4,1720),n,21,INK,True)
 rows=[('HOME 斜前','home-render.png','@home'),('GO 近正','go-render.png','go-match.png'),('授权手办侧','bandai-2.png','figure-side.png'),('授权手办背','bandai-3.png','figure-back.png')]
 scores={}
 for i,(n,p,q) in enumerate(rows):
  y=1760+i*183;rule(c,y-4,48,c.width-48);t(c,(51,y+49),n,24,INK,True);t(c,(51,y+89),'轮廓等高',17,MUT)
  a,b,o,de,score=register(png(p,True),model('home') if q=='@home' else png(q),(275,169));scores[n]=score
  for x,im in zip(cols,(a,b,o,de)):c.paste(im,(x,y+5),im if im.mode=='RGBA' else None)
 t(c,(52,2517),'玫红：仅参考  青绿：仅本模型  灰绿：重合。对齐采用统一等比缩放、边界中心与底边；未对网格或参考图变形。',20,ACC,True)
 t(c,(52,2565),'叶姿各作品不同；HOME的单独叶骨摆姿、实际尺寸和逐项残差见局部复核、返工前后对照及 reports/visual-review.md。',19,MUT)
 c.save(R/'002-妙蛙草-官方多角度对照.png',optimize=True)
 return scores
def before_after():
 c=Image.new('RGB',(1640,1060),PAPER);head(c,'002 妙蛙草 · 返工前后','同一相机 / 同一物理尺度 / 同一光照')
 names=[('front','正面 0°'),('side','侧面 90°'),('back','背面 180°'),('quarter','斜前 45° / 0°')]
 for i,(_,label) in enumerate(names):t(c,(80+i*384,137),label,24,INK,True)
 for row,pre in enumerate([True,False]):
  y=193+row*393
  for i,(n,lab) in enumerate(names):
   x=50+i*385;panel(c,x,y,372,370);fullplace(c,model(n,pre),(x+9,y+8,354,354))
  t(c,(58,y+12),'R10 上一候选' if pre else 'V2.1 精修',23,(174,58,83) if pre else ACC,True)
 rule(c,992,50,c.width-50)
 t(c,(50,1014),'未拉伸、重新裁切或摆放模型；每格都保留560×560同相机原图。正交宽 1.55 m，目标(0,−0.015,0.5)。',18,MUT)
 c.save(R/'002-妙蛙草-返工前后对照.png',optimize=True)
def crop_rel(im,box):
 a=trim(im);w,h=a.size
 return a.crop(tuple(int(i*j) for i,j in zip(box,(w,h,w,h))))
def details():
 c=Image.new('RGB',(1640,2685),PAPER);head(c,'002 妙蛙草 · 局部细节复核','官方像素、旧几何、新几何逐项核对')
 hdr(c,148,'A','头颌、鼻口、眼耳','HOME 原图截取；R10/V2.1 为同一局部固定相机。')
 for i,(name,im) in enumerate([('HOME 官方头脸',crop_rel(png('home-render.png',True),(.425,.30,1.,.80))),('R10 头脸',model('face',True)),('V2.1 头脸',model('face'))]):
  x=48+i*518;panel(c,x,193,500,359);fullplace(c,im,(x+10,202,480,299));t(c,(x+15,517),name,23,INK,True)
 t(c,(52,569),'口缝环到侧颊展开，鼻凸与牙槽重新定位；眼白仅外缘，内尖全红、完整椭圆瞳孔并连续深色轮廓。',20,MUT)
 hdr(c,626,'B','花苞、四裂叶、真实尖萼','前后均为 145°/+50°；另示同游戏背上方，视角只估计。')
 tiles=[('3DS 实机 35s 背上方',png('3ds-rear-upper-35s.jpg',True)),('R10 叶序 / 叶缘',model('plant',True)),('V2.1 叶序 / 叶缘',model('plant'))]
 for i,(n,im) in enumerate(tiles):
  x=48+i*518;panel(c,x,675,500,362);fullplace(c,im,(x+10,685,480,300));t(c,(x+15,1002),n,23,INK,True)
 t(c,(52,1053),'不同肩宽/缺口/斜势独立叶缘，单调横轨及弯曲叶轴；四张不同中脉UV、花蕾宽肩和多瓣钝顶。',20,MUT)
 hdr(c,1108,'C','胸肩、前足、髋膝、斑纹','侧部参考是同游戏公开 HQ，R10/V2.1 为固定相机。')
 for i,(n,im) in enumerate([('3DS 实机公开预览 HQ1',png('3ds-hq1.png',True)),('R10 侧部',model('side',True)),('V2.1 侧部',model('side'))]):
  x=48+i*518;panel(c,x,1156,500,337);fullplace(c,im,(x+10,1164,480,278));t(c,(x+15,1458),n,23,INK,True)
 t(c,(52,1511),'连续胸颈向前下补厚、减小颊后端折角；后胯上段肌肉加厚、胫踝收窄，趾端起伏加强。',20,MUT)
 hdr(c,1566,'D','叶骨独立摆姿，非第二套标准模型','HOME参考植株抬扬；中立按3DS，展示同网格叶骨调节。')
 for i,(n,im) in enumerate([('HOME 游戏渲染',png('home-render.png',True)),('V2.1 中立',model('home')),('V2.1 同网格 · 叶骨姿势',model('home-leaf-pose'))]):
  x=48+i*518;panel(c,x,1618,500,289);place(c,im,(x+8,1623,484,241));t(c,(x+15,1879),n,22,INK,True)
 t(c,(52,1920),'仅补充说明可用叶骨解释部分姿态差异，未用此姿势替换中立几何、验收尺寸或运行时绑定。',18,MUT)
 hdr(c,1961,'E','用户指定 PokémonDB · 跨代图像','作为斑纹/姿态辅助，不作为精确三维重建尺寸。')
 for i,(n,p) in enumerate([('黑白正面','db_bw_front.png'),('黑白背面','db_bw_rear.png'),('X/Y','db_xy.png'),('BDSP','db_bdsp.png'),('HOME','db_home.png'),('剑/盾','db_sword.png'),('朱/紫','db_sv.png')]):
  x=48+i*223;panel(c,x,2011,213,205);place(c,png(p,True),(x+8,2016,197,158));t(c,(x+12,2183),n,20,INK,True)
 t(c,(51,2248),'均为实际图像文件；小像素图只进行等比显示，未补画或借用游戏纹理。出处：references/sources.md。',18,MUT)
 hdr(c,2292,'F','侧颈动态：攻击 / 受击真实帧','新颈肩须在实际张口、回缩时仍保持连接。')
 for i,(n,p) in enumerate([('Attack 13 / 张嘴','neck-Attack.png'),('Hit 11 / 回缩','neck-Hit.png')]):
  x=48+i*783;panel(c,x,2340,764,285);fullplace(c,png(p),(x+15,2346,734,245));t(c,(x+20,2595),n,22,INK,True)
 t(c,(50,2648),'另有全187帧头—体、双耳根、双犬齿的有意接触BVH检查，独立于自交门。',18,MUT)
 c.save(R/'002-妙蛙草-局部细节复核.png',optimize=True)
if __name__=='__main__':
 vals=main();before_after();details();motion()
 (D/'reports'/'overlay_metrics.json').write_text(json.dumps({'registration':'uniform height; bbox mid X and bottom; no warp','metric':'silhouette intersection/union with different poses; diagnostic only, not art acceptance','pairs':vals},ensure_ascii=False,indent=2))
