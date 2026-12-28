"""Create a portable datablock library of the 7 approved, source-side action curves; never resave the source model."""
import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];a=set(bpy.data.actions[n] for n in json.loads((R/'technical'/'动作清单.json').read_text()))
bpy.data.libraries.write(str(R/'technical'/'审核动作.blend'),a,fake_user=True,compress=True)
