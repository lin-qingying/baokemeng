"""Original pigment maps. All paths drawn procedurally; no reference pixels sampled or imported."""
from PIL import Image,ImageDraw,ImageFilter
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
 # Sharp sloping upper eyelid only; the upper outer corner sits much higher than the inner corner.
 outline=[(.02,.43),(.23,.52),(.53,.66),(.91,.86),(.95,.69),(.943,.41),(.86,.13),(.65,.073),(.37,.080),(.19,.125),(.095,.25)]
 poly(d,outline,'#302833')
 poly(d,[(.072,.422),(.31,.519),(.64,.664),(.875,.795),(.905,.65),(.916,.408),(.824,.153),(.628,.094),(.398,.107),(.23,.143),(.122,.264)],'#fffaf1')
 ins=[(.264,.489),(.37,.532),(.59,.634),(.715,.695),(.758,.58),(.770,.393),(.741,.209),(.638,.114),(.477,.105),(.373,.139),(.295,.235)]
 poly(d,ins,'#985425')
 poly(d,[(.339,.517),(.45,.57),(.58,.627),(.628,.65),(.642,.51),(.641,.368),(.616,.264),(.564,.212),(.501,.218),(.438,.266),(.381,.355)],'#32242b')
 poly(d,[(.32,.21),(.37,.186),(.47,.155),(.59,.168),(.659,.21),(.649,.237),(.556,.211),(.463,.205),(.39,.235)],'#cc833a')
 poly(d,[(.351,.514),(.409,.544),(.459,.548),(.491,.522),(.493,.467),(.471,.421),(.429,.413),(.389,.431)],'#fffdf6')
 out(a,'eye',320)
eye()
for kind in ['plastron','carapace','tail']:
 base={'plastron':'#f6df9b','carapace':'#995b43','tail':'#b8dce8'}[kind];im=Image.new('RGB',(N,N),base);d=ImageDraw.Draw(im)
 if kind=='plastron':
  lines=[[(.5,1.02),(.489,.763),(.497,.556),(.512,.381),(.555,.23)],[(0,.470),(.159,.401),(.346,.372),(.512,.381),(.722,.412),(.867,.471),(1,.533)],[(.555,.23),(.34,.149),(.222,.116)],[(.555,.23),(.74,.170),(.85,.135)]]
  for l in lines:line(d,l,'#c2a875',.012,False);line(d,l,'#ad8d5f',.0045)
 if kind=='carapace':
  p=[(.50,.78),(.719,.66),(.734,.39),(.50,.251),(.266,.39),(.281,.66),(.50,.78)];lines=[p,[(.50,.78),(.50,1.05)],[(.719,.66),(.905,.75),(1.03,.717)],[(.734,.39),(.93,.31),(1.01,.33)],[(.5,.251),(.5,-.03)],[(.266,.39),(.07,.31),(-.01,.33)],[(.281,.66),(.095,.75),(-.03,.717)]]
  for l in lines:
   line(d,[(x+.002,y-.003) for x,y in l],'#c48652',.015);line(d,l,'#835035',.012);line(d,l,'#77462d',.005)
 if kind=='tail':
  # Spiral in local Y/Z plane, picking up from the lower contour and rolling inwards.
  curves=[[(.114,.166),(.220,.188),(.293,.241),(.332,.338),(.349,.465),(.356,.575),(.381,.634),(.416,.650),(.443,.638),(.452,.612),(.446,.587),(.427,.575),(.406,.579),(.397,.592),(.401,.603),(.413,.605)],[(.204,.162),(.289,.201),(.369,.261),(.432,.307),(.478,.343),(.499,.397),(.483,.433),(.448,.445),(.426,.426),(.427,.405),(.445,.398)]]
  for raw in curves:
   curve=interp([((y-.08)/.47,(z-.10)/.64) for y,z in raw])
   for i in range(len(curve)-1):
    f=i/(len(curve)-2);w=.011*max(.035,math.sin(math.pi*f)**.52);d.line(px(curve[i:i+2]),fill='#81acbf',width=max(1,round(N*w)))
 out(im,kind,512)

# Inner pinna furrow; UV follows the anterior face instead of projecting a generic forehead mark.
im=Image.new('RGB',(N,N),'#b4d8e5');d=ImageDraw.Draw(im)
for c,ofs,wd in [('#a9ccdc',.008,.026),('#8fb7c9',0,.012)]:
 pts=interp([(.57,.10),(.545,.20),(.536,.345),(.54,.51),(.565,.67),(.595,.805),(.61,.9)])
 for i in range(len(pts)-1):
  q=i/(len(pts)-1);w=max(1,round(N*wd*(math.sin(math.pi*q)**.7)))
  d.line(px([(x+ofs,y) for x,y in pts[i:i+2]]),fill=c,width=w)
out(im,'fin',320)
