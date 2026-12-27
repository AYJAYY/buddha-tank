"""Natural stone pieces."""
from solid import *


def turned(z, r, wall=WALL, k_out=1.0, k_in=.85):
    """Shell from a table of radii r[height, angle]. Returns the solid and its hollow.

    First the outside is limited so it never grows faster than a printable slope; then the hollow
    is found from the top down so that every ceiling inside is printable as well.
    """
    n, dz = r.shape[1], np.diff(z)
    for k in range(len(dz)):
        r[k + 1] = np.minimum(r[k + 1], r[k] + dz[k] / k_out)
    for _ in range(30):                                     # round off around the stone
        r = (np.roll(r, 1, 1) + 2 * r + np.roll(r, -1, 1)) / 4
    for _ in range(12):                                     # soften creases; averaging keeps the slope limit
        r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
    a = 2 * np.pi * np.arange(n) / n
    c = np.stack([np.cos(a), np.sin(a)], 1)
    lean = np.gradient(r, z, axis=0)
    inner = r - wall * np.minimum(np.sqrt(1 + lean ** 2), 2.4)
    for k in range(len(dz) - 1, -1, -1):
        inner[k] = np.minimum(inner[k], inner[k + 1] + dz[k] / k_in)
    top = int(np.nonzero(inner.min(1) > .15)[0][-1])
    body = stack([(z[k], c * r[k][:, None]) for k in range(len(z))])
    levels = [(-1, c * inner[0][:, None])] + [(z[k], c * inner[k][:, None]) for k in range(1, top + 1)]
    tip = float(inner[top].max())
    levels.append((z[top] + tip * k_in, c * .02))
    return body, stack(levels), z[top] + tip * k_in


def pebble_stack(stones, seed):
    """Balanced river stones. stones = (width, depth, height, offset x, offset y, tilt), bottom to top."""
    rng, n = np.random.default_rng(seed), 180
    a = 2 * np.pi * np.arange(n) / n
    total = sum(s[2] for s in stones)
    z = np.append(np.arange(0, total - .2, .3), total)
    rho = np.arange(0, 40, .1)
    r, zb = np.zeros((len(z), n)), 0.
    for i, (w, d, h, ox, oy, tilt) in enumerate(stones):
        yaw, p1, p2, way = rng.uniform(0, 6.28, 4)
        yaw = yaw if i else 0
        x, y = rho[:, None] * np.cos(a) - ox, rho[:, None] * np.sin(a) - oy
        t = np.arctan2(y, x)
        q = np.hypot((x * np.cos(yaw) + y * np.sin(yaw)) / (w / 2), (-x * np.sin(yaw) + y * np.cos(yaw)) / (d / 2))
        q /= 1 + .05 * np.cos(2 * t + p1) + .035 * np.cos(3 * t + p2)
        lift = math.tan(math.radians(tilt)) * (x * math.cos(way) + y * math.sin(way))
        waist = zb + h * (.54 if i else .36)
        low, up = waist - zb + (1.2 if i else 9), zb + h - waist + (1.0 if i < len(stones) - 1 else 0)
        for k, zz in enumerate(z):
            v = zz - waist - lift
            inside = q ** 2.3 + np.abs(v / np.where(v < 0, low, up)) ** 2 - 1
            hit = (inside[:-1] < 0) & (inside[1:] >= 0)
            j = np.where(hit.any(0), len(rho) - 2 - np.argmax(hit[::-1], 0), 0)
            f0, f1 = inside[j, np.arange(n)], inside[j + 1, np.arange(n)]
            r[k] = np.maximum(r[k], np.where(hit.any(0), rho[j] + .1 * f0 / (f0 - f1), 0))
        zb += h
    r[-1] = np.minimum(r[-1], .8)
    r = np.maximum(r, .5)
    return turned(z, r)


def zen_towers():
    """Balanced river stones. Undersides reach 45 degrees: clean on the owner's 30 degree support setting."""
    out = []
    for name, stones, seed in (
            ("13a_zen_tower_tall", [(50, 42, 20, 0, 0, 0), (38, 33, 13.5, 1, 0, 4), (25, 23, 9.5, -.5, .5, -3), (37, 32, 13, .5, 0, 3),
                                    (27, 24, 9.5, 1, 0, -5), (20, 18, 8, 0, .5, 4), (15.5, 14, 7.5, 0, 0, 0)], 4),
            ("13b_zen_tower_short", [(52, 43, 15.5, 0, 0, 0), (42, 36, 17, 1, 0, 5), (31, 27, 13, -1, 0, -6), (19, 17, 9.5, 0, 0, 0)], 9)):
        body, cavity, tip = pebble_stack(stones, seed)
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
