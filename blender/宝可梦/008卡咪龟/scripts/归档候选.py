"""Package only the single editable source, runtime GLB, authored files, scoped reports and evidence.
No intermediary .blend copies, old audits, source position caches, build logs, official models or game data."""
import zipfile,hashlib,os,json
from pathlib import Path
D=Path(__file__).resolve().parents[1];stage=os.environ.get('PACK_STAGE','final');final=stage=='final';paths=[D/'model.blend',D/'README.md',D/'exports/model.glb']
for k in ['scripts','references','textures','reports','technical','renders']:
 for p in (D/k).rglob('*'):
  rel=p.relative_to(D)
  if not p.is_file() or '__pycache__' in rel.parts or ('预检' in p.name) or p.name in ['静态冻结.sha256','freeze_art.py','gesture_probe.py','动态候选清单.json','七动作检查开发说明.txt'] or p.suffix in ('.pyc','.blend1'):continue
  if not final and ('全动态' in rel.parts or '源与冷GLB同帧原渲对照' in p.name):continue
  paths.append(p)
if final:
 assert (D/'reports'/'技术总验收.json').exists()
else:
 p=D/'reports'/'七动作检查开发说明.txt';p.write_text('制作中的恢复点。附当前可编辑源、该源导出的GLB及实际动作。最终独审和两路全帧结果尚未确认，此包不是验收或推送授权。')
 paths.append(p)
paths=sorted(set(paths));manifest={str(p.relative_to(D)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};mp=D/'reports'/'动态候选清单.json';mp.write_text(json.dumps({'stage':stage,'files':manifest},ensure_ascii=False,indent=2));paths.append(mp)
nm='008-卡咪龟-全新重建完整资产候选.zip' if final else ('008-卡咪龟-'+stage+'七动作工程恢复点.zip');out=D/'work'/nm
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in paths:z.write(p,str(p.relative_to(D)))
print(out,len(paths),out.stat().st_size,flush=True)
