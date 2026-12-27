"""List spots in a finished STL that start in mid-air or step out too fast, straight from the layers.
python scripts/hang.py file.stl"""
import sys

import numpy as np

from solid import JoinType, Manifold, Mesh


def load(path):
    raw = np.fromfile(path, dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")], offset=84)
    v, idx = np.unique(raw["v"].reshape(-1, 3), axis=0, return_inverse=True)
    return Manifold(Mesh(vert_properties=v.astype(np.float32), tri_verts=idx.reshape(-1, 3).astype(np.uint32)))


if __name__ == "__main__":
    m = load(sys.argv[1])
    print(sys.argv[1], m.status(), m.num_tri())
    dz, prev, n = .2, None, 0
    for k in range(int(m.bounding_box()[5] / dz)):
        c = m.slice((k + .5) * dz)
        if prev is not None:
            bad = c - prev.offset(.2, JoinType.Round, 2, 16)
            for p in bad.decompose():
                if p.area() < .004:
                    continue
                b = p.bounds()
                n += 1
                if n < 16:
                    print(f"  z {k * dz:.1f}: {p.area():.3f} mm2 at ({(b[0] + b[2]) / 2:.1f},{(b[1] + b[3]) / 2:.1f}) size {b[2] - b[0]:.2f} x {b[3] - b[1]:.2f}")
        prev = c
    print("  total spots", n)
