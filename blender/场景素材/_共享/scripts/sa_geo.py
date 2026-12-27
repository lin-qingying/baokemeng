# -*- coding: utf-8 -*-
"""sa_geo — 场景资产几何构建辅助（在 Blender 内运行）。

MeshBuilder 收集顶点 / 面 / UV / 顶点色 / 材质槽，最后一次性生成 Blender 网格对象。
约定：
  * 坐标：Blender Z 轴向上，地面 z = 0，模型朝向 -Y（导出 glTF 后为 +Z 正面）。
  * 单位：1 = 1 米。
  * 顶点色属性名 `Col`：R=风动权重，G=树叶遮罩，B=相位，A=保留（见 03_材质与季节风动规范）。
"""
import math
import bpy
from mathutils import Vector, Matrix


def V(x, y, z):
    return Vector((float(x), float(y), float(z)))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def rot_z(p, ang, pivot=(0.0, 0.0, 0.0)):
    c, s = math.cos(ang), math.sin(ang)
    x, y, z = p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2]
    return (pivot[0] + x * c - y * s, pivot[1] + x * s + y * c, pivot[2] + z)


class MeshBuilder:
    def __init__(self):
        self.verts = []
        self.vcols = []       # 每顶点颜色 (r,g,b,a) 或 None
        self.faces = []
        self.face_uvs = []
        self.face_cols = []   # 每面每角颜色 或 None（回退到顶点色）
        self.face_mat = []
        self.face_smooth = []

    # ------------------------------------------------------------------ 基础
    def vert(self, p, color=None):
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        self.vcols.append(tuple(color) if color is not None else None)
        return len(self.verts) - 1

    def face(self, idxs, uvs=None, mat=0, smooth=True, colors=None):
        n = len(idxs)
        if uvs is None:
            uvs = [(0.0, 0.0)] * n
        self.faces.append(list(idxs))
        self.face_uvs.append([(float(u), float(v)) for u, v in uvs])
        self.face_cols.append([tuple(c) for c in colors] if colors is not None else None)
        self.face_mat.append(int(mat))
        self.face_smooth.append(bool(smooth))

    # ------------------------------------------------------------------ 多边形
    def quad(self, p0, p1, p2, p3, uv=None, mat=0, smooth=False, colors=None):
        if uv is None:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        ids = [self.vert(p0), self.vert(p1), self.vert(p2), self.vert(p3)]
        self.face(ids, uv, mat, smooth, colors)

    def tri(self, p0, p1, p2, uv=None, mat=0, smooth=False, colors=None):
        if uv is None:
            uv = [(0, 0), (1, 0), (0.5, 1)]
        ids = [self.vert(p0), self.vert(p1), self.vert(p2)]
        self.face(ids, uv, mat, smooth, colors)

    # ------------------------------------------------------------------ 管状体
    def add_tube(self, pts, radii, sides=8, mat=0, uv_u=1.0, uv_v=1.0,
                 cap_start=False, cap_end=False, color_fn=None, smooth=True,
                 phase=0.0, twist=0.0):
        """沿折线生成锥形管。color_fn(i, j, p, length) -> (r,g,b,a) 或 None。"""
        pts = [Vector(p) for p in pts]
        n = len(pts)
        if isinstance(radii, (int, float)):
            radii = [float(radii)] * n
        tangents = []
        for i in range(n):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == n - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            if t.length < 1e-8:
                t = Vector((0, 0, 1))
            tangents.append(t.normalized())
        t0 = tangents[0]
        ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
        nrm = (ref - t0 * ref.dot(t0)).normalized()
        frames = []
        for i in range(n):
            if i > 0:
                tp, tc = tangents[i - 1], tangents[i]
                axis = tp.cross(tc)
                if axis.length > 1e-7:
                    ang = tp.angle(tc)
                    nrm = Matrix.Rotation(ang, 3, axis.normalized()) @ nrm
                nrm = (nrm - tc * nrm.dot(tc))
                if nrm.length < 1e-6:
                    nrm = Vector((1, 0, 0))
                nrm.normalize()
            b = tangents[i].cross(nrm).normalized()
            frames.append((nrm.copy(), b))
        cum = [0.0]
        for i in range(1, n):
            cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
        rings = []
        for i in range(n):
            nn, bb = frames[i]
            ring = []
            for j in range(sides):
                a = 2.0 * math.pi * j / sides + phase + twist * cum[i]
                off = nn * math.cos(a) + bb * math.sin(a)
                p = pts[i] + off * radii[i]
                col = color_fn(i, j, p, cum[i]) if color_fn else None
                ring.append(self.vert(p, col))
            rings.append(ring)
        for i in range(n - 1):
            for j in range(sides):
                j1 = (j + 1) % sides
                u0 = j / sides * uv_u
                u1 = (j + 1) / sides * uv_u
                v0 = cum[i] * uv_v
                v1 = cum[i + 1] * uv_v
                self.face([rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]],
                          [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat, smooth)
        if cap_start:
            col = color_fn(0, 0, pts[0], 0.0) if color_fn else None
            c = self.vert(pts[0], col)
            for j in range(sides):
                j1 = (j + 1) % sides
                self.face([c, rings[0][j1], rings[0][j]], [(0.5, 0.5), (0, 0), (0, 0)], mat, smooth)
        if cap_end:
            col = color_fn(n - 1, 0, pts[-1], cum[-1]) if color_fn else None
            c = self.vert(pts[-1], col)
            for j in range(sides):
                j1 = (j + 1) % sides
                self.face([c, rings[-1][j], rings[-1][j1]], [(0.5, 0.5), (0, 0), (0, 0)], mat, smooth)
        return rings

    # ------------------------------------------------------------------ 叶片卡片
    def add_card(self, center, normal, up, width, height, uv_rect, mat=0,
                 colors=None, bend=0.0, smooth=True):
        """叶片卡片。colors: 4 个（直卡片 bl,br,tr,tl）或 6 个（弯卡片 bl,br,ml,mr,tr,tl）。"""
        n = Vector(normal)
        if n.length < 1e-7:
            n = Vector((0, 0, 1))
        n.normalize()
        u = Vector(up)
        u = u - n * u.dot(n)
        if u.length < 1e-5:
            u = Vector((0, 0, 1)) - n * n.z
            if u.length < 1e-5:
                u = Vector((1, 0, 0))
        u.normalize()
        r = u.cross(n).normalized()
        c = Vector(center)
        hw, hh = width * 0.5, height * 0.5
        u0, v0, u1, v1 = uv_rect
        bl = c - r * hw - u * hh
        br = c + r * hw - u * hh
        tl = c - r * hw + u * hh
        tr = c + r * hw + u * hh
        if abs(bend) < 1e-6:
            cs = colors if colors is not None else [None] * 4
            i0 = self.vert(bl, cs[0]); i1 = self.vert(br, cs[1])
            i2 = self.vert(tr, cs[2]); i3 = self.vert(tl, cs[3])
            self.face([i0, i1, i2, i3],
                      [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat, smooth)
        else:
            ml = (bl + tl) * 0.5 + n * bend
            mr = (br + tr) * 0.5 + n * bend
            vm = (v0 + v1) * 0.5
            cs = colors if colors is not None else [None] * 6
            i0 = self.vert(bl, cs[0]); i1 = self.vert(br, cs[1])
            i2 = self.vert(mr, cs[3]); i3 = self.vert(ml, cs[2])
            i4 = self.vert(tr, cs[5]); i5 = self.vert(tl, cs[4])
            self.face([i0, i1, i2, i3],
                      [(u0, v0), (u1, v0), (u1, vm), (u0, vm)], mat, smooth)
            self.face([i3, i2, i4, i5],
                      [(u0, vm), (u1, vm), (u1, v1), (u0, v1)], mat, smooth)

    # ------------------------------------------------------------------ 盒体
    def add_box(self, center, size, mat=0, tile=1.0, rot_z_deg=0.0, pivot=None,
                skip=(), mats=None, colors=None, smooth=False, uv_offset=(0.0, 0.0)):
        """轴对齐盒体（可绕 Z 旋转）。UV 以真实尺寸 / tile 平铺，便于材质无缝。
        skip: 要跳过的面名集合，如 ("-Z", "+X")。mats: {面名: 材质索引} 覆盖。"""
        cx, cy, cz = center
        sx, sy, sz = size
        x0, x1 = cx - sx * 0.5, cx + sx * 0.5
        y0, y1 = cy - sy * 0.5, cy + sy * 0.5
        z0, z1 = cz - sz * 0.5, cz + sz * 0.5
        ang = math.radians(rot_z_deg)
        piv = pivot if pivot is not None else (cx, cy, cz)

        def tf(p):
            if abs(ang) < 1e-9:
                return p
            return rot_z(p, ang, piv)

        def mat_for(face_name):
            if mats and face_name in mats:
                return mats[face_name]
            return mat

        uo, vo = uv_offset
        faces = {
            "+X": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "-X": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            "+Y": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
            "-Y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "+Z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            "-Z": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
        }
        uv_dims = {
            "+X": (sy, sz), "-X": (sy, sz),
            "+Y": (sx, sz), "-Y": (sx, sz),
            "+Z": (sx, sy), "-Z": (sx, sy),
        }
        for fname, pts in faces.items():
            if fname in skip:
                continue
            du, dv = uv_dims[fname]
            du /= tile
            dv /= tile
            uv = [(uo, vo), (uo + du, vo), (uo + du, vo + dv), (uo, vo + dv)]
            p = [tf(q) for q in pts]
            if colors is not None:
                ids = [self.vert(p[k], colors[k]) for k in range(4)]
                self.face(ids, uv, mat_for(fname), smooth)
            else:
                self.quad(p[0], p[1], p[2], p[3], uv, mat_for(fname), smooth)

    # ------------------------------------------------------------------ 合并
    def merge(self, other, matrix=None, mat_map=None):
        """把另一个 MeshBuilder 的几何合并进来（可带 4×4 变换矩阵与材质索引映射）。"""
        base = len(self.verts)
        for i, p in enumerate(other.verts):
            if matrix is not None:
                p = matrix @ Vector(p)
            self.verts.append((float(p[0]), float(p[1]), float(p[2])))
            self.vcols.append(other.vcols[i])
        for fi, f in enumerate(other.faces):
            self.faces.append([base + i for i in f])
            self.face_uvs.append(list(other.face_uvs[fi]))
            self.face_cols.append(other.face_cols[fi])
            m = other.face_mat[fi]
            self.face_mat.append(mat_map[m] if mat_map is not None else m)
            self.face_smooth.append(other.face_smooth[fi])

    # ------------------------------------------------------------------ 生成对象
    def tri_count(self):
        return sum(len(f) - 2 for f in self.faces)

    def to_object(self, name, materials, collection, color_attr="Col"):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        uv_layer = mesh.uv_layers.new(name="UVMap")
        loop_uvs = []
        for fi, f in enumerate(self.faces):
            fu = self.face_uvs[fi]
            for ci in range(len(f)):
                loop_uvs.extend(fu[ci])
        uv_layer.data.foreach_set("uv", loop_uvs)
        for m in materials:
            mesh.materials.append(m)
        if len(self.faces) > 0:
            mesh.polygons.foreach_set("material_index", self.face_mat)
            mesh.polygons.foreach_set("use_smooth", self.face_smooth)
        has_col = any(c is not None for c in self.vcols) or any(c is not None for c in self.face_cols)
        if has_col:
            loop_cols = []
            for fi, f in enumerate(self.faces):
                fc = self.face_cols[fi]
                for ci, vi in enumerate(f):
                    if fc is not None:
                        c = fc[ci]
                    elif self.vcols[vi] is not None:
                        c = self.vcols[vi]
                    else:
                        c = (0.0, 0.0, 0.0, 1.0)
                    loop_cols.extend(c)
            ca = mesh.color_attributes.new(name=color_attr, type='FLOAT_COLOR', domain='CORNER')
            ca.data.foreach_set("color", loop_cols)
            try:
                mesh.color_attributes.active_color = ca
            except Exception:
                pass
        mesh.validate(verbose=False)
        mesh.update()
        ob = bpy.data.objects.new(name, mesh)
        collection.objects.link(ob)
        return ob
