"""Piece 14: Buddha sheltered by the naga. Smooth carved stone, so it is sculpted as distance fields (negative inside).

Front is -y. The head is drawn with its chin at z = 0.
"""
import math
import numpy as np
from field import Field
from solid import Manifold, Mesh, box, hollow, light, sizes, stout, underfill, whole

STEEP = 1.0        # how far a surface may step outward per mm of height; the owner's support setting allows 1.7


# ---------- distance field tools ----------
def smooth(a, b, x):
    """Soft step from 0 at a to 1 at b (a may be the larger)."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ball(P, c, r):
    """Ellipsoid."""
    q = [(p - k) for p, k in zip(P, c)]
    k0 = np.sqrt(sum((a / s) ** 2 for a, s in zip(q, r)))
    k1 = np.sqrt(sum((a / s ** 2) ** 2 for a, s in zip(q, r)))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def limb(P, a, b, ra, rb):
    """Tapered round limb from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip(sum((p - k) * e for p, k, e in zip(P, a, d)) / (d @ d), 0, 1)
    return np.sqrt(sum((p - k - t * e) ** 2 for p, k, e in zip(P, a, d))) - (ra + (rb - ra) * t)


def join(a, b, k):
    """Union with a soft blend of size k."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def dome(u, v):
    return np.sqrt(np.maximum(0, 1 - u * u - v * v))


def groove(d, w):
    return np.maximum(0, 1 - (d / w) ** 2)


def _slid(A, dx, dy):
    """A layer moved by a fraction of a cell."""
    for ax, d in ((0, dx), (1, dy)):
        n = math.floor(d)
        A = np.roll(A, n, ax) * (1 - d + n) + np.roll(A, n + 1, ax) * (d - n) if d else A
    return A


def printable(F, h, steep=STEEP):
    """Top down: put material under anything that steps outward too fast from one layer to the next."""
    ways = [(steep * math.cos(a), steep * math.sin(a)) for a in np.arange(8) * math.pi / 4]
    ways = [(round(x, 6), round(y, 6)) for x, y in ways]
    for k in range(F.shape[2] - 1, 0, -1):
        top = F[:, :, k]
        if (top < 0).any():
            F[:, :, k - 1] = np.minimum(F[:, :, k - 1], np.maximum.reduce([top] + [_slid(top, *w) for w in ways]))


# ---------- head ----------
_bx = np.linspace(0, 8, 81)
BROW = (_bx, np.interp(_bx, [0, .9, 1.4, 2.2, 3.2, 4.2, 5.2, 6.4, 8], [9.6, 10.4, 11.1, 11.85, 12.3, 12.35, 12.0, 11.1, 9.5]))
BROW = (_bx, np.convolve(np.pad(BROW[1], 6, "edge"), np.ones(13) / 13, "valid"))
_nz = np.linspace(3, 15, 121)
NOSE = (_nz, np.interp(_nz, [5.1, 5.6, 6.1, 6.6, 7.1, 7.6, 8.4, 9.4, 10.6, 11.6, 13.2], [0, .3, .85, 1.32, 1.5, 1.48, 1.3, 1.05, .74, .46, 0]))
NOSE = (_nz, np.convolve(np.pad(NOSE[1], 4, "edge"), np.ones(9) / 9, "valid"))


def face(x, z):
    """Relief of the face, in mm outward from the plain head."""
    ax = np.abs(x)
    h = np.zeros(np.broadcast(x, z).shape)
    # brows: high thin arches that run down in to the sides of the nose
    zb = np.interp(ax, BROW[0], BROW[1])
    fade = 1 - smooth(4.9, 6.5, ax)
    below = zb - z
    h -= .55 * smooth(-.1, .75, below) * (1 - smooth(2.4, 5.2, below)) * fade * smooth(.7, 1.7, ax)
    h += .24 * np.exp(-((below + .3) / .42) ** 2) * fade * smooth(.6, 1.5, ax)
    # lowered eyes: almost flat, one long gently curved line under a calm lid
    u = (ax - 3.3) / 2.25
    span = np.maximum(0, 1 - u * u)
    lid = 8.95 - .42 * span + .10 * u
    v = z - lid
    high = .25 + 1.5 * span ** .8
    h += .15 * span ** .5 * np.where(v > 0, np.maximum(0, np.cos(np.pi / 2 * np.clip(v / high, 0, 1))) ** .7, 0)
    h -= .26 * np.exp(-((v + .1) / .26) ** 2) * span ** .4
    h -= .12 * np.exp(-((v - high - .15) / .25) ** 2) * span ** .4
    # nose: long, slim and straight, its side outline rolling over gently at the tip
    w = .78 + .38 * (1 - smooth(7, 11, z))
    h += np.interp(z, *NOSE) * np.exp(-np.abs(ax / w) ** 2.4)
    h += .5 * np.exp(-((ax - 1.12) / .5) ** 2 - ((z - 6.8) / .52) ** 2)
    # small full mouth, corners only just lifted
    s = ax / 2.35
    zc = 4.35 + .035 * ax * ax + .12 * np.exp(-(ax / .5) ** 2) * -1
    span = np.maximum(0, 1 - s * s)
    up, lo = 1.0 * span ** .75 * (1 - .22 * np.exp(-(ax / .4) ** 2)) + .02, 1.15 * span ** .6 + .02
    q = z - zc
    top, low = np.clip(q / up, 0, 1), np.clip(-q / lo, 0, 1)
    h += span ** .5 * np.where(q > 0, .5 * np.cos(np.pi / 2 * np.abs(2 * top - .75) / 1.25), .6 * np.cos(np.pi / 2 * np.abs(2 * low - .7) / 1.3))
    h -= .34 * np.exp(-(q / .24) ** 2) * (1 - smooth(1.9, 2.8, ax))
    h -= .16 * np.exp(-((ax - 2.7) / .45) ** 2 - ((z - 4.6) / .5) ** 2)
    # soft chin and cheeks
    h += .95 * np.exp(-((z - 1.7) / 1.25) ** 2 - (x / 2.3) ** 2)
    h += .3 * np.exp(-((ax - 4.0) / 1.8) ** 2 - ((z - 5.9) / 1.7) ** 2)
    return h


def hairline(x, y):
    a = np.degrees(np.arctan2(np.abs(x), -(y - .5)))
    return 14.6 - .9 * smooth(20, 55, a) - 3.2 * smooth(58, 80, a) - 8.5 * smooth(95, 120, a)


def head(P, curl=1.0):
    x, y, z = P
    ax = np.abs(x)
    skull = ball(P, (0, 1.0, 11.4), (7.5, 8.1, 9.2))
    jaw = ball(P, (0, -1.5, 5.6), (6.5, 6.0, 5.9))
    bare = join(skull, jaw, 3.0)
    f = bare - face(x, z) * smooth(1.2, 3.8, -y)
    neck = np.maximum(np.hypot(x / 1.05, y - 1.6) - 4.9 - .1 * np.maximum(0, 1 - z) ** 1.6, z - 8)
    f = join(f, neck, 1.2)
    # ears, with the long pierced lobes
    ey = 1.6 + .1 * (z - 6)
    ear = (np.sqrt(((y - ey) / 1.8) ** 2 + ((z - 9.6) / 2.9) ** 2) - 1) * 1.8
    lobe = (np.sqrt(((y - ey + .1) / 1.3) ** 2 + ((z - 4.0) / 4.7) ** 2) - 1) * 1.3
    plan = join(ear, lobe, .8)
    out = 8.3 - .035 * np.maximum(0, 9 - z) ** 1.6
    slab = np.maximum(np.maximum(plan, 4 - ax), ax - out + .5 * np.maximum(0, plan + .9) ** 2)
    dent = np.minimum((np.sqrt(((y - ey + .25) / .85) ** 2 + ((z - 9.7) / 1.8) ** 2) - 1) * .85,
                      (np.sqrt(((y - ey + .1) / .55) ** 2 + ((z - 3.7) / 2.3) ** 2) - 1) * .55)
    slab = np.maximum(slab, -np.maximum(dent, out - .7 - ax))
    slab = np.maximum(slab, ((ax - 5.2) * .95 - z - .6) * .72)             # lobes slope in to the neck underneath
    f = join(f, slab, .3)
    # hair: cap, rounded crown, rows of curls
    cap = np.minimum(ball(P, (0, 1.0, 11.4), (7.95, 8.55, 9.65)), 99)
    cap = join(cap, ball(P, (0, 1.7, 20.6), (3.9, 4.1, 4.3)), 1.2)
    hl = hairline(x, y)
    hair = np.minimum(np.maximum(cap, (hl - z) * .8), np.hypot(np.maximum(0, np.abs(z - hl - .1) - .25), cap + .05) - .42)     # band along the hairline
    return np.minimum(f, hair), cap


def curls(F, ax3, cap, h, off=(0, 0, 0), size=1.02, pitch=1.72):
    """Stamp staggered rows of round curls on the hair."""
    X, Y, Z = ax3
    zs = np.arange(3.2, 24.8, .1)
    ix, iy = int(round((off[0] - X[0]) / h)), int(round((off[1] + 1.4 - Y[0]) / h))
    prof = np.array([(cap[ix:, iy, int(round((q + off[2] - Z[0]) / h))] < 0).sum() * h for q in zs])
    way = np.append(0, np.cumsum(np.hypot(np.diff(prof), .1)))
    rows = np.interp(np.arange(0, way[-1] - .7, 1.5), way, zs)
    for row, z in enumerate(rows):
        k = int(round((z + off[2] - Z[0]) / h))
        sec = cap[:, :, k]
        cx, cy = off[0], off[1] + 1.4
        ang = np.radians(np.arange(0, 360, 1.5))
        rr = np.arange(0, 10, h / 2)
        px, py = cx + rr[:, None] * np.sin(ang), cy - rr[:, None] * np.cos(ang)
        v = sec[np.clip(((px - X[0]) / h).round().astype(int), 0, len(X) - 1), np.clip(((py - Y[0]) / h).round().astype(int), 0, len(Y) - 1)]
        r = rr[np.maximum(0, (v < 0).sum(0) - 1)]
        pts = np.stack([r * np.sin(ang), -r * np.cos(ang)], 1)
        seg = np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1)
        run = np.append(0, np.cumsum(seg))
        n = max(1, int(round(run[-1] / pitch)))
        for i in range(n):
            s = (i + .5 * (row % 2)) * run[-1] / n
            j = int(np.searchsorted(run, s % run[-1], side="right") - 1) % len(pts)
            x, y = pts[j]
            if z < hairline(x, cy - off[1] + y) + 1.0:
                continue
            c = (cx + x * .985, cy + y * .985, z + off[2])
            i0 = [max(0, int((q - A[0] - 1.6) / h)) for q, A in zip(c, ax3)]
            s0 = tuple(slice(a, a + int(3.2 / h) + 2) for a in i0)
            G = np.meshgrid(*[A[w] for A, w in zip(ax3, s0)], indexing="ij")
            d = np.sqrt(sum((g - q) ** 2 for g, q in zip(G, c))) - size
            F[s0] = np.minimum(F[s0], d)
    top = [g - q for g, q in zip(np.meshgrid(*ax3, indexing="ij", sparse=True), (off[0], off[1] + 1.7, off[2] + 24.75))]
    np.minimum(F, np.sqrt(sum(q * q for q in top)) - size * 1.15, out=F)


def even(F, h):
    """Scale the field back to true distance near the surface where relief made it steep."""
    G = np.gradient(F, h)
    return F / np.maximum(1, np.sqrt(sum(g * g for g in G)))


def soften(F, n=2):
    """Level out the faint streaks that the printable pass leaves on the grid."""
    for _ in range(n):
        for a in (0, 1, 2):
            G = F.copy()
            c = [slice(None)] * 3
            lo, mid, hi = list(c), list(c), list(c)
            lo[a], mid[a], hi[a] = slice(None, -2), slice(1, -1), slice(2, None)
            G[tuple(mid)] = (F[tuple(lo)] + 2 * F[tuple(mid)] + F[tuple(hi)]) / 4
            F = G
    return F


def grid(lo, hi, h):
    ax3 = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]
    return ax3, np.meshgrid(*ax3, indexing="ij", sparse=False)


def mesh(F, ax3, h, name):
    f = Field.__new__(Field)
    f.F, f.ax, f.h, f.name = F, ax3, h, name
    V, Q = f.surface()
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    m = Manifold(Mesh(vert_properties=V.astype(np.float32), tri_verts=T.astype(np.uint32)))
    return m if m.volume() > 0 else Manifold(Mesh(vert_properties=V.astype(np.float32), tri_verts=T[:, ::-1].astype(np.uint32)))


# ---------- body, serpent and hood ----------
CHIN, BACK = 64.5, 3.0            # where the head sits on the body


def head_mesh(h=.13):
    """The finished head on its neck, chin at z = 0."""
    ax3, P = grid((-11, -11, -5.5), (11, 12.5, 27.5), h)
    F, cap = head(P)
    F = even(F, h)
    curls(F, ax3, cap, h)
    F = F.astype(np.float32)
    printable(F, h)
    F = np.maximum(soften(F), -4 - P[2])
    return mesh(F, ax3, h, "head")


def figure(P):
    """Seated body: legs crossed, hands in the lap, robe over the left shoulder (+x)."""
    x, y, z = P
    ax = np.abs(x)
    M = (ax, y, z)
    torso = join(ball(P, (0, 5, 43), (11.5, 7.8, 15)), ball(P, (0, 4.2, 53.5), (13.6, 7.8, 8.5)), 5)
    torso = join(torso, limb(M, (0, 5, 57), (13.5, 5, 56.3), 5, 4.6), 4)
    torso = join(torso, limb(P, (0, 5, 56), (0, 4.8, 64), 7.2, 5), 3)
    torso = join(torso, ball(P, (0, 5.5, 32), (16.5, 11, 9)), 4)
    arm = join(limb(M, (16, 5, 56), (19.8, 3, 41.5), 4.7, 3.9), limb(M, (19.8, 2.6, 41.3), (6, -10.3, 39.4), 3.9, 2.7), 1.5)
    web = np.maximum(np.maximum(np.abs(ax - 13) - 6, np.abs(y - 6) - 2.4), z - 52)            # closes the gap behind the arms
    torso = join(torso, web, 1.5)
    right, left = np.maximum(arm, x - 2), np.maximum(arm, -2 - x)
    L = (x, y, np.where(z < 30.5, 30.5 - (30.5 - z) * .5, z))                                # legs settle on to the coil
    ML = (ax, y, L[2])
    legs = join(limb(ML, (8, 4, 31.5), (22.5, -8.5, 31), 7, 5.8), ball(L, (0, -4.5, 31), (19, 11.5, 6)), 3)
    legs = join(legs, limb(M, (19.3, 3.2, 39.5), (18.5, 2, 30), 3.3, 4.5), 2)                # elbows rest on the thighs
    legs = join(legs, limb(L, (22.5, -10, 30.5), (-9, -17, 29.3), 5.4, 3.5), 1.2)              # left leg underneath
    over = join(limb(L, (-22.5, -9.5, 31), (8, -14.2, 34.2), 5.5, 3.1), limb(P, (8, -14.2, 34.4), (17.5, -11.5, 36.3), 2.8, 2.2), 1.5)
    legs = join(legs, over, .7)                                                              # right leg and foot on top
    legs = join(legs, limb(M, (0, -4.5, 36.3), (12, -2.5, 36.8), 4.6, 4.2), 2)                 # cloth filling the lap behind the hands
    # robe: a layer over torso, left arm and legs, with its edge running from the neck to under the right arm
    edge = (z - 1.02 * x - 56.2) * .7
    fold = .16 * np.cos(np.clip(edge + .9, -30, 0) * 2 * np.pi / 3.6) * smooth(36, 40, z)
    cloth = join(torso, left, 1.2)
    robe = np.maximum(cloth - .75 - fold, edge)
    hem = np.hypot(np.maximum(0, np.abs(edge + .55) - .35), np.maximum(cloth - .75, 0)) - .5
    robe = np.minimum(robe, np.maximum(hem, cloth - 1.25))
    f = np.minimum(join(torso, right, .8), robe)
    f = join(f, legs, .8)
    # hands, right resting on left, fingers as grooves
    grip = lambda c, w: ball(P, c, (w, 3.7, 1.9))
    lines = .42 * groove(((y + .12 * x) % 1.75) - .87, .32) * smooth(-1.5, 0, 0 * x + 1)
    low = grip((1.2, -12.2, 38.2), 7.6)
    top = grip((-1.2, -12.0, 40.4), 7.2)
    hands = np.minimum(low + lines * smooth(-3, -1, -x), top + lines * smooth(-3, -1, x))
    f = join(f, hands, .5)
    return np.maximum(f, 24 - z)


def coils(P):
    """Three coils of the serpent, with carved scales."""
    x, y, z = P
    y = y + 2
    f = None
    for i, (a, b) in enumerate(((34, 27), (32.6, 25.8), (31.2, 24.6))):
        zc = 4.3 + 8.7 * i
        q = (np.abs(x / a) ** 2.4 + np.abs(y / b) ** 2.4) ** (1 / 2.4)
        t = np.arctan2(y / b, x / a)
        d2 = (q - 1) * (a * b) / np.sqrt((b * np.cos(t)) ** 2 + (a * np.sin(t)) ** 2)
        v = np.clip((z - zc) / 4.75, -1, 1)
        s = t * 34 / 2 / np.pi                                      # 34 scales around
        u = v * .82
        r = v if i else np.maximum(v, 0)                            # the lowest coil stands on a straight foot
        lat = np.minimum(np.abs((s + u + .5) % 1 - .5), np.abs((s - u + .5) % 1 - .5)) * 4.2
        c = np.maximum(d2 + 4.4 * (1 - np.sqrt(1 - r * r)) + .5 * groove(lat, .42) * smooth(1, .75, np.abs(v)), np.abs(z - zc) - 4.75)
        f = c if f is None else np.minimum(f, c)
    return np.maximum(f, z - 26.4)


COBRAS = ((80, 28), (52, 32.5), (25.5, 36), (0, 38))                 # angle from upright, reach of the tip
_hz = np.linspace(18, 92, 297)
FAN = (_hz, np.convolve(np.pad(np.interp(_hz, [18, 30, 44, 56, 66, 78, 86, 92], [10, 10.5, 15.5, 24.5, 27, 24.5, 15, 4]), 16, "edge"), np.ones(33) / 33, "valid"))


def hood(P):
    """Fan of seven cobra heads behind the figure."""
    x, y, z = P
    ax = np.abs(x)
    half = np.interp(z, *FAN).astype(np.float32)
    side = (ax - half) * .8
    fan = np.maximum(np.maximum(side, np.abs(y - 16.5) - 2.9), np.maximum(z - 88, 20 - z))
    f = fan
    for deg, reach in COBRAS:
        a = math.radians(deg)
        u = ax * math.cos(a) - (z - 62) * math.sin(a) if deg else x           # across the head
        w = (ax if deg else 0 * x) * math.sin(a) + (z - 62) * math.cos(a)      # along it
        k = 1.12 if not deg else 1.0
        Q = (u, y, w)
        c = ball(Q, (0, 16.0, reach - 10.2), (7.2 * k, 3.1, 8.6))                # flared neck
        ribs = .45 * groove((w % 2.6) - 1.3, .42) * smooth(3.6, 2.8, np.abs(u)) * smooth(reach - 11, reach - 12.5, w)
        rim = .45 * groove(np.abs(u) - 4.3 * k, .42) * smooth(reach - 9, reach - 11, w)
        c = c + np.where(y < 15.5, ribs + rim, 0)
        # wedge head seen from above, broad at the jaw, blunt at the snout
        skull = join(ball(Q, (0, 13.2, reach - 7.6), (4.1 * k, 3.5, 3.9)), ball(Q, (0, 12.4, reach - 3.4), (2.5 * k, 2.7, 3.4)), 2.2)
        skull = skull + .4 * groove(np.abs(u) - .75 - .3 * (reach - 2.6 - w), .36) * smooth(13, 12, y) * smooth(reach - 9.5, reach - 8, w) * smooth(reach - 1.6, reach - 2.6, w)
        for e in (-1, 1):
            skull = np.minimum(skull, ball(Q, (e * 2.75 * k, 11.1, reach - 5.9), (1.05, 1.1, 1.25)))
        if deg:                                                               # the neck rises up the hood and carries the head
            hx, hz = (reach - 8) * math.sin(a), 62 + (reach - 8) * math.cos(a)
            skull = join(skull, limb((ax, y, z), (hx, 13.5, hz), (min(hx * .9, .72 * (hz - 17) - 21), 17, hz - 17), 3.7, 2.6), 1.2)
        f = np.minimum(f, np.minimum(c, skull))
    # scales and a plain border on the back
    p, q = x / 6.2, z / 7.4
    lat = np.minimum(np.abs((p + q) % 1 - .5), np.abs((p - q) % 1 - .5)) * 4.6
    edge = side + 2.2
    cut = np.maximum(np.where(edge < -.4, groove(lat, .42), 0), groove(edge, .45)) * (z < 85.5) * (z > 27)
    return f + .55 * cut * smooth(18.2, 18.9, y)


def statue(h=.25, fine=.13):
    """The whole piece, still solid."""
    ax3 = [np.arange(a, b + h, h, dtype=np.float32) for a, b in zip((-37, -32, -2), (37, 28, 103))]
    F = np.empty([len(a) for a in ax3], np.float32)
    for k in range(0, len(ax3[2]), 40):                                 # in slabs, to keep memory low
        P = np.meshgrid(ax3[0], ax3[1], ax3[2][k:k + 40], indexing="ij", sparse=True)
        F[:, :, k:k + 40] = np.minimum(np.minimum(figure(P), coils(P)), hood(P))
    printable(F, h, .85)
    F = np.maximum(soften(F, 1), -ax3[2][None, None, :])
    return mesh(F, ax3, h, "naga_buddha") + head_mesh(fine).translate((0, BACK, CHIN))


def naga_buddha(h=.25, fine=.13):
    body = statue(h, fine).simplify(.02)
    body, out = whole(body, "buddha"), []
    for tag, k in sizes("14"):
        b = body
        if k != 1:
            b = whole(body.scale((k,) * 3).simplify(.03), "buddha")
        # larger chambers in the large one: the small one's would mean nine more hours of inner walls
        m = stout(hollow(b, rise=1.35, shy=1., lim=.36, pocket=2.4 if k == 1 else 4., tol=.01 if k == 1 else .03, front=9 if k == 1 else 60), b)      # no air slits on the big one's arms
        if k != 1:
            m = m + (underfill(b, 1.4) - b)             # after hollowing: hollowing the filled shape runs out of memory
        if k == 1:
            m = m + (b ^ box(-12.7, -9.8, -16.6, -13.2, 0, 29.5))            # column closing a pinhole in the crease under the shin
        m = whole(m.simplify(.02 if k == 1 else .03), "buddha")
        out.append((tag + "_naga_buddha", m if k == 1 else whole(light(m), "buddha"), []))        # keeps the file under GitHub's 100 MB limit
    return out


if __name__ == "__main__":
    import sys
    import time
    from solid import write_stl
    t = time.time()
    q = (.33, .2) if "draft" in sys.argv else (.25, .13)
    m = head_mesh() if "head" in sys.argv else naga_buddha(*q)[0][1] if "hollow" in sys.argv else statue(*q)
    print(m.status(), m.num_tri(), [round(v, 2) for v in m.bounding_box()], len(m.decompose()), round(time.time() - t, 1), "s")
    write_stl(m, sys.argv[1])
