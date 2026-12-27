# One manifold surface joins nape, skull, snout, belly, arm and thigh roots, tail.
C=Cage('Skin.Continuous',0);rows=[];N=32
for y,z,rx,ry,tilt,w in torso:
 a=radians(tilt); pts=[(rx*sin(2*pi*j/N),y-ry*cos(2*pi*j/N)*cos(a),z-ry*cos(2*pi*j/N)*sin(a)*(1-.35*min(1,max(0,(-y-.31)/.09)) if cos(2*pi*j/N)>0 else 1)) for j in range(N)];rows.append(C.ring(pts,w))
# paint UV only on torso: accurate eggoid ventral patch (art), no raised appliqué
import array
img=bpy.data.images.new('Ventral marking • hand-defined',width=512,height=384,alpha=False)
px=array.array('f')
for iy in range(384):
 z=(iy+.5)/384*1.72
 # egg-shaped patch: upper extremity upper chest, wraps to underside near pelvis.
 half=max(0,(1-((z-.49)/.465)**2))**.50 * (1.00+.46*max(0,min(1,(z-.44)/.47)))
 for ix in range(512):
  th=abs(((ix+.5)/512-.5)*2*pi);d=0 if not half else min(1,max(0,(half-th)*50+.5))
  rgb=tuple((c*(1-d)+v*d)/255 for c,v in zip((232,142,73),(245,219,159)));px.extend((*rgb,1))
img.pixels.foreach_set(px);img.pack();m=M['Skin'].copy();m.name='Skin · ventral paint';M['Body']=m
imn=m.node_tree.nodes.new('ShaderNodeTexImage');imn.image=img;m.node_tree.links.new(imn.outputs['Color'],m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
holes=[];rings={}
for s,si,mid in [(1,'L',8),(-1,'R',24)]:
 holes.extend([('Arm.'+si,mid-3,mid+3,7,10),('Leg.'+si,mid-4,mid+4,2,6)])
holes.append(('Tail',13,19,2,6))
for name,l,r,lo,hi in holes:
 ring=[rows[lo][j%N] for j in range(l,r)]+[rows[i][r%N] for i in range(lo,hi)]+[rows[hi][j%N] for j in range(r,l,-1)]+[rows[i][l%N] for i in range(hi,lo,-1)];rings[name]=ring
for i in range(len(rows)-1):
 for j in range(N):
  if any(l<=j<r and lo<=i<hi for _,l,r,lo,hi in holes):continue
  k=(j+1)%N;ids=(rows[i][j],rows[i][k],rows[i+1][k],rows[i+1][j])
  uv=[((j/N+.5)%1,torso[i][1]/1.72),(((j+1)/N+.5)%1,torso[i][1]/1.72),(((j+1)/N+.5)%1,torso[i+1][1]/1.72),((j/N+.5)%1,torso[i+1][1]/1.72)]
  if j==15:uv[1]=(1,uv[1][1]);uv[2]=(1,uv[2][1])
  C.face(ids,'Body' if i<11 else ('Lip' if i>=19 and (j<=2 or j>=29) else 'Skin'),uv)
C.cap(rows[0],'Body'); C.cap(rows[-1])
skin_bias={}
def bridge_path(name,cs,rs,ws,hint=(1,0,0),tailmat=False):
 ring=rings[name];tailcoords={ix:(.82,.49/1.72) for ix in ring};cnt=len(ring); a=V(cs[0]); prev=None
 for i,p in enumerate(cs):
  p=V(p);tan=V(cs[min(len(cs)-1,i+1)])-(V(cs[i-1]) if i else sum((C.v[v] for v in ring),V())/cnt);u,v=stable_frame(tan,hint);rx,ry=rs[i] if isinstance(rs[i],tuple) else (rs[i],rs[i]);ps=[p+rx*u*cos(2*pi*j/cnt)+ry*v*sin(2*pi*j/cnt) for j in range(cnt)]
  if i==0:
   # pick registration minimizing bridge lengths at actual joint rather than twisting skin.
   best=min((sum((C.v[ring[j]]-ps[(k+sg*j)%cnt]).length_squared for j in range(cnt)),k,sg) for k in range(cnt) for sg in (-1,1));_,shift,sign=best
  ordered=[ps[(shift+sign*j)%cnt] for j in range(cnt)];new=C.ring(ordered,ws[i])
  if name.startswith('Leg'):
   for vtx in new:skin_bias[vtx]=min(.59,.38+.14*i)
  if tailmat:
   cutoff=-1.5+1.18*min(1,(i+.5)/4)
   for j,ix in enumerate(new):
    az=2*pi*((shift+sign*j)%cnt)/cnt;delta=cos(az)-cutoff
    tailcoords[ix]=(.5+(1.03+.75*delta)/(2*pi),.49/1.72)
   for j in range(cnt):
    k=(j+1)%cnt;ids=(ring[j],ring[k],new[k],new[j]);C.face(ids,'Body', [tailcoords[ii] for ii in ids])
  else:C.join(ring,new)
  ring=new
 C.cap(ring)
for si,s in [('L',1),('R',-1)]:
 b,f,h=chains['Arm',si][0];cs=[(.254,-.053,.908),(.302,-.059,.922),(.359,-.057,.933),arm[1],(.424,-.079,.910),(.444,-.10,.867),arm[2],(.498,-.161,.813),(.512,-.185,.79),(.521,-.199,.775)]
 bridge_path('Arm.'+si,[side(p,s) for p in cs],[(.093,.084),.067,.059,.058,.053,.053,.049,(.063,.054),(.071,.045),(.051,.033)],[mix('Chest',b,.67),b,b,mix(b,f,.45),f,f,mix(f,h,.45),h,h,h],hint=(0,0,1))
 b,f,h=chains['Leg',si][0];cs=[(.328,.055,.441),(.368,.017,.408),(.384,-.055,.353),leg[1],(.391,-.052,.248),(.397,-.005,.204),(.400,.026,.148),leg[2],(.411,.00,.075),(.421,-.075,.066),(.435,-.14,.060),(.44,-.170,.053)]
 bridge_path('Leg.'+si,[side(p,s) for p in cs],[(.176,.161),(.169,.151),(.157,.138),(.13,.116),(.102,.105),(.083,.091),(.071,.082),(.077,.071),(.102,.066),(.122,.058),(.110,.048),(.088,.037)],[mix('Hips',b,.55),b,b,mix(b,f,.45),f,f,f,mix(f,h,.6),h,h,h,h],hint=(1,0,0))
 # three curved toes and three fingertips each; cream nails have rooted sockets
 for j in [-1,0,1]:
  h='Foot.Leg.'+si;cs=[(.433+j*.064,-.104,.062),(.438+j*.078,-.161,.057),(.443+j*.088,-.201+.019*abs(j),.050),(.444+j*.094,-.223+.020*abs(j),.044)]
  tube(f'Toe.{j+2}.{si}',[side(p,s) for p in cs],[.041,.046,.036,.024],h,seg=10)
  p=cs[-1];cs2=[(p[0]-j*.009,p[1]+.032,p[2]+.01),(p[0],p[1]+.013,p[2]+.008),(p[0]+j*.013,p[1]-.022,p[2]+.003),(p[0]+j*.022,p[1]-.064,p[2]-.032)]
  tube(f'Claw.Toe.{j+2}.{si}',[side(q,s) for q in cs2],[.023,.033,.026,.002],h,'Claw',seg=10)
  h='Hand.Arm.'+si; base=(.51+j*.037,-.186,.788);q=(.52+j*.063,-.22+.01*abs(j),.762);r=(.526+j*.081,-.249+.037*abs(j),.727);t=(.525+j*.080,-.258+.039*abs(j),.701)
  tube(f'Finger.{j+2}.{si}',[side(p,s) for p in [base,q,r,t]],[.032,.039,.032,.019],h)
  tube(f'Claw.Finger.{j+2}.{si}',[side(p,s) for p in [r,t,(t[0]-.004,t[1]+.001,t[2]-.028)]],[.016,.019,.002],h,'Claw',seg=8)
tcs=[V(tail[0]).lerp(V(tail[1]),.39)];trs=[.147];tws=[mix('Hips','Tail.01',.6)]
rad=[.160,.153,.149,.125,.089,.062,.042,.031,.019]
for i in range(1,len(tail)):
 tcs.extend([V(tail[i-1]).lerp(V(tail[i]),.70),V(tail[i])]);trs.extend([rad[i]*.3+rad[i-1]*.7,rad[i]]);cur='Tail.%02d'%i; nex='Tail.%02d'%(i+1) if i<len(tail)-1 else 'Flame';tws.extend([cur,mix(cur,nex,.5)])
bridge_path('Tail',tcs,trs,tws,hint=(0,0,1),tailmat=True)
# Remove isolated control cage vertices underneath removed branch patches.
used=sorted(set(x for f in C.f for x in f));idx={x:i for i,x in enumerate(used)};skin_bias={idx[k]:v for k,v in skin_bias.items() if k in idx};C.v=[C.v[j] for j in used];C.w=[C.w[j] for j in used];C.f=[tuple(idx[j] for j in f) for f in C.f]
# Carry the same ventral projection across body/hip bridge. No UV edge at the socket.
from math import atan2
for i,f in enumerate(C.f):
 pts=[C.v[j] for j in f];ctr=sum(pts,V())/len(pts)
 if C.m[i] in ('Skin','Body') and ctr.z<1.04 and ctr.y < .32:
  uv=[]
  for vi,q in zip(f,pts):
   zz=q.z
   yc=next((torso[k][0]+(torso[k+1][0]-torso[k][0])*max(0,min(1,(zz-torso[k][1])/(torso[k+1][1]-torso[k][1]))) for k in range(11) if zz<torso[k+1][1]),torso[10][0])
   a=atan2(q.x,yc-q.y);a+=math.copysign(skin_bias.get(vi,0),a)
   if abs(q.x)>.285 and q.z<.675:
    # roll color boundary away from the outer haunch
    a+=math.copysign(max(0,min(.40,(abs(q.x)-.285)*3)),a)
   uv.append((.5+a/(2*pi),zz/1.72))
  if max(u for u,v in uv)-min(u for u,v in uv)>.5:uv=[(u+1 if u<.5 else u,v) for u,v in uv]
  C.m[i]='Body';C.uv[i]=uv
C.object()
