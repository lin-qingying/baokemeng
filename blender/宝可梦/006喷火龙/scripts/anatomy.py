torso=[
# yc,z, horizontal radius, depth radius, section tilt (0 points up; 90 forward), section's bone
(.08,.184,.07,.075,0,'Hips'),(.08,.205,.20,.19,0,'Hips'),(.08,.28,.31,.28,0,'Hips'),
(.065,.385,.368,.334,0,'Hips'),(.055,.49,.388,.357,0,'Hips'),(.045,.59,.374,.347,0,mix('Hips','Spine',.55)),
(.02,.685,.33,.31,0,'Spine'),(-.005,.78,.294,.272,0,mix('Spine','Chest',.50)),
(-.024,.855,.261,.234,0,'Chest'),(-.05,.935,.224,.198,0,'Chest'),(-.073,1.005,.168,.145,0,mix('Chest','Neck',.23)),(-.086,1.07,.125,.122,3,'Neck'),
(-.094,1.18,.105,.108,6,'Neck'),(-.105,1.31,.098,.100,8,mix('Neck','Neck.02',.7)),
(-.138,1.414,.103,.096,19,'Neck.02'),(-.171,1.483,.108,.096,36,mix('Neck.02','Head',.53)),
(-.213,1.54,.124,.101,60,'Head'),(-.26,1.562,.133,.105,78,'Head'),
(-.31,1.575,.128,.098,88,'Head'),(-.353,1.586,.115,.081,95,'Head'),(-.39,1.594,.099,.056,98,'Head'),
(-.428,1.609,.095,.047,100,'Head'),(-.465,1.621,.088,.049,103,'Head'),(-.490,1.619,.070,.040,103,'Head'),(-.504,1.616,.040,.028,103,'Head')]
bone('Root',(0,0,0),(0,0,.13),None,0)
sp=[('Hips',(0,.07,.32),(0,.03,.53)),('Spine',(0,.03,.53),(0,0,.78)),('Chest',(0,0,.78),(0,-.06,.99)),('Neck',(0,-.06,.99),(0,-.10,1.27)),('Neck.02',(0,-.10,1.27),(0,-.171,1.484)),('Head',(0,-.171,1.484),(0,-.46,1.59)),('Jaw',(0,-.256,1.519),(0,-.477,1.553))]
par='Root'
for n,h,t in sp:bone(n,h,t,par,1 if n not in ('Head','Jaw') else 2);par=n
arm=[(.192,-.045,.910),(.394,-.058,.933),(.475,-.132,.815),(.503,-.185,.795)]
leg=[(.255,.061,.49),(.385,-.075,.30),(.405,.035,.108),(.435,-.197,.057)]
wing=[(.14,.102,.909),(.39,.22,1.054),(.665,.265,1.489),(1.16,.427,.773)]
tail=[(0,.276,.433),(-.17,.455,.355),(-.405,.595,.295),(-.612,.810,.261),(-.48,1.05,.233),(.005,1.16,.246),(.379,1.12,.343),(.635,1.045,.506),(.745,.964,.665)]
for i in range(len(tail)-1):bone('Tail.%02d'%(i+1),tail[i],tail[i+1],'Hips' if i==0 else 'Tail.%02d'%i,4)
bone('Flame',tail[-1],(.78,.945,.97),'Tail.08',4)
for si,s in [('L',1),('R',-1)]:
 for name,arr,par,end,gg in [('Arm',arm,'Chest','Hand',3),('Leg',leg,'Hips','Foot',3),('Wing',wing,'Chest','Hand',4)]:
  a,b,c,d=[side(p,s) for p in arr]; names=[k+'.'+name+'.'+si for k in ('Upper','Lower',end)]; ctrl='IK.'+name+'.'+si;tar='Target.'+name+'.'+si;po='Pole.'+name+'.'+si
  for bn,p,q in zip(names,[a,b,c],[b,c,d]):bone(bn,p,q,par,gg);par=bn
  axis=(c-a).normalized(); per=(b-a)-axis*(b-a).dot(axis); pole=b+per.normalized()*.27
  bone(ctrl,c,c+V((0,-.09,0)),'Root',5,False);bone(tar,c,d,ctrl,6,False);bone(po,pole,pole+V((0,0,.065)),'Root',6,False)
  chains[(name,si)]=(names,ctrl,tar,po)
 bone('Wing.Ray.'+si,side(wing[2],s),side((.66,.398,.792),s),'Hand.Wing.'+si,4)
 bone('Eye.'+si,side((.113,-.314,1.608),s),side((.14,-.352,1.608),s),'Head',2)
 bone('Lid.'+si,side((.114,-.311,1.631),s),side((.136,-.341,1.631),s),'Head',2)
