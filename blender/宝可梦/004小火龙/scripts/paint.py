from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from scipy.interpolate import PchipInterpolator
from pathlib import Path
root=Path(__file__).resolve().parent.parent
# Original painted eye; UV = nasal-to-temporal, chin-to-crown. Antialias via 2x rasterization.
def eye():
 w=h=1024
 y,x=np.mgrid[0:h,0:w]/1023
 # These coordinates are the eye socket's bounding box, including the upper slanted taper.
 def path(s,col): return '<path d="'+s+'" fill="'+col+'"/>'
 svg='<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 100 100"><defs><linearGradient id="a" x2="0%" y2="100%"><stop stop-color="#10596c"/><stop offset=".70" stop-color="#127580"/><stop offset="1" stop-color="#288b97"/></linearGradient></defs><path fill="#10191e" d="M0 0H100V100H0z"/>'
 svg+=path('M-10 84 Q13 47 32 43 Q67 34 85 55 Q101 71 105 104 H-10Z','url(#a)')
 svg+=path('M87 58 Q95 64 103 76 L105 103 L76 103 Q89 85 87 58Z','#f5f0db')
 svg+=path('M22 22 Q29 9 47 13 Q60 20 59 46 Q60 61 53 66 Q45 70 40 61 Q27 48 22 22Z','#10191f')
 svg+='<ellipse cx="34" cy="27" rx="12.2" ry="18.5" transform="rotate(-8 32 28)" fill="#fffcf2"/></svg>'
 import subprocess
 a=root/'textures/目部原画.svg';a.write_text(svg); subprocess.run(['inkscape',str(a),'--export-filename='+str(root/'textures/眼彩.png')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
def body():
 n=1024
 y,x=np.mgrid[0:n,0:n]; t=abs((x/(n-1)-.5)*80); z=(1-y/(n-1))*100
 zs=[0,7.8,9.45,11,13.5,16,18,20,24,30,36,40,46,49.3,51.6,53.2,54.4,55.1,100]
 ws=[0,0,3.5,7.35,10.2,12.5,13.9,14.85,15.8,15.7,14.51,13.65,11.95,10.33,8.45,6.0,3.35,0,0]
 p=PchipInterpolator(zs,ws)(z);a=np.clip((p-t+.045)*12,0,1)*np.clip((55.1-z)*5,0,1)*np.clip((z-7.8)*5,0,1)
 # Flat albedo, modeled light from the 3D surface.
 c=np.array([245,137,43]); d=np.array([252,231,151])
 im=(c*(1-a[...,None])+d*a[...,None]).astype('uint8'); Image.fromarray(im).save(root/'textures/胸腹底色.png')
eye();body()
