#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build one or more creature templates.

Run inside Blender:
    blender -b --factory-startup --python build_templates.py -- --only=01 [--draft] [--no-render] [--no-glb]
    blender -b --factory-startup --python build_templates.py -- --all

Each template is built in its own factory-startup scene and saved to
    blender/生物建模模板库/<编号_中文名>/<slug>.blend
    blender/生物建模模板库/<编号_中文名>/<slug>_deform.glb
    blender/生物建模模板库/<编号_中文名>/renders/raw_preview.png
    blender/生物建模模板库/<编号_中文名>/renders/raw_rig.png
Captions / overview sheets are added afterwards by finalize_previews.py.
"""
import os
import sys
import time
import importlib
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# (number, module)
REGISTRY = [
    ("01", "archetypes.quadruped"),
    ("02", "archetypes.biped"),
    ("03", "archetypes.avian"),
    ("04", "archetypes.wyvern"),
    ("05", "archetypes.serpent"),
    ("06", "archetypes.fish"),
    ("07", "archetypes.marine"),
    ("08", "archetypes.shelled"),
    ("09", "archetypes.arthropod"),
    ("10", "archetypes.humanoid"),
    ("11", "archetypes.plant"),
    ("12", "archetypes.amorphous"),
    ("13", "archetypes.cephalopod"),
    ("14", "archetypes.construct"),
]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    draft = "--draft" in argv
    no_render = "--no-render" in argv
    no_glb = "--no-glb" in argv
    only = None
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    if only is None and "--all" not in argv:
        only = ["01"]
    by_num = {n: m for n, m in REGISTRY}
    by_slug = {m.split(".")[-1]: (n, m) for n, m in REGISTRY}
    targets = []
    if only is None:
        targets = list(REGISTRY)
    else:
        for k in only:
            if k in by_num:
                targets.append((k, by_num[k]))
            elif k in by_slug:
                targets.append(by_slug[k])
            else:
                print("unknown template:", k)
                sys.exit(2)

    from tb_core import TemplateBuilder
    for num, modname in targets:
        t0 = time.time()
        print("=" * 70)
        print("BUILD", num, modname, "draft" if draft else "final")
        try:
            mod = importlib.import_module(modname)
        except ModuleNotFoundError as e:
            print("SKIP (not built yet):", e)
            continue
        b = TemplateBuilder(mod.SPEC, draft=draft)
        mod.build(b)
        meta = b.finalize(preview_pose=getattr(mod, "PREVIEW_POSE", None),
                          rig_pose=getattr(mod, "RIG_POSE", None),
                          do_render=not no_render, export_glb=not no_glb)
        print("DONE", num, mod.SPEC["slug"], "parts=%d joints=%d" % (meta["parts"], meta["joints"]),
              "%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
