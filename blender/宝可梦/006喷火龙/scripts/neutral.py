from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from sceneutil import *
reset()
for n,az,el in [('front',0,0),('side',90,0),('back',180,0),('three',45,4)]:render(n,az,el,470,56)
