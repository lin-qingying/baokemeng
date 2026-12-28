"""Convert physically plausible FK swing targets into real arm IK goals + pole vectors.
The hand follows the forearm, the elbow maintains its measured segment lengths and shoulder clearance."""
def directed_arm(sd,sg,ac,u):
 from mathutils import Vector,Quaternion
 B=bones['Chest'];ch=B.matrix @ B.bone.matrix_local.inverted();qb=ch.to_quaternion();rootv=bones['Root'].head-bones['Root'].bone.head_local
 h,e,w=[bones[p+'.Arm.'+sd].bone.head_local.copy() for p in ('Upper','Lower','End')]
 xx=(u+(0 if sg==1 else .5))%1;wave=math.cos(2*P*xx-.25)
 if ac in ('Walk','Run'):
  run=ac=='Run';pitch=(31 if run else 17)*wave-3.;drop=-sg*(11 if run else 6);yaw=sg*((5 if run else 2)*wave)
  ep=-13-(7 if run else 4)*(1-wave);eyaw=-sg*(4 if run else 2)
 else:
  wind=bell(u,0,.23,.46);bite=bell(u,.225,.515,.785);follow=bell(u,.47,.695,1)
  pitch=-27*wind+(-19 if sg==1 else 13)*bite+5*follow;drop=sg*(-8*wind+5*bite)
  yaw=sg*(12*wind+(-25 if sg==1 else 9)*bite);ep=-10*wind+(-12 if sg==1 else 6)*bite;eyaw=sg*(-4*bite)
 Q=lambda ax,deg:Quaternion(ax,math.radians(deg))
 sh=Q((0,0,1),yaw)@Q((0,1,0),drop)@Q((1,0,0),pitch);el=Q((0,0,1),eyaw)@Q((1,0,0),ep)
 hg=ch@h;eg=hg+qb@(sh@(e-h));wg=eg+qb@(sh@(el@(w-e)))
 axis=wg-hg;proj=hg+axis*(eg-hg).dot(axis)/axis.length_squared;norm=(eg-proj).normalized();pole=eg+norm*.12
 vloc('IK.Arm.'+sd,*(wg-w-rootv));pn=bones['Pole.Arm.'+sd];vloc(pn.name,*(pole-pn.bone.head_local-rootv))
 ib=bones['IK.Arm.'+sd];bi=ib.bone.matrix_local.to_quaternion();ib.rotation_quaternion=bi.inverted()@qb@sh@el@bi
