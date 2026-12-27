"""Additional comparison cameras; publish exactly which shots are reposed. No comparison pose is saved to the standard rest model."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from motion import loc,rot
exec(compile((Path(__file__).with_name('render.py')).read_text().split("if os.getenv('DRAFT')")[0],str(Path(__file__).with_name('render.py')),'exec'))
s.cycles.samples=52
rigreset(r);s.frame_set(0);render('pro-front',-8,2,480)
# The 3DS side capture leans back above extended feet, with the terminal tail partially uncurled.
f=.70;loc(r,'Hips',(0,.050*f,.017*f));rot(r,'Spine',x=-5*f);rot(r,'Neck',x=-4*f);rot(r,'Head',z=-10*f)
for k,(x,z) in enumerate([(7,2),(6,2),(3,2),(-6,2),(-17,1),(-23,0)]):rot(r,'Tail.%02d'%(k+1),x=x*f,z=z*f)
for sd,sg in [('L',1),('R',-1)]:loc(r,'IK.Arm.'+sd,(-sg*.031,-.022,-.047*f))
bpy.context.view_layer.update();render('pro-side',104,1.5,480)
for n,az,el,gain in [('bandai-match',44,4,1.),('xy-back',-119,3,1.38)]:
 rigreset(r);s.frame_set(0)
 for j,v in enumerate([4.,5.,5.,4.,1.,-2.]):rot(r,'Tail.%02d'%(j+1),x=v*gain)
 for sd,sg in [('L',1),('R',-1)]:loc(r,'IK.Arm.'+sd,(-.041*sg,.005,-.043 if n.startswith('bandai') else -.027))
 bpy.context.view_layer.update();render(n,az,el,480)

rigreset(r);s.frame_set(0);render('pro-quarter',46,4,480)
rigreset(r);s.frame_set(0)
for j,(x,z) in enumerate([(-5,6),(-6,5),(-6,4),(-1,1),(3,0),(4,0)]):rot(r,'Tail.%02d'%(j+1),x=x,z=z)
for sd,sg in [('L',1),('R',-1)]:loc(r,'IK.Arm.'+sd,(-.040*sg,.003,-.019))
bpy.context.view_layer.update();render('pro-back',170,2,480)
