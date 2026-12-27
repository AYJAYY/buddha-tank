"""Natural stone pieces."""
from solid import *


RIM = 1.19          # how far an underside may step out per mm of height: 40 degrees from flat


def shell(z, r, wall=WALL, k_in=.85, most=1.6):
    """Hollow for a table of radii r[height, angle], found from the top down so every ceiling inside is printable."""
    n, dz = r.shape[1], np.diff(z)
    a = 2 * np.pi * np.arange(n) / n
    c = np.stack([np.cos(a), np.sin(a)], 1)
    lean = np.gradient(r, z, axis=0)
    inner = r - wall * np.minimum(np.sqrt(1 + lean ** 2), most)
    inner[z > z[-1] - 1.0] = 0                              # a flat top would otherwise leave a paper-thin roof
    for k in range(len(dz) - 1, -1, -1):
        inner[k] = np.minimum(inner[k], inner[k + 1] + dz[k] / k_in)
    top = int(np.nonzero(inner.min(1) > .15)[0][-1])
    levels = [(-1, c * inner[0][:, None])] + [(z[k], c * inner[k][:, None]) for k in range(1, top + 1)]
    tip = float(inner[top].max())
    levels.append((z[top] + tip * k_in, c * .02))
    return stack(levels), z[top] + tip * k_in


def pebble(v, a, w, d, up, low, ox, oy, tilt, way, yaw, egg):
    """One whole river stone: its radius from the tower's axis at heights v (from its waist) and angles a.

    Rounded all the way round; where the underside would get too flat to print it carries on as a 40 degree cone.
    """
    rho = np.arange(0, 40, .1)
    x, y = rho[:, None] * np.cos(a) - ox, rho[:, None] * np.sin(a) - oy
    t = np.arctan2(y, x) - yaw
    q = np.hypot((x * np.cos(yaw) + y * np.sin(yaw)) / (w / 2), (-x * np.sin(yaw) + y * np.cos(yaw)) / (d / 2))
    q /= 1 + egg * np.cos(t) + .035 * np.cos(2 * t + 5 * yaw) + .03 * np.cos(3 * t + way)
    lift = math.tan(math.radians(tilt)) * (x * math.cos(way) + y * math.sin(way))
    r = np.zeros((len(v), len(a)))
    for k, vv in enumerate(v):
        u = vv - lift
        inside = q ** 2.5 + np.abs(u / np.where(u < 0, low, up)) ** 2.1 - 1
        hit = (inside[:-1] < 0) & (inside[1:] >= 0)
        j = np.where(hit.any(0), len(rho) - 2 - np.argmax(hit[::-1], 0), 0)
        f0, f1 = inside[j, np.arange(len(a))], inside[j + 1, np.arange(len(a))]
        r[k] = np.where(hit.any(0), rho[j] + .1 * f0 / np.where(hit.any(0), f0 - f1, 1), 0)
    for k in range(len(v) - 1, 0, -1):
        r[k - 1] = np.maximum(r[k - 1], r[k] - (v[k] - v[k - 1]) * RIM)
    return r


def pebble_stack(stones, touch=.66):
    """Balanced river stones, bottom to top: (width, depth, above waist, below waist, offset x, y, tilt, tilt direction, turn, egg).

    Every stone is complete and rests on the one below over `touch` of its width, so a sharp crease runs all round
    each joint. Nothing is smoothed across the joints: that is what once made the stones melt together.
    """
    a = 2 * np.pi * np.arange(200) / 200
    v = np.concatenate([np.arange(-30, 4, .15), np.arange(4, 14, .04)])     # finer where the tops flatten out
    made, waist = [], 0.
    for i, (w, d, up, low, ox, oy, tilt, way, yaw, egg) in enumerate(stones):
        r = pebble(v, a, w, d, up, low, ox, oy, tilt, math.radians(way), math.radians(yaw), egg)
        mid, wide = r.mean(1), r.mean(1).max()
        k0 = int(np.argmax(mid))
        foot = v[np.nonzero(mid[:k0] <= (touch if i else .8) * wide)[0][-1]]
        seat = 0.
        if i:
            m0 = made[-1][1].mean(1)
            k1 = int(np.argmax(m0))
            seat = made[-1][0] + v[k1 + np.nonzero(m0[k1:] >= touch * wide)[0][-1]]
        waist = seat - foot
        made.append((waist, r))
    total = waist + stones[-1][2]
    z = np.append(np.arange(0, total - .6, .15), total - np.array([.6, .45, .3, .2, .12, .06, .02]))
    r = np.zeros((len(z), len(a)))
    for at, one in made:
        r = np.maximum(r, np.stack([np.interp(z - at, v, one[:, j], right=0) for j in range(len(a))], 1))
    # the outside is a true union of the stones, which keeps the creases exact; the table is only for the hollow
    c = np.stack([np.cos(a), np.sin(a)], 1)
    solids = []
    for at, one in made:
        use = np.nonzero(one.min(1) > .25)[0]
        use = use[(v[use] + at > -.2) & (v[use] >= v[int(np.argmax(one.mean(1)))] - 14)]
        rows = [(at + v[k], c * one[k][:, None]) for k in use]
        solids.append(stack(rows).simplify(.01))
    return (add(*solids) ^ box(-60, 60, -60, 60, 0, 200), *shell(z, np.maximum(r, .3)))


def zen_towers():
    """Balanced river stones. Undersides reach 40 degrees: clean on the owner's 30 degree support setting."""
    out = []
    for name, stones in (
            ("13a_zen_tower_tall", [(50, 43, 9.5, 10, 0, 0, 0, 0, 0, .04), (41, 36, 8, 7.5, 1.2, -.5, 4, 200, 25, .05), (33, 29, 7, 6.5, -1.5, .5, 5, 20, -30, .05),
                                    (37, 31, 7, 6.5, 1.0, 0, 5, 170, 10, .05), (26, 23, 6, 5.5, -.8, .4, 6, 330, 50, .05), (18, 15.5, 5, 4.6, .6, 0, 0, 0, -15, .04)]),
            ("13b_zen_tower_short", [(50, 43, 9, 9, 0, 0, 0, 0, 0, .05), (41, 36, 8.5, 7.8, -1.5, 0, 5, 10, -25, .05), (32, 28, 7.2, 6.6, 1.4, -.4, 6, 190, 35, .05),
                                     (20, 17.5, 5.5, 5, -.6, 0, 0, 0, 0, .05)])):
        body, cavity, tip = pebble_stack(stones)
        w = max(s[0] for s in stones)
        vents = [slit((0, 0, tip - 4.4), "y", 20, 1.4, 3.6), slit((0, 0, -1), "y", w, 1.8, 5.5)]
        out.append((name, whole(cut(body, cavity, vents), name), []))
    return out


def boulder(rng, cx, cy, rx, ry, h, sides=9, lean=(62, 82), crown=(18, 42)):
    """Crisp fractured rock: large flat faces, none of them leaning outward."""
    body = box(-rx * 1.3, rx * 1.3, -ry * 1.3, ry * 1.3, 0, h)
    turn0 = rng.uniform(0, 40)
    for ring, (slopes, hz, reach) in enumerate(((lean, .3, 1.0), (crown, .82, .68))):
        n = sides if ring == 0 else max(4, sides - 4)
        for i in range(n):
            az = turn0 + (i + rng.uniform(-.28, .28) + ring * .4) * 360 / n
            a = math.radians(az)
            d = reach * rx * ry / math.hypot(ry * math.cos(a), rx * math.sin(a)) * rng.uniform(.88, 1.08)
            body = body - halfspace(az, rng.uniform(*slopes), (d * math.cos(a), d * math.sin(a), h * hz), 150)[0]
    top = halfspace(rng.uniform(0, 360), rng.uniform(6, 14), (0, 0, h), 150)[0]
    return (body - top).translate((cx, cy, 0))


def strata(rng, body, levels, step=.5):
    """Layered rock: above each bedding plane the stone is set back, leaving clean upward ledges."""
    for z in levels:
        x0, y0, _, x1, y1, z1 = body.bounding_box()
        cx, cy, kx, ky = (x0 + x1) / 2, (y0 + y1) / 2, 1 - 2 * step / (x1 - x0), 1 - 2 * step / (y1 - y0)
        n = (rng.uniform(-.09, .09), rng.uniform(-.09, .09), 1)
        low = body - above(body, n, (cx, cy, z))
        body = add(low, body.translate((-cx, -cy, 0)).scale((kx, ky, 1)).translate((cx, cy, 0)))
    return body


def scatter():
    rng = np.random.default_rng(12)
    out = []
    # fallen column, half sunk, with bands and a broken end
    prof = [(-6.5, 0), (6.5, 0), (6.5, 5.5), (3.6, 9.6), (-3.6, 9.6), (-6.5, 5.5)]
    band = [(-7.3, 0), (7.3, 0), (7.3, 5.8), (4, 10.4), (-4, 10.4), (-7.3, 5.8)]
    col = add(along_x(prof, -30, 30), [along_x(band, x, x + 2.4) for x in (-28.5, -23, -4, 1.4, 18)])
    col = col - halfspace(25, 62, (25, 0, 4), 150)[0] - halfspace(-40, 72, (24, -4, 3), 150)[0] - halfspace(175, 78, (-29.4, 0, 6), 150)[0]
    out.append(("08a_fallen_column", col))
    P = [chamfered(r, r, 1.2) for r in (9, 8, 7.2, 7.9)]
    st = stack([(0, P[0]), (4, P[0]), (4.6, P[1]), (6.5, P[1]), (7.4, P[2]), (13, P[2]), (13 + .7 * SC, P[3]), (16, P[3]), (16.4, P[2]), (30, P[2])])
    st = st - halfspace(-50, 42, (0, 0, 22), 150)[0] - halfspace(60, 58, (2, 3, 21), 150)[0]
    out.append(("08b_column_stump", st))
    # carved block with a lotus flower on its top face
    bl = block(-13, 13, -9.5, 9.5, 0, 14, b=1, d=0.01, t=.8)
    flower = [prism(ngon(2.2, 8), 13.5, 15.6)] + [prism(np.array([(1.6, -.6), (4, -1.9), (7, 0), (4, 1.9), (1.6, .6)]), 13.5, 14.9).rotate((0, 0, 45 * i)) for i in range(8)]
    bl = add(bl, flower) - halfspace(40, 56, (9.6, 7, 9), 150)[0]
    out.append(("08c_carved_block", bl))
    li = add(along_x([(-7, 0), (7, 0), (7, 9), (6, 11.5), (-6, 11.5), (-7, 9)], -23, 21),
             [relief([(x - 2.6, 3.4), (x + 2.6, 3.4), (x + 2.6, 5.4), (x + .5, 8.6), (x - .5, 8.6), (x - 2.6, 5.4)], -7, .9) for x in range(-18, 16, 7)])
    li = li - halfspace(15, 60, (15.5, 0, 5), 150)[0] - halfspace(-50, 66, (15, -5, 4), 150)[0] - halfspace(190, 80, (-22.4, 0, 6), 150)[0]
    out.append(("08d_lintel_fragment", li ^ box(-90, 90, -90, 90, 0, 60)))
    out.append(("08e_rubble_large", add(boulder(rng, 0, 0, 14, 11, 17, 7), boulder(rng, 11, -5, 8, 7, 9, 6))))
    out.append(("08f_rubble_small", add(boulder(rng, 0, 0, 9, 8, 11, 6), boulder(rng, -7, 4, 6, 5, 6.5, 5))))
    return [(n, whole(hollow(whole(m, n), pocket=1.0 if n[:3] == '08c' else 1.4, vent=False, rise=2.0 if n[:3] == '08c' else 2.5), n), []) for n, m in out]


def cave_temple():
    """Rock mound with a Khmer doorway; the whole inside is one cave."""
    from temple import porch
    rng = np.random.default_rng(31)
    rocks = [boulder(rng, 2, 6, 33, 25, 60, 9, (71, 82), (28, 50)), boulder(rng, -26, 4, 21, 23, 40, 8, (71, 82)), boulder(rng, 28, 6, 19, 21, 33, 8, (71, 82)),
             boulder(rng, -30, -15, 14, 12, 19, 7), boulder(rng, 31, -13, 13, 11, 15, 7), boulder(rng, 4, 22, 24, 10, 38, 7, (71, 82))]
    body = add(*[strata(rng, r, lv) for r, lv in zip(rocks, ([24, 37, 48], [14, 27], [12, 23], [9], [7], [18]))])
    face = -26.0
    door = porch(16.2, 6, 9, face, 51)
    neck = along_y(flame(15.4, 0, 10, 49.5, 4), face + 1, 0)
    body = add(body, door, neck) ^ box(-100, 100, -100, 100, 0, 100)
    pts = arch(12.6, 6, 9)[0]
    body = whole(body - along_y(pts, -60, face + 9) - along_y(arch(12.6, -1, 9)[0], face + 8, face + 34), "cave")      # open floor inside
    m = stout(hollow(body, tol=.02, rise=1.35, shy=6), body)
    return [("09_cave_temple", whole(m, "cave"), [("doorway", (0, face + 1, 7.6), 0)])]


def cliff_shrine():
    """Tall crag with a stair climbing to a shrine niche."""
    from temple import porch
    rng = np.random.default_rng(44)
    rocks = [boulder(rng, 0, 9, 27, 20, 78, 9, (72, 82), (30, 52)), boulder(rng, -21, 6, 17, 21, 53, 8, (70, 82)), boulder(rng, 22, 8, 16, 19, 42, 8, (70, 82)),
             boulder(rng, -26, -12, 11, 11, 24, 7), boulder(rng, 26, -11, 11, 10, 16, 7)]
    body = add(*[strata(rng, r, lv) for r, lv in zip(rocks, ([62, 70], [20, 34, 44], [14, 27, 35], [10, 17], [8]))])
    sill, face = 24.0, -11.0
    body = add(body, porch(16, sill, 27, face, 69), along_y(flame(15.2, 0, 28, 67.5, 4), face + 1, 12))
    n = 8
    body = add(body, [box(-9.5, 9.5, face - 15 + i * 15 / n, face + 2, 0, 5 + (i + 1) * (sill - 5) / n) for i in range(n)],
               [hull(*[(s * 10.4 + q, y, z) for q in (-1.3, 1.3) for y, z in ((face - 16, 0), (face + 2, 0), (face + 2, sill + 2), (face - 1.5, sill + 2), (face - 16, 8.5))]) for s in (-1, 1)])
    body = (body - along_y(arch(12.5, sill, 27)[0], -60, face + 13)) ^ box(-100, 100, -100, 100, 0, 100)
    return [("10_cliff_shrine", whole(hollow(whole(body, "cliff"), tol=.02, rise=1.35, shy=6), "cliff"), [("niche", (0, face + 2, 25.6), 0)])]
