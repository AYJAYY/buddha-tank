"""Show where a slicer adds support: contact height per 3 mm column. python scripts/where.py file.stl [threshold] [preset]"""
import os
import re
import sys
from collections import defaultdict

import numpy as np

from slicer import TMP, slice_stl

stl, thr, preset = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "30", sys.argv[3] if len(sys.argv) > 3 else "proper"
keep = os.path.join(TMP, f"where_{os.path.basename(stl)}_{thr}_{preset}.gcode")
r = slice_stl(stl, preset, keep=keep, support_material_threshold=thr)
kind, z, x, y, col, vol = "", 0, 0, 0, {}, defaultdict(float)
xs, pts = [], []
for line in open(keep, encoding="utf8", errors="replace"):
    if line.startswith(";TYPE:"):
        kind = line[6:].strip()
    elif line.startswith(";Z:"):
        z = float(line[3:])
    elif line.startswith("G1") and " X" in line:
        x = float(re.search(r"X([-\d.]+)", line)[1])
        y = float(re.search(r"Y([-\d.]+)", line)[1]) if " Y" in line else y
        if " E" in line and kind and kind != "Custom":
            (pts if kind.startswith("Support") else xs).append((x, y, z))
xs = np.array(xs)
c = (xs[:, :2].min(0) + xs[:, :2].max(0)) / 2
for px, py, pz in pts:
    k = (round((px - c[0]) / 3) * 3, round((py - c[1]) / 3) * 3)
    col[k] = max(col.get(k, 0), pz)
    vol[k] += 1
print(os.path.basename(stl), thr, preset, f"{r['support_g']:.2f} g")
for k, v in sorted(col.items(), key=lambda t: -t[1])[:28]:
    print(f"  ({k[0]:.0f},{k[1]:.0f}) top z {v:.1f}", end=";")
print()
os.remove(keep)
