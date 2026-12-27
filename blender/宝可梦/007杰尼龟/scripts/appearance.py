"""Inspect actual glTF packed image pixels/material bindings, not just the exporter switches."""
from pathlib import Path
import json,struct,io
from PIL import Image
import numpy as np
D=Path(__file__).resolve().parents[1]
raw=(D/'exports/squirtle.glb').read_bytes();sz=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+sz]);binary=raw[28+sz:]
pixels={};materials={};errors=[]
for im in g['images']:
 n=im['name'];v=g['bufferViews'][im['bufferView']];p=v.get('byteOffset',0);A=np.asarray(Image.open(io.BytesIO(binary[p:p+v['byteLength']])).convert('RGBA'));B=np.asarray(Image.open(D/'textures'/(n+'.png')).convert('RGBA'))
 same=A.shape==B.shape and np.array_equal(A,B);pixels[n]=dict(pixel_dimensions=list(A.shape[:2][::-1]),rgba_identical=same)
 if not same:errors.append(n)
for m in g['materials']:
 p=m['pbrMetallicRoughness'];x=p.get('baseColorTexture');materials[m['name']]=dict(base_image=g['images'][g['textures'][x['index']]['source']]['name'] if x else None,base_rgba=p.get('baseColorFactor',[1,1,1,1]),alpha_mode=m.get('alphaMode','OPAQUE'))
for n in ['eye','plastron','carapace','tail']:
 if materials[n]['base_image']!=n:errors.append(n+':albedo')
if materials['eye']['alpha_mode'] not in ('BLEND','MASK'):errors.append('eye alpha')
if materials['lid crease']['alpha_mode']!='OPAQUE':errors.append('crease alpha')
out=dict(embedded_png_rgba_check=pixels,runtime_materials=materials,errors=errors,passed=not errors);(D/'reports'/'appearance.json').write_text(json.dumps(out,indent=2));print(out);assert not errors
