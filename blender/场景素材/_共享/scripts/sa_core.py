# -*- coding: utf-8 -*-
"""sa_core — 场景资产构建核心（在 Blender 内运行）。

提供：场景重置、集合、PBR / 贴图 / 叶片 / 季节材质、户外棚拍、相机自动取景、
Cycles 渲染、GLB 导出（含 extras / 顶点色 / alphaMode 修补）、meta.json 写入。
"""
import os
import json
import math
import struct
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))


# ===========================================================================
# 场景 / 集合
# ===========================================================================
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _IMG_CACHE.clear()
    try:
        bpy.context.preferences.filepaths.save_version = 0  # 不生成 .blend1 备份
    except Exception:
        pass
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 24
    return scene


def get_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def look_at(ob, target):
    d = Vector(target) - ob.location
    if d.length < 1e-8:
        return
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def add_empty(name, location, collection, props=None, size=0.3, kind='PLAIN_AXES'):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = kind
    ob.empty_display_size = size
    ob.location = location
    if props:
        for k, v in props.items():
            ob[k] = v
    collection.objects.link(ob)
    return ob


# ===========================================================================
# 贴图 / 材质
# ===========================================================================
_IMG_CACHE = {}


def load_image(path, colorspace='sRGB'):
    key = (os.path.abspath(path), colorspace)
    if key in _IMG_CACHE:
        return _IMG_CACHE[key]
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    _IMG_CACHE[key] = img
    return img


def _principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    return m, nt, bsdf


def _srgb_lin(c):
    def f(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), c[3] if len(c) > 3 else 1.0)


def make_pbr_material(name, base_color=(0.8, 0.8, 0.8), roughness=0.6, metallic=0.0,
                      emission=None, emission_strength=0.0, coat=0.0, alpha=1.0,
                      specular=0.5, double_sided=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, bsdf = _principled(name)
    col = base_color if len(base_color) == 4 else (*base_color, 1.0)
    bsdf.inputs["Base Color"].default_value = _srgb_lin(col)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    try:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    except Exception:
        pass
    try:
        bsdf.inputs["Coat Weight"].default_value = coat
    except Exception:
        pass
    bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None:
        ec = emission if len(emission) == 4 else (*emission, 1.0)
        bsdf.inputs["Emission Color"].default_value = _srgb_lin(ec)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    m.diffuse_color = _srgb_lin(col)
    m.use_backface_culling = not double_sided
    return m


def make_textured_material(name, albedo=None, normal=None, rough=None,
                           base_color=(1.0, 1.0, 1.0), roughness=0.6, metallic=0.0,
                           normal_strength=1.0, alpha_clip=False, double_sided=False,
                           use_rough_tex=True, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, bsdf = _principled(name)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if albedo is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = load_image(albedo, 'sRGB')
        tex.location = (-520, 220)
        if alpha_clip:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        else:
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = 'MULTIPLY'
            mix.inputs["Fac"].default_value = 1.0
            mix.inputs["Color2"].default_value = _srgb_lin((*base_color, 1.0))
            nt.links.new(tex.outputs["Color"], mix.inputs["Color1"])
            nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
            mix.location = (-220, 220)
    else:
        bsdf.inputs["Base Color"].default_value = _srgb_lin((*base_color, 1.0))
    if normal is not None:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = load_image(normal, 'Non-Color')
        ntex.location = (-620, -180)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nmap.location = (-260, -180)
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if rough is not None and use_rough_tex:
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = load_image(rough, 'Non-Color')
        rtex.location = (-620, -480)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-320, -480)
        nt.links.new(rtex.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    if emission_strength > 0:
        try:
            bsdf.inputs["Emission Color"].default_value = _srgb_lin((1.0, 0.95, 0.85, 1.0))
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        except Exception:
            pass
    m.use_backface_culling = not double_sided
    if alpha_clip:
        try:
            m.surface_render_method = 'DITHERED'
        except Exception:
            pass
        try:
            m.blend_method = 'CLIP'
            m.alpha_threshold = 0.5
        except Exception:
            pass
    return m


def make_leaf_material(name, atlas_path, roughness=0.58):
    """叶片材质：RGBA 图集 + alpha 裁切 + 双面。导出后 alphaMode 修补为 MASK。"""
    return make_textured_material(name, albedo=atlas_path, roughness=roughness,
                                  alpha_clip=True, double_sided=True)


def make_season_material(name, atlas_path, hue=0.5, sat=1.0, val=1.0,
                         mix_color=None, mix_fac=0.0, roughness=0.62):
    """季节材质（仅用于 .blend 与季节预览渲染，不进入 GLB 主材质）。
    hue: 0.5 = 不偏移（-0.5..0.5 环绕）；sat/val: 1.0 = 原值；
    mix_color/mix_fac: 向指定颜色混合（雪、枯黄等）。"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, bsdf = _principled(name)
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(atlas_path, 'sRGB')
    tex.location = (-760, 180)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Hue"].default_value = hue
    hsv.inputs["Saturation"].default_value = sat
    hsv.inputs["Value"].default_value = val
    hsv.location = (-460, 180)
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    last = hsv.outputs["Color"]
    if mix_color is not None and mix_fac > 0:
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = 'MIX'
        mix.inputs["Fac"].default_value = mix_fac
        mix.inputs["Color2"].default_value = _srgb_lin((*mix_color, 1.0))
        mix.location = (-220, 180)
        nt.links.new(last, mix.inputs["Color1"])
        last = mix.outputs["Color"]
    nt.links.new(last, bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    m.use_backface_culling = False
    try:
        m.surface_render_method = 'DITHERED'
    except Exception:
        pass
    return m


def make_ground_material(name, col_a=(0.22, 0.29, 0.16), col_b=(0.30, 0.37, 0.21), scale=0.12):
    m, nt, bsdf = _principled(name)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = _srgb_lin((*col_a, 1.0))
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = _srgb_lin((*col_b, 1.0))
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    return m


# ===========================================================================
# 渲染设备 / 户外棚拍
# ===========================================================================
def setup_gpu(scene):
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for dev_type in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                found = False
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                    found = found or d.use
                if found:
                    scene.cycles.device = 'GPU'
                    return True
            except Exception:
                continue
    except Exception:
        pass
    scene.cycles.device = 'CPU'
    return False


def _render_settings(scene, res, samples, draft=False, exposure=0.0):
    scene.render.engine = 'CYCLES'
    setup_gpu(scene)
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04 if draft else 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 32
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0


def fit_camera(cam, corners, target, az_deg, el_deg, lens, fill, aspect=1.0):
    az, el = math.radians(az_deg), math.radians(el_deg)
    off_dir = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
    fwd = -off_dir
    right = fwd.cross(Vector((0, 0, 1)))
    if right.length < 1e-6:
        right = Vector((1, 0, 0))
    right.normalize()
    up = right.cross(fwd).normalized()
    if aspect <= 1.0:
        tan_h = 18.0 / lens
        tan_v = 18.0 / lens * aspect
    else:
        tan_v = 18.0 / lens
        tan_h = 18.0 / lens / aspect

    def fits(D):
        pos = target + off_dir * D
        for p in corners:
            rel = p - pos
            depth = rel.dot(fwd)
            if depth <= 0.05:
                return False
            if abs(rel.dot(right)) > depth * tan_h * fill:
                return False
            if abs(rel.dot(up)) > depth * tan_v * fill:
                return False
        return True

    d_lo, d_hi = 0.3, 200.0
    for _ in range(44):
        mid = (d_lo + d_hi) * 0.5
        if fits(mid):
            d_hi = mid
        else:
            d_lo = mid
    cam.location = target + off_dir * d_hi
    look_at(cam, target)
    return d_hi


def build_studio(scene, bbox_min, bbox_max, style="nature", draft=False, res=1024, samples=48,
                 az_deg=-32.0, el_deg=10.0, lens=50.0, fill=0.84, cam_target=None,
                 exposure=0.0, ground=True, aspect=1.0, res_y=None, look=None):
    """搭建户外棚拍：地面 + 天空 + 太阳 + 补光 + 自动取景相机。返回相机对象。
    look: 可选表现层覆盖（V1.0 明亮自然风格化）：sky_top / sky_horizon / ground_cols / sun_energy / sun_color /
          sun_angle_deg / fill_color / fill_energy_scale / exposure_add；不传则保持原默认。"""
    lk = look or {}
    col = get_collection("STUDIO")
    lo = Vector(bbox_min)
    hi = Vector(bbox_max)
    center = (lo + hi) * 0.5
    height = max(hi.z - lo.z, 1.0)
    footprint = max(hi.x - lo.x, hi.y - lo.y, 1.0)

    if ground:
        gsize = max(800.0, max(abs(lo.x), abs(hi.x), abs(lo.y), abs(hi.y)) * 6.0)
        gm = bpy.data.meshes.new("Studio.Ground")
        gm.from_pydata([(-gsize, -gsize, 0.0), (gsize, -gsize, 0.0),
                        (gsize, gsize, 0.0), (-gsize, gsize, 0.0)], [], [[0, 1, 2, 3]])
        gm.update()
        gob = bpy.data.objects.new("Studio.Ground", gm)
        col.objects.link(gob)
        if style == "nature":
            ga, gb = (0.25, 0.33, 0.17), (0.36, 0.44, 0.22)
        else:
            ga, gb = (0.36, 0.39, 0.28), (0.46, 0.49, 0.35)
        if lk.get("ground_cols"):
            ga, gb = lk["ground_cols"][0], lk["ground_cols"][1]
        gm.materials.append(make_ground_material("Studio.GroundMat", ga, gb, 0.06))

    # 世界：渐变天空（地平线暖白 → 天顶蓝），避免物理天空地平线发黑
    world = bpy.data.worlds.new("Studio.World")
    world.use_nodes = True
    scene.world = world
    wnt = world.node_tree
    bg = wnt.nodes.get("Background")
    try:
        tc = wnt.nodes.new("ShaderNodeTexCoord")
        sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = wnt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        hz = lk.get("sky_horizon", (0.72, 0.80, 0.86))
        tp = lk.get("sky_top", (0.17, 0.38, 0.78))
        ramp.color_ramp.elements[0].color = (hz[0], hz[1], hz[2], 1.0)
        ramp.color_ramp.elements[1].position = 0.62
        ramp.color_ramp.elements[1].color = (tp[0], tp[1], tp[2], 1.0)
        wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
    except Exception as e:
        print("sky setup failed, fallback:", e)
        bg.inputs["Color"].default_value = (0.52, 0.70, 0.92, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # 太阳
    ld = bpy.data.lights.new("Studio.Sun", 'SUN')
    ld.energy = float(lk.get("sun_energy", 3.6 if style == "nature" else 3.9))
    ld.angle = math.radians(float(lk.get("sun_angle_deg", 3.0)))
    sd = lk.get("sun_color", (1.0, 0.95, 0.86))
    ld.color = (sd[0], sd[1], sd[2])
    sun = bpy.data.objects.new("Studio.Sun", ld)
    col.objects.link(sun)
    sun.location = (center.x + 8.0, center.y - 10.0, height * 1.6 + 6.0)
    look_at(sun, center + Vector((0, 0, height * 0.15)))

    # 补光（面积光，反向柔和补亮阴影）
    fd = bpy.data.lights.new("Studio.Fill", 'AREA')
    fd.shape = 'DISK'
    fd.size = max(6.0, height * 0.9)
    fc = lk.get("fill_color", (0.72, 0.84, 1.0))
    fd.color = (fc[0], fc[1], fc[2])
    fd.energy = 20.0 * max(4.0, height) ** 1.6 * float(lk.get("fill_energy_scale", 1.0))
    fill_ob = bpy.data.objects.new("Studio.Fill", fd)
    col.objects.link(fill_ob)
    fill_ob.location = (center.x - height * 0.9, center.y + height * 0.8, height * 1.05 + 2.0)
    look_at(fill_ob, center + Vector((0, 0, height * 0.35)))

    # 相机
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    target = Vector(cam_target) if cam_target is not None else center
    cd = bpy.data.cameras.new("Studio.Camera")
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 600.0
    cam = bpy.data.objects.new("Studio.Camera", cd)
    col.objects.link(cam)
    fit_camera(cam, corners, target, az_deg, el_deg, lens, fill, aspect=aspect)
    scene.camera = cam

    _render_settings(scene, res, samples, draft=draft, exposure=exposure + float(lk.get("exposure_add", 0.0)))
    if res_y is not None:
        scene.render.resolution_y = res_y
    return cam


def render_to(scene, path, res=None, samples=None, exposure=None):
    if res is not None:
        scene.render.resolution_x = res
        scene.render.resolution_y = res
    if samples is not None:
        scene.cycles.samples = samples
    if exposure is not None:
        scene.view_settings.exposure = exposure
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    for attempt in range(3):
        try:
            bpy.ops.render.render(write_still=True)
            print("Rendered", path)
            return True
        except Exception as e:
            print("render attempt %d failed: %s" % (attempt + 1, e))
            if attempt == 1:
                scene.cycles.device = 'CPU'
                scene.cycles.samples = min(scene.cycles.samples, 32)
    return False


# ===========================================================================
# GLB 导出 + alphaMode 修补
# ===========================================================================
def patch_glb_materials(path, clip_names, cutoff=0.5):
    """把指定材质的 alphaMode 从 BLEND 改为 MASK（alpha clip），并写入 alphaCutoff。"""
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        return False
    off = 12
    chunks = []
    while off < length:
        clen, ctype = struct.unpack_from("<I4s", data, off)
        cdata = data[off + 8: off + 8 + clen]
        chunks.append([ctype, cdata])
        off += 8 + clen
    j = json.loads(chunks[0][1].decode("utf-8"))
    changed = False
    for m in j.get("materials", []):
        if m.get("name") in clip_names and m.get("alphaMode") == "BLEND":
            m["alphaMode"] = "MASK"
            m["alphaCutoff"] = cutoff
            changed = True
    if not changed:
        return False
    js = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    chunks[0][1] = js
    body = bytearray()
    for ctype, cdata in chunks:
        body += struct.pack("<I4s", len(cdata), ctype) + cdata
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + bytes(body))
    return True


def export_glb(path, objects, clip_materials=(), vertex_color='ACTIVE'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:
        try:
            ob.hide_set(False)
            ob.hide_viewport = False
            ob.select_set(True)
        except Exception as e:
            print("select failed:", ob.name, e)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True,
        export_apply=True, export_yup=True, export_cameras=False, export_lights=False,
        export_extras=True, export_materials='EXPORT', export_normals=True,
        export_tangents=False, export_texcoords=True, export_skins=False,
        export_animations=False, export_morph=False,
        export_vertex_color=vertex_color, export_all_vertex_colors=True,
        export_active_vertex_color_when_no_material=True,
    )
    if clip_materials:
        n = patch_glb_materials(path, clip_materials)
        print("  alphaMode MASK patched:", n)
    bpy.ops.object.select_all(action='DESELECT')
    print("Exported", path)
    return path


def write_meta(folder, meta):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "meta.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("Wrote", path)
    return path


def save_blend(path):
    """保存 .blend，并把贴图路径转为相对路径（便于仓库迁移）。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    try:
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_mainfile()
    except Exception as e:
        print("make_paths_relative failed:", e)
    print("Saved", path)
    return path


def mesh_stats(objects):
    tris = 0
    verts = 0
    for ob in objects:
        if ob.type != 'MESH':
            continue
        me = ob.data
        verts += len(me.vertices)
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
    return tris, verts


def object_bounds(objects):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for ob in objects:
        if ob.type != 'MESH':
            continue
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co
            lo.x = min(lo.x, p.x); lo.y = min(lo.y, p.y); lo.z = min(lo.z, p.z)
            hi.x = max(hi.x, p.x); hi.y = max(hi.y, p.y); hi.z = max(hi.z, p.z)
    return lo, hi
