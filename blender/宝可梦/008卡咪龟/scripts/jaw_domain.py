# Physically continuous mandible weights; roof and external upper lip are both assigned to Head.
# Near the ventral pole, use Cartesian tissue position, not longitude over nearly coincident points.
A0=[0,.10,.18,.25,.30,.35,.40,.45,.50,.55,.60,.65,.70,.75,.80,.85,.91,1.0,1.10,1.23,1.38,1.56,1.74,1.94,2.18,2.41,2.68,2.92,math.pi];ang=np.array(A0);phis=np.unique(np.round(np.r_[-ang[-2:0:-1],ang,-1.15,1.15],7));zs=np.unique(np.round(np.r_[.487,.489,.492,.497,.503,.509,.515,.520,np.arange(.524,.585,.004),np.arange(.588,.714,.005),np.arange(.718,.83,.012),.833,.837,.8398,.5395,.544,.5485],7));seam=int(np.argmin(abs(zs-.544)));corner=np.flatnonzero(abs(phis)<=1.150001);lo,hi=corner[0],corner[-1];hc=points(head);ww=[];cc=[]
def acart(p):return float(smooth01((-p[1]-.061)/.143)*smooth01((.202-abs(p[0]))/.060))
def lipw(a):return float(1-smooth01((a-.48)/.67))
def ja(w,part):ww.append(float(w));cc.append(part)
for i,z in enumerate(zs):
 for j,phi in enumerate(phis):
  a=abs(phi);w=lipw(a)
  if i<seam:
   t=float(smooth01((.544-z-.005)/.040));ja((1-t)*w+t*acart(hc[len(ww)]),'mandible')
  elif i>seam or j<=lo or j>=hi:ja(0.,'skull')
  else:ja(0,'upper_lip');ja(w,'lower_lip')
ja(acart(hc[len(ww)]),'chin');ja(0,'crown')
for sf in [.045,.12,.28,.50,.73,.90,.973]:
 for j in corner:
  w=lipw(abs(phis[j]))
  if j==lo or j==hi:ja(0.,'commissure')
  else:ja(0,'roof');ja(w,'floor')
assert len(ww)==len(hc),(len(ww),len(hc));jaw=np.asarray(ww,'f');head.data.attributes['JawFlex'].data.foreach_set('value',jaw);(T/'颅面解剖站点.json').write_text(json.dumps(cc))
