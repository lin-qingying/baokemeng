from common import *
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def pair(idx,bn):
 a=max(0,min(len(bn)-1,idx));i=int(a);f=a-i;return {bn[i]:1-f,**({bn[i+1]:f} if i+1<len(bn) and f>1e-5 else {})}
class Maker:
 def __init__(self,cols,mats):self.cols=cols;self.mats=mats;self.obj=[]
 def mesh(self,n,vs,fs,mat,col,w,sub=1,uv=None,fm=None):
  me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(n,me);self.cols[col].objects.link(ob);self.obj.append(ob)
  for mt in (mat if isinstance(mat,list) else [mat]):me.materials.append(self.mats[mt])
  for j,p in enumerate(me.polygons):p.use_smooth=True;p.material_index=fm[j] if fm else 0
  if uv:
   uvL=me.uv_layers.new(name='Pigment coordinates')
   for loop in me.loops:uvL.data[loop.index].uv=uv[loop.vertex_index]
  weights=[{w:1.} for i in vs] if isinstance(w,str) else w
  for i,g in enumerate(weights):
   for k,v in g.items():
    if v<=1e-8:continue
    gr=ob.vertex_groups.get(k) or ob.vertex_groups.new(name=k);gr.add([i],float(v),'REPLACE')
  if sub:md=ob.modifiers.new('Cage smoothing','SUBSURF');md.levels=md.render_levels=sub
  return ob
def rings(K,J):
 return [(i*J+j,i*J+(j+1)%J,(i+1)*J+(j+1)%J,(i+1)*J+j) for i in range(K-1) for j in range(J)]
def cap(F,K,J,reverse=False):
 F.extend([tuple(reversed(range(J))),tuple(range((K-1)*J,K*J))]);return F
# Profile measured on the official render families; z, half-width, forward-distance,
# back-distance, Y centre. The cranium is not a scaled sphere.
HEAD_PROFILE=[
 (.475,.002,.002,.002,-.092),(.480,.055,.047,.046,-.096),(.500,.122,.103,.093,-.101),
 (.525,.164,.144,.126,-.106),(.550,.185,.158,.146,-.111),
 (.570,.202,.171,.157,-.111),(.590,.213,.178,.166,-.111),
 (.610,.215,.176,.174,-.111),(.635,.216,.173,.180,-.107),
 (.670,.214,.170,.179,-.100),(.710,.207,.164,.166,-.094),
 (.752,.185,.153,.148,-.087),(.784,.158,.130,.125,-.083),
 (.817,.115,.099,.094,-.079),(.832,.073,.068,.067,-.078),(.841,.038,.035,.035,-.077),(.844,.002,.002,.002,-.076)]
def prof_at(rows,x):
 # Piecewise cubic Hermite, monotonic local slopes. Do not overshoot cap.
 j=max(0,min(len(rows)-2,next((i for i in range(len(rows)-1) if x<=rows[i+1][0]),len(rows)-2)))
 a,b=rows[j],rows[j+1];t=max(0,min(1,(x-a[0])/(b[0]-a[0])));dt=b[0]-a[0];out=[]
 for k in range(1,len(a)):
  dy=(b[k]-a[k])/dt
  pre=(a[k]-rows[j-1][k])/(a[0]-rows[j-1][0]) if j else dy
  nex=(rows[j+2][k]-b[k])/(rows[j+2][0]-b[0]) if j+2<len(rows) else dy
  m=0 if pre*dy<=0 else 2*pre*dy/(pre+dy);n=0 if nex*dy<=0 else 2*nex*dy/(nex+dy)
  out.append((2*t*t*t-3*t*t+1)*a[k]+(t*t*t-2*t*t+t)*dt*m+(-2*t*t*t+3*t*t)*b[k]+(t*t*t-t*t)*dt*n)
 return out
def hp(z,th):
 rx,rf,rb,cy=prof_at(HEAD_PROFILE,z);f=max(0,cos(th));b=max(0,-cos(th));ss=sin(th)
 # Soft transverse muzzle platform, broad outer cheeks and integrated upper lid edge.
 muzzle=.011*math.exp(-((z-.568)/.042)**2)*f**5
 cheek=.007*math.exp(-((z-.595)/.035)**2-((abs(th)-.86)/.48)**2)
 browline=.682+.058*smooth(.28,.93,abs(th));brow=.006*math.exp(-((z-browline)/.012)**2)*math.exp(-((abs(th)-.66)/.27)**4)
 return V(((rx+cheek+brow*.42)*ss,cy-(rf+muzzle+cheek*.72+brow+.004*math.exp(-((z-.539)/.019)**2))*f+rb*b,z))
def seam(t):
 # Mouth dips in the centre, then lifts around the fangs to a small cheek corner.
 u=abs(t)
 return .554+.012*smooth(.15,.85,u)+.021*math.exp(-((u-1.06)/.21)**2)-.005*math.exp(-((u-.22)/.14)**2)
def head(C):
 J=64;vs=[];w=[];rows=[('lo',f) for f in [.0007,.023,.09,.23,.44,.66,.82,.94,1.]]+[('c',f) for f in [.12,.32,.53,.74,.88]]+[('up',f) for f in [0,.014,.047,.11,.22,.36,.51,.65,.77,.88,.955,.987,.9996]]
 for i,(kind,f) in enumerate(rows):
  for j in range(J):
   t=(2*pi*j/J+pi)%(2*pi)-pi;mid=seam(t);g=1-smooth(1.01,1.29,abs(t));gap=.00076+.00030*g
   if kind=='lo':z=.475+(mid-gap-.475)*f;v=hp(z,t);wa=g*min(1,.2+f)
   elif kind=='up':z=mid+gap+(.844-mid-gap)*f;v=hp(z,t);wa=0
   else:
    z=mid+(2*f-1)*gap;v=hp(z,t);ext=(.003+.042*sin(pi*f))*g;v.x-=ext*sin(t);v.y+=ext*cos(t);wa=g*(1-f)
   vs.append(v);w.append({'Head':1-wa,'Jaw':wa})
 F=rings(len(rows),J);M=[0]*len(F)
 for i in range(8,14):
  for j in range(J):
   if abs((2*pi*(j+.5)/J+pi)%(2*pi)-pi)<1.19:M[i*J+j]=2 if i==10 else (1 if 9<=i<=12 else 0)
 cap(F,len(rows),J);return C.mesh('Head · sculpted mouth pocket',vs,F,['water','mouth','tongue'],1,w,1,fm=M+[0,0])
def ell(C,n,c,rad,mt,col,w,J=20):
 K=12;vs=[]
 for i in range(K):
  a=-pi/2+.005+(pi-.01)*i/(K-1)
  for j in range(J):
   t=2*pi*j/J;vs.append(V(c)+V((rad[0]*cos(a)*sin(t),-rad[1]*cos(a)*cos(t),rad[2]*sin(a))))
 return C.mesh(n,vs,cap(rings(K,J),K,J),mt,col,w)
def tube(C,n,cts,rx,rz,mt,col,w,J=16):
 vs=[];ww=[]
 for i,(c,wid,h) in enumerate(zip(cts,rx,rz)):
  a=V(cts[min(i+1,len(cts)-1)])-V(cts[max(i-1,0)]);a.normalize();ref=V((0,0,1)) if abs(a.z)<.93 else V((0,1,0));u=ref.cross(a).normalized();v=a.cross(u).normalized()
  for j in range(J):
   t=2*pi*j/J;vs.append(V(c)+u*(wid*cos(t))+v*(h*sin(t)));ww.append({w:1} if isinstance(w,str) else w[i])
 return C.mesh(n,vs,cap(rings(len(cts),J),len(cts),J),mt,col,ww)
def face(C,ob):
 bpy.context.view_layer.update();tree=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get())
 def proj(t,z,h):
  d=V((sin(t),-cos(t),0));p,n,_,_=tree.ray_cast(V((0,-.103,z))+d*.43,-d,.56);return p+n*h if p else hp(z,t)+d*h
 for sd,s in [('L',1),('R',-1)]:
  U=15;K=14;vs=[];uv=[];cov=[]
  for i in range(K):
   v=i/(K-1)
   for j in range(U):
    u=j/(U-1);t=s*(.258+.725*u);z=.583+.163*v+.004*u;vs.append(proj(t,z,.0011));uv.append((u,v));cov.append(proj(t,.610+.004*(v-.5)+.018*u,.0011))
  F=[(i*U+j,i*U+j+1,(i+1)*U+j+1,(i+1)*U+j) for i in range(K-1) for j in range(U-1)];fm=[0]*len(F)
  # A separate pigmented eyelid fold shares this same morph and bone. In the
  # open state its strip sits below the skin. At full closure iris/sclera are
  # buried and only a tapered dark lid seam is visible, not a squashed white line.
  for j in range(len(cov)):
   p=cov[j];dr=V((p.x,p.y+.103,0)).normalized();cov[j]=p-dr*.0028
  start=len(vs);J=19
  for jj in range(J):
   a=jj/(J-1);t=s*(.332+.544*a);center=.610+.012*a+.0030*sin(pi*a)
   for sg in [-1,1]:
    wid=.0019*sin(pi*a)**.65+.00008;vs.append(proj(t,center+sg*wid,-.004));cov.append(proj(t,center+sg*wid,.0013));uv.append((.5,.5))
  for jj in range(J-1):
   i=start+2*jj;F.append((i,i+2,i+3,i+1));fm.append(1)
  o=C.mesh('Eye.Pigment.'+sd,vs,F if s>0 else [f[::-1] for f in F],['eye','ink'],4,'Eye.'+sd,0,uv,fm);o.shape_key_add(name='Basis');k=o.shape_key_add(name='Blink.'+sd)
  for a,b in zip(k.data,cov):a.co=b
  for mt,t0,z0,dt,dz,slope in [('Nostril',.157,.580,.022,.004,.0032),('Cheek',1.045,.603,.122,.010,.0048)]:
   K=28;vs=[proj(s*t0,z0,.0011)]
   for j in range(K):
    t=2*pi*j/K;vs.append(proj(s*(t0+dt*cos(t)),z0+dz*sin(t)+slope*cos(t),.0011))
   ff=[(0,j+1,(j+1)%K+1) for j in range(K)];C.mesh(mt+'.'+sd,vs,ff if s>0 else [f[::-1] for f in ff],('ink' if mt=='Nostril' else 'mark'),4,'Head',0)
  # Short paired fangs belong to the upper jaw; angled inward down into closed-mouth overlap.
  p=proj(s*.83,seam(s*.83)+.003,.00065);cts=[p+V((0,.0006,.003)),p,p+V((-s*.0005,-.0015,-.004)),p+V((-s*.0015,-.0018,-.010)),p+V((-s*.003,-.0014,-.016))]
  tube(C,'Fang.'+sd,cts,[.0075,.008,.007,.0045,.0005],[.004,.004,.003,.0015,.0005],'claw',4,'Head',12)
def shell(C):
 # New elliptical silhouette with shoulder and hip recesses, sculpted scute seams,
 # continuous rolled white marginal scute. Rear and anterior use independent depths.
 from patterns import PLASTRON,CARAPACE,dist_paths
 J=88;W=.216;H=.264;cz=.380;yy=.035
 # Radii deliberately dense at the edges where the white border becomes a convex bead.
 sp=[(-.188,.007),(-.187,.11),(-.184,.23),(-.179,.35),(-.170,.47),(-.160,.57),(-.148,.66),(-.133,.74),(-.115,.815),(-.094,.876),(-.073,.924),(-.050,.966),(-.032,.992),(-.019,1.0),(-.011,1.016),(.000,1.032),(.014,1.037),(.027,1.029),(.040,1.014),(.047,1.0),(.055,.993),(.076,.976),(.098,.944),(.120,.894),(.146,.817),(.169,.724),(.189,.620),(.207,.504),(.219,.387),(.229,.250),(.234,.120),(.236,.008)]
 vs=[];uv=[];F=[];M=[]
 for i,(dy,r) in enumerate(sp):
  for j in range(J):
   a=2*pi*j/J;u,v=r*cos(a),r*sin(a);x0,z0=(u+1)/2,(v+1)/2
   ang=abs(cos(a));rim=math.exp(-((dy-.013)/.058)**2)
   notch=(.023*math.exp(-((v-.54)/.19)**2)+.021*math.exp(-((v+.60)/.20)**2))*ang*rim
   dep=0.
   if i<=12:dep=.0040*math.exp(-(dist_paths((x0,z0),PLASTRON)/.0145)**2)*(1-smooth(.95,1.01,r))
   if i>=21:dep=-.0048*math.exp(-(dist_paths((x0,z0),CARAPACE)/.019)**2)*(1-smooth(.975,1.015,r))
   # Slight pear shape at the belly; cut the shoulder and hip edges in just enough to seat the limbs.
   x=W*u*(1+.025*v+.081*math.exp(-((v+.22)/.50)**2)+.060*math.exp(-((v+.70)/.31)**2)-.055*math.exp(-((v-.71)/.25)**2))-math.copysign(notch*.69,u)
   z=cz+H*(v+.105*max(0.,-v)**4)
   # Receding upper anterior surface makes a neck saddle, instead of a sphere
   # intersecting the whole lower skull. The radial profile stays monotonic.
   zc=smooth(.455,.635,z);yc=(1-(dy+.188)/.424)
   saddle=.100*zc*yc*(1-.5*smooth(.08,.21,abs(x)))
   # Subtle upper side socket follows the shoulder base: shell terminates around skin, rather than an oval stuck on top.
   sh=.036*math.exp(-((z-.490)/.089)**2)*smooth(.085,.18,abs(x))*yc
   x-=math.copysign(sh*.34,x)
   z-=.022*zc*yc
   y=yy-.038*v+dy+notch*.75+dep+saddle+sh-.024*math.exp(-((v+.11)/.52)**2)*yc*(1-smooth(.75,1.01,r))
   vs.append((x,y,z));uv.append((x0,z0))
 for i in range(len(sp)-1):
  for j in range(J):
   F.append((i*J+j,(i+1)*J+j,(i+1)*J+(j+1)%J,i*J+(j+1)%J));M.append(0 if i<15 else 1 if i<19 else 2)
 F+=[tuple(range(J)),tuple(reversed(range((len(sp)-1)*J,len(sp)*J)))];C.mesh('Shell · carapace rim and plastron',vs,F,['plastron','rim','carapace'],0,'Shell',1,uv,M+[0,2])
def collar(C):
 # A single connected loft under the head, across the shoulder girdle, and
 # partly under the shell. The exposed lateral arch seats the short arms.
 J=60;sec=[(.392,-.020,.022,.018),(.402,-.020,.081,.067),(.420,-.035,.122,.082),(.442,-.048,.155,.091),(.464,-.060,.168,.091),(.484,-.071,.156,.085),(.507,-.078,.135,.080),(.531,-.080,.116,.083),(.565,-.078,.113,.085),(.600,-.071,.104,.079),(.630,-.064,.065,.049),(.646,-.064,.020,.022)]
 v=[];wt=[]
 for z,cy,rx,ry in sec:
  for j in range(J):
   t=2*pi*j/J;x=rx*sin(t);y=cy-ry*cos(t)
   # Front midline tucked behind plastron, lateral shoulders exposed.
   if cos(t)>0:y+=.030*math.exp(-(x/.085)**4)*smooth(.403,.446,z)*(1-smooth(.47,.56,z))
   v.append((x,y,z));ww=smooth(.47,.62,z);wt.append({'Chest':1-ww,'Neck':ww})
 C.mesh('Neck · collar',v,cap(rings(len(sec),J),len(sec),J),'water',1,wt,1)
def limbs(C):
 for sd,s in [('L',1),('R',-1)]:
  L=limb(sd,'Arm');bn=[j+'.Arm.'+sd for j in ['Upper','Lower','End']]
  # Full shoulders and flattening paddle ends, sampled from a C1 centreline.
  # The old cigar-like taper is replaced by a broad, rounded distal palm.
  a=L[0]-V((s*.029,-.009,0));z=L[3];bt=a+V((s*.094,-.014,-.011));ct=z+V((-s*.075,.066,.009))
  def centre(t):return (1-t)**3*a+3*(1-t)**2*t*bt+3*(1-t)*t*t*ct+t**3*z
  profile=[(0,.043,.043),(.06,.054,.050),(.17,.066,.059),(.28,.069,.064),(.39,.062,.061),(.49,.057,.054),(.59,.059,.052),(.69,.060,.046),(.78,.063,.042),(.86,.068,.042),(.925,.064,.035),(.965,.052,.027),(.988,.043,.020),(1,.025,.009)]
  points=[centre(t) for t,_,_ in profile];W=[x for _,x,y in profile];H=[y for _,x,y in profile];wt=[]
  for t,_,_ in profile:
   if t<.65:ww=smooth(.28,.65,t);wt.append({bn[0]:1-ww,bn[1]:ww})
   else:ww=smooth(.65,.91,t);wt.append({bn[1]:1-ww,bn[2]:ww})
  # Final tip of cage lies near the front of the palm. Claw bases are sunk into its palm,
  # not balanced on separate overlapping fingertip balls.
  J=32;av=[];aw=[]
  for k,((t,wd,ht),cp) in enumerate(zip(profile,points)):
   fw=(centre(min(1,t+.012))-centre(max(0,t-.012))).normalized();lat=V((0,0,1)).cross(fw).normalized();up=fw.cross(lat).normalized()
   for j in range(J):
    q=2*pi*j/J;co,si=cos(q),sin(q)
    lob=max(math.exp(-((co-u)/.28)**2) for u in (-.85,0,.85))
    bulge=(.009*lob-.003)*smooth(.80,1.,t)*(0.57+0.43*abs(si))
    av.append(cp+lat*(wd*co)+up*(ht*si)+fw*bulge);aw.append(wt[k])
  C.mesh('Flipper.Arm.'+sd,av,cap(rings(len(profile),J),len(profile),J),'water',2,aw,1)
  fw=(centre(.985)-centre(.85)).normalized();lat=V((0,0,1)).cross(fw).normalized();up=fw.cross(lat).normalized()
  for j,(dx,dz) in enumerate([(-.037,-.014),(-.004,.022),(.035,-.008)]):
   p=centre(.956)+lat*dx+up*dz;di=(fw+lat*dx*4+up*.10).normalized()
   cts=[p+di*x+up*z for x,z in [(-.027,-.001),(-.012,0),(.006,.002),(.020,.001),(.036,-.002)]]
   tube(C,'Claw.Arm.'+sd+'.'+str(j+1),cts,[.016,.019,.016,.010,.0006],[.012,.014,.012,.0065,.0006],'claw',2,bn[-1],12)
  # Broad hip, curved ankle followed by a flattened three-digit foot. All digits
  # are modelled in a single closed cage without detachable toe capsules.
  bn=[j+'.Leg.'+sd for j in ['Upper','Lower','End']];J=60;vs=[];wt=[]
  sect=[(.001,.214,-.044,.018,.029,2.),(.005,.214,-.044,.043,.057,2.),(.012,.212,-.043,.066,.079,2.),(.024,.210,-.040,.081,.091,1.98),(.040,.208,-.035,.082,.085,1.84),(.060,.203,-.027,.079,.074,1.57),(.085,.197,-.020,.082,.074,1.19),(.118,.187,-.014,.084,.080,.84),(.151,.174,-.010,.083,.084,.44),(.188,.155,.008,.080,.075,.17),(.222,.133,.030,.064,.057,0),(.250,.118,.043,.043,.042,0),(.273,.115,.040,.026,.029,0)]
  for z,x,y,rx,ry,b in sect:
   for j in range(J):
    t=(2*pi*j/J+pi)%(2*pi)-pi;u=sin(t);f=cos(t);front=max(0,f);g=1-smooth(.024,.065,z)
    # Three lobes are strongest toward the front, with toe valleys and flattened top planes.
    ridge=max(math.exp(-((t-q)/.242)**2) for q in (-.77,0.,.77));pad=smooth(.10,.45,front);lobe=(.039*ridge-.010)*pad*g
    vx=(rx+lobe*.65)*u;vy=-ry*f-lobe;spread=math.radians(10)*s*(1-smooth(.065,.15,z));co,si=cos(spread),sin(spread)
    vs.append((s*x+co*vx-si*vy,y+si*vx+co*vy,z+.014*(1-ridge)**1.3*pad*g*smooth(.003,.019,z)+.0015*(1-front)*g+.012*ridge*pad*math.exp(-((z-.044)/.018)**2)-.004*ridge*pad*g*smooth(.005,.018,z)));wt.append(pair(b,bn))
  C.mesh('Foot.Leg.'+sd,vs,cap(rings(len(sect),J),len(sect),J),'water',2,wt)
def ears(C):
 # Wing-shaped sculpt with asymmetrical feather edge and a sculpted central basin.
 # Positive front thickness is independently profiled from convex rear backing.
 for sd,s in [('L',1),('R',-1)]:
  n=['Ear.'+k+'.'+sd for k in ['Base','Mid','Tip']];J=48;vs=[];wg=[];uv=[]
  rs=[(0,.021,.026,.031),(.07,.043,.046,.048),(.16,.061,.055,.050),(.26,.073,.066,.044),(.36,.080,.072,.038),(.45,.079,.077,.037),(.54,.070,.075,.034),(.60,.065,.068,.034),(.65,.064,.047,.030),(.70,.060,.061,.029),(.77,.053,.057,.026),(.84,.043,.049,.021),(.88,.034,.025,.018),(.92,.026,.026,.013),(.96,.016,.016,.010),(.985,.008,.008,.006),(1,.001,.001,.001)]
  E=list(map(V,ear(s)));a=E[0];z=E[3];bt=E[1]+V((s*.010,.008,-.004));ct=E[2]+V((s*.010,.008,.008))
  def path(t):return (1-t)**3*a+3*(1-t)**2*t*bt+3*(1-t)*t*t*ct+t**3*z
  for t,w0,w1,thick in rs:
   p=path(t);d=(path(min(1,t+.008))-path(max(0,t-.008))).normalized()
   normal=V((s*.86,-.51,.05)).normalized();u=d.cross(normal).normalized();normal=u.cross(d).normalized()
   if u.y<0:u=-u
   for j in range(J):
    k=2*pi*j/J;co=cos(k);si=sin(k);wd=(w0 if co<0 else w1)
    # Fine rim, central depth and feather edge. Soft dish depression fades into padded root/tip.
    dish=.60*math.sin(pi*max(0,min(1,(t-.10)/.94)))**.7
    hf=thick*(.94-.78*dish*math.exp(-((co+.10)/.54)**2))-.0125*math.exp(-((co+.58)/.16)**2)*sin(pi*t)**1.15
    hb=thick*.93
    q=p+u*(wd*co)+normal*((hf if si>0 else hb)*si)
    vs.append(q);wg.append(pair(3*t-.40,n));uv.append((j/J,t))
  F=cap(rings(len(rs),J),len(rs),J)
  if sd=='L':F=[tuple(reversed(f)) for f in F] # mirrored pinna: reverse winding, preserve outward normals.
  C.mesh('Ear.Pinna.'+sd,vs,F,'fin',1,wg,1,uv)
def plume(C):
 # Closed volumetric plume, not a stretched flat ribbon. Scaffold from the side-photo
 # profile: short root, wide lower hooked roll, broad thick upper curled tip, narrower neck.
 from patterns import TAIL_PATHS,dist_paths
 rows=[(.105,.115,.140,.020),(.116,.106,.177,.030),(.136,.112,.230,.042),
       (.157,.143,.281,.054),(.184,.181,.343,.070),(.221,.247,.406,.088),
       (.263,.301,.454,.099),(.303,.310,.494,.110),(.339,.330,.524,.115),
       (.374,.337,.542,.117),(.411,.340,.545,.118),(.443,.342,.528,.108),
       (.470,.343,.498,.105),(.490,.342,.474,.104),(.505,.341,.470,.103),
       (.524,.339,.488,.104),(.554,.338,.508,.108),(.583,.336,.516,.111),
       (.612,.336,.518,.110),(.642,.338,.510,.105),(.673,.333,.490,.102),
       (.699,.361,.466,.078),(.715,.391,.437,.050),(.720,.406,.425,.020),(.722,.415,.416,.005)]
 fine=[]
 for i,cur in enumerate(rows[:-1]):
  fine.append(cur)
  if .22<cur[0]<.715:
   a,b=cur,rows[i+1];fine.append(tuple(.5*(x+y) for x,y in zip(a,b)))
 rows=fine+[rows[-1]]
 J=84;vs=[];wg=[];uv=[];n=['Tail.%02d'%i for i in range(1,6)]
 for z,y0,y1,rx in rows:
  cy=(y0+y1)*.5;ry=(y1-y0)*.5
  for j in range(J):
   t=2*pi*j/J;si,co=sin(t),cos(t);y=cy+ry*si
   d=dist_paths((y,z),TAIL_PATHS)
   # Smooth channel is carved into both flanks; the rolls possess their own
   # convex domes, joined at the core. There are no separate floating tail parts.
   deep=.022*math.exp(-(d/.012)**2)
   boss=.010*math.exp(-((y-.428)/.060)**2-((z-.606)/.065)**2)+.010*math.exp(-((y-.445)/.068)**2-((z-.402)/.060)**2)
   cross=(rx+(boss-deep)*abs(co)**2)*co
   val=0 if y<.16 else min(4,max(0,(y-.16)/.085*.85+(z-.12)*4.35))
   vs.append((cross+.017*smooth(.23,.70,z),y+.025*smooth(.24,.50,y),z));wg.append(pair(val,n));uv.append(((y-.08)/.50,(z-.10)/.64))
 C.mesh('Tail · twin cloud plume',vs,cap(rings(len(rows),J),len(rows),J),'tail',2,wg,1,uv)
