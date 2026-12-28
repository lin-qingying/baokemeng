# Face-only corrective morphs. These two eyelids are expressions, never size/age/shape variants.
# Closed eye retains a slanted, sculpted upper lid. The ocular pigment physically retracts just
# beneath the continuous skull while the real upper fold lands on its actual curved surface.
def facial_set(ob,label,arr,prop):
 if not ob.data.shape_keys:ob.shape_key_add(name='Basis')
 key=ob.shape_key_add(name=label);key.data.foreach_set('co',np.asarray(arr,'f').ravel());key.slider_min=0.;key.slider_max=1.;driver(key,'value',prop);return key
def face_y(x,z):
 p,n,fi,di=bt.ray_cast((float(x),-.66,float(z)),(0,1,0),1.)
 if p is None:raise RuntimeError(('miss face',x,z))
 return float(p.y)
def closure(x,s):
 u=np.clip((abs(x)-.063)/.108,0,1);return .621+.020*u+.004*math.sin(math.pi*u)
for sd,sg in [('L',1),('R',-1)]:
 for tag in ['Eye.'+sd,'UpperLid.'+sd]:
  ob=obj[tag];p=points(ob);s=[];dists=[]
  if tag.startswith('Eye'):
   for x,y,z in p:
    zz=closure(x,sd)+(z-.643)*.052
    dep=y-face_y(x,z);yy=face_y(x,zz)+.0050+.23*dep;s.append((x,yy,zz))
  else:
   cent=p[:-2].reshape(-1,8,3).mean(1)
   for i,(x,y,z) in enumerate(p):
    j=i//8 if i<len(p)-2 else 0 if i==len(p)-2 else len(cent)-1;cc=cent[j];xx=sg*(.055+(abs(x)-.055)*1.16);zz=closure(xx,sd)+.94*(z-cc[2]);y00=face_y(xx,zz);rr=((abs(xx)-.120)/.064)**2+((zz-.636)/.066)**2;bul=.0034*math.exp(-1.7*rr)*float(smooth01((-.180-y00)/.068)*smooth01((abs(xx)-.043)/.025));yy=y00-bul-.00078+.82*(y-cc[1]);s.append((xx,yy,zz))
  facial_set(ob,'合睑.'+sd,s,'blink_'+sd)
 # The skin below the retracted pigment fills the orbital recess by a fraction of its depth,
 # avoiding a vacant hollow at maximum closure. Attachments: local shell/head weights remain unchanged.
 hp=points(head);q=hp.copy();xx=sg*hp[:,0];rr=((xx-.120)/.064)**2+((hp[:,2]-.636)/.066)**2;am=.0034*np.exp(-rr*1.7)*smooth01((-.180-hp[:,1])/.068)*smooth01((xx-.043)/.025);q[:,1]-=am
 facial_set(head,'合睑.'+sd,q,'blink_'+sd)
