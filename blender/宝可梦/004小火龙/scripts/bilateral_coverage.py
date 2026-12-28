"""Each eye independently: actual rays toward its own visible iris triangles, for four
mirrored camera angles. Winking the other side must leave this eye completely uncovered."""
from pathlib import Path
p=Path(__file__).with_name('lid_probe.py');src=p.read_text();exec(compile(src[:src.index('for k in np.linspace')],str(p),'exec'))
from mathutils import Matrix
r.animation_data.action=None
for t in r.animation_data.nla_tracks:t.mute=True
for bone in r.pose.bones:bone.matrix_basis=Matrix.Identity(4)
r['mouth_seal']=0.;r.update_tag();bpy.context.view_layer.update();dg.update();sv,sf,sb,ma=get(skin);cent=sv[sf].mean(1);rays={}
for st,sg in [('L',1),('R',-1)]:
 xx=cent[(ma==6)&(cent[:,0]*sg>0)]
 for az in (5,28,54,82):
  a=np.deg2rad(sg*az);v=np.array([np.sin(a),-np.cos(a),.035]);v/=np.linalg.norm(v);ll=[]
  for pt in xx:
   ray=pt+v*.33;h,_,_,d=sb.ray_cast(ray,-v,.5)
   if h is not None and np.linalg.norm(np.array(h)-pt)<.00022:ll.append((ray,-v,d-.000001))
  rays[st,az]=ll
out=[]
for kL,kR in [(0.,0.),(.25,.25),(.5,.5),(.75,.75),(.875,.875),(.94,.94),(1.,1.),(0.,1.),(1.,0.)]:
 r['blink_L']=kL;r['blink_R']=kR;r.update_tag();bpy.context.view_layer.update();dg.update();cov={}
 for st in 'LR':
  bb=[get(bpy.data.objects[n+' · '+st])[2] for n in ('上眼睑','下眼睑')];cov[st]={}
  for az in (5,28,54,82):
   ray=rays[st,az];cov[st][str(az)]=[sum(any(tree.ray_cast(*q)[0] is not None for tree in bb) for q in ray),len(ray)]
 out.append({'左控制':kL,'右控制':kR,'真实覆盖':cov})
(T if 'T' in globals() else R/'technical').joinpath('左右独立眨眼双侧覆盖实测.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('bilateral',out[-3:],flush=True)
