"""Exact, flat-faced solids for support-free printing.

House rule: any surface that faces down leans at least 60 degrees from horizontal.
S  = rise per millimetre for ceilings, ridges and arches (61.6 degrees).
SC = rise per millimetre for anything stepping outward (68 degrees). Its corners stick out 1.41 times
     further per layer than its faces, so they need the extra. Both values were calibrated with the slicer.
WALL is exactly two printed lines, which avoids slow gap filling and leaves no infill to trap air.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
from manifold3d import CrossSection, Manifold, Mesh, OpType, triangulate  # noqa: E402

S, SC = 1.85, 2.5
WALL = float(os.environ.get("WALL", .84))
LARGE = {"01": 1.75, "14": 1.8, "15": 1.6, "19": 1.75}      # centrepiece versions: the same design, enlarged before it is hollowed


def sizes(n):
    """(name prefix, scale) of every version of piece n. SIZE=small or SIZE=large builds only one of them."""
    both, only = [(n, 1.), (n + "L", LARGE[n])], os.environ.get("SIZE")
    if only:
        print(f"    only the {only} version of {n} is being built: build the other one too before finishing")
    return [both[only == "large"]] if only else both


# ---------- outlines (counter-clockwise lists of points) ----------
def rect(hx, hy, cx=0, cy=0):
    return np.array([(cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy), (cx - hx, cy - hy)], float)


def chamfered(hx, hy, b, cx=0, cy=0):
    return np.array([(hx, -hy + b), (hx, hy - b), (hx - b, hy), (-hx + b, hy), (-hx, hy - b), (-hx, -hy + b), (-hx + b, -hy), (hx - b, -hy)],
                    float) + (cx, cy)


def ngon(r, n=8, cx=0, cy=0, turn=.5):
    a = 2 * np.pi * (np.arange(n) + turn) / n
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1) / 1.0


def redented(R):
    """Stepped-corner square of a Khmer tower."""
    q = [(1, -.55), (1, .55), (.91, .55), (.91, .82), (.82, .82), (.82, .91), (.55, .91)]
    out = []
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        out += [(x * c - y * s, x * s + y * c) for x, y in q]
    return np.array(out) * R


def ribbed(R, ribs=8, depth=.12):
    a = 2 * np.pi * np.arange(ribs * 4) / (ribs * 4)
    r = R * (1 - depth * np.tile([0, .35, 1, .35], ribs))
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


def off(P, d):
    """Parallel offset, outward when d > 0. Keeps the number of points."""
    P = np.asarray(P, float)
    e = np.roll(P, -1, 0) - P
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1)[:, None]
    m = np.roll(n, 1, 0)
    k = 1 + (n * m).sum(1)
    return P + d * (n + m) / k[:, None]


# ---------- solids ----------
def stack(levels):
    """Solid through (z, outline) levels; all outlines need the same number of points."""
    n = len(levels[0][1])
    V = np.concatenate([np.column_stack([np.asarray(P, float), np.full(n, float(z))]) for z, P in levels])
    i = np.arange(n)
    j = (i + 1) % n
    T = []
    for r in range(len(levels) - 1):
        a, b, c, d = r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i
        T += [np.stack([a, b, c], 1), np.stack([a, c, d], 1)]
    T.append(np.asarray(triangulate([np.asarray(levels[0][1], float)]))[:, ::-1])
    T.append(np.asarray(triangulate([np.asarray(levels[-1][1], float)])) + (len(levels) - 1) * n)
    m = Manifold(Mesh(vert_properties=V.astype(np.float32), tri_verts=np.concatenate(T).astype(np.uint32)))
    if m.is_empty() or m.volume() <= 0:
        raise ValueError(f"bad stack: {m.status()} volume {m.volume():.2f}")
    return m


def prism(P, z0, z1):
    return stack([(z0, P), (z1, P)])


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def along_y(pts, y0, y1):
    """Extrude an (x, z) outline along y."""
    return Manifold.extrude(CrossSection([np.asarray(pts, float)]), y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))


def along_x(pts, x0, x1):
    """Extrude a (y, z) outline along x."""
    m = Manifold.extrude(CrossSection([np.asarray(pts, float)]), x1 - x0)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def hull(*pts):
    return Manifold.hull_points(np.array(pts, float))


def add(*parts):
    flat = []
    for p in parts:
        flat += p if isinstance(p, list) else [p]
    return Manifold.batch_boolean([p for p in flat if p is not None], OpType.Add)


def cut(body, *parts):
    return body - add(*parts)


def turn(part, deg):
    if isinstance(part, list):
        return [turn(p, deg) for p in part]
    return part.rotate((0, 0, deg))


def shift(part, x=0, y=0, z=0):
    if isinstance(part, list):
        return [shift(p, x, y, z) for p in part]
    return part.translate((x, y, z))


def above(m, normal, point):
    """Keep the side of a plane that the normal points to."""
    n = np.array(normal, float)
    n /= np.linalg.norm(n)
    return m.trim_by_plane(tuple(n), float(n @ np.array(point, float)))


def corbel(m, z, y):
    """Slope the underside of something that starts at height z and sticks out toward -y past y."""
    return above(m, (0, SC, 1), (0, y, z))


# ---------- masonry ----------
def course_levels(P, z0, z1, joints, d=.55, t=.3):
    """Wall outline with a clean groove at each joint: small bevel below, 60 degree bevel above."""
    out = [(z0, P)]
    for z in joints:
        out += [(z - t, P), (z, off(P, -t)), (z, off(P, -d)), (z + d * SC, P)]
    return out + [(z1, P)]


def upright_joints(P, rows, length, depth=.5, seed=0, min_edge=5.5):
    """Staggered vertical grooves on every long edge of an outline. rows = [(z0, z1)]."""
    rng, cuts = np.random.default_rng(seed), []
    n = len(P)
    for r, (z0, z1) in enumerate(rows):
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]
            L = np.linalg.norm(b - a)
            if L < min_edge:
                continue
            e = (b - a) / L
            nrm = np.array([e[1], -e[0]])
            k = max(1, round(L / length))
            for j in range(k + 1):
                s = (j + (.5 if r % 2 else 0)) * L / k + rng.uniform(-.6, .6)
                if 1.6 < s < L - 1.6:
                    p = a + e * s
                    cuts.append(prism(np.array([p - nrm * depth, p + nrm * .3 + e * .75, p + nrm * .3 - e * .75])[::-1]
                                      if _cw([p - nrm * depth, p + nrm * .3 + e * .75, p + nrm * .3 - e * .75]) else
                                      np.array([p - nrm * depth, p + nrm * .3 + e * .75, p + nrm * .3 - e * .75]), z0, z1))
    return cuts


def _cw(P):
    P = np.asarray(P)
    x, y = P[:, 0], P[:, 1]
    return (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0


def block(x0, x1, y0, y1, z0, z1, b=.45, d=.6, t=.3, yaw=0., push=0.):
    """One bevelled stone or brick. The lower bevel is steep enough to print over the joint."""
    hx, hy = (x1 - x0) / 2, (y1 - y0) / 2 + push
    P = chamfered(hx, hy, b)
    m = stack([(z0, off(P, -d)), (z0 + d * SC, P), (z1 - t, P), (z1, off(P, -t))])
    return m.rotate((0, 0, yaw)).translate(((x0 + x1) / 2, (y0 + y1) / 2, 0))


def chip(body, cavity, az, dist, z, depth, rise=2.4, side=60., wall=None):
    """Angular bite out of a corner or face: flat ledge below, steep face above, with a wall kept behind it.

    dist is where the untouched surface sits along direction az; side limits the width of the bite.
    """
    wall = WALL if wall is None else wall
    c, s = math.cos(math.radians(az)), math.sin(math.radians(az))
    n1, n2 = np.array([c * rise, s * rise, -1]), np.array([c * S, s * S, 1])
    n1, n2 = n1 / np.linalg.norm(n1), n2 / np.linalg.norm(n2)
    p = np.array([c * (dist - depth), s * (dist - depth), z])
    top = z + depth * rise + 14

    def region(half, z0):
        return box(-dist * .2, dist + 30, -half, half, z0, top).rotate((0, 0, az))
    bite = above(region(side / 2, z), n1, p)
    back = above(above(region(side / 2 + wall, z - 40), n1, p - n1 * wall), n2, p - n2 * wall)
    return body - bite, cavity - back


def halfspace(azimuth, slope, point, size=90):
    """Everything beyond a break plane. slope is its angle from horizontal."""
    a, s = math.radians(azimuth), math.radians(slope)
    n = np.array([math.sin(s) * math.cos(a), math.sin(s) * math.sin(a), math.cos(s)])
    return above(box(-size, size, -size, size, -5, size * 1.6), n, point), n


def ruin(body, cavity, az, dist, z0, z1, rng, slope=73, spread=70, course=4.8, out=1.2, wall=None):
    """Broken masonry: courses snapped off one above the other along flat, angular faces.

    dist is how far from the axis the break sits at z0; it leans back at `slope` as it climbs.
    Every bite runs up through everything above it, so nothing is left hanging, and each one
    gets its own thin wall behind it.
    """
    wall = WALL if wall is None else wall
    t, z, bites, backs = math.tan(math.radians(slope)), z0, [], []
    while z < z1:
        h = course * rng.uniform(.8, 1.25)
        d = dist - (z - z0) / t
        for i in (-1, 1):
            da = i * rng.uniform(.1, .5) * spread
            a = math.radians(az + da)
            u = np.array([math.cos(a), math.sin(a), 0])
            lean = math.radians(rng.uniform(80, 88))
            p = u * (d + rng.uniform(0, out)) / max(math.cos(math.radians(da)), .8) + (0, 0, z + rng.uniform(0, .4) * h)
            n1 = u * math.sin(lean) + (0, 0, math.cos(lean))
            n2 = (u * 2.1 + (0, 0, 1)) / math.hypot(2.1, 1)
            bites.append(above(box(-60, 60, -60, 60, p[2], 200), n1, p))
            backs.append(above(above(box(-60, 60, -60, 60, -30, 200), n1, p - n1 * wall), n2, p - n2 * wall))
        z += h
    return cut(body, bites), cut(cavity, backs)


def whole(body, name=""):
    """Drop loose splinters left by a break; anything sizeable is an error."""
    parts = sorted(body.decompose(), key=lambda m: -m.volume())
    lost = [round(p.volume(), 1) for p in parts[1:]]
    if lost and lost[0] > 60:
        raise ValueError(f"{name}: a {lost[0]} mm3 part is not attached")
    return parts[0]


def light(m, most=1800000):
    """Fewer triangles, same shape. Merging the vertices afresh first lets simplify() drop half of them on a hollowed sculpture.
    `most` triangles make a 90 MB file; GitHub refuses 100 MB."""
    me = m.to_mesh()
    v, idx = np.unique(np.asarray(me.vert_properties)[:, :3].astype(np.float32), axis=0, return_inverse=True)
    t = idx.reshape(-1)[np.asarray(me.tri_verts)]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    m = Manifold(Mesh(vert_properties=v, tri_verts=t.astype(np.uint32)))
    for tol in (.008, .012, .02, .03):
        q = m.simplify(tol)
        if q.num_tri() <= most:
            break
    return q


def sturdy(body, neck=.84, least=3.0, dz=.1, z0=0.):
    """Snap off shards that a printer would leave floating or that would break off in use.

    From the bed upwards, a separate patch of a layer goes if no printable part of it (neck wide) rests on
    printable material below, or if it is smaller than `least` mm2. Everything standing on it goes too.
    Nothing below z0 is touched.
    """
    M, prev, gone = JoinType.Miter, None, []
    for k in range(int(z0 / dz), int(body.bounding_box()[5] / dz) + 1):
        kept = CrossSection()
        for p in body.slice((k + .5) * dz).decompose():
            core = p.offset(-neck / 2, M).offset(neck / 2, M)
            if core.area() < least or (prev is not None and (core ^ prev).area() < .3 * core.area()):
                gone.append(Manifold.extrude(p.offset(.03, M), dz + .002).translate((0, 0, k * dz)))
            else:
                kept = kept + core
        prev = kept
    return body - Manifold.batch_boolean(gone, OpType.Add) if gone else body


def stout(m, body, top=8., dz=.25):
    """Thicken the little posts left between two drain slits, which are too thin to print from the bed up.

    A thickened post runs straight up from the bed until it has merged into the wall above the slits.
    """
    M, posts, done = JoinType.Miter, [], []                 # a post is [outline, top]
    for k in range(int(top / dz)):
        z = (k + .5) * dz + LIFT
        now = m.slice(z)
        done += [q for q in posts if (q[0] ^ now).area() >= .98 * q[0].area()]
        posts = [q for q in posts if (q[0] ^ now).area() < .98 * q[0].area()]
        for p in now.decompose():
            if p.area() < 1.3:
                for grow in (.22, .32, .42):                # until two printed lines fit side by side
                    q = p.offset(grow, M)
                    if q.offset(-.4, M).area() > .005:
                        break
                if not any((q - o[0]).area() < .01 for o in posts):
                    posts.append([q, 0])
        for q in posts:
            q[1] = (k + 1) * dz + LIFT
    done += posts
    print(f"    {len(done)} posts thickened")
    for q, h in done:
        m = m + (Manifold.extrude(q, h) ^ body)
    return m


# ---------- Khmer details ----------
def arch(half, sill, spring, steps=3, riser=1.6):
    """Corbelled arch: stone courses step inward, each with a sloped underside."""
    x, z, right = half, spring, [(half, spring)]
    dx = half / (steps + .55)
    for _ in range(steps):
        x, z = x - dx, z + dx * 2.1
        right += [(x, z), (x, z + riser)]
        z += riser
    z += x * 2.1
    pts = [(-half, sill), (half, sill)] + right + [(0, z)] + [(-a, b) for a, b in reversed(right)]
    return pts, z


def flame(half, z0, shoulder, apex, tongues=4, lip=.5):
    """Flame-edged pediment. Each tongue leans out steeply, then steps in."""
    right = [(half, z0), (half, shoulder)]
    for i in range(1, tongues + 1):
        t = i / tongues
        w = half * (1 - t) ** .8
        z = shoulder + (apex - shoulder) * t
        if i < tongues:
            right += [(w, z - lip * S * .9), (w + lip * .9, z)]
        else:
            right += [(.6, apex)]
    return [(-x, z) for x, z in reversed(right)] + right


def leaf(w, h, t):
    """Flat flame-shaped roof leaf (antefix) facing -y, standing on z = 0, blunt at the tip."""
    k = w / 2
    pts = [(-k * .8, -.4), (k * .8, -.4), (k * .8, 0), (k, k * .2 * SC), (k * .92, h * .42), (k * .62, h * .66), (.42, h), (-.42, h),
           (-k * .62, h * .66), (-k * .92, h * .42), (-k, k * .2 * SC), (-k * .8, 0)]
    m = along_y(pts, -t / 2, t / 2)
    vein = along_y([(-.4, h * .15), (.4, h * .15), (.4, h * .6), (0, h * .6 + .4 * SC), (-.4, h * .6)], -t, -t / 2 + .4) if w > 4 else None
    return m if vein is None else m - vein


def colonette(x, y, z0, z1, r, rings=3):
    """Octagonal door post with rings."""
    lv, H = [(z0, ngon(r * 1.25)), (z0 + (z1 - z0) * .1, ngon(r * 1.25)), (z0 + (z1 - z0) * .1 + .4, ngon(r))], z1 - z0
    for i in range(rings):
        z = z0 + H * (.32 + .48 * i / max(1, rings - 1))
        lv += [(z, ngon(r)), (z + .3 * r * SC, ngon(r * 1.3)), (z + .3 * r * SC + .6, ngon(r * 1.3)), (z + .3 * r * SC + .9, ngon(r))]
    lv += [(z1 - .4 * r * SC, ngon(r)), (z1, ngon(r * 1.4))]
    return stack(lv).translate((x, y, 0))


def slit(p, axis, length, w=1.8, h=4.5):
    """Upright drain or air slit with a pointed top."""
    x, y, z = p
    pts = [(-w / 2, z), (w / 2, z), (w / 2, z + h - w * 1.45), (0, z + h), (-w / 2, z + h - w * 1.45)]
    if axis == "y":
        return along_y([(x + a, b) for a, b in pts], min(y, y + length), max(y, y + length))
    return along_x([(y + a, b) for a, b in pts], min(x, x + length), max(x, x + length))


def write_stl(m, path):
    me = m.to_mesh()
    v = np.asarray(me.vert_properties)[:, :3]
    t = np.asarray(me.tri_verts)
    tri = v[t]
    tri[:, :, 2] -= v[:, 2].min()
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    L = np.linalg.norm(n, axis=1)
    keep = L > 0
    rec = np.zeros(int(keep.sum()), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = (n[keep] / L[keep][:, None]), tri[keep]
    with open(path, "wb") as f:
        f.write(b"Angkor aquarium set V3".ljust(80, b" ") + np.uint32(len(rec)).tobytes() + rec.tobytes())


# ---------- hollowing ----------
def hip(cx, cy, hx, hy, eave):
    """Chamber with vertical walls and a steep hipped roof, so its ceiling needs no support."""
    t, low = min(hx, hy), min(eave, -1) - 1
    pts = [(cx + a * hx, cy + b * hy, z) for a in (-1, 1) for b in (-1, 1) for z in (low, eave)]
    return hull(*pts, *[(cx + a * (hx - t + .01), cy + b * (hy - t + .01), eave + t * SC) for a in (-1, 1) for b in (-1, 1)])


def room(body, cx, cy, hx, hy, top=100., wall=None):
    """Tallest hip chamber on this footprint that leaves a wall everywhere. Returns (solid, apex height)."""
    wall = WALL if wall is None else wall
    t = min(hx, hy)

    def fits(e):
        big = hip(cx, cy, hx + wall, hy + wall, e).trim_by_plane((0, 0, 1), .3)
        return (big - body).volume() < .02
    lo, hi = -t * SC, top - t * SC
    if not fits(lo):
        raise ValueError(f"no room at {cx, cy, hx, hy}")
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fits(mid) else (lo, mid)
    return hip(cx, cy, hx, hy, lo), lo + t * SC


def relief(pts, face, depth, sunk=False, full=False):
    """Carving on a face looking toward -y, sheared so its lower edges (or a sunk panel's head) are printable.

    The shear also tips the top edge up and away from the wall, which slices as a loose strip on small
    carvings. full=True fills in behind it, so the top is flat.
    """
    m = along_y(pts, -depth if not sunk else -1, .3 if not sunk else depth)
    lean = lambda k: m.transform(np.array([[1, 0, 0, 0], [0, 1, 0, face], [0, -k, 1, -k * depth if not sunk else 0]], float))
    return add([lean(SC * j / 8) for j in range(9)]) if full else lean(SC)


from manifold3d import JoinType  # noqa: E402


def _off(cs, d):
    return cs.offset(d, JoinType.Miter, 2.0) if not cs.is_empty() else cs


def _inside(cs, P):
    """Even-odd test of points against a cross-section."""
    r = np.zeros(len(P), bool)
    for q in cs.to_polygons():
        a, b = np.asarray(q), np.roll(np.asarray(q), -1, 0)
        hit = (a[None, :, 1] > P[:, None, 1]) != (b[None, :, 1] > P[:, None, 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            x = a[None, :, 0] + (P[:, None, 1] - a[None, :, 1]) / (b[None, :, 1] - a[None, :, 1]) * (b[None, :, 0] - a[None, :, 0])
        r ^= ((hit & (x > P[:, None, 0])).sum(1) % 2).astype(bool)
    return r


OUTERS = []      # outer shapes before hollowing, for the overhang scan
PLAIN = {}          # part name: the solid before its hairline splits, for measuring trapped air


LIFT = .03       # keeps the hollowing steps off every height at which a 0.2 or 0.25 mm print samples the model


def _grow(cs, d):
    """Widen by the same distance everywhere, corners included."""
    return cs.offset(d, JoinType.Round, 2, 8) if not cs.is_empty() else cs


def _apart(b, o, gap):
    if o.is_empty():
        return True
    q = o.bounds()
    return b[0] > q[2] + gap or q[0] > b[2] + gap or b[1] > q[3] + gap or q[1] > b[3] + gap


def _prune(body, out, wall, dz, N, g, lim=.116):
    """From the bed upwards, clear whatever steps out too far for the printer, plus inside slivers thinner than a line.

    Clearing continues upward by itself until the gap has closed at a printable slope. Clean parts are untouched.
    """
    prev, below, extra, touched = None, None, [], 0.
    for k in range(N):
        s, skin = out.slice((k + .5) * dz + LIFT), body.slice((k + .5) * dz + LIFT)
        inside = _off(skin, -(wall - .06))
        fine = _off(skin - _off(_off(skin, -.19), .24), .1)      # thin detail that belongs to the design
        bad = (s - _off(_off(s, -.19), .24)) - (fine - inside)
        if prev is not None:
            own = _grow(skin - _grow(below, .112), .03)     # steps that belong to the design itself
            bad = bad + ((s - _grow(prev, g + .016)) ^ inside) + (s - _grow(prev, lim) - inside - (own ^ _grow(prev, max(.2, lim))))
        bad = _off(_off(bad, -.003), .055) ^ skin
        if bad.area() > .0005:
            rest = s - bad
            bad = bad + _off((rest - _off(_off(rest, -.15), .2)) - (fine - inside), .05) ^ skin
            touched += (bad - inside).area() * dz
            extra.append(Manifold.extrude(bad, dz + .002).translate((0, 0, k * dz + LIFT)))
            s = s - bad
        prev, below = s.simplify(.006), skin
    if touched > .5:
        print(f"    clean-up touched {touched:.1f} mm3 of outer wall")
    return out - Manifold.batch_boolean(extra, OpType.Add) if extra else out


def foot(body, width, thick=1.6):
    """Flat ring inside the base of a hollow piece, so it grips the bed. Eight layers, which print solid. Take it away from the cavity."""
    P = body.slice(.3)
    return Manifold.extrude(P.offset(.5, JoinType.Miter) - P.offset(-width, JoinType.Miter), thick + 5).translate((0, 0, -5))


def underfill(body, rise=1.2, dz=.1):
    """Fill under every surface that steps outward faster than `rise` allows, from the top down. For smooth shapes that have been enlarged."""
    N, top, slabs = int(body.bounding_box()[5] / dz), CrossSection(), []
    for k in range(N - 1, -1, -1):
        c = body.slice((k + .5) * dz)
        want = top.offset(-dz / rise, JoinType.Round, 2, 8) - c if not top.is_empty() else top
        want = want.simplify(.004)
        if want.area() > .002:
            slabs.append(Manifold.extrude(want.offset(.01, JoinType.Miter), dz + .002).translate((0, 0, k * dz)))
            c = c + want
        top = c.simplify(.004)
    more = body + Manifold.batch_boolean(slabs, OpType.Add) if slabs else body
    print(f"    {more.volume() - body.volume():.0f} mm3 filled in under shallow surfaces")
    return more


def widen(body, cavity, wall, z0=0., rise=1., dz=.1):
    """Enlarge a hand-drawn cavity: from the top down it spreads as fast as a ceiling at `rise` allows, always a wall away from the outside. Nothing below z0 changes."""
    OUTERS.append(body)
    N, g = int(body.bounding_box()[5] / dz), dz / rise
    at = [(k + .5) * dz + LIFT for k in range(N)]
    room_ = [_off(body.slice(z), -wall) for z in at]
    near = max(1, round(.5 / dz))                          # stay clear of ledges just above and below
    prev, slabs = CrossSection(), []
    for k in range(N - 1, int(z0 / dz), -1):
        R = room_[k]
        for j in range(max(0, k - near), min(N, k + near + 1)):
            R = R ^ room_[j]
        R = _off(_off(R, -2), 2)                            # no narrow pockets inside the ornaments
        own = cavity.slice(at[k])
        now = (own + ((prev.offset(g * .96, JoinType.Bevel) if not prev.is_empty() else prev) ^ R)).simplify(.005)
        if not now.is_empty():
            slabs.append(Manifold.extrude(now, dz + .002).translate((0, 0, k * dz + LIFT)))
        prev = now
    return cavity + Manifold.batch_boolean(slabs, OpType.Add)


def hollow(body, wall=None, pocket=2.4, dz=.25, vent=True, tol=.01, rise=2.5, shy=0., lim=None, front=9):
    """Hollow any solid from below so that it prints without support and holds no infill.

    Works down from the top in layers. A chamber starts as a thin ridge and may only widen as fast as a
    printable ceiling allows, always staying a wall away from the outside. Thick zones that a chamber cannot
    reach get a chamber of their own, with a partition that runs down to the bed. Every chamber gets an
    air slit at its highest point and a water slit at its foot, towards the back wherever possible.
    lim is how far the outside may step out per layer before the clean-up trims it.
    front is how many mm longer another way out may be before a slit opens at the front.
    """
    wall = WALL if wall is None else wall
    body = body.translate((0, 0, -body.bounding_box()[2]))
    OUTERS.append(body)
    N, g, m = int(body.bounding_box()[5] / dz), dz / rise, 4
    sec = [body.slice((k + .5) * dz + LIFT).simplify(.004) for k in range(N)]
    slim = [_off(c, -.35).simplify(max(tol, .02)) for c in sec]
    for step in (1, 2, 4):                                  # after this, slim[k] covers 8 layers starting at k
        slim = [slim[k] ^ slim[min(k + step, N - 1)] for k in range(N)]
    cells, done, info, cache = [], [], [], {}

    def grown(o):
        if id(o) not in cache:
            cache[id(o)] = (o, _off(o, wall + .01))
        return cache[id(o)][1]
    for k in range(N - 1, -1, -1):
        R = _off(sec[k], -wall).simplify(max(tol, .02))
        if not R.is_empty():
            R = (R ^ slim[max(0, k - m)] ^ slim[max(0, k - 2)]).simplify(tol)
        if k + m >= N:
            R = CrossSection()
        new = []
        for i, c in enumerate(cells):
            c = (c.offset(g, JoinType.Bevel) if not c.is_empty() else c) ^ R
            if not c.is_empty():
                b = c.bounds()
                for o in new + cells[i + 1:]:
                    if _apart(b, o, wall + .1):
                        continue
                    c = c - grown(o)
            c = c.simplify(max(tol, .01))
            old = cells[i]                                  # unchanged layers share one outline, which keeps files small
            near = min(.12, .002 * c.area())
            if abs(c.area() - old.area()) < near and (c - old).area() < near and (old - c).area() < near:
                c = old
            new.append(c)
        if not R.is_empty() and k * dz > 2.5:
            U = R
            for c in new:
                U = U - _off(c, wall + .02)
            U = _off(_off(U, -.3), .3)
            for part in U.decompose():
                if _off(part, -pocket).is_empty():
                    continue
                lo, hi = pocket, 60.
                for _ in range(16):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if _off(part, -mid).is_empty() else (mid, hi)
                seed = _off(part, -(lo - .02))
                seed = max(seed.decompose(), key=lambda s: s.area()) if not seed.is_empty() else seed
                if not seed.is_empty():
                    new.append(seed)
                    q = np.concatenate([np.asarray(p) for p in seed.to_polygons()])
                    info.append((len(new) - 1, k, q))
        cells = new
        done.append((k, list(cells)))
    done = dict(done)
    slabs, runs = [], {}
    for k in range(N - 1, -1, -1):
        for i, c in enumerate(done[k]):
            if i in runs and runs[i][0] is c:
                runs[i][2] = k
            else:
                if i in runs:
                    slabs.append(runs[i])
                runs[i] = [c, k, k]
    slabs = [Manifold.extrude(c, (a - b + 1) * dz + .002 + (LIFT if b == 0 else 0)).translate((0, 0, b * dz + (LIFT if b else 0))) for c, a, b in slabs + list(runs.values()) if c.area() > .02]
    out = body - Manifold.batch_boolean([s for s in slabs if not s.is_empty()], OpType.Add) - box(-300, 300, -300, 300, -1, 0)
    if not vent:                                            # small parts: open underneath, filled by dunking them upside down
        return _prune(body, out, wall, dz, N, g)

    apex = {i: k for i, k, _q in info}

    def passage(i, k, pts, w, h, air, z=None):
        """Shortest slit from a chamber to open water, or to a neighbour that already has one."""
        best = None
        others = [c for j, c in enumerate(done[k]) if not c.is_empty() and
                  ((apex[j], -j) > (apex[i], -i) if air else j < i)]
        for ax, sg, cost in (("y", 1, 0), ("x", 1, 3), ("x", -1, 3), ("y", -1, front)):
            t = np.arange(0, 60, .2)
            for p in pts:
                L = np.stack([p[0] + (sg * t if ax == "x" else 0 * t), p[1] + (sg * t if ax == "y" else 0 * t)], 1)
                free = ~_inside(sec[k], L)
                near = np.zeros(len(t), bool)
                for c in others:
                    near |= _inside(c, L)
                hit = np.nonzero(free | near)[0]
                if not len(hit):
                    continue
                price = t[hit[0]] + cost
                if shy:                                     # avoid running just under a sloping surface
                    price += shy * .2 * (~_inside(sec[min(N - 1, k + int((h + 1) / dz))], L[:hit[0] + 1])).sum()
                if best is None or price < best[0]:
                    best = (price, ax, sg, p, t[hit[0]] + .8)
        if best is None:
            raise ValueError("chamber cannot be vented")
        _, ax, sg, p, L = best
        return slit((p[0], p[1], k * dz if z is None else z), ax, sg * L, w, h)
    slits = []
    for i, k, q in info:
        c = q.mean(0)
        far = q[np.argsort(np.linalg.norm(q - c, axis=1))[-2:]]
        cand = [c, *far, *[(c + f) / 2 for f in far]]
        k1 = max(0, k - int(3.2 / dz))
        cand = [p for p in cand if _inside(done[k1][i], np.array([p]))[0]] or [q[0]]
        if k * dz > 7:                                      # low chambers breathe through their water slit
            slits.append(passage(i, k1, cand, 1.4, 3.3, True))
        foot = done[4][i]
        if not foot.is_empty():
            f = np.concatenate([np.asarray(p) for p in _off(foot, -min(1.0, .3)).to_polygons() or foot.to_polygons()])
            f = f[np.linspace(0, len(f) - 1, min(len(f), 24)).astype(int)]
            slits.append(passage(i, 4, [*f, *((f + np.roll(f, 1, 0)) / 2)], 1.8, min(5.4, k * dz + .6), False, -.6))
    print(f"    {len(info)} chambers")
    cuts = add(slits)
    return _prune(body, out - cuts, wall, dz, N, g, lim or (g + .02 if shy else .116))
