"""Sandstone temple pieces."""
import solid
from solid import *

SK = 6.0                                   # buried skirt
TIERS = [(18.2, 10.5, 1.2), (15.0, 9.5, 1.1), (11.6, 9.0, .9), (8.2, 8.0, .8)]
BODY, SKIRT, EAVE = 21.0, 23.4, 42.6
JOINTS = [11.0, 16.4, 21.8, 27.2, 32.6]
FACE, SPRING, PEAK = -22.6, 9.0, 53.0     # doors
PORCH, POCKET = 16.2, 7.6                 # half width of a door surround, and how deep the hollow behind it reaches


def porch(half, sill, spring, face, peak, tongues=4):
    """Door surround facing -y: jambs, colonettes and a two-layer flame pediment."""
    front = along_y(flame(half - 1.6, spring - 4, spring + 2.6, peak - 3.4, tongues), face - 1.0, face + 1)
    parts = [along_y(flame(half, 0, spring + 1, peak, tongues), face, face + 6), corbel(front, spring, face)]
    return parts + [colonette(s * (half - 1.75), face - .1, 0, spring + 2, 1.35) for s in (-1, 1)]


def porch_hollow(half, sill, spring, face, peak, opening, depth=None):
    """Space behind a porch front. An open door keeps a stone rim, a false door keeps its back wall."""
    side = []
    for i in range(11):
        t = i / 10
        x = min(half * (1 - t) ** .8 - WALL - .35, (peak - 4 - spring - 1 - (peak - spring - 1) * t) / 2.3)
        if x > .6:
            side.append((x, spring + 1 + (peak - spring - 1) * t))
    x, z = side[-1]
    side = [(side[0][0], -1)] + side + [(0, z + x * 2.3)]
    space = along_y([(-x, z) for x, z in reversed(side[:-1])] + side, face + WALL, face + POCKET)
    if depth is None:
        ring, _ = arch(opening + WALL, -2, spring)
        return space, along_y(ring, face - 1, face + 5.5) - box(-opening, opening, face - 2, face + 7, -3, sill)
    ring, _ = arch(opening + WALL, -2, spring)
    back = along_y(ring, face - 1, face + depth + WALL)
    return space, above(back, (0, -S, 1), (0, face + WALL, sill - WALL - depth * S))


def false_door(half, sill, spring, face, depth=1.2):
    """Closed stone door: a shallow stepped recess with ribbed leaves."""
    pts, top = arch(half, sill, spring)
    recess = along_y(pts, face - 3, face + depth)
    ribs = [along_y([(x - w, sill - 1), (x + w, sill - 1), (x + w, top), (x - w, top)], face + depth - r, face + depth + .5)
            for x, w, r in ((0, .9, 1.1), (-half * .62, .7, .7), (half * .62, .7, .7))]
    return recess, add(ribs) ^ along_y(pts, face - 3, face + depth + .5)


def tower_body(tiers=True):
    """Redented Khmer tower: skirt, coursed walls, cornice and shrinking roof tiers."""
    P = redented(BODY)
    lv = [(0, redented(SKIRT)), (SK - .5, redented(SKIRT)), (SK, off(redented(SKIRT), -.5)), (SK, off(P, 1.2)), (SK + 1.6, off(P, 1.2)),
          (SK + 2.1, off(P, .7)), (SK + 2.1, P)] + course_levels(P, SK + 2.2, EAVE - 5.8, JOINTS, .5)[1:]
    lv += [(EAVE - 5.8 + 2 * SC, off(P, 2)), (EAVE - .4, off(P, 2)), (EAVE, off(P, 1.6))]
    z = EAVE
    for R, h, f in TIERS if tiers else ():
        Q, top = redented(R), z + h
        mid = z + (h - f * SC - 1) * .55
        lv += [(z, Q), (mid - .3, Q), (mid, off(Q, -.4)), (mid + .4 * SC, Q), (top - 1 - f * SC, Q), (top - 1, off(Q, f)),
               (top - .35, off(Q, f)), (top, off(Q, f - .35))]
        z = top
    if tiers:
        lv += [(z, redented(5.4)), (z + .6, redented(5.4))]
    return cut(stack(lv), upright_joints(P, list(zip(JOINTS[:-1], JOINTS[1:])), 7.5, depth=.4, seed=3)), z


def tower_cavity(tiers=True):
    """The inside follows the outside, joint by joint, so the shell stays two lines thick."""
    a, sk = off(redented(BODY), -WALL), off(redented(SKIRT), -WALL)
    lv = [(-1, sk), (SK - 2.6, sk), (SK + 2, a)]
    for z in JOINTS:
        lv += [(z - .3 - .5 * SC, a), (z - .3, off(a, -.5)), (z + .5, off(a, -.5)), (z + 1.0, a)]
    if not tiers:
        return stack(lv + [(120, a)])
    z, prev, pr = EAVE, a, BODY - WALL
    for R, h, f in TIERS:
        inner, mid = off(redented(R), -WALL), z + (h - f * SC - 1) * .55
        start = z + h - 3.4 * SC                                                # where the next ceiling begins
        lv += [(z - (pr - R + WALL) * SC, prev), (z, inner)]
        if mid + 1.2 < start:
            lv += [(mid - .3 - .4 * SC, inner), (mid - .3, off(inner, -.4)), (mid + .4, off(inner, -.4)), (mid + .8, inner)]
        prev, pr, z = inner, R - WALL, z + h
    neck, r = off(redented(5.4), -WALL - .25), 5.15 - WALL
    lv += [(z - (pr - r) * SC, prev), (z, neck), (z + r * 2.3, neck * .004)]
    return stack(lv)


def roof_ornaments(lost_leaves=(), lost_gables=()):
    """Corner leaves and a small carved gable on every face of every roof tier."""
    orn, z, under = [], EAVE, BODY + 2
    for i, (R, h, f) in enumerate(TIERS):
        inner, outer = 1.16 * R, 1.16 * under
        w = min(5.6, (outer - inner) * .8)
        d = outer - w / 2 - 1.15
        for k in range(4):
            if (i, k) not in lost_leaves:
                orn.append(turn(shift(leaf(w, h * .78, 1.9), 0, -d, z), 45 + 90 * k))
            if i in (1, 2) and (i, k) not in lost_gables:
                g = along_y(flame(R * .46, z - .4, z + h * .3, z + h * 1.02, 3, .4), -R - 1.0, -R + .4)
                pts, _ = arch(R * .2, z + .8, z + h * .3, 1, .4)
                orn.append(turn(g - along_y(pts, -R - 3, -R - .3), 90 * k))
        under, z = R + f, z + h
    return orn


def tower(open_doors, lost_leaves=(), lost_gables=(), half=12.6):
    """Complete tower and its hollow, before any damage."""
    body, top = tower_body()
    bud = stack([(top - .5, ribbed(5.1)), (top + .6, ribbed(5.1)), (top + 2.6, ribbed(5.9)), (top + 4.4, ribbed(5.7)), (top + 7.2, ribbed(4.2)),
                 (top + 9.8, ribbed(2.0)), (top + 11, ribbed(1.1))])
    spec = (PORCH, SK, SPRING, FACE, PEAK)
    body = add(body, bud, roof_ornaments(lost_leaves, lost_gables), *[turn(porch(*spec), 90 * k) for k in range(4)])
    cavity = tower_cavity()
    spaces, rims, late = [], [], []
    for k in range(4):
        if k in open_doors:
            sp, rim = porch_hollow(*spec, half)
            body = cut(body, turn(along_y(arch(half, SK, SPRING)[0], -40, -8), 90 * k))
        else:
            sp, rim = porch_hollow(*spec, 9.5, 1.2)
            r, ribs = false_door(9.5, SK + 2, SPRING, FACE)
            body = add(cut(body, turn(r, 90 * k)), turn(ribs, 90 * k))
        spaces.append(turn(sp, 90 * k))
        rims.append(turn(rim, 90 * k))
    return body, cut(add(cavity, spaces), rims), top


def tall_tower():
    rng = np.random.default_rng(5)
    body, cavity, top = tower((0, 1), {(0, 0), (1, 0), (2, 2), (0, 3), (3, 3)}, {(1, 1), (2, 3)})
    body, cavity = ruin(body, cavity, 226, 25.6, 15, 70, rng, slope=75)                       # one corner collapsed, course by course
    body, cavity = ruin(body, cavity, -42, 25.0, 35, 57, rng, slope=68, spread=60)            # cornice and first roof tier snapped
    body, cavity = ruin(body, cavity, 4, 21.2, 46, 52, rng, slope=70, spread=50, course=3)    # tip of the side pediment
    body, cavity = ruin(body, cavity, 47, 21.4, 58, 66, rng, slope=74, spread=50)
    for az, dist, z, depth, side in ((-45, 24.4, 16.4, 2.6, 8), (133, 24.4, 21.8, 3.0, 9), (46, 24.4, 27.2, 2.6, 9), (134, 26.2, 38.2, 4.0, 40)):
        body, cavity = chip(body, cavity, az, dist, z, depth, side=side)
    body = cut(body, cavity, slit((0, 1, top - 4.6), "y", 14, 1.6, 4.0))
    return [("03_tall_tower", whole(body, "tower"), [("front door", (0, -22, 7.6), 0), ("side door", (22, 0, 7.6), 1)])]


def open_tower():
    """Both sizes. The large one is drawn with walls that come out exactly three printed lines thick once enlarged."""
    out, wall = [], WALL
    for tag, k in sizes("15"):
        try:
            globals()["WALL"] = solid.WALL = wall if k == 1 else 1.26 / k
            body, cavity, vent, doors = _open_tower(0 if k == 1 else 5.8)
        finally:
            globals()["WALL"] = solid.WALL = wall
        if k != 1:                                          # wedges under the roof tiers get thick enough for airy infill, so they are hollowed too
            body, cavity, vent = [p.scale((k,) * 3) for p in (body, cavity, vent)]
            cavity = widen(body, cavity, 1.26, 14)
        else:
            OUTERS.append(None)
        cavity = cavity - foot(body, 6 if k == 1 else 8)
        out.append((tag + "_open_tower", whole(cut(body, cavity, vent), "open tower"), [(n, tuple(c * k for c in p), ax) for n, p, ax in doors]))
    return out


def _open_tower(lift):
    """A larger tower standing on its corners: a 39 mm doorway on all four sides and one more roof tier."""
    small = {k: globals()[k] for k in ("TIERS", "BODY", "SKIRT", "EAVE", "JOINTS", "FACE", "SPRING", "PEAK", "PORCH", "POCKET")}
    globals().update(TIERS=[(25.2, 11.5, 1.2), (21.2, 11.0, 1.2), (17.0, 11.0, 1.1), (12.6, 11.5, 1.0), (8.2, 8.0, .8)], BODY=29.0, SKIRT=31.4, EAVE=63.0,
                     JOINTS=[11.0 + 5.4 * i for i in range(8)], FACE=-30.6, SPRING=18.0, PEAK=76.0, PORCH=23.4, POCKET=9.4)
    try:
        rng = np.random.default_rng(9)
        body, cavity, top = tower((0, 1, 2, 3), {(0, 1), (1, 2), (2, 0), (3, 1), (4, 3)}, {(1, 2), (2, 0)}, half=19.5)
        body, cavity = ruin(body, cavity, 42, 35.0, 46, 92, rng, slope=75)                    # one upper corner collapsed
        body, cavity = ruin(body, cavity, 222, 34.4, 56, 79, rng, slope=68, spread=60)        # cornice snapped opposite
        for az, dist, z, depth, side in ((-45, 33.7, 27.2, 2.6, 8), (135, 33.7, 38.0, 2.6, 9), (-46, 35.9, 58.6, 3.4, 30)):
            body, cavity = chip(body, cavity, az, dist, z, depth, side=side)
        vent = slit((0, 1, top - 4.6 + lift), "y", 14, 1.6, 4.0)
    finally:
        globals().update(small)
    return body, cavity, vent, [("front door", (0, -30, 7.6), 0), ("right door", (30, 0, 7.6), 1),
                                       ("back door", (0, 30, 7.6), 0), ("left door", (-30, 0, 7.6), 1)]


# ---------- Angkor Wat ----------
def small_tower(cx, cy, z0, R, H, n):
    """Small prang: n shrinking tiers and a lotus bud."""
    lv, z, h, r = [(z0 - .6 - 1.6 * SC, redented(R - 1.6)), (z0 - .6, redented(R))], z0, H * .72 / n, R
    for i in range(n):
        f = min(.7, R * .1)
        lv += [(z + h - .7 - f * SC, redented(r)), (z + h - .7, off(redented(r), f)), (z + h, off(redented(r), f))]
        z += h
        r *= .8 if i < n - 1 else .72
        lv.append((z, redented(r)))
    b = z0 + H - z
    lv += [(z + b * .12, redented(r)), (z + b * .4, redented(r * 1.12)), (z + b * .75, redented(r * .75)), (z0 + H, redented(.62))]
    return stack(lv).translate((cx, cy, 0))


def gallery(hx, hy, z, half, wall, roof):
    """Ring of roofed galleries with baluster windows, on a terrace edge."""
    prof = [(-half, z - .5), (half, z - .5), (half, z + wall - 1.5), (half + .5, z + wall - .2), (half + .5, z + wall + .3), (.5, z + wall + roof),
            (-.5, z + wall + roof), (-half - .5, z + wall + .3), (-half - .5, z + wall - .2), (-half, z + wall - 1.5)]
    parts = []
    for s in (-1, 1):
        parts += [along_x([(s * hy + a, b) for a, b in prof], -hx - half, hx + half), along_y([(s * hx + a, b) for a, b in prof], -hy - half, hy + half)]
    cuts = []
    for k, (a, b) in enumerate(((hx, hy), (hy, hx), (hx, hy), (hy, hx))):
        n = int((2 * a - 9) / 2.5)
        for i in range(n):
            x = (i - (n - 1) / 2) * 2.5
            cuts.append(turn(hull(*[(x + q * w, y, zz) for q in (-1, 1) for w, y, zz in ((.75, -b - half - .3, z + .7), (.75, -b - half - .3, z + wall - 1.5),
                                  (.35, -b - half + .55, z + .7), (.35, -b - half + .55, z + wall - 3.2))]), 90 * k))
    return add(parts) - add(cuts)


def _angkor_body():
    """The whole temple, unbroken. Designs 1 (ruined) and 19 (pristine) share it."""
    T1, T2, T3 = 12.5, 20.5, 29.0
    r1, r2, core = (48, 29.5), (38.6, 20.6), (30, 14.6)

    def terrace(h, z0, z1):
        P = rect(*h)
        return stack([(z0, P), (z1 - 1.9, P), (z1 - 1.9, off(P, -.5)), (z1 - 1.2, off(P, -.5)), (z1 - 1.2 + .5 * SC * .4, off(P, -.3)), (z1, off(P, -.3))])
    body = add(terrace(r1, 0, T1), terrace(r2, 0, T2), terrace(core, 0, T3), gallery(44, 25.4, T1, 3.3, 5, 4), gallery(34.7, 16.7, T2, 3.1, 4.6, 3.6))
    towers = [(0, 0, T3, 8.6, 40, 5)]
    for s in (-1, 1):
        towers += [(0, s * 25.4, T1, 5.2, 16, 3), (s * 44, 0, T1, 4.6, 14.5, 3), (0, s * 16.7, T2, 4.4, 13.5, 3)]
        for t in (-1, 1):
            towers += [(s * 44, t * 25.4, T1, 4.3, 15, 3), (s * 34.7, t * 16.7, T2, 4.2, 15, 3), (s * 23.6, t * 8.4, T3 - .1, 5.7, 26, 4)]
    body = add(body, [small_tower(*t) for t in towers])
    # causeway, stairs and naga posts
    steps = [box(-6.5, 6.5, -42 + i * 1.7, -28, -.0, 6 + (i + 1) * .9) for i in range(7)]
    body = add(body, steps, [box(s * 7.1 - 1.3, s * 7.1 + 1.3, -42, -28, 0, T1 + .6) for s in (-1, 1)],
               [stack([(0, rect(1.5, 1.5, s * 7.1, -40.4)), (T1 + 1, rect(1.5, 1.5, s * 7.1, -40.4)), (T1 + 1 + .6 * SC, rect(2.1, 1.7, s * 7.1, -40.4)),
                       (T1 + 4.4, rect(1.9, 1.5, s * 7.1, -40.4)), (T1 + 6, rect(.8, .8, s * 7.1, -40.4))]) for s in (-1, 1)])
    return body


def angkor_wat():
    """Ruined: snapped towers and broken gallery roofs, every break open to the sky."""
    body = _angkor_body()

    def snap(b, x, y, z, az, slope, r):
        return b - (halfspace(az, slope, (x, y, z))[0] ^ box(x - r, x + r, y - r, y + r, z - 8, 100))
    for a in ((44, -25.4, 19, -30, 40, 6.5), (-34.7, 16.7, 29.5, 140, 35, 5.4), (23.6, 8.4, 43, 40, 45, 6.6), (-22, -25.4, 19.4, -80, 35, 4.8), (44, 12, 19.2, 10, 40, 4.6)):
        body = snap(body, *a)
    body, out = whole(body, "angkor"), []
    for tag, k in sizes("01"):
        m = sturdy(hollow(body.scale((k,) * 3), rise=1.35), neck=.5, least=1.0, z0=13 * k)
        m = m - box(40.2, 47, -28, -19, 21, 24).scale((k,) * 3)       # the snapped corner tower would end in a sliver too thin to print
        if k != 1:                                                    # two air slits end in a sliver of a ledge, so they are widened. In mm at a scale of 1.75
            wide = [slit((44.0, 24.2, 62.2), "y", -2.2, 2.4, 6.4), slit((33.4, 12.6, 69.9), "x", 2.4, 2.4, 6.4)]
            m = cut(m, [w.scale((k / 1.75,) * 3) for w in wide])
        out.append((tag + "_angkor_wat", whole(m, "angkor"), []))
    return out


def angkor_wat_pristine():
    """The same temple with nothing broken."""
    body, out = whole(_angkor_body(), "angkor pristine"), []
    for tag, k in sizes("19"):
        m = sturdy(hollow(body.scale((k,) * 3), rise=1.35), neck=.5, least=1.0, z0=13 * k)
        m = add(m, box(-13, 13, -13, 13, 0, 1.2 / k).scale((k,) * 3))    # a pad on the bed inside: enough weight to sink like the ruined one
        # a slit leaves the end of one partition too thin to print, so it is thickened from the bed up: under the stairs, or in the large one inside the back
        m = add(m, box(5.6, 6.7, -34.8, -33.4, 0, 5.4) if k == 1 else box(6.95, 7.95, 32.4, 33.6, 0, 5.6).scale((k / 1.75,) * 3))
        out.append((tag + "_angkor_wat_pristine", whole(m, "angkor pristine"), []))
    return out


# ---------- gateway ----------
def gateway():
    rng = np.random.default_rng(8)
    C, W = chamfered(21, 15, .5), chamfered(35, 12.6, .5)
    jw, jc = [12.0, 17.6, 23.2, 28.8, 34.4], [12.0, 17.6, 23.2, 28.8, 34.4, 40.0, 45.6]
    wing = stack([(0, off(W, 1.4)), (6.5, off(W, 1.4)), (7, off(W, .9))] + [(7, W)] + course_levels(W, 7.1, 38, jw, .5)[1:] +
                 [(38 + 1.4 * SC, off(W, 1.4)), (43, off(W, 1.4)), (43.4, off(W, 1))])
    wing = cut(wing, upright_joints(W, list(zip([6.9] + jw[:-1], jw)), 9.5, depth=.4, seed=2))
    roof = along_x([(-11.8, 43), (11.8, 43), (8.6, 48.5), (5.2, 53), (.6, 57), (-.6, 57), (-5.2, 53), (-8.6, 48.5)], -34, 34)
    ribs = [along_x([(-12.4, 43), (12.4, 43), (9.2, 48.8), (5.7, 53.5), (.8, 57.7), (-.8, 57.7), (-5.7, 53.5), (-9.2, 48.8)], x - w, x + w) for x, w in [(x, .8) for x in range(-32, 33, 5)] + [(-21.2, 1.2), (21.2, 1.2)]]
    centre = cut(stack([(0, off(C, 1)), (6.5, off(C, 1)), (7, off(C, .5)), (7, C)] + course_levels(C, 7.1, 51, jc, .5)[1:]),
                 upright_joints(C, list(zip([6.9] + jc[:-1], jc)), 9.5, depth=.4, seed=4))
    top = [along_y(flame(20.9, 40, 52, 84, 5, .6), -14, 14), *[turn(corbel(along_y(flame(21.6, 40, 53, 85, 5, .6), -15.6, -13), 40, -14.4), k) for k in (0, 180)]]
    trim = lambda m: above(above(m, (SC, 0, 1), (-20.2, 0, 40)), (-SC, 0, 1), (20.2, 0, 40))
    top = [trim(t) for t in top]
    pts, apex = arch(14, 6, 12)
    ring, _ = arch(16.6, 7, 12.5)
    body = add(wing, roof, ribs, centre, top)
    for k in (0, 180):
        body = body - turn(relief(flame(17.4, 53.5, 56, 80, 4, .4), -15.6, .7, sunk=True), k)
        body = add(body, turn(relief(ring, -15, 1.0), k), turn(relief(flame(11, 55, 58, 74, 3, .4), -15.0, 1.4), k),
                   [turn(colonette(s * 18.2, -15.4, 0, 44, 1.7, 4), k) for s in (-1, 1)])
        body = body - turn(relief(arch(5.2, 58.5, 60, 2, .8)[0], -16.4, 1.3, sunk=True), k)
        for s in (-1, 1):                                   # false windows in the wings
            body = body - turn(relief([(s * 28.6 - 3.6, 14), (s * 28.6 + 3.6, 14), (s * 28.6 + 3.6, 30), (s * 28.6 - 3.6, 30)], -12.6, 1.2, sunk=True), k)
            body = add(body, [turn(stack([(11, ngon(.8))] + [q for z in (15, 19, 23) for q in ((z, ngon(.8)), (z + .4 * SC, ngon(1.15)), (z + 1.6, ngon(1.15)),
                              (z + 2.2, ngon(.8)))] + [(29, ngon(.8))]).translate((s * 28.6 + d, -11.8, 0)), k) for d in (-2.2, 0, 2.2)])
    none = box(200, 201, 200, 201, 0, 1)
    body, _c = ruin(body, none, 12, 37.5, 26, 62, rng, slope=66, spread=60)
    body = body - (halfspace(150, 58, (-27, 6, 48))[0] ^ box(-60, -23, -20, 20, 44, 100))
    for az, d, z, dep, side in ((-125, 24.8, 28.8, 3, 9), (-55, 25, 17.6, 2.8, 9), (55, 25, 34.4, 3, 9)):
        body, _c = chip(body, none, az, d, z, dep, side=side)
    body = whole(cut(body, along_y(pts, -40, 40)), "gateway")
    return [("02_ruined_gateway", whole(hollow(body, tol=.02, rise=1.35), "gateway"), [("passage", (0, 0, 9), 0)])]


# ---------- collapsed tower ----------
def collapsed_tower():
    rng = np.random.default_rng(21)
    body, _ = tower_body(tiers=False)
    spec = (PORCH, SK, SPRING, FACE, PEAK)
    body = add(body, *[turn(porch(*spec), 90 * k) for k in range(4)])
    body = cut(body, along_y(arch(12.6, SK, SPRING)[0], -40, -8))
    for k in (1, 2, 3):
        r, ribs = false_door(9.5, SK + 2, SPRING, FACE)
        body = add(cut(body, turn(r, 90 * k)), turn(ribs, 90 * k))
    inner = stack([(-1, off(redented(SKIRT), -1.5)), (SK - 2.6, off(redented(SKIRT), -1.5)), (SK + 2, off(redented(BODY), -1.5)), (120, off(redented(BODY), -1.5))])
    none = box(200, 201, 200, 201, 0, 1)
    body, _c = ruin(body, none, -38, 25.5, 15, 60, rng, slope=62, spread=80, course=5.4, out=1.8)
    body, _c = ruin(body, none, 150, 24.5, 33, 60, rng, slope=58, spread=80, course=5.4, out=1.6)
    body, _c = ruin(body, none, 60, 25, 40, 60, rng, slope=60, spread=80, course=4, out=1.6)
    for az, d, z, dep in ((225, 24.4, 21.8, .6), (45, 24.4, 16.4, .6)):
        body, _c = chip(body, none, az, d, z, dep, side=9)
    body = cut(body, inner, slit((9, 10, .6), "y", 20, 1.8, 4.6))
    return [("04_collapsed_tower", whole(sturdy(body), "collapsed"), [("doorway", (0, -22, 7.6), 0)])]


# ---------- gallery ----------
def gallery_ruin():
    base = chamfered(47.5, 12, 1.6)
    lv = [(0, base), (6, base), (6.6, off(base, -.6)), (6.6, off(base, -1.4)), (8.4, off(base, -1.4)), (8.4 + .7 * SC, off(base, -.7)), (11.2, off(base, -.7)), (11.5, off(base, -1))]
    body, F, half, spring = stack(lv), 11.5, 14.4, 33.0
    X = (-39.3, 0, 39.3)
    pier = [(0, 5.9), (F + 2.2, 5.9), (F + 3, 5.3), (F + 5, 5.3), (F + 6, 4.9)]

    def post(x, top):
        p = [(z, chamfered(r, r, .5, x)) for z, r in pier]
        for z in (F + 14, F + 27, F + 36):
            if z + 4 < top:
                p += [(z, chamfered(4.9, 4.9, .5, x)), (z + .5 * SC, chamfered(5.4, 5.4, .5, x)), (z + .5 * SC + 1, chamfered(5.4, 5.4, .5, x)), (z + 3, chamfered(4.9, 4.9, .5, x))]
        return stack(p + [(top, chamfered(4.9, 4.9, .5, x))])
    # superstructure: wall over corbelled arches, cornice and ribbed vault
    apex = arch(half, F, spring)[1]
    T = apex + 1.8
    upper = [(-5.4, spring - 6), (5.4, spring - 6), (5.4, T - 1), (7.6, T - 1 + 2.2 * SC), (7.6, T + 6.2), (6.8, T + 9.5), (4.6, T + 13), (.7, T + 16), (-.7, T + 16), (-4.6, T + 13),
             (-6.8, T + 9.5), (-7.6, T + 6.2), (-7.6, T - 1 + 2.2 * SC), (-5.4, T - 1)]
    block_ = along_x(upper, -44.2, 24)
    ribs = [along_x([(-7.0, T + 3.4), (7.0, T + 3.4), (8.1, T + 5.6), (7.4, T + 9.8), (5.1, T + 13.6), (.8, T + 16.8), (-.8, T + 16.8), (-5.1, T + 13.6), (-7.4, T + 9.8), (-8.1, T + 5.6)], x - .8, x + .8) for x in range(-42, 24, 5)]
    flowers = [turn(relief([(sx * x + 1.9 * a, T - 4.6 + 1.9 * b) for a, b in (ribbed(1, 8, .2) if sx > 0 else ribbed(1, 8, .2)[::1])], -5.4, .8, full=True), 0 if sx > 0 else 180)
               for sx in (1, -1) for x in (-39.3 * sx, 0)]
    centres = (-19.65, 19.65)
    gaps = [along_y(arch(half, F, spring)[0], -20, 20).translate((c, 0, 0)) for c in centres]
    upper_ = cut(add(block_, ribs, flowers), [along_y([(c - half, 0), (c + half, 0), (c + half, spring), (c - half, spring)], -20, 20).translate((0, 0, 0)) for c in centres])
    # drop the hanging ends of the wall beyond the piers by tapering them into the pier
    body = add(body, post(X[0], spring + 1), post(X[1], spring + 1), post(X[2], 46))
    upper_ = above(upper_, (SC, 0, 1), (-39.3 - 4.9, 0, spring - 4))
    side = [above(upper_ ^ box(-50, 30, -20, 20, spring - 6, 200), (0, s * SC, 1), (0, -s * 4.9, spring - 5)) for s in (1, -1)]
    body = add(body, side[0] ^ side[1])
    body = cut(body, gaps)
    # the second arch has collapsed: only its first corbels survive
    for az, sl, p in ((10, 58, (9.5, 0, 62)), (-24, 70, (11.5, -3, 50))):
        h, n = halfspace(az, sl, p)
        h = h ^ box(4, 30, -30, 30, spring + 1, 200)
        body = body - h
    body = body - (halfspace(35, 48, (39.3, 0, 43))[0] ^ box(30, 60, -20, 20, 30, 100)) - (halfspace(200, 55, (-41, 0, T + 12))[0] ^ box(-60, -30, -20, 20, T, 200))
    body = whole(body, "gallery")
    return [("07_gallery_ruin", whole(stout(hollow(body, pocket=1.7, rise=1.35), body), "gallery"), [("standing arch", (centres[0], 0, 22), 0)])]


# ---------- stupa and naga ----------
STUPA, NAGA = 1.25, 1.65          # enlarged after a test print: the details were too small to read


def stupa_and_naga():
    b, d = redented(15.6), 10
    base = stack([(0, b), (7, b), (7.5, off(b, -.5)), (7.5, off(b, -1.4)), (9.5, off(b, -1.4)), (9.5 + .9 * SC, off(b, -.5)), (13, off(b, -.5)), (13.4, off(b, -.9))])
    dome = stack([(13, ribbed(11.6, 14, .06)), (15.5, ribbed(11.6, 14, .06)), (16.2, ribbed(10.6, 14, .06)), (16.8, ribbed(10.6, 14, .06)), (18, ribbed(11, 14, .06)),
                  (22, ribbed(10.6, 14, .06)), (26, ribbed(9, 14, .06)), (29.5, ribbed(6.4, 14, .06)), (31.5, ribbed(4, 14, .06))])
    cap = stack([(30, redented(3.6)), (31.5, redented(3.6)), (31.5 + 1.1 * SC, redented(4.7)), (35.6, redented(4.7)), (36, redented(4.3))])
    ring = [(35.8, ngon(3.5, 16))]
    z, r = 36, 3.5
    while r > 1.3:
        ring += [(z + .5, ngon(r * .8, 16)), (z + .5 + r * .2 * SC, ngon(r, 16)), (z + 1 + r * .2 * SC, ngon(r, 16))]
        z, r = z + 1.1 + r * .2 * SC, r * .84
    spire = stack(ring + [(z + 2.4, ngon(.7, 16))])
    leaves = [turn(shift(leaf(4.6, 6, 1.8), x, -12.9, 13.3), 90 * k) for k in range(4) for x in (0,)] + [turn(shift(leaf(3.6, 5, 1.7), 0, -14.4, 13.2), 45 + 90 * k) for k in (0, 1, 3)]
    m = add(base, dome, cap, spire, leaves) - (halfspace(-50, 80, (10.2, -12, 8))[0] ^ box(2, 40, -40, -2, 7.6, 60))
    stupa = hollow(whole(m, "stupa").scale((STUPA,) * 3), pocket=1.5, vent=False)

    P = chamfered(13, 10.5, 1.6)
    body = stack([(0, P), (7, P), (7.5, off(P, -.5)), (7.5, off(P, -1.3)), (9.5, off(P, -1.3)), (9.5 + .8 * SC, off(P, -.5)), (12.8, off(P, -.5)), (13.2, off(P, -.9))])
    # hood: a fan that widens steeply, crowned by seven cobra heads
    fan = [(-6.5, 12), (6.5, 12), (7, 17), (17.6, 43.5), (13, 52), (6, 58), (-6, 58), (-13, 52), (-17.6, 43.5), (-7, 17)]
    hood = [along_y(fan, -3.4, 3.4), along_y([(-8, 12), (8, 12), (8, 14.5), (6.8, 20), (-6.8, 20), (-8, 14.5)], -5.2, 5.2)]
    heads = []
    for i, (x, zt, s, lean) in enumerate(((-14.4, 49.5, .82, 13), (14.4, 49.5, .82, -13), (-10.4, 55.5, .9, 9), (10.4, 55.5, .9, -9), (-5.6, 60, .96, 5), (5.6, 60, .96, -5), (0, 64, 1.12, 0))):
        cob = [(-1.5, -13), (1.5, -13), (3.6, -6.5), (3.8, -4), (2.6, -1.3), (.8, 0), (-.8, 0), (-2.6, -1.3), (-3.8, -4), (-3.6, -6.5)]
        c, sn = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        rot = [(x + s * (a * c - b * sn), zt + s * (a * sn + b * c)) for a, b in cob]
        eye = lambda q: [(x + s * ((q + .75 * u) * c - (-4.2 + .75 * v) * sn), zt + s * ((q + .75 * u) * sn + (-4.2 + .75 * v) * c)) for u, v in ngon(1, 8)]
        f = 1.5 + .35 * (i // 2)
        heads += [relief(rot, -3.4, f), relief(eye(-1.4), -3.4 - f, .6, full=True).hull(), relief(eye(1.4), -3.4 - f, .6, full=True).hull(), along_y(rot, -3.6, 3.2)]
    belly = [relief([(-w, z), (w, z), (w * 1.04, z + 1.5), (-w * 1.04, z + 1.5)], -5.2 if z < 18 else -3.4, .7) for z, w in ((23, 4.6), (26.6, 5.2), (30.2, 5.8), (33.8, 6.4), (37.4, 7))]
    petals = [turn(relief([(x - 1.9, 3), (x + 1.9, 3), (x + 1.9, 4), (x + .35, 6.6), (x - .35, 6.6), (x - 1.9, 4)], -d, .8, full=True), 90 * k) for k, n, d in ((0, 5, 10.5), (1, 4, 13), (2, 5, 10.5), (3, 4, 13))
              for x in [(i - (n - 1) / 2) * 4.8 for i in range(n)]]
    m = add(body, hood, heads, belly, petals)
    naga = hollow(whole(m, "naga").scale((NAGA,) * 3), vent=False)
    # the chambers in the flared sides of the hood close before they reach the base, so each gets a slit at its foot, in the back
    naga = cut(naga, [slit((s * x, -2.5, z), "y", 14, 1.5, 5) for s in (-1, 1) for x, z in ((13.4, 37.6), (21.0, 56.6))])
    return [("11a_stupa", whole(stupa, "stupa"), []), ("11b_naga_guardian", whole(naga, "naga"), [])]


# ---------- lotus plinth ----------
def lotus_plinth():
    """Lotus throne, modelled the way it prints: deck on the bed, open tray upwards. Turn it over to use it."""
    H0, lean = 24.0, .29

    def shape(d, z):
        k = max(0, z - 5) * lean
        return chamfered(48.6 + k + d, 38.6 + k + d, 2)
    body = stack([(0, chamfered(50, 40, 2)), (3.2, chamfered(50, 40, 2)), (3.6, chamfered(48.6, 38.6, 2)), (5, shape(0, 5)),
                  (H0 - 2.4, shape(0, H0 - 2.4)), (H0 - 2.4, shape(-.01, H0 - 2.4)), (H0, shape(0, H0))])
    petals = []
    for k, (half, face, n) in enumerate(((48.6, 38.6, 7), (38.6, 48.6, 6), (48.6, 38.6, 7), (38.6, 48.6, 6))):
        half = half - 1.5
        for (w, y0, z0, shift) in ((.5, .8, 5.6, .5), (.47, 1.7, 9.0, 0)):              # tips toward the deck, small row behind, big row in front
            for i in range(n - (shift > 0)):
                c, q = (i + shift - (n - 1) / 2) * 2 * half / n, w * 2 * half / n
                side = [(.7, 0), (q * .45, 1.9), (q * .8, 4.6), (q, 8.2), (q * .96, 11.5), (q * .72, H0 - z0)]
                pts = [(c + x, z0 + z) for x, z in side] + [(c - x, z0 + z) for x, z in reversed(side)]
                m = along_y(pts, -y0, .6)
                m = m.transform(np.array([[1, 0, 0, 0], [0, 1, -lean, -face + 5 * lean], [0, -3.6, 1, -3.6 * y0]], float))
                petals.append(turn(m, 90 * k))
    body = add(body, petals) ^ box(-90, 90, -90, 90, 0, H0)
    t = .9
    tray = stack([(1.2, chamfered(48.6 - t, 38.6 - t, 2)), (5, shape(-t, 5)), (H0 + 1, shape(-t, H0 + 1))])
    ribs = [box(x - .42, x + .42, -60, 60, 0, H0) for x in (-30, -10, 10, 30)] + [box(-70, 70, y - .42, y + .42, 0, H0) for y in (-13, 13)]
    links = [slit((-70, y, 1.2), "x", 140, 1.8, 4.5) for y in (-25, 0, 25)] + [slit((x, -36, 1.2), "y", 72, 1.8, 4.5) for x in (-40, -20, 0, 20, 40)]
    holes = [prism(ngon(1.3, 8, x, y), -1, 3) for x in (-42, 42) for y in (-32, 0, 32)] + [prism(ngon(1.3, 8, x, y), -1, 3) for x in (-20, 20) for y in (-32, 32)]
    body = add(body - tray, (add(ribs) ^ tray) - add(links)) - add(holes)
    return [("12_lotus_plinth", whole(body, "plinth"), [])]
