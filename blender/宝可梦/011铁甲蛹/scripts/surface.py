"""Independently lofted crescent shell. Profile stations are hand reconstructed in relative side-view units.
u = circumference (0/1 forehead, 0.5 dorsum); t = fractional station along shell from crown to tail."""
import math
from math import sin,cos,pi
# outer/ventral, inner/dorsal, transverse semidiameter; crown tip and tail tip finish both ends.
R=[(181,96,182,96,1.2),(168,102,186,102,6),(159,114,190,118,15),(152,137,201,137,22),(143,157,213,155,30),(139,171,224,165,34),(137,194,251,180,42),(138,217,245,193,47),(145,237,246,208,42),(162,250,255,222,38),(186,262,273,230,33),(218,273,288,234,26),(245,278,297,236,20),(266,279,304,238,16),(286,277,313,239,13),(306,272,324,242,10),(322,266,335,245,6.6),(338,257,341,247,3.3),(343,249,343,249,0.8)]
# Polylines in UV (station units). The seam web covers the ventral/anterior side only.
# A small median forehead shield and wide lateral plates converge at the upper junction.
PATHS=[
 [(0,4.0),(.036,4.35),(.077,5.85),(.112,6.08),(.174,6.13),(.232,4.94)],
 [(0,6.48),(.026,6.53),(.077,5.85)],
 [(.174,6.13),(.207,6.61),(.284,7.48),(.275,8.28),(.251,9.23)],
 [(.174,6.13),(.155,7.26),(.141,8.36),(.137,8.82)],
 [(0,6.48),(.021,7.64),(.058,8.46),(.083,8.76),(.1,8.70),(.137,8.82),(.197,9.13),(.251,9.23)],
 [(.082,8.76),(.105,9.30),(.139,9.55),(.19,9.44),(.251,9.23),(.262,10.10),(.282,11.22),(.31,12.25)]
]
def dist(u,t,path):
 x=u*12; y=t; d=1e3
 for (x1,y1),(x2,y2) in zip(path,path[1:]):
  x1*=12;x2*=12; dx=x2-x1;dy=y2-y1;f=max(0,min(1,((x-x1)*dx+(y-y1)*dy)/(dx*dx+dy*dy)));d=min(d,((x-x1-f*dx)**2+(y-y1-f*dy)**2)**.5)
 return d
def shape(t,u):
 n=len(R)-1;i=min(int(t),n-1);k=t-i
 f,b,g,c,w=[R[i][j]*(1-k)+R[i+1][j]*k for j in range(5)]
 a=2*pi*u;ka=(1-cos(a))*.5
 # Transverse side ridgeline & two posterior shoulder peaks; true median dorsal apex.
 # Fractions use cos spacing around the cross-section.
 side=min(u%1,1-u%1)
 x=w*sin(a); y=f+(g-f)*ka;z=b+(c-b)*ka
 r=lambda v,s:math.exp(-(v/s)**2)
 bump=r(t-7.48,1.08)*r(side-.282,.053)
 # The broad lower frontal plate has a slightly off-centre apex and planar falloff.
 # Work in ring/azimuth coordinates, so these are shell vertices, not intersecting scales.
 patch=[(.174,6.13),(.284,7.48),(.251,9.23),(.137,8.82)]
 apex=(.22,8.0); px=np0=side*12;py=t;lift=1.
 for (aa,bb),(cc,dd) in zip(patch,patch[1:]+patch[:1]):
  aa*=12;cc*=12;dx=cc-aa;dy=dd-bb
  den=dx*(apex[1]-bb)-dy*(apex[0]*12-aa)
  lift=min(lift,(dx*(py-bb)-dy*(px-aa))/den)
 lift=max(0,lift)
 x*=(1+.22*bump+.28*lift)
 # Slight forward diameter at central diamond, visible when rotating past the front.
 central=max(0,1-abs(side)/.085-abs((t-5.55)/1.34));y-=3.1*central
 y+=3*bump+5.4*r(t-6,.56)*r(side-.50,.086)
 z-=2.4*bump
 if t>10.6 and t<17.8:
  # Four abdomen scutes, local constriction over the surface, not separate intersecting shells.
  off=(ka-.54)*.26-sin(side*2*pi)*.62
  d=min(abs(t+off-k) for k in [12.55,14.36,15.89])
  h=1-.055*r(d,.14)
  x*=h;y=(y-(f+g)/2)*h+(f+g)/2;z=(z-(b+c)/2)*h+(b+c)/2
 # End result in m before exact evaluated ground alignment.
 # The frontal and rear captures both place maximum lateral girth low on the pupal shell.
 # Restore the flattened thorax and low flaring shield, rather than a central spherical bulge.
 h=max(0,min(1,(279-z)/(279-96)))
 profile=[(0,1.26),(.08,1.40),(.17,1.33),(.22,1.18),(.31,.93),(.39,.81),(.5,.80),(.62,.82),(.74,.91),(.90,.99),(1,1)]
 for (h0,v0),(h1,v1) in zip(profile,profile[1:]):
  if h<=h1:
   d=(h-h0)/(h1-h0);d=d*d*(3-2*d);x*=v0+(v1-v0)*d;break
 return (x*.00382,(y-262)*.00382,(279-z)*.00382)
