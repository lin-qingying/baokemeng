from pathlib import Path
import json,struct,collections
D=Path(__file__).resolve().parents[1];raw=(D/'exports'/'model.glb').read_bytes();g=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);nd=g['nodes'];parent={c:i for i,p in enumerate(nd) for c in p.get('children',[])};joints=set(g['skins'][0]['joints']);bars={nd[i]['name']:(nd[parent[i]]['name'] if parent.get(i) in joints else None) for i in joints};ex=dict(Root=None,Hips='Root',Spine='Hips',Chest='Spine',Neck='Chest',Head='Neck',Jaw='Head')
for sd in 'LR':
 ex['Eye.'+sd]='Head';ex['Ear.Base.'+sd]='Head';ex['Ear.Tip.'+sd]='Ear.Base.'+sd
 for k,par,digit in [('Arm','Chest','Finger'),('Leg','Hips','Toe')]:
  lk=k+'.'+sd;ex['Upper.'+lk]=par;ex['Lower.'+lk]='Upper.'+lk;ex['End.'+lk]='Lower.'+lk
  for i in [1,2,3]:ex[digit+'.'+str(i)+'.'+sd]='End.'+lk
for n,p in [('Root','Hips'),('Stem','Tail.Root'),('Fork','Tail.Stem'),('Upper','Tail.Fork'),('UpperTip','Tail.Upper'),('Lower','Tail.Fork'),('LowerTip','Tail.Lower')]:ex['Tail.'+n]=p
assert len(ex)==44 and bars==ex,(bars,ex);src=json.loads((D/'technical'/'骨架与权重组织.json').read_text())['bones'];assert set(bars)=={n for n,v in src.items() if v=='DEF'};assert not any(n.startswith(('IK.','Pole.','MCH.','Target.')) for n in bars)
q={'source_roles':dict(collections.Counter(src.values())),'source_bones':len(src),'raw_runtime_parents':bars,'runtime_joints':len(bars),'source_def_and_raw_runtime_same_set':True,'no_helpers_leaked':True};(D/'reports'/'独立骨级与控制剔除.json').write_text(json.dumps(q,ensure_ascii=False,indent=2));print(q['source_roles'],len(bars))
