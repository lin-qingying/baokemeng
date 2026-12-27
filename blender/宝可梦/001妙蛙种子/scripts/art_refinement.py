"""V2.1 anatomical art refinement on the already watertight quad cage.
Only parametric artist-authored deformations of the existing cage and authored eye texture.
No external model, image pixels as texture, or extra detail subdivisions.
"""
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import sqrt,exp,atan2,cos,pi
import bpy

def smooth(a,b,x):
 t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3-2*t)
def gm(v,c,s):
 return exp(-((v-c)/s)**2)
def head_form(v):
 x,y,z=v;cx=-.004;sgn=1 if x>=cx else -1;ax=abs(x-cx)
 # A much more rounded cheek and genuine taper at the lower mouth corners.
 f=1-smooth(-.260,-.155,y)
 cheek=smooth(.10,.265,ax)*gm(z,.310,.098)*f
 x-=sgn*.013*cheek;y+=.012*cheek
 y-=.007*(1-smooth(.06,.19,ax))*gm(z,.327,.058)*f
 # Oral loop bends up around both cheek corners; pink aperture narrows at sides and centre.
 m=gm(z,.281,.064)*(1-smooth(-.255,-.184,y))
 corner=smooth(.085,.235,ax)
 z+=m*(.023*corner-(.21+.28*corner)*(z-.281))
 # Shallow integrated chin, with taper instead of the hanging V2 rounded block.
 j=(1-smooth(.202,.264,z))*smooth(.158,.199,z)*(1-smooth(-.264,-.187,y))
 z+=.015*j
 x-=sgn*.006*j*smooth(.085,.25,ax)
 # Defined ear tip with a higher, narrower apex, while central forehead remains convex.
 ep=gm(ax,.226,.046)*gm(y,-.135,.066)*smooth(.504,.574,z)
 z+=.035*ep;x+=sgn*.003*ep
 return Vector((x,y,z))
def foot_form(v,rig):
 x,y,z=v;side='L' if x>=-.004 else 'R'
 if y>-.065 or z>.285 or abs(x+.004)<.08:return Vector(v)
 key='Fore.'+side;ep=rig.data.bones['End.'+key].head_local;up=rig.data.bones['Upper.'+key].head_local
 c=ep.lerp(up,smooth(.05,.235,z));dx,dy=x-c.x,y-c.y
 d=sqrt((dx/.135)**2+(dy/.163)**2)
 f=(1-smooth(1.1,1.65,d))*(1-smooth(.205,.285,z))*smooth(.08,.14,abs(x+.004))
 # Round the sole perimeter inward, fill the upper paw and join the wrist with a soft swelling.
 k=1+f*(-.115*(1-smooth(.009,.043,z))+.085*gm(z,.064,.042)+.045*gm(z,.159,.054))
 x=c.x+dx*k;y=c.y+dy*k
 # Mild forward toe projection relative to the stationary ankle; preserve the pad origin and height.
 y-=.006*f*gm(z,.045,.044)
 return Vector((x,y,z))
def bud_form(v):
 x,y,z=v;cx=-.004;cy=.205;dx=x-cx;dy=y-cy;r=sqrt(dx*dx+dy*dy);t=atan2(dx,dy)
 outer=smooth(.145,.255,r);low=1-smooth(.375,.500,z)
 # The lowest part is a convex inner lobe; round off the previous long straight external shelf.
 z+=.034*outer*low*(.83+.17*cos(4*t+.5))
 z-=.007*gm(r,.158,.055)*gm(z,.345,.055)
 f=1-.055*outer*low;x=cx+dx*f;y=cy+dy*f
 return Vector((x,y,z))
def apply_art(body,parts,rig,texture_dir):
 before=[v.co.copy() for v in body.data.vertices]
 for v in body.data.vertices:
  p=head_form(v.co)
  # shoulder, foreleg and paw only: the head and torso stay outside the lower-limb envelope.
  v.co=foot_form(p,rig)
 body.data.update()
 changed={'body_max_displacement_m':max((v.co-u).length for v,u in zip(body.data.vertices,before)),
          'body_vertices_moved':sum((v.co-u).length>1e-6 for v,u in zip(body.data.vertices,before))}
 for o in parts:
  if o.name.startswith('Seed |'):
   for v in o.data.vertices:v.co=bud_form(v.co)
   o.data.update()
  elif o.name.startswith('Claw.Fore.'):
   for v in o.data.vertices:v.co=foot_form(v.co,rig)
   o.data.update()
  elif o.name.startswith('Tooth.'):
   for v in o.data.vertices:v.co=head_form(v.co)
   o.data.update()
 # Ear rig endpoints follow the re-sculpted tips, not the old rounded cap.
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
 for side in ('L','R'):
  a=rig.data.edit_bones['Ear.Base.'+side];b=rig.data.edit_bones['Ear.Tip.'+side];a.tail.z+=.008;b.head.z+=.008;b.tail.z+=.027
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 # Reproject the independent eye mesh and each morph key onto the newly sculpted skin.
 eo=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=eo.to_mesh();tree=BVHTree.FromPolygons([v.co.copy() for v in m.vertices],[tuple(p.vertices) for p in m.polygons]);eo.to_mesh_clear()
 for o in parts:
  if not o.name.startswith('Eye.'):continue
  for j in range(len(o.data.vertices)):
   for i,key in enumerate(o.data.shape_keys.key_blocks):
    p=head_form(key.data[j].co)
    loc,no,idx,dist=tree.find_nearest(p)
    pad=(.0012 if j<165 else -.0030) if i==0 else (-.0015 if j<165 else .00165)
    key.data[j].co=loc+no*pad
  o.data.update()
 tex=bpy.data.images.load(str(texture_dir/'eye.png'),check_existing=False);tex.pack()
 for o in parts:
  if o.name.startswith('Eye.'):
   for m in o.data.materials:
    if m and m.use_nodes:
     for n in m.node_tree.nodes:
      if n.type=='TEX_IMAGE':n.image=tex
 return changed

def polish_ear_seed(body,parts,rig):
 # Refine the second ear trial after observing the HOME front-oblique: the first
 # extra lift was too large at the outer tips. Give the four lower seed lobes
 # separate convex feet and recessed creases, rather than one horizontal shelf.
 for v in body.data.vertices:
  x,y,z=v.co;ax=abs(x+.004);e=gm(ax,.226,.046)*gm(y,-.135,.066)*smooth(.52,.60,z)
  v.co.z-=.010*e
 body.data.update()
 for o in parts:
  if not o.name.startswith('Seed |'):continue
  for v in o.data.vertices:
   x,y,z=v.co;dx=x+.004;dy=y-.205;r=sqrt(dx*dx+dy*dy);t=atan2(dx,dy);f=max(0,min(1,(z-.30)/.37));l=(1+cos(4*(t+.12+.69*f)))/2
   q=(1-smooth(.365,.485,z))*smooth(.12,.24,r)
   # Volumetric valley lift between overlapping leaves; the broad petal bellies hang lower.
   v.co.z+=q*(.025*(1-l)**2-.008*l*l)
   fac=1-.035*q*(1-l);v.co.x=-.004+dx*fac;v.co.y=.205+dy*fac
  o.data.update()
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
 for side in ('L','R'):rig.data.edit_bones['Ear.Tip.'+side].tail.z-=.009
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
