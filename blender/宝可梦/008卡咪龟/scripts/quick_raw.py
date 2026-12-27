"""Fixed camera, no boards, same physical scale for V1/V2 visual diagnosis."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
p=Path(__file__).with_name('render.py');exec(compile(p.read_text().split("if os.getenv('DRAFT')")[0],str(p),'exec'))
s.cycles.samples=int(os.getenv('SAMPLES','42'))
for n,a,e in [('front',0,0),('quarter',34,7),('side',90,0),('back',180,0)]:render(n,a,e,512,True)
