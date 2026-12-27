# -*- coding: utf-8 -*-
"""Render 025 Pikachu deliverables (ortho front/side/back + 3/4 hero) without saving studio into the .blend."""
import bpy
import os
import math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PK_DIR = os.path.dirname(HERE)
OUT = os.path.join(PK_DIR, "renders")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(PK_DIR, "pikachu.blend"))
sc = bpy.context.scene

# ------------------------------------------------------------------ world / lights (transient)
w = bpy.data.worlds.new("RenderOnly.World")
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
bg.inputs["Color"].default_value = (1.0, 0.985, 0.96, 1.0)
bg.inputs["Strength"].default_value = 0.45
# camera rays see a clean light-neutral backdrop; lighting rays keep the lower ambient
bg_cam = nt.nodes.new("ShaderNodeBackground")
bg_cam.inputs["Color"].default_value = (0.93, 0.93, 0.94, 1.0)
bg_cam.inputs["Strength"].default_value = 1.0
lp = nt.nodes.new("ShaderNodeLightPath")
mixs = nt.nodes.new("ShaderNodeMixShader")
outn = nt.nodes["World Output"]
nt.links.new(lp.outputs["Is Camera Ray"], mixs.inputs["Fac"])
nt.links.new(bg.outputs["Background"], mixs.inputs[1])
nt.links.new(bg_cam.outputs["Background"], mixs.inputs[2])
nt.links.new(mixs.outputs["Shader"], outn.inputs["Surface"])
sc.world = w

col = bpy.data.collections.new("RenderOnly")
sc.collection.children.link(col)


def add_area(name, loc, energy, color, size, target=(0, 0, 0.2)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    ld.shape = 'DISK'
    ld.size = size
    ob = bpy.data.objects.new(name, ld)
    col.objects.link(ob)
    ob.location = loc
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


add_area("Key", (-0.85, -1.4, 1.2), 25.0, (1.0, 0.97, 0.93), 0.75)
add_area("Fill", (1.15, -1.1, 0.5), 5.0, (0.88, 0.94, 1.0), 0.9)
add_area("Rim", (0.35, 1.2, 0.95), 7.0, (1.0, 0.98, 0.95), 0.7)
add_area("Top", (0.0, 0.0, 1.6), 3.5, (1.0, 0.99, 0.97), 0.8)

# ------------------------------------------------------------------ render settings
sc.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print("GPU setup failed:", e)
    sc.cycles.device = 'CPU'
sc.render.resolution_x = 1024
sc.render.resolution_y = 1024
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.film_transparent = False
sc.cycles.samples = 96
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.012
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 4
try:
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = -0.05
except Exception as e:
    print("view transform:", e)

# ------------------------------------------------------------------ cameras
camd = bpy.data.cameras.new("RenderOnly.Camera")
cam = bpy.data.objects.new("RenderOnly.Camera", camd)
col.objects.link(cam)
sc.camera = cam
TARGET = Vector((0.0, 0.025, 0.200))

VIEWS = {
    "front": dict(ortho=True, ortho_scale=0.50, loc=(0.0, -2.0, 0.200), target=(0.0, 0.0, 0.200)),
    "side": dict(ortho=True, ortho_scale=0.50, loc=(-2.0, 0.0, 0.200), target=(0.0, 0.0, 0.200)),
    "back": dict(ortho=True, ortho_scale=0.50, loc=(0.0, 2.0, 0.200), target=(0.0, 0.0, 0.200)),
    "hero": dict(ortho=False, lens=85.0, loc=(1.02, -1.02, 0.44), target=(0.0, 0.035, 0.198)),
}

for name, v in VIEWS.items():
    if v["ortho"]:
        camd.type = 'ORTHO'
        camd.ortho_scale = v["ortho_scale"]
    else:
        camd.type = 'PERSP'
        camd.lens = v["lens"]
        camd.sensor_width = 36.0
    camd.clip_start = 0.05
    camd.clip_end = 50.0
    cam.location = v["loc"]
    d = Vector(v["target"]) - Vector(v["loc"])
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f"pikachu_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", sc.render.filepath)

