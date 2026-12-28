"""Multi-direction parity for a closed, oriented triangular solid.
The normal of a single closest face gives ambiguous signs on concave edges."""
def robust_inside(pt,bt):
 pt=np.asarray(pt,dtype=float);vs=0
 for d in [(1,.327,.579),(-.419,1,.263),(.513,-.384,1.),(-.9225,-.331,.255),(.211,.771,-.611)]:
  d=np.asarray(d,dtype=float);d/=np.linalg.norm(d);a=pt.copy();n=0
  for _ in range(65):
   v,_,_,dist=bt.ray_cast(a,d)
   if v is None:break
   n+=1;a=np.asarray(v)+d*1.3e-7
  vs+=n%2
 return vs>=3
