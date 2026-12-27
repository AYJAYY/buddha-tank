"""Picture of horizontal slices of a piece: python scripts/section.py 3 out.png z1 z2 ..."""
import struct
import sys
import zlib

import numpy as np

import verify

k, out, zs = sys.argv[1], sys.argv[2], [float(a) for a in sys.argv[3:]]
idx = 0
if ":" in k:
    k, idx = k.split(":")
name, m, _ = verify.pieces()[k]()[int(idx)]
m = m.translate((0, 0, -m.bounding_box()[2]))
b, h, tiles = m.bounding_box(), .12, []
for z in zs:
    x, y = np.arange(b[0] - 1, b[3] + 1, h), np.arange(b[4] + 1, b[1] - 1, -h)
    P = m.slice(z)
    par = np.zeros((len(y), len(x) + 1), int)
    for q in P.to_polygons():
        q = np.asarray(q)
        for a, c in zip(q, np.roll(q, -1, 0)):
            r = np.nonzero((y > min(a[1], c[1])) & (y <= max(a[1], c[1])))[0]
            if len(r):
                np.add.at(par, (r, np.searchsorted(x, a[0] + (y[r] - a[1]) / (c[1] - a[1]) * (c[0] - a[0]))), 1)
    img = np.where(np.cumsum(par, 1)[:, :-1] % 2, 235, 40).astype(np.uint8)
    img[:, -2:] = 120
    img[-2:] = 120
    tiles.append(img)
    print(f"z {z}: area {P.area():.0f} mm2 -> about {P.area() / .41:.0f} mm of line, outline length "
          f"{sum(np.linalg.norm(np.roll(np.asarray(q), -1, 0) - np.asarray(q), axis=1).sum() for q in P.to_polygons()):.0f} mm")
n = min(3, len(tiles))
while len(tiles) % n:
    tiles.append(np.full_like(tiles[0], 40))
img = np.concatenate([np.concatenate(tiles[i:i + n], 1) for i in range(0, len(tiles), n)], 0)
raw = b"".join(b"\0" + r.tobytes() for r in img)


def chunk(t, d):
    return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))


open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", img.shape[1], img.shape[0], 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
