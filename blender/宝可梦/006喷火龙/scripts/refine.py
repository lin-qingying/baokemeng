# Reference-directed V2 proportion pass; real head geometry and the corresponding rest joints
# are reshaped together, before body-height normalization, binding and motion baking.
# Entire muzzle/skin/jaw/eyes use one affine transform; only the continuous neck blends.
# No change to wings or to the trunk, hips, hind limbs, tail or flame.
from math import exp
def headshape(q):
 x,y,z=q
 return V((1.40*x, -.243+1.32*(y+.20), 1.670+1.57*(z-1.670)))
def neckshape(q):
 # Narrow part of the neck acquires an anterior sweep and muscular nape. Smooth
 # nonlinear compression preserves attachment at the top of the original shoulder.
 x,y,z=q
 t=max(0,min(1,(z-1.015)/.469));u=t*t*(3-2*t)
 return V((x*(1+.39*u), y-.043*u, z-.086*u))
def blendshape(q,w):
 if w>=.999:return headshape(q)
 return neckshape(q).lerp(headshape(q),w)
headnames={'Head','Jaw','Eye.L','Eye.R','Lid.L','Lid.R'}
bod=next(o for o in objects if o.name=='Skin.Continuous')
# Capture old normalization reference from the unmodified continuous head (not horns with new profile).
bpy.context.view_layer.update();prevtop=max(v.co.z for v in bod.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
groups={g.index:g.name for g in bod.vertex_groups}
oldco=[v.co.copy() for v in bod.data.vertices]
blendweights=[]
for v in bod.data.vertices:
 ww={groups[g.group]:g.weight for g in v.groups}
 # Neck.02 is the transition region; parts of the rotated ring are low in Z.
 # Follow ring membership rather than world-axis cuts to preserve smoothness.
 if v.co.z>1.015 and sum(ww.get(k,0) for k in ('Neck','Neck.02','Head'))>.001:
  w=ww.get('Head',0)
  v.co=blendshape(v.co,w)
  blendweights.append((v.index,w,max(0,min(1,(oldco[v.index].z-1.015)/.469))))
 else:blendweights.append((v.index,0,0))
bod.data.update()
heads=[]
for ob in objects:
 if ob==bod:continue
 if set(g.name for g in ob.vertex_groups)<=headnames:
  heads.append(ob)
  for v in ob.data.vertices:v.co=headshape(v.co)
  ob.data.update()
# Keep the original highest body point and hence original whole-body normalization.
# The V2 head is wider and deeper but the crown is still the highest part.
bpy.context.view_layer.update()
heightnew=max(v.co.z for ob in [bod,*heads] for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
# The previous full body top measured against original geometry; rig's global
# height is normalized independently to 1.700m below. Adjust only cranial regions.
dz=prevtop-heightnew
for vi,ww,t in blendweights:
 bod.data.vertices[vi].co.z+=dz*max(ww,t*t*(3-2*t))
bod.data.update()
for ob in heads:
 for v in ob.data.vertices:v.co.z+=dz
 ob.data.update()
def resthead(q):
 r=headshape(q);r.z+=dz;return r
def restneck(q,w=0):
 r=blendshape(q,w);t=max(0,min(1,(q.z-1.015)/.469));r.z+=dz*max(w,t*t*(3-2*t));return r
for bn in ('Neck','Neck.02','Head','Jaw','Eye.L','Eye.R','Lid.L','Lid.R'):
 h,t,p,g,d=bones[bn]
 if bn=='Neck':h,t=restneck(h),restneck(t)
 elif bn=='Neck.02':h,t=restneck(h),resthead(t)
 else:h,t=resthead(h),resthead(t)
 bones[bn]=(h,t,p,g,d)
print('V2 reference proportion correction, head normalization shift=',dz,flush=True)
