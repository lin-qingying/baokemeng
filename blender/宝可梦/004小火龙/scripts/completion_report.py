"""Readable reports from actually evaluated final evidence; no green status is inferred from mere file presence."""
from pathlib import Path
import json,hashlib,struct
R=Path(__file__).resolve().parents[1];P=R/'reports';T=R/'technical';C=P/'运动检查'
def js(p):return json.loads(p.read_text())
so,co=[js(C/(a+'-summary.json')) for a in ('source','cold')];phase=js(P/'足底支撑实测.json');eye=js(T/'眼睑空间数据.json');dent=js(T/'牙槽连续几何实测.json');ext=dent['closed_exterior_visible_over_total_rays'];mathg=js(C/'独立矩阵蒙皮半帧实测.json')
for a in (so,co):
 assert a['tested_frames']==464 and a['pairings_per_frame']==66 and not a['issues'],(a['mode'],[i['check'] for i in a['issues']][:5])
assert len(eye)==65 and not dent['issues'] and len(dent['levels'])==321
assert all(not sum(r[key].values()) for r in eye for key in ('self','lid_lid','brow_lid'))
assert all(ok==n for ok,n in eye[-1]['coverage'].values());assert all(m==0 for m,tot in ext.values())
g=js(T/'地面目标与实测.json');drive=js(P/'骨骼与表情实测.json');b=(R/'exports/model.glb').read_bytes();n=struct.unpack_from('<I',b,12)[0];gl=json.loads(b[20:20+n]);rate={v['name']:max(gl['accessors'][s['input']]['count'] for s in v['samplers']) for v in gl['animations']}
ret={'状态':'供第三方独立复核，未替代审查或用户同意。','源Blend_SHA256':hashlib.sha256((R/'models/model.blend').read_bytes()).hexdigest(),'运行时GLB_SHA256':hashlib.sha256(b).hexdigest(),'源与冷读每端姿态':so['tested_frames'],'每姿态闭合网格':len(so['objects']),'每姿态完整对象组合':so['pairings_per_frame'],'独立冷导入最大误差毫米':co['max_roundtrip_mm'],'独立GLTF矩阵求值最大误差毫米':max(x['max_mm'] for x in mathg.values()),'半帧精度逐动作毫米':{k:x['max_mm'] for k,x in mathg.items()},'导出采样率Hz':96,'每支动作最大时间键数':rate,'眼睑级数':len(eye),'闭眼有效射线覆盖':eye[-1]['coverage'],'口形负开到正闭级数':len(dent['levels']),'合唇可见牙冠与总测试光线':ext,'步态':{},'源自定义控制':{'左右眼':'blink_L, blink_R','口形':'mouth_seal','IK/FK':'ik_fk'},'中立标准高度米':drive['rest']['height_m']}
for k in ('Walk','Run','Jump'):
 ar=g[k];xx=phase['cold'][k];delta=abs(ar[-1]['root_y']-ar[0]['root_y']);ret['步态'][k]={'实测每周期水平前进米':delta,'时长秒':(len(ar)-1)/24,'每秒前进米':delta/((len(ar)-1)/24),'最大双足共同离地毫米':xx['双足同时离地最大毫米'],'最大着地半帧段水平滑移毫米':xx['最大同段足底质心水平滑移毫米']}
bil=js(T/'左右独立眨眼双侧覆盖实测.json')
for row in bil:
 for st,val in [('L',row['左控制']),('R',row['右控制'])]:
  if val in (0.,1.):assert all(seen==(num if val==1. else 0) for seen,num in row['真实覆盖'][st].values())
ret['闭眼双侧独立实测']=bil[-3:]
(P/'新版动态验收实测摘要.json').write_text(json.dumps(ret,ensure_ascii=False,indent=2))
