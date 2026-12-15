"""The great golden mouse deity, lotus throne and prabhavali halo."""
import bpy
import bmesh
from mathutils import Vector, Matrix
from math import pi, sin, cos, radians
from mushika_lib import (MB, mat, coll, T, RX, RY, RZ, g_ellipsoid, g_lathe, catmull_points)

IDOL_POS = (0.0, 10.3, 6.0)


def _ell(mb, center, radii, mat_name, xf=None, rot=None, su=14, sv=8):
    v, f = g_ellipsoid(radii, su, sv)
    R = Matrix.Identity(4)
    if rot is not None:
        R = rot.to_4x4() if len(rot) == 3 else rot
    m = T(*center) @ R
    if xf is not None:
        m = xf @ m
    mb.add(v, f, mat_name, m)


def _ell_m(mb, m, radii, mat_name, su=14, sv=8):
    v, f = g_ellipsoid(radii, su, sv)
    mb.add(v, f, mat_name, m)


def _axis_rot(axis):
    return Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()).to_matrix().to_4x4()


def _torus_along(mb, center, axis, R, r, mat_name, major_seg=20, minor_seg=7):
    m = T(*center) @ _axis_rot(axis)
    v, f = g_ellipsoid((1, 1, 1), 4, 2)  # placeholder not used
    from mushika_lib import g_torus
    v, f = g_torus(R, r, major_seg, minor_seg)
    mb.add(v, f, mat_name, m)


def _ring_petal(mb, R, z, theta, radii, mat_name, tilt, su=12, sv=7):
    """Petal arranged around Z axis; radii = (radial_thick, tangential_wide, vertical_len)."""
    m = T(cos(theta) * R, sin(theta) * R, z) @ RZ(theta) @ RY(tilt)
    _ell_m(mb, m, radii, mat_name, su, sv)


def build_idol(coll_name='Idol'):
    mb = MB('Deity_Mushika_Bhagwan', coll_name, ['gold_bright'])

    # ------------------------------------------------------------------ pedestal
    mb.lathe([(4.68, 0.0), (4.68, 0.26), (4.46, 0.42), (4.36, 0.62), (4.02, 0.72), (4.02, 0.90)],
             'sandstone_red', seg=40)
    mb.lathe([(4.12, 0.90), (4.22, 1.00), (4.10, 1.10)], 'gold_bright', seg=40)
    # cushion
    mb.lathe([(3.12, 1.50), (3.44, 1.62), (3.50, 1.80), (3.34, 1.94), (3.10, 2.00), (0.02, 2.00)],
             'plaster_vermilion', seg=40)
    mb.torus(3.38, 0.105, 'gold_bright', center=(0, 0, 1.88), major_seg=40, minor_seg=7)
    # lotus petals (two rings)
    for k in range(26):
        th = 2 * pi * k / 26
        c1 = 'lotus_pink' if k % 2 == 0 else 'lotus_cream'
        _ring_petal(mb, 3.94, 1.22, th, (0.27, 0.72, 1.02), c1, 0.58, su=12, sv=7)
        c2 = 'lotus_cream' if k % 2 == 0 else 'lotus_pink'
        _ring_petal(mb, 3.38, 1.42, th + pi / 26, (0.24, 0.60, 0.86), c2, 0.42, su=10, sv=6)

    # ------------------------------------------------------------------ legs, feet, tail
    _ell(mb, (0, 0.20, 4.55), (2.00, 2.00, 2.72), 'gold', su=30, sv=16)
    _ell(mb, (0, -0.44, 4.28), (1.52, 1.66, 2.04), 'gold_bright', su=26, sv=14)
    for s in (-1, 1):
        _ell(mb, (s * 1.48, -0.25, 2.82), (1.22, 1.72, 0.96), 'gold', rot=RZ(s * 0.16), su=22, sv=12)
        # crossed feet
        rotz = RZ(s * 0.56)
        fc = Vector((s * 0.64, -1.78, 2.40 if s > 0 else 2.24))
        _ell_m(mb, T(*fc) @ rotz, (0.66, 1.02, 0.42), 'gold', su=18, sv=10)
        for dx in (-0.26, 0.0, 0.26):
            p = fc + rotz.to_3x3() @ Vector((dx, -0.92, 0.02))
            _ell(mb, tuple(p), (0.17, 0.18, 0.16), 'rose_gold', su=10, sv=6)

    mb.tube([(1.20, 1.55, 2.45, 0.46), (2.65, 1.98, 2.22, 0.41), (3.58, 0.82, 2.10, 0.34),
             (3.58, -0.78, 2.10, 0.28), (2.85, -1.98, 2.14, 0.22), (1.78, -2.62, 2.20, 0.15)],
            'gold', seg=12, samples=6)
    _ell(mb, (1.74, -2.64, 2.22), (0.25, 0.27, 0.23), 'gold_bright', su=12, sv=7)

    # ------------------------------------------------------------------ head
    _ell(mb, (0, -0.35, 8.75), (1.85, 1.95, 1.75), 'gold', su=32, sv=18)
    for s in (-1, 1):
        _ell(mb, (s * 0.90, -1.42, 8.42), (0.86, 0.96, 0.75), 'gold', su=20, sv=12)
    _ell(mb, (0, -2.02, 8.36), (0.98, 1.12, 0.80), 'gold', su=24, sv=14)
    _ell(mb, (0, -2.75, 8.07), (0.58, 0.72, 0.50), 'gold', su=22, sv=12)
    _ell(mb, (0, -3.42, 8.08), (0.34, 0.29, 0.27), 'rose_gold', su=18, sv=10)
    # tiny buck teeth under the snout
    for s in (-1, 1):
        mb.box((s * 0.072, -3.32, 7.63), (0.115, 0.08, 0.21), 'pearl', rot=RX(0.12))

    # eyes with gold rims and glints
    for s in (-1, 1):
        eye = (s * 0.98, -1.94, 9.17)
        _ell(mb, eye, (0.34, 0.24, 0.40), 'obsidian', rot=RZ(s * 0.22), su=20, sv=12)
        rim_m = T(eye[0] + s * 0.02, eye[1] - 0.075, eye[2]) @ RZ(s * 0.30) @ RX(pi / 2) @ Matrix.Diagonal((0.96, 1.18, 0.8, 1.0))
        from mushika_lib import g_torus
        v, f = g_torus(0.42, 0.075, 26, 8)
        mb.add(v, f, 'gold_bright', rim_m)
        _ell(mb, (eye[0] - s * 0.11, eye[1] - 0.185, eye[2] + 0.14), (0.095, 0.060, 0.105),
             'eye_glint', su=10, sv=6)
        _ell(mb, (eye[0] + s * 0.12, eye[1] - 0.17, eye[2] - 0.13), (0.04, 0.03, 0.045),
             'eye_glint', su=8, sv=5)

    # forehead tilak
    _ell(mb, (0, -1.585, 9.94), (0.30, 0.14, 0.50), 'gold_bright', su=14, sv=8)
    _ell(mb, (0, -1.665, 9.94), (0.19, 0.10, 0.36), 'ruby', su=14, sv=8)

    # ears
    for s in (-1, 1):
        erot = RZ(s * 0.38) @ RY(s * 0.34) @ RX(-0.08)
        ec = Vector((s * 2.18, -0.15, 10.72))
        _ell(mb, tuple(ec), (1.38, 0.44, 1.52), 'gold', rot=erot, su=26, sv=14)
        normal = erot.to_3x3() @ Vector((0, -1, 0))
        _ell(mb, tuple(ec + normal * 0.33), (0.98, 0.25, 1.10), 'ear_rose', rot=erot, su=24, sv=12)
        # earring hoop + pearl
        from mushika_lib import g_torus
        v, f = g_torus(0.50, 0.085, 26, 8)
        m = T(s * 2.76, -0.86, 9.42) @ RZ(s * 0.25) @ RX(pi / 2)
        mb.add(v, f, 'gold_bright', m)
        _ell(mb, (s * 2.80, -0.88, 8.79), (0.20, 0.20, 0.22), 'pearl', su=14, sv=8)
        _ell(mb, (s * 2.80, -1.03, 8.79), (0.08, 0.04, 0.08), 'eye_glint', su=8, sv=5)

    # crown (mukut)
    crow = [(1.28, 10.02), (1.50, 10.22), (1.50, 10.62), (1.28, 10.84), (1.42, 11.12),
            (1.18, 11.52), (0.98, 12.05), (0.74, 12.62), (0.52, 13.12), (0.36, 13.62),
            (0.24, 14.08), (0.16, 14.45), (0.25, 14.60), (0.25, 14.78), (0.12, 15.02), (0.0, 15.30)]
    mb.lathe(crow, 'gold', center=(0, -0.30, 0), seg=28)
    mb.torus(1.50, 0.085, 'gold_bright', center=(0, -0.30, 10.60), major_seg=28, minor_seg=7)
    mb.torus(1.02, 0.055, 'gold_bright', center=(0, -0.30, 12.02), major_seg=24, minor_seg=6)
    for i, ph in enumerate((-1.05, -0.52, 0.0, 0.52, 1.05)):
        rm = RZ(ph) @ RY(0.10)
        pos = T(0, -0.30, 0) @ RZ(ph) @ T(0, -1.46, 11.08)
        size = (0.27, 0.13, 0.56) if i == 2 else (0.22, 0.12, 0.46)
        _ell_m(mb, pos @ rm, size, 'gold_bright' if i == 2 else 'gold', su=14, sv=7)
        gem_c = T(0, -0.30, 0) @ RZ(ph) @ T(0, -1.60, 11.08)
        gem_s = (0.15, 0.08, 0.25) if i == 2 else (0.10, 0.07, 0.17)
        gem_mat = 'ruby' if i == 2 else ('emerald' if i in (1, 3) else 'ruby')
        _ell_m(mb, gem_c, gem_s, gem_mat, su=10, sv=6)
    _ell(mb, (0, -0.30, 15.36), (0.17, 0.17, 0.24), 'gold_bright', su=12, sv=7)

    # ------------------------------------------------------------------ necklaces
    mb.tube([(-1.55, -1.10, 7.05, 0.13), (-0.80, -1.88, 6.50, 0.13), (0, -2.12, 6.28, 0.14),
             (0.80, -1.88, 6.50, 0.13), (1.55, -1.10, 7.05, 0.13)], 'gold_bright', seg=10, samples=5)
    _ell(mb, (0, -2.25, 6.24), (0.22, 0.14, 0.31), 'ruby', su=12, sv=7)
    for s in (-1, 1):
        _ell(mb, (s * 0.78, -2.04, 6.49), (0.16, 0.11, 0.23), 'emerald', su=12, sv=7)
        _ell(mb, (s * 1.37, -1.46, 6.86), (0.15, 0.11, 0.22), 'ruby', su=12, sv=7)
    mb.tube([(-1.66, -0.98, 6.95, 0.085), (-1.56, -1.86, 5.95, 0.085), (-0.95, -2.29, 5.25, 0.085),
             (0, -2.44, 5.02, 0.095), (0.95, -2.29, 5.25, 0.085), (1.56, -1.86, 5.95, 0.085),
             (1.66, -0.98, 6.95, 0.085)], 'gold_dark', seg=8, samples=5)

    # ------------------------------------------------------------------ arms
    from mushika_lib import g_torus

    # right lower arm: abhaya mudra (blessing paw)
    _ell(mb, (1.65, 0.05, 6.40), (0.68, 0.68, 0.68), 'gold', su=18, sv=10)
    mb.tube([(1.65, 0.05, 6.40, 0.58), (2.30, -0.20, 5.65, 0.52), (2.60, -0.62, 5.96, 0.45)],
            'gold', seg=12, samples=6)
    _ell(mb, (2.60, -0.62, 5.96), (0.47, 0.47, 0.47), 'gold', su=16, sv=9)
    mb.tube([(2.60, -0.62, 5.96, 0.45), (3.02, -0.98, 6.66, 0.40), (3.00, -1.25, 7.40, 0.36)],
            'gold', seg=12, samples=6)
    _torus_along(mb, (3.01, -1.21, 7.27), (0.0, -0.27, 0.74), 0.39, 0.085, 'gold_bright')
    _torus_along(mb, (2.42, -0.36, 5.84), (-0.64, -0.42, 0.31), 0.51, 0.085, 'gold_bright')
    _ell(mb, (3.00, -1.40, 7.72), (0.54, 0.27, 0.64), 'gold', rot=RX(-0.12), su=20, sv=11)
    _ell(mb, (3.00, -1.63, 7.64), (0.34, 0.11, 0.42), 'rose_gold', su=16, sv=8)
    for dx, dz in ((-0.30, 0.33), (0.0, 0.42), (0.30, 0.33)):
        _ell(mb, (3.00 + dx, -1.61, 7.66 + dz), (0.13, 0.07, 0.17), 'rose_gold', su=10, sv=6)
    _ell(mb, (2.46, -1.57, 7.66), (0.11, 0.07, 0.18), 'rose_gold', rot=RY(-0.5), su=10, sv=6)

    # left lower arm: holding a modak
    _ell(mb, (-1.65, 0.05, 6.40), (0.68, 0.68, 0.68), 'gold', su=18, sv=10)
    mb.tube([(-1.65, 0.05, 6.40, 0.58), (-2.32, -0.15, 5.45, 0.52), (-2.08, -0.82, 5.15, 0.45)],
            'gold', seg=12, samples=6)
    _ell(mb, (-2.08, -0.82, 5.15), (0.47, 0.47, 0.47), 'gold', su=16, sv=9)
    mb.tube([(-2.08, -0.82, 5.15, 0.45), (-1.38, -1.45, 5.22, 0.40), (-0.78, -1.82, 5.55, 0.36)],
            'gold', seg=12, samples=6)
    _torus_along(mb, (-0.92, -1.70, 5.43), (0.60, -0.37, 0.33), 0.38, 0.085, 'gold_bright')
    _torus_along(mb, (-2.26, -0.32, 5.36), (0.36, -0.78, -0.30), 0.50, 0.085, 'gold_bright')
    _ell(mb, (-0.62, -1.95, 5.74), (0.44, 0.36, 0.44), 'gold', su=18, sv=10)
    mc = Vector((-0.35, -2.22, 6.04))
    _ell(mb, tuple(mc), (0.58, 0.56, 0.62), 'modak', su=20, sv=12)
    for k in range(7):
        th = 2 * pi * k / 7
        mb.tube([(mc.x + cos(th) * 0.26, mc.y + sin(th) * 0.25, mc.z + 0.52, 0.048),
                 (mc.x + cos(th) * 0.48, mc.y + sin(th) * 0.46, mc.z + 0.08, 0.050),
                 (mc.x + cos(th) * 0.33, mc.y + sin(th) * 0.32, mc.z - 0.36, 0.040)],
                'gold_dark', seg=6, samples=4)
    _ell(mb, (mc.x, mc.y, mc.z + 0.62), (0.10, 0.09, 0.14), 'gold', su=10, sv=6)

    # upper right arm: chakra (discus)
    _ell(mb, (1.35, 0.42, 6.95), (0.60, 0.60, 0.60), 'gold', su=16, sv=9)
    mb.tube([(1.35, 0.42, 6.95, 0.52), (2.40, 0.35, 6.85, 0.46), (3.00, 0.10, 7.45, 0.40)],
            'gold', seg=12, samples=6)
    _ell(mb, (3.00, 0.10, 7.45), (0.42, 0.42, 0.42), 'gold', su=14, sv=8)
    mb.tube([(3.00, 0.10, 7.45, 0.40), (3.15, -0.25, 8.15, 0.36), (3.08, -0.55, 8.90, 0.32)],
            'gold', seg=12, samples=6)
    _torus_along(mb, (3.10, -0.42, 8.60), (0.07, 0.30, 0.75), 0.35, 0.075, 'gold_bright')
    _ell(mb, (3.05, -0.62, 9.15), (0.40, 0.30, 0.46), 'gold', su=16, sv=9)
    cc = Vector((3.05, -0.96, 10.20))
    v, f = g_torus(0.82, 0.15, 32, 8)
    mb.add(v, f, 'gold_bright', T(*cc) @ RX(pi / 2))
    _ell(mb, tuple(cc), (0.23, 0.20, 0.23), 'gold_bright', su=14, sv=8)
    _ell(mb, (cc.x, cc.y - 0.18, cc.z), (0.14, 0.09, 0.14), 'ruby', su=10, sv=6)
    for k in range(8):
        th = 2 * pi * k / 8 + pi / 8
        # spokes in XZ plane
        dirv = Vector((cos(th), 0, sin(th)))
        pos = cc + dirv * 0.45
        m = T(*pos) @ _axis_rot(dirv)
        v, f = g_ellipsoid((0.42, 0.075, 0.075), 8, 5)
        mb.add(v, f, 'gold', m)
        # little flame tips beyond rim
        tipp = cc + dirv * 1.06
        v, f = g_ellipsoid((0.17, 0.06, 0.09), 8, 5)
        mb.add(v, f, 'gold_bright', T(*tipp) @ _axis_rot(dirv))

    # upper left arm: lotus bloom
    _ell(mb, (-1.35, 0.42, 6.95), (0.60, 0.60, 0.60), 'gold', su=16, sv=9)
    mb.tube([(-1.35, 0.42, 6.95, 0.52), (-2.42, 0.35, 6.98, 0.46), (-2.95, 0.08, 7.58, 0.40)],
            'gold', seg=12, samples=6)
    _ell(mb, (-2.95, 0.08, 7.58), (0.42, 0.42, 0.42), 'gold', su=14, sv=8)
    mb.tube([(-2.95, 0.08, 7.58, 0.40), (-3.04, -0.25, 8.25, 0.36), (-2.94, -0.52, 8.98, 0.32)],
            'gold', seg=12, samples=6)
    _torus_along(mb, (-2.99, -0.40, 8.68), (-0.07, 0.30, 0.75), 0.35, 0.075, 'gold_bright')
    _ell(mb, (-2.90, -0.60, 9.22), (0.40, 0.30, 0.46), 'gold', su=16, sv=9)
    mb.tube([(-2.90, -0.60, 9.25, 0.08), (-2.95, -0.66, 9.85, 0.07), (-2.92, -0.72, 10.35, 0.065),
             (-2.86, -0.76, 10.72, 0.07)], 'gold_dark', seg=7, samples=4)
    lc = Vector((-2.86, -0.78, 10.98))
    for k in range(8):
        th = 2 * pi * k / 8
        _ell_m(mb, T(*lc) @ RZ(th) @ T(0.22, 0, 0.04) @ RY(0.98),
               (0.10, 0.25, 0.62), 'lotus_pink' if k % 2 == 0 else 'lotus_cream', su=12, sv=7)
    for k in range(5):
        th = 2 * pi * k / 5 + 0.3
        _ell_m(mb, T(*lc) @ RZ(th) @ T(0.11, 0, 0.08) @ RY(0.52),
               (0.085, 0.19, 0.46), 'lotus_cream', su=10, sv=6)
    _ell(mb, tuple(lc + Vector((0, 0, 0.12))), (0.20, 0.20, 0.20), 'gold_bright', su=12, sv=7)

    # ------------------------------------------------------------------ marigold garland (mala)
    for s in (-1, 1):
        ctrl = [(-s * 1.45, -1.20, 7.04), (-s * 1.82, -2.08, 5.62), (-s * 1.58, -2.48, 4.00),
                (-s * 0.84, -2.80, 2.88), (0.0, -2.88, 2.62)]
        pts = catmull_points(ctrl, 8)
        for i, p in enumerate(pts):
            fm = 'marigold_orange' if i % 2 == 0 else 'marigold_yellow'
            rad = 0.155 + 0.02 * cos(i * 2.1)
            _ell(mb, (p.x, p.y, p.z), (rad, rad, rad), fm, su=8, sv=5)
            if i % 4 == 1:
                side = 1 if (i // 4) % 2 == 0 else -1
                _ell(mb, (p.x + side * 0.16, p.y + 0.02, p.z + 0.08), (0.15, 0.05, 0.07),
                     'leaf_green', rot=RZ(0.6 * side), su=8, sv=4)

    # build object
    ob = mb.build(smooth=True)
    ob.location = IDOL_POS

    # ------------------------------------------------------------------ prabhavali halo
    hb = MB('Deity_Prabhavali', coll_name, ['gold_bright'])
    from mushika_lib import g_torus
    v, f = g_torus(5.15, 0.32, 56, 10)
    hb.add(v, f, 'gold', RX(pi / 2))
    v, f = g_torus(4.62, 0.115, 48, 7)
    hb.add(v, f, 'gold_bright', RX(pi / 2))
    v, f = g_torus(5.64, 0.13, 52, 7)
    hb.add(v, f, 'gold_dark', RX(pi / 2))
    for k in range(36):
        th = 2 * pi * k / 36
        long_ray = (k % 2 == 0)
        r = 6.18 if long_ray else 6.02
        ln = 0.62 if long_ray else 0.42
        wid = 0.15 if long_ray else 0.11
        m = T(cos(th) * r, 0, sin(th) * r) @ RY(-th)
        v, f = g_ellipsoid((ln, 0.10, wid), 10, 5)
        hb.add(v, f, 'gold_bright' if long_ray else 'gold', m)
    # small gem bosses on the halo
    for k in range(12):
        th = 2 * pi * k / 12 + pi / 12
        m = T(cos(th) * 5.15, -0.30, sin(th) * 5.15)
        v, f = g_ellipsoid((0.21, 0.12, 0.21), 10, 6)
        hb.add(v, f, 'ruby' if k % 2 == 0 else 'emerald', m)
    halo = hb.build(smooth=True)
    halo.location = (IDOL_POS[0], IDOL_POS[1] + 2.65, IDOL_POS[2] + 8.85)

    return ob, halo
