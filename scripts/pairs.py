"""Check that each large centrepiece is still the same design as its small version.
python scripts/pairs.py [01 14 15]

Looks at both from the front, back, left and right, with the large one shrunk back, and compares how deep each surface sits.
Hollows and slits differ on purpose: insides are out of sight, and differences narrower than a slit are ignored.
"""
import glob
import os
import sys

import numpy as np

from hang import load
from solid import LARGE

STL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stl")
STEP, DEPTH, WIDE = .5, .2, 5       # mm between samples, depth difference in mm that counts, width in samples it must exceed
FAR, FOOT = 200., 6.


def views(m, box):
    """Depth maps (left, right, front, back), each indexed by height and position."""
    zs = np.arange(box[2] + STEP / 2, box[5], STEP)
    grid = [np.arange(box[a] + STEP / 2 + .013, box[a + 3], STEP) for a in (0, 1)]
    out = [np.full((len(zs), len(grid[1 - a])), FAR * s) for a in (0, 1) for s in (1, -1)]
    for k, z in enumerate(zs):
        loops = [np.asarray(p) for p in m.slice(float(z)).to_polygons()]
        if not loops:
            continue
        A, B = np.concatenate(loops), np.concatenate([np.roll(p, -1, 0) for p in loops])
        for a in (0, 1):                                    # looking along x, then along y
            o, g = 1 - a, grid[1 - a]
            i0, i1 = np.searchsorted(g, np.minimum(A[:, o], B[:, o])), np.searchsorted(g, np.maximum(A[:, o], B[:, o]))
            n = i1 - i0
            e = np.repeat(np.arange(len(A)), n)
            r = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + i0[e]
            hit = A[e, a] + (g[r] - A[e, o]) / (B[e, o] - A[e, o]) * (B[e, a] - A[e, a])
            np.minimum.at(out[2 * a][k], r, hit)
            np.maximum.at(out[2 * a + 1][k], r, hit)
    return zs, [grid[1], grid[1], grid[0], grid[0]], out


def compare(n):
    k = LARGE[n]
    a, b = (load(glob.glob(os.path.join(STL, p + "_*.stl"))[0]) for p in (n, n + "L"))
    b = b.scale((1 / k,) * 3)
    A, B = a.bounding_box(), b.bounding_box()
    size = max(abs(p - q) for p, q in zip(A, B))
    bad = [f"overall size differs by {size:.2f} mm"] if size > .15 else []
    zs, across, va = views(a, A)
    _, _, vb = views(b, A)
    for side, g, p, q in zip(("left", "right", "front", "back"), across, va, vb):
        d = np.abs(p - q) > DEPTH
        solid = np.lib.stride_tricks.sliding_window_view(d, (WIDE, WIDE)).all((2, 3))
        foot = np.lib.stride_tricks.sliding_window_view(d, (WIDE, 2 * WIDE)).all((2, 3))
        n6 = int(FOOT / STEP)                               # drain slits sit side by side along the foot
        solid[:n6] = np.pad(foot, ((0, 0), (0, WIDE)))[:n6]
        if solid.sum() > 3:
            i, j = np.argwhere(solid)[0]
            bad.append(f"{side}: {solid.sum() * STEP ** 2:.0f} mm2 differs, first at height {zs[i]:.0f}, across {g[j]:.0f}")
    print(f"{'DIFFERENT' if bad else 'same design'}: {n} and {n}L (x{k})", *bad, sep="\n   ")
    return not bad


if __name__ == "__main__":
    sys.exit(0 if all([compare(n) for n in sys.argv[1:] or LARGE]) else 1)
