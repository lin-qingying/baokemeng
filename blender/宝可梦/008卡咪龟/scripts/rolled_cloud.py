"""One sculpted cloud plume: a fixed 3D sagittal chart, two winding flesh rolls and an underlying web.
Longitudinal curvature is authored from root to return. No row of the model slides sideways by
height; in profile and from the back the underside climbs from the hidden root into the lower turn.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from math import sin,cos,pi,exp,sqrt
def create_cloud(mesh,ringmesh,fin,rgb,debug=False):
 # Butt at shell, underside rising towards outer lower curl, waist, upper curl, inner shaft and butt.
 outline=np.array([[-.042,.183],[-.025,.164],[.017,.151],[.074,.145],[.130,.147],[.188,.158],[.244,.176],[.300,.200],[.350,.228],[.396,.263],[.438,.305],[.470,.348],[.493,.388],[.498,.415],[.491,.441],[.475,.461],[.453,.477],[.442,.482],[.439,.498],[.432,.523],[.427,.546],[.429,.553],[.449,.562],[.467,.582],[.478,.605],[.482,.630],[.478,.655],[.468,.677],[.451,.695],[.427,.710],[.399,.717],[.369,.715],[.343,.705],[.317,.686],[.292,.656],[.274,.620],[.259,.577],[.248,.526],[.240,.470],[.231,.415],[.215,.365],[.189,.322],[.160,.289],[.125,.263],[.082,.242],[.040,.230],[.006,.226],[-.022,.217],[-.041,.201],[-.042,.183]])
 def spline(pts,bc='natural'):
  pts=np.array(pts,float);lens=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1))];return CubicSpline(lens,pts,axis=0,bc_type=bc),lens[-1]
 fn,ll=spline(outline,'periodic');B=fn(np.linspace(0,ll,3800,endpoint=False));bt=cKDTree(B);imin=int(B[:,1].argmin());imax=int(B[:,1].argmax())
 paths=[np.vstack([B[imin:],B[:imax+1]]) if imin>imax else B[imin:imax+1],None]
 paths[1]=np.vstack([B[imax:],B[:imin+1]]) if imax>imin else B[imax:imin+1]
 # The gentle real indentation between the two coils is retained; at each height the surface remains solid.
 z0,z1=B[imin,1],B[imax,1];nr=148;N=96
 zs=(np.linspace(0,1,nr)*.998+.001)*(z1-z0)+z0
 def interval(z):
  A=B;D=np.roll(B,-1,axis=0);keep=(np.minimum(A[:,1],D[:,1])<=z)&(np.maximum(A[:,1],D[:,1])>z);a=A[keep];d=D[keep];q=a[:,0]+(z-a[:,1])/(d[:,1]-a[:,1])*(d[:,0]-a[:,0]);return min(q),max(q),len(q)
 # The lateral face of each roll is shaped independently. Its end rounds off above a thinner joining web.
 # guides: (longitudinal offset s, height z, real cross-section width, fullness)
 sweep_paths=[
 [(-.031,.192,.036,.020),(.045,.199,.043,.027),(.122,.223,.047,.029),(.187,.267,.050,.031),(.234,.331,.050,.033),(.264,.414,.051,.036),(.280,.503,.052,.037),(.290,.581,.055,.038),(.311,.638,.056,.037),(.340,.673,.053,.035),(.375,.684,.049,.035),(.405,.677,.046,.034),(.430,.658,.043,.035),(.442,.634,.041,.036),(.438,.611,.039,.037),(.424,.600,.036,.038),(.410,.603,.033,.037),(.405,.618,.030,.036),(.415,.629,.026,.035)],
 [(-.030,.183,.034,.020),(.052,.174,.043,.022),(.128,.180,.045,.025),(.196,.203,.046,.027),(.260,.239,.048,.028),(.317,.283,.052,.031),(.363,.338,.055,.033),(.405,.387,.057,.036),(.431,.420,.054,.037),(.432,.442,.048,.037),(.414,.450,.045,.039),(.393,.441,.041,.041),(.385,.422,.039,.041),(.389,.400,.037,.043),(.405,.388,.035,.043),(.424,.389,.032,.043),(.435,.402,.030,.041),(.431,.414,.027,.039),(.419,.418,.024,.038)]]
 sweeps=[]
 for path in sweep_paths:
  f,l=spline(path);sp=f(np.linspace(0,l,530));sweeps.append((sp,l/(len(sp)-1)))
 upper=[(.173,.246),(.219,.285),(.266,.341),(.304,.409),(.338,.485),(.361,.551),(.371,.589),(.372,.613),(.375,.639),(.386,.659),(.405,.670),(.421,.670),(.436,.664),(.442,.658)]
 collar=[(.450,.559),(.433,.557),(.414,.562),(.397,.571),(.384,.585),(.376,.598),(.372,.612),(.373,.624)]
 lower=[(.461,.464),(.443,.473),(.422,.474),(.402,.466),(.384,.450),(.372,.429),(.368,.407),(.371,.385),(.383,.366),(.400,.353),(.421,.350),(.441,.357),(.454,.372),(.458,.390),(.455,.406),(.445,.419),(.432,.424),(.426,.422)]
 grooves=[]
 for gv,typ in [(upper,'upper'),(collar,'collar'),(lower,'lower')]:
  gv=np.array(gv,float)
  if typ=='lower':
   gv[:,0]=.412+(gv[:,0]-.412)*1.24-.011;gv[:,1]=.412+(gv[:,1]-.412)*1.025
  elif typ in ('upper','collar'):
   sh=np.clip((gv[:,1]-.548)/.069,0,1);sh=sh*sh*(3-2*sh);gv[:,0]+=((gv[:,0]-.402)*.25-.013)*sh
  f,l=spline(gv);st=np.linspace(0,l,700);p=f(st);ng=f(st,1);ng=np.c_[-ng[:,1],ng[:,0]];ng/=np.linalg.norm(ng,axis=1)[:,None];u=st/l
  f0,f1={'upper':(.18,.020),'collar':(.12,.14),'lower':(.14,.073)}[typ];fade=np.minimum(np.clip(u/f0,0,1),np.clip((1-u)/f1,0,1));fade=fade*fade*(3-2*fade)
  grooves.append((p,ng,fade,typ,l/(len(p)-1)))
 rings=[];colors=[];bad=0;ts=np.arange(N)*2*pi/N
 for z in zs:
  sl,sr,ni=interval(z);bad+=int(ni!=2);mid=(sl+sr)/2;sy=mid+(sr-sl)*.5*np.cos(ts);P=np.c_[sy,np.full(N,z)];ids=bt.query(P,k=3)[1];ix=np.c_[ids,(ids-1)%len(B)];aa=B[ix];ab=B[(ix+1)%len(B)]-aa;delta=P[:,None,:]-aa;frac=np.clip((delta*ab).sum(-1)/(ab*ab).sum(-1),0,1);dist=np.sqrt(np.min(((delta-ab*frac[:,:,None])**2).sum(-1),axis=1))
  # A rounded outer rim profile, measured from the actual enclosing 2-D spline in both directions,
  # not a slab with a common horizontal cross-section. Fair, foam-like flank broadens into each turn.
  rb=.046+.010*np.exp(-((z-.61)/.15)**2)+.009*np.exp(-((z-.40)/.095)**2)
  e=np.clip(dist/rb,0,1);roll=np.sqrt(np.maximum(0,2*e-e*e))
  h0=.033+.004*np.exp(-((z-.52)/.23)**2);volume=[]
  for sp,ds in sweeps:
   # A smooth length-integral of actual changing-radius 3D sections, not a nearest-sample
   # switch between overlapping return folds. This removes surface tears at medial-axis ties.
   rr=((P[:,None]-sp[None,:,:2])**2).sum(2)/sp[None,:,2]**2
   vv=sp[None,:,3]*np.exp(-.73*rr);volume.append((np.sum(vv**8,axis=1)*ds/.023)**.125)
  # Blending near the branch fork keeps the convex ridges identifiable without intersecting solids.
  a,b=volume;core=np.sqrt(a*a+b*b+.000005)
  top=np.exp(-(((sy-.407)/.064)**2+((z-.619)/.069)**2)*1.04)
  low=np.exp(-(((sy-.406)/.077)**2+((z-.411)/.075)**2)*1.07)
  # The official rolls are thick curls with broad cheeks, not spherical ends carrying a dent.
  # Keep the central web round, but give each returning pad a broad face so the lip can be read from
  # both the game view and its independent side view, not just the one axis of a bulb.
  rt=np.sqrt(((sy-.407)/.057)**2+((z-.618)/.063)**2);rl=np.sqrt(((sy-.405)/.066)**2+((z-.409)/.066)**2)
  crown=np.clip((1.15-rt)/.51,0,1);crown=crown*crown*(3-2*crown);disk=np.clip((1.15-rl)/.51,0,1);disk=disk*disk*(3-2*disk)
  thick=roll*(h0*.90+core*.57+.004*top+.005*low+.006*crown+.007*disk+.003*np.tanh(dist/.05))
  # Beyond the shell a small diagonal camber gives a natural full section when inspected from behind.
  camber=.004*top-.004*low+.004*np.sin(np.pi*np.clip((sy+.035)/.55,0,1))
  cut=np.zeros(N);tint=np.zeros(N)
  for g,n,fade,typ,ds in grooves:
   dp=P[:,None,:]-g[None,:,:];sgn=(dp*n[None,:,:]).sum(2);along=dp[:,:,0]*n[None,:,1]-dp[:,:,1]*n[None,:,0]
   sg=-1 if typ=='upper' else 1
   # Continuous line integral along the geometric turn: individual sample ties never become
   # horizontal creases. Opposite-facing, nonlocal sections are attenuated by physical distance.
   ln=.007;long=np.exp(-(along/ln)**2)*fade[None,:]*ds/(np.sqrt(np.pi)*ln)
   q=np.sum(long*np.exp(-(sgn/.0049)**2),axis=1)
   shoulder=np.sum(long*np.exp(-((sg*sgn-.011)/.014)**2),axis=1)
   cut+=.0049*q-.0017*shoulder;tint=np.maximum(tint,q)
  thick-=cut*roll;colors.extend((tint*roll).tolist())
  sn=np.sign(np.sin(ts));off=camber+sn*thick;off[[0,N//2]]=camber[[0,N//2]]
  # One caudal plane. No height-indexed twist, translation or L-shaped side displacement.
  # The two coils are visible from distinct views because of their actual volume, not camera frustum changes.
  camroll=.14*(sy-.405)*top+.14*(sy-.415)*low;off+=camroll;rot=.646;X=.056+sy*np.sin(rot)+off*np.cos(rot);Y=.114+sy*np.cos(rot)-off*np.sin(rot)
  def sm(v):
   v=np.clip(v,0,1);return v*v*(3-2*v)
  # The terminal curls sit lower than the uppermost arcing shaft. Their weight moves through the
  # underside in a continuous sweep rather than two short knobs above a tall empty neck.
  zz=z-.041*sm((z-.225)/.142)+.027*sm((z-.639)/.083);X-=.012*sm((sy-.18)/.13)
  rings.append(np.stack([X,Y,np.full(N,zz)],1))
 if debug:return np.array(rings),np.array(colors).reshape(nr,N)
 if fin is None:return bad
 ob=ringmesh('Tail · 连续底弧与双层回卷',rings,fin,3,1);ob['swept_continuity_interior_gap_samples']=bad;ob.data.vertices[-2].co.z=z0-.0007;ob.data.vertices[-1].co.z=z1-.041+.027*float(np.clip((z1-.639)/.083,0,1)**2*(3-2*np.clip((z1-.639)/.083,0,1)))+.0007
 m=fin.copy();m.name='卷尾 · 自然回折';vc=m.node_tree.nodes.new('ShaderNodeVertexColor');vc.layer_name='CoilSeam';m.node_tree.links.new(vc.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);ob.data.materials[0]=m
 attr=ob.data.color_attributes.new(name='CoilSeam',type='FLOAT_COLOR',domain='POINT');v=np.clip(np.array(colors+[0,0])[:,None],0,1);col=np.c_[np.asarray(rgb('A6C1D0'))[:3]*(1-v*np.array([.62,.54,.46])),np.ones(len(v))];attr.data.foreach_set('color',col.astype('f').ravel());return ob
