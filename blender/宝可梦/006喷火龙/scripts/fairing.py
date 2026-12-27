import numpy as np
from scipy.sparse import csr_matrix,diags
def fair(o,gn=1,wn=1):
 me=o.data;v=np.array([tuple(e.co) for e in me.vertices]);x,y,z=v.T;edges=np.array([list(e.vertices) for e in me.edges]);src,dst=edges.T;rows=np.r_[src,dst];cols=np.r_[dst,src];dist=np.linalg.norm(v[rows]-v[cols],axis=1);w=np.ones(len(rows));a=csr_matrix((w,(rows,cols)),shape=(len(v),len(v)));a=diags(1/np.asarray(a.sum(1)).ravel())@a
 # local adaptive flow near 3-way sockets, ankles, shoulder. protect joint tips, snout and belly silhouette.
 def ga(c,s):return np.exp(-((c/s)**4))
 hip=ga(abs(x)-.32,.23)*ga(z-.39,.25)*ga(y-.14,.33)
 tail=ga(x+.06,.27)*ga(y-.37,.28)*ga(z-.38,.22)
 knee=ga(abs(x)-.40,.18)*ga(z-.20,.14)*ga(y-.10,.20)
 shoulder=ga(abs(x)-.27,.13)*ga(z-.91,.14)*ga(y-.08,.18)
 mask=np.maximum.reduce([hip,tail,knee,shoulder]);mask*=np.clip((z-.072)/.045,0,1);mask=np.expand_dims(mask,1)
 vg=np.zeros((len(v),len(o.vertex_groups)))
 for ve in me.vertices:
  for g in ve.groups:vg[ve.index,g.group]=g.weight
 for _ in range(gn):v+=.53*mask*((a@v)-v)
 for _ in range(wn):vg+=.52*mask*((a@vg)-vg)
 me.vertices.foreach_set('co',v.ravel());me.update()
 # Enforce at most four meaningful local influences at the cage; normalize again after subdivision for GLB.
 ix=np.argsort(-vg,axis=1)
 for ci in range(len(v)):vg[ci,ix[ci,4:]]=0
 vg/=np.maximum(vg.sum(1,keepdims=True),1e-12)
 for j,g in enumerate(o.vertex_groups):
  g.remove(list(range(len(v))))
  for i in np.where(vg[:,j]>1e-7)[0]:g.add([int(i)],vg[i,j],'REPLACE')
 bpy.context.view_layer.update()

for step in range(5):fair(next(ob for ob in objects if ob.name=='Skin.Continuous'),3,3)
