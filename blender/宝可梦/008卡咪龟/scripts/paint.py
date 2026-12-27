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
from patterns import PLASTRON,CARAPACE,TAIL_PATHS
def eye():
 a=Image.new('RGBA',(N,N));d=ImageDraw.Draw(a)
 # Organic sloped upper eyelid with tall oval iris, narrow inner corner;
 # one contour replaces the overwide angular V1 shape.
 outline=[(.055,.540),(.180,.580),(.370,.641),(.560,.732),(.800,.841),(.897,.851),(.934,.720),(.943,.555),(.918,.376),(.856,.211),(.762,.103),(.570,.068),(.379,.100),(.230,.190),(.123,.335)]
 poly(d,outline,'#342d38')
 scl=[(.094,.537),(.207,.578),(.390,.645),(.574,.730),(.805,.830),(.867,.819),(.893,.712),(.900,.556),(.880,.386),(.826,.229),(.746,.135),(.566,.101),(.393,.132),(.253,.223),(.160,.353)]
 poly(d,scl,'#fffdf8')
 iris=[(.315,.612),(.431,.663),(.549,.721),(.632,.744),(.713,.669),(.739,.516),(.716,.340),(.654,.201),(.552,.145),(.434,.181),(.360,.264),(.321,.403),(.300,.520)]
 poly(d,iris,'#94532d')
 poly(d,[(.313,.435),(.358,.294),(.434,.203),(.546,.163),(.634,.198),(.696,.298),(.702,.398),(.604,.397),(.52,.354),(.415,.395)],'#c47b3f')
 poly(d,[(.376,.624),(.435,.664),(.539,.715),(.593,.699),(.633,.583),(.645,.441),(.614,.318),(.558,.240),(.474,.238),(.419,.299),(.388,.409),(.371,.530)],'#29242a')
 poly(d,[(.397,.629),(.433,.652),(.473,.645),(.492,.607),(.487,.555),(.459,.519),(.419,.524),(.399,.565)],'#fffdf3')
 out(a,'eye',384)
eye()
for kind in ['plastron','carapace','tail']:
 base={'plastron':'#f5dd99','carapace':'#a66b49','tail':'#b7d9e8'}[kind];im=Image.new('RGB',(N,N),base);d=ImageDraw.Draw(im)
 if kind=='plastron':
  for n,l in enumerate(PLASTRON):
   l=interp(l);line(d,[(x+.0015,y-.002) for x,y in l],'#f8e7b4',.018);line(d,l,'#bf9f66',.012);line(d,l,'#9c7843',.008)
 if kind=='carapace':
  for l in CARAPACE:
   line(d,[(x-.001,y-.002) for x,y in l],'#c2895c',.022);line(d,l,'#8b593b',.013);line(d,l,'#70442b',.009)
 if kind=='tail':
  for raw in TAIL_PATHS:
   curve=interp([((y-.08)/.50,(z-.10)/.64) for y,z in raw])
   for i in range(len(curve)-1):
    f=i/(len(curve)-2);w=.0070*max(.035,math.sin(math.pi*f)**.52)
    d.line(px(curve[i:i+2]),fill='#92bcca',width=max(1,round(N*w)))
 out(im,kind,512)
# True sculpted basin is slightly darker near the pinna's front inner region only.
Y,X=np.meshgrid(np.linspace(1.,0.,N),np.linspace(0.,1.,N),indexing='ij');w=.24*np.exp(-((X-.27)/.14)**4-((Y-.50)/.32)**4);crease=.35*np.exp(-((X-.348)/.014)**2)*np.maximum(0,np.sin(np.pi*np.clip((Y-.12)/.82,0,1)))**1.5;c=np.array([178,211,229])[None,None,:]-w[:,:,None]*np.array([57,54,44])[None,None,:]-crease[:,:,None]*np.array([60,58,45])[None,None,:]
out(Image.fromarray(np.uint8(c)),'fin',320)
