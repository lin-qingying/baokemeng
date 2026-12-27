"""Original pigment maps. All paths drawn procedurally; no reference pixels sampled or imported."""
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from pathlib import Path
import math,numpy as np
D=Path(__file__).resolve().parents[1]/'textures'
N=1024
def interp(points,closed=False):
 p=np.array(points,float);ext=np.vstack([p[-1] if closed else p[0],p,p[0] if closed else p[-1],p[1] if closed else p[-1]]);res=[]
 for j in range(len(p) if closed else len(p)-1):
  a,b,c,d=ext[j:j+4];t=np.linspace(0,1,18)[:,None];res.extend(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
 return [tuple(x) for x in res]
def px(p):return [(round(x*(N-1)),round((1-y)*(N-1))) for x,y in p]
def poly(d,p,col):d.polygon(px(interp(p,True)),fill=col)
def line(d,p,col,w,smooth=False):d.line(px(interp(p) if smooth else p),fill=col,width=round(w*N),joint='curve')
def out(im,n,size=384):
 im.resize((size,size),Image.Resampling.LANCZOS).save(D/(n+'.png'),optimize=True)
def eye():
 a=Image.new('RGBA',(N,N));d=ImageDraw.Draw(a)
 poly(d,[(.08,.115),(.10,.39),(.20,.69),(.43,.875),(.64,.91),(.80,.84),(.90,.66),(.95,.36),(.92,.12),(.70,.077),(.37,.075)],'#28282f')
 poly(d,[(.115,.15),(.14,.41),(.25,.69),(.46,.84),(.64,.875),(.79,.80),(.86,.63),(.90,.34),(.87,.15),(.65,.10),(.39,.106)],'#fbf7ef')
 field=Image.new('L',(N,N),0);fd=ImageDraw.Draw(field)
 outline=[(.105,.15),(.126,.42),(.23,.695),(.45,.85),(.62,.88),(.735,.81),(.81,.65),(.812,.39),(.75,.115),(.46,.103)]
 poly(fd,outline,255)
 a.paste('#b82738',(0,0,N,N),field)
 pupil=Image.new('L',(N,N));pd=ImageDraw.Draw(pupil)
 bottom=[(-.1,.23),(.11,.23),(.19,.28),(.24,.26),(.32,.212),(.42,.211),(.51,.241),(.59,.297),(.625,.385),(.66,.445),(.81,.496),(1.1,.54)]
 pd.polygon(px([(-.1,1.2),(1.1,1.2)]+list(reversed(interp(bottom)))),fill=255)
 a.paste('#141316',(0,0,N,N),ImageChops.multiply(field,pupil))
 d=ImageDraw.Draw(a);d.ellipse(px([(.45,.835),(.664,.643)]),fill='#fffcf5')
 out(a,'eye',256)
eye()
for kind in ['plastron','carapace','tail']:
 base={'plastron':'#f4df9d','carapace':'#ac633b','tail':'#5aaed0'}[kind];im=Image.new('RGB',(N,N),base);d=ImageDraw.Draw(im)
 if kind=='plastron':
  lines=[[(-.02,.79),(.19,.755),(.5,.742),(.81,.755),(1.02,.79)],[(0,.483),(.167,.49),(.5,.473),(.833,.49),(1,.483)],[(.08,.175),(.23,.228),(.50,.217),(.77,.228),(.92,.175)],[(.5,.742),(.5,.473),(.50,.217)],[(.17,.49),(.073,.65),(-.01,.68)],[(.83,.49),(.927,.65),(1.01,.68)],[(.17,.49),(.095,.33),(.155,.20)],[(.83,.49),(.905,.33),(.845,.20)]]
  for l in lines:line(d,l,'#c2a875',.012,False);line(d,l,'#ad8d5f',.0045)
 if kind=='carapace':
  p=[(.50,.78),(.719,.66),(.734,.39),(.50,.251),(.266,.39),(.281,.66),(.50,.78)];lines=[p,[(.50,.78),(.50,1.05)],[(.719,.66),(.905,.75),(1.03,.717)],[(.734,.39),(.93,.31),(1.01,.33)],[(.5,.251),(.5,-.03)],[(.266,.39),(.07,.31),(-.01,.33)],[(.281,.66),(.095,.75),(-.03,.717)]]
  for l in lines:
   line(d,[(x+.002,y-.003) for x,y in l],'#c48652',.015);line(d,l,'#835035',.012);line(d,l,'#77462d',.005)
 if kind=='tail':
  # Spiral in local Y/Z plane, picking up from the lower contour and rolling inwards.
  pts=[(.72,.11),(.62,.18),(.57,.31),(.576,.46),(.63,.573),(.72,.631),(.79,.613),(.825,.557),(.83,.521)]
  curve=interp(pts)
  for i in range(len(curve)-1):
   f=i/(len(curve)-2);w=.021*max(.04,math.sin(math.pi*f)**.63)
   d.line(px(curve[i:i+2]),fill='#4895b5',width=max(1,round(N*w)))
 out(im,kind,512)
