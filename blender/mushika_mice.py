"""Stylised pilgrim mice for Mushika Mandir (mesh generation + placement)."""
import bpy
import bmesh
from mathutils import Vector, Matrix
from math import pi
from mushika_lib import (MB, mat, coll, T, RX, RY, RZ, g_ellipsoid)

_MOUSE_MESH_CACHE = {}


def _mesh_from_mb(mb, mesh_name):
    me = bpy.data.meshes.new(mesh_name)
    me.from_pydata(mb.verts, [], mb.faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for mn in mb.mat_names:
        me.materials.append(mat(mn))
    me.polygons.foreach_set('material_index', mb.fmat)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    return me


def _cached_obj(mb, key, display_name, coll_name):
    cache_key = (key, tuple(mb.mat_names))
    if cache_key in _MOUSE_MESH_CACHE:
        me = _MOUSE_MESH_CACHE[cache_key]
    else:
        me = _mesh_from_mb(mb, 'mouse_mesh_%d' % len(_MOUSE_MESH_CACHE))
        _MOUSE_MESH_CACHE[cache_key] = me
    ob = bpy.data.objects.new(display_name, me)
    coll(coll_name).objects.link(ob)
    return ob


def _head_matrix(pivot, pitch):
    p = Vector(pivot)
    return T(*p) @ RX(pitch) @ T(-p.x, -p.y, -p.z)


def _ell(mb, center, radii, mat_name, xf=None, rot=None, su=12, sv=7):
    v, f = g_ellipsoid(radii, su, sv)
    R = Matrix.Identity(4)
    if rot is not None:
        R = rot.to_4x4() if len(rot) == 3 else rot
    m = T(*center) @ R
    if xf is not None:
        m = xf @ m
    mb.add(v, f, mat_name, m)


def _head_parts(mb, fur, head_xf, fur_ears=True, s_positions=(-1, 1),
                eye_z=0.925, eye_y=-0.398, eye_mat='mouse_eye', glint=True,
                whisker_mat='mouse_whisker', ear_scale=1.0, ear_offset=1.0,
                ear_center=(0.235, -0.055, 1.105), nose_mat='mouse_nose'):
    """Head features in sitting-mouse local coordinates, all transformed by head_xf."""
    _ell(mb, (0, -0.16, 0.88), (0.30, 0.30, 0.26), fur, xf=head_xf, su=14, sv=8)
    _ell(mb, (0, -0.40, 0.82), (0.19, 0.20, 0.155), fur, xf=head_xf, su=12, sv=7)
    _ell(mb, (0.125, -0.40, 0.80), (0.12, 0.13, 0.10), fur, xf=head_xf, su=10, sv=6)
    _ell(mb, (-0.125, -0.40, 0.80), (0.12, 0.13, 0.10), fur, xf=head_xf, su=10, sv=6)
    mb.tube([(0, -0.36, 0.84, 0.18), (0, -0.47, 0.81, 0.135), (0, -0.605, 0.775, 0.075)],
            fur, seg=8, samples=4, xf=head_xf)
    _ell(mb, (0, -0.64, 0.783), (0.062, 0.055, 0.055), nose_mat, xf=head_xf, su=10, sv=6)
    for s in s_positions:
        _ell(mb, (s * 0.172, eye_y, eye_z), (0.050, 0.045, 0.062), eye_mat,
             xf=head_xf, rot=RZ(s * 0.42), su=10, sv=6)
        if glint:
            _ell(mb, (s * 0.180, -0.442, 0.947), (0.017, 0.011, 0.018), 'eye_glint',
                 xf=head_xf, su=8, sv=5)
        ear_rot = RZ(s * 0.45) @ RY(s * 0.28) @ RX(-0.10)
        ear_c = Vector((ear_center[0] * s, ear_center[1], ear_center[2]))
        er = (0.215 * ear_scale, 0.065 * ear_scale, 0.235 * ear_scale)
        _ell(mb, tuple(ear_c), er, fur if fur_ears else 'gold', xf=head_xf, rot=ear_rot, su=14, sv=8)
        normal = ear_rot.to_3x3() @ Vector((0, -1, 0))
        _ell(mb, tuple(ear_c + normal * (0.040 * ear_scale * ear_offset)),
             (0.148 * ear_scale, 0.032 * ear_scale, 0.168 * ear_scale), 'rose_gold' if not fur_ears else 'mouse_pink',
             xf=head_xf, rot=ear_rot, su=12, sv=7)
        mb.tube([(s * 0.09, -0.585, 0.805, 0.012), (s * 0.31, -0.63, 0.835, 0.008), (s * 0.53, -0.55, 0.885, 0.004)],
                whisker_mat, seg=4, samples=3, xf=head_xf)
        mb.tube([(s * 0.09, -0.585, 0.785, 0.012), (s * 0.33, -0.62, 0.775, 0.008), (s * 0.56, -0.52, 0.745, 0.004)],
                whisker_mat, seg=4, samples=3, xf=head_xf)
        mb.tube([(s * 0.09, -0.575, 0.765, 0.011), (s * 0.29, -0.58, 0.705, 0.007), (s * 0.47, -0.50, 0.63, 0.004)],
                whisker_mat, seg=4, samples=3, xf=head_xf)


# ----------------------------------------------------------------------------
# Sitting / bowing mouse
# ----------------------------------------------------------------------------
def build_sit(name, fur, location=(0, 0, 0), rot_z=0.0, scale=1.0, coll_name='Mice',
              head_pitch=0.0, item='modak', scarf=None, tail_side=1):
    mb = MB(name, coll_name, ['mouse_belly', 'mouse_pink', 'mouse_nose', 'mouse_eye',
                              'mouse_whisker', 'eye_glint', 'modak'])
    head_xf = _head_matrix((0, -0.05, 0.76), head_pitch)

    _ell(mb, (0, 0.10, 0.44), (0.36, 0.37, 0.46), fur, su=14, sv=8)
    _ell(mb, (0.27, 0.18, 0.25), (0.22, 0.30, 0.26), fur, su=10, sv=6)
    _ell(mb, (-0.27, 0.18, 0.25), (0.22, 0.30, 0.26), fur, su=10, sv=6)
    _ell(mb, (0, -0.12, 0.42), (0.26, 0.26, 0.36), 'mouse_belly', su=12, sv=7)

    _head_parts(mb, fur, head_xf)

    if item == 'flower':
        for s in (-1, 1):
            mb.tube([(s * 0.27, -0.10, 0.66, 0.075), (s * 0.21, -0.27, 0.58, 0.066), (s * 0.065, -0.375, 0.60, 0.058)],
                    fur, seg=7, samples=4)
            _ell(mb, (s * 0.052, -0.39, 0.605), (0.064, 0.070, 0.064), 'mouse_pink', su=10, sv=6)
        _ell(mb, (0, -0.425, 0.622), (0.092, 0.085, 0.088), 'marigold_orange', su=10, sv=6)
        _ell(mb, (0.03, -0.455, 0.69), (0.042, 0.032, 0.042), 'marigold_yellow', su=8, sv=5)
        _ell(mb, (-0.06, -0.44, 0.675), (0.065, 0.028, 0.045), 'leaf_green', rot=RZ(0.5), su=8, sv=5)
    else:
        for s in (-1, 1):
            mb.tube([(s * 0.27, -0.10, 0.66, 0.075), (s * 0.20, -0.28, 0.585, 0.067), (s * 0.085, -0.405, 0.575, 0.058)],
                    fur, seg=7, samples=4)
            _ell(mb, (s * 0.078, -0.43, 0.58), (0.067, 0.074, 0.067), 'mouse_pink', su=10, sv=6)
        item_mat = 'modak' if item == 'modak' else item
        _ell(mb, (0, -0.475, 0.602), (0.105, 0.10, 0.115), item_mat, su=12, sv=7)
        _ell(mb, (0, -0.50, 0.70), (0.036, 0.034, 0.04),
             'gold' if item_mat == 'gold_bright' else 'gold_bright', su=8, sv=5)

    if scarf:
        mb.torus(0.268, 0.060, scarf, center=(0, -0.062, 0.705), rot=RX(0.22),
                 scale=(1.0, 0.96, 1.0), major_seg=18, minor_seg=7)
        _ell(mb, (0, -0.335, 0.655), (0.05, 0.035, 0.05), 'gold_bright', su=8, sv=5)

    for s in (-1, 1):
        _ell(mb, (s * 0.21, -0.17, 0.078), (0.115, 0.235, 0.078), fur, su=12, sv=6)
        for k in (-1, 0, 1):
            _ell(mb, (s * 0.21 + k * 0.062, -0.388, 0.056), (0.036, 0.060, 0.040),
                 'mouse_pink', su=8, sv=5)

    t = tail_side
    tail_pts = [(0, 0.38, 0.17, 0.066), (t * 0.08, 0.60, 0.085, 0.060), (t * 0.40, 0.70, 0.054, 0.050),
                (t * 0.68, 0.48, 0.047, 0.042), (t * 0.72, 0.16, 0.045, 0.034),
                (t * 0.58, -0.10, 0.048, 0.027), (t * 0.44, -0.24, 0.058, 0.020)]
    mb.tube(tail_pts, 'mouse_pink', seg=7, samples=5)

    key = ('sit', fur, round(head_pitch, 2), item, scarf, tail_side)
    ob = _cached_obj(mb, key, name, coll_name)
    ob.location = location
    ob.rotation_euler = (0.0, 0.0, rot_z)
    ob.scale = (scale, scale, scale)
    return ob


# ----------------------------------------------------------------------------
# Walking mouse
# ----------------------------------------------------------------------------
def build_walk(name, fur, location=(0, 0, 0), rot_z=0.0, scale=1.0, coll_name='Mice',
               head_pitch=0.0, scarf=None, tail_side=1):
    mb = MB(name, coll_name, ['mouse_belly', 'mouse_pink', 'mouse_nose', 'mouse_eye',
                              'mouse_whisker', 'eye_glint'])
    _ell(mb, (0, 0.06, 0.345), (0.245, 0.46, 0.255), fur, su=14, sv=8)
    _ell(mb, (0, -0.27, 0.37), (0.22, 0.22, 0.21), fur, su=12, sv=7)
    _ell(mb, (0, -0.30, 0.285), (0.155, 0.16, 0.135), 'mouse_belly', su=10, sv=6)

    head_xf = _head_matrix((0, -0.26, 0.40), head_pitch)
    # head
    _ell(mb, (0, -0.44, 0.46), (0.225, 0.255, 0.22), fur, xf=head_xf, su=14, sv=8)
    _ell(mb, (0, -0.63, 0.405), (0.15, 0.17, 0.12), fur, xf=head_xf, su=12, sv=7)
    _ell(mb, (0.095, -0.63, 0.39), (0.095, 0.105, 0.085), fur, xf=head_xf, su=10, sv=6)
    _ell(mb, (-0.095, -0.63, 0.39), (0.095, 0.105, 0.085), fur, xf=head_xf, su=10, sv=6)
    mb.tube([(0, -0.58, 0.41, 0.135), (0, -0.71, 0.385, 0.095), (0, -0.83, 0.37, 0.052)],
            fur, seg=8, samples=4, xf=head_xf)
    _ell(mb, (0, -0.858, 0.37), (0.052, 0.046, 0.046), 'mouse_nose', xf=head_xf, su=10, sv=6)

    for s in (-1, 1):
        _ell(mb, (s * 0.132, -0.632, 0.502), (0.045, 0.040, 0.054), 'mouse_eye',
             xf=head_xf, rot=RZ(s * 0.40), su=10, sv=6)
        _ell(mb, (s * 0.140, -0.672, 0.521), (0.0155, 0.011, 0.0165), 'eye_glint',
             xf=head_xf, su=8, sv=5)

        ear_rot = RZ(s * 0.42) @ RY(s * 0.24)
        ear_c = Vector((s * 0.19, -0.335, 0.655))
        _ell(mb, tuple(ear_c), (0.185, 0.058, 0.20), fur, xf=head_xf, rot=ear_rot, su=12, sv=7)
        normal = ear_rot.to_3x3() @ Vector((0, -1, 0))
        _ell(mb, tuple(ear_c + normal * 0.036), (0.126, 0.028, 0.142), 'mouse_pink',
             xf=head_xf, rot=ear_rot, su=10, sv=6)

        mb.tube([(s * 0.07, -0.78, 0.395, 0.011), (s * 0.27, -0.83, 0.42, 0.007), (s * 0.46, -0.74, 0.46, 0.004)],
                'mouse_whisker', seg=4, samples=3, xf=head_xf)
        mb.tube([(s * 0.07, -0.78, 0.38, 0.011), (s * 0.28, -0.82, 0.36, 0.007), (s * 0.48, -0.72, 0.32, 0.004)],
                'mouse_whisker', seg=4, samples=3, xf=head_xf)
        mb.tube([(s * 0.07, -0.77, 0.365, 0.010), (s * 0.25, -0.78, 0.30, 0.006), (s * 0.42, -0.68, 0.24, 0.004)],
                'mouse_whisker', seg=4, samples=3, xf=head_xf)

        _ell(mb, (s * 0.145, -0.29, 0.165), (0.078, 0.095, 0.165), fur, su=10, sv=6)
        _ell(mb, (s * 0.155, -0.335, 0.052), (0.088, 0.128, 0.052), 'mouse_pink', su=10, sv=6)
        _ell(mb, (s * 0.195, 0.26, 0.205), (0.13, 0.185, 0.205), fur, su=12, sv=6)
        _ell(mb, (s * 0.205, 0.225, 0.052), (0.092, 0.16, 0.052), 'mouse_pink', su=10, sv=6)

    if scarf:
        mb.torus(0.235, 0.056, scarf, center=(0, -0.275, 0.39), rot=RX(pi / 2 + 0.18),
                 major_seg=18, minor_seg=7)

    t = tail_side
    tail_pts = [(0, 0.46, 0.23, 0.058), (t * 0.06, 0.74, 0.11, 0.052), (t * 0.24, 0.98, 0.055, 0.045),
                (t * 0.50, 1.10, 0.046, 0.038), (t * 0.68, 0.94, 0.042, 0.030),
                (t * 0.62, 0.74, 0.045, 0.024), (t * 0.48, 0.64, 0.055, 0.018)]
    mb.tube(tail_pts, 'mouse_pink', seg=7, samples=5)

    key = ('walk', fur, round(head_pitch, 2), scarf, tail_side)
    ob = _cached_obj(mb, key, name, coll_name)
    ob.location = location
    ob.rotation_euler = (0.0, 0.0, rot_z)
    ob.scale = (scale, scale, scale)
    return ob


# ----------------------------------------------------------------------------
# Solid gold mouse (niches, gables, shrines)
# ----------------------------------------------------------------------------
def build_gold_mouse(name, location=(0, 0, 0), rot_z=0.0, scale=1.0, head_pitch=0.10,
                     coll_name='Temple', pose='sit', xf=None):
    mb = MB(name, coll_name, ['gold_bright'])
    fur = 'gold'
    if pose == 'sit':
        _ell(mb, (0, 0.10, 0.44), (0.36, 0.37, 0.46), fur, su=14, sv=8)
        _ell(mb, (0.26, 0.18, 0.25), (0.22, 0.30, 0.26), fur, su=10, sv=6)
        _ell(mb, (-0.26, 0.18, 0.25), (0.22, 0.30, 0.26), fur, su=10, sv=6)
        _ell(mb, (0, -0.11, 0.42), (0.25, 0.24, 0.35), 'gold_bright', su=12, sv=7)
        head_xf = _head_matrix((0, -0.05, 0.76), head_pitch)
        _head_parts(mb, fur, head_xf, fur_ears=False, eye_mat='obsidian', glint=False,
                    whisker_mat='gold_bright', nose_mat='rose_gold')
        for s in (-1, 1):
            mb.tube([(s * 0.27, -0.10, 0.66, 0.075), (s * 0.20, -0.28, 0.585, 0.067), (s * 0.085, -0.405, 0.575, 0.058)],
                    fur, seg=7, samples=4)
            _ell(mb, (s * 0.21, -0.17, 0.078), (0.115, 0.235, 0.078), fur, su=10, sv=6)
        _ell(mb, (0, -0.475, 0.602), (0.105, 0.10, 0.115), 'gold_bright', su=10, sv=6)
        mb.torus(0.265, 0.050, 'gold_bright', center=(0, -0.062, 0.70), rot=RX(0.22),
                 major_seg=16, minor_seg=6)
        mb.tube([(0, 0.38, 0.17, 0.066), (0.08, 0.60, 0.085, 0.060), (0.40, 0.70, 0.054, 0.050),
                 (0.68, 0.48, 0.047, 0.042), (0.72, 0.16, 0.045, 0.034), (0.58, -0.10, 0.048, 0.027),
                 (0.44, -0.24, 0.058, 0.020)], 'gold', seg=7, samples=5)
        key = ('gold_sit', round(head_pitch, 2))
    else:
        _ell(mb, (0, 0.06, 0.345), (0.245, 0.46, 0.255), fur, su=14, sv=8)
        _ell(mb, (0, -0.27, 0.37), (0.22, 0.22, 0.21), fur, su=12, sv=7)
        head_xf = _head_matrix((0, -0.26, 0.40), head_pitch)
        _ell(mb, (0, -0.44, 0.46), (0.225, 0.255, 0.22), fur, xf=head_xf, su=14, sv=8)
        _ell(mb, (0, -0.63, 0.405), (0.15, 0.17, 0.12), fur, xf=head_xf, su=12, sv=7)
        mb.tube([(0, -0.58, 0.41, 0.135), (0, -0.71, 0.385, 0.095), (0, -0.83, 0.37, 0.052)],
                fur, seg=8, samples=4, xf=head_xf)
        _ell(mb, (0, -0.858, 0.37), (0.052, 0.046, 0.046), 'rose_gold', xf=head_xf, su=10, sv=6)
        for s in (-1, 1):
            _ell(mb, (s * 0.132, -0.632, 0.502), (0.045, 0.040, 0.054), 'obsidian',
                 xf=head_xf, rot=RZ(s * 0.40), su=10, sv=6)
            ear_rot = RZ(s * 0.42) @ RY(s * 0.24)
            ear_c = Vector((s * 0.19, -0.335, 0.655))
            _ell(mb, tuple(ear_c), (0.185, 0.058, 0.20), fur, xf=head_xf, rot=ear_rot, su=12, sv=7)
            normal = ear_rot.to_3x3() @ Vector((0, -1, 0))
            _ell(mb, tuple(ear_c + normal * 0.036), (0.126, 0.028, 0.142), 'rose_gold',
                 xf=head_xf, rot=ear_rot, su=10, sv=6)
            _ell(mb, (s * 0.145, -0.29, 0.15), (0.078, 0.09, 0.15), fur, su=8, sv=5)
            _ell(mb, (s * 0.195, 0.26, 0.19), (0.13, 0.185, 0.19), fur, su=10, sv=6)
            _ell(mb, (s * 0.155, -0.335, 0.052), (0.088, 0.128, 0.052), 'rose_gold', su=8, sv=5)
            _ell(mb, (s * 0.205, 0.225, 0.052), (0.092, 0.16, 0.052), 'rose_gold', su=8, sv=5)
        mb.tube([(0, 0.46, 0.23, 0.058), (0.06, 0.74, 0.11, 0.052), (0.24, 0.98, 0.055, 0.045),
                 (0.50, 1.10, 0.046, 0.038), (0.68, 0.94, 0.042, 0.030), (0.62, 0.74, 0.045, 0.024)],
                'gold', seg=7, samples=5)
        key = ('gold_walk',)

    ob = _cached_obj(mb, key, name, coll_name)
    if xf is not None:
        ob.matrix_world = xf
    else:
        ob.location = location
        ob.rotation_euler = (0.0, 0.0, rot_z)
        ob.scale = (scale, scale, scale)
    return ob
