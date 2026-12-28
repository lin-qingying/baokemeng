"""Constrained skinning of the oral soft banks over the real source mesh.
Start with anatomical clearance near the canines, suppress corrective influence at
thin oral folds that would invert. No topology deletion, collision mask or morph target."""
from pathlib import Path
p=Path(__file__).with_name('chamber_design.py');ss=p.read_text();exec(compile(ss[:ss.index("defs={'R7'")],str(p),'exec'))
from scipy.sparse import coo_matrix
tb=np.zeros(N);den=np.zeros(N)
for j,i in groups:tb+=w[:,i];den+=w[:,i]+w[:,j]
tb=np.divide(tb,den,out=np.zeros_like(tb),where=den>1.e-12);orig=tb.copy();kd=cKDTree(v0)
for it in range(25):
 apply(tb);I=[];counts=[]
 for k in [.36,.52,.68,.80,.90,.96,1.]:
  setk(k);v,_,_=get(s);b=tr(v,f);a=np.array(b.overlap(b),dtype='i').reshape(-1,2);a=a[a[:,0]<a[:,1]];hit=a[~(f[a[:,0],:,None]==f[a[:,1],None,:]).any((1,2))]
  counts.append(len(hit))
  if len(hit):I.extend(np.unique(f[hit]).tolist())
 print(it,counts,'retained',round(tb.sum()/orig.sum(),4),flush=True)
 if not I:break
 pos=v0[np.unique(I)];dist=cKDTree(pos).query(v0)[0]
 # Relax the constrained region smoothly; rigidly coupling nearby gingivae in
 # the neutral metric avoids sharp seams between alternate diagonal triangles.
 span=.018 if it<4 else .022
 tb*=1-.70*(1-S(dist/span))
else:raise RuntimeError('non-converged oral surface')
(T/'口内皮肤权重订正.json').write_text(json.dumps({'baseline':'layered alveolar roll','count':N,'post_subdivision_order':True,'coefficient':np.round(tb,8).tolist(),'constraint_levels':[.36,.52,.68,.8,.90,.96,1.],'neutral_gn_weights':True}))
setk(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(T/'口内局部约束十二.blend'),compress=True)
