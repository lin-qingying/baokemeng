"""Check the actual release, not development files. Only the published source/hash may be paired with these renders."""
from pathlib import Path
import hashlib,json,re,zipfile,os
from PIL import Image
D=Path(__file__).resolve().parents[1];R=D/'renders';P=D/'reports'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((P/'技术总验收.json').read_text());assert h(D/'model.blend')==a['source_sha256'] and h(D/'exports'/'model.glb')==a['glb_sha256']
raw={'动作':{'Idle':[1,8,16,25],'Walk':[1,7,13,19,25],'Run':[1,5.5,9,14.5,18],'Jump':[1,5,13.5,21,27],'Attack':[1,7,14,18.5,25],'Hit':[1,6,11.5,19]},'颜面':{'Face':[1,4,9,18.5,29]},'足底':{'Walk':[1,7,13,19,25],'Run':[1,5.5,9,14.5,18],'Jump':[1,5,13.5,21,27]},'云尾':{'Idle':[1,8,16],'Attack':[1,7,14],'Hit':[1,6,11.5]},'定侧全身':{'Walk':[1,5,10,16,25],'Run':[1,5.5,9,14.5,18],'Attack':[1,7,11,14,25],'Hit':[1,4,6,11.5,19],'Jump':[1,5,13.5,21,27]},'收掌与受击':{'Attack':[1,7,11,14,22],'Hit':[1,4,6,11.5,19]}}
cold={'动作':{'Idle':[16],'Walk':[7],'Run':[9],'Jump':[13.5],'Attack':[14],'Hit':[6]},'颜面':{'Face':[4,9,18.5,29]},'足底':{'Run':[9],'Jump':[5,13.5]},'云尾':{'Attack':[14],'Hit':[6]},'定侧全身':{'Run':[9],'Attack':[7,14],'Hit':[6]},'收掌与受击':{'Attack':[7,14],'Hit':[6]}}
proof={}
for dn,spec in [('动作裸渲',raw),('冷GLB裸渲',cold)]:
 expected={k+'-'+a+'-'+str(t)+'.png' for k,aa in spec.items() for a,tt in aa.items() for t in tt};files={p.name for p in (R/dn).glob('*.png')};assert files==expected,(dn,'missing',expected-files,'surplus',files-expected)
 proof[dn]={}
 for n in sorted(files):
  p=R/dn/n
  with Image.open(p) as im:im.verify()
  with Image.open(p) as im:
   assert im.width>=320 and im.height>=320 and im.mode=='RGBA' and im.getbbox() is not None
  proof[dn][n]=h(p)
assert len(proof['动作裸渲'])==92 and len(proof['冷GLB裸渲'])==22
links=re.findall(r'\[[^\]]+\]\(([^)]+)\)',(D/'README.md').read_text());missing=[s for s in links if not s.startswith(('https:','http:','#')) and not (D/s).is_file()];assert not missing,missing
for p in [R/x for x in ['008-卡咪龟-六动作源与冷GLB同帧原渲对照.png','008-卡咪龟-颜面源与冷GLB同帧原渲对照.png','008-卡咪龟-足底与双卷源与冷GLB同帧原渲对照.png','008-卡咪龟-战斗与跑步侧面源与冷GLB同帧原渲对照.png','008-卡咪龟-清晰成品中立斜前.png','008-卡咪龟-清晰成品颜面耳鳍.png','008-卡咪龟-清晰成品侧后壳尾.png']]:
 with Image.open(p) as im:im.verify()
# Rendering noise, material import details and source resolution may differ; this is diagnostic, not proof of pose acceptance.
import numpy as np
bitmap={}
def pix(p):
 with Image.open(p) as im:
  im=im.convert('RGBA').resize((225,225),Image.Resampling.LANCZOS);qa=np.asarray(im,dtype=float)/255.;alpha=qa[:,:,3:4];return qa[:,:,:3]*alpha+(1-alpha)*np.array([.90,.92,.93]),alpha[:,:,0]
for n in proof['冷GLB裸渲']:
 a1,al=pix(R/'动作裸渲'/n);a2,ar=pix(R/'冷GLB裸渲'/n);mask=(al>.5)|(ar>.5);sil=float(np.logical_and(al>.5,ar>.5).sum()/max(1,mask.sum()));bitmap[n]={'foreground_rgb_average_absolute_delta_0_to_1':float(np.abs(a1-a2)[mask].mean()),'mask_overlap_not_art_score':sil}
(P/'源与冷文件实际同帧成像诊断.json').write_text(json.dumps({'source_sha256':a['source_sha256'],'glb_sha256':a['glb_sha256'],'scope':'同一时间和机位；此处的像差低不表示接近官方，是成品源与自身出口在同一机位成像的差异。底格图的轮廓包含地面。','pairs':bitmap},ensure_ascii=False,indent=2))
n=json.loads((P/'静态审定至冻结绑定同机位证据.json').read_text());assert n['current_source_sha256']==a['source_sha256']
(P/'最终实际图证索引.json').write_text(json.dumps({'source_sha256':a['source_sha256'],'cold_glb_sha256':a['glb_sha256'],'source_raw_count':92,'cold_raw_count':22,'readme_links_checked':len(links),'same_world_camera_within_each_kind':True,'source_and_cold_actual_png_sha256':proof},ensure_ascii=False,indent=2))
print('Art evidence: exact 92 source / 22 cold frames. All markdown targets exist.',flush=True)
