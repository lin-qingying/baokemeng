import struct,json,hashlib,io
from PIL import Image
from pathlib import Path
import numpy as np
A=Path(__file__).parent;P=A.parent/'pokemon_rework'/'008_new'/'终审候选'
r=(P/'exports/model.glb').read_bytes();length=struct.unpack_from('<I',r,12)[0];g=json.loads(r[20:20+length]);d=r[28+length:];out={}
for x in g['images']:
 v=g['bufferViews'][x['bufferView']];b=d[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];img=np.asarray(Image.open(io.BytesIO(b)).convert('RGBA'));matches=[]
 for f in (P/'textures').glob('*.png'):
  im=np.asarray(Image.open(f).convert('RGBA'))
  if im.shape==img.shape and np.array_equal(im,img):matches.append(f.name)
 out[x['name']]={'embedded_sha256':hashlib.sha256(b).hexdigest(),'size':list(img.shape),'equal_decoded_texture':matches}
json.dump(out,open(A/'embedded_textures.json','w'),ensure_ascii=False,indent=1)
