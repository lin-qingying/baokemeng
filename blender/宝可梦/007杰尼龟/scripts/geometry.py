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
# Sagittal reconstruction of round cranium and short projecting front bill.
def hp(z,th):
 a=max(-.99998,min(.99998,(z-.403)/.102));r=math.sqrt(1-a*a);f=max(0,cos(th))
 snout=.014*math.exp(-((z-.364)/.029)**2)*f**2
 return V((.124*r*(1+.026*math.exp(-((a+.30)/.29)**2))*sin(th),-.042-.109*r*cos(th)-snout,z))
def seam(th):
 return .363+.0058*math.exp(-((abs(th)-.98)/.23)**2)-.0028*math.exp(-((abs(th)-.19)/.12)**2)
def head(C):
 J=64;vs=[];w=[];fs=[];fm=[];rows=[('lo',f) for f in [.0005,.035,.12,.28,.51,.72,.88,.96,1]]+[('groove',f) for f in [.15,.45,.70,.85]]+[('up',f) for f in [0,.012,.045,.10,.21,.34,.49,.64,.77,.88,.956,.99,.9996]]
 for i,(kind,f) in enumerate(rows):
  for j in range(J):
   th=2*pi*j/J;th=(th+pi)%(2*pi)-pi;mid=seam(th);gate=1-smooth(.89,1.16,abs(th));gap=.0010+.00026*gate
   if kind=='lo':z=.301+(mid-gap-.301)*f;wgt=gate*min(1,.30+f);p=hp(z,th)
   elif kind=='up':z=(mid+gap)+(.505-mid-gap)*f;wgt=0;p=hp(z,th)
   else:
    z=(mid-gap)*(1-f)+(mid+gap)*f;wgt=gate*(1-f);p=hp(z,th);depth=gate*(.002+.024*sin(f*pi));p.x-=depth*sin(th);p.y+=depth*cos(th)
   vs.append(p);w.append({'Head':1-wgt,'Jaw':wgt})
 fs=rings(len(rows),J);fm=[0]*len(fs)
 for i in range(len(rows)-1):
  for j in range(J):
   th=abs((2*pi*(j+.5)/J+pi)%(2*pi)-pi)
   if 8<=i<=12 and th<1.08:fm[i*J+j]=1 if not(i==9 and th<.63) else 2
 cap(fs,len(rows),J);fm.extend([0,0]);o=C.mesh('Head · sculpted mouth pocket',vs,fs,['water','mouth','tongue'],1,w,1,fm=fm);return o
def ell(C,n,cen,rad,mat,col,w,seg=20):
 J=seg;K=12;v=[]
 for i in range(K):
  a=-pi/2+.01+(pi-.02)*i/(K-1)
  for j in range(J):
   t=2*pi*j/J;v.append(V(cen)+V((rad[0]*cos(a)*sin(t),-rad[1]*cos(a)*cos(t),rad[2]*sin(a))))
 return C.mesh(n,v,cap(rings(K,J),K,J),mat,col,w)
def face(C,head):
 bpy.context.view_layer.update();tree=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
 def project(th,z,lift):
  d=V((sin(th),-cos(th),0));p,n,i,dist=tree.ray_cast(V((0,-.042,z))+d*.3,-d,.4);return p+n*lift if p else hp(z,th)+d*lift
 for side,sg in [('L',1),('R',-1)]:
  U=12;K=13;v=[];vclosed=[];UV=[]
  for i in range(K):
   t=i/(K-1)
   for j in range(U):
    u=j/(U-1);th=sg*(.347+.690*u);z=.386+.078*t+.002*(u-.5);v.append(project(th,z,.00065));vclosed.append(project(th,.386+.078*.29+.0029*(t-.5)+.003*(u-.5)**2,-.0018));UV.append((u,t))
  fs=[(i*U+j,i*U+j+1,(i+1)*U+j+1,(i+1)*U+j) for i in range(K-1) for j in range(U-1)]
  fm=[0]*len(fs)
  # Eyelid edge is physically tucked below the skull while open. During Blink the pigmented eye
  # rolls just behind the face and the blue-grey crease appears on its surface: no white iris slit.
  start=len(v);L=19
  for row in range(2):
   for j in range(L):
    u=j/(L-1);th=sg*(.414+.548*u);curve=.404+.0018*math.cos(2*pi*u);h=.00125*max(.06,sin(pi*u))**.65
    vv=curve+h*(-1 if row==0 else 1)
    v.append(project(th,vv,-.0028));vclosed.append(project(th,vv,.00083));UV.append((0,0))
  for j in range(L-1):fs.append((start+j,start+j+1,start+L+j+1,start+L+j));fm.append(1)
  if sg<0:fs=[f[::-1] for f in fs]
  o=C.mesh('Eye.Pigment.'+side,v,fs,['eye','lid crease'],4,'Eye.'+side,0,UV,fm);o.shape_key_add(name='Basis');k=o.shape_key_add(name='Blink.'+side)
  for a,b in zip(k.data,vclosed):a.co=b
  for mx,mz,tw,ht,label in [(.171,.380,.017,.0018,'Nostril'),(.710,.464,.082,.0013,'Brow')]:
   ctr=project(sg*mx,mz,.00055);v=[ctr];J=20
   for j in range(J):
    t=2*pi*j/J;u=cos(t);v.append(project(sg*(mx+tw*u),mz+ht*sin(t)+(.0014 if label=='Brow' else .0006)*u,.0006))
   fs=[(0,j+1,(j+1)%J+1) for j in range(J)]
   if sg<0:fs=[f[::-1] for f in fs]
   C.mesh(label+'.'+side,v,fs,'soft line',4,'Head',0)
def shell(C):
 J=48;W=.128;H=.130;cz=.198;y=.018
 # Profile rows front apex -> raised ivory seam -> chestnut dome apex.
 spec=[(-.080,.012),(-.078,.19),(-.074,.39),(-.065,.60),(-.053,.78),(-.035,.91),(-.015,.984),(-.007,.997),(-.005,1.012),(.000,1.022),(.009,1.025),(.0155,1.013),(.018,.994),(.023,.991),(.041,.955),(.062,.85),(.079,.69),(.090,.49),(.097,.255),(.099,.012)]
 v=[];uv=[];M=[];F=[]
 for dy,r in spec:
  for j in range(J):
   t=2*pi*j/J;u=r*cos(t);h=r*sin(t);v.append((W*u*(1+.035*h),y-.024*h+dy,cz+H*h));uv.append(((u+1)*.5,(h+1)*.5))
 for i in range(len(spec)-1):
  for j in range(J):
   F.append((i*J+j,(i+1)*J+j,(i+1)*J+(j+1)%J,i*J+(j+1)%J));M.append(0 if i<7 else 1 if i<14 else 2)
 F.extend([tuple(range(J)),tuple(reversed(range((len(spec)-1)*J,len(spec)*J)))]);M.extend([0,2])
 C.mesh('Shell · carapace rim and plastron',v,F,['plastron','rim','carapace'],0,'Shell',1,uv,M)
def limbs(C):
 for side,s in [('L',1),('R',-1)]:
  arm=limb(side,'Arm');bn=['Upper.Arm.'+side,'Lower.Arm.'+side,'End.Arm.'+side]
  # Webbed paddle: three integrated tapered fingertips, not detached claws.
  J=40;v=[];wg=[];shape=[(.0,.014,.016),(.20,.030,.029),(.52,.034,.033),(.85,.034,.034),(1.14,.034,.031),(1.48,.033,.027),(1.80,.028,.021),(2.02,.0252,.0142),(2.25,.025,.0112),(2.53,.025,.008),(2.78,.026,.0042),(2.90,.025,.0021)]
  for ti,wide,thick in shape:
   i=min(2,int(ti));frac=ti-i;center=arm[i].lerp(arm[i+1],frac);vec=(arm[min(3,i+1)]-arm[max(0,i-0)]).normalized()
   # A constant smoothly varying tangent avoids wrinkling at the elbow.
   vec=((arm[1]-arm[0]).normalized()*(1-smooth(.3,1.4,ti))+(arm[3]-arm[1]).normalized()*smooth(.3,1.4,ti)).normalized();lat=V((0,0,1)).cross(vec).normalized();up=vec.cross(lat).normalized()
   for j in range(J):
    t=2*pi*j/J;u=cos(t);h=sin(t);lob=(-.005+.014*max(0,1-abs(u)*3.1)+.017*max(0,1-abs(abs(u)-.86)*4.1))*smooth(2.05,2.81,ti);v.append(center+lat*wide*u+up*thick*h+vec*lob);wg.append(pair(min(2,max(0,ti-.50)),bn))
  F=rings(len(shape),J);F.append(tuple(reversed(range(J))));base=(len(shape)-1)*J
  for j in range(J//2):
   faceidx=[base+j,base+j+1,base+((-j-1)%J),base+((-j)%J)];uniq=list(dict.fromkeys(faceidx));F.append(tuple(uniq))
  C.mesh('Flipper.Arm.'+side,v,F,'water',2,wg)
  # Hindleg / ankle / sole, toe crenellations cut into the same closed quad cage.
  bn=['Upper.Leg.'+side,'Lower.Leg.'+side,'End.Leg.'+side];v=[];wg=[]
  sect=[(.002,.102,-.002,.031,.038,2.),(.004,.102,-.003,.041,.047,2.),(.012,.101,-.002,.042,.045,2.),(.021,.101,.0,.039,.037,1.8),(.038,.098,.003,.040,.036,1.55),(.058,.094,.001,.043,.041,1.15),(.081,.091,-.002,.042,.042,.75),(.104,.082,.003,.039,.039,.25),(.125,.069,.014,.031,.030,0),(.138,.063,.018,.018,.019,0)]
  for z,x,y,rx,ry,b in sect:
   for j in range(J):
    t=(2*pi*j/J+pi)%(2*pi)-pi;u=sin(t);f=cos(t);front=max(0,f);G=(1-smooth(.009,.033,z));ridge=max(max(0,1-abs(t-ang)/.33) for ang in [-.79,0,.79]);lobe=(.022*ridge-.003)*front*G;dz=.010*(1-ridge)*front**3*G
    v.append((s*x+(rx+lobe)*u,y-(ry+lobe)*f,z+dz+.001*(1-front)*G));wg.append(pair(b,bn))
  C.mesh('Foot.Leg.'+side,v,cap(rings(len(sect),J),len(sect),J),'water',2,wg)
def curled(C):
 # Continuous inflated tail with bilateral rolled flank and actual shallow helical relief.
 # Tail is a filled lobe; a tubular spring would leave a false hole.
 rows=[(.038,.112,.020,.023),(.063,.098,.029,.028),(.087,.083,.034,.029),(.110,.073,.038,.026),(.135,.070,.044,.030),(.154,.075,.051,.039),(.175,.085,.055,.051),(.194,.095,.056,.058),(.213,.098,.051,.058),(.231,.099,.043,.052),(.245,.101,.033,.040),(.255,.103,.021,.026),(.261,.104,.006,.008)]
 J=40;Vt=[];wg=[];uv=[];bn=['Tail.%02d'%i for i in range(1,6)]
 for i,(y,z,rx,rz) in enumerate(rows):
  for j in range(J):
   t=2*pi*j/J;xx=cos(t);zz=sin(t);h=z+rz*zz;u=(y-.038)/.223;vv=(h-.03)/.13
   path=[(.72,.11),(.62,.18),(.57,.31),(.576,.46),(.63,.573),(.72,.631),(.79,.613),(.825,.557),(.83,.521)]
   def dist(a,b):
    p=np.array([u,vv]);a=np.array(a);b=np.array(b);d=b-a;return np.linalg.norm(p-a-d*max(0,min(1,np.dot(p-a,d)/np.dot(d,d))))
   dd=min(dist(a,b) for a,b in zip(path,path[1:]));relief=.0030*math.exp(-(dd/.040)**2)
   Vt.append(tailref((xx*(rx-relief*abs(xx)**2),y,h)));wg.append(pair(min(4,max(0,(y-.058)/.037)),bn));uv.append((u,vv))
 F=rings(len(rows),J);F=cap(F,len(rows),J);F=[f[::-1] for f in F];C.mesh('Tail · rolled water curl',Vt,F,'tail',2,wg,1,uv)
