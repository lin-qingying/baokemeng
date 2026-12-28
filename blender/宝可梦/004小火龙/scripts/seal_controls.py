"""Fleshy lip closure plus four rigid in-socket teeth: controlled by one signed mouth parameter.
Neutral mesh = accepted static mesh, bit for bit. At close, enamel crowns are occluded behind
their own gum, not vertically squashed and not pushed through the opposite rim."""
def seal_bones():
 # Common linear fields each side of the sagittal midline. The shared affinely curved
 # lip commissures cannot split: f(x,z)=g*z+(1-g)*(c+b*abs(x)).
 zc=tr([0,0,.3833])[2];zc0=zc;mouthPivots=[(0.,zc),(.155,zc+.04380),(-.155,zc+.04380)]
 for n,(x,z) in zip(['Mouth.Mid','Mouth.Corner.L','Mouth.Corner.R'],mouthPivots):
  bone(n,(x,-.13,z),(x,-.13,z+.025),'Jaw',4)
  bone(n.replace('Mouth.','Lip.Roll.'),(x,-.145,z),(x,-.145,z+.025),n,2)
  cn=n.replace('Mouth.','Alveolar.Bank.');bone(cn,(x,-.13,z),(x,-.13,z+.025),'Jaw',4)
  bone(n.replace('Mouth.','Alveolar.Roll.'),(x,-.145,z),(x,-.145,z+.025),cn,2)
 bone('Chin.Support',tr([0,-.127,.346]),tr([0,-.159,.347]),'Head',2)
 for o in objs:
  if '犬齿' not in o.name:continue
  side='L' if '左' in o.name else 'R';upper=o.name.startswith('上');pts=points(o);c=pts.mean(0)
  tip=pts[np.argmin(pts[:,2]) if upper else np.argmax(pts[:,2])]
  base=pts[np.argmax(pts[:,2]) if upper else np.argmin(pts[:,2])]
  bone('Dental.'+('Upper.' if upper else 'Lower.')+side,base,tip,'Jaw',4)
 return mouthPivots
def configure_seal():
 rig['mouth_seal']=0.;rig.id_properties_ui('mouth_seal').update(min=-1,max=1,description='−1 张开；0 冻结中立笑容；1 唇缘合拢。牙冠保持刚性。')
 def driver(b,prop,i,expr):
  f=b.driver_add(prop,i);dv=f.driver;dv.type='SCRIPTED';v=dv.variables.new();v.name='k';v.targets[0].id=rig;v.targets[0].data_path='["mouth_seal"]';dv.expression=expr
 for n in ['Mouth.Mid','Mouth.Corner.L','Mouth.Corner.R']:
  driver(rig.pose.bones[n],'scale',1,'1-.954*max(k,0)+.38*max(-k,0)')
 # Rotate pliable lips BEFORE contracting the aperture. The glandular lower roll
 # advances anteriorly as it rises; the upper lip settles slightly back. This
 # two-joint composition preserves the rounded lower lip in sagittal projection.
 for n in ['Alveolar.Bank.Mid','Alveolar.Bank.Corner.L','Alveolar.Bank.Corner.R']:
  driver(rig.pose.bones[n],'scale',1,'1-.35*max(k,0)+.38*max(-k,0)')
 for n in ['Lip.Roll.Mid','Lip.Roll.Corner.L','Lip.Roll.Corner.R','Alveolar.Roll.Mid','Alveolar.Roll.Corner.L','Alveolar.Roll.Corner.R']:
  pb=rig.pose.bones[n];ax=pb.bone.matrix_local.to_quaternion().inverted()@V((1,0,0));pb.rotation_mode='QUATERNION'
  a=-.365
  driver(pb,'rotation_quaternion',0,f'cos({a/2:.10g}*max(k,0))')
  for j in range(3):driver(pb,'rotation_quaternion',j+1,f'{ax[j]:.10g}*sin({a/2:.10g}*max(k,0))')
 # Preserve the mandibular pad and roll the chin forward under the closing lower lip.
 cb=rig.pose.bones['Chin.Support'];inv=cb.bone.matrix_local.to_quaternion().inverted();dc=inv@V((0,-.026,.0105))
 for j in range(3):driver(cb,'location',j,f'{dc[j]:.12g}*max(k,0)')
 for o in objs:
  if '犬齿' not in o.name:continue
  side='L' if '左' in o.name else 'R';upper=o.name.startswith('上');n='Dental.'+('Upper.' if upper else 'Lower.')+side;b=rig.pose.bones[n]
  for g in list(o.vertex_groups):o.vertex_groups.remove(g)
  o.vertex_groups.new(name=n).add(list(range(len(o.data.vertices))),1.,'REPLACE')
  pf=R/'technical'/'牙槽绝对固定路径.json'
  if not pf.exists() or os.environ.get('UNFITTED_DENTAL'):continue
  route=json.loads(pf.read_text())[o.name];inv=b.bone.matrix_local.to_quaternion().inverted()
  keys=[(k0,inv@V((dx,dy,dz))) for k0,dx,dy,dz in route]
  for i in range(3):
   fc=b.driver_add('location',i);dv=fc.driver;dv.type='AVERAGE';var=dv.variables.new();var.name='k';var.targets[0].id=rig;var.targets[0].data_path='["mouth_seal"]'
   for mod in list(fc.modifiers):fc.modifiers.remove(mod)
   for kk,vec in keys:fc.keyframe_points.insert(float(kk),float(vec[i]),options={'FAST'})
   for kp in fc.keyframe_points:kp.interpolation='LINEAR'
   fc.update()
