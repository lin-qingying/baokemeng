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
def hp(z,th):
 a=min(.99998,max(-.99998,(z-.673)/.169));r=sqrt(1-a*a);f=max(0,cos(th));m=math.exp(-((z-.584)/.040)**2)
 return V((.193*r*(1+.040*m)*sin(th),-.104-.169*r*cos(th)-.026*m*f*f,z))
def seam(th):return .579+.014*math.exp(-((abs(th)-1.08)/.28)**2)-.004*math.exp(-((abs(th)-.20)/.15)**2)
def head(C):
 J=64;vs=[];w=[];rows=[('lo',f) for f in [.0007,.023,.09,.23,.44,.66,.82,.94,1.]]+[('c',f) for f in [.12,.32,.53,.74,.88]]+[('up',f) for f in [0,.014,.047,.11,.22,.36,.51,.65,.77,.88,.955,.987,.9996]]
 for i,(kind,f) in enumerate(rows):
  for j in range(J):
   t=(2*pi*j/J+pi)%(2*pi)-pi;mid=seam(t);g=1-smooth(1.01,1.29,abs(t));gap=.0016+.0004*g
   if kind=='lo':z=.518+(mid-gap-.518)*f;v=hp(z,t);wa=g*min(1,.2+f)
   elif kind=='up':z=mid+gap+(.842-mid-gap)*f;v=hp(z,t);wa=0
   else:
    z=mid+(2*f-1)*gap;v=hp(z,t);ext=(.003+.033*sin(pi*f))*g;v.x-=ext*sin(t);v.y+=ext*cos(t);wa=g*(1-f)
   vs.append(v);w.append({'Head':1-wa,'Jaw':wa})
 F=rings(len(rows),J);M=[0]*len(F)
 for i in range(8,14):
  for j in range(J):
   if abs((2*pi*(j+.5)/J+pi)%(2*pi)-pi)<1.19:M[i*J+j]=2 if i==10 else 1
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
  d=V((sin(t),-cos(t),0));p,n,_,_=tree.ray_cast(V((0,-.104,z))+d*.36,-d,.48);return p+n*h if p else hp(z,t)+d*h
 for sd,s in [('L',1),('R',-1)]:
  U=15;K=14;vs=[];uv=[];cov=[]
  for i in range(K):
   v=i/(K-1)
   for j in range(U):
    u=j/(U-1);t=s*(.292+.617*u);z=.591+.168*v+.009*u;vs.append(proj(t,z,.0011));uv.append((u,v));cov.append(proj(t,.620+.004*(v-.5)+.016*u,.0011))
  F=[(i*U+j,i*U+j+1,(i+1)*U+j+1,(i+1)*U+j) for i in range(K-1) for j in range(U-1)];fm=[0]*len(F)
  # A separate pigmented eyelid fold shares this same morph and bone. In the
  # open state its strip sits below the skin. At full closure iris/sclera are
  # buried and only a tapered dark lid seam is visible, not a squashed white line.
  for j in range(len(cov)):
   p=cov[j];dr=V((p.x,p.y+.104,0)).normalized();cov[j]=p-dr*.0028
  start=len(vs);J=19
  for jj in range(J):
   a=jj/(J-1);t=s*(.332+.544*a);center=.620+.0095*a+.0025*sin(pi*a)
   for sg in [-1,1]:
    wid=.0019*sin(pi*a)**.65+.00008;vs.append(proj(t,center+sg*wid,-.004));cov.append(proj(t,center+sg*wid,.0013));uv.append((.5,.5))
  for jj in range(J-1):
   i=start+2*jj;F.append((i,i+2,i+3,i+1));fm.append(1)
  o=C.mesh('Eye.Pigment.'+sd,vs,F if s>0 else [f[::-1] for f in F],['eye','ink'],4,'Eye.'+sd,0,uv,fm);o.shape_key_add(name='Basis');k=o.shape_key_add(name='Blink.'+sd)
  for a,b in zip(k.data,cov):a.co=b
  for mt,t0,z0,dt,dz,slope in [('Nostril',.137,.597,.019,.003,.0028),('Cheek',1.002,.616,.115,.009,.0037)]:
   K=28;vs=[proj(s*t0,z0,.0011)]
   for j in range(K):
    t=2*pi*j/K;vs.append(proj(s*(t0+dt*cos(t)),z0+dz*sin(t)+slope*cos(t),.0011))
   ff=[(0,j+1,(j+1)%K+1) for j in range(K)];C.mesh(mt+'.'+sd,vs,ff if s>0 else [f[::-1] for f in ff],('ink' if mt=='Nostril' else 'mark'),4,'Head',0)
  # Short paired fangs belong to the upper jaw; angled inward down into closed-mouth overlap.
  p=proj(s*.83,seam(s*.83)+.0025,.0005);cts=[p+V((0,.0006,.003)),p,p+V((-s*.0005,-.0015,-.004)),p+V((-s*.0015,-.0018,-.010)),p+V((-s*.003,-.0014,-.016))]
  tube(C,'Fang.'+sd,cts,[.0075,.008,.007,.0045,.0005],[.004,.004,.003,.0015,.0005],'claw',4,'Head',12)
def shell(C):
 J=56;W=.216;H=.231;cz=.379;yy=.028
 # Paired shells meet at an everted ivory lip, thickening at shoulder and haunch notches.
 sp=[(-.177,.008),(-.176,.17),(-.17,.37),(-.155,.57),(-.134,.74),(-.103,.866),(-.062,.961),(-.024,.993),(-.012,1.001),(-.007,1.019),(.001,1.032),(.014,1.033),(.025,1.022),(.029,1.001),(.036,.999),(.068,.972),(.109,.885),(.151,.71),(.18,.502),(.202,.27),(.209,.006)]
 vs=[];uv=[];F=[];M=[]
 for dy,r in sp:
  for j in range(J):
   t=2*pi*j/J;u=r*cos(t);v=r*sin(t);ang=abs(cos(t));rim=math.exp(-((dy-.007)/.052)**2);notch=.018*(math.exp(-((v-.50)/.21)**2)+math.exp(-((v+.64)/.19)**2))*ang*rim
   vs.append((W*u*(1+.045*v),yy-.047*v+dy+notch,cz+H*v));uv.append(((u+1)/2,(v+1)/2))
 for i in range(len(sp)-1):
  for j in range(J):F.append((i*J+j,(i+1)*J+j,(i+1)*J+(j+1)%J,i*J+(j+1)%J));M.append(0 if i<8 else 1 if i<14 else 2)
 F+=[tuple(range(J)),tuple(reversed(range((len(sp)-1)*J,len(sp)*J)))];C.mesh('Shell · carapace rim and plastron',vs,F,['plastron','rim','carapace'],0,'Shell',1,uv,M+[0,2])
def limbs(C):
 for sd,s in [('L',1),('R',-1)]:
  L=limb(sd,'Arm');bn=[j+'.Arm.'+sd for j in ['Upper','Lower','End']];points=[];ws=[];hs=[];wt=[]
  for k,a,b in [(0,.040,.040),(.16,.060,.066),(.47,.067,.073),(.77,.068,.073),(1.05,.068,.069),(1.33,.061,.061),(1.67,.054,.053),(1.96,.049,.044),(2.27,.048,.037),(2.56,.045,.034),(2.79,.039,.030),(2.95,.023,.022),(3,.013,.013)]:
   i=min(2,int(k));points.append(L[i].lerp(L[i+1],k-i));ws.append(a);hs.append(b);wt.append(pair(max(0,k-.50),bn))
  # Use a cubic path, not piecewise tangent jumps at segment junctions.
  import mathutils.geometry as mg
  a=L[0];z=L[3];bt=a+V((s*.104,-.011,-.015));ct=z+V((-s*.049,.055,-.011))
  points=[(1-t)**3*a+3*(1-t)**2*t*bt+3*(1-t)*t*t*ct+t**3*z for t in np.linspace(0.,1.,len(points))]
  tube(C,'Flipper.Arm.'+sd,points,ws,hs,'water',2,wt,26)
  # Three distinct ivory claw tips split around a wide paddle.
  fw=(L[3]-L[2]).normalized();lat=V((0,0,1)).cross(fw).normalized();up=fw.cross(lat).normalized()
  for j,(dx,dz) in enumerate([(-.025,-.004),(0,.017),(.026,-.007)]):
   p=L[2].lerp(L[3],.76)+lat*dx+up*dz;di=(fw+lat*dx*8+up*.04).normalized();cts=[p+di*x+up*z for x,z in [(-.006,0),(.002,.001),(.013,.001),(.024,0),(.031,-.002)]]
   tube(C,'Claw.Arm.'+sd+'.'+str(j+1),cts,[.013,.014,.012,.007,.0008],[.010,.013,.010,.006,.0007],'claw',2,bn[-1],12)
  # Flattened digit-bearing feet flow into the hind legs: three distinct webbed blue toes, no painted claws.
  bn=[j+'.Leg.'+sd for j in ['Upper','Lower','End']];J=48;vs=[];wt=[]
  sect=[(.002,.202,-.009,.055,.064,2.),(.005,.201,-.010,.068,.075,2.),(.015,.200,-.009,.069,.072,2.),(.041,.198,-.001,.064,.062,1.75),(.068,.192,.004,.062,.060,1.45),(.097,.184,-.007,.068,.070,1.12),(.134,.174,-.020,.073,.077,.72),(.166,.159,-.011,.075,.072,.36),(.202,.144,.016,.069,.063,.10),(.237,.129,.034,.055,.046,0),(.252,.118,.039,.038,.036,0)]
  for z,x,y,rx,ry,b in sect:
   for j in range(J):
    t=(2*pi*j/J+pi)%(2*pi)-pi;u=sin(t);f=cos(t);front=max(0,f);g=1-smooth(.013,.050,z);ridge=max(max(0,1-abs(t-ang)/.36) for ang in [-.86,0,.86]);lobe=(.030*ridge-.003)*front*g
    vs.append((s*(x+.015*(1-smooth(.145,.25,z)))+(rx+.008+lobe)*u,y-(ry+.005+lobe)*f,z+.013*(1-ridge)*front**3*g+.001*(1-front)*g));wt.append(pair(b,bn))
  C.mesh('Foot.Leg.'+sd,vs,cap(rings(len(sect),J),len(sect),J),'water',2,wt)
def ears(C):
 # Anisotropic pinna blades: sculpted convex front, interior furrow, stepped trailing edge.
 for sd,s in [('L',1),('R',-1)]:
  E=list(map(V,ear(s)));n=['Ear.'+k+'.'+sd for k in ['Base','Mid','Tip']];J=28;vs=[];wg=[];uv=[]
  rs=[(0,.020,.027),(.20,.038,.043),(.47,.049,.049),(.72,.050,.052),(.95,.047,.050),(1.19,.044,.049),(1.47,.043,.046),(1.72,.040,.044),(1.89,.036,.041),(2.04,.031,.038),(2.22,.030,.033),(2.42,.024,.027),(2.65,.017,.020),(2.86,.008,.011),(2.96,.003,.005),(3,.0007,.001)]
  for k,thick,width in rs:
   i=min(2,int(k));p=E[i].lerp(E[i+1],k-i);normal=V((s*.66,-.77,.03)).normalized();d=(E[-1]-E[0]).normalized();u=d.cross(normal).normalized();normal=u.cross(d).normalized()
   for j in range(J):
    t=2*pi*j/J;co=cos(t);si=sin(t);edge=(.018*math.exp(-((k-1.15)/.08)**2)+.011*math.exp(-((k-2.15)/.105)**2))*max(0,-s*co)**3
    # preserve a fine raised interior fold, not a second painted ear.
    depth=thick*.55*(1-.62*max(0,si)*math.exp(-((co-.24*s)/.27)**2));vs.append(p+u*(1.32*width*co+s*edge*1.40)+normal*(depth*si));wg.append(pair(k-.43,n));uv.append(((co*s+1)/2,k/3))
  C.mesh('Ear.Pinna.'+sd,vs,cap(rings(len(rs),J),len(rs),J),'fin',1,wg,1,uv)
def plume(C):
 # One continuous inflated cloud; its two rolls are actual changes in silhouette plus recessed flanks.
 # Each section is a horizontal ellipse between the traced leading and trailing edges (Y,Z plane).
 rows=[(.113,.136,.191,.025),(.126,.099,.239,.043),(.150,.086,.298,.049),(.176,.100,.347,.055),(.211,.147,.402,.060),(.251,.220,.461,.062),(.294,.263,.499,.065),(.341,.280,.527,.069),(.391,.294,.539,.072),(.436,.300,.532,.074),(.470,.304,.508,.070),(.493,.306,.475,.067),(.500,.308,.463,.066),(.515,.310,.472,.069),(.548,.312,.484,.073),(.590,.315,.491,.076),(.634,.326,.488,.075),(.674,.343,.473,.068),(.704,.367,.449,.052),(.716,.388,.425,.027),(.719,.403,.414,.010)]
 # Face-side clefts around each independent whorl; normalized UV referenced by paint.py.
 pp=[[(.114,.166),(.220,.188),(.293,.241),(.332,.338),(.349,.465),(.356,.575),(.381,.634),(.416,.650),(.443,.638),(.452,.612),(.446,.587),(.427,.575),(.406,.579),(.397,.592),(.401,.603),(.413,.605)],[(.204,.162),(.289,.201),(.369,.261),(.432,.307),(.478,.343),(.499,.397),(.483,.433),(.448,.445),(.426,.426),(.427,.405),(.445,.398)]]
 pp=[np.array(x) for x in pp];J=72;vs=[];wg=[];uv=[]
 def dst(p,ln):
  a=ln[:-1];d=ln[1:]-a;t=np.clip(((p-a)*d).sum(1)/(d*d).sum(1),0,1);return np.linalg.norm(a+t[:,None]*d-p,axis=1).min()
 # Extra longitudinal loops resolve recessed furrows without baking high density into other meshes.
 fine=[]
 for i,cur in enumerate(rows[:-1]):
  nxt=rows[i+1];fine.append(cur)
  if cur[0]>.248:
   fine.append(tuple(.5*(a+b) for a,b in zip(cur,nxt)))
 rows=fine+[rows[-1]]
 for z,ya,yb,rx in rows:
  for j in range(J):
   t=2*pi*j/J;si=sin(t);co=cos(t);y=(ya+yb)/2+(yb-ya)/2*si;d=min(dst(np.array([y,z]),p) for p in pp);depth=.019*math.exp(-(d/.012)**2)-.013*(math.exp(-((y-.416)/.031)**2-((z-.606)/.032)**2)+math.exp(-((y-.450)/.040)**2-((z-.403)/.038)**2));vs.append(((rx-depth*abs(co)**2)*co,y+.075*smooth(.14,.45,y),z+.032*smooth(.27,.72,z)));uv.append(((y-.08)/.47,(z-.10)/.64));val=max(0,min(4,(y-.086)/.092+(z-.18)*3.4));wg.append(pair(val,['Tail.%02d'%i for i in range(1,6)]))
 C.mesh('Tail · twin cloud plume',vs,cap(rings(len(rows),J),len(rows),J),'tail',2,wg,1,uv)
