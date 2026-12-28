"""Localized continuous soft-tissue skinning for the flank/adductor bank.
Anchor groups are selected by the actual implicated anatomy, not by frame or action;
same skin response in source, all clips, independent IK and future poses."""
def living_banks(W,xyz,names,strengths):
 X=xyz[:,0];A=np.abs(X);Y=xyz[:,1];Z=xyz[:,2];out=W.copy();active=np.zeros(len(W),bool)
 S=lambda a:(lambda t:t*t*(3-2*t))(np.clip(a,0,1))
 for sg,ss in [(1,'L'),(-1,'R')]:
  side=sg*X>0
  for typ,center,rad,targets,m in [
   ('flank',(.081,-.053,.204),(.032,.037,.038),{'Spine':.62,'Hips':.16,'Chest':.15,'Upper.Arm.'+ss:.07},strengths[0]),
   ('adductor',(.034,.023,.075),(.033,.044,.027),{'Hips':.26,'Upper.Leg.'+ss:.16,'Lower.Leg.'+ss:.53,'End.Leg.'+ss:.05},strengths[1])]:
   dist=np.sqrt(((A-center[0])/rad[0])**2+((Y-center[1])/rad[1])**2+((Z-center[2])/rad[2])**2)
   w=m*(1-S((dist-.25)/.88))*side;active|=(w>0);out*=1-w[:,None]
   for n,rat in targets.items():out[:,names.index(n)]+=w*rat
 k=np.argpartition(out,-4,axis=1)[:,-4:];q=np.zeros_like(out);ix=np.arange(len(q))[:,None];q[ix,k]=out[ix,k];q/=q.sum(1,keepdims=True);q[~active]=W[~active];return q
