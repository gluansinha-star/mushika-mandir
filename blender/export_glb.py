"""Export a web-optimised GLB from the Mushika Mandir .blend.

- Joins all static geometry into one mesh (glTF splits primitives per material),
  leaving animated objects (water, flags, floating diyas) as separate nodes.
- Raw GLB is written to build/mushika-raw.glb, then compressed with glTF-Transform.
"""
import bpy
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLEND = os.path.join(HERE, 'mushika_mandir.blend')
RAW = os.path.join(ROOT, 'build', 'mushika-raw.glb')

KEEP_SEPARATE = ('Water', 'Flag_', 'Floating_Diya')


def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    # remove lights, cameras, empties
    for ob in list(bpy.data.objects):
        if ob.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(ob, do_unlink=True)
    static, separate = [], []
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        if any(ob.name.startswith(p) for p in KEEP_SEPARATE):
            separate.append(ob)
        else:
            static.append(ob)
    print('STATIC', len(static), 'SEPARATE', [o.name for o in separate])

    # Join static geometry. Use an identity-transform dummy so the result is world-space.
    bpy.ops.object.select_all(action='DESELECT')
    for ob in static:
        ob.select_set(True)
    # make sure the active object's data is baked in world space after join
    bpy.context.view_layer.objects.active = static[0]
    bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    merged.name = 'Mushika_Mandir_Static'
    merged.data.name = 'Mushika_Mandir_Static'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # ensure separate objects keep transforms and have clean names
    for ob in separate:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = merged
    merged.select_set(True)

    os.makedirs(os.path.dirname(RAW), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=RAW,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_extras=False,
        export_texcoords=False,
        export_normals=True,
        export_tangents=False,
        export_materials='EXPORT',
        export_skins=False,
        export_morph=False,
    )
    print('EXPORTED RAW', RAW, os.path.getsize(RAW) / 1e6, 'MB in %.1fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
