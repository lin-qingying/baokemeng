from PIL import Image
import numpy as np,json
from pathlib import Path
D=Path(__file__).resolve().parents[1]
a,b=[np.asarray(Image.open(D/'renders'/(n+'.png')).convert('RGBA')).astype(float) for n in ('roundtrip_source','roundtrip_glb')]
A=a[:,:,3]>120;B=b[:,:,3]>120;both=(a[:,:,3]>220)&(b[:,:,3]>220);diff=abs(a[:,:,:3]-b[:,:,:3])[both]
r={'camera':'shared orthographic, 480x480, identical 34 samples/light rig; no relighting or repaint','alpha_mask_iou':float((A&B).sum()/(A|B).sum()),'opaque_common_pixels':int(both.sum()),'mean_absolute_srgb_8bit_channels':float(diff.mean()),'per_pixel_mean_abs_p95_8bit':float(np.percentile(diff.mean(1),95))};(D/'reports'/'image_roundtrip.json').write_text(json.dumps(r,indent=2));print(r);assert r['alpha_mask_iou']>.98 and r['mean_absolute_srgb_8bit_channels']<8
