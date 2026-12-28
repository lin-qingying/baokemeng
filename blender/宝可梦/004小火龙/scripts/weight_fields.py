# Compiled within rig_setup.py: smooth spatial fields where the continuous body turns from one
# almost touching loop to another (croth, knee, inner lower lip). Exactly the same spatial position
# always receives the same transform, irrespective of its contour-ring index.
oldw=skinweights
def linear_ease(u,edge=.105):
 u=float(np.clip(u,0,1));e=edge;den=1-e
 if u<e:return .5*u*u/(e*den)
 if u>1-e:return 1-.5*(1-u)**2/(e*den)
 return (u-e*.5)/den
ids=[i for i,t in enumerate(tags) if t[0]=='j' and t[1]==9 and 0<=t[2]<=math.radians(54.01)]
ix=np.array(sorted(ids,key=lambda i:raw[i,0]));JJX=raw[ix,0];JJZ=raw[ix,2]
def chinw(p):
 x,y,z=p;upper=float(np.interp(abs(x),JJX,JJZ));w=linear_ease((upper+.10-z)/7.20)
 return w*smooth((-y-2.7)/12.5)*smooth((z-49.3)/9.5)*(1-smooth((abs(x)-13.15)/5.2))
def skinweights(i):
 q=tags[i];k=q[0];x,y,z=xx[i];ar=abs(x);sg=1 if x>=0 else -1;side=sides[sg];rp=raw[i]
 if k in ('Eye','EyeTransition','arm','Digit','tail'):return oldw(i)
 if k=='Other' and rp[2]<12:return oldw(i)
 if k=='Other' and abs(rp[0])>24:return oldw(i)
 # All adjacent skin from hip through knee to ankle shares a broad monotone influence field.
 if k in ('leg','Toe','b') and z<.238 and (k!='b' or rp[1]<15.7):
  b=chain(z,[(.15,'Hips'),(.215,'Spine'),(.264,'Chest')])
  if k=='b' and rp[1]>5 and z<.202:
   b=mix(b,'Tail.01',.14*smooth((rp[1]-6)/9)*math.exp(-((rp[2]-22)/9)**2))
  p=smooth((.197-z+.72*(ar-.054))/.124)
  p*=smooth((ar-.004)/.065)
  a=smooth((.145-z)/.094);f=smooth((.077-z)/.054)
  leg=mix(mix('Upper.Leg.'+side,'Lower.Leg.'+side,a),'End.Leg.'+side,f)
  out=mix(b,leg,p)
  if k=='Toe':out=mix(out,'Toe.'+str(q[2]+1)+'.'+side,smooth((q[3]+.015)/.60))
  return out
 if k in ('j','h','Tongue') or (k in ('Other','b') and rp[2]>=51.4):
  # z-based cervical field is evaluated identically on both sides of the loop transition.
  cb=chain(z,[(.275,'Chest'),(.307,'Chest'),(.337,'Neck'),(.369,'Head')])
  jaww=chinw(rp);mouth={'Jaw':1.}
  if k=='Tongue':
   f=.48*(1-smooth((q[1]-.22)/.78));mouth=mix('Jaw','Tongue',f)
  return mix(cb,mouth,jaww)
 return oldw(i)
spatial_prev=skinweights
# Entire tongue-and-floor pad articulates as the mandibular body; no interpolated vertical gradient
# across the very thin nested gingival folds. Blend toward the roof only on the back of the mouth.
def jaw_angle_weight(x,y):
 e=min(1,abs(x)/15.88)
 return smooth((15.88-abs(x))/3.65)*smooth((-y-1.2)/8.5)
def skinweights(i):
 q=tags[i];k=q[0];rp=raw[i];x,y,z=rp
 if k=='Tongue' or k=='j':
  w=jaw_angle_weight(x,y)
  if k=='j':
   w*= [1.,1.,1.,1.,1.,1.,1.,1.,.13,0.,0.][int(q[1])]
   # Outside the exposed smile, the continuous nape stays on its smooth neck field.
   if y>-.3 or abs(math.degrees(q[2]))>67:return spatial_prev(i)
  elif k=='Tongue':
   # No separate detached tongue plate. Control adds slight arch around the shared root.
   f=.32*(1-smooth((q[1]-.22)/.78));return mix('Head',mix('Jaw','Tongue',f),w)
  c=chain(xx[i,2],[(.275,'Chest'),(.307,'Chest'),(.337,'Neck'),(.369,'Head')])
  return mix(c,'Jaw',w)
 return spatial_prev(i)

former=skinweights
def skinweights(i):
 q=tags[i];k=q[0];p=xx[i];x,y,z=p;sg=1 if x>=0 else -1;st=sides[sg];ar=abs(x)
 if k in ('b','arm') and (.211<z<.362) and ar>.035:
  h,e=map(np.array,rest['Upper.Arm.'+st]);w=np.array(rest['Lower.Arm.'+st][1]);f=np.array(rest['End.Arm.'+st][1]);a=w-h;a/=np.linalg.norm(a)
  d=float(np.dot(p-h,a));knee=float(np.dot(e-h,a));wrist=float(np.dot(w-h,a))
  dist=np.linalg.norm((p-h)-max(0.,min(wrist+.045,d))*a)
  af=smooth((ar-.047+.22*(.298-z)+.10*(-y-.012))/.087)*(1-smooth((dist-.047)/.040))*smooth((z-.211)/.026)
  # The wrist and palm are NOT attached to the lower chest merely because their
  # world height overlaps it. All anatomical wrist stations use the arm chain.
  if k=='arm':
   if q[2]>=8:return former(i)
   af=max(af,smooth((q[2]+.08)/2.2))
   if q[2]>=2:af=1.

  upper='Upper.Arm.'+st;lower='Lower.Arm.'+st;end='End.Arm.'+st
  armw=mix(mix(upper,lower,smooth((d-knee+.036)/.072)),end,smooth((d-wrist+.029)/.058))
  core=chain(z,[(.208,'Spine'),(.264,'Chest'),(.303,'Chest'),(.337,'Neck'),(.370,'Head')])
  return mix(core,armw,af)
 return former(i)
