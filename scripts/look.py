"""Render finished pieces:  blender -b --python scripts/look.py -- 03_tall_tower front back close"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

import common as K

VIEWS = {"front": (-62, 16, 1.0, .5), "back": (122, 22, 1.0, .5), "close": (-58, 24, .5, .62), "low": (-75, 4, .55, .4),
         "under": (-60, -38, 1.0, .45)}

if __name__ == "__main__":
    name, *views = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="io_mesh_stl")
    K.setup_scene(32)
    ob = K.load(name)
    ob.data.materials.append(K.stone_material())
    d = ob.dimensions
    lo = [min(b[i] for b in ob.bound_box) for i in range(3)]
    for v in views or ["front", "back", "close"]:
        a, e, k, h = VIEWS[v]
        size = max(d.z * 1.1, (d.x ** 2 + d.y ** 2) ** .5) * 2.35
        K.shoot(f"{name}_{v}", (lo[0] + d.x / 2, lo[1] + d.y / 2, lo[2] + d.z * h), a, e, size * k)
