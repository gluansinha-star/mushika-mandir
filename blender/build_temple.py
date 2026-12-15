"""MUSHIKA MANDIR - The Mouse Cathedral
Procedural Blender scene build: an Indo-European temple where the mouse is worshipped.

Run:
  blender -b --factory-startup --python blender/build_temple.py -- [--render] [--export]
"""
import bpy
import bmesh
import sys
import os
import math
import random
from math import sin, cos, pi, sqrt, atan2, radians, hypot
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import mushika_lib as L
from mushika_lib import (reset_scene, build_materials, coll, box_m, lathe_m, sphere_m, torus_m,
                         tube_m, extrude_poly_m, arch_band_m, pointed_surround, glass_window,
                         text_mesh, ring_flat_m, MB, T, RX, RY, RZ, SC, arch_params, arch_z,
                         catmull_points, g_ellipsoid, g_torus, g_lathe)
import mushika_mice as MICE
import mushika_idol as IDOL

# ----------------------------------------------------------------------------
# Global layout constants (units = metres, Z up, temple faces -Y)
# ----------------------------------------------------------------------------
GROUND = 0.0
WALK_Z = 0.38          # causeway + tank rim walk level
WATER_Z = 0.20
FZ = 6.03              # plinth / courtyard / interior floor level
FACADE_Y = 0.0         # main west front plane
FACADE_W = 20.0        # facade block width (x +-10)
FACADE_TOP = 36.2
ARCH_W = 4.4
ARCH_ZS = 14.0
ARCH_ZA = 22.8
ROSE_Z = 29.25
ROSE_Y = -1.50
GABLE_HW = 9.0
GABLE_APEX = 41.6

TANK_X = 24.3          # water half-width
TANK_Y0 = -74.3        # water front edge (near visitor)
TANK_Y1 = -28.8        # water back edge (near stairs)
CAUSE_HW = 4.4
CAUSE_Y0 = -75.6
CAUSE_Y1 = -27.36
STAIR_HW = 8.0
STAIR_Y0 = -27.36
STAIR_Y1 = -18.0
STAIR_STEPS = 12
STAIR_DH = (FZ - WALK_Z) / STAIR_STEPS
STAIR_TREAD = (STAIR_Y1 - STAIR_Y0) / STAIR_STEPS  # 0.78
PLINTH_X = 32.5
PLINTH_Y0 = -18.0
PLINTH_Y1 = 40.0

DOME_C = (0.0, 13.5)
SHIKHARA_X = 14.8
SHIKHARA_Y = 5.2
WING_CX = 24.4
WING_W = 11.6
WING_Y0 = 2.0
WING_Y1 = 24.0
WING_TOP = 20.2
WING_RIDGE = 26.3

RNG = random.Random(108)


def face_to(pos, target):
    """rot_z so local -Y (mouse forward) points from pos to target."""
    dx = target[0] - pos[0]
    dy = target[1] - pos[1]
    return atan2(dx, -dy)


def stair_top_at(y):
    k = int((y - STAIR_Y0) / STAIR_TREAD)
    k = max(0, min(STAIR_STEPS - 1, k))
    return WALK_Z + (k + 1) * STAIR_DH


# ----------------------------------------------------------------------------
# Extra geometry helpers
# ----------------------------------------------------------------------------
def sloped_box_yz(name, x, y1, z1, y2, z2, width_x, thickness, mat_name, coll_name):
    dy, dz = y2 - y1, z2 - z1
    length = hypot(dy, dz)
    ang = atan2(dz, dy)
    c = ((x), (y1 + y2) / 2.0, (z1 + z2) / 2.0)
    return box_m(name, c, (width_x, length, thickness), mat_name, coll_name, rot=RX(ang))


def sloped_box_xz(name, p1, p2, y, depth_y, thickness, mat_name, coll_name):
    dx, dz = p2[0] - p1[0], p2[1] - p1[1]
    length = hypot(dx, dz)
    ang = -atan2(dz, dx)
    c = ((p1[0] + p2[0]) / 2.0, y, (p1[1] + p2[1]) / 2.0)
    return box_m(name, c, (length, depth_y, thickness), mat_name, coll_name, rot=RY(ang))


def arch_spandrel_m(name, w, zs, za, z_top, y_front, y_back, mat_name, coll_name, n=24):
    c, R = arch_params(w, zs, za)
    xs = [-w + 2 * w * i / n for i in range(n + 1)]
    verts = []
    for x in xs:
        z = arch_z(x, c, zs, R)
        verts.append((x, y_front, z))
        verts.append((x, y_front, z_top))
    for x in xs:
        z = arch_z(x, c, zs, R)
        verts.append((x, y_back, z))
        verts.append((x, y_back, z_top))
    faces = []
    stride = 2 * (n + 1)
    for i in range(n):
        a = i * 2
        b = (i + 1) * 2
        # front
        faces.append((a, b, b + 1, a + 1))
        # back
        faces.append((stride + a, stride + a + 1, stride + b + 1, stride + b))
        # top
        faces.append((a + 1, b + 1, stride + b + 1, stride + a + 1))
        # bottom
        faces.append((a, stride + a, stride + b, b))
    # ends
    for e in (0, n * 2):
        faces.append((e, e + 1, stride + e + 1, stride + e))
    return L._finish(name, verts, faces, mat_name, coll_name, False, True)


def disc_y_m(name, cx, y_front, cz, r, depth, mat_name, coll_name, seg=48):
    return lathe_m(name, [(r, 0), (r, depth)], mat_name, coll_name,
                   center=(cx, y_front + depth, cz), seg=seg, smooth=False, rot=RX(pi / 2))


def flat_ring_up_m(name, cx, cy, z, r_in, r_out, thick, mat_name, coll_name, seg=64):
    prof = [(r_in, 0.0), (r_out, 0.0), (r_out, thick), (r_in, thick), (r_in, 0.0)]
    return lathe_m(name, prof, mat_name, coll_name, center=(cx, cy, z), seg=seg, smooth=False, caps=False)


def flat_disc_up_m(name, cx, cy, z, r, thick, mat_name, coll_name, seg=48):
    return lathe_m(name, [(r, 0.0), (r, thick)], mat_name, coll_name,
                   center=(cx, cy, z), seg=seg, smooth=False, caps=True)


def grid_plane_up_m(name, cx, cy, z, sx, sy, nx, ny, mat_name, coll_name):
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            verts.append((cx - sx / 2 + sx * i / nx, cy - sy / 2 + sy * j / ny, z))
    def vid(i, j):
        return j * (nx + 1) + i
    for j in range(ny):
        for i in range(nx):
            faces.append((vid(i, j), vid(i, j + 1), vid(i + 1, j + 1), vid(i + 1, j)))
    return L._finish(name, verts, faces, mat_name, coll_name, True, True)


def amalaka_m(name, center, R, h, mat_name, coll_name, flutes=24, seg=96):
    """Fluted amalaka disc (revolved, fluted silhouette)."""
    prof = [(-1.0, 0.50), (-0.72, 0.86), (-0.35, 1.0), (0.0, 1.0), (0.35, 1.0), (0.72, 0.86), (1.0, 0.50)]
    # actual profile z from -h/2..h/2 mapped by t; radius factor as above
    rings = []
    for t, fac in prof:
        z = t * h / 2.0
        rings.append((z, fac))
    verts, faces = [], []
    for (z, fac) in rings:
        for i in range(seg):
            a = 2 * pi * i / seg
            rr = R * fac * (0.86 + 0.14 * cos(flutes * a))
            verts.append((center[0] + rr * cos(a), center[1] + rr * sin(a), center[2] + z))
    # caps center rings (small)
    for r_i in range(len(rings) - 1):
        for i in range(seg):
            i2 = (i + 1) % seg
            a = r_i * seg + i
            b = r_i * seg + i2
            c = (r_i + 1) * seg + i2
            d = (r_i + 1) * seg + i
            faces.append((a, b, c, d))
    # top & bottom caps
    bot = len(verts); verts.append((center[0], center[1], center[2] - h / 2))
    top = len(verts); verts.append((center[0], center[1], center[2] + h / 2))
    for i in range(seg):
        i2 = (i + 1) % seg
        faces.append((bot, i2, i))
        faces.append((top, (len(rings) - 1) * seg + i, (len(rings) - 1) * seg + i2))
    return L._finish(name, verts, faces, mat_name, coll_name, True, True)


# ============================================================================
# 1. GROUNDS, WATER TANK, CAUSEWAY, STAIRS, PLINTH
# ============================================================================
def build_grounds():
    C = 'Grounds'
    # outer landscaped grounds / horizon base
    box_m('Earth_Base', (0, -30, -0.20), (520, 520, 0.3), 'landscape', C)
    # large paved plaza
    box_m('Plaza', (0, -20, -0.11), (112, 140, 0.22), 'plaza_stone', C)
    # plaza border inlays
    for x in (-53.2, 53.2):
        box_m('Plaza_Border_X', (x, -20, 0.006), (2.2, 138, 0.012), 'plaza_dark', C)
    for y in (-87.2, 47.2):
        box_m('Plaza_Border_Y', (0, y, 0.006), (108.6, 2.2, 0.012), 'plaza_dark', C)
    # thin inlaid lines leading to the causeway
    for x in (-29.0, 29.0):
        box_m('Plaza_Strip', (x, -20, 0.007), (0.35, 132, 0.01), 'plaza_light', C)

    # ---------- water basin ----------
    # stepped ghat ledges along left/right inside the tank
    for s in (-1, 1):
        box_m('Ghat_Ledge_L1', (s * 23.65, -51.5, 0.16), (1.4, 46.0, 0.32), 'marble_shadow', C)
        box_m('Ghat_Ledge_L2', (s * 22.55, -51.5, 0.10), (1.2, 46.0, 0.20), 'sandstone_warm', C)
        # ghat steps at the back corner, rising out of water toward the rim
        for k in range(4):
            box_m('Ghat_Step', (s * (21.7 + k * 0.55), -31.0 - k * 0.0, 0.06 + k * 0.085),
                  (0.6, 6.0 + k * 0.0, 0.12 + k * 0.17), 'marble_shadow', C)
    # rim walkway frame (top z=0.38)
    rim_z = WALK_Z / 2.0
    box_m('Tank_Rim_Left', (-25.05, -51.7, rim_z), (1.6, 48.6, WALK_Z), 'marble_cream', C)
    box_m('Tank_Rim_Right', (25.05, -51.7, rim_z), (1.6, 48.6, WALK_Z), 'marble_cream', C)
    box_m('Tank_Rim_Front', (0, -75.2, rim_z), (50.1, 1.6, WALK_Z), 'marble_cream', C)
    box_m('Tank_Rim_Back', (0, -28.1, rim_z), (50.1, 1.6, WALK_Z), 'marble_cream', C)
    # red + gold lines along rims
    for s in (-1, 1):
        box_m('Tank_Rim_Inlay', (s * 25.05, -51.7, WALK_Z + 0.012), (0.32, 48.4, 0.024), 'sandstone_red', C)
    box_m('Tank_Rim_Inlay_F', (0, -75.2, WALK_Z + 0.012), (50.0, 0.32, 0.024), 'sandstone_red', C)
    box_m('Tank_Rim_Inlay_B', (0, -28.1, WALK_Z + 0.012), (50.0, 0.32, 0.024), 'sandstone_red', C)

    # water surface (subdivided for the web ripple shader)
    grid_plane_up_m('Water', 0, (TANK_Y0 + TANK_Y1) / 2.0, WATER_Z, 2 * TANK_X, abs(TANK_Y1 - TANK_Y0), 48, 72, 'water', 'Water')

    # ---------- causeway ----------
    cw_len = CAUSE_Y1 - CAUSE_Y0
    cw_cy = (CAUSE_Y0 + CAUSE_Y1) / 2.0
    box_m('Causeway', (0, cw_cy, WALK_Z - 0.34), (2 * CAUSE_HW, cw_len, 0.68), 'causeway_stone', 'Water')
    # inlaid lines
    for x in (-1.15, 1.15):
        box_m('Causeway_Line', (x, cw_cy, WALK_Z + 0.008), (0.16, cw_len - 0.4, 0.016), 'floor_tile_red', 'Water')
    box_m('Causeway_Edge_L', (-CAUSE_HW + 0.25, cw_cy, WALK_Z + 0.008), (0.5, cw_len, 0.02), 'marble_light', 'Water')
    box_m('Causeway_Edge_R', (CAUSE_HW - 0.25, cw_cy, WALK_Z + 0.008), (0.5, cw_len, 0.02), 'marble_light', 'Water')
    # roundels on causeway
    ys = [-72.6 + i * 5.4 for i in range(8)]
    for i, y in enumerate(ys):
        flat_disc_up_m('Causeway_Roundel_Outer', 0, y, WALK_Z + 0.012, 0.95, 0.018, 'floor_tile_red', 'Water', seg=28)
        flat_disc_up_m('Causeway_Roundel_Mid', 0, y, WALK_Z + 0.02, 0.68, 0.014, 'floor_tile_teal', 'Water', seg=28)
        flat_disc_up_m('Causeway_Roundel_Gold', 0, y, WALK_Z + 0.028, 0.32, 0.012, 'floor_tile_gold', 'Water', seg=20)
    # balustrades + lamp posts
    for s in (-1, 1):
        x = s * (CAUSE_HW - 0.22)
        box_m('Causeway_Balustrade', (x, cw_cy, WALK_Z + 0.27), (0.34, cw_len - 1.2, 0.54), 'marble_cream', 'Water')
        # red top inlay
        box_m('Causeway_Balustrade_Inlay', (x, cw_cy, WALK_Z + 0.555), (0.22, cw_len - 1.4, 0.04), 'sandstone_red', 'Water')
        post_ys = [-74.0, -69.0, -63.8, -58.6, -53.4, -48.2, -43.0, -37.8, -32.6, -28.1]
        for py in post_ys:
            box_m('Causeway_Post', (s * (CAUSE_HW - 0.2), py, WALK_Z + 0.62), (0.62, 0.62, 1.24), 'marble_light', 'Water')
            box_m('Causeway_Post_Cap', (s * (CAUSE_HW - 0.2), py, WALK_Z + 1.28), (0.76, 0.76, 0.14), 'gold_dark', 'Water')
            # small brass lamp bowl + flame on every second post
            if abs(py + 63.8) < 0.1 or abs(py + 58.6) < 0.1 or abs(py + 43.0) < 0.1 or abs(py + 37.8) < 0.1 or abs(py + 74.0) < 0.1 or abs(py + 28.1) < 0.1:
                lathe_m('Causeway_Post_Lamp', [(0.14, 0.0), (0.26, 0.06), (0.28, 0.16), (0.10, 0.22)],
                        'brass', 'Lamps', center=(s * (CAUSE_HW - 0.2), py, WALK_Z + 1.36), seg=12, smooth=True)
                sphere_m('Causeway_Post_Flame', (s * (CAUSE_HW - 0.2), py, WALK_Z + 1.66), (0.085, 0.085, 0.16),
                         'flame', 'Lamps', su=8, sv=5)

    # ---------- stairs ----------
    for k in range(STAIR_STEPS):
        y0 = STAIR_Y0 + k * STAIR_TREAD
        y1 = y0 + STAIR_TREAD
        ztop = WALK_Z + (k + 1) * STAIR_DH
        box_m('Stair_Step_%02d' % k, (0, (y0 + y1) / 2.0, ztop / 2.0 - 0.02), (2 * STAIR_HW, STAIR_TREAD, ztop + 0.04),
              'marble_cream', 'Stairs')
        # red nosing strip at front of each tread
        box_m('Stair_Nosing_%02d' % k, (0, y0 + 0.12, ztop + 0.012), (2 * STAIR_HW - 0.3, 0.24, 0.024),
              'sandstone_red', 'Stairs')
        # side small red blocks on the edge
        for s in (-1, 1):
            box_m('Stair_Edge_%02d' % k, (s * (STAIR_HW - 0.15), y0 + 0.12, ztop + 0.03), (0.34, 0.4, 0.06),
                  'plaster_teal', 'Stairs')
    # sloped cheek walls / railings
    for s in (-1, 1):
        x = s * (STAIR_HW + 0.55)
        # top line from top of stairs to bottom
        z_top = FZ + 1.15
        z_bot = WALK_Z + 1.15
        sloped_box_yz('Stair_Balustrade', x, STAIR_Y0 - 0.3, z_bot, STAIR_Y1 + 0.2, z_top, 0.9, 0.62, 'marble_cream', 'Stairs')
        sloped_box_yz('Stair_Balustrade_Red', x, STAIR_Y0 - 0.3, z_bot + 0.34, STAIR_Y1 + 0.2, z_top + 0.34, 0.96, 0.12, 'sandstone_red', 'Stairs')
        sloped_box_yz('Stair_Balustrade_Gold', x, STAIR_Y0 - 0.32, z_bot + 0.44, STAIR_Y1 + 0.22, z_top + 0.44, 0.4, 0.06, 'gold_dark', 'Stairs')
        # newel posts
        box_m('Stair_Newel_Bottom', (x, STAIR_Y0 - 0.25, WALK_Z + 0.95), (1.35, 1.35, 1.9), 'marble_light', 'Stairs')
        box_m('Stair_Newel_Bottom_Cap', (x, STAIR_Y0 - 0.25, WALK_Z + 1.96), (1.55, 1.55, 0.2), 'gold_dark', 'Stairs')
        lathe_m('Stair_Newel_Lamp_Bowl', [(0.2, 0.0), (0.36, 0.1), (0.38, 0.26), (0.14, 0.36)], 'brass', 'Lamps',
                center=(x, STAIR_Y0 - 0.25, WALK_Z + 2.06), seg=14, smooth=True)
        sphere_m('Stair_Newel_Flame', (x, STAIR_Y0 - 0.25, WALK_Z + 2.5), (0.13, 0.13, 0.24), 'flame', 'Lamps', su=10, sv=6)
        box_m('Stair_Newel_Top', (x, STAIR_Y1 + 0.25, FZ + 0.85), (1.35, 1.35, 1.7), 'marble_light', 'Stairs')
        box_m('Stair_Newel_Top_Cap', (x, STAIR_Y1 + 0.25, FZ + 1.76), (1.6, 1.6, 0.2), 'gold_dark', 'Stairs')
        # finial lotus bud
        lathe_m('Stair_Newel_Finial', [(0.32, 0.0), (0.46, 0.22), (0.36, 0.5), (0.18, 0.7), (0.26, 0.86), (0.08, 1.04), (0.0, 1.28)],
                'gold_bright', 'Stairs', center=(x, STAIR_Y1 + 0.25, FZ + 1.86), seg=16, smooth=True)
        # intermediate balusters
        for j in range(1, 6):
            t = j / 6.0
            y = STAIR_Y1 - 0.2 + (STAIR_Y0 + 0.1 - (STAIR_Y1 - 0.2)) * t
            zr = (FZ + 1.15) + (WALK_Z + 1.15 - (FZ + 1.15)) * t + 0.42
            box_m('Stair_Post', (x, y, zr), (0.34, 0.34, 0.72), 'sandstone_red', 'Stairs')
            sphere_m('Stair_Post_Ball', (x, y, zr + 0.44), (0.2, 0.2, 0.22), 'gold', 'Stairs', su=12, sv=7)

    # ---------- plinth (jagati) ----------
    C = 'Plinth'
    # layered base
    box_m('Plinth_Base_0', (0, 11.0, 0.5), (2 * 34.6, 60.8, 1.0), 'sandstone_deep', C)
    box_m('Plinth_Base_1', (0, 11.0, 1.25), (2 * 33.8, 59.8, 0.5), 'sandstone_red', C)
    box_m('Plinth_Base_2', (0, 11.0, 1.75), (2 * 33.2, 59.0, 0.5), 'marble_light', C)
    # main body from z=2.0 to z=6.0, x +-32.5, y -18..40
    box_m('Plinth_Main', (0, 11.0, 4.0), (2 * PLINTH_X, 58.0, 4.0), 'marble_cream', C)
    # cornice
    box_m('Plinth_Cornice_Red', (0, 11.0, 5.89), (2 * 33.05, 59.1, 0.22), 'sandstone_red', C)
    box_m('Plinth_Cornice_Gold', (0, 11.0, 5.75), (2 * 33.1, 59.15, 0.08), 'gold_dark', C)

    # front plinth face decorative blind panels (either side of the stairs)
    for s in (-1, 1):
        for i in range(6):
            xc = s * (11.2 + i * 3.55)
            if abs(xc) > 30.4:
                continue
            box_m('Plinth_Panel_Trim', (xc, -18.04, 4.05), (2.5, 0.12, 2.9), 'sandstone_warm', C)
            box_m('Plinth_Panel_Inset', (xc, -18.11, 4.05), (2.05, 0.08, 2.45), 'plaster_teal', C)
            box_m('Plinth_Panel_Line', (xc, -18.16, 4.05), (2.95, 0.06, 0.14), 'gold_dark', C)
        # rows of small gold studs
    # side plinth blind panels
    for s in (-1, 1):
        for i in range(13):
            yc = -15.0 + i * 4.1
            box_m('Plinth_Side_Trim', (s * 32.56, yc, 4.0), (0.12, 2.7, 2.6), 'sandstone_warm', C)
            box_m('Plinth_Side_Inset', (s * 32.63, yc, 4.0), (0.08, 2.2, 2.15), 'plaster_teal', C)

    # ---------- courtyard floor overlay (tile bed) ----------
    # top at FZ = 6.03
    box_m('Courtyard_Floor', (0, -9.0, 6.015), (2 * 31.9, 17.8, 0.03), 'floor_tile_cream', 'Courtyard')
    # inside sanctum floor
    box_m('Sanctum_Floor', (0, 13.4, 6.015), (19.6, 25.2, 0.03), 'floor_tile_cream', 'Sanctum')
    # side/back walkway overlay around temple
    box_m('Plinth_Top_Sides', (0, 11.0, 5.985), (2 * 32.4, 58.4, 0.03), 'marble_cream', 'Plinth')

    # courtyard border mosaic bands
    C = 'Courtyard'
    for s in (-1, 1):
        box_m('Court_Border_Red', (s * 31.15, -9.0, FZ + 0.009), (0.85, 17.6, 0.018), 'floor_tile_red', C)
        box_m('Court_Border_Gold', (s * 30.55, -9.0, FZ + 0.011), (0.18, 17.2, 0.022), 'floor_tile_gold', C)
        box_m('Court_Border_Teal', (s * 29.9, -9.0, FZ + 0.009), (0.55, 16.8, 0.018), 'floor_tile_teal', C)
    box_m('Court_Border_Red_F', (0, -17.2, FZ + 0.009), (60.8, 0.85, 0.018), 'floor_tile_red', C)
    box_m('Court_Border_Gold_F', (0, -16.65, FZ + 0.011), (60.2, 0.18, 0.022), 'floor_tile_gold', C)
    box_m('Court_Border_Teal_F', (0, -16.05, FZ + 0.009), (60.2, 0.55, 0.018), 'floor_tile_teal', C)

    build_rangoli(-8.8)

    # water tank decorations
    build_water_garden()


def build_rangoli(cy):
    C = 'Courtyard'
    cx = 0.0
    z0 = FZ + 0.004
    # concentric rings
    flat_disc_up_m('Rangoli_Base_Red', cx, cy, z0, 5.85, 0.012, 'floor_tile_red', C, seg=72)
    flat_disc_up_m('Rangoli_Gold_Ring1', cx, cy, z0 + 0.010, 5.6, 0.010, 'floor_tile_gold', C, seg=72)
    flat_disc_up_m('Rangoli_Cream_Ring', cx, cy, z0 + 0.016, 5.42, 0.012, 'marble_light', C, seg=72)
    flat_disc_up_m('Rangoli_Teal_Ring', cx, cy, z0 + 0.024, 4.72, 0.012, 'floor_tile_teal', C, seg=72)
    flat_disc_up_m('Rangoli_Red_Inner', cx, cy, z0 + 0.032, 2.55, 0.014, 'floor_tile_red', C, seg=64)
    flat_disc_up_m('Rangoli_Gold_Ring2', cx, cy, z0 + 0.044, 2.28, 0.012, 'floor_tile_gold', C, seg=64)
    flat_disc_up_m('Rangoli_Cream_Center', cx, cy, z0 + 0.054, 1.78, 0.014, 'marble_light', C, seg=56)
    flat_disc_up_m('Rangoli_Teal_Eye', cx, cy, z0 + 0.066, 1.08, 0.012, 'floor_tile_teal', C, seg=48)
    flat_disc_up_m('Rangoli_Gold_Eye', cx, cy, z0 + 0.076, 0.55, 0.012, 'floor_tile_gold', C, seg=36)

    # 16 large lotus petals (radial ellipses lying on floor)
    for k in range(16):
        th = 2 * pi * k / 16
        rm = 3.62
        cx_p = cx + cos(th) * rm
        cy_p = cy + sin(th) * rm
        col = 'floor_tile_red' if k % 2 == 0 else 'marble_light'
        # two-tone petal: outer colored ellipse + inner smaller cream/gold
        _flat_petal('Rangoli_Petal_%02d' % k, cx_p, cy_p, z0 + 0.038, (1.08, 0.44, 0.008), col, RZ(th), C)
        if k % 2 == 0:
            cx_i = cx + cos(th) * (rm + 0.08)
            cy_i = cy + sin(th) * (rm + 0.08)
            _flat_petal('Rangoli_PetalIn_%02d' % k, cx_i, cy_i, z0 + 0.050, (0.72, 0.24, 0.008), 'floor_tile_gold', RZ(th), C)
        else:
            cx_i = cx + cos(th) * (rm + 0.08)
            cy_i = cy + sin(th) * (rm + 0.08)
            _flat_petal('Rangoli_PetalIn_%02d' % k, cx_i, cy_i, z0 + 0.050, (0.72, 0.24, 0.008), 'floor_tile_teal', RZ(th), C)
    # 8 inner petals on red disc
    for k in range(8):
        th = 2 * pi * k / 8 + pi / 8
        rm = 1.95
        _flat_petal('Rangoli_InnerPetal_%02d' % k, cx + cos(th) * rm, cy + sin(th) * rm, z0 + 0.050,
                    (0.68, 0.28, 0.008), 'floor_tile_teal' if k % 2 == 0 else 'marble_light', RZ(th), C)
    # ring of 24 dots around outer cream ring
    for k in range(24):
        th = 2 * pi * k / 24
        flat_disc_up_m('Rangoli_Dot_%02d' % k, cx + cos(th) * 5.17, cy + sin(th) * 5.17, z0 + 0.034, 0.16, 0.012,
                       'floor_tile_red' if k % 2 == 0 else 'floor_tile_gold', C, seg=14)


def _flat_petal(name, cx, cy, z, radii, mat_name, rot, coll_name):
    return sphere_m(name, (cx, cy, z), radii, mat_name, coll_name, rot=rot, su=14, sv=6)


def build_water_garden():
    C = 'Water'
    # lotus pads and blooms collected into one multi-material mesh
    mb = MB('Water_Lotus', C, ['water_lotus_pad', 'lotus_pink', 'lotus_cream', 'lotus_gold', 'leaf_green'])
    pad_spots = [(-11.5, -37.5, 0.75), (-8.2, -34.0, 0.55), (-14.8, -42.0, 0.6), (10.0, -36.0, 0.7),
                 (13.2, -44.5, 0.62), (8.0, -42.5, 0.45), (-16.0, -63.0, 0.7), (-12.0, -68.5, 0.55),
                 (12.5, -66.0, 0.75), (17.0, -70.0, 0.5), (9.0, -70.8, 0.48), (-17.5, -55.5, 0.55),
                 (18.3, -56.0, 0.6), (-6.2, -73.0, 0.42), (6.3, -30.6, 0.45), (-6.5, -30.8, 0.5),
                 (19.6, -34.0, 0.4), (-20.0, -66.0, 0.5)]
    for (x, y, r) in pad_spots:
        mb.ellipsoid((x, y, WATER_Z + 0.025), (r, r * 0.92, 0.025), 'water_lotus_pad', su=16, sv=5, rot=RZ(x * 0.37 + y * 0.11))
    # lotus flowers on a few pads
    blooms = [(-11.5, -37.2, 0.62, 'lotus_pink'), (10.0, -35.7, 0.58, 'lotus_cream'), (-16.0, -62.7, 0.55, 'lotus_pink'),
              (12.5, -65.7, 0.62, 'lotus_cream'), (-17.5, -55.2, 0.42, 'lotus_pink'), (18.3, -55.7, 0.45, 'lotus_pink'),
              (-8.2, -33.7, 0.45, 'lotus_cream')]
    for (x, y, r, base_mat) in blooms:
        zc = WATER_Z + 0.08
        for k in range(9):
            th = 2 * pi * k / 9
            m = T(x, y, zc) @ RZ(th) @ T(r * 0.35, 0, 0) @ RY(0.95)
            v, f = g_ellipsoid((r * 0.20, r * 0.42, r * 0.78), 8, 5)
            mb.add(v, f, base_mat, m)
        for k in range(6):
            th = 2 * pi * k / 6 + 0.4
            m = T(x, y, zc) @ RZ(th) @ T(r * 0.16, 0, 0.04) @ RY(0.5)
            v, f = g_ellipsoid((r * 0.15, r * 0.30, r * 0.58), 8, 5)
            mb.add(v, f, 'lotus_cream' if base_mat == 'lotus_pink' else 'lotus_pink', m)
        v, f = g_ellipsoid((r * 0.24, r * 0.24, r * 0.22), 10, 5)
        mb.add(v, f, 'lotus_gold', T(x, y, zc + 0.1))
    mb.build(smooth=True)

    # floating diyas (individual objects so the web viewer can make them bob)
    diya_pos = [(-7.4, -40.5), (7.2, -47.0), (-12.8, -51.5), (11.5, -53.0), (-8.3, -60.0), (7.7, -64.0),
                (-14.2, -35.5), (15.0, -40.0), (-7.2, -67.5), (13.5, -61.2)]
    for i, (x, y) in enumerate(diya_pos):
        db = MB('Floating_Diya_%02d' % i, 'Water', ['lamp_clay', 'brass', 'flame', 'flame_core'])
        db.lathe([(0.0, 0.0), (0.16, 0.0), (0.26, 0.07), (0.30, 0.18), (0.25, 0.2), (0.20, 0.14), (0.0, 0.1)],
                 'lamp_clay', seg=14)
        db.ellipsoid((0, 0, 0.26), (0.085, 0.085, 0.19), 'flame', su=8, sv=5)
        db.ellipsoid((0, -0.01, 0.22), (0.045, 0.045, 0.10), 'flame_core', su=8, sv=5)
        diya = db.build(smooth=True)
        diya.location = (x, y, WATER_Z - 0.02)
        diya.rotation_euler = (0, 0, RNG.uniform(0, 6.28))


# ============================================================================
# 2. FACADE, GREAT ARCH, ROSE WINDOW, GABLE, PINNACLES
# ============================================================================
def build_facade():
    C = 'Facade'
    y0, y1 = -1.2, 0.8
    # piers
    for s in (-1, 1):
        x = s * (ARCH_W + FACADE_W / 2.0) / 2.0  # center between 4.4 and 10
        w = FACADE_W / 2.0 - ARCH_W
        box_m('Facade_Pier', (s * (ARCH_W + w / 2.0), (y0 + y1) / 2.0, (6.0 + FACADE_TOP) / 2.0),
              (w, y1 - y0, FACADE_TOP - 6.0), 'marble_cream', C)
    # spandrel wall above the arch
    arch_spandrel_m('Facade_Spandrel', ARCH_W, ARCH_ZS, ARCH_ZA, FACADE_TOP, y0, y1, 'marble_cream', C, n=28)

    # Great arch carved surround (deep layered bands)
    bands = [(0.36, 0.62, 'gold'), (0.60, 0.46, 'sandstone_red'), (0.54, 0.32, 'marble_light')]
    pointed_surround(0.0, 6.0, ARCH_W, ARCH_ZS, ARCH_ZA, bands, y_front=-1.42, coll_name=C,
                     prefix='GreatArch', n=24)
    # outer gold fillet line on arch (thin band)
    c_arch, _ = arch_params(ARCH_W, ARCH_ZS, ARCH_ZA)
    arch_band_m('GreatArch_GoldFillet', 0.0, 1.0, ARCH_W + 1.50, ARCH_W + 1.64, ARCH_ZS, c_arch,
                -1.42, 0.36, 'gold_bright', C, 24)
    # outer jambs gold fillet
    for s in (-1, 1):
        box_m('GreatArch_GoldJamb', (s * (ARCH_W + 1.57), -1.24, (6.0 + ARCH_ZS) / 2.0),
              (0.14, 0.36, ARCH_ZS - 6.0), 'gold_bright', C)

    # red sandstone plinth band and gold line across the facade base
    for s in (-1, 1):
        xc = s * (5.95 + 10.0) / 2.0 + s * 0.0
        # base band on wall outside the arch (4.4..10) - use 5.6..10, leaving the gold jamb area
        box_m('Facade_Base_Red', (s * 7.95, -1.26, 6.55), (4.1, 0.14, 1.1), 'sandstone_red', C)
        box_m('Facade_Base_Gold', (s * 7.95, -1.34, 7.14), (4.1, 0.06, 0.09), 'gold_dark', C)

    # corner pilasters
    for s in (-1, 1):
        x = s * 9.45
        box_m('Facade_Pilaster_Base', (x, -1.33, 7.85), (0.86, 0.38, 1.3), 'sandstone_red', C)
        box_m('Facade_Pilaster', (x, -1.33, 21.4), (0.66, 0.32, 25.8), 'marble_light', C)
        box_m('Facade_Pilaster_Cap', (x, -1.37, 34.55), (0.88, 0.44, 0.5), 'gold_dark', C)
        box_m('Facade_Pilaster_Neck', (x, -1.37, 34.1), (0.74, 0.38, 0.2), 'sandstone_red', C)
        # chain of gold diamonds on piers
        for k in range(6):
            z = 24.6 + k * 1.35
            if z > 33.2:
                break
            box_m('Facade_Diamond', (s * 7.55, -1.25, z), (0.38, 0.06, 0.38), 'gold' if k % 2 == 0 else 'sandstone_red',
                  C, rot=RY(pi / 4))
            box_m('Facade_Diamond_Core', (s * 7.55, -1.29, z), (0.16, 0.05, 0.16), 'gold_bright' if k % 2 == 1 else 'plaster_teal',
                  C, rot=RY(pi / 4))

    # glowing lancet windows on the piers
    win_specs = [(-1, (-7.55, -1.21, 0), ('glass_teal', 'glass_sapphire')),
                 (1, (7.55, -1.21, 0), ('glass_ruby', 'glass_amber'))]
    for s, tr, (ml, mr) in win_specs:
        # pier window sits above the base zone: local plane on wall front
        glass_window(T(*tr), 'PierLancet_%s' % ('L' if s < 0 else 'R'), 0.0, 10.4, 0.62, 17.8, 21.6,
                     ml, mr, frame_bands=[(0.10, 0.20, 'gold_dark'), (0.20, 0.16, 'sandstone_red'), (0.16, 0.10, 'marble_light')],
                     coll_name=C, rosette=True, mullion=True)

    # floor threshold slab under the arch
    box_m('Sanctum_Threshold', (0, -0.2, 6.025), (2 * ARCH_W + 0.2, 2.4, 0.07), 'marble_light', 'Sanctum')
    box_m('Sanctum_Threshold_Red', (0, -1.38, 6.035), (2 * ARCH_W, 0.22, 0.08), 'sandstone_red', 'Sanctum')

    build_rose_window()
    build_inscription()

    # cornice
    box_m('Facade_Cornice', (0, -0.45, 35.86), (21.6, 3.6, 0.68), 'marble_light', C)
    box_m('Facade_Cornice_Red', (0, -1.42, 35.66), (21.8, 0.26, 0.24), 'sandstone_red', C)
    box_m('Facade_Cornice_Gold', (0, -1.56, 35.66), (21.8, 0.07, 0.10), 'gold_bright', C)
    # dentils under cornice
    for k in range(31):
        x = -10.2 + k * 0.68
        box_m('Facade_Dentil', (x, -1.46, 35.40), (0.30, 0.22, 0.22), 'marble_light', C)

    # roof slab behind facade
    box_m('Sanctum_Roof', (0, 13.4, 35.86), (20.6, 26.0, 0.68), 'marble_cream', 'Sanctum')

    build_pediment()
    # front corner pinnacles
    for s in (-1, 1):
        build_pinnacle('Pinnacle_Front_%s' % ('L' if s < 0 else 'R'), s * 9.9, -0.25, 36.2, base_w=2.0,
                       shaft_h=4.2, spire_top=50.4, coll_name=C, flag=None)


def build_rose_window():
    C = 'RoseWindow'
    cx, cz, y = 0.0, ROSE_Z, ROSE_Y
    disc_y_m('Rose_Backing_Lapis', cx, y + 0.16, cz, 2.72, 0.30, 'lapis', C, seg=64)
    disc_y_m('Rose_Glass_Base', cx, y, cz, 2.36, 0.05, 'glass_sapphire', C, seg=64)
    # 12 glass petals
    cols = ['glass_ruby', 'glass_amber', 'glass_teal', 'glass_sapphire', 'glass_violet', 'glass_amber',
            'glass_ruby', 'glass_teal', 'glass_amber', 'glass_sapphire', 'glass_violet', 'glass_teal']
    for k in range(12):
        th = 2 * pi * k / 12 + pi / 12
        # center of petal at radius 1.66, local X radial
        px, pz = cx + cos(th) * 1.66, cz + sin(th) * 1.66
        m = T(px, y - 0.055, pz) @ RY(-th)
        v, f = g_ellipsoid((0.62, 0.055, 0.48), 16, 8)
        L._finish('Rose_Petal_%02d' % k, [tuple(m @ Vector(p)) for p in v], f, cols[k], C, True, True)
        # small inner droplet petal
        px2, pz2 = cx + cos(th + pi / 12) * 1.18, cz + sin(th + pi / 12) * 1.18
        m2 = T(px2, y - 0.065, pz2) @ RY(-(th + pi / 12))
        v2, f2 = g_ellipsoid((0.24, 0.05, 0.19), 12, 6)
        L._finish('Rose_PetalIn_%02d' % k, [tuple(m2 @ Vector(p)) for p in v2], f2, cols[(k + 3) % 12], C, True, True)
    # tracery spokes between petals
    for k in range(12):
        th = 2 * pi * k / 12
        px, pz = cx + cos(th) * 1.66, cz + sin(th) * 1.66
        m = T(px, y - 0.14, pz) @ RY(-th)
        v, f = L.g_box(1.34, 0.12, 0.085)
        L._finish('Rose_Spoke_%02d' % k, [tuple(m @ Vector(p)) for p in v], f, 'gold', C, False, True)
        # outer bead
        sphere_m('Rose_Spoke_Bead_%02d' % k, (cx + cos(th) * 2.30, y - 0.15, cz + sin(th) * 2.30), (0.11, 0.08, 0.11),
                 'gold_bright', C, su=10, sv=6)
    # inner medallion gold disc
    disc_y_m('Rose_Medallion', cx, y - 0.10, cz, 0.98, 0.15, 'gold_dark', C, seg=48)
    torus_m('Rose_Medallion_Ring', 0.97, 0.075, 'gold_bright', C, center=(cx, y - 0.16, cz), rot=RX(pi / 2), major_seg=44)
    # golden mouse emblem sitting in the medallion
    xf = T(cx - 0.06, y - 0.27, cz - 0.60) @ SC(0.80, 0.80, 0.80)
    MICE.build_gold_mouse('Rose_Golden_Mouse', coll_name=C, xf=xf)
    # halo ring behind emblem
    torus_m('Rose_Mouse_Halo', 0.88, 0.045, 'gold_bright', C, center=(cx, y - 0.19, cz + 0.10), rot=RX(pi / 2),
            scale=(1.0, 1.0, 1.0), major_seg=40, minor_seg=6)
    # stone rings
    ring_flat_m('Rose_Ring_Gold', (cx, y - 0.20, cz), 2.34, 2.50, 0.24, 'gold', C, seg=64)
    ring_flat_m('Rose_Ring_Stone', (cx, y - 0.08, cz), 2.46, 2.86, 0.36, 'marble_light', C, seg=64)
    ring_flat_m('Rose_Ring_Red', (cx, y + 0.02, cz), 2.84, 3.02, 0.28, 'sandstone_red', C, seg=64)
    ring_flat_m('Rose_Ring_Outer', (cx, y + 0.08, cz), 3.00, 3.14, 0.20, 'gold_dark', C, seg=64)
    # carved studs on stone ring
    for k in range(16):
        th = 2 * pi * k / 16 + pi / 16
        sphere_m('Rose_Stud_%02d' % k, (cx + cos(th) * 2.68, y - 0.29, cz + sin(th) * 2.68), (0.115, 0.08, 0.115),
                 'sandstone_red' if k % 2 == 0 else 'gold', C, su=10, sv=6)


def build_inscription():
    C = 'Facade'
    font_path = r'C:\Windows\Fonts\palab.ttf'
    if not os.path.exists(font_path):
        font_path = r'C:\Windows\Fonts\pala.ttf'
    xf = T(0, -1.30, 33.58) @ RX(pi / 2)
    text_mesh('Inscription_Mushika_Mandir', 'MUSHIKA  MANDIR', font_path, 1.10, 0.06, 'gold_bright', C, xf,
              align='CENTER', spacing=1.16)
    # backing dark band and gold lines
    box_m('Inscription_Backing', (0, -1.24, 33.58), (16.2, 0.08, 1.52), 'plaster_indigo', C)
    for dz in (-0.84, 0.84):
        box_m('Inscription_Line', (0, -1.30, 33.58 + dz), (16.2, 0.08, 0.075), 'gold', C)
    for dx in (-8.12, 8.12):
        sphere_m('Inscription_Rosette', (dx, -1.31, 33.58), (0.21, 0.09, 0.21), 'gold', C, su=10, sv=6)


def build_pediment():
    C = 'Pediment'
    z0 = FACADE_TOP
    # triangle prism
    poly = [(-GABLE_HW, z0), (GABLE_HW, z0), (0.0, GABLE_APEX)]
    extrude_poly_m('Pediment', poly, -1.62, 0.2, 'marble_cream', C)
    # raking cornices (red + cream underlayer + gold)
    for s in (-1, 1):
        p1 = (s * (GABLE_HW + 0.25), z0 + 0.02)
        p2 = (0.0, GABLE_APEX + 0.22)
        sloped_box_xz('Pediment_Rake_Red', p1, p2, -1.26, 0.86, 0.42, 'sandstone_red', C)
        sloped_box_xz('Pediment_Rake_Cream', (p1[0] * 0.96, p1[1] - 0.30), (p2[0], p2[1] - 0.28), -1.34, 0.7, 0.22, 'marble_light', C)
        sloped_box_xz('Pediment_Rake_Gold', (p1[0] * 1.005, p1[1] + 0.0), (p2[0], p2[1] + 0.15), -1.77, 0.12, 0.10, 'gold_bright', C)
    # base horizontal cornice of gable
    box_m('Pediment_Base', (0, -0.86, z0 - 0.02), (2 * GABLE_HW + 0.6, 1.9, 0.24), 'marble_light', C)
    # tympanum medallion
    cz = z0 + 2.02
    disc_y_m('Pediment_Halo_Disc', 0, -1.66, cz, 1.98, 0.12, 'plaster_teal', C, seg=56)
    torus_m('Pediment_Halo_Ring', 1.98, 0.14, 'gold_bright', C, center=(0, -1.80, cz), rot=RX(pi / 2), major_seg=48)
    torus_m('Pediment_Halo_Inner', 1.62, 0.05, 'gold', C, center=(0, -1.79, cz), rot=RX(pi / 2), major_seg=40, minor_seg=6)
    # golden mouse emblem
    xf = T(0.0, -1.93, z0 + 0.28) @ SC(1.58, 1.58, 1.58)
    MICE.build_gold_mouse('Pediment_Golden_Mouse', coll_name=C, xf=xf, head_pitch=0.04)
    # sun rays on disc behind mouse
    for k in range(24):
        th = 2 * pi * k / 24
        if k % 2 == 0:
            r = 1.82
            m = T(cos(th) * r * 0.62, -1.77, cz + sin(th) * r * 0.62) @ RY(-th)
            v, f = g_ellipsoid((0.24, 0.03, 0.055), 8, 4)
            L._finish('Pediment_Ray_%02d' % k, [tuple(m @ Vector(p)) for p in v], f, 'gold', C, True, True)
    # gable apex finial (gold lotus kalasha)
    lathe_m('Pediment_Finial', [(0.34, 42.02), (0.42, 42.20), (0.28, 42.45), (0.16, 42.66), (0.26, 42.86),
                               (0.20, 43.15), (0.10, 43.5), (0.04, 43.95), (0.0, 44.35)],
            'gold_bright', C, center=(0, -1.72, 0), seg=18, smooth=True)
    # side acroteria gold balls
    for s in (-1, 1):
        sphere_m('Pediment_Acroterion', (s * (GABLE_HW + 0.15), -1.5, z0 + 0.38), (0.26, 0.26, 0.3), 'gold', C, su=14, sv=8)
        lathe_m('Pediment_Acroterion_Spike', [(0.12, 0.0), (0.05, 0.35), (0.0, 0.8)], 'gold_bright', C,
                center=(s * (GABLE_HW + 0.15), -1.5, z0 + 0.64), seg=12, smooth=True)


def build_pinnacle(name, x, y, base_z, base_w=2.0, shaft_h=4.2, spire_top=50.4, coll_name='Facade', flag=None):
    C = coll_name
    # plinth
    box_m(name + '_Base', (x, y, base_z + 0.9), (base_w, base_w, 1.8), 'marble_cream', C)
    box_m(name + '_BaseBand', (x, y, base_z + 0.25), (base_w + 0.16, base_w + 0.16, 0.36), 'sandstone_red', C)
    box_m(name + '_BaseCap', (x, y, base_z + 1.86), (base_w + 0.24, base_w + 0.24, 0.22), 'marble_light', C)
    # octagonal shaft
    z_s0 = base_z + 1.95
    z_s1 = z_s0 + shaft_h
    lathe_m(name + '_Shaft', [(0.72, z_s0), (0.72, z_s0 + 0.4), (0.62, z_s0 + 0.7), (0.60, z_s1 - 0.5), (0.75, z_s1 - 0.25), (0.82, z_s1)],
            'marble_light', C, center=(x, y, 0), seg=8, smooth=False)
    lathe_m(name + '_ShaftBand1', [(0.68, z_s0 + 1.05), (0.68, z_s0 + 1.38)], 'sandstone_red', C, center=(x, y, 0), seg=8, smooth=False)
    lathe_m(name + '_ShaftBand2', [(0.64, z_s1 - 1.25), (0.64, z_s1 - 0.92)], 'sandstone_red', C, center=(x, y, 0), seg=8, smooth=False)
    # stack of mini gables at spire base
    box_m(name + '_Cap', (x, y, z_s1 + 0.16), (1.55, 1.55, 0.32), 'gold_dark', C)
    box_m(name + '_Cap2', (x, y, z_s1 + 0.42), (1.3, 1.3, 0.22), 'marble_light', C)
    # main octagonal spire
    z_sp0 = z_s1 + 0.52
    h_sp = spire_top - z_sp0
    prof = [(0.92, z_sp0), (0.80, z_sp0 + 0.15 * h_sp), (0.56, z_sp0 + 0.45 * h_sp),
            (0.34, z_sp0 + 0.72 * h_sp), (0.14, z_sp0 + 0.92 * h_sp), (0.0, z_sp0 + h_sp)]
    lathe_m(name + '_Spire', prof, 'marble_light', C, center=(x, y, 0), seg=8, smooth=False)
    # crockets (little gold buds on the four cardinal edges)
    for k in range(4):
        a = k * pi / 2 + pi / 4
        for j in range(3):
            t = 0.18 + j * 0.22
            rr = 0.78 * (1 - t * 0.82)
            sphere_m(name + '_Crocket', (x + cos(a) * rr, y + sin(a) * rr, z_sp0 + t * h_sp), (0.13, 0.13, 0.15),
                     'gold', C, su=8, sv=5)
    # top ball + spike
    sphere_m(name + '_FinialBall', (x, y, spire_top + 0.18), (0.24, 0.24, 0.26), 'gold_bright', C, su=14, sv=8)
    lathe_m(name + '_FinialSpike', [(0.12, 0.0), (0.20, 0.22), (0.10, 0.46), (0.04, 0.8), (0.0, 1.1)], 'gold_bright', C,
            center=(x, y, spire_top + 0.36), seg=12, smooth=True)
    # small base statues: gold mice on 4 corner bases
    for k in range(4):
        a = k * pi / 2 + pi / 2
        px, py = x + cos(a) * (base_w * 0.38), y + sin(a) * (base_w * 0.38)
        lathe_m(name + '_CornerPlinth', [(0.26, 0.0), (0.30, 0.12), (0.24, 0.32), (0.0, 0.42)], 'gold_dark', C,
                center=(px, py, base_z + 2.02), seg=12, smooth=True)
        MICE.build_gold_mouse(name + '_GoldMouse', location=(px, py, base_z + 2.42), rot_z=atan2(-px, py - 12.0) if False else (pi / 2 if k == 0 else -pi / 2 if k == 2 else (pi if k == 1 else 0.0)),
                              scale=0.34, coll_name=C)


# ============================================================================
# 3. DOME, DRUM, LANTERN
# ============================================================================
def build_dome():
    C = 'Dome'
    cx, cy = DOME_C
    # base ring + drum
    lathe_m('Drum_BaseRing', [(9.95, 35.9), (10.15, 36.1), (10.15, 36.45), (9.75, 36.65), (9.2, 36.65)],
            'marble_light', C, center=(cx, cy, 0), seg=56, smooth=False)
    lathe_m('Drum_Core', [(9.2, 36.55), (9.2, 44.98)], 'marble_cream', C, center=(cx, cy, 0), seg=56, smooth=True)
    torus_m('Drum_BaseGold', 9.24, 0.13, 'gold', C, center=(cx, cy, 36.88), major_seg=56, minor_seg=7)
    lathe_m('Drum_TopCornice_Red', [(9.2, 44.25), (9.55, 44.42), (9.62, 44.72), (9.45, 44.95), (9.25, 45.02)],
            'sandstone_red', C, center=(cx, cy, 0), seg=56, smooth=False)
    torus_m('Drum_TopGold', 9.58, 0.12, 'gold', C, center=(cx, cy, 44.90), major_seg=56, minor_seg=7)
    lathe_m('Drum_UpperBand', [(9.36, 43.9), (9.42, 44.05), (9.42, 44.25), (9.2, 44.25)], 'gold_dark', C,
            center=(cx, cy, 0), seg=56, smooth=False)

    # 16 engaged columns and 16 lancet windows
    n = 16
    for k in range(n):
        th = 2 * pi * k / n
        # columns at theta
        px, py = cx + 9.38 * sin(th), cy - 9.38 * cos(th)
        lathe_m('Drum_Column_%02d' % k, [(0.42, 36.65), (0.42, 36.95), (0.29, 37.12), (0.26, 43.7), (0.33, 43.85),
                                       (0.44, 44.02), (0.44, 44.32)],
                'marble_light', C, center=(px, py, 0), seg=10, smooth=False)
        # capital gold band
        lathe_m('Drum_ColumnGold_%02d' % k, [(0.30, 43.45), (0.34, 43.55), (0.34, 43.72)], 'gold', C, center=(px, py, 0), seg=10, smooth=False)
        # window centered in bay
        tw = th + pi / n
        wx, wy = cx + 9.24 * sin(tw), cy - 9.24 * cos(tw)
        xf = T(wx, wy, 0) @ RZ(tw)
        mats = [('glass_amber', 'glass_gold'), ('glass_amber', 'glass_ruby'), ('glass_gold', 'glass_amber'),
                ('glass_amber', 'glass_violet')][k % 4]
        glass_window(xf, 'DrumWin_%02d' % k, 0.0, 39.05, 0.72, 42.25, 43.85, mats[0], mats[1],
                     frame_bands=[(0.13, 0.14, 'gold_dark'), (0.17, 0.10, 'sandstone_red')],
                     coll_name=C, rosette=False, mullion=True)

    # main dome shell
    dome_prof = [(9.25, 45.02), (9.52, 45.85), (9.66, 47.05), (9.58, 48.35), (9.25, 49.65),
                 (8.65, 50.95), (7.75, 52.15), (6.60, 53.25), (5.20, 54.15), (3.80, 54.88),
                 (2.80, 55.38), (2.35, 55.68)]
    lathe_m('Dome_Shell', dome_prof, 'copper_verdigris', C, center=(cx, cy, 0), seg=56, smooth=True, caps=False)
    # gold ribs
    rib_prof = [(9.33, 45.05), (9.60, 45.86), (9.75, 47.06), (9.67, 48.38), (9.33, 49.70),
                (8.73, 51.00), (7.82, 52.22), (6.66, 53.32), (5.25, 54.23), (3.84, 54.96),
                (2.84, 55.46), (2.42, 55.8)]
    for k in range(16):
        th = 2 * pi * k / 16
        pts = [(cx + r * cos(th), cy + r * sin(th), z, 0.115) for (r, z) in rib_prof]
        tube_m('Dome_Rib_%02d' % k, pts, 'gold', C, seg=6, samples=2)
    # horizontal gold bands on dome
    torus_m('Dome_Band_Base', 9.66, 0.14, 'gold', C, center=(cx, cy, 45.15), major_seg=56, minor_seg=7)
    # small gold bosses at rib intersections
    for k in range(16):
        th = 2 * pi * k / 16 + pi / 16
        for (r, z) in ((9.42, 48.35), (7.9, 51.4), (5.3, 54.15)):
            sphere_m('Dome_Boss', (cx + r * cos(th), cy + r * sin(th), z), (0.18, 0.18, 0.18), 'gold_bright', C, su=8, sv=5)

    # lantern base ring
    lathe_m('Lantern_Base', [(2.45, 55.45), (2.75, 55.62), (2.75, 55.95), (2.45, 56.12), (2.1, 56.12)], 'marble_light', C,
            center=(cx, cy, 0), seg=36, smooth=False)
    torus_m('Lantern_BaseGold', 2.76, 0.09, 'gold', C, center=(cx, cy, 55.98), major_seg=36, minor_seg=6)
    # glowing glass core
    lathe_m('Lantern_Glass', [(1.72, 56.10), (1.72, 58.78)], 'glass_amber', C, center=(cx, cy, 0), seg=24, smooth=True)
    # 8 columns
    for k in range(8):
        th = 2 * pi * k / 8 + pi / 8
        px, py = cx + 2.04 * cos(th), cy + 2.04 * sin(th)
        lathe_m('Lantern_Col_%d' % k, [(0.27, 56.1), (0.27, 56.3), (0.19, 56.42), (0.17, 58.5), (0.23, 58.62), (0.27, 58.76)],
                'marble_light', C, center=(px, py, 0), seg=8, smooth=False)
    # entablature
    lathe_m('Lantern_Top', [(2.25, 58.76), (2.62, 58.92), (2.62, 59.28), (2.42, 59.45), (2.18, 59.45)], 'sandstone_red', C,
            center=(cx, cy, 0), seg=36, smooth=False)
    torus_m('Lantern_TopGold', 2.64, 0.085, 'gold', C, center=(cx, cy, 59.12), major_seg=36, minor_seg=6)
    # golden cupola
    cup = [(2.40, 59.42), (2.55, 59.70), (2.48, 60.22), (2.08, 60.82), (1.42, 61.40), (0.86, 61.84),
           (0.58, 62.10), (0.44, 62.42)]
    lathe_m('Lantern_Cupola', cup, 'gold', C, center=(cx, cy, 0), seg=32, smooth=True, caps=False)
    for k in range(8):
        th = 2 * pi * k / 8
        pts = [(cx + (r + 0.02) * cos(th), cy + (r + 0.02) * sin(th), z, 0.045) for (r, z) in cup]
        tube_m('Lantern_CupolaRib_%d' % k, pts, 'gold_bright', C, seg=5, samples=2)
    # kalasha finial
    kal = [(0.48, 62.42), (0.66, 62.68), (0.60, 63.08), (0.36, 63.36), (0.42, 63.62), (0.26, 63.96),
           (0.14, 64.50), (0.065, 65.30), (0.03, 66.0), (0.0, 66.55)]
    lathe_m('Main_Kalasha', kal, 'gold_bright', C, center=(cx, cy, 0), seg=24, smooth=True)
    sphere_m('Main_Kalasha_Bulb', (cx, cy, 62.70), (0.80, 0.80, 0.50), 'gold', C, su=18, sv=8)
    torus_m('Main_Kalasha_Ring', 0.42, 0.07, 'gold', C, center=(cx, cy, 63.62), major_seg=24, minor_seg=6)

    # rear corner pinnacles / small chhatris
    for s in (-1, 1):
        build_pinnacle('Pinnacle_Back_%s' % ('L' if s < 0 else 'R'), s * 9.9, 25.75, 36.2, base_w=1.8,
                       shaft_h=3.4, spire_top=47.8, coll_name=C)


# ============================================================================
# 4. SHIKHARA TOWERS (Indo-European fusion towers)
# ============================================================================
def make_flag(name, pole_x, pole_y, z_top, width, height, mat_name, coll_name,
              direction=1, phase=0.0):
    nu, nv = 10, 3
    verts, faces = [], []
    for i in range(nu + 1):
        u = i / nu
        half_h = 0.5 * height * (1 - 0.94 * u)
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            x = direction * width * u
            y = 0.34 * u * sin(u * 5.5 + phase)
            z = v * half_h - 0.28 * u
            verts.append((x, y, z))
    def vid(i, j):
        return i * (nv + 1) + j
    for i in range(nu):
        for j in range(nv):
            faces.append((vid(i, j), vid(i + 1, j), vid(i + 1, j + 1), vid(i, j + 1)))
    ob = L._finish(name, verts, faces, mat_name, coll_name, True, False)
    ob.location = (pole_x, pole_y, z_top - height * 0.5)
    return ob


def build_shikhara(side):
    C = 'Shikharas'
    tag = 'R' if side > 0 else 'L'
    cx, cy = side * SHIKHARA_X, SHIKHARA_Y
    # stepped base
    box_m(f'Shikhara_{tag}_BasePlinth', (cx, cy, 6.38), (6.95, 6.95, 0.7), 'sandstone_deep', C)
    box_m(f'Shikhara_{tag}_BaseBlock', (cx, cy, 10.7), (6.4, 6.4, 7.9), 'sandstone_red', C)
    box_m(f'Shikhara_{tag}_BaseBand', (cx, cy, 9.0), (6.56, 6.56, 0.34), 'gold_dark', C)
    box_m(f'Shikhara_{tag}_BaseBandCream', (cx, cy, 7.0), (6.56, 6.56, 0.28), 'marble_light', C)
    # corner pilasters
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = cx + sx * 2.92, cy + sy * 2.92
            box_m(f'Shikhara_{tag}_CornerPilaster', (px, py, 10.75), (0.82, 0.82, 7.45), 'marble_light', C)
            box_m(f'Shikhara_{tag}_CornerBase', (px, py, 7.28), (1.05, 1.05, 1.08), 'sandstone_deep', C)
            box_m(f'Shikhara_{tag}_CornerGold', (px, py, 11.8), (0.9, 0.9, 0.22), 'gold', C)
            box_m(f'Shikhara_{tag}_CornerCap', (px, py, 14.35), (1.05, 1.05, 0.38), 'marble_light', C)
    # mid-height niche box corbel lines
    box_m(f'Shikhara_{tag}_CorniceRed', (cx, cy, 14.68), (6.95, 6.95, 0.24), 'sandstone_deep', C)
    box_m(f'Shikhara_{tag}_CorniceCream', (cx, cy, 15.0), (7.25, 7.25, 0.44), 'marble_light', C)
    box_m(f'Shikhara_{tag}_CorniceGold', (cx, cy, 15.25), (7.33, 7.33, 0.1), 'gold', C)

    # ----- front niche with golden mouse
    fy = cy - 3.2
    box_m(f'Shikhara_{tag}_NicheLedge', (cx, fy - 0.34, 8.56), (2.55, 0.9, 0.32), 'marble_light', C)
    glass_window(T(0, fy, 0), f'Shik_NicheFront_{tag}', cx, 8.85, 0.90, 11.85, 13.55,
                 'glass_sapphire', 'glass_teal',
                 frame_bands=[(0.15, 0.24, 'gold'), (0.24, 0.18, 'marble_light')], coll_name=C,
                 rosette=False, mullion=False)
    MICE.build_gold_mouse(f'Shikhara_{tag}_FrontMouse', location=(cx, fy - 0.48, 8.73), scale=0.80, coll_name=C, head_pitch=0.12)
    # two small brass lamps on ledge
    for sx in (-1, 1):
        lathe_m(f'Shik_NicheLamp_{tag}', [(0.07, 0.0), (0.07, 0.34), (0.2, 0.4), (0.22, 0.5)], 'brass', 'Lamps',
                center=(cx + sx * 0.98, fy - 0.42, 8.72), seg=10, smooth=True)
        sphere_m(f'Shik_NicheFlame_{tag}', (cx + sx * 0.98, fy - 0.42, 9.32), (0.085, 0.085, 0.16), 'flame', 'Lamps', su=8, sv=5)

    # ----- outer side niche with golden mouse
    ox = cx + side * 3.2
    box_m(f'Shikhara_{tag}_SideLedge', (ox + side * 0.34, cy, 8.56), (0.9, 2.55, 0.32), 'marble_light', C)
    xf_side = T(ox, cy, 0) @ RZ(side * pi / 2)
    glass_window(xf_side, f'Shik_NicheSide_{tag}', 0.0, 8.85, 0.90, 11.85, 13.55,
                 'glass_amber', 'glass_ruby',
                 frame_bands=[(0.15, 0.24, 'gold'), (0.24, 0.18, 'marble_light')], coll_name=C,
                 rosette=False, mullion=False)
    MICE.build_gold_mouse(f'Shikhara_{tag}_SideMouse', location=(ox + side * 0.48, cy, 8.73), rot_z=side * pi / 2,
                          scale=0.80, coll_name=C, head_pitch=0.12)
    for sy in (-1, 1):
        lathe_m(f'Shik_SideLamp_{tag}', [(0.07, 0.0), (0.07, 0.34), (0.2, 0.4), (0.22, 0.5)], 'brass', 'Lamps',
                center=(ox + side * 0.42, cy + sy * 0.98, 8.72), seg=10, smooth=True)
        sphere_m(f'Shik_SideFlame_{tag}', (ox + side * 0.42, cy + sy * 0.98, 9.32), (0.085, 0.085, 0.16), 'flame', 'Lamps', su=8, sv=5)

    # ----- curvilinear tower tiers
    z_t0, z_t1 = 15.30, 42.30
    n_t = 11
    h = (z_t1 - z_t0) / n_t
    for j in range(n_t):
        t = (j + 0.5) / n_t
        hw = 3.02 * (1.0 - 0.80 * (t ** 1.8))
        zc = z_t0 + (j + 0.5) * h
        z_bottom = zc - h / 2.0
        # core
        box_m(f'Shikhara_{tag}_Tier{j:02d}', (cx, cy, zc), (2 * hw, 2 * hw, h * 1.04), 'sandstone_red', C)
        # horizontal lip (bhumi amalaka-like band)
        box_m(f'Shikhara_{tag}_Lip{j:02d}', (cx, cy, z_bottom + 0.12), (2 * hw + 0.34, 2 * hw + 0.34, 0.24), 'marble_light', C)
        box_m(f'Shikhara_{tag}_LipGold{j:02d}', (cx, cy, z_bottom + 0.26), (2 * hw + 0.38, 2 * hw + 0.38, 0.06),
              'gold_dark', C)
        # corner vertical bands
        cw = 0.40 + 0.24 * (hw / 3.02)
        for sx in (-1, 1):
            for sy in (-1, 1):
                box_m(f'Shikhara_{tag}_RibCorner', (cx + sx * (hw - cw / 2 + 0.06), cy + sy * (hw - cw / 2 + 0.06), zc),
                      (cw, cw, h * 1.03), 'marble_light', C)
        # central offsets on 4 faces
        bw = hw * 0.62
        for sy in (-1, 1):
            box_m(f'Shikhara_{tag}_RibFB', (cx, cy + sy * (hw + 0.06), zc), (bw, 0.22, h * 1.03), 'marble_light', C)
        for sx in (-1, 1):
            box_m(f'Shikhara_{tag}_RibLR', (cx + sx * (hw + 0.06), cy, zc), (0.22, bw, h * 1.03), 'marble_light', C)

    # top cap, griva, amalaka, kalasha
    box_m(f'Shikhara_{tag}_TopCap1', (cx, cy, z_t1 + 0.13), (2.15, 2.15, 0.30), 'marble_light', C)
    box_m(f'Shikhara_{tag}_TopCap2', (cx, cy, z_t1 + 0.34), (1.55, 1.55, 0.16), 'gold_dark', C)
    lathe_m(f'Shikhara_{tag}_Griva', [(0.78, z_t1 + 0.2), (0.78, z_t1 + 0.42), (0.68, z_t1 + 0.55), (0.68, z_t1 + 0.98),
                                     (0.92, z_t1 + 1.10), (0.92, z_t1 + 1.32)],
            'marble_shadow', C, center=(cx, cy, 0), seg=20, smooth=False)
    amalaka_m(f'Shikhara_{tag}_Amalaka', (cx, cy, 44.20), 1.74, 0.96, 'marble_light', C, flutes=24, seg=96)
    lathe_m(f'Shikhara_{tag}_AmalakaCap', [(0.72, 44.66), (0.72, 44.78), (0.52, 44.86)], 'gold', C,
            center=(cx, cy, 0), seg=20, smooth=True)
    kal = [(0.50, 44.74), (0.72, 45.04), (0.77, 45.44), (0.57, 45.84), (0.35, 46.06), (0.43, 46.30),
           (0.27, 46.60), (0.155, 47.12), (0.085, 48.05), (0.035, 49.20), (0.0, 50.0)]
    lathe_m(f'Shikhara_{tag}_Kalasha', kal, 'gold_bright', C, center=(cx, cy, 0), seg=24, smooth=True)
    sphere_m(f'Shikhara_{tag}_KalashaBulb', (cx, cy, 45.06), (0.86, 0.86, 0.52), 'gold', C, su=18, sv=8)
    torus_m(f'Shikhara_{tag}_KalashaRing', 0.43, 0.08, 'gold', C, center=(cx, cy, 46.30), major_seg=24, minor_seg=6)

    # flag pole + pennant
    lathe_m(f'Shikhara_{tag}_FlagPole', [(0.055, 49.9), (0.055, 53.7)], 'gold_dark', C, center=(cx, cy, 0), seg=8, smooth=False)
    sphere_m(f'Shikhara_{tag}_FlagPoleBall', (cx, cy, 53.74), (0.15, 0.15, 0.15), 'gold_bright', C, su=10, sv=6)
    make_flag(f'Flag_Shikhara_{tag}', cx, cy, 53.45, 2.5, 1.55,
              'saffron_cloth' if side > 0 else 'cloth_teal', C, direction=1.0, phase=0.3 if side > 0 else 1.2)


# ============================================================================
# 5. WINGS (chapel-like mandapa halls with copper roofs and chhatris)
# ============================================================================
_CHHATRI_CACHE = {}


def _chhatri_meshes(size, pillar_h, dome_mat, dome_r):
    key = (round(size, 2), round(pillar_h, 2), dome_mat, round(dome_r, 2))
    if key in _CHHATRI_CACHE:
        return _CHHATRI_CACHE[key]
    body = MB('Chhatri_Body', 'Wings', ['marble_light', 'sandstone_red', 'gold'])
    body.box((0, 0, 0.11), (size + 0.42, size + 0.42, 0.22), 'sandstone_red')
    body.box((0, 0, 0.32), (size + 0.20, size + 0.20, 0.22), 'marble_light')
    z_p0 = 0.42
    px = size * 0.37
    for sx in (-1, 1):
        for sy in (-1, 1):
            m = T(sx * px, sy * px, 0)
            body.lathe([(0.21, z_p0), (0.21, z_p0 + 0.2), (0.15, z_p0 + 0.32), (0.13, z_p0 + pillar_h - 0.3),
                        (0.20, z_p0 + pillar_h - 0.16), (0.22, z_p0 + pillar_h)], 'marble_light', center=(sx * px, sy * px, 0), seg=8)
            body.box((sx * px, sy * px, z_p0 + 0.38), (0.4, 0.4, 0.09), 'gold')
            body.box((sx * px, sy * px, z_p0 + pillar_h - 0.05), (0.45, 0.45, 0.1), 'gold')
            # little bracket
            body.box((sx * px, sy * px, z_p0 + pillar_h + 0.02), (0.52, 0.52, 0.16), 'sandstone_red')
    z_e = z_p0 + pillar_h
    body.box((0, 0, z_e + 0.2), (size + 0.26, size + 0.26, 0.24), 'marble_light')
    body.box((0, 0, z_e + 0.38), (size + 0.46, size + 0.46, 0.16), 'sandstone_red')
    body.box((0, 0, z_e + 0.47), (size + 0.5, size + 0.5, 0.05), 'gold')
    # small toran fringe along front (thin hanging arcs simplified as gold beads)
    for k in range(7):
        x = -size * 0.36 + k * (size * 0.72 / 6.0)
        body.ellipsoid((x, -(size * 0.5 + 0.12), z_e - 0.12), (0.10, 0.10, 0.14), 'gold', su=8, sv=5)
    body_ob = body.build(smooth=False)
    bdat = body_ob.data
    bpy.data.objects.remove(body_ob, do_unlink=True)

    dome = MB('Chhatri_Dome', 'Wings', [dome_mat, 'gold', 'gold_bright'])
    z_d = z_e + 0.49
    fin_mat = 'gold_bright' if dome_mat == 'gold_bright' else 'gold_bright'
    dome.lathe([(dome_r * 0.80, z_d), (dome_r, z_d + 0.12), (dome_r * 1.06, z_d + 0.38), (dome_r * 0.96, z_d + 0.70),
                (dome_r * 0.72, z_d + 0.98), (dome_r * 0.45, z_d + 1.20), (dome_r * 0.27, z_d + 1.36),
                (dome_r * 0.20, z_d + 1.47)], dome_mat, seg=24)
    for k in range(8):
        th = 2 * pi * k / 8
        pts = [(cos(th) * (r + 0.015), sin(th) * (r + 0.015), z, 0.05)
               for (r, z) in [(dome_r * 0.82, z_d + 0.02), (dome_r * 1.02, z_d + 0.13), (dome_r * 1.08, z_d + 0.38),
                              (dome_r * 0.98, z_d + 0.71), (dome_r * 0.72, z_d + 1.0), (dome_r * 0.36, z_d + 1.3)]]
        dome.tube(pts, 'gold' if dome_mat == 'gold_bright' else 'gold_bright', seg=5, samples=2)
    z_f = z_d + 1.47
    kf = [(0.20, z_f - 0.02), (0.28, z_f + 0.12), (0.22, z_f + 0.32), (0.11, z_f + 0.48), (0.15, z_f + 0.60),
          (0.07, z_f + 0.82), (0.025, z_f + 1.25), (0.0, z_f + 1.62)]
    dome.lathe(kf, fin_mat, seg=16)
    dome_ob = dome.build(smooth=True)
    ddat = dome_ob.data
    bpy.data.objects.remove(dome_ob, do_unlink=True)
    _CHHATRI_CACHE[key] = (bdat, ddat, None, None, z_d + 1.47 + 1.62)
    return _CHHATRI_CACHE[key]


def place_chhatri(name, cx, cy, base_z, size=2.9, pillar_h=2.2, dome_mat='gold_bright', coll_name='Wings', dome_r=None):
    if dome_r is None:
        dome_r = size * 0.45
    bdat, ddat, _, _, top_local = _chhatri_meshes(size, pillar_h, dome_mat, dome_r)
    bo = bpy.data.objects.new(name + '_Body', bdat)
    do = bpy.data.objects.new(name + '_Dome', ddat)
    coll(coll_name).objects.link(bo)
    coll(coll_name).objects.link(do)
    bo.location = (cx, cy, base_z)
    do.location = (cx, cy, base_z)
    return top_local


def small_rose_window(name, cx, y_front, cz, r, coll_name):
    C = coll_name
    disc_y_m(name + '_Lapis', cx, y_front, cz, r * 0.96, 0.14, 'lapis', C, seg=36)
    ring_flat_m(name + '_RingStone', (cx, y_front - 0.04, cz), r * 0.94, r * 1.12, 0.22, 'marble_light', C, seg=40)
    ring_flat_m(name + '_RingRed', (cx, y_front + 0.02, cz), r * 1.10, r * 1.26, 0.18, 'sandstone_red', C, seg=40)
    ring_flat_m(name + '_RingGold', (cx, y_front - 0.10, cz), r * 0.88, r * 0.98, 0.14, 'gold', C, seg=36)
    cols = ['glass_ruby', 'glass_amber', 'glass_teal', 'glass_sapphire', 'glass_violet', 'glass_amber', 'glass_teal', 'glass_ruby']
    for k in range(8):
        th = 2 * pi * k / 8 + pi / 8
        px, pz = cx + cos(th) * r * 0.62, cz + sin(th) * r * 0.62
        m = T(px, y_front - 0.075, pz) @ RY(-th)
        v, f = g_ellipsoid((r * 0.36, 0.045, r * 0.24), 12, 6)
        L._finish(name + '_Petal_%d' % k, [tuple(m @ Vector(p)) for p in v], f, cols[k], C, True, True)
        # spoke
        m2 = T(cx + cos(th + pi / 8) * r * 0.55, y_front - 0.11, cz + sin(th + pi / 8) * r * 0.55) @ RY(-(th + pi / 8))
        v, f = L.g_box(r * 0.86, 0.07, 0.065)
        L._finish(name + '_Spoke_%d' % k, [tuple(m2 @ Vector(p)) for p in v], f, 'gold', C, False, True)
    sphere_m(name + '_Hub', (cx, y_front - 0.12, cz), (r * 0.28, 0.10, r * 0.28), 'gold_bright', C, su=14, sv=8)
    sphere_m(name + '_HubGem', (cx, y_front - 0.20, cz), (r * 0.13, 0.06, r * 0.13), 'ruby', C, su=10, sv=6)


def build_wing(side):
    C = 'Wings'
    tag = 'R' if side > 0 else 'L'
    cx = side * WING_CX
    hw = WING_W / 2.0
    cy0, cy1 = WING_Y0, WING_Y1
    cyd = (cy0 + cy1) / 2.0
    depth = cy1 - cy0
    wall_h = WING_TOP - 6.0
    # main wall block
    box_m(f'Wing_{tag}_Wall', (cx, cyd, 6.0 + wall_h / 2.0), (WING_W, depth, wall_h), 'marble_cream', C)
    # base band + gold line around visible faces
    box_m(f'Wing_{tag}_BaseFront', (cx, cy0 - 0.07, 6.55), (WING_W + 0.12, 0.14, 1.1), 'sandstone_red', C)
    box_m(f'Wing_{tag}_BaseFrontGold', (cx, cy0 - 0.15, 7.13), (WING_W + 0.12, 0.05, 0.08), 'gold_dark', C)
    # outer side base band
    ox = cx + side * (hw + 0.07)
    box_m(f'Wing_{tag}_BaseSide', (ox, cyd, 6.55), (0.14, depth + 0.1, 1.1), 'sandstone_red', C)
    box_m(f'Wing_{tag}_BaseSideGold', (cx + side * (hw + 0.15), cyd, 7.13), (0.05, depth + 0.1, 0.08), 'gold_dark', C)
    # top frieze bands
    for off, th, mat_n in ((0.07, 0.46, 'sandstone_red'), (0.15, 0.10, 'gold_bright'), (0.07, 0.22, 'marble_light')):
        pass
    box_m(f'Wing_{tag}_FriezeFront', (cx, cy0 - 0.08, WING_TOP - 0.35), (WING_W + 0.14, 0.16, 0.5), 'sandstone_red', C)
    box_m(f'Wing_{tag}_FriezeFrontGold', (cx, cy0 - 0.17, WING_TOP - 0.35), (WING_W + 0.14, 0.06, 0.09), 'gold_bright', C)
    box_m(f'Wing_{tag}_FriezeSide', (ox, cyd, WING_TOP - 0.35), (0.16, depth + 0.1, 0.5), 'sandstone_red', C)
    box_m(f'Wing_{tag}_FriezeSideGold', (cx + side * (hw + 0.17), cyd, WING_TOP - 0.35), (0.06, depth + 0.1, 0.09), 'gold_bright', C)

    # ----- front lancets & pilasters
    frame_bands = [(0.12, 0.22, 'gold_dark'), (0.24, 0.16, 'sandstone_red'), (0.20, 0.10, 'marble_light')]
    front_dx = (-3.55, 0.0, 3.55)
    front_cols = [('glass_teal', 'glass_sapphire'), ('glass_amber', 'glass_ruby'), ('glass_ruby', 'glass_amber')]
    if side < 0:
        front_cols = [('glass_sapphire', 'glass_teal'), ('glass_ruby', 'glass_amber'), ('glass_amber', 'glass_ruby')]
    for i, dx in enumerate(front_dx):
        glass_window(T(0, cy0, 0), f'Wing_{tag}_FrontWin_{i}', cx + dx, 9.55, 0.92, 15.65, 19.05,
                     front_cols[i][0], front_cols[i][1], frame_bands=frame_bands, coll_name=C)
    # pilasters front
    for dx in (-5.38, -1.72, 1.72, 5.38):
        px = cx + dx
        box_m(f'Wing_{tag}_FrontPilasterBase', (px, cy0 - 0.2, 7.65), (0.66, 0.36, 1.1), 'sandstone_red', C)
        box_m(f'Wing_{tag}_FrontPilaster', (px, cy0 - 0.16, 13.55), (0.46, 0.3, 10.6), 'marble_light', C)
        box_m(f'Wing_{tag}_FrontPilasterCap', (px, cy0 - 0.2, 18.95), (0.66, 0.38, 0.42), 'gold_dark', C)
        box_m(f'Wing_{tag}_FrontPilasterNeck', (px, cy0 - 0.2, 18.55), (0.54, 0.34, 0.2), 'sandstone_red', C)

    # ----- outer side lancets & pilasters
    side_ys = (5.1, 10.0, 14.9, 19.8)
    side_cols = [('glass_amber', 'glass_ruby'), ('glass_teal', 'glass_violet'), ('glass_ruby', 'glass_amber'), ('glass_sapphire', 'glass_teal')]
    if side < 0:
        side_cols = [('glass_ruby', 'glass_amber'), ('glass_violet', 'glass_teal'), ('glass_amber', 'glass_ruby'), ('glass_teal', 'glass_sapphire')]
    side_x = cx + side * hw
    for i, yy in enumerate(side_ys):
        cs = side_cols[i]
        xf = T(side_x, yy, 0) @ RZ(side * pi / 2)
        glass_window(xf, f'Wing_{tag}_SideWin_{i}', 0.0, 9.55, 0.88, 15.65, 18.95,
                     cs[0], cs[1], frame_bands=frame_bands, coll_name=C)
    for yy in (2.6, 7.55, 12.45, 17.35, 22.2):
        px = cx + side * (hw + 0.18)
        box_m(f'Wing_{tag}_SidePilasterBase', (px, yy, 7.65), (0.42, 0.74, 1.1), 'sandstone_red', C)
        box_m(f'Wing_{tag}_SidePilaster', (px, yy, 13.55), (0.36, 0.54, 10.6), 'marble_light', C)
        box_m(f'Wing_{tag}_SidePilasterCap', (px, yy, 18.95), (0.44, 0.76, 0.42), 'gold_dark', C)
        box_m(f'Wing_{tag}_SidePilasterNeck', (px, yy, 18.55), (0.4, 0.62, 0.2), 'sandstone_red', C)
        # projecting buttress-like plinth stones
        box_m(f'Wing_{tag}_SideButtress', (cx + side * (hw + 0.42), yy, 8.4), (0.7, 0.9, 0.9), 'sandstone_red', C)
        box_m(f'Wing_{tag}_SideButtressCap', (cx + side * (hw + 0.42), yy, 8.94), (0.8, 1.0, 0.16), 'gold_dark', C)

    # ----- back wall lancets (3) facing +Y
    back_cols = [('glass_ruby', 'glass_violet'), ('glass_amber', 'glass_teal'), ('glass_sapphire', 'glass_amber')]
    if side < 0:
        back_cols = [('glass_violet', 'glass_ruby'), ('glass_teal', 'glass_amber'), ('glass_amber', 'glass_sapphire')]
    for i, dx in enumerate(front_dx):
        xf = T(0, cy1, 0) @ RZ(pi)
        glass_window(xf, f'Wing_{tag}_BackWin_{i}', -(cx + dx), 9.55, 0.92, 15.65, 19.05,
                     back_cols[i][0], back_cols[i][1], frame_bands=frame_bands, coll_name=C)
    for dx in (-5.38, -1.72, 1.72, 5.38):
        px = cx + dx
        box_m(f'Wing_{tag}_BackPilaster', (px, cy1 + 0.14, 13.4), (0.46, 0.28, 12.2), 'marble_light', C)
        box_m(f'Wing_{tag}_BackPilasterBase', (px, cy1 + 0.18, 7.5), (0.66, 0.34, 1.0), 'sandstone_red', C)

    # ----- gables (front + back)
    gpoly = [(cx - hw - 0.05, WING_TOP), (cx + hw + 0.05, WING_TOP), (cx, WING_RIDGE + 0.08)]
    extrude_poly_m(f'Wing_{tag}_GableFront', gpoly, cy0 - 0.65, cy0 + 0.05, 'marble_cream', C)
    extrude_poly_m(f'Wing_{tag}_GableBack', gpoly, cy1 - 0.05, cy1 + 0.65, 'marble_cream', C)
    for gy, yy in ((cy0, cy0 - 0.72), (cy1, cy1 + 0.72)):
        for s in (-1, 1):
            p1 = (cx + s * (hw + 0.02), WING_TOP - 0.02)
            p2 = (cx, WING_RIDGE + 0.26)
            # red raking cornice on the gable edge
            sloped_box_xz(f'Wing_{tag}_GableRake', p1, p2, yy, 0.3 if gy == cy0 else 0.3, 0.34, 'sandstone_red', C)
            # gold edge line
            z_off = 0.24
            sloped_box_xz(f'Wing_{tag}_GableGold', (p1[0], p1[1] + z_off + 0.05), (p2[0], p2[1] + z_off + 0.05), yy - 0.04 if gy == cy0 else yy + 0.04, 0.14, 0.08, 'gold_bright', C)
    # front rose window in gable
    small_rose_window(f'Wing_{tag}_GableRose', cx, cy0 - 0.70, WING_TOP + 2.45, 1.0, C)
    # small gold mouse crest on back gable
    small_rose_window(f'Wing_{tag}_BackRose', cx, cy1 + 0.70, WING_TOP + 2.45, 1.0, C) if False else None

    # ----- roof (two copper slopes + ridge + seams)
    eave_z = WING_TOP - 0.05
    ridge_z = WING_RIDGE + 0.2
    rx_l = cx - hw - 0.42
    rx_r = cx + hw + 0.42
    y_roof = (cy0 - 0.35 + cy1 + 0.35) / 2.0
    y_len = depth + 0.9
    sloped_box_xz(f'Wing_{tag}_RoofL', (rx_l, eave_z), (cx, ridge_z), y_roof, y_len, 0.30, 'copper_verdigris', C)
    sloped_box_xz(f'Wing_{tag}_RoofR', (cx, ridge_z), (rx_r, eave_z), y_roof, y_len, 0.30, 'copper_verdigris', C)
    # ridge cap
    box_m(f'Wing_{tag}_RidgeGold', (cx, y_roof, ridge_z + 0.13), (0.34, y_len + 0.1, 0.22), 'gold', C)
    box_m(f'Wing_{tag}_RidgeCap', (cx, y_roof, ridge_z + 0.26), (0.52, y_len + 0.25, 0.16), 'copper_dark', C)
    # eave gutters / edge boards
    for ex in (rx_l, rx_r):
        box_m(f'Wing_{tag}_EaveGold', (ex, y_roof, eave_z - 0.04), (0.16, y_len, 0.18), 'gold_dark', C)
    # roof seams (run down slopes)
    for yy in (cy0 + 2.6, cy0 + 6.0, cyd, cy1 - 6.0, cy1 - 2.6):
        for s in (-1, 1):
            p1 = (cx + s * (hw + 0.15), eave_z + 0.31)
            p2 = (cx, ridge_z + 0.30)
            sloped_box_xz(f'Wing_{tag}_RoofSeam', p1, p2, yy, 0.13, 0.065, 'gold_dark', C)
    # small gold clasps on roof
    for yy in (cy0 + 2.6, cyd, cy1 - 2.6):
        for s in (-1, 1):
            sphere_m(f'Wing_{tag}_RoofClasp', (cx + s * hw * 0.52, yy, eave_z + (ridge_z - eave_z) * 0.52 + 0.38),
                     (0.17, 0.17, 0.17), 'gold_bright', C, su=8, sv=5)

    # ----- chhatris on ridge (front and back)
    place_chhatri(f'Wing_{tag}_Chhatri_Front', cx, cy0 + 2.5, ridge_z + 0.10, size=2.85, pillar_h=2.15,
                  dome_mat='gold_bright', coll_name=C, dome_r=1.34)
    place_chhatri(f'Wing_{tag}_Chhatri_Back', cx, cy1 - 2.4, ridge_z + 0.10, size=2.85, pillar_h=2.15,
                  dome_mat='gold_bright', coll_name=C, dome_r=1.34)


# ============================================================================
# 6. COURTYARD & GARDENS (lamps, shrines, torana gate, parterres, cypress)
# ============================================================================
def make_deepastambha(name, x, y):
    C = 'Lamps'
    body = MB(name + '_Body', C, ['sandstone_red', 'marble_light', 'gold', 'gold_dark', 'sandstone_deep'])
    # stepped square base
    body.box((0, 0, 0.22), (3.9, 3.9, 0.44), 'sandstone_deep')
    body.box((0, 0, 0.61), (3.25, 3.25, 0.36), 'marble_light')
    body.box((0, 0, 0.96), (2.6, 2.6, 0.34), 'sandstone_red')
    body.box((0, 0, 1.17), (2.25, 2.25, 0.12), 'gold_dark')
    # octagonal shaft with carved bands
    body.lathe([(1.02, 1.22), (1.02, 1.48), (0.82, 1.68), (0.76, 2.05), (0.66, 4.15), (0.86, 4.38), (0.86, 4.76),
                (0.68, 4.98), (0.60, 7.3), (0.82, 7.52), (0.82, 7.9), (0.62, 8.08), (0.58, 8.32)],
               'sandstone_red', seg=8, smooth=False)
    body.lathe([(0.68, 4.14), (0.9, 4.38), (0.9, 4.76), (0.70, 4.99)], 'marble_light', seg=8, smooth=False)
    body.lathe([(0.62, 7.3), (0.86, 7.52), (0.86, 7.9), (0.64, 8.08)], 'marble_light', seg=8, smooth=False)
    body.lathe([(0.88, 4.4), (0.92, 4.5), (0.92, 4.64), (0.88, 4.74)], 'gold', seg=8, smooth=False)
    body.lathe([(0.84, 7.56), (0.88, 7.66), (0.88, 7.8), (0.84, 7.9)], 'gold', seg=8, smooth=False)
    # lamp platform capital
    body.lathe([(0.56, 8.32), (1.35, 8.44), (1.52, 8.6), (1.52, 8.86), (1.2, 8.94), (1.05, 8.94)],
               'marble_light', seg=8, smooth=False)
    body.lathe([(1.08, 8.94), (0.86, 9.0), (0.42, 9.06), (0.3, 9.3), (0.26, 10.2), (0.26, 10.85),
                (0.34, 11.0), (0.55, 11.1), (0.55, 11.35), (0.30, 11.6), (0.0, 11.9)],
               'gold_dark', seg=12, smooth=False)
    body = body.build(smooth=False)

    fl = MB(name + '_Lamps', C, ['brass', 'gold', 'flame', 'flame_core', 'gold_bright'])
    # 4 small corner diyas on the stepped base ledge
    for sx in (-1, 1):
        for sy in (-1, 1):
            lx, ly = sx * 1.08, sy * 1.08
            fl.ellipsoid((lx, ly, 1.30), (0.20, 0.20, 0.10), 'gold', su=10, sv=5)
            fl.ellipsoid((lx, ly, 1.50), (0.095, 0.095, 0.22), 'flame', su=8, sv=5)
            fl.ellipsoid((lx, ly, 1.44), (0.05, 0.05, 0.11), 'flame_core', su=8, sv=5)
    tiers = [(9.12, 1.34, 8), (10.05, 1.08, 6), (10.94, 0.80, 4)]
    for (tz, tr, cnt) in tiers:
        fl.lathe([(0.18, tz - 0.04), (tr * 0.42, tz - 0.09), (tr, tz + 0.02), (tr * 0.97, tz + 0.15),
                  (tr * 0.55, tz + 0.05), (0.18, tz + 0.02)], 'brass', seg=24)
        for k in range(cnt):
            th = 2 * pi * k / cnt + (0.35 if cnt == 6 else (0.2 if cnt == 4 else 0.0))
            fx, fy = cos(th) * tr * 0.74, sin(th) * tr * 0.74
            fl.ellipsoid((fx, fy, tz + 0.14), (tr * 0.20, tr * 0.20, tr * 0.14), 'gold', su=8, sv=5)
            fl.ellipsoid((fx, fy, tz + 0.36), (tr * 0.095, tr * 0.095, tr * 0.21), 'flame', su=8, sv=5)
            fl.ellipsoid((fx, fy, tz + 0.29), (tr * 0.05, tr * 0.05, tr * 0.11), 'flame_core', su=6, sv=4)
    # top onion dome + kalasha
    fl.lathe([(0.56, 11.32), (0.74, 11.52), (0.78, 11.82), (0.64, 12.14), (0.38, 12.4), (0.2, 12.56)],
             'gold_bright', seg=20)
    fl.lathe([(0.2, 12.56), (0.29, 12.7), (0.23, 12.9), (0.11, 13.06), (0.16, 13.2), (0.07, 13.42),
              (0.03, 13.82), (0.0, 14.15)], 'gold_bright', seg=16)
    lamps = fl.build(smooth=True)
    body.location = (x, y, FZ)
    lamps.location = (x, y, FZ)
    return body, lamps


def make_mouse_shrine(name, cx, cy):
    C = 'Courtyard'
    z0 = FZ
    body = MB(name + '_Body', C, ['sandstone_red', 'sandstone_deep', 'marble_light', 'marble_cream', 'gold', 'plaster_teal', 'gold_dark'])
    # square stepped base
    body.box((0, 0, 0.22), (4.8, 4.4, 0.44), 'sandstone_deep')
    body.box((0, 0, 0.58), (4.25, 3.95, 0.3), 'marble_light')
    body.box((0, 0, 0.88), (3.75, 3.5, 0.3), 'sandstone_red')
    body.box((0, 0, 1.04), (3.45, 3.2, 0.08), 'gold_dark')
    # front steps
    body.box((0, -2.42, 0.36), (2.2, 0.8, 0.72), 'marble_light')
    body.box((0, -2.83, 0.17), (2.4, 0.55, 0.34), 'sandstone_red')
    # 8 pillars
    z_p0 = 1.08
    for k in range(8):
        th = 2 * pi * k / 8 + pi / 8
        px, py = cos(th) * 1.78, sin(th) * 1.62
        body.lathe([(0.26, z_p0), (0.26, z_p0 + 0.14), (0.18, z_p0 + 0.28), (0.16, z_p0 + 2.32),
                    (0.23, z_p0 + 2.44), (0.27, z_p0 + 2.6), (0.27, z_p0 + 2.78)], 'marble_light',
                   center=(px, py, 0), seg=8)
        body.box((px, py, z_p0 + 2.35), (0.35, 0.35, 0.07), 'gold')
        body.box((px, py, z_p0 + 0.18), (0.38, 0.38, 0.07), 'gold')
    # entablature (octagon-ish stepped square slabs rotated 22.5 deg would be complex; use square + octagon lathe)
    z_e = z_p0 + 2.78
    body.lathe([(2.28, z_e), (2.44, z_e + 0.12), (2.44, z_e + 0.34), (2.22, z_e + 0.4)], 'sandstone_red', seg=8)
    body.lathe([(2.35, z_e + 0.34), (2.55, z_e + 0.44), (2.55, z_e + 0.62), (2.2, z_e + 0.7)], 'marble_light', seg=8)
    # back screen
    body.box((0, 1.42, z_p0 + 1.56), (2.3, 0.18, 2.7), 'plaster_teal')
    # mouse pedestal
    body.box((0, 0.12, 1.2), (1.65, 1.55, 0.26), 'gold_dark')
    body.box((0, 0.12, 1.34), (1.42, 1.32, 0.12), 'marble_cream')
    body_ob = body.build(smooth=False)

    dm = MB(name + '_Dome', C, ['copper_verdigris', 'gold', 'gold_bright'])
    zr = z_e + 0.7
    dm.lathe([(2.12, zr), (2.3, zr + 0.08), (2.38, zr + 0.34), (2.24, zr + 0.72), (1.9, zr + 1.14),
              (1.38, zr + 1.5), (0.9, zr + 1.76), (0.6, zr + 1.9), (0.46, zr + 2.02)], 'copper_verdigris', seg=32)
    prof = [(2.16, zr + 0.04), (2.34, zr + 0.34), (2.2, zr + 0.72), (1.88, zr + 1.15), (1.36, zr + 1.52),
            (0.86, zr + 1.78), (0.52, zr + 1.94)]
    for k in range(8):
        th = 2 * pi * k / 8
        pts = [(cos(th) * (r + 0.02), sin(th) * (r + 0.02), z, 0.055) for (r, z) in prof]
        dm.tube(pts, 'gold', seg=5, samples=2)
    dm.lathe([(0.36, zr + 2.0), (0.48, zr + 2.15), (0.42, zr + 2.4), (0.24, zr + 2.58), (0.28, zr + 2.72),
              (0.15, zr + 2.95), (0.075, zr + 3.38), (0.028, zr + 3.98), (0.0, zr + 4.5)], 'gold_bright', seg=16)
    dome_ob = dm.build(smooth=True)

    # golden mouse deity inside
    MICE.build_gold_mouse(name + '_Deity', location=(cx, cy - 0.15, z0 + 1.40), rot_z=0.0, scale=1.28,
                          coll_name=C, head_pitch=0.10)
    body_ob.location = (cx, cy, z0)
    dome_ob.location = (cx, cy, z0)

    # pair of brass lamps flanking the front steps
    for sx in (-1, 1):
        lx, ly = cx + sx * 1.9, cy - 2.15
        lathe_m(name + '_LampStem', [(0.16, 0.0), (0.16, 0.18), (0.07, 0.28), (0.07, 1.15), (0.24, 1.22), (0.26, 1.32)],
                'brass', C, center=(lx, ly, z0), seg=12, smooth=True)
        sphere_m(name + '_LampFlame', (lx, ly, z0 + 1.55), (0.095, 0.095, 0.19), 'flame', C, su=8, sv=5)


def build_courtyard():
    for s in (-1, 1):
        make_deepastambha('Deepastambha_%s' % ('R' if s > 0 else 'L'), s * 12.0, -13.2)
        make_mouse_shrine('Mouse_Shrine_%s' % ('R' if s > 0 else 'L'), s * 23.5, -8.6)


def build_gateway():
    C = 'Gateway'
    gy = -75.2
    z0 = WALK_Z
    px = 6.5
    body = MB('Gateway_Pillars', C, ['sandstone_deep', 'sandstone_red', 'marble_light', 'marble_cream', 'gold_dark'])
    for s in (-1, 1):
        bx = s * px
        # stepped plinth on the rim
        body.box((bx, 0, 0.2), (2.9, 2.2, 0.4), 'sandstone_deep')
        body.box((bx, 0, 0.55), (2.4, 1.9, 0.32), 'marble_light')
        body.box((bx, 0, 0.86), (2.05, 1.65, 0.3), 'sandstone_red')
        body.box((bx, 0, 1.05), (1.85, 1.45, 0.1), 'gold_dark')
        # octagonal shaft
        body.lathe([(1.0, 1.08), (1.0, 1.38), (0.82, 1.56), (0.76, 1.8), (0.68, 3.4), (0.86, 3.58), (0.86, 4.0),
                    (0.68, 4.18), (0.62, 6.45), (0.8, 6.62), (0.8, 7.04), (0.62, 7.22), (0.6, 9.35),
                    (0.88, 9.58), (1.0, 9.85), (1.0, 10.32), (0.82, 10.45)], 'marble_cream',
                   center=(bx, 0, 0), seg=8)
        body.lathe([(0.70, 3.4), (0.9, 3.58), (0.9, 4.0), (0.7, 4.18)], 'sandstone_red', center=(bx, 0, 0), seg=8)
        body.lathe([(0.64, 6.45), (0.84, 6.62), (0.84, 7.04), (0.64, 7.22)], 'sandstone_red', center=(bx, 0, 0), seg=8)
    body_ob = body.build(smooth=False)
    body_ob.location = (0, gy, z0)

    gold = MB('Gateway_Gold', C, ['gold', 'gold_bright'])
    zs_local = 10.42
    zs_w = z0 + zs_local  # world springing ~10.8
    w0 = 5.55
    za_w = zs_w + 6.0
    c_g, _ = arch_params(w0, zs_w, za_w)
    # gold torus rings on pillars (world z = z0 + local z)
    for s in (-1, 1):
        for (rz, tz, R) in ((3.78, 0.1, 0.92), (6.82, 0.1, 0.86), (9.72, 0.14, 1.02), (1.12, 0.16, 1.02)):
            gold.torus(R, tz, 'gold' if R != 1.02 else 'gold_bright', center=(s * px, gy, z0 + rz), major_seg=24, minor_seg=6)
        # pillar top kalasha
        gold.lathe([(0.52, z0 + 10.4), (0.68, z0 + 10.56), (0.62, z0 + 10.84), (0.4, z0 + 11.06), (0.46, z0 + 11.24),
                    (0.28, z0 + 11.46), (0.14, z0 + 11.78), (0.06, z0 + 12.2), (0.0, z0 + 12.65)], 'gold_bright',
                   center=(s * px, gy, 0), seg=16)
    gold_ob = gold.build(smooth=True)

    # arch bands
    bands = [(0.30, 0.52, 'gold'), (0.44, 0.40, 'sandstone_red'), (0.40, 0.28, 'marble_light')]
    w_in = w0
    for bi, (bw, depth, mat_name) in enumerate(bands):
        arch_band_m(f'Gateway_Arch_{bi}', 0.0, 1.0, w_in, w_in + bw, zs_w, c_g, gy - 0.62, depth, mat_name, C, 24)
        w_in += bw
    # outer gold fillet
    arch_band_m('Gateway_Arch_GoldFillet', 0.0, 1.0, w_in, w_in + 0.14, zs_w, c_g, gy - 0.62, 0.34, 'gold_bright', C, 24)
    w_out = w_in + 0.14
    za_out = zs_w + sqrt((w_out + c_g) ** 2 - c_g ** 2)
    # chhatri on top of gate arch
    base_ch = za_out - 0.32
    place_chhatri('Gateway_Chhatri', 0, gy, base_ch, size=2.45, pillar_h=1.95, dome_mat='gold_bright', coll_name=C, dome_r=1.18)
    # marigold toran across arch face? add garland swag under the arch crown
    mbg = MB('Gateway_Marigold', C, ['marigold_orange', 'marigold_yellow', 'leaf_green'])
    # garland along a curve that mirrors the arch at offset 0.25 below, across full span
    pts = []
    for t in [-0.95 + 1.9 * i / 34 for i in range(35)]:
        x = t * w0
        dz = sqrt(max(0.0, (w0 + c_g) ** 2 - (abs(x) + c_g) ** 2))
        z = zs_w + dz - 0.28
        pts.append((x, gy - 0.72, z))
    for i, p in enumerate(pts):
        rad = 0.16 + 0.015 * (i % 3)
        mbg.ellipsoid(p, (rad, rad, rad), 'marigold_orange' if i % 2 == 0 else 'marigold_yellow', su=8, sv=5)
    mbg.build(smooth=True)


# ----------------------------------------------------------------------------
# Gardens: parterres + cypress avenues
# ----------------------------------------------------------------------------
_CYPRESS_CACHE = {}


def _get_cypress_mesh(variant):
    if variant in _CYPRESS_CACHE:
        return _CYPRESS_CACHE[variant]
    foliage = 'cypress_a' if variant % 2 == 0 else 'cypress_b'
    scale = [1.0, 1.18, 0.88, 1.08][variant % 4]
    mb = MB('cypress_mesh_%d' % variant, 'Gardens', ['cypress_trunk', foliage])
    mb.lathe([(0.34, 0.0), (0.30, 0.5), (0.22, 1.2), (0.18, 3.4)], 'cypress_trunk', seg=8)
    s = scale
    mb.ellipsoid((0, 0, 6.4 * s), (1.28, 1.16, 4.4 * s), foliage, su=12, sv=8)
    mb.ellipsoid((0.22, -0.12, 9.1 * s), (0.95, 0.9, 3.0 * s), foliage, su=12, sv=8)
    mb.ellipsoid((-0.18, 0.14, 4.6 * s), (1.08, 1.0, 2.5 * s), foliage, su=12, sv=8)
    mb.ellipsoid((0.03, 0.02, 11.5 * s), (0.5, 0.48, 1.7 * s), foliage, su=10, sv=6)
    ob = mb.build(smooth=True)
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    _CYPRESS_CACHE[variant] = me
    return me


def build_gardens():
    C = 'Gardens'
    for s in (-1, 1):
        cx = s * 35.2
        cy = -51.0
        sx, sy = 13.0, 36.0
        box_m('Parterre_Lawn', (cx, cy, 0.04), (sx, sy, 0.12), 'grass', C)
        # clipped hedge border
        hx = sx / 2.0 - 0.35
        hy = sy / 2.0 - 0.35
        box_m('Parterre_Hedge_X1', (cx, cy - hy, 0.35), (sx - 0.6, 0.62, 0.56), 'hedge', C)
        box_m('Parterre_Hedge_X2', (cx, cy + hy, 0.35), (sx - 0.6, 0.62, 0.56), 'hedge', C)
        box_m('Parterre_Hedge_Y1', (cx - hx, cy, 0.35), (0.62, sy - 1.4, 0.56), 'hedge', C)
        box_m('Parterre_Hedge_Y2', (cx + hx, cy, 0.35), (0.62, sy - 1.4, 0.56), 'hedge', C)
        # corner topiary spheres
        for sx2 in (-1, 1):
            for sy2 in (-1, 1):
                sphere_m('Parterre_Topiary', (cx + sx2 * hx, cy + sy2 * hy, 0.98), (0.52, 0.52, 0.58), 'hedge', C, su=12, sv=7)
                sphere_m('Parterre_TopiaryGold', (cx + sx2 * hx, cy + sy2 * hy, 1.5), (0.11, 0.11, 0.15), 'gold_bright', C, su=8, sv=5)
        # marigold beds collected in one mesh
        mb = MB('Parterre_Marigolds', C, ['marigold_orange', 'marigold_yellow', 'marigold_red', 'leaf_green'])
        # outer rectangular row
        ix, iy = sx / 2.0 - 1.25, sy / 2.0 - 1.25
        pts = []
        nx, ny = 12, 22
        for i in range(nx):
            x = cx - ix + 2 * ix * i / (nx - 1)
            pts.append((x, cy - iy))
            pts.append((x, cy + iy))
        for j in range(1, ny - 1):
            y = cy - iy + 2 * iy * j / (ny - 1)
            pts.append((cx - ix, y))
            pts.append((cx + ix, y))
        for i, (x, y) in enumerate(pts):
            col = ['marigold_orange', 'marigold_yellow', 'marigold_orange', 'marigold_red'][i % 4]
            mb.ellipsoid((x, y, 0.33 + 0.02 * (i % 2)), (0.30, 0.30, 0.28), col, su=8, sv=5)
            if i % 2 == 0:
                mb.ellipsoid((x + 0.25, y, 0.18), (0.26, 0.15, 0.06), 'leaf_green', su=6, sv=4, rot=RZ(i * 0.7))
        # inner diamond motif
        dcx, dcy = cx, cy
        for k in range(28):
            t = k / 28.0 * 4.0
            side_idx = int(t) % 4
            u = t - int(t)
            corners = [(-3.6, 0), (0, 6.8), (3.6, 0), (0, -6.8)]
            p1 = corners[side_idx]
            p2 = corners[(side_idx + 1) % 4]
            x = dcx + p1[0] + (p2[0] - p1[0]) * u
            y = dcy + p1[1] + (p2[1] - p1[1]) * u
            mb.ellipsoid((x, y, 0.34), (0.29, 0.29, 0.27), 'marigold_orange' if k % 2 == 0 else 'marigold_yellow', su=8, sv=5)
        # center medallion: ring of red + yellow
        for k in range(18):
            th = 2 * pi * k / 18
            mb.ellipsoid((dcx + cos(th) * 1.6, dcy + sin(th) * 1.6, 0.34), (0.3, 0.3, 0.28),
                         'marigold_red' if k % 2 == 0 else 'marigold_yellow', su=8, sv=5)
        for k in range(7):
            th = 2 * pi * k / 7
            mb.ellipsoid((dcx + cos(th) * 0.6, dcy + sin(th) * 0.6, 0.35), (0.3, 0.3, 0.3), 'marigold_orange', su=8, sv=5)
        mb.build(smooth=True)

        # cypress avenue outside parterres
        for i in range(11):
            yy = -70.0 + i * 10.6
            if i < 4 or True:
                me = _get_cypress_mesh((i + (0 if s > 0 else 2)) % 4)
                ob = bpy.data.objects.new('Cypress', me)
                ob.location = (s * 46.8, yy, 0.0)
                sc = 0.92 + 0.12 * ((i * 7 + (1 if s > 0 else 3)) % 5) / 4.0
                ob.scale = (0.95, 0.95, sc)
                ob.rotation_euler = (0, 0, RNG.uniform(0, 6.28))
                coll(C).objects.link(ob)
    # additional cypress pairs flanking the approach near gate
    for s in (-1, 1):
        for i, yy in enumerate((-80.0,)):
            me = _get_cypress_mesh((i + 1) % 4)
            ob = bpy.data.objects.new('Cypress_Gate', me)
            ob.location = (s * 16.0, yy, 0.0)
            ob.scale = (1.05, 1.05, 1.1)
            coll(C).objects.link(ob)


# ============================================================================
# 7. PILGRIM MICE PLACEMENT
# ============================================================================
def build_pilgrims():
    C = 'Mice'
    DEG = radians

    def sit(name, fur, x, y, z, face=None, rot=0.0, scale=1.0, **kw):
        rz = face_to((x, y), face) if face is not None else rot
        return MICE.build_sit(name, fur, (x, y, z), rz, scale, C, **kw)

    def walk(name, fur, x, y, z, face=None, rot=0.0, scale=1.0, **kw):
        rz = face_to((x, y), face) if face is not None else rot
        return MICE.build_walk(name, fur, (x, y, z), rz, scale, C, **kw)

    # ---------- causeway procession
    sit('Pilgrim_CW_01', 'fur_grey', -0.9, -69.0, WALK_Z, face=(0, 0), scale=0.95, item='modak')
    sit('Pilgrim_CW_02', 'fur_light', 1.8, -71.6, WALK_Z, face=(0, 0), scale=1.0, head_pitch=0.30, item='flower')
    walk('Pilgrim_CW_03', 'fur_grey', 0.4, -64.4, WALK_Z, rot=DEG(178), scale=0.95, tail_side=1)
    walk('Pilgrim_CW_04', 'fur_warm', -2.1, -60.0, WALK_Z, rot=DEG(186), scale=1.18, head_pitch=-0.22, scarf='cloth_red', tail_side=-1)
    walk('Pilgrim_CW_05', 'fur_light', 2.35, -55.2, WALK_Z, rot=DEG(172), scale=1.02, scarf=None, tail_side=1)
    walk('Pilgrim_CW_06', 'fur_grey', 1.45, -49.2, WALK_Z, rot=DEG(190), scale=1.15, head_pitch=-0.18, scarf='cloth_teal', tail_side=1)
    walk('Pilgrim_CW_07_Hero', 'fur_warm', -1.65, -44.8, WALK_Z, rot=DEG(174), scale=1.36, head_pitch=-0.28, scarf='saffron_cloth', tail_side=1)
    sit('Pilgrim_CW_08', 'fur_dark', 2.45, -41.0, WALK_Z, face=(-1.5, -20.0), scale=0.92, item='modak')
    walk('Pilgrim_CW_09', 'fur_light', -2.6, -37.6, WALK_Z, rot=DEG(188), scale=1.0, tail_side=-1)
    walk('Pilgrim_CW_10', 'fur_warm', 0.35, -32.6, WALK_Z, rot=DEG(179), scale=1.08, scarf='saffron_cloth')
    sit('Pilgrim_CW_11', 'fur_grey', 2.9, -28.5, WALK_Z + 0.0, face=(0, 0), scale=0.9, head_pitch=0.25, item='flower')

    # ---------- stairs (sides)
    stair_spots = [
        ('Pilgrim_ST_01', 'sit', 'fur_grey', -5.9, -25.95, 1.02, dict(face=(0, -10), item='modak')),
        ('Pilgrim_ST_02', 'sit', 'fur_light', 5.8, -24.45, 1.0, dict(face=(1.0, -9), head_pitch=0.35, item='flower', scarf='saffron_cloth')),
        ('Pilgrim_ST_03', 'walk', 'fur_dark', -6.2, -22.35, 0.95, dict(rot=DEG(172), tail_side=1)),
        ('Pilgrim_ST_04', 'sit', 'fur_warm', 6.4, -20.95, 0.92, dict(face=(2.0, -8), item='modak')),
        ('Pilgrim_ST_05', 'walk', 'fur_light', -2.9, -22.0, 0.95, dict(rot=DEG(176), head_pitch=-0.2)),
        ('Pilgrim_ST_06', 'sit', 'fur_grey', 3.1, -19.8, 0.95, dict(face=(0, 0), head_pitch=0.3, item='flower')),
        ('Pilgrim_ST_07', 'walk', 'fur_warm', 6.0, -26.0, 0.98, dict(rot=DEG(160), head_pitch=-0.15)),
    ]
    for name, kind, fur, x, y, sc, kw in stair_spots:
        z = stair_top_at(y)
        if kind == 'sit':
            sit(name, fur, x, y, z, scale=sc, **kw)
        else:
            walk(name, fur, x, y, z, scale=sc, **kw)

    # ---------- courtyard around the rangoli
    F = FZ
    court = [
        ('walk', 'Pilgrim_CY_01', 'fur_grey', -3.3, -3.8, 1.08, dict(face=(0.4, -0.5), head_pitch=-0.18)),
        ('sit', 'Pilgrim_CY_02', 'fur_light', 3.25, -4.15, 1.04, dict(face=(0, -8.8), head_pitch=0.3, item='flower', scarf='saffron_cloth')),
        ('sit', 'Pilgrim_CY_03', 'fur_grey', -6.15, -7.7, 0.98, dict(face=(0, -8.8), head_pitch=0.32, item='flower')),
        ('sit', 'Pilgrim_CY_04', 'fur_warm', 5.95, -8.5, 1.02, dict(face=(0, 0), item='modak', scarf='cloth_teal')),
        ('walk', 'Pilgrim_CY_05', 'fur_dark', -4.75, -12.95, 1.0, dict(face=(0, 0), head_pitch=-0.2)),
        ('sit', 'Pilgrim_CY_06', 'fur_light', 4.85, -13.25, 1.0, dict(face=(0, -8.8), item='modak')),
        ('sit', 'Pilgrim_CY_07', 'fur_light', -2.15, -14.95, 0.95, dict(face=(0, -8.8), head_pitch=0.28, item='flower')),
        ('sit', 'Pilgrim_CY_08', 'fur_grey', 2.25, -15.55, 0.98, dict(face=(0, 0), item='modak')),
        ('walk', 'Pilgrim_CY_09', 'fur_warm', 0.15, -16.45, 0.92, dict(rot=DEG(179), head_pitch=-0.15)),
        ('walk', 'Pilgrim_CY_10', 'fur_grey', -8.2, -10.8, 1.02, dict(face=(0, 0), tail_side=1)),
        ('walk', 'Pilgrim_CY_11', 'fur_light', 8.15, -11.3, 1.0, dict(face=(0, 0), scarf='saffron_cloth', tail_side=-1)),
        ('sit', 'Pilgrim_CY_12', 'fur_light', -8.75, -4.4, 0.95, dict(face=(0, 0), item='flower', head_pitch=0.26)),
        ('sit', 'Pilgrim_CY_13', 'fur_dark', 8.8, -4.9, 1.0, dict(face=(0, -8.8), item='modak')),
        ('walk', 'Pilgrim_CY_14', 'fur_warm', 2.3, -1.9, 1.05, dict(face=(0.8, 0.4), head_pitch=-0.2, scarf='cloth_teal')),
        ('sit', 'Pilgrim_CY_15', 'fur_grey', -6.35, -1.85, 1.0, dict(face=(0, 0), head_pitch=0.42, item='flower')),
        ('sit', 'Pilgrim_CY_16', 'fur_light', 6.2, -2.2, 0.92, dict(face=(0, 0), item='modak', head_pitch=0.2)),
        ('walk', 'Pilgrim_CY_17', 'fur_warm', -14.5, -16.5, 1.0, dict(face=(0, 0), head_pitch=-0.15)),
        ('sit', 'Pilgrim_CY_18', 'fur_grey', 14.4, -16.4, 0.98, dict(face=(0, 0), item='modak')),
        ('sit', 'Pilgrim_CY_19', 'fur_light', -9.2, -16.5, 0.9, dict(face=(0, 0), head_pitch=0.3, item='flower')),
        ('sit', 'Pilgrim_CY_20', 'fur_warm', 9.5, -16.55, 0.9, dict(face=(0, 0), item='flower', head_pitch=0.3)),
        ('walk', 'Pilgrim_CY_21', 'fur_dark', 16.6, -5.2, 1.0, dict(face=(4.0, -2.0), tail_side=1)),
        ('walk', 'Pilgrim_CY_22', 'fur_light', -16.4, -5.5, 0.95, dict(face=(-4.0, -2.0), tail_side=-1)),
        ('walk', 'Pilgrim_CY_23', 'fur_grey', 16.4, -16.9, 1.05, dict(face=(2.0, -5.0), head_pitch=-0.2)),
        ('walk', 'Pilgrim_CY_24', 'fur_warm', -16.7, -17.0, 0.98, dict(face=(-2.0, -5.0))),
    ]
    for kind, name, fur, x, y, sc, kw in court:
        if kind == 'sit':
            sit(name, fur, x, y, F, scale=sc, **kw)
        else:
            walk(name, fur, x, y, F, scale=sc, **kw)

    # ---------- around lamp towers
    towers = [
        ('walk', 'Pilgrim_TW_01', 'fur_grey', -14.7, -11.7, 0.98, dict(face=(-12.0, -13.2))),
        ('sit', 'Pilgrim_TW_02', 'fur_light', 14.65, -12.9, 0.95, dict(face=(12.0, -13.2), head_pitch=0.3, item='flower')),
        ('sit', 'Pilgrim_TW_03', 'fur_warm', -15.2, -14.9, 0.98, dict(face=(-12.0, -13.2), item='modak')),
        ('walk', 'Pilgrim_TW_04', 'fur_dark', 15.35, -15.0, 0.95, dict(face=(12.0, -13.2))),
    ]
    for kind, name, fur, x, y, sc, kw in towers:
        if kind == 'sit':
            sit(name, fur, x, y, F, scale=sc, **kw)
        else:
            walk(name, fur, x, y, F, scale=sc, **kw)

    # ---------- around the two mouse shrines
    for s in (-1, 1):
        cx = s * 23.5
        cy = -8.6
        tag = 'R' if s > 0 else 'L'
        # outside edge (plaza side) vs inside (toward center)
        sit('Pilgrim_SH_%s_1' % tag, 'fur_grey', cx + s * 3.25, cy + 2.0, F, face=(cx + s * 1.6, cy), scale=1.0, item='modak')
        sit('Pilgrim_SH_%s_2' % tag, 'fur_light', cx - s * 2.9, cy + 2.25, F, face=(cx, cy), scale=0.95, item='flower', head_pitch=0.3)
        sit('Pilgrim_SH_%s_3' % tag, 'fur_warm', cx + s * 2.95, cy - 2.7, F, face=(cx, cy + 1.6), scale=0.95, item='flower', head_pitch=0.32, scarf='saffron_cloth')
        walk('Pilgrim_SH_%s_4' % tag, 'fur_dark', cx - s * 3.0, cy - 2.15, F, face=(cx, cy), scale=0.95, tail_side=s)
    # a couple of extra pilgrims on side walkways
    sit('Pilgrim_SW_01', 'fur_grey', -19.5, -14.6, F, face=(-14.0, -12.0), scale=0.92, item='modak')
    sit('Pilgrim_SW_02', 'fur_light', 20.0, -15.0, F, face=(15.0, -13.0), scale=0.9, head_pitch=0.3, item='flower')

    # ---------- inside sanctum threshold, flanking the goddess-idol
    sit('Pilgrim_IN_01', 'fur_light', -2.9, 1.35, F, face=(0, 9.0), scale=1.14, head_pitch=0.38, item='flower', scarf='saffron_cloth', tail_side=-1)
    sit('Pilgrim_IN_02', 'fur_grey', 2.9, 1.55, F, face=(0, 9.0), scale=1.16, head_pitch=0.32, item='modak', scarf='saffron_cloth', tail_side=1)
    walk('Pilgrim_IN_03', 'fur_warm', 5.2, 4.2, F, face=(0, 9.0), scale=1.12, head_pitch=-0.35, tail_side=1)


# ============================================================================
# 7b. SANCTUM SHELL (side & back walls, interior mural wall, exterior windows)
# ============================================================================
def build_sanctum_shell():
    C = 'Sanctum'
    wall_top = FACADE_TOP
    # side walls
    for s in (-1, 1):
        xw = s * 9.7
        box_m('Sanctum_SideWall', (xw, 13.4, (6.0 + wall_top) / 2.0), (1.0, 25.2, wall_top - 6.0), 'marble_cream', C)
        # exterior bands
        box_m('Sanctum_SideBaseRed', (s * 10.23, 13.4, 6.6), (0.12, 25.2, 1.2), 'sandstone_red', C)
        box_m('Sanctum_SideGold', (s * 10.24, 13.4, 7.26), (0.1, 25.2, 0.1), 'gold_dark', C)
        box_m('Sanctum_SideCorniceRed', (s * 10.23, 13.4, 35.25), (0.2, 25.3, 0.46), 'sandstone_red', C)
        box_m('Sanctum_SideCorniceGold', (s * 10.29, 13.4, 35.25), (0.07, 25.3, 0.1), 'gold_bright', C)
        # exterior upper lancets
        for i, yy in enumerate((6.0, 13.4, 20.8)):
            xf = T(s * 10.2, yy, 0) @ RZ(s * pi / 2)
            cols = [('glass_teal', 'glass_amber'), ('glass_amber', 'glass_ruby'), ('glass_ruby', 'glass_sapphire')]
            if s < 0:
                cols = [(b, a) for (a, b) in cols]
            glass_window(xf, f'Sanctum_SideWin_{"R" if s > 0 else "L"}_{i}', 0.0, 23.2, 1.18, 30.2, 33.9,
                         cols[i][0], cols[i][1],
                         frame_bands=[(0.14, 0.24, 'gold_dark'), (0.28, 0.18, 'sandstone_red'), (0.24, 0.12, 'marble_light')],
                         coll_name=C, rosette=True, mullion=True)
        # exterior pilasters
        for yy in (9.7, 17.1, 24.4):
            box_m('Sanctum_SidePilaster', (s * 10.24, yy, 28.2), (0.34, 0.62, 14.2), 'marble_light', C)
            box_m('Sanctum_SidePilasterBase', (s * 10.28, yy, 21.4), (0.4, 0.78, 0.9), 'sandstone_red', C)
            box_m('Sanctum_SidePilasterCap', (s * 10.3, yy, 35.1), (0.42, 0.82, 0.34), 'gold_dark', C)
    # back wall
    box_m('Sanctum_BackWall', (0, 25.4, (6.0 + wall_top) / 2.0), (20.4, 1.0, wall_top - 6.0), 'marble_cream', C)
    box_m('Sanctum_BackGold', (0, 25.92, 35.25), (20.4, 0.08, 0.1), 'gold_bright', C)
    # back exterior big lancet window
    xf_back = T(0, 25.92, 0) @ RZ(pi)
    glass_window(xf_back, 'Sanctum_BackWin', 0.0, 23.0, 2.6, 29.8, 34.2, 'glass_sapphire', 'glass_teal',
                 frame_bands=[(0.18, 0.26, 'gold'), (0.32, 0.2, 'sandstone_red'), (0.26, 0.14, 'marble_light')],
                 coll_name=C, rosette=True, mullion=True)
    for lx in (-6.6, 6.6):
        xf_b = T(0, 25.92, 0) @ RZ(pi)
        glass_window(xf_b, 'Sanctum_BackSideWin_%s' % ('L' if lx < 0 else 'R'), -lx, 12.0, 1.15, 21.0, 25.0,
                     'glass_amber', 'glass_ruby',
                     frame_bands=[(0.14, 0.24, 'gold_dark'), (0.26, 0.18, 'sandstone_red'), (0.2, 0.12, 'marble_light')],
                     coll_name=C, rosette=True, mullion=True)

    # ----- interior mural wall (drawn on inner face of back wall, y = 24.88 facing -Y)
    C2 = 'Idol'
    box_m('Mural_Wall', (0, 24.86, 20.8), (18.8, 0.12, 29.2), 'plaster_indigo', C2)
    # gold banding + arch pattern
    for z in (8.2, 25.4, 33.8):
        box_m('Mural_Band', (0, 24.78, z), (18.8, 0.06, 0.22), 'gold', C2)
    # two tall glowing lancets on the mural wall, flanking the deity
    for lx, cs in ((-6.8, ('glass_amber', 'glass_ruby')), (6.8, ('glass_teal', 'glass_amber'))):
        glass_window(T(0, 24.78, 0), 'Mural_Lancet_%s' % ('L' if lx < 0 else 'R'), lx, 11.0, 1.45, 20.5, 24.6,
                     cs[0], cs[1],
                     frame_bands=[(0.2, 0.22, 'gold_bright'), (0.26, 0.16, 'gold_dark')],
                     coll_name=C2, rosette=True, mullion=True)
    # gold stars / dots scattered on mural (small flattened spheres)
    for i in range(46):
        x = RNG.uniform(-8.6, 8.6)
        if abs(x) < 4.0:
            continue
        z = RNG.uniform(10.0, 33.5)
        if abs(abs(x) - 6.8) < 1.9 and 10.2 < z < 25.0:
            continue
        sphere_m('Mural_Star', (x, 24.76, z), (0.09, 0.035, 0.09), 'gold_bright' if i % 3 else 'gold', C2, su=6, sv=4)
    # inner side pilasters / wainscot
    for s in (-1, 1):
        box_m('Sanctum_InteriorWainscot', (s * 9.16, 13.0, 7.2), (0.16, 24.6, 2.3), 'sandstone_deep', C2)
        box_m('Sanctum_InteriorGoldLine', (s * 9.06, 13.0, 8.4), (0.08, 24.6, 0.12), 'gold', C2)
        for yy in (3.2, 8.4, 13.6, 18.8, 24.0):
            box_m('Sanctum_InteriorPilaster', (s * 9.06, yy, 20.0), (0.38, 0.62, 23.0), 'marble_light', C2)
            box_m('Sanctum_InteriorPilasterCap', (s * 9.02, yy, 31.7), (0.5, 0.8, 0.45), 'gold', C2)
    # hanging brass lamps in the hall (two chains with bells) - simple visible glints
    for s in (-1, 1):
        for yy, zz in ((3.6, 19.5), (6.8, 21.5)):
            lathe_m('Sanctum_HangingLamp', [(0.04, zz + 3.6), (0.04, zz + 0.4), (0.36, zz + 0.3), (0.42, zz + 0.12), (0.25, zz)],
                    'brass', C2, center=(s * 7.2, yy, 0), seg=12, smooth=True)
            sphere_m('Sanctum_HangingFlame', (s * 7.2, yy, zz + 0.1), (0.12, 0.12, 0.24), 'flame', C2, su=8, sv=5)


# ============================================================================
# 8. LIGHTING, WORLD, CAMERAS, RENDER SETTINGS
# ============================================================================
def _look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def _add_light(name, kind, loc, target=None, energy=100.0, color=(1, 1, 1), size=1.0, radius=0.5, angle=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if kind == 'AREA':
        data.size = size
    if kind in ('POINT', 'SPOT'):
        data.shadow_soft_size = radius
    if kind == 'SUN' and angle is not None:
        data.angle = angle
    ob = bpy.data.objects.new(name, data)
    coll('Lights').objects.link(ob)
    ob.location = loc
    if target is not None:
        _look_at(ob, target)
    return ob


def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('Mushika_DuskSky')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); out.location = (500, 0)
    bg = nt.nodes.new('ShaderNodeBackground'); bg.location = (250, 0)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-700, 0)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-520, 0)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-340, 0)
    mr.inputs['From Min'].default_value = -0.08
    mr.inputs['From Max'].default_value = 0.62
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.location = (-120, 0)
    ramp = cr.color_ramp
    ramp.elements[0].position = 0.0
    ramp.elements[0].color = (*L.hex_rgb('#FFD3A2'), 1)
    ramp.elements[1].position = 1.0
    ramp.elements[1].color = (*L.hex_rgb('#1C3270'), 1)
    e = ramp.elements.new(0.22); e.color = (*L.hex_rgb('#F3A98B'), 1)
    e = ramp.elements.new(0.46); e.color = (*L.hex_rgb('#8C8EC0'), 1)
    e = ramp.elements.new(0.72); e.color = (*L.hex_rgb('#3B5394'), 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.5
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])


def setup_lights():
    # key sun from front-left, low golden-hour angle
    _add_light('Sun_Key', 'SUN', (-55, -85, 52), target=(0, 0, 16), energy=4.2, color=(1.0, 0.80, 0.60), angle=radians(1.6))
    # warm/cool fills
    _add_light('Area_Fill', 'AREA', (46, -58, 30), target=(0, 0, 22), energy=7500.0,
               color=(0.60, 0.74, 1.0), size=48.0)
    _add_light('Area_Rim', 'AREA', (30, 60, 42), target=(0, 10, 32), energy=9000.0,
               color=(1.0, 0.74, 0.52), size=34.0)
    _add_light('Area_FrontWarm', 'AREA', (-22, -62, 12), target=(0, -10, 14), energy=2600.0,
               color=(1.0, 0.72, 0.45), size=30.0)
    # interior sanctum lights (warm, dramatic)
    _add_light('Interior_Key', 'POINT', (0, 15.5, 10.8), energy=2600.0, color=(1.0, 0.66, 0.34), radius=1.6)
    _add_light('Interior_Low', 'POINT', (0, 17.5, 4.6), energy=1000.0, color=(1.0, 0.56, 0.28), radius=1.2)
    _add_light('Interior_Upper', 'POINT', (0, 16.8, 17.5), energy=900.0, color=(1.0, 0.72, 0.45), radius=1.2)
    # lamp towers + shrines + courtyard accents
    for s in (-1, 1):
        _add_light('Lamp_Tower_%s' % ('R' if s > 0 else 'L'), 'POINT', (s * 12.0, -13.2, FZ + 11.7), energy=230.0,
                   color=(1.0, 0.58, 0.26), radius=1.4)
        _add_light('Shrine_Light_%s' % ('R' if s > 0 else 'L'), 'POINT', (s * 23.5, -10.4, FZ + 4.2), energy=160.0,
                   color=(1.0, 0.62, 0.3), radius=0.8)
    _add_light('Court_Warm', 'POINT', (0, -11.5, FZ + 5.5), energy=260.0, color=(1.0, 0.68, 0.38), radius=5.0)
    _add_light('Gate_Warm', 'POINT', (0, -75.2, 18.5), energy=180.0, color=(1.0, 0.62, 0.32), radius=2.0)


def setup_cameras():
    C = 'Cameras'
    specs = [
        ('Camera_Hero', (-24, -140, 39), (0, -28, 21.0), 29.0),
        ('Camera_Facade', (-14, -46, 13.5), (0, 0, 24.5), 28.0),
        ('Camera_Idol', (-2.0, -17.5, 12.0), (0, 10.2, 13.0), 36.0),
        ('Camera_Drone', (-46, -52, 52), (0, -8, 14.0), 27.0),
        ('Camera_Court', (-6.2, -24.0, 8.3), (0.8, -8.8, 8.6), 33.0),
        ('Camera_Rose', (3.5, -27, 25.5), (0, -1, 31.0), 85.0),
        ('Camera_Tank', (-19, -98, 8.5), (0, -25, 22.0), 30.0),
        ('Camera_Back', (38, 58, 30), (0, 10, 24.0), 27.0),
    ]
    for name, loc, tgt, lens in specs:
        cam = bpy.data.cameras.new(name)
        cam.lens = lens
        cam.sensor_width = 36.0
        cam.clip_start = 0.1
        cam.clip_end = 1200.0
        ob = bpy.data.objects.new(name, cam)
        coll(C).objects.link(ob)
        ob.location = loc
        _look_at(ob, tgt)
    bpy.context.scene.camera = bpy.data.objects.get('Camera_Hero')


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type != 'CPU')
        sc.cycles.device = 'GPU'
    except Exception as ex:
        print('GPU setup failed, using CPU:', ex)
    sc.cycles.samples = 128
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 1000
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.1
    sc.render.fps = 24
    # EEVEE fallback settings (not used by default)
    sc.render.image_settings.color_mode = 'RGBA'


def build_all():
    reset_scene()
    build_materials()
    build_grounds()
    build_sanctum_shell()
    build_facade()
    build_dome()
    build_shikhara(-1)
    build_shikhara(1)
    build_wing(-1)
    build_wing(1)
    build_courtyard()
    build_gateway()
    build_gardens()
    build_pilgrims()
    IDOL.build_idol('Idol')
    setup_world()
    setup_lights()
    setup_cameras()
    setup_render()


def render_camera(cam_name, filepath, samples=None, res=(1600, 1000)):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[cam_name]
    if samples is not None:
        sc.cycles.samples = samples
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = filepath
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    import time
    t0 = time.time()
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    build_all()
    print('BUILD DONE in %.1fs, objects=%d, meshes=%d, materials=%d' % (
        time.time() - t0, len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials)))
    tri = 0
    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            me = ob.data
            tri += sum(max(1, len(p.vertices) - 2) for p in me.polygons)
    print('APPROX TRIANGLES (instanced-aware):', tri)
    blend_path = os.path.join(HERE, 'mushika_mandir.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print('SAVED', blend_path)
    if '--render-quick' in argv:
        out_dir = os.path.join(os.path.dirname(HERE), 'renders')
        os.makedirs(out_dir, exist_ok=True)
        for cam in ('Camera_Hero', 'Camera_Facade', 'Camera_Idol', 'Camera_Court'):
            render_camera(cam, os.path.join(out_dir, cam.replace('Camera_', 'quick_').lower() + '.png'), samples=28, res=(1150, 720))
    if '--render' in argv:
        out_dir = os.path.join(os.path.dirname(HERE), 'renders')
        os.makedirs(out_dir, exist_ok=True)
        for cam in ('Camera_Hero', 'Camera_Facade', 'Camera_Idol', 'Camera_Drone', 'Camera_Court', 'Camera_Rose', 'Camera_Tank'):
            render_camera(cam, os.path.join(out_dir, cam.replace('Camera_', '').lower() + '.png'), samples=160, res=(1800, 1125))
    print('ALL DONE in %.1fs' % (time.time() - t0))

