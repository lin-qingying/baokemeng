"""Read embedded GLB pixel resources and primitive semantics without borrowing a Blender scene."""
import hashlib,io,json,struct,numpy as np
from PIL import Image
from pathlib import Path
D=Path(__file__).resolve().parents[1];f=(D/'exports'/'model.glb').read_bytes();l=struct.unpack_from('<I',f,12)[0];g=json.loads(f[20:20+l]);bb=f[28+l:];images={};prim={}
for im in g['images']:
 v=g['bufferViews'][im['bufferView']];bo=v.get('byteOffset',0);raw=bb[bo:bo+v['byteLength']];a=np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'),dtype='i');orig=D/'textures'/(im['name']+'.png');b=np.asarray(Image.open(orig).convert('RGBA'),dtype='i');assert a.shape==b.shape;delta=abs(a-b)
 images[im['name']]=dict(size=list(a.shape),max_delta_per_byte=int(delta.max()),mean_absolute_delta=float(np.mean(delta)),exact_pixel_match=bool(np.array_equal(a,b)),embedded_bytes_sha256=hashlib.sha256(raw).hexdigest());assert not delta.any()
for n in g['nodes']:
 if 'mesh' not in n:continue
 tag=n['name'].split(' · ')[0];ps=g['meshes'][n['mesh']]['primitives'];res=[]
 for q in ps:
  m=g['materials'][q['material']];pp=m.get('pbrMetallicRoughness',{});t=pp.get('baseColorTexture');d={'material':m['name'],'has_uv':'TEXCOORD_0' in q['attributes'],'has_point_color':'COLOR_0' in q['attributes'],'texture':None}
  if t:d['texture']=g['images'][g['textures'][t['index']]['source']]['name'];assert d['has_uv']
  if tag.startswith('Ear.'):assert d['has_point_color']
  res.append(d)
 prim[tag]=res
assert {p['texture'] for ps in prim.values() for p in ps if p['texture']}==set(images) and sorted(n for n in prim if n.startswith('Ear.'))==['Ear.L','Ear.R']
(D/'reports'/'冷GLB材质与四张嵌入图逐像素校验.json').write_text(json.dumps({'images':images,'runtime_material_count':len(g['materials']),'primitive_bindings':prim},ensure_ascii=False,indent=2));print('Appearance',images)
