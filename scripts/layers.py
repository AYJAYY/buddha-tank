"""Render the real sliced toolpath:  blender -b --python scripts/layers.py -- name file.gcode"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import common as K

name, path = sys.argv[sys.argv.index("--") + 1:]
kind, x, y, z, seg = "", 0., 0., 0., []
for l in open(path, errors="replace"):
    if l.startswith(";TYPE:"):
        kind = l[6:].strip()
    elif l.startswith(";Z:"):
        z = float(l[3:])
    elif l.startswith("G1"):
        mx, my, e = (re.search(p, l) for p in (r"X([-\d.]+)", r"Y([-\d.]+)", r" E([\d.]+)"))
        nx, ny = float(mx[1]) if mx else x, float(my[1]) if my else y
        if e and (mx or my) and kind in ("External perimeter", "Overhang perimeter", "Top solid infill", "Support material"):
            seg.append((x, y, nx, ny, z))
        x, y = nx, ny
s = np.array(seg)
a, b = s[:, :2], s[:, 2:4]
c = (np.minimum(a, b).min(0) + np.maximum(a, b).max(0)) / 2
a, b, d = a - c, b - c, b - a
L = np.linalg.norm(d, axis=1)
ok = L > 1e-4
a, b, d, zz = a[ok], b[ok], d[ok] / L[ok][:, None], s[ok, 4]
nrm = np.stack([-d[:, 1], d[:, 0]], 1)
ring = [(-.22, -.1), (-.13, 0), (.13, 0), (.22, -.1), (.13, -.2), (-.13, -.2)]
V = np.concatenate([np.column_stack([p + nrm * w, zz + h]) for p in (a, b) for w, h in ring])
n, i = len(a), np.arange(len(a))
F = np.concatenate([np.stack([j * n + i, (j + 1) % 6 * n + i, ((j + 1) % 6 + 6) * n + i, (j + 6) * n + i], 1) for j in range(6)])
bpy.ops.wm.read_factory_settings(use_empty=True)
K.setup_scene(24)
me = bpy.data.meshes.new(name)
me.vertices.add(len(V))
me.vertices.foreach_set("co", V.astype(np.float32).ravel())
me.loops.add(F.size)
me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
me.polygons.add(len(F))
me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
me.polygons.foreach_set("loop_total", np.full(len(F), 4, np.int32))
me.update(calc_edges=True)
ob = bpy.data.objects.new(name, me)
bpy.context.collection.objects.link(ob)
me.materials.append(K.stone_material())
dim = V.max(0) - V.min(0)
size = max(dim[2] * 1.1, np.hypot(dim[0], dim[1])) * 2.35
K.shoot(name + "_as_printed", (0, 0, float(dim[2]) / 2), -62, 16, float(size))
