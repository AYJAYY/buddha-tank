"""Print time by height band and feature. python scripts/profile_time.py file.stl [band mm]"""
import os
import re
import sys
from collections import defaultdict

from slicer import TMP, slice_stl

stl, band = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 8
f = os.path.join(TMP, "prof_" + os.path.basename(stl) + ".gcode")
r = slice_stl(stl, "proper", keep=f)
k, F, x, y, z = "", 0, 0, 0, 0
T, n, L = defaultdict(lambda: defaultdict(float)), defaultdict(set), defaultdict(float)
for l in open(f, errors="replace"):
    if l.startswith(";TYPE:"):
        k = l[6:].strip()
    elif l.startswith(";Z:"):
        z = float(l[3:])
    elif l.startswith("G1"):
        m = re.search(r"F([\d.]+)", l)
        F = float(m[1]) / 60 if m else F
        mx, my = re.search(r"X([-\d.]+)", l), re.search(r"Y([-\d.]+)", l)
        nx, ny = float(mx[1]) if mx else x, float(my[1]) if my else y
        d = ((nx - x) ** 2 + (ny - y) ** 2) ** .5
        x, y = nx, ny
        b = int(z // band)
        n[b].add(z)
        if F:
            T[b][k if " E" in l else "travel"] += d / F
            if " E" in l:
                L[b] += d
print(os.path.basename(stl), f"{r['hours']:.2f} h")
for b in sorted(T):
    top = sorted(T[b].items(), key=lambda t: -t[1])[:6]
    print(f" z {b * band:3.0f}: {sum(T[b].values()) / 60:5.1f} min, {L[b] / len(n[b]):5.0f} mm/layer |", ", ".join(f"{a} {t / 60:.1f}" for a, t in top))
os.remove(f)
