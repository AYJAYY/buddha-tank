"""Khmer brick ruins, laid brick by brick."""
from solid import *

SK, ROW, LEN = 6.0, 5.0, 11.0
H = 4.6                                    # half thickness of the brickwork
CI = H - .6 - WALL                         # half width of the hollow behind the joints


def course(x0, x1, z0, row, rng):
    """One course of half-bonded bricks. Returns the bricks and their (start, end) positions."""
    edges, x = [x0], x0 + LEN - (LEN / 2 if row % 2 else 0)
    while x < x1 - 2.5:
        if x > x0 + 2.5:
            edges.append(x + rng.uniform(-.7, .7))
        x += LEN
    spans = list(zip(edges, edges[1:] + [x1]))
    return [block(a, b, -H, H, z0, z0 + ROW, yaw=rng.uniform(-.4, .4) if b - a > 6 else 0) for a, b in spans], spans


def brick_pocket(a, b, z0):
    """Hollow inside one brick, so the wall behind its face stays two lines thick."""
    P = rect((b - a) / 2 - WALL, H - WALL, (a + b) / 2)
    Q = off(P, -.6)
    return stack([(z0 + 1.1, Q), (z0 + 1.5, P), (z0 + ROW - .35 - .6 * SC, P), (z0 + ROW - .35, Q)])


def gable(x0, x1, hy, top, z0=-1.):
    """Hollow with a steep ridge: its ceiling needs no support."""
    return along_x([(-hy, z0), (hy, z0), (hy, top - hy * SC), (0, top), (-hy, top - hy * SC)], x0, x1)


def baluster_window(x, z0, w, h, face, depth=1.7, bars=4):
    """Blind Angkor window: turned balusters in a shallow recess with a sloped head."""
    a, b = x - w / 2, x + w / 2
    frame = corbel(box(a - 2, b + 2, face - .8, face + 1, z0 - 1.6 - 1.8 * SC, z0 + h + 2), z0 - 1.6 - 1.8 * SC, face + 1)
    recess = hull(*[(q, y, z) for q in (a, b) for y, z in
                    ((face - 1.2, z0), (face + depth, z0), (face + depth, z0 + h - (depth + .8) * S), (face - 1.2, z0 + h + .4 * S))])
    posts = []
    for i in range(bars):
        r, lv = 1.1, [(z0 - .5, ngon(1.6)), (z0 + 1, ngon(1.6)), (z0 + 1.5, ngon(1.1))]
        for k in range(3):
            z = z0 + h * (.22 + .2 * k)
            lv += [(z, ngon(r)), (z + .5 * SC, ngon(1.6)), (z + .5 * SC + .7, ngon(1.6)), (z + .5 * SC + 1.2, ngon(r))]
        posts.append(stack(lv + [(z0 + h + 2, ngon(r))]).translate((a + (i + .5) * w / bars, face + depth - .2, 0)))
    limit = hull(*[(q, y, z) for q in (a - 1, b + 1) for y, z in ((face - .1, z0 - .5), (face + 2, z0 - .5), (face + 2, z0 + h + 1), (face - .1, z0 + h + 1))])
    back = hull(*[(q, y, z) for q in (a - WALL, b + WALL) for y, z in
                  ((face, z0 - WALL - (depth + WALL) * S), (face + depth + WALL, z0 - WALL), (face + depth + WALL, z0 + h + 1), (face, z0 + h + 4))])
    return frame, recess, add(posts) ^ limit, back


def brick_wall():
    rng = np.random.default_rng(11)
    X0, z = -45.0, SK + 4
    ends = [45, 45, 40, 33, 34, 22, 8]                     # right-hand end of each course: the break climbs to the left
    # course -> (direction, slope, x) of the flat break that finishes it
    snaps = {0: (-28, 70, 44.6), 2: (24, 66, 38.6), 3: (-24, 68, 32.6), 5: (0, 74, 20.0)}
    base = stack([(0, rect(45, H + 2.4)), (SK - .5, rect(45, H + 2.4)), (SK, rect(44.5, H + 1.9)), (SK, rect(44.5, H + 1.2)), (SK + 1.4, rect(44.5, H + 1.2)),
                  (SK + 2, rect(44.5, H + .6)), (SK + 2, rect(44.5, H + .2)), (z, rect(44.5, H + .2)), (z, rect(44.5, H - .5)), (z + .5, rect(44.5, H - .5))])
    parts, hollows, cuts, backs = [base], [], [], []
    posts_zone = add([box(c - 3.4, c + 3.4, -9, 9, 0, 90) for c in (-41.2, -10.8)])      # pilasters have their own hollow
    for r, e in enumerate(ends):
        zc = z + r * ROW
        bricks, spans = course(X0, e, zc, r, rng)
        parts += bricks + [box(X0 + .55, e - .55, -H + .55, H - .55, zc - .5, zc + ROW - .4)]
        if r in snaps:
            az, sl, x = snaps[r]
            hs, n = halfspace(az, sl, (x, 0, zc))
            cuts.append(hs ^ box(-60, 60, -20, 20, zc, 120))
            backs.append(halfspace(az, sl, np.array([x, 0, zc]) - n * WALL)[0])
        room = [gable(X0 + .6 + WALL, e - 1.6, CI, zc + ROW - 1.95)]
        clear = ends[r + 2] - 5.5 if r + 2 < len(ends) else (.4 if r + 1 < len(ends) else -30.2)
        room += [brick_pocket(a, min(b, clear), zc) - posts_zone for a, b in spans if min(b, clear) - a > 4.5]
        room = add(room)
        hollows.append(cut(room, backs) if backs else room)
    top = z + len(ends) * ROW                               # underside of the cornice
    crown = [(top - .7, chamfered(25.6, H - .7, .3, -18.8)), (top - .3, chamfered(25.6, H - .7, .3, -18.8)), (top - .3 + .6 * SC, chamfered(26.2, H - .3, .3, -18.8)), (top + 2.2 * SC, chamfered(26.2, H + 1.3, .3, -18.8)),
             (top + 2.2 * SC + 1.2, chamfered(26.2, H + 1.3, .3, -18.8)), (top + 2.2 * SC + 1.6, chamfered(25.8, H + .9, .3, -18.8))]
    zt = crown[-1][0]
    parts.append(stack(crown))
    for a, b, n in ((-44.6, -34, 0), (-34, -23.5, 0), (-44.6, -38, 1)):       # broken parapet
        parts.append(block(a, b, -H + .3, H - .3, zt + n * ROW - .02, zt + (n + 1) * ROW, d=.5))
    parts.append(box(-44, -24.1, -H + .85, H - .85, zt - .5, zt + ROW - .4))
    hollows += [gable(X0 + .6 + WALL, 1.6, CI, zt - 1.95), gable(X0 + .6 + WALL, -29, CI, zt + ROW - 1.95), gable(X0 + .6 + WALL, -39.6, CI, zt + 2 * ROW - 1.95)]
    for x in (-41.2, -10.8):                                # pilasters framing the window, hollow too
        parts += [block(x - 3.4, x + 3.4, -H - 1.1, H + 1.1, SK + 1, z + 4.4, d=.4),
                  stack([(z + 3, chamfered(2.9, H + .9, .4, x)), (top - 4.8, chamfered(2.9, H + .9, .4, x)), (top - 4.8 + .7 * SC, chamfered(3.5, H + 1.6, .4, x)),
                         (top + .5, chamfered(3.5, H + 1.6, .4, x))])]
        hollows.append(gable(x - 2.9 + WALL, x + 2.9 - WALL, H + .9 - WALL, top + 3.5))
    frame, recess, posts, back = baluster_window(-26, z + 7.5, 17, 18.5, -H)
    body = add(cut(add(parts, frame), recess), posts)
    cavity = cut(add(hollows, along_x([(-H - 2.4 + WALL, -1), (H + 2.4 - WALL, -1), (H + 2.4 - WALL, SK - 2.4), (H + .2 - WALL, SK + 1.8), (CI, SK + 3.3),
                                       (-CI, SK + 3.3), (-H - .2 + WALL, SK + 1.8), (-H - 2.4 + WALL, SK - 2.4)], X0 + .6 + WALL, 43.1) - backs[0]), back)
    body = cut(body, cuts, halfspace(-20, 66, (5.2, 0, top + 1))[0] ^ box(-20, 60, -20, 20, top + .3, 120),
               halfspace(18, 64, (-25.2, 0, zt + 1.4))[0] ^ box(-32, 60, -20, 20, zt, 120))
    # broken brick faces, front then back
    for az, x, zz, d, w in ((-90, 14, 1, 2.4, 9.5), (-90, 27.5, 2, 2.0, 7), (-90, 2.5, 4, 2.2, 8), (-90, -4, 2, 1.6, 6), (-90, 36, 0, 2.2, 8), (90, 20, 1, 2.3, 9), (90, -22, 4, 2.4, 10), (90, 0, 3, 2.0, 8)):
        b2, c2 = chip(body.translate((-x, 0, 0)), cavity.translate((-x, 0, 0)), az, H, z + zz * ROW + .02, d, side=w)
        body, cavity = b2.translate((x, 0, 0)), c2.translate((x, 0, 0))
    b2, c2 = chip(body.translate((45, 0, 0)), cavity.translate((45, 0, 0)), -135, 7.6, z + 3 * ROW, 3.0, side=30)
    body, cavity = b2.translate((-45, 0, 0)), c2.translate((-45, 0, 0))
    # stepped crack that follows the joints
    crack = [prism(np.array([(x, -H + .45), (x - .6, -H - .5), (x + .7, -H - .5)]), z + k * ROW, z + (k + 1) * ROW + .1)
             for x, k in ((13.5, 5), (9.5, 4), (12.6, 3), (8.6, 2))]
    body = cut(body, crack, cavity, slit((-41.8, 0, zt + 2 * ROW - 6.9), "y", 9, 1.6, 4.0), slit((-30, 0, SK + 4.6), "y", 12), slit((6, 0, SK + 4.6), "y", 12))
    return [("05_brick_wall", whole(body, "wall"), [])]


def brick_corner():
    """Two ruined brick walls meeting at a corner, with a swim-through window."""
    rng = np.random.default_rng(5)
    z, parts = SK + 4, []
    runs = (([58] * 8 + [52, 41, 24], {8: (20, 66, 50.5), 9: (-25, 62, 39), 10: (25, 60, 22)}),
            ([58, 57, 51.5, 46, 44.5, 36, 28.5, 27, 20, 13, 11.5], {1: (-25, 70, 56.5), 4: (24, 66, 44), 7: (-28, 66, 27), 10: (20, 58, 10.5)}))
    for w, (ends, snaps) in enumerate(runs):
        run = [stack([(0, rect(33.1, H + 2.4, 26.1)), (SK - .5, rect(33.1, H + 2.4, 26.1)), (SK, rect(32.6, H + 1.9, 26.1)), (SK, rect(32.4, H + 1.2, 26.1)),
                      (SK + 1.4, rect(32.4, H + 1.2, 26.1)), (SK + 2, rect(32, H + .6, 26.1)), (z + .5, rect(31.6, H - .5, 26.1))])]
        for r, e in enumerate(ends):
            zc = z + r * ROW
            run += course(-H, e, zc, r + w, rng)[0] + [box(-H + .55, e - .55, -H + .55, H - .55, zc - .5, zc + ROW - .4)]
        run = add(run)
        for r, (az, sl, x) in snaps.items():
            run = run - (halfspace(az, sl, (x, 0, z + r * ROW))[0] ^ box(-20, 90, -20, 20, z + r * ROW, 150))
        parts.append(run)
    A, B = parts
    cx, sill, spring = 31, 17, 18.5
    ring = [(cx + x, zz) for x, zz in arch(14.9, sill - 1, spring)[0]]
    A = add(A, relief(ring, -H, .9, full=True), relief(ring, -H, .9, full=True).mirror((0, 1, 0)),
            corbel(box(cx - 16.5, cx + 16.5, -H - 1.4, 0, sill - 6, sill), sill - 6, -H + .6))
    A = A - along_y([(cx + x, zz) for x, zz in arch(12.5, sill, spring)[0]], -20, 20)
    none = box(200, 201, 200, 201, 0, 1)
    for az, x, r, d, sd in ((-90, 8, 2, 2.2, 8), (-90, 51, 5, 2.2, 7), (90, 50, 1, 2.2, 8), (90, 12, 6, 2, 8)):
        A = chip(A.translate((-x, 0, 0)), none, az, H, z + r * ROW + .02, d, side=sd)[0].translate((x, 0, 0))
    for az, x, r, d, sd in ((90, 22, 3, 2.2, 9), (90, 40, 1, 2.2, 8), (-90, 30, 2, 2.2, 9)):
        B = chip(B.translate((-x, 0, 0)), none, az, H, z + r * ROW + .02, d, side=sd)[0].translate((x, 0, 0))
    body = whole(add(A, B.mirror((0, 1, 0)).rotate((0, 0, -90))), "corner")
    return [("06_brick_corner", whole(stout(hollow(body, rise=1.35, shy=.01), body), "corner"), [("window", (cx, 0, 17.8), 0)])]
