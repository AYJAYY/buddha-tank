"""Piece 16: Bayon face tower, a centrepiece made to be painted.

Four calm faces look out from a tower that rises from a lotus plinth and a coiled naga to a lotus crown.
Every colour area is bounded by a step or a groove. Sculpted as distance fields like the Buddha, whose face it shares.
By symmetry only the quarter x > 0, y > 0 is computed.
"""
import math
import numpy as np
from solid import JoinType, cut, foot, slit, stack, whole
from buddha import ball, even, face, groove, join, limb, mesh, printable, smooth, soften

CHIN, KX, KZ = 48.0, 3.55, 3.45          # where the faces start, and how much larger they are than the Buddha's
HOOD = (np.linspace(0, 20, 81), np.convolve(np.pad(np.interp(np.linspace(0, 20, 81), [0, 3, 7, 11, 14, 17, 18.5, 20], [3.0, 2.8, 4.4, 6.3, 6.1, 4.0, 2.6, 1.6]), 5, "edge"), np.ones(11) / 11, "valid"))
AREAS = ["plinth", "petals", "naga", "stone", "gold", "crown", "bud"]


def rounded(t, R, n):
    """Half depth of a rounded square at a distance t along its side."""
    return np.maximum(R ** n - np.minimum(t, R) ** n, 0) ** (1 / n)


def slab(z, a, b):
    return np.maximum(a - z, z - b)


def petal(u, v, wide, tip=.55):
    """Signed distance-like value inside an upright pointed petal: u across, v from 0 at the foot to 1 at the tip."""
    half = wide * np.where(v < tip, 1 - .12 * ((tip - v) / tip) ** 2, np.maximum(0, 1 - np.maximum(0, (v - tip) / (1 - tip)) ** 1.8))
    return half - np.abs(u)


def plinth(t, d, z):
    foot = np.maximum(d - rounded(t, 46, 9), slab(z, -3, 7))
    step = np.maximum(d - rounded(t, 43.6, 9), slab(z, -3, 10))
    core = np.maximum(d - rounded(t, 39.5, 8), slab(z, -3, 27.5))
    lip = np.maximum(d - rounded(t, 41.6, 8), slab(z, 24.6, 28))
    return np.minimum(np.minimum(foot, step), np.minimum(core, lip))


def petals(t, d, z):
    u = (t + 7.3) % 14.6 - 7.3
    v = (z - 9.5) / 14.6
    e = petal(u, v, 6.9)
    lift = 1.9 * smooth(0, .9, e) - .75 * smooth(1.5, 2.2, e)            # a raised rim round a flat centre
    return np.maximum(np.maximum(d - rounded(t, 39.4, 8) - lift - .9 * (1 - v), slab(z, 9, 24.4)), .15 - e)


def coil(t, d, z):
    out = None
    for zc, R, half in ((32.4, 38.5, 5.2), (40.6, 35.5, 4.6)):
        v = np.clip((z - zc) / half, -1, 1)
        s = np.arctan2(t, d) / (math.pi / 4) * 6                          # scales along the body
        lat = np.minimum(np.abs((s + v * .75 + .5) % 1 - .5), np.abs((s - v * .75 + .5) % 1 - .5)) * 5.4
        c = d - rounded(t, R, 4) - 3.6 * (np.sqrt(1 - v * v) - 1) + .7 * groove(lat, .6) * smooth(1, .8, np.abs(v))
        c = np.maximum(c * .8, np.abs(z - zc) - half)
        out = c if out is None else np.minimum(out, c)
    return out


def cobra(x, y, z):
    """A cobra rearing up against each corner, its hood spread. Worked out at 1/1.8 size: u across, o outward, w up."""
    k = 1.8
    u, o, w = np.abs(x - y) / 2 ** .5 / k, (x + y) / 2 ** .5 / k, (z - 37) / k
    front = np.interp(w, [0, 5, 12, 20], [24.2, 23.2, 22.6, 23.0])                            # the chest leans back, the head comes forward
    half = np.interp(w, HOOD[0], HOOD[1])
    side = (u - half) * .8
    bulge = 1.5 * np.sqrt(np.maximum(0, 1 - np.minimum(u / np.maximum(half, .1), 1) ** 2))
    rim = .5 * smooth(-1.5, -.9, side) - .35 * groove(side + 1.75, .4)
    belly = smooth(1.95, 1.6, u)
    skin = front + bulge + .035 * u * u + rim * (1 - belly) + belly * (.55 - .5 * groove((w % 1.9) - .95, .36)) * smooth(16.5, 15.5, w)
    mark = np.sqrt(((u - 3.5) / .85) ** 2 + ((w - 12.2) / 1.5) ** 2)
    skin = skin + .5 * smooth(1.15, .85, mark)
    f = np.maximum(np.maximum(side, o - skin), np.maximum(-w, np.maximum(w - 19.4, 15 - o)))
    head = join(ball((u, o, w), (0, 23.8, 18.6), (2.7, 3.3, 2.3)), ball((u, o, w), (0, 26.6, 18.0), (1.9, 2.6, 1.6)), 1.6)
    head = join(head, limb((u, o, w), (0, 21.6, 11.2), (0, 26.6, 17.4), 1.7, 1.35), 1.0)     # sloping throat, which also holds the head up in print
    head = np.minimum(head, ball((u, o, w), (2.0, 25.6, 19.5), (.85, 1.0, .85)))
    head = head + .3 * groove(w - 17.5 + .1 * (o - 27), .3) * smooth(25.2, 26.2, o)          # mouth line
    return join(f, head, .8) * k


def stone(t, d, z):
    """The faces and the tower behind them."""
    p, q = t / KX, (z - CHIN) / KZ
    wide = np.interp(z, [40, 46, 56, 70, 90, 110], [19, 21.5, 25.5, 28, 28, 27])
    deep = np.interp(z, [40, 44, 50, 58, 70, 84, 96, 110], [14.2, 16.6, 18.6, 19.6, 20, 20, 19.2, 18])
    plain = 14.5 + deep * np.sqrt(np.maximum(0, 1 - np.minimum(t / wide, 1) ** 2.15))
    look = plain + KZ * face(p, np.clip(q, -3, 15)) * (1 - smooth(5.0, 6.6, p)) * smooth(-1.2, .2, q)
    f = (d - look) * .8
    f = np.minimum(f, d - rounded(t, 27, 5))                             # wall in the corners
    # ears with long lobes
    a = (np.sqrt(((t - 23.4) / 3.6) ** 2 + ((z - 78) / 9.5) ** 2) - 1) * 3.6
    b = (np.sqrt(((t - 22.9) / 2.7) ** 2 + ((z - 62) / 13) ** 2) - 1) * 2.7
    plan = join(a, b, 1.5)
    dent = np.minimum((np.sqrt(((t - 23.6) / 1.7) ** 2 + ((z - 78.6) / 6) ** 2) - 1) * 1.7, (np.sqrt(((t - 22.9) / 1.0) ** 2 + ((z - 60) / 6.5) ** 2) - 1) * 1.0)
    ear = np.maximum(d - 28.6 + 1.3 * smooth(.3, -.5, dent) + .25 * np.maximum(0, plan + 1.2) ** 2, plan)
    f = join(f, ear, .5)
    return np.maximum(f, slab(z, 30, 103))


def gold(t, d, z):
    """Diadem with a row of beads and a jewelled crest over each face, and the earrings."""
    low = 95.5 - 5.5 * (t / 27) ** 2
    R = rounded(t, 34.6, 3.2)
    band = np.maximum(d - R, np.maximum(low - z, z - 107))
    edge = 1.0 * smooth(1.0, .5, np.abs(z - low - 1.4)) + 1.0 * smooth(1.0, .5, np.abs(z - 105.8))
    s = np.arctan2(t, d) / (math.pi / 4) * 4
    bead = np.sqrt((((s + .5) % 1 - .5) * 6.6) ** 2 + (z - 101.4 + 2.4 * (t / 27) ** 2) ** 2)
    band = np.minimum(band, np.maximum(d - R - edge - 1.7 * np.sqrt(np.maximum(0, 1 - (bead / 2.5) ** 2)), np.maximum(low - z, z - 107)))
    v = (z - 99) / 24
    e = petal(t, v, 9.5, .4)
    lift = 2.6 * smooth(0, 1.0, e) - 1.1 * smooth(1.8, 2.6, e) + 2.4 * np.sqrt(np.maximum(0, 1 - (t / 2.7) ** 2 - ((z - 108) / 4.4) ** 2))
    crest = np.maximum(np.maximum(d - 32.6 - lift + .2 * np.maximum(0, z - 104), slab(z, 98, 123)), .1 - e)
    ring = np.sqrt((t - 22.9) ** 2 + (z - 51.5) ** 2 + ((d - 27.5) * .9) ** 2) - 3.5
    return np.minimum(np.minimum(band, crest), ring)


TIERS = ((104, 23, 30.6, 16), (119, 20, 25.6, 16), (132, 18, 20.2, 12), (144, 16, 14.8, 12), (154.5, 10, 10.4, 8))        # foot, height, radius, petals


def crown(x, y, z):
    rho, th = np.hypot(x, y), np.arctan2(y, x)
    f = np.maximum(rho - np.interp(z, [100, 108, 122, 134, 146, 157, 162], [28, 28, 22.6, 17.4, 12, 7.8, 7]), slab(z, 100, 163))
    for i, (z0, high, R, n) in enumerate(TIERS):
        v = (z - z0) / high
        pitch = 2 * math.pi / n
        for turn, back in ((0, 0.), (.5, 1.3)):
            u = ((th + turn * pitch + (i % 2) * pitch / 2) % pitch - pitch / 2) * R
            e = petal(u, v, R * pitch / 2 * .97, .45)
            out = R * (1 - .2 * np.clip(v, 0, 1.2) ** 2) - back - .8 * smooth(1.1, 1.8, e) + .55 * smooth(.75, .2, np.abs(u))
            f = np.minimum(f, np.maximum(np.maximum((rho - out) * .95, slab(z, z0, z0 + high)), .1 - e))
    return f


def bud(x, y, z):
    rho, th = np.hypot(x, y), np.arctan2(y, x)
    r = np.interp(z, [160, 164.5, 165.8, 168, 170.5, 173, 176, 178.6, 180], [5.4, 5.2, 6.2, 7.5, 7.4, 5.8, 3.6, 2.0, 1.3])
    return np.maximum((rho - r * (1 - .05 * (1 + np.cos(8 * th)) * smooth(164, 167, z) * smooth(179, 174, z))) * .85, slab(z, 160, 180))


def parts(x, y, z):
    t, d = np.minimum(x, y), np.maximum(x, y)
    return [plinth(t, d, z), petals(t, d, z), np.minimum(coil(t, d, z), cobra(x, y, z)), stone(t, d, z), gold(t, d, z), crown(x, y, z), bud(x, y, z)]


def tower(h=.35):
    """The whole tower, still solid."""
    half, zs = np.arange(h / 2, 53, h, dtype=np.float32), np.arange(-2, 182, h, dtype=np.float32)
    Q = np.empty((len(half), len(half), len(zs)), np.float32)
    for k in range(0, len(zs), 40):
        P = np.meshgrid(half, half, zs[k:k + 40], indexing="ij", sparse=True)
        Q[:, :, k:k + 40] = np.minimum.reduce(np.broadcast_arrays(*parts(*P)))
    F = np.concatenate([Q[::-1], Q], 0)
    F = np.concatenate([F[:, ::-1], F], 1)
    F = even(F, h).astype(np.float32)
    printable(F, h, 1.0)
    F = np.maximum(soften(F, 1), -zs[None, None, :])
    ax = np.concatenate([-half[::-1], half])
    return mesh(F, [ax, ax, zs], h, "bayon")


def chamber(body, wall=1.26, k_in=.85, n=300, dz=.5):
    """One smooth chamber inside the tower, open below. Its ceilings rise at 40 degrees or more, like the zen towers'."""
    top = body.bounding_box()[5]
    zs = np.arange(0, top - 1.5, dz)
    a = 2 * np.pi * np.arange(n) / n
    ray = np.stack([np.cos(a), np.sin(a)], 1)
    r = np.zeros((len(zs), n))
    for k, z in enumerate(zs):
        inner = body.slice(float(z) + .01).offset(-wall, JoinType.Round)
        for q in inner.to_polygons():
            q = np.asarray(q)
            e = np.roll(q, -1, 0) - q
            den = ray[:, None, 0] * e[None, :, 1] - ray[:, None, 1] * e[None, :, 0]
            den = np.where(np.abs(den) < 1e-9, 1e-9, den)
            t = (q[None, :, 0] * e[None, :, 1] - q[None, :, 1] * e[None, :, 0]) / den
            v = (q[None, :, 0] * ray[:, None, 1] - q[None, :, 1] * ray[:, None, 0]) / den
            hit = np.where((v >= 0) & (v < 1) & (t > 0), t, np.inf).min(1)              # the first wall met from the middle
            r[k] = np.maximum(r[k], np.where(np.isfinite(hit), hit, 0))
    m = max(1, round(1.0 / dz))
    r = np.minimum.reduce([r[np.clip(np.arange(len(zs)) + j, 0, len(zs) - 1)] for j in range(-m, m + 1)])     # keep floors and roofs thick
    r = np.minimum.reduce([np.roll(r, j, 1) for j in (-1, 0, 1)])
    r[zs > 156] = 0                                                                     # the bud stays solid
    for k in range(len(zs) - 2, -1, -1):
        r[k] = np.minimum(r[k], r[k + 1] + dz / k_in)
    last = int(np.nonzero(r.min(1) > 1.2)[0][-1])
    tip = float(r[last].max())
    return stack([(-1, ray * r[0][:, None])] + [(z, ray * q[:, None]) for z, q in zip(zs[:last + 1], r) if z > 0]
                 + [(zs[last] + tip * k_in, ray * .005)]).simplify(.01), zs[last]


def bayon_tower(h=.35):
    body = tower(h).simplify(.02)
    inside, high = chamber(body)
    inside = inside - foot(body, 8)                         # without it the tower stands on four thin strips
    # wide enough to stay open under a coat of epoxy, too narrow for a fish: an air slot at the back of the crown, water slots in the foot
    slots = [slit((0, 0, high - 7.5), "y", 60, 3.0, 8.5)] + [slit((x, 0, 1.6), "y", 60, 3.0, 5.6) for x in (-22, 22)]
    slots += [slit((0, 0, 1.6), "x", s * 60, 3.0, 5.6) for s in (-1, 1)]
    return [("16_bayon_tower", whole(cut(body, inside, slots), "bayon"), [])]


if __name__ == "__main__":
    import sys
    import time
    from solid import write_stl
    t0 = time.time()
    q = .6 if "draft" in sys.argv else .35
    m = bayon_tower(q)[0][1] if "hollow" in sys.argv else tower(q)
    print(m.status(), m.num_tri(), [round(v, 1) for v in m.bounding_box()], len(m.decompose()), round(time.time() - t0, 1), "s")
    write_stl(m, sys.argv[1])
