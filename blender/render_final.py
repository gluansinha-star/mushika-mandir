"""Render final Cycles previews from the saved Mushika Mandir .blend.

Usage:
  blender -b blender/mushika_mandir.blend --python blender/render_final.py -- [--quick] [Camera_Names...]
"""
import bpy
import os
import sys
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'renders')
os.makedirs(OUT, exist_ok=True)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
quick = '--quick' in argv
names = [a for a in argv if not a.startswith('--')]
all_cams = ['Camera_Hero', 'Camera_Facade', 'Camera_Idol', 'Camera_Drone', 'Camera_Court', 'Camera_Tank', 'Camera_Back', 'Camera_Rose']
if not names:
    names = all_cams if not quick else ['Camera_Hero']

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type != 'CPU')
sc.cycles.device = 'GPU'
sc.cycles.use_denoising = True
sc.cycles.samples = 36 if quick else 72
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03 if not quick else 0.02
sc.render.resolution_x = 1250 if quick else 1600
sc.render.resolution_y = 780 if quick else 1000
sc.render.resolution_percentage = 100
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.view_settings.exposure = 0.15

for name in names:
    cam = bpy.data.objects.get(name)
    if cam is None:
        print('MISSING CAMERA', name)
        continue
    sc.camera = cam
    t0 = time.time()
    suffix = '_quick' if quick else ''
    sc.render.filepath = os.path.join(OUT, 'mushika_' + name.replace('Camera_', '').lower() + suffix + '.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', name, '->', sc.render.filepath, 'in %.1fs' % (time.time() - t0))
