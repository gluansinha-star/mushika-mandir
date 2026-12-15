"""Geometry + material helpers for the Mushika Mandir Blender build."""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler
from mathutils.geometry import tessellate_polygon
from math import sin, cos, pi, sqrt, atan2, radians

# ----------------------------------------------------------------------------
# Collections
# ----------------------------------------------------------------------------
_COLLS = {}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _COLLS.clear()


def coll(name):
    if name in _COLLS:
        return _COLLS[name]
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    _COLLS[name] = c
    return c


# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
MATS = {}


def _s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(_s2l(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def make_mat(name, hexcolor, metallic=0.0, roughness=0.6, emission=None,
             emission_strength=0.0, alpha=1.0, coat=0.0, specular=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    rgb = hex_rgb(hexcolor)
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Alpha' in bsdf.inputs:
        bsdf.inputs['Alpha'].default_value = alpha
    if specular is not None and 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = specular
    if coat and 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
    if emission is not None:
        ergb = hex_rgb(emission)
        bsdf.inputs['Emission Color'].default_value = (*ergb, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    m.diffuse_color = (*rgb, alpha)
    m.use_backface_culling = False
    MATS[name] = m
    return m


def mat(name):
    return MATS[name]


def build_materials():
    # Stone & plaster
    make_mat('marble_cream', '#E9DCC4', 0.0, 0.58)
    make_mat('marble_light', '#F5ECDC', 0.0, 0.5)
    make_mat('marble_shadow', '#C8B393', 0.0, 0.65)
    make_mat('sandstone_red', '#B04A34', 0.0, 0.72)
    make_mat('sandstone_deep', '#843223', 0.0, 0.75)
    make_mat('sandstone_warm', '#CF855E', 0.0, 0.68)
    make_mat('terracotta', '#C06A45', 0.0, 0.75)
    make_mat('plaster_teal', '#1C5960', 0.0, 0.55)
    make_mat('plaster_indigo', '#17294A', 0.0, 0.6)
    make_mat('plaster_vermilion', '#9E2F1F', 0.0, 0.6)
    make_mat('charcoal', '#24201E', 0.0, 0.7)
    make_mat('wood_dark', '#3B2519', 0.0, 0.6)

    # Metals
    make_mat('gold', '#E0A93E', 1.0, 0.28)
    make_mat('gold_bright', '#F4C65A', 1.0, 0.19)
    make_mat('gold_dark', '#A27025', 1.0, 0.36)
    make_mat('rose_gold', '#D98F68', 1.0, 0.3)
    make_mat('ear_rose', '#BB5540', 0.65, 0.34)
    make_mat('silver', '#C9CED6', 1.0, 0.25)
    make_mat('copper_verdigris', '#3F8D7E', 0.55, 0.46)
    make_mat('copper_dark', '#2C6B62', 0.6, 0.42)
    make_mat('copper_ridge', '#D7A84B', 0.9, 0.32)
    make_mat('brass', '#C08A36', 1.0, 0.3)

    # Gems & stones
    make_mat('ruby', '#B3122B', 0.15, 0.12, emission='#7A0A1C', emission_strength=0.4, coat=0.5)
    make_mat('emerald', '#0E7A5A', 0.15, 0.15, emission='#064B36', emission_strength=0.3, coat=0.5)
    make_mat('obsidian', '#100D10', 0.1, 0.08, coat=0.6)
    make_mat('pearl', '#F2EADB', 0.1, 0.22, coat=0.3)
    make_mat('lapis', '#16326B', 0.0, 0.35)

    # Stained glass & fire
    make_mat('glass_teal', '#1B8E8D', 0.0, 0.2, emission='#1FA6A1', emission_strength=1.7)
    make_mat('glass_ruby', '#BF352B', 0.0, 0.2, emission='#D8422F', emission_strength=1.5)
    make_mat('glass_amber', '#EFA333', 0.0, 0.2, emission='#F7AE38', emission_strength=1.9)
    make_mat('glass_sapphire', '#2850A8', 0.0, 0.2, emission='#2D60C8', emission_strength=1.4)
    make_mat('glass_gold', '#F6C964', 0.0, 0.2, emission='#FFD46A', emission_strength=2.2)
    make_mat('glass_violet', '#6A3A9A', 0.0, 0.2, emission='#7B47B4', emission_strength=1.3)
    make_mat('glass_dark', '#101927', 0.1, 0.2)
    make_mat('flame', '#FFB13C', 0.0, 0.3, emission='#FFB24A', emission_strength=9.0)
    make_mat('flame_core', '#FFE6A6', 0.0, 0.2, emission='#FFE3A0', emission_strength=14.0)
    make_mat('lamp_clay', '#9A4C2E', 0.0, 0.8)

    # Water
    make_mat('water', '#0F3B45', 0.35, 0.06, coat=0.6)
    make_mat('water_lotus_pad', '#2E6B4C', 0.0, 0.65)

    # Flora & offerings
    make_mat('marigold_orange', '#F0871A', 0.0, 0.62, emission='#F0871A', emission_strength=0.1)
    make_mat('marigold_yellow', '#F6C22C', 0.0, 0.62, emission='#F6C22C', emission_strength=0.12)
    make_mat('marigold_red', '#D14A1E', 0.0, 0.65)
    make_mat('leaf_green', '#3F6A3B', 0.0, 0.75)
    make_mat('lotus_pink', '#E9A0AE', 0.0, 0.55)
    make_mat('lotus_cream', '#F3E4D2', 0.0, 0.55)
    make_mat('lotus_gold', '#EDC267', 0.6, 0.35)
    make_mat('modak', '#D99B3F', 0.25, 0.5)
    make_mat('saffron_cloth', '#E5761C', 0.0, 0.75)
    make_mat('cloth_teal', '#175C63', 0.0, 0.75)
    make_mat('cloth_red', '#A12C22', 0.0, 0.75)

    # Grounds
    make_mat('plaza_stone', '#C6B08F', 0.0, 0.86)
    make_mat('plaza_dark', '#9F8769', 0.0, 0.88)
    make_mat('plaza_light', '#D8C6A8', 0.0, 0.82)
    make_mat('causeway_stone', '#E3D2B6', 0.0, 0.72)
    make_mat('floor_tile_cream', '#DCC9AA', 0.0, 0.62)
    make_mat('floor_tile_red', '#B25A43', 0.0, 0.62)
    make_mat('floor_tile_teal', '#1E6A6C', 0.0, 0.58)
    make_mat('floor_tile_gold', '#D6A346', 0.4, 0.4)
    make_mat('earth', '#8F755A', 0.0, 0.95)
    make_mat('landscape', '#3E5744', 0.0, 0.95)
    make_mat('hedge', '#2F5237', 0.0, 0.85)
    make_mat('cypress_a', '#264535', 0.0, 0.9)
    make_mat('cypress_b', '#1F3A2D', 0.0, 0.9)
    make_mat('cypress_trunk', '#4B3524', 0.0, 0.85)
    make_mat('grass', '#4B6A3E', 0.0, 0.9)

    # Pilgrim mice
    make_mat('fur_grey', '#8E8580', 0.0, 0.85)
    make_mat('fur_light', '#C9BAA7', 0.0, 0.85)
    make_mat('fur_dark', '#5F5855', 0.0, 0.85)
    make_mat('fur_warm', '#A68B73', 0.0, 0.85)
    make_mat('mouse_belly', '#E6D9C6', 0.0, 0.8)
    make_mat('mouse_pink', '#D9928D', 0.0, 0.7)
    make_mat('mouse_nose', '#C56A70', 0.0, 0.55)
    make_mat('mouse_whisker', '#30272A', 0.0, 0.6)
    make_mat('mouse_eye', '#120F12', 0.0, 0.08, coat=0.6)
    make_mat('eye_glint', '#FFFFFF', 0.0, 0.2, emission='#FFFFFF', emission_strength=1.5)


# ----------------------------------------------------------------------------
# Matrix helpers
# ----------------------------------------------------------------------------
def T(x, y, z):
    return Matrix.Translation((x, y, z))


def RZ(a):
    return Matrix.Rotation(a, 4, 'Z')


def RX(a):
    return Matrix.Rotation(a, 4, 'X')


def RY(a):
    return Matrix.Rotation(a, 4, 'Y')


def SC(x, y=None, z=None):
    if y is None:
        y = z = x
    return Matrix.Diagonal((x, y, z, 1.0))


def xform(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    m = Matrix.Translation(loc)
    if isinstance(rot, Matrix):
        m = m @ rot
    else:
        m = m @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    return m @ SC(*scale)


# ----------------------------------------------------------------------------
# Raw geometry generators (return verts, faces)
# ----------------------------------------------------------------------------
def g_ellipsoid(radii=(1, 1, 1), su=12, sv=7):
    rx, ry, rz = radii
    verts = [(0.0, 0.0, rz)]
    for j in range(1, sv):
        th = pi * j / sv
        st, ct = sin(th), cos(th)
        for i in range(su):
            ph = 2 * pi * i / su
            verts.append((rx * st * cos(ph), ry * st * sin(ph), rz * ct))
    bottom_idx = len(verts)
    verts.append((0.0, 0.0, -rz))
    faces = []
    for i in range(su):
        faces.append((0, 1 + i, 1 + (i + 1) % su))
    for j in range(sv - 2):
        a = 1 + j * su
        b = a + su
        for i in range(su):
            i2 = (i + 1) % su
            faces.append((a + i, b + i, b + i2, a + i2))
    a = 1 + (sv - 2) * su
    for i in range(su):
        faces.append((bottom_idx, a + (i + 1) % su, a + i))
    return verts, faces


def g_lathe(profile, seg=24, caps=True):
    """profile: list of (r, z). Closed solid if caps or r==0 at ends."""
    verts = []
    rings = []  # index of first vertex of each ring, or None for pole (single vertex)
    for (r, z) in profile:
        if abs(r) < 1e-7:
            rings.append(('p', len(verts)))
            verts.append((0.0, 0.0, z))
        else:
            rings.append(('r', len(verts)))
            for i in range(seg):
                a = 2 * pi * i / seg
                verts.append((r * cos(a), r * sin(a), z))
    faces = []
    for k in range(len(profile) - 1):
        t0, i0 = rings[k]
        t1, i1 = rings[k + 1]
        if t0 == 'r' and t1 == 'r':
            for i in range(seg):
                i2 = (i + 1) % seg
                faces.append((i0 + i, i0 + i2, i1 + i2, i1 + i))
        elif t0 == 'p' and t1 == 'r':
            for i in range(seg):
                i2 = (i + 1) % seg
                faces.append((i0, i1 + i2, i1 + i))
        elif t0 == 'r' and t1 == 'p':
            for i in range(seg):
                i2 = (i + 1) % seg
                faces.append((i0 + i, i0 + i2, i1))
    if caps:
        if rings and rings[0][0] == 'r' and profile[0][0] > 1e-7:
            base = len(verts)
            z = profile[0][1]
            r = profile[0][0]
            for i in range(seg):
                a = 2 * pi * i / seg
                verts.append((r * cos(a), r * sin(a), z))
            c = len(verts)
            verts.append((0.0, 0.0, z))
            for i in range(seg):
                faces.append((c, base + i, base + (i + 1) % seg))
        if rings and rings[-1][0] == 'r' and profile[-1][0] > 1e-7:
            base = len(verts)
            z = profile[-1][1]
            r = profile[-1][0]
            for i in range(seg):
                a = 2 * pi * i / seg
                verts.append((r * cos(a), r * sin(a), z))
            c = len(verts)
            verts.append((0.0, 0.0, z))
            for i in range(seg):
                faces.append((c, base + (i + 1) % seg, base + i))
    return verts, faces


def g_box(sx, sy, sz):
    x, y, z = sx / 2, sy / 2, sz / 2
    verts = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
             (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return verts, faces


def g_torus(R, r, major_seg=28, minor_seg=8):
    verts = []
    for i in range(major_seg):
        a = 2 * pi * i / major_seg
        ca, sa = cos(a), sin(a)
        for j in range(minor_seg):
            b = 2 * pi * j / minor_seg
            rr = R + r * cos(b)
            verts.append((rr * ca, rr * sa, r * sin(b)))
    faces = []
    for i in range(major_seg):
        i2 = (i + 1) % major_seg
        for j in range(minor_seg):
            j2 = (j + 1) % minor_seg
            faces.append((i * minor_seg + j, i2 * minor_seg + j, i2 * minor_seg + j2, i * minor_seg + j2))
    return verts, faces


def _cr_point(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return (
        0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
        0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
        0.5 * ((2 * p1[2]) + (-p0[2] + p2[2]) * t + (2 * p0[2] - 5 * p1[2] + 4 * p2[2] - p3[2]) * t2 + (-p0[2] + 3 * p1[2] - 3 * p2[2] + p3[2]) * t3),
        0.5 * ((2 * p1[3]) + (-p0[3] + p2[3]) * t + (2 * p0[3] - 5 * p1[3] + 4 * p2[3] - p3[3]) * t2 + (-p0[3] + 3 * p1[3] - 3 * p2[3] + p3[3]) * t3),
    )


def smooth_path(points, samples=6):
    """points: list of (x,y,z,r). Returns resampled list of (x,y,z,r)."""
    pts = [tuple(p) for p in points]
    if len(pts) < 2:
        return pts
    if samples <= 1 or len(pts) == 2:
        return pts
    ext = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples):
            t = s / samples
            out.append(_cr_point(p0, p1, p2, p3, t))
    out.append(pts[-1])
    return out


def g_tube(points, seg=8, samples=6, caps=True):
    """points: list of (x,y,z,radius)."""
    pts = smooth_path(points, samples)
    n = len(pts)
    verts = []
    for i in range(n):
        p = Vector(pts[i][:3])
        r = max(0.001, pts[i][3])
        if i == 0:
            tan = Vector(pts[1][:3]) - p
        elif i == n - 1:
            tan = p - Vector(pts[n - 2][:3])
        else:
            tan = Vector(pts[i + 1][:3]) - Vector(pts[i - 1][:3])
        if tan.length < 1e-8:
            tan = Vector((0, 0, 1))
        tan.normalize()
        ref = Vector((0, 0, 1)) if abs(tan.z) < 0.92 else Vector((1, 0, 0))
        n1 = tan.cross(ref)
        if n1.length < 1e-6:
            n1 = Vector((1, 0, 0))
        n1.normalize()
        n2 = tan.cross(n1)
        n2.normalize()
        for k in range(seg):
            a = 2 * pi * k / seg
            off = n1 * (cos(a) * r) + n2 * (sin(a) * r)
            verts.append((p.x + off.x, p.y + off.y, p.z + off.z))
    faces = []
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    if caps:
        c0 = len(verts)
        verts.append(tuple(pts[0][:3]))
        for k in range(seg):
            faces.append((c0, (k + 1) % seg, k))
        c1 = len(verts)
        verts.append(tuple(pts[-1][:3]))
        base = (n - 1) * seg
        for k in range(seg):
            faces.append((c1, base + k, base + (k + 1) % seg))
    return verts, faces


def g_disc_xz(w, zs, za, z_base, n=10):
    """Glass panel filling a two-centred pointed arch above a sill."""
    c, R = arch_params(w, zs, za)
    verts = []
    faces = []
    xs = [-w + 2 * w * i / n for i in range(n + 1)]
    tops = []
    for x in xs:
        ax = abs(x)
        dz = sqrt(max(0.0, R * R - (ax + c) ** 2))
        tops.append(zs + dz)
    for i, x in enumerate(xs):
        verts.append((x, 0.0, z_base))
        verts.append((x, 0.0, tops[i]))
    for i in range(n):
        a = i * 2
        faces.append((a, a + 2, a + 3, a + 1))
    return verts, faces


# ----------------------------------------------------------------------------
# Multi-part mesh builder (statues, mice, lamps, garlands)
# ----------------------------------------------------------------------------
class MB:
    def __init__(self, name, coll_name, mat_names):
        self.name = name
        self.coll_name = coll_name
        self.mat_names = list(mat_names)
        self.verts = []
        self.faces = []
        self.fmat = []

    def _midx(self, mat_name):
        if isinstance(mat_name, int):
            return mat_name
        if mat_name not in self.mat_names:
            self.mat_names.append(mat_name)
        return self.mat_names.index(mat_name)

    def add(self, verts, faces, mat_name, xf=None):
        midx = self._midx(mat_name)
        off = len(self.verts)
        if xf is not None:
            verts = [tuple(xf @ Vector(v)) for v in verts]
        self.verts.extend(verts)
        for f in faces:
            self.faces.append(tuple(i + off for i in f))
            self.fmat.append(midx)

    def ellipsoid(self, center, radii, mat_name, rot=None, scale=None, su=12, sv=7):
        v, f = g_ellipsoid(radii, su, sv)
        m = Matrix.Translation(center)
        if rot is not None:
            m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
        if scale is not None:
            m = m @ SC(*scale)
        self.add(v, f, mat_name, m)

    def box(self, center, size, mat_name, rot=None):
        v, f = g_box(*size)
        m = Matrix.Translation(center)
        if rot is not None:
            m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
        self.add(v, f, mat_name, m)

    def lathe(self, profile, mat_name, center=(0, 0, 0), seg=20, rot=None, caps=True, scale=None, smooth=None):
        v, f = g_lathe(profile, seg, caps)
        m = Matrix.Translation(center)
        if rot is not None:
            m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
        if scale is not None:
            m = m @ SC(*scale)
        self.add(v, f, mat_name, m)

    def torus(self, R, r, mat_name, center=(0, 0, 0), rot=None, scale=None, major_seg=24, minor_seg=8):
        v, f = g_torus(R, r, major_seg, minor_seg)
        m = Matrix.Translation(center)
        if rot is not None:
            m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
        if scale is not None:
            m = m @ SC(*scale)
        self.add(v, f, mat_name, m)

    def tube(self, points, mat_name, seg=8, samples=5, caps=True, xf=None):
        v, f = g_tube(points, seg, samples, caps)
        self.add(v, f, mat_name, xf)

    def build(self, smooth=True, recalc=True):
        me = bpy.data.meshes.new(self.name + '_mesh')
        me.from_pydata(self.verts, [], self.faces)
        me.update()
        if recalc:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
        for mn in self.mat_names:
            me.materials.append(mat(mn))
        if len(me.polygons) == len(self.fmat):
            me.polygons.foreach_set('material_index', self.fmat)
        else:
            print('WARN material index mismatch', self.name, len(me.polygons), len(self.fmat))
        me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        coll(self.coll_name).objects.link(ob)
        return ob


# ----------------------------------------------------------------------------
# Object-level builders
# ----------------------------------------------------------------------------
def _finish(name, verts, faces, mat_name, coll_name, smooth=False, recalc=True, xf=None):
    me = bpy.data.meshes.new(name + '_mesh')
    if xf is not None:
        verts = [tuple(xf @ Vector(v)) for v in verts]
    me.from_pydata(verts, [], faces)
    me.update()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    me.materials.append(mat(mat_name))
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll(coll_name).objects.link(ob)
    return ob


def box_m(name, center, size, mat_name, coll_name, rot=None, xf=None, smooth=False):
    v, f = g_box(*size)
    m = Matrix.Translation(center)
    if rot is not None:
        m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
    if xf is not None:
        m = xf @ m
    return _finish(name, v, f, mat_name, coll_name, smooth, True, m)


def lathe_m(name, profile, mat_name, coll_name, center=(0, 0, 0), seg=24,
            smooth=True, rot=None, caps=True, scale=None, xf=None):
    v, f = g_lathe(profile, seg, caps)
    m = Matrix.Translation(center)
    if rot is not None:
        m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
    if scale is not None:
        m = m @ SC(*scale)
    if xf is not None:
        m = xf @ m
    return _finish(name, v, f, mat_name, coll_name, smooth, True, m)


def sphere_m(name, center, radii, mat_name, coll_name, rot=None, su=20, sv=12,
             smooth=True, xf=None):
    if isinstance(radii, (int, float)):
        radii = (radii, radii, radii)
    v, f = g_ellipsoid(radii, su, sv)
    m = Matrix.Translation(center)
    if rot is not None:
        m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
    if xf is not None:
        m = xf @ m
    return _finish(name, v, f, mat_name, coll_name, smooth, True, m)


def torus_m(name, R, r, mat_name, coll_name, center=(0, 0, 0), rot=None,
            scale=None, major_seg=28, minor_seg=10, smooth=True, xf=None):
    v, f = g_torus(R, r, major_seg, minor_seg)
    m = Matrix.Translation(center)
    if rot is not None:
        m = m @ (rot if isinstance(rot, Matrix) else Euler(rot, 'XYZ').to_matrix().to_4x4())
    if scale is not None:
        m = m @ SC(*scale)
    if xf is not None:
        m = xf @ m
    return _finish(name, v, f, mat_name, coll_name, smooth, True, m)


def tube_m(name, points, mat_name, coll_name, seg=8, samples=6, smooth=True, xf=None):
    v, f = g_tube(points, seg, samples)
    return _finish(name, v, f, mat_name, coll_name, smooth, True, xf)


def extrude_poly_m(name, poly_xz, y_front, y_back, mat_name, coll_name, xf=None, smooth=False):
    n = len(poly_xz)
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in poly_xz]])
    verts = [(p[0], y_front, p[1]) for p in poly_xz] + [(p[0], y_back, p[1]) for p in poly_xz]
    faces = []
    for (a, b, c) in tris:
        faces.append((a, b, c))
        faces.append((n + c, n + b, n + a))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return _finish(name, verts, faces, mat_name, coll_name, smooth, True, xf)


# ----------------------------------------------------------------------------
# Arches
# ----------------------------------------------------------------------------
def arch_params(w, zs, za):
    h = za - zs
    c = (h * h - w * w) / (2 * w)
    R = w + c
    return c, R


def arch_z(x, c, zs, R):
    ax = abs(x)
    return zs + sqrt(max(0.0, R * R - (ax + c) ** 2))


def arch_band_m(name, t0, t1, w_in, w_out, zs, c, y_front, depth, mat_name, coll_name, n=18, xf=None):
    """Ribbon following a two-centred arch between normalised parameters t0..t1 (0=apex, 1=springing)."""
    Rin = w_in + c
    Rout = w_out + c
    # sample from t0 to t1 on right half; build full ribbon symmetric
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    inner = []
    outer = []
    for t in ts:
        xin = t * w_in
        xout = t * w_out
        zin = arch_z(xin, c, zs, abs(Rin))
        zout = arch_z(xout, c, zs, abs(Rout))
        inner.append((xin, zin))
        outer.append((xout, zout))
    # Build closed prism using two mirrored halves (vertices at x>=0 and mirrored x<=0, apex shared via duplicate fine)
    # simpler: build one side +X then duplicate mirrored and let faces between at apex overlap seam
    def side(sign):
        vs = []
        for (x, z) in inner:
            vs.append((sign * x, y_front, z))
        for (x, z) in outer:
            vs.append((sign * x, y_front, z))
        for (x, z) in inner:
            vs.append((sign * x, y_front + depth, z))
        for (x, z) in outer:
            vs.append((sign * x, y_front + depth, z))
        m = len(ts)
        fs = []
        for i in range(m - 1):
            # front
            fs.append((i, i + 1, m + i + 1, m + i))
            # back
            fs.append((2 * m + i, 3 * m + i, 3 * m + i + 1, 2 * m + i + 1))
            # inner edge
            fs.append((i, 2 * m + i, 2 * m + i + 1, i + 1))
            # outer edge
            fs.append((m + i, m + i + 1, 3 * m + i + 1, 3 * m + i))
        # ends
        fs.append((0, m, 3 * m, 2 * m))
        e = m - 1
        fs.append((e, 2 * m + e, 3 * m + e, m + e))
        return vs, fs

    v1, f1 = side(1)
    v2, f2 = side(-1)
    off = len(v1)
    verts = v1 + v2
    faces = f1 + [tuple(i + off for i in f) for f in f2]
    return _finish(name, verts, faces, mat_name, coll_name, False, True, xf)


def pointed_surround(center_x, base_z, w0, zs, za, bands, y_front, coll_name, prefix,
                     n=18, xf=None, base_extra=0.0):
    """Create a multi-band carved stone surround + jambs. bands: [(width, depth, mat), ...]."""
    c, R = arch_params(w0, zs, za)
    w_in = w0
    for bi, (bw, depth, mat_name) in enumerate(bands):
        w_out = w_in + bw
        yf = y_front - sum(b[1] for b in bands[:bi]) * 0.0  # all bands share front (stacked depth via bi)
        yf = y_front - 0.0
        # arch band (protrude slightly more for inner bands); shift band to the window centre
        arch_xf = T(center_x, 0, 0) if xf is None else (xf @ T(center_x, 0, 0))
        arch_band_m(f'{prefix}_arch_{bi}', 0.0, 1.0, w_in, w_out, zs, c, yf, depth, mat_name, coll_name, n, arch_xf)
        # jambs
        for sign in (-1, 1):
            xc = center_x + sign * (w_in + w_out) / 2.0
            h = zs - base_z + bw * 0.0 + 0.02
            box_m(f'{prefix}_jamb_{bi}_{sign}', (xc, yf + depth / 2.0, base_z + h / 2.0),
                  (bw, depth, h), mat_name, coll_name, xf=xf)
        w_in = w_out


def glass_window(xf, prefix, cx, z_base, w, zs, za, mat_left, mat_right,
                 frame_bands=None, coll_name='Wings', rosette=True, mullion=True):
    """Stained-glass lancet window built in local coords (faces -Y) then transformed by xf."""
    if frame_bands is None:
        frame_bands = [(0.14, 0.24, 'gold_dark'), (0.30, 0.2, 'sandstone_red'), (0.26, 0.14, 'marble_light')]
    c, R = arch_params(w, zs, za)
    n = 12
    # glass fill, two materials split left/right
    xs = [-w + 2 * w * i / n for i in range(n + 1)]
    tops = [arch_z(x, c, zs, R) for x in xs]
    verts = []
    for i, x in enumerate(xs):
        verts.append((x, -0.055, z_base))
        verts.append((x, -0.055, tops[i]))
    faces_l, faces_r = [], []
    for i in range(n):
        a = i * 2
        quad = (a, a + 2, a + 3, a + 1)
        if xs[i] + xs[i + 1] < 0:
            faces_l.append(quad)
        else:
            faces_r.append(quad)
    # build multi-material glass object
    me = bpy.data.meshes.new(prefix + '_glass_mesh')
    me.from_pydata(verts, [], faces_l + faces_r)
    me.update()
    me.materials.append(mat(mat_left))
    me.materials.append(mat(mat_right))
    for i, p in enumerate(me.polygons):
        p.material_index = 0 if i < len(faces_l) else 1
    ob = bpy.data.objects.new(prefix + '_glass', me)
    ob.matrix_world = xf @ T(cx, 0, 0)
    coll(coll_name).objects.link(ob)
    # slight dark lead lines: vertical center bar and transom
    if mullion:
        box_m(prefix + '_mullion', (cx, -0.14, (z_base + zs + 0.45 * (za - zs)) / 2), (0.09, 0.09, (zs - z_base) + 0.45 * (za - zs)), 'gold_dark', coll_name, xf=xf)
        box_m(prefix + '_transom', (cx, -0.14, zs - 0.15), (2 * w, 0.09, 0.08), 'gold_dark', coll_name, xf=xf)
    if rosette:
        zc = zs + 0.22 * (za - zs) + 0.15
        rr = max(0.28, w * 0.46)
        lathe_m(prefix + '_rosette', [(rr, 0), (rr, 0.05)], 'glass_amber', coll_name, center=(0, 0, 0), seg=20,
                smooth=False, rot=RX(pi / 2), xf=xf @ T(cx, -0.09, zc))
        torus_m(prefix + '_rosette_ring', rr + 0.02, 0.055, 'gold', coll_name, center=(0, 0, 0), rot=RX(pi / 2), xf=xf @ T(cx, -0.13, zc))
    # frame
    pointed_surround(cx, z_base, w, zs, za, frame_bands, y_front=0.0, coll_name=coll_name, prefix=prefix, n=12, xf=xf)
    return ob


# ----------------------------------------------------------------------------
# Misc
# ----------------------------------------------------------------------------
def text_mesh(name, text, font_path, size, extrude, mat_name, coll_name, xf,
              align='CENTER', spacing=1.0, bevel=0.0):
    fnt = bpy.data.fonts.load(font_path)
    cu = bpy.data.curves.new(name + '_curve', 'FONT')
    cu.body = text
    cu.font = fnt
    cu.size = size
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.space_character = spacing
    if bevel > 0:
        cu.bevel_depth = bevel
        cu.bevel_resolution = 1
    ob = bpy.data.objects.new(name + '_tmp', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.name = name + '_mesh'
    bpy.data.objects.remove(ob, do_unlink=True)
    me.materials.clear()
    me.materials.append(mat(mat_name))
    ob2 = bpy.data.objects.new(name, me)
    ob2.matrix_world = xf
    coll(coll_name).objects.link(ob2)
    return ob2


def ring_flat_m(name, center, r_in, r_out, depth, mat_name, coll_name, seg=40, xf=None):
    """Rectangular-section ring in the XZ plane facing -Y."""
    prof = [(r_in, -depth / 2), (r_out, -depth / 2), (r_out, depth / 2), (r_in, depth / 2), (r_in, -depth / 2)]
    v, f = g_lathe(prof, seg, caps=False)
    m = T(*center) @ RX(pi / 2)
    if xf is not None:
        m = xf @ m
    return _finish(name, v, f, mat_name, coll_name, False, True, m)


def catmull_points(pts, samples=8):
    """Return list of Vector sampled along a Catmull-Rom path."""
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples):
            t = s / samples
            r = _cr_point((*p0, 0), (*p1, 0), (*p2, 0), (*p3, 0), t)
            out.append(Vector((r[0], r[1], r[2])))
    out.append(Vector(pts[-1]))
    return out
