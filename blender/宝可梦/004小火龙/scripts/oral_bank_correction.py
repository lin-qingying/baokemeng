"""Reapply verified per-point pressure relief on the real mouth. After the four-bone
quantization stage, update the two rolling bank fractions, preserving their exact sum.
Coordinate IDs come from the fingerprinted neutral post-subdivision source, not a projection."""
def oral_bank_refine(W,names,coefs):
 q=W.copy();c=np.asarray(coefs,dtype=float);assert np.isfinite(c).all() and len(c)==len(W)
 for suf in ('Mid','Corner.L','Corner.R'):
  j=names.index('Lip.Roll.'+suf);i=names.index('Alveolar.Roll.'+suf);sm=W[:,i]+W[:,j];q[:,i]=sm*c;q[:,j]=sm*(1-c)
 k=np.argpartition(q,-4,axis=1)[:,-4:];p=np.zeros_like(q);ix=np.arange(len(q))[:,None];p[ix,k]=q[ix,k];p/=p.sum(1,keepdims=True);return p
