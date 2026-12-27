"""Voxel sculpting engine. A piece is a 3D grid of signed distances (negative = plastic).

Adding, cutting, weathering, hollowing and venting are all grid operations, so a
cut can never corrupt the model, and flooding can be simulated directly.
"""
import math

import numpy as np

SQUARE = "square"


# ---------- noise ----------
def _hash(i, j, k, seed):
    n = (i.astype(np.uint32) * np.uint32(374761393) + j.astype(np.uint32) * np.uint32(668265263)
         + k.astype(np.uint32) * np.uint32(2246822519) + np.uint32((seed * 1274126177) & 0xFFFFFFFF))
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    n = (n ^ (n >> np.uint32(15))) * np.uint32(2246822519)
    return ((n ^ (n >> np.uint32(16))) & np.uint32(0xFFFF)).astype(np.float32) / 65535


def noise(x, y, z, scale, seed=0):
    """Smooth value noise, 0..1. Inputs may be broadcastable arrays."""
    c = []
    for a in (x, y, z):
        a = np.asarray(a, np.float32) / scale + 500
        i = np.floor(a)
        f = a - i
        c.append((i.astype(np.int64), f * f * (3 - 2 * f)))
    (i, u), (j, v), (k, w) = c
    out = 0
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1):
                out = out + _hash(i + di, j + dj, k + dk, seed) * ((u if di else 1 - u) * (v if dj else 1 - v)
                                                                   * (w if dk else 1 - w))
    return out


def cell(i, j, k, seed=0):
    return _hash(np.asarray(i, np.int64) + 500, np.asarray(j, np.int64) + 500, np.asarray(k, np.int64) + 500, seed)


# ---------- shapes: (function, low corner, high corner) ----------
def poly_sdf(a, b, pts):
    d2, inside = None, None
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        wx, wy = a - x0, b - y0
        t = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-9), 0, 1)
        q = (wx - ex * t) ** 2 + (wy - ey * t) ** 2
        d2 = q if d2 is None else np.minimum(d2, q)
        if y0 != y1:
            c = ((y0 > b) != (y1 > b)) & (a < ex * (b - y0) / ey + x0)
            inside = c if inside is None else inside ^ c
    return np.where(inside, -1, 1) * np.sqrt(d2)


_plans = {}


def _plan(plan):
    key = tuple(plan)
    if key not in _plans:
        g = np.linspace(-1.6, 1.6, 481, dtype=np.float32)
        _plans[key] = poly_sdf(g[:, None], g[None, :], plan).astype(np.float32)
    return _plans[key]


def _sample(U, u, v):
    a = np.clip((u + 1.6) * 150, 0, 479.99)
    b = np.clip((v + 1.6) * 150, 0, 479.99)
    i, j = a.astype(np.int32), b.astype(np.int32)
    f, g = a - i, b - j
    return ((U[i, j] * (1 - f) + U[i + 1, j] * f) * (1 - g) + (U[i, j + 1] * (1 - f) + U[i + 1, j + 1] * f) * g)


def loft(profile, plan=SQUARE, c=(0, 0)):
    """profile = [(z, half)] or [(z, half_x, half_y)] on a plan outline."""
    zs = np.array([p[0] for p in profile], np.float32)
    sx = np.array([p[1] for p in profile], np.float32)
    sy = np.array([p[2] if len(p) > 2 else p[1] for p in profile], np.float32)

    def fn(X, Y, Z):
        a, b = np.interp(Z, zs, sx).astype(np.float32), np.interp(Z, zs, sy).astype(np.float32)
        if plan is SQUARE:
            d = np.maximum(np.abs(X - c[0]) - a, np.abs(Y - c[1]) - b)
        else:
            d = _sample(_plan(plan), (X - c[0]) / a, (Y - c[1]) / b) * np.minimum(a, b)
        return np.maximum(d, np.maximum(zs[0] - Z, Z - zs[-1]))

    return fn, (c[0] - sx.max(), c[1] - sy.max(), zs[0]), (c[0] + sx.max(), c[1] + sy.max(), zs[-1])


def box(x0, x1, y0, y1, z0, z1):
    def fn(X, Y, Z):
        return np.maximum(np.maximum(np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2,
                                     np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2),
                          np.abs(Z - (z0 + z1) / 2) - (z1 - z0) / 2)
    return fn, (x0, y0, z0), (x1, y1, z1)


def prism(pts, d0, d1, axis="y"):
    """Extrude an (across, z) outline along x or y."""
    lo, hi = min(p[0] for p in pts), max(p[0] for p in pts)
    zl, zh = min(p[1] for p in pts), max(p[1] for p in pts)

    def fn(X, Y, Z):
        A, D = (X, Y) if axis == "y" else (Y, X)
        return np.maximum(poly_sdf(A, Z, pts), np.abs(D - (d0 + d1) / 2) - (d1 - d0) / 2)
    return (fn, (lo, d0, zl), (hi, d1, zh)) if axis == "y" else (fn, (d0, lo, zl), (d1, hi, zh))


def ellipsoid(c, r):
    def fn(X, Y, Z):
        q = np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2)
        return (q - 1) * min(r)
    return fn, tuple(a - b for a, b in zip(c, r)), tuple(a + b for a, b in zip(c, r))


def rock(c, r, seed, planes=20, rough=.07):
    """Angular boulder: random facets plus rough noise. Also used to chip pieces."""
    rng = np.random.default_rng(seed)
    nrm = rng.normal(size=(planes, 3))
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    dist = rng.uniform(.72, .98, planes)

    def fn(X, Y, Z):
        x, y, z = (X - c[0]) / r[0], (Y - c[1]) / r[1], (Z - c[2]) / r[2]
        d = np.sqrt(x * x + y * y + z * z) - 1.05
        for n, k in zip(nrm, dist):
            d = np.maximum(d, n[0] * x + n[1] * y + n[2] * z - k)
        m = min(r)
        return (d + rough * (noise(X, Y, Z, m * .45, seed) - .5) * 2) * m
    return fn, tuple(a - 1.1 * b for a, b in zip(c, r)), tuple(a + 1.1 * b for a, b in zip(c, r))


def move(prim, x=0, y=0, z=0, rx=0, ry=0, rz=0):
    fn, lo, hi = prim
    ax, ay, az = (math.radians(v) for v in (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    Rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    t = np.array([x, y, z])

    def mix(col, P):
        out = 0
        for k in range(3):
            if abs(R[k, col]) > 1e-9:
                out = out + np.float32(R[k, col]) * P[k]
        return out

    def g(X, Y, Z):
        P = (X - np.float32(x), Y - np.float32(y), Z - np.float32(z))
        return fn(mix(0, P), mix(1, P), mix(2, P))
    cs = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])]) @ R.T + t
    return g, tuple(cs.min(0)), tuple(cs.max(0))


# ---------- grid morphology ----------
def _shift_or(m, axis, out):
    a = [slice(None)] * m.ndim
    b = [slice(None)] * m.ndim
    a[axis], b[axis] = slice(1, None), slice(None, -1)
    out[tuple(a)] |= m[tuple(b)]
    out[tuple(b)] |= m[tuple(a)]


def dilate(m, full=False):
    out = m.copy()
    for ax in range(m.ndim):
        _shift_or(out.copy() if full else m, ax, out)
    return out


def erode(m, full=False):
    return ~dilate(~m, full)


def _sweep(free, reach, axis, rev):
    if rev:
        free, reach = np.flip(free, axis), np.flip(reach, axis)
    shape = [1] * 3
    shape[axis] = -1
    i = np.arange(free.shape[axis], dtype=np.int16).reshape(shape)
    block = np.maximum.accumulate(np.where(free, np.int16(-1), i), axis=axis)
    seed = np.maximum.accumulate(np.where(reach, i, np.int16(-1)), axis=axis)
    out = free & (seed > block)
    return np.flip(out, axis) if rev else out


def flood(free, reach, dirs):
    count = -1
    reach = reach & free
    while True:
        for ax, rev in dirs:
            reach = reach | _sweep(free, reach, ax, rev)
        n = int(reach.sum())
        if n == count:
            return reach
        count = n


SIDEWAYS = [(0, False), (0, True), (1, False), (1, True)]


class Field:
    def __init__(self, name, lo, hi, h=.5):
        self.name, self.h = name, h
        lo, hi = np.array(lo, float) - 2.5, np.array(hi, float) + 2.5
        lo[2] = -1.6
        self.ax = [np.arange(a + .13 * h, b, h, dtype=np.float32) for a, b in zip(lo, hi)]
        self.F = np.full([len(a) for a in self.ax], 4, np.float32)
        self.cavity, self.vents, self.notes = None, 0, []

    def _window(self, prim, m=1.6):
        fn, lo, hi = prim
        s = []
        for a, l, u in zip(self.ax, lo, hi):
            i, j = np.searchsorted(a, l - m), np.searchsorted(a, u + m)
            if j <= i:
                return None, None
            s.append(slice(i, j))
        X, Y, Z = (a[q] for a, q in zip(self.ax, s))
        return tuple(s), fn(X[:, None, None], Y[None, :, None], Z[None, None, :])

    def add(self, *prims):
        for p in prims:
            for q in (p if isinstance(p, list) else [p]):
                s, d = self._window(q)
                if s:
                    self.F[s] = np.minimum(self.F[s], d)
        return self

    def sub(self, *prims):
        for p in prims:
            for q in (p if isinstance(p, list) else [p]):
                s, d = self._window(q)
                if s:
                    self.F[s] = np.maximum(self.F[s], -d)
        return self

    def grid(self):
        x, y, z = self.ax
        return x[:, None, None], y[None, :, None], z[None, None, :]

    def clip_top(self, height):
        """Remove everything above height(X, Y), e.g. a broken wall line."""
        X, Y, Z = self.grid()
        self.F = np.maximum(self.F, (Z - height(X, Y)).astype(np.float32))

    def blur(self, n=1):
        for _ in range(n):
            for ax in range(3):
                f = np.moveaxis(self.F, ax, 0)
                g = f.copy()
                g[1:-1] = .25 * f[:-2] + .5 * f[1:-1] + .25 * f[2:]
                self.F = np.moveaxis(g, 0, ax)

    def desliver(self, n=1):
        """Drop anything too thin to print or thin enough to be sharp."""
        occ = self.F < 0
        core = occ
        for _ in range(n):
            core = erode(core)
        keep = core
        for _ in range(n + 1):
            keep = dilate(keep, True)
        self.F[occ & ~keep] = .3
        return int((occ & ~keep).sum()) * self.h ** 3

    # ----- stone surface -----
    def weather(self, texture="block", amount=1., seed=0, course=8., length=13., soft=2, clean=2):
        self.blur(soft)
        F = self.F
        gx, gy, gz = (np.abs(np.gradient(F, axis=a)) for a in range(3))
        idx = np.nonzero(np.abs(F) < 2.2)
        x, y, z = (a[i] for a, i in zip(self.ax, idx))
        gx, gy, gz = gx[idx], gy[idx], gz[idx]
        up = gz / (gx + gy + gz + 1e-6)
        wall = np.clip((.62 - up) / .25, 0, 1)
        d = .6 * (noise(x, y, z, 9, seed) - .5) + .4 * (noise(x, y, z, 2.6, seed + 1) - .5)
        d += .5 * np.clip((noise(x, y, z, 1.8, seed + 2) - .68) / .2, 0, 1)
        if texture in ("block", "brick"):
            brick = texture == "brick"
            facing = gx > gy
            along = np.where(facing, y, x)
            row = np.floor(z / course)
            s = along / length + .5 * (row % 2) + .23
            col = np.floor(s)
            wob = .5 * (noise(x, y, z, 6, seed + 3) - .5)
            dz = np.abs(z / course - np.round(z / course)) * course + wob
            ds = np.abs(s - np.round(s)) * length + wob
            w = .75 if brick else .6
            groove = np.maximum(np.exp(-(dz / w) ** 2), np.exp(-(ds / w) ** 2))
            wear = 1 if brick else np.clip(noise(x, y, z, 14, seed + 4) * 1.7 - .2, 0, 1)
            d += (1.0 if brick else .8) * groove * wear * wall
            if brick:
                r = cell(row, col, facing, seed + 5)
                d += wall * np.where(r < .10, 1.5, np.where(r < .4, .45, 0) - .35 * (r > .85))
        elif texture == "rock":
            bed = z + 7 * noise(x, y, z, 26, seed + 6) + 1.6 * noise(x, y, z, 6, seed + 7)
            t = bed / 6.5 - np.floor(bed / 6.5)
            d += 1.1 * (np.abs(t - .5) * 2) ** 3 * wall + 1.5 * (noise(x, y, z, 5, seed + 8) - .5)
            crack = np.abs(noise(x, y, z, 15, seed + 9) - .5)
            d += 1.3 * np.exp(-(crack / .03) ** 2)
        F[idx] += (amount * d).astype(np.float32)
        self.desliver(clean)

    # ----- water -----
    def hollow(self, ridges, wall=3.2):
        """Shell the inside, open at the bottom, with ceilings that slope 45 degrees.

        ridges(X, Y) marks where the hollow may peak, so no supports are needed.
        """
        m = self.F < 0
        for i in range(max(1, round(wall / self.h))):
            m = erode(m, full=i % 3 == 0)
        for k in range(m.shape[2]):
            if self.ax[2][k] < 3:                      # keep the opening going to the floor
                m[:, :, k] = m[:, :, int(np.searchsorted(self.ax[2], 3))]
        x, y, _ = self.ax
        seed = np.broadcast_to(ridges(x[:, None], y[None, :]), m.shape[:2])
        for k in range(m.shape[2] - 2, -1, -1):
            m[:, :, k] &= dilate(m[:, :, k + 1]) | seed
        start = np.zeros_like(m)
        start[:, :, 0] = m[:, :, 0]
        m = flood(m, start, SIDEWAYS + [(2, False), (2, True)])
        soft = np.where(m, -1, 1).astype(np.float32)
        keep, self.F = self.F, soft
        self.blur(1)
        self.F = np.maximum(keep, -self.F * self.h * 1.5)
        self.cavity = m

    def drill(self, p, d, length, r=1.3):
        p, d = np.array(p, float), np.array(d, float)
        d /= np.linalg.norm(d)
        q = p + d * length

        def fn(X, Y, Z):
            t = np.clip((X - p[0]) * d[0] + (Y - p[1]) * d[1] + (Z - p[2]) * d[2], 0, length)
            return np.sqrt((X - p[0] - t * d[0]) ** 2 + (Y - p[1] - t * d[1]) ** 2 + (Z - p[2] - t * d[2]) ** 2) - r
        self.sub((fn, np.minimum(p, q) - r, np.maximum(p, q) + r))
        self.vents += 1

    def floor(self):
        self.F = np.maximum(self.F, -self.ax[2][None, None, :])

    def trapped(self):
        """Air that cannot rise or drift sideways out of the piece."""
        free = self.F >= 0
        top = np.zeros_like(free)
        top[:, :, -1] = True
        top[0], top[-1], top[:, 0], top[:, -1] = True, True, True, True
        reach = flood(free, top, [(2, True)] + SIDEWAYS)
        return free & ~reach, reach

    def vent(self, rounds=14):
        """Drill small holes from the top of every air pocket to the outside."""
        dirs = [(0, 1, 0, 1), (1, 0, 0, 1.6), (-1, 0, 0, 1.6), (0, 0, 1, 1.7), (0, -1, 0, 9),
                (.707, .707, 0, 1.2), (-.707, .707, 0, 1.2)]
        for _ in range(rounds):
            air, out = self.trapped()
            deep = erode(erode(air))
            pts = np.argwhere(deep)
            if not len(pts):
                break
            pts = pts[np.argsort(-pts[:, 2], kind="stable")]
            done = 0
            while len(pts) and done < 3:
                k = pts[0][2]
                group = pts[pts[:, 2] == k]
                near = group[(np.abs(group - pts[0]).sum(1) * self.h) < 14]
                p = near[np.argmin(np.abs(near - near.mean(0)).sum(1))]
                best = None
                for dx, dy, dz, cost in dirs:
                    for s in range(2, 260):
                        q = np.round(p + s * np.array((dx, dy, dz))).astype(int)
                        if (q < 0).any() or (q >= air.shape).any() or out[tuple(q)]:
                            if best is None or s * cost < best[0]:
                                best = (s * cost, (dx, dy, dz), s)
                            break
                w = [a[i] for a, i in zip(self.ax, p)]
                self.drill(w, best[1], best[2] * self.h + 1)
                pts = pts[(np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1]) * self.h) > 16]
                done += 1

    def inlets(self, z=15.5, spots=((0, 1, 0), (1, 0, 0), (-1, 0, 0))):
        """Small holes just above the substrate so water keeps moving."""
        k = int(np.searchsorted(self.ax[2], z))
        c = np.argwhere(self.cavity[:, :, k])
        if not len(c):
            self.notes.append("no hollow at inlet height")
            return
        for dx, dy, off in spots:
            if dy:
                want = c[:, 0].min() + (c[:, 0].max() - c[:, 0].min()) * (.5 + off)
                row = c[np.abs(c[:, 0] - want) <= 2]
                p = row[np.argmax(row[:, 1] * dy)] if len(row) else None
            else:
                want = c[:, 1].min() + (c[:, 1].max() - c[:, 1].min()) * (.5 + off)
                row = c[np.abs(c[:, 1] - want) <= 2]
                p = row[np.argmax(row[:, 0] * dx)] if len(row) else None
            if p is None:
                continue
            n = 0
            q = np.array([p[0], p[1]])
            while 0 <= q[0] < self.F.shape[0] and 0 <= q[1] < self.F.shape[1] and n < 60:
                n += 1
                if n > 3 and self.F[q[0], q[1], k] > .5:
                    break
                q = q + (dx, dy)
            self.drill((self.ax[0][p[0]] - dx, self.ax[1][p[1]] - dy, z), (dx, dy, 0), n * self.h + 2)

    # ----- measuring -----
    def gap(self, p, axis):
        """Free width through a point along an axis."""
        i = [int(np.searchsorted(a, v)) for a, v in zip(self.ax, p)]
        sl = list(i)
        sl[axis] = slice(None)
        line = self.F[tuple(sl)] >= 0
        a = b = i[axis]
        if not line[a]:
            return 0.
        while a > 0 and line[a - 1]:
            a -= 1
        while b < len(line) - 1 and line[b + 1]:
            b += 1
        return (b - a) * self.h

    def unsupported(self):
        """Area (mm2) of plastic steeper than 45 degrees: total, and worst single layer."""
        occ = self.F < 0
        k0 = int(np.searchsorted(self.ax[2], .3))
        areas = []
        for k in range(k0 + 1, occ.shape[2]):
            bad = occ[:, :, k] & ~dilate(occ[:, :, k - 1], True)
            areas.append(bad.sum() * self.h ** 2)
        return sum(areas), max(areas), float(self.ax[2][k0 + 1 + int(np.argmax(areas))])

    # ----- surface extraction -----
    def _clean_topology(self):
        """Fill voxels that touch only at an edge or corner, which would make bad geometry."""
        F = self.F
        for _ in range(30):
            o, n = F < 0, 0
            for a, b in ((0, 1), (0, 2), (1, 2)):
                def q(i, j):
                    s = [slice(None)] * 3
                    s[a] = slice(1, None) if i else slice(None, -1)
                    s[b] = slice(1, None) if j else slice(None, -1)
                    return tuple(s)
                p, r, s, t = o[q(0, 0)], o[q(1, 0)], o[q(0, 1)], o[q(1, 1)]
                for bad, tgt in ((p & t & ~r & ~s, q(1, 0)), (r & s & ~p & ~t, q(0, 0))):
                    n += int(bad.sum())
                    F[tgt][bad] = -.05
            if not n:
                return

    def surface(self):
        self._clean_topology()
        F, o = self.F, self.F < 0
        for ax in range(3):                       # closed at the border
            assert not o.take(0, ax).any() and not o.take(-1, ax).any(), f"{self.name} touches grid edge, axis {ax}"
        cs = [n - 1 for n in F.shape]

        def corner(i, j, k):
            return (slice(i, i + cs[0]), slice(j, j + cs[1]), slice(k, k + cs[2]))
        cnt = sum(o[corner(i, j, k)].astype(np.uint8) for i in (0, 1) for j in (0, 1) for k in (0, 1))
        act = np.nonzero((cnt > 0) & (cnt < 8))
        ids = np.full(cs, -1, np.int32)
        ids[act] = np.arange(len(act[0]))
        base = np.stack(act, 1)
        acc, num = np.zeros((len(base), 3)), np.zeros(len(base))
        for ax in range(3):
            others = [a for a in range(3) if a != ax]
            for u in (0, 1):
                for v in (0, 1):
                    off = np.zeros(3, int)
                    off[others[0]], off[others[1]] = u, v
                    a = base + off
                    b = a.copy()
                    b[:, ax] += 1
                    fa, fb = F[tuple(a.T)], F[tuple(b.T)]
                    hit = (fa < 0) != (fb < 0)
                    t = fa[hit] / (fa[hit] - fb[hit])
                    p = np.tile(off.astype(float), (int(hit.sum()), 1))
                    p[:, ax] = t
                    acc[hit] += p
                    num[hit] += 1
        org = np.array([a[0] for a in self.ax])
        verts = org + (base + acc / num[:, None]) * self.h
        quads = []
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            s0 = [slice(None)] * 3
            s1 = [slice(None)] * 3
            s0[ax], s1[ax] = slice(None, -1), slice(1, None)
            a, b = o[tuple(s0)], o[tuple(s1)]
            for mask, flip in ((a & ~b, False), (b & ~a, True)):
                e = np.argwhere(mask)
                q = []
                for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                    w = e.copy()
                    w[:, u] += du
                    w[:, v] += dv
                    q.append(ids[tuple(w.T)])
                quads.append(np.stack(q[::-1] if flip else q, 1))
        return verts, np.concatenate(quads)


# ---------- shared outlines ----------
def redented():
    q = [(1, .55), (.91, .55), (.91, .82), (.82, .82), (.82, .91), (.55, .91), (.55, 1)]
    out = []
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        out += [(x * c - y * s, x * s + y * c) for x, y in q]
    return out


def ribbed(ribs=12, depth=.09, n=96):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 - depth + depth * abs(math.cos(a * ribs / 2)) ** .6
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


CIRCLE = ribbed(1, 0, 48)


def arch(half, z0, spring, apex, course=4.):
    """Khmer corbelled arch: each stone course steps inward to a narrow peak."""
    n = max(3, round((apex - spring) / course))
    right = [(half, spring)]
    for i in range(n):
        w = half * (1 - ((i + .6) / n) ** 1.35)
        right += [(w, spring + (apex - spring) * i / n), (w, spring + (apex - spring) * (i + 1) / n)]
    return [(-half, z0), (half, z0)] + right + [(-x, z) for x, z in reversed(right)]


def flame(half, z0, shoulder, apex, n=14):
    right = [(half, z0), (half, shoulder)]
    for i in range(1, n + 1):
        t = i / n
        lobe = .07 * half * abs(math.sin(t * math.pi * 4)) * (1 - t)
        right.append((max(0, half * (1 - t) ** .72 + lobe), shoulder + (apex - shoulder) * t))
    return [(-x, z) for x, z in reversed(right[:-1])] + right
