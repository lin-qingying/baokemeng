# -*- coding: utf-8 -*-
"""tb_shapes — procedural base cages for the creature modeling template library.

All shapes produce `MeshData` (list[Vector], list[tuple]) in meters, ready to be
turned into low-poly subdivision cages by tb_core.TemplateBuilder.add_part().
No external dependencies beyond Blender's bundled mathutils.
"""
import math
from mathutils import Vector, Matrix

TAU = 2.0 * math.pi


class MeshData:
    def __init__(self, verts=None, faces=None, closed=True, mat_idx=None):
        self.v = [Vector(p) for p in (verts or [])]
        self.f = [tuple(f) for f in (faces or [])]
        self.closed = closed
        self.mat_idx = mat_idx  # optional per-face material slot indices

    def copy(self):
        return MeshData([p.copy() for p in self.v], list(self.f), self.closed,
                        list(self.mat_idx) if self.mat_idx is not None else None)

    def offset(self, d):
        d = Vector(d)
        for p in self.v:
            p += d
        return self

    def transformed(self, M):
        M3 = M.to_3x3() if len(M) == 4 else M
        t = M.to_translation() if len(M) == 4 else Vector((0, 0, 0))
        for i, p in enumerate(self.v):
            self.v[i] = M3 @ p + t
        return self

    def mirrored_x(self):
        v = [Vector((-p.x, p.y, p.z)) for p in self.v]
        f = [tuple(reversed(face)) for face in self.f]
        mi = list(reversed(self.mat_idx)) if self.mat_idx is not None else None
        return MeshData(v, f, self.closed, mi)

    def extend(self, other):
        off = len(self.v)
        self.v.extend(p.copy() for p in other.v)
        self.f.extend(tuple(i + off for i in face) for face in other.f)
        if self.mat_idx is not None or other.mat_idx is not None:
            a = self.mat_idx if self.mat_idx is not None else [0] * (len(self.f) - len(other.f))
            b = other.mat_idx if other.mat_idx is not None else [0] * len(other.f)
            self.mat_idx = a + b
        return self

    def append(self, other):
        return self.extend(other)

    def flip(self):
        self.f = [tuple(reversed(face)) for face in self.f]
        if self.mat_idx is not None:
            self.mat_idx = list(reversed(self.mat_idx))
        return self

    def bounds(self):
        xs = [p.x for p in self.v]
        ys = [p.y for p in self.v]
        zs = [p.z for p in self.v]
        return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


# ---------------------------------------------------------------------------
# Interpolation helpers
# ---------------------------------------------------------------------------
def bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return p0 * (u * u * u) + p1 * (3 * u * u * t) + p2 * (3 * u * t * t) + p3 * (t * t * t)


def qbezier(p0, p1, p2, t):
    u = 1.0 - t
    return p0 * (u * u) + p1 * (2 * u * t) + p2 * (t * t)


def cr_scalar(vals, n):
    """Catmull-Rom interpolation of scalar controls (clamped ends)."""
    m = len(vals)
    if m == 1:
        return [float(vals[0])] * n
    if n == 1:
        return [float(vals[0])]
    out = []
    for i in range(n):
        x = i * (m - 1) / (n - 1)
        k = min(int(math.floor(x)), m - 2)
        t = x - k
        p0 = vals[max(k - 1, 0)]
        p1 = vals[k]
        p2 = vals[k + 1]
        p3 = vals[min(k + 2, m - 1)]
        t2, t3 = t * t, t * t * t
        v = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                   + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
        out.append(float(v))
    return out


def cr_points(pts, n_per_seg=5):
    """Catmull-Rom sampled polyline through control points (includes both ends)."""
    pts = [Vector(p) for p in pts]
    m = len(pts)
    if m < 2:
        return pts
    out = []
    for k in range(m - 1):
        p0 = pts[max(k - 1, 0)]
        p1 = pts[k]
        p2 = pts[k + 1]
        p3 = pts[min(k + 2, m - 1)]
        for j in range(n_per_seg):
            t = j / n_per_seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1].copy())
    return out


def sample_controls(vals, n, ctrl_t=None):
    """Sample scalar controls at parameter t in [0,1]. ctrl_t optional non-uniform positions."""
    if ctrl_t is None:
        return cr_scalar(vals, n)
    # piecewise-linear on arbitrary control positions
    out = []
    for i in range(n):
        t = i / (n - 1) if n > 1 else 0.0
        k = 0
        while k < len(ctrl_t) - 2 and t > ctrl_t[k + 1]:
            k += 1
        t0, t1 = ctrl_t[k], ctrl_t[k + 1]
        u = max(0.0, min(1.0, (t - t0) / (t1 - t0))) if t1 > t0 else 0.0
        u = u * u * (3 - 2 * u)
        out.append(vals[k] + (vals[k + 1] - vals[k]) * u)
    return out


def rot_from_z(direction, up_hint=(0.0, 0.0, 1.0)):
    """Rotation matrix whose local +Z maps to `direction`."""
    z = Vector(direction)
    if z.length < 1e-9:
        z = Vector((0, 0, 1))
    z.normalize()
    up = Vector(up_hint)
    x = up.cross(z)
    if x.length < 1e-5:
        alt = Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0))
        x = alt.cross(z)
    x.normalize()
    y = z.cross(x).normalized()
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))


def frame_matrix(origin, x_axis, y_axis, z_axis):
    M = Matrix(((x_axis.x, y_axis.x, z_axis.x, origin.x),
                (x_axis.y, y_axis.y, z_axis.y, origin.y),
                (x_axis.z, y_axis.z, z_axis.z, origin.z),
                (0, 0, 0, 1)))
    return M


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------
def quad_sphere(center=(0, 0, 0), radii=(1, 1, 1), n=3, rot=None):
    """Closed all-quad sphere (cube-sphere) with clean subdivision topology."""
    verts, idx, faces = [], {}, []
    if isinstance(radii, (int, float)):
        radii = (radii, radii, radii)

    def vid(c):
        key = tuple(c)
        i = idx.get(key)
        if i is None:
            v = Vector(c).normalized()
            i = len(verts)
            idx[key] = i
            verts.append(v)
        return i

    for axis in range(3):
        a1, a2 = (axis + 1) % 3, (axis + 2) % 3
        for sign in (-1, 1):
            for i in range(n):
                for j in range(n):
                    ids = []
                    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        c = [0, 0, 0]
                        c[axis] = sign * n
                        c[a1] = -n + 2 * (i + di)
                        c[a2] = -n + 2 * (j + dj)
                        ids.append(vid(c))
                    faces.append(tuple(ids))
    vv = []
    for v in verts:
        p = Vector((v.x * radii[0], v.y * radii[1], v.z * radii[2]))
        if rot is not None:
            p = rot @ p
        vv.append(p + Vector(center))
    return MeshData(vv, faces, closed=True)


def append_quad_sphere(md, center=(0, 0, 0), radii=(1, 1, 1), n=3, rot=None):
    q = quad_sphere(center, radii, n, rot)
    md.extend(q)
    return md


def tube(centers, rx, ry=None, sides=10, up_hint=(0.0, 0.0, 1.0), caps=True, twist=0.0):
    """Lofted tube / blade along a polyline. rx = half-size along N (up_hint projected),
    ry = half-size along B = T x N. Scalars or per-ring lists."""
    pts = [Vector(c) for c in centers]
    n = len(pts)
    if n < 2:
        raise ValueError("tube needs at least 2 centers")
    if isinstance(rx, (int, float)):
        rx = [float(rx)] * n
    if ry is None:
        ry = list(rx)
    elif isinstance(ry, (int, float)):
        ry = [float(ry)] * n

    tang = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-9:
            t = Vector((0, 0, 1))
        tang.append(t.normalized())

    N = Vector(up_hint)
    N = N - tang[0] * N.dot(tang[0])
    if N.length < 1e-5:
        alt = Vector((0, -1, 0)) if abs(tang[0].z) > 0.9 else Vector((0, 0, 1))
        N = alt - tang[0] * alt.dot(tang[0])
    N.normalize()
    frames = []
    for i in range(n):
        T = tang[i]
        Ni = N - T * N.dot(T)
        if Ni.length < 1e-6:
            Ni = Vector((1, 0, 0)) - T * T.x
        Ni.normalize()
        Bi = T.cross(Ni).normalized()
        N = Ni
        frames.append((T, Ni, Bi))

    verts, faces = [], []
    for i in range(n):
        T, Ni, Bi = frames[i]
        ang0 = twist * (i / (n - 1))
        for k in range(sides):
            a = TAU * k / sides + ang0
            p = pts[i] + Ni * (math.cos(a) * rx[i]) + Bi * (math.sin(a) * ry[i])
            verts.append(p)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, (i + 1) * sides + k2, (i + 1) * sides + k))
    if caps:
        c0 = len(verts)
        verts.append(pts[0].copy())
        c1 = len(verts)
        verts.append(pts[-1].copy())
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((c0, k2, k))
            faces.append((c1, (n - 1) * sides + k, (n - 1) * sides + k2))
    return MeshData(verts, faces, closed=True)


def blade(control_pts, max_half_width, half_thickness, up_hint=(1.0, 0.0, 0.0),
          profile=(0.35, 0.80, 1.0, 0.96, 0.80, 0.58, 0.34, 0.10), samples=11,
          sides=8, tip_width=0.004, ctrl_t=None, twist=0.0):
    """Flat organic blade (feather / leaf / fin / crest) lofted along control_pts.
    up_hint is the width direction; thickness is along T x up_hint."""
    pts = cr_points(control_pts, samples_per_seg=1) if len(control_pts) <= 2 else None
    if pts is None:
        # resample Catmull-Rom through control points to `samples` total points
        dense = cr_points(control_pts, n_per_seg=8)
        total = len(dense)
        pts = []
        for i in range(samples):
            x = i * (total - 1) / (samples - 1)
            k = min(int(x), total - 2)
            t = x - k
            pts.append(dense[k].lerp(dense[k + 1], t))
    wfac = sample_controls(list(profile), samples, ctrl_t)
    rx = [max(tip_width, max_half_width * f) for f in wfac]
    rx[0] = min(rx[0], max_half_width * 0.55)
    rx[-1] = tip_width
    th = [max(0.003, half_thickness * (0.45 + 0.55 * f)) for f in wfac]
    th[0] *= 0.75
    th[-1] = max(0.002, half_thickness * 0.18)
    return tube(pts, rx, th, sides=sides, up_hint=up_hint, twist=twist)


def feather(p0, p1, max_half_width, half_thickness, up_hint, bend=(0.0, 0.0, 0.0),
            profile=(0.42, 0.86, 1.0, 0.95, 0.80, 0.60, 0.34, 0.10), samples=11, sides=8):
    p0, p1 = Vector(p0), Vector(p1)
    p2 = (p0 + p1) * 0.5 + Vector(bend)
    ctrl = [qbezier(p0, p2, p1, i / 4.0) for i in range(5)]
    return blade(ctrl, max_half_width, half_thickness, up_hint=up_hint, profile=profile,
                 samples=samples, sides=sides, tip_width=0.004)


def torus(center=(0, 0, 0), major_r=1.0, minor_r=0.1, axis=(0, 0, 1), major_seg=28, minor_seg=8,
          r_second=None, arc=TAU, start=0.0):
    """Ring / arc with an elliptical cross-section (r along local radial-normal plane)."""
    if r_second is None:
        r_second = minor_r
    rot = rot_from_z(axis)
    closed_arc = abs(arc - TAU) < 1e-6
    nmaj = major_seg if closed_arc else major_seg + 1
    verts, faces = [], []
    for i in range(nmaj):
        a = start + arc * (i / major_seg)
        radial = Vector((math.cos(a), math.sin(a), 0.0))
        c = radial * major_r
        for k in range(minor_seg):
            b = TAU * k / minor_seg
            p = c + radial * (math.cos(b) * minor_r) + Vector((0, 0, 1)) * (math.sin(b) * r_second)
            verts.append(rot @ p + Vector(center))
    rng = major_seg if closed_arc else major_seg
    for i in range(rng):
        i2 = (i + 1) % nmaj if closed_arc else i + 1
        for k in range(minor_seg):
            k2 = (k + 1) % minor_seg
            faces.append((i * minor_seg + k, i2 * minor_seg + k, i2 * minor_seg + k2, i * minor_seg + k2))
    if not closed_arc:
        # end caps
        c0 = len(verts)
        verts.append(rot @ (Vector((math.cos(start), math.sin(start), 0)) * major_r) + Vector(center))
        c1 = len(verts)
        a_end = start + arc
        verts.append(rot @ (Vector((math.cos(a_end), math.sin(a_end), 0)) * major_r) + Vector(center))
        for k in range(minor_seg):
            k2 = (k + 1) % minor_seg
            faces.append((c0, k, k2))
            faces.append((c1, (nmaj - 1) * minor_seg + k2, (nmaj - 1) * minor_seg + k))
    return MeshData(verts, faces, closed=True)


def lathe(profile, sides=32, center=(0, 0, 0), rot=None):
    """Revolve profile [(r, z), ...] around local Z; r==0 points become poles."""
    verts, rings = [], []
    for (r, z) in profile:
        if r <= 1e-7:
            rings.append([len(verts)])
            verts.append(Vector((0, 0, z)))
        else:
            ring = []
            for k in range(sides):
                a = TAU * k / sides
                ring.append(len(verts))
                verts.append(Vector((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)
    faces = []
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        if len(A) == 1 and len(B) > 1:
            for k in range(sides):
                faces.append((A[0], B[k], B[(k + 1) % sides]))
        elif len(A) > 1 and len(B) == 1:
            for k in range(sides):
                faces.append((A[k], A[(k + 1) % sides], B[0]))
        elif len(A) > 1 and len(B) > 1:
            for k in range(sides):
                k2 = (k + 1) % sides
                faces.append((A[k], A[k2], B[k2], B[k]))
    # caps if open ends
    if len(rings[0]) > 1:
        c = len(verts)
        verts.append(Vector((0, 0, profile[0][1])))
        for k in range(sides):
            faces.append((c, rings[0][(k + 1) % sides], rings[0][k]))
    if len(rings[-1]) > 1:
        c = len(verts)
        verts.append(Vector((0, 0, profile[-1][1])))
        for k in range(sides):
            faces.append((c, rings[-1][k], rings[-1][(k + 1) % sides]))
    c = Vector(center)
    vv = [(rot @ p if rot is not None else p) + c for p in verts]
    return MeshData(vv, faces, closed=True)


def gem(center=(0, 0, 0), size=0.1, direction=(0, -1, 0), sides=8, table=0.55,
        crown=0.30, pavilion=0.50, up_hint=(0, 0, 1), roll=0.0):
    """Faceted brilliant-cut gem (table + crown + pavilion), local +Z -> direction."""
    rot = rot_from_z(direction, up_hint)
    if roll:
        rot = rot @ Matrix.Rotation(roll, 3, 'Z')
    verts = []
    # bottom culet
    verts.append(Vector((0, 0, -pavilion * size)))
    girdle = []
    for k in range(sides):
        a = TAU * k / sides
        girdle.append(len(verts))
        verts.append(Vector((size * math.cos(a), size * math.sin(a), 0.0)))
    table_ring = []
    for k in range(sides):
        a = TAU * (k + 0.5) / sides
        table_ring.append(len(verts))
        verts.append(Vector((size * table * math.cos(a), size * table * math.sin(a), crown * size)))
    faces = []
    for k in range(sides):
        k2 = (k + 1) % sides
        faces.append((0, girdle[k2], girdle[k]))
        faces.append((girdle[k], girdle[k2], table_ring[k2], table_ring[k]))
    faces.append(tuple(reversed(table_ring)))
    c = Vector(center)
    vv = [(rot @ p) + c for p in verts]
    return MeshData(vv, faces, closed=True)


def gem_bezel(center, size, direction=(0, -1, 0), up_hint=(0, 0, 1), major=1.06, minor=0.07):
    """Gold bezel ring that sits on a gem's girdle."""
    rot = rot_from_z(direction, up_hint)
    c = Vector(center)
    t = torus((0, 0, 0), size * major, size * minor, axis=(0, 0, 1), major_seg=20, minor_seg=6)
    t.v = [rot @ p + c for p in t.v]
    return t


def grid_surface(rows, close_u=False, close_v=False, flip=False):
    """Open quad surface from rows of points (all rows same length)."""
    nv = len(rows)
    nu = len(rows[0])
    verts = []
    idx = {}
    for i, row in enumerate(rows):
        for j, p in enumerate(row):
            idx[(i, j)] = len(verts)
            verts.append(Vector(p))
    faces = []
    for i in range(nv - (0 if close_v else 1)):
        i2 = (i + 1) % nv
        for j in range(nu - (0 if close_u else 1)):
            j2 = (j + 1) % nu
            faces.append((idx[(i, j)], idx[(i, j2)], idx[(i2, j2)], idx[(i2, j)]))
    if flip:
        faces = [tuple(reversed(f)) for f in faces]
    return MeshData(verts, faces, closed=False)


def disc(center=(0, 0, 0), radius=1.0, normal=(0, 0, 1), rings=3, segs=24, dome=0.0):
    """Round domed disc with clean concentric quad rings (for irises, pads, markings)."""
    rot = rot_from_z(normal)
    c = Vector(center)
    verts = [c + rot @ Vector((0, 0, dome))]
    for ir in range(1, rings + 1):
        rr = radius * ir / rings
        h = dome * (1.0 - (ir / rings) ** 2)
        for k in range(segs):
            a = TAU * k / segs
            verts.append(c + rot @ Vector((rr * math.cos(a), rr * math.sin(a), h)))
    faces = []

    def ix(ir, k):
        return 1 + (ir - 1) * segs + (k % segs)

    for k in range(segs):
        faces.append((0, ix(1, k), ix(1, k + 1)))
    for ir in range(1, rings):
        for k in range(segs):
            faces.append((ix(ir, k), ix(ir + 1, k), ix(ir + 1, k + 1), ix(ir, k + 1)))
    return MeshData(verts, faces, closed=False)


def box(center=(0, 0, 0), size=(1, 1, 1), rot=None, bevel=0.0):
    """Simple box (used for widgets / stylized blocks)."""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    vs = [Vector((sx * hx, sy * hy, sz * hz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    vv = []
    for p in vs:
        q = rot @ p if rot is not None else p
        vv.append(q + Vector(center))
    return MeshData(vv, fs, closed=True)


def cylinder(center=(0, 0, 0), radius=1.0, height=0.1, sides=32, axis=(0, 0, 1), top_radius=None):
    rt = radius if top_radius is None else top_radius
    prof = [(0, -height / 2), (radius, -height / 2), (rt, height / 2), (0, height / 2)]
    m = lathe(prof, sides=sides)
    rot = rot_from_z(axis)
    m.v = [rot @ p + Vector(center) for p in m.v]
    return m


def torus_widget(radius=1.0, thickness=0.045, axis=(0, 0, 1), major_seg=20):
    return torus((0, 0, 0), radius, thickness, axis=axis, major_seg=major_seg, minor_seg=5)


def diamond_widget(radius=1.0, thickness=0.05):
    # simple octahedron-ish wire cube rotated to read as a diamond
    return box((0, 0, 0), (radius * 1.2, radius * 1.2, radius * 1.2), rot=Matrix.Rotation(math.radians(45), 3, 'Z'))
