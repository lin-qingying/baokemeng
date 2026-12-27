body=next(o for o in objects if o.name=='Skin.Continuous');e=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
def skinx(y,z):
 ok,p,n,_=e.ray_cast((1,y,z),(-1,0,0));return p.x if ok else .075
def lidmap(y,v):
 # y runs 0 at inner rostral commissure, 1 at lifted temporal corner.
 yy=-.387+.128*y
 top=1.632-.019*y+.011*sin(pi*y);bot=1.632-.020*y-.020*sin(pi*y)
 return yy,bot+(top-bot)*v
for si,s in [('L',1),('R',-1)]:
 hn='Head'; lid='Lid.'+si;ey='Eye.'+si
 # single sided compact, closed convex lens surfaces; region weight folds in accord with upper-lid controller
 def patch(n,us,vs,shape,ma,dep,wfunc):
  c=Cage(n+'.'+si,4);front=[];back=[]
  for row in range(vs+1):
   a=[];b=[]
   for col in range(us+1):
    u,v=shape(col/us,row/vs); yy,zz=lidmap(u,v); xx=skinx(yy,zz)
    a.append(c.vert((s*(xx+dep),yy,zz),wfunc(u,v)));b.append(c.vert((s*(xx+dep-.002),yy,zz),wfunc(u,v)))
   front.append(a);back.append(b)
  for row in range(vs):
   for col in range(us):
    for layers in (front,back):c.face((layers[row][col],layers[row][col+1],layers[row+1][col+1],layers[row+1][col]),ma)
  for top0 in (0,vs):
   for col in range(us):c.face([front[top0][col],front[top0][col+1],back[top0][col+1],back[top0][col]],ma)
  for ed in (0,us):
   for row in range(vs):c.face([front[row][ed],front[row+1][ed],back[row+1][ed],back[row][ed]],ma)
  c.object(0)
 def socket(a,b):return (.012+.976*a,.035+.930*b)
 patch('Sclera',12,3,socket,'Eye',.0024,lambda u,v:mix(hn,lid,.13+.87*v))
 def iris(a,b):return (.229+.31*a+.050*(2*b-1)**2, .07+.87*b)
 patch('Iris',6,5,iris,'Iris',.0037,lambda u,v:mix(ey,lid,v))
 patch('Pupil',5,5,lambda a,b:(.271+.15*a+.035*(2*b-1)**2,.13+.77*b),'Pupil',.0046,lambda u,v:mix(ey,lid,v))
 patch('Eye.Glint',4,3,lambda a,b:(.258+.102*a,.64+.19*b),'Eye',.0055,lambda u,v:mix(ey,lid,v))
 # dark upper lid rim, tapered lower lid ink, subtle wide sculpted brow hood
 for typ,vals in [('Upper',[.04,.25,.54,.77,.96]),('Lower',[.08,.30,.57,.77,.95])]:
  up=typ=='Upper'; pts=[]
  for u in vals:
   yy,zz=lidmap(u,.98 if up else .02);pts.append((s*(skinx(yy,zz)+.003),yy,zz))
  tube('LidLine.'+typ+'.'+si,pts,[.0016,.0033,.0037,.0028,.0012] if up else [.0009,.0018,.0018,.0014,.0007],lid if up else hn,'Naris',4,8,(0,0,1))
 brow=[]
 for u in [.02,.22,.52,.8,.99]:
  yy,zz=lidmap(u,.98);zz+=.008;brow.append((s*(skinx(yy,zz)-.002),yy,zz))
 tube('Brow.'+si,brow,[.004,.012,.016,.014,.004],hn,'Skin',1,10,(0,0,1))
 tube('Horn.'+si,[side(p,s) for p in [(.078,-.247,1.606),(.099,-.211,1.627),(.116,-.158,1.631),(.133,-.086,1.615),(.147,-.020,1.589),(.156,.019,1.577)]],[(.045,.044),(.043,.047),(.032,.037),(.022,.026),(.010,.014),(.002,.003)],hn,'Skin',1,12)
 # pierced nostril illusion: horizontal slot on dorsal-lateral snout, rim tone natural
 p=(.045,-.455,1.651);yy=p[1];zz=p[2]
 yy1=yy-.015;zz1=zz-.003;yy2=yy+.012;zz2=zz+.005
 tube('Nostril.'+si,[(s*(skinx(y,z)+.0017),y,z) for y,z in [(yy1,zz1),(yy-.007,zz),(yy+.002,zz+.003),(yy2,zz2)]],[.001,.004,.0045,.001],'Head','Naris',4,8,(0,0,1))
# lower jaw (upper face is dark mucosa), inset tongue and canine teeth
pts=[(0,-.235,1.508),(0,-.275,1.513),(0,-.323,1.521),(0,-.366,1.535),(0,-.410,1.554),(0,-.451,1.565),(0,-.481,1.572),(0,-.496,1.580)]
tube('Mandible',pts,[(.074,.037),(.112,.054),(.117,.053),(.103,.046),(.092,.040),(.079,.035),(.064,.026),(.036,.018)],'Jaw',lambda i,j:'Lip' if 2<=j<=5 and i>2 else 'Skin',1,16)
oval('Tongue',(0,-.39,1.570),(1,0,0),(0,-.98,.2),.062,.070,.009,'Tongue','Jaw')
for si,s in [('L',1),('R',-1)]:
 for j,(x,y,z,r) in enumerate([(.078,-.422,1.587,.014)]):
  tube(f'Canine.{j+1}.{si}',[side((x,y,z+.007),s),side((x,y,z),s),side((x+.001,y+.003,z-.010),s),side((x-.001,y+.007,z-.029 if j==0 else z-.019),s)],[r*.77,r,r*.75,.0012],'Head','Claw',4,8)
# Closed, sewn airfoil strips. The front-to-back material boundary runs ON the same mesh;
# the forearm and leading ridge are thickened in the cross-section, with no overlay spars.
for si,s in [('L',1),('R',-1)]:
 ba,fo,ha=chains['Wing',si][0];ray='Wing.Ray.'+si
 # x,z of leading and trailing edge ; y follows the bend and backward sweep
 shape=[(.122,.907,.130,.862),(.160,.934,.160,.863),(.218,.970,.217,.852),(.259,.990,.259,.835),(.305,1.010,.307,.783),(.321,1.019,.324,.825),(.382,1.051,.382,.883),(.444,1.115,.447,.907),(.513,1.151,.514,.914),(.584,1.325,.584,.888),(.635,1.456,.639,.823),(.662,1.489,.662,.738),(.678,1.494,.680,.778),(.716,1.486,.721,.857),(.782,1.474,.783,.928),(.861,1.450,.862,.976),(.933,1.382,.938,.990),(1.010,1.32,1.007,.975),(1.07,1.228,1.076,.937),(1.116,1.139,1.115,.889),(1.159,1.034,1.143,.841),(1.173,.944,1.157,.792),(1.182,.839,1.174,.704),(1.187,.720,1.185,.675)]
 c=Cage('Patagium.'+si,2); prev=None
 path=[(0,0),(.02,-.75),(.055,-1),(.11,-.65),(.23,-.25),(.46,-.24),(.72,-.21),(.89,-.18),(.97,-.13),(1,0),(.97,.12),(.89,.18),(.72,.20),(.46,.24),(.23,.25),(.11,.55),(.055,.90),(.02,.70)]
 for i,(xt,zt,xb,zb) in enumerate(shape):
  yt=.094+.30*(xt-.122)/1.055+.012*sin(pi*xt);yb=yt+.023+.108*max(0,1-abs(xt-.67)/.53)
  if i>=19:yb=yt+.014*max(0,(23-i)/4)
  if i<2:yb=yt+.007
  thick=(.040 if i<7 else .031 if i<14 else .025 if i<20 else .018)*(.65 if i==0 else 1)*(.26 if i==23 else 1)
  rr=[]
  for f,th in path:
   x=xt*(1-f)+xb*f;z=zt*(1-f)+zb*f
   # smooth tension troughs, ridge along wrist-to-central-cusp line
   yy=yt*(1-f)+yb*f+.067*sin(pi*f)*min(1,(i+1)/4,(24-i)/3)-.039*sin(pi*f)*math.exp(-((x-.663)/.038)**2)
   yy+=th*thick; 
   if i<=6:wt=mix('Chest',ba,.4+.6*min(1,i/3));wb=wt
   elif i<11:wt=mix(ba,fo,min(1,(i-6)/3));wb=mix(ba,ray,(i-6)/5)
   else:wt=mix(fo,ha,min(1,(i-10)/3));wb=mix(ray,ha,min(1,max(0,(i-12)/3)))
   rr.append(c.vert(side((x,yy,z),s),mix(wt,wb,f)))
  if prev:c.join(prev,rr,lambda j:('WingFold' if i==12 and j>=3 else 'Wing') if 2<=j<=8 else 'Skin')
  else:
   c.face((rr[0],rr[1],rr[17]));c.face((rr[8],rr[9],rr[10]))
   for jj in range(1,8):c.face((rr[jj],rr[jj+1],rr[17-jj],rr[18-jj]))
  prev=rr
 rr=prev;c.face((rr[0],rr[1],rr[17]));c.face((rr[8],rr[9],rr[10]))
 for jj in range(1,8):c.face((rr[jj],rr[jj+1],rr[17-jj],rr[18-jj]))
 c.object(1)
 tube('Wing.WristSpur.'+si,[side(p,s) for p in [(.650,.259,1.468),(.662,.263,1.492),(.668,.271,1.521),(.657,.278,1.551),(.651,.282,1.562)]],[.031,.026,.019,.014,.005],fo,'Skin',2,10,(0,1,0))
# Paint continuous fire on 3D lobed silhouette with wrapped hand-shaped flame boundaries.
fireimg=bpy.data.images.new('Tail fire • branching tongues',width=256,height=256,alpha=False);buf=array.array('f')
for iy in range(256):
 h=(iy+.5)/256
 for ix in range(256):
  a=2*pi*(ix+.5)/256
  y0=.29+(.065*sin(3*a-.8)+.06*cos(2*a+.5)) + .22*(max(0,cos(2*a+1.2))**5)
  y1=.53+.12*sin(3*a+1.1)+.25*(max(0,cos(3*a+1.85))**4)
  A=min(1,max(0,(h-y0)*25+.5));B=min(1,max(0,(h-y1)*24+.5));rgb=[((1-B)*((1-A)*x+A*y)+B*z)/255 for x,y,z in zip((255,230,104),(255,165,48),(244,77,41))];buf.extend((*rgb,1))
fireimg.pixels.foreach_set(buf);fireimg.pack(); mm=M['Fire'].copy();mm.name='Fire · living heat';M['LivingFire']=mm;imn=mm.node_tree.nodes.new('ShaderNodeTexImage');imn.image=fireimg;bs=mm.node_tree.nodes['Principled BSDF'];mm.node_tree.links.new(imn.outputs['Color'],bs.inputs['Base Color']);mm.node_tree.links.new(imn.outputs['Color'],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.17
C=Cage('Flame.Corona',3);p0=V(tail[-1]);nn=18;prev=None
for i,(h,r,xc,yc,fl) in enumerate([(-.025,.021,0,0,.00),(.003,.044,0,0,.00),(.040,.072,.008,0,.007),(.080,.081,.015,0,.032),(.132,.069,.023,.008,.051),(.175,.047,.027,.014,.050),(.212,.042,.036,.012,.048),(.248,.029,.024,.007,.030),(.284,.019,.017,-.004,.014),(.322,.010,.027,-.013,.006),(.354,.003,.046,-.016,0)]):
 ps=[]
 for j in range(nn):
  a=2*pi*j/nn;lob=(.5+.5*cos(3*a-1.1-h*6))**2;rad=r*(.83+.25*lob+.072*sin(2*a+h*8));dx=rad*cos(a);dy=.80*rad*sin(a)
  ps.append(p0+V((xc+dx,yc+dy,h+fl*(lob-.35))))
 rr=C.ring(ps,'Flame')
 if prev is not None:
  for j in range(nn):
   k=(j+1)%nn;ii=(prev[j],prev[k],rr[k],rr[j]);C.face(ii,'LivingFire',[(jj/nn,max(.001,min(.999,(C.v[idx].z-p0.z+.025)/.38))) for jj,idx in zip((j,j+1,j+1,j),ii)])
 else:C.cap(rr,'LivingFire')
 prev=rr
C.cap(prev,'LivingFire');C.object()
# Secondary lateral tongues rise from within the common broad base, defining the flicker in silhouette.
for nm,cs,rs in [('L',[(-.014,.001,.035),(-.039,.002,.079),(-.060,.004,.114),(-.074,.009,.147),(-.070,.006,.181),(-.081,.009,.201)],[.026,.034,.029,.017,.009,.002]),('R',[(.034,.012,.080),(.070,.014,.124),(.081,.014,.154),(.077,.012,.181),(.084,.012,.213)],[.023,.027,.019,.010,.002])]:
 tube('Flame.Tongue.'+nm,[p0+V(q) for q in cs],rs,'Flame','Fire',3,10)
