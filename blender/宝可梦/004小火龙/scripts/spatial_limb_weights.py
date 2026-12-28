"""Regularize skinning in Euclidean joint space across close anatomical folds.
A point on one side of the axilla/crotch may be adjacent in 3D but several cage rows away;
smooth the heavy-bending joint maps on both surfaces, retaining untouched rigid distal areas."""
def smooth_joints(xyz,W):
 from scipy.spatial import cKDTree
 S=lambda u:(lambda t:t*t*(3-2*t))(np.clip(u,0,1))
 x,y,z=xyz.T;ax=np.abs(x);kd=cKDTree(xyz);out=W.copy()
 arm=S((ax-.037)/.039)*(1-S((ax-.155)/.035))*S((z-.200)/.038)*(1-S((z-.330)/.037))*(1-S((np.abs(y-.010)-.073)/.033))
 hip=S((z-.042)/.036)*(1-S((z-.175)/.052))*(1-S((ax-.117)/.045))*(1-S((y-.087)/.048))
 w=np.maximum(arm,hip);I=np.flatnonzero(w>.0001)
 for start in range(0,len(I),256):
  ls=I[start:start+256];dd,nn=kd.query(xyz[ls],k=320);ss=np.where(arm[ls]>hip[ls],.022,.030)
  ww=np.exp(-.5*(dd/ss[:,None])**2);ww/=ww.sum(1,keepdims=True)
  avg=np.einsum('ij,ijk->ik',ww,W[nn],optimize=True)
  out[ls]=(1-w[ls,None])*W[ls]+w[ls,None]*avg
 return out
