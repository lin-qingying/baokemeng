"""Independent dense parametric sampling of all four teeth vs original restricted gum.
Tests actual rig bone driver interpolation, rigid enamel shape and the 2-ring rest contact domain,
including between lookup-table stations; checks closed contact and own socket containment."""
from pathlib import Path
p=Path(__file__).with_name('fit_absolute_teeth.py');sc0=p.read_text();exec(compile(sc0[:sc0.index('for sign,levels in')],str(p),'exec'))
exec(compile(Path(__file__).with_name('closed_containment.py').read_text(),'closed_containment.py','exec'));ind=robust_inside
nsteps=int(os.getenv('DENTAL_LEVELS','257'));levels=np.r_[np.linspace(-1,0,(nsteps-1)//4+1)[:-1],np.linspace(0,1,nsteps)];A=[];bad=[];hprev={};external={}
for it,k in enumerate(levels):
 setk(k);v,_,_=get(s);glob=tr(v,f);cent=v[f].mean(1);ent={}
 for ob in obs:
  n=ob.name;x,y,allow,anchor,anc,roots,rep=data[n];xx,_,_=get(ob);c0=v[anchor].mean(0);i=np.flatnonzero(np.linalg.norm(cent-c0,axis=1)<.051);bt=tr(v,f[i]);hit=np.asarray(bt.overlap(tr(xx,y)),dtype='i').reshape(-1,2)
  badf=0 if not len(hit) else int((~allow[i[hit[:,0]]]).sum());inside=any(ind(xx[j],glob) for j in roots);enclosed=None if len(hit) else all(ind(xx[j],glob) for j in rep)
  if k>.999999:
   # True external visibility at closure: use 9 azimuths x 3 elevations; a solid
   # crown can remain inserted in its own gum, but must not emerge through a lip.
   crown=xx[y].mean(1);ext=0;tested=0
   for az in [-105,-75,-45,-20,0,20,45,75,105]:
    for el in [-13,0,16]:
     a0,b0=np.deg2rad((az,el));dr=np.array([np.sin(a0)*np.cos(b0),-np.cos(a0)*np.cos(b0),np.sin(b0)])
     for pt in crown:
      tested+=1;qh,_,_,ds=glob.ray_cast(pt+dr*.8,-dr,.802);ext+=int(qh is None or ds>.800018)
   external[n]=[ext,tested]
   if ext:bad.append([n,1.,'observable_enamel_from_outside_closed_lips',ext,tested])
  dif=xx-x;motion=float(np.linalg.norm(dif.mean(0)-hprev.get(n,dif.mean(0)))*1000);hprev[n]=dif.mean(0)
  ent[n]=[int(len(hit)),badf,bool(inside),None if enclosed is None else bool(enclosed),round(motion,6)]
  if badf or not inside or enclosed is False or np.linalg.norm(c0-xx[roots].mean(0))>.018 or np.max(np.linalg.norm(dif-dif.mean(0),axis=1))>1e-5:bad.append([n,float(k),ent[n]])
 A.append([float(k),ent])
 if it%40==0:print('dental sampled',it,'issues',len(bad),flush=True)
(T/'牙槽连续几何实测.json').write_text(json.dumps({'parameter_count':len(A),'reported_row_fields':['socket_pairs','outside_socket_pairs','root_inside','buried','displacement_since_previous_mm'],'issues':bad,'closed_exterior_visible_over_total_rays':external,'levels':A},ensure_ascii=False))
print('DENTAL',len(A),len(bad),bad[:10],flush=True)
