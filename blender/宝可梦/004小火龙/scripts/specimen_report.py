"""Independent inventory, structural contract and real cage-guided proportions of the delivered source."""
import bpy,numpy as np,json,math,struct,hashlib
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[1];T=R/'technical';P=R/'reports'
sc=bpy.context.scene;r=bpy.data.objects['Creature.Rig'];D=bpy.context.evaluated_depsgraph_get();skin=next(o for o in sc.objects if o.name.startswith('皮肤'));obs=[o for o in sc.objects if o.type=='MESH' and o.parent is r];tags=json.loads((T/'角色解剖点域.json').read_text())['tags'];x=np.array([list(v.co) for v in skin.data.vertices],dtype=float);t=json.loads((T/'骨架元数据.json').read_text())
def rg(mask):
 a=x[np.asarray(mask)];return [round(float(k)*1000,2) for k in np.ptp(a,axis=0)]
def group(k,ss=None,lo=None,hi=None):
 return [q[0] in k and (ss is None or q[1]==ss) and (lo is None or q[1]>=lo) and (hi is None or q[1]<=hi) for q in tags]
def bn(n):return r.data.bones[n]
def width_at(k,sg,i):
 p=x[[g[0]==k and g[1]==sg and g[2]==i for g in tags]];return round(float(np.ptp(p,axis=0)[0])*1000,2)
def loopcent(k,sg,i):
 p=x[[g[0]==k and g[1]==sg and g[2]==i for g in tags]];return p.mean(0)
def dist(a,b):return round(float(np.linalg.norm(np.array(a)-np.array(b)))*1000,2)
a=json.loads((P/'运动检查/cold-summary.json').read_text());o=a['neutral']['bounds_m'];joints={}
for b in r.data.bones:joints[b.name]={'parent':b.parent.name if b.parent else None,'deform':b.use_deform,'role':t['bones'][b.name]}
g=(R/'exports/model.glb').read_bytes();g=json.loads(g[20:20+struct.unpack_from('<I',g,12)[0]]);nodes={v['name']:v for v in g['nodes']};parentmap={g['nodes'][i]['name']:v['name'] for v in g['nodes'] for i in v.get('children',[])}
speclegs=('Arm','Leg');required={'Root','Hips','Spine','Chest','Neck','Head','Jaw','Tongue','Eye.L','Eye.R'}|{f'{k}.{l}.{s}' for k in ['Upper','Lower','End'] for l in speclegs for s in 'LR'}
assert required<=joints.keys();assert [g['nodes'][i]['name'] for i in g['scenes'][0]['nodes']]==['Creature.Rig'];assert not g.get('cameras') and all(k not in g.get('extensionsUsed',[]) for k in ['KHR_lights_punctual'])
joints_rt=set(g['nodes'][i]['name'] for i in g['skins'][0]['joints']);assert joints_rt=={n for n,j in joints.items() if j['deform']};assert all(parentmap[n]==(joints[n]['parent'] or 'Creature.Rig') for n in joints_rt)
assert all('bufferView' in i and not i.get('uri') for i in g['images']);assert g['materials'][next(i for i,a in enumerate(g['materials']) if '尾焰' in a['name'])].get('emissiveTexture');assert len(g['animations'])==7 and len(g['meshes'])==len(obs)==12;assert all(not any(n.startswith(p) for p in ('Pole.','IK.','Target.','MCH.')) for n in nodes)
assert all(m.get('material') is not None and all(k in m['attributes'] for k in ('POSITION','NORMAL','JOINTS_0','WEIGHTS_0','_SOURCE_ID')) for a in g['meshes'] for m in a['primitives'])
assert sc.unit_settings.system=='METRIC' and abs(sc.unit_settings.scale_length-1)<1e-7 and np.max(np.abs(np.array(r.matrix_world)-np.eye(4)))<1e-8
vg={};tally=Counter()
for ob in obs:
 mats=[m for m in ob.modifiers if m.type=='ARMATURE'];assert len(mats)==1 and mats[0].object==r
 ev=ob.evaluated_get(D);names={m.index:m.name for m in ob.vertex_groups}
 stored=Counter();mx=0;normerr=0.;unbound=0
 for v in ev.data.vertices:
  ww=[(names[m.group],m.weight) for m in v.groups if m.weight>1e-9]
  unbound+=int(not ww);assert all(n in joints_rt for n,w in ww);mx=max(mx,len(ww));normerr=max(normerr,abs(1-sum(w for n,w in ww)))
  for n,w in ww:stored[n]+=1;tally[n]+=1
 assert not unbound and mx<=4 and normerr<.00001,(ob.name,unbound,mx,normerr)
 vg[ob.name]=dict(nonzero_groups=dict(stored),zero_groups=[n for n in names.values() if n not in stored],max_influences=mx,max_normalization_error=normerr)
assert all(s.packed_file for s in bpy.data.images if s.type=='IMAGE' and s.source=='FILE')
eye=[x[[a[0]=='Eye' and a[1]==s for a in tags]].mean(0) for s in (1,-1)]
tailnames=sorted(n for n in joints if n.startswith('Tail.'))
range_body=[q[1] for q in tags if q[0]=='b']
trlegs={k:round(sum(bn(n+'.'+k+'.L').length for n in ('Upper','Lower','End'))*1000,2) for k in speclegs}
pro={'单位':'mm；xyz 包围尺寸顺序=宽、深、高。只有总高0.600 m是官方值；其余是本重建的实测值，见造型地标。','整体宽深高':np.round((np.array(o[1])-np.array(o[0]))*1000,3).tolist(),'头部含下颚笼体宽深高':rg(group(['h','j','Eye'])),'躯干主体笼体宽深高':rg(group(['b'],lo=min(range_body),hi=56)),'颈骨长':round(bn('Neck').length*1000,2),'下颈截面宽':rg(group(['b'],lo=50,hi=56))[0],'手臂骨链长':trlegs['Arm'],'腿骨链长':trlegs['Leg'],'臂中段世界横宽':width_at('arm',1,4),'腿中段世界横宽':width_at('leg',1,4),'两眼窗口几何均值间距':dist(*eye),'单眼窗口世界投影宽深高':rg(group(['Eye'],ss=1)),'尾部六骨中心线长':round(sum(bn(n).length for n in tailnames)*1000,2),'耳部':'无外耳；不适用'}
tailk=[g0 for g0 in tags if g0[0]=='tail'];print('tail eg',tailk[:1]);pro['尾根横宽']=width_at('tail',1,0) if any(g0[:3]==['tail',1,0] for g0 in tailk) else None
def js(path,result):path.write_text(json.dumps(result,ensure_ascii=False,indent=2))
js(P/'最终比例实测.json',pro);js(P/'源与运行时结构清单.json',dict(source_role_counts=dict(Counter(j['role'] for j in joints.values())),source_bones=joints,gltf_parent_map=parentmap,exported_meshes=len(g['meshes']),runtime_materials=[m['name'] for m in g['materials']],embedded_textures=[i['name'] for i in g['images']],packed_source_images=[s.name for s in bpy.data.images if s.type=='IMAGE' and s.source=='FILE'],source_weights=vg,indirect_driver_only=[n for n in sorted(joints_rt) if not tally[n]],all_12_parented=True,source_camera='源工程保留检视摄影机和灯；GLB没有摄影机、灯光或展示附件',rest_mesh_bounds_m=o,canonical_triangles=sum(v['triangles'] for v in a['objects'].values()),runtime_gltf_root=g['nodes'][g['scenes'][0]['nodes'][0]],glb_local_axes='glTF Y-up, +Z front; cold-imported mouth and head vertex orientation matches -Y Blender source throughout all poses',gltf_actions=[s['name'] for s in g['animations']]))
print(pro)
