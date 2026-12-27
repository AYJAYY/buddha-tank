"""Printed islands with nothing under them, read from the real toolpath.

python scripts/floating.py file.stl [preset] [key=value ...]     (key=value overrides a slicer setting)
"""
import os
import re
import sys

import numpy as np

from slicer import TMP, slice_stl

H = .1          # raster size (mm)


def layers(path):
    kind, x, y, z, w, out, on = "", 0., 0., 0., .42, {}, True
    for l in open(path, errors="replace"):
        if l.startswith(";TYPE:"):
            kind = l[6:].strip()
            on = not kind.startswith(("Skirt", "Support", "Custom"))
        elif l.startswith(";Z:"):
            z = float(l[3:])
        elif l.startswith(";WIDTH:"):
            w = float(l[7:])
        elif l.startswith("G1"):
            mx, my, e = (re.search(p, l) for p in (r" X([-\d.]+)", r" Y([-\d.]+)", r" E([-\d.]+)"))
            nx, ny = float(mx[1]) if mx else x, float(my[1]) if my else y
            if on and e and float(e[1]) > 0 and (nx != x or ny != y):
                out.setdefault(z, []).append((x, y, nx, ny, w, kind))
            x, y = nx, ny
    return out


def islands(g):
    """Connected patches of a raster layer, as lists of (row, start, end) runs."""
    root, runs, last = [], [], []

    def find(a):
        while root[a] != a:
            root[a] = root[root[a]]
            a = root[a]
        return a
    for r in np.nonzero(g.any(1))[0]:
        e = np.flatnonzero(np.diff(np.concatenate([[0], g[r].astype(np.int8), [0]])))
        now = []
        for a, b in zip(e[::2], e[1::2]):
            k = len(root)
            root.append(k)
            runs.append((r, a, b))
            for q, c, d in last:
                if q == r - 1 and c <= b and a <= d:
                    root[find(k)] = find(runs.index((q, c, d), max(0, k - 400)))
            now.append((r, a, b))
        last = now
    out = {}
    for k, t in enumerate(runs):
        out.setdefault(find(k), []).append(t)
    return list(out.values())


def scan(path):
    """(height, area, x, y, share supported) for every island that rests on less than a fifth of itself."""
    L = layers(path)
    P = np.array([s[:4] for v in L.values() for s in v])
    lo = np.minimum(P[:, :2].min(0), P[:, 2:].min(0)) - 2
    hi = np.maximum(P[:, :2].max(0), P[:, 2:].max(0)) + 2
    c, n = (lo + hi) / 2, np.ceil((hi - lo) / H).astype(int)
    prev, found = None, []
    for z in sorted(L):
        g = np.zeros(n, bool)
        for x0, y0, x1, y1, w, _kind in L[z]:
            t = np.linspace(0, 1, max(2, int(np.hypot(x1 - x0, y1 - y0) / .05)))
            q = ((np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t], 1) - lo) / H).astype(int)
            r = int(round(w / 2 / H))
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if a * a + b * b <= r * r + 1:
                        g[q[:, 0] + a, q[:, 1] + b] = True
        if prev is not None:
            for runs in islands(g):
                area = sum(b - a for _, a, b in runs)
                held = sum(prev[r, a:b].sum() for r, a, b in runs) / area
                if held < .2:
                    m = np.mean([(r, (a + b) / 2) for r, a, b in runs], 0) * H + lo - c
                    found.append((z, area * H * H, *m, held))
        prev = g
    return found


def check(stl, preset="proper", **over):
    keep = os.path.join(TMP, f"float_{os.path.basename(stl)}_{preset}_{os.getpid()}.gcode")
    slice_stl(stl, preset, keep=keep, **{"support_material": "0", **over})
    r = scan(keep)
    os.remove(keep)
    return r


if __name__ == "__main__":
    stl, preset = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "proper"
    r = check(stl, preset, **dict(a.split("=", 1) for a in sys.argv[3:]))
    print(f"{os.path.basename(stl)} {preset}: {len(r)} floating islands")
    for z, a, x, y, h in r[:25]:
        print(f"  z {z:.2f}  {a:.2f} mm2 at ({x:.1f},{y:.1f}), {h:.0%} supported")
