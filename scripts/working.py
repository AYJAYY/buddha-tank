"""Pieces that do a job: 17 incense urn (hides an airstone) and 18 living stupa (biomedia). Front is -y, the air hose leaves at the back.

Parts lock with a quarter turn: three lugs on the upper part's skirt slide into grooves in the lower part, and a 45 degree cone centres them.
"""
import math

import numpy as np

import solid
from buddha import ball, even, groove, grid, join, limb, mesh, printable, smooth, soften
from bayon import petal
from solid import (SC, CrossSection, JoinType, Manifold, OpType, add, along_y, box, cut, foot, hull, ngon, off, prism, redented, ribbed, slit, stack, turn, whole, widen)

STONE = (16.0, 34.0)       # the airstone's pocket: width and length, for a stone about 15 x 25-30 mm
HOSE = 7.6                 # hose opening, for ordinary 6 mm air hose
GAP = .35                  # play between parts, each side
HOLE = 4.0                 # widest opening, too small for a fish to enter


def ring(profile, start=0., sweep=360., n=96):
    """Turn an (r, z) outline round the axis."""
    m = Manifold.revolve(CrossSection([np.array(profile, float)]), n, sweep)
    return m.rotate((0, 0, start))


def dense(m, name, first=1.68, step=1.68, gap=.16, dz=.4):
    """Hairline splits inside thick places. The slicer then fills them with solid lines, not airy infill, so the piece sinks.

    Bridges across every split keep the inside attached."""
    solid.PLAIN[name] = m.translate((0, 0, -m.bounding_box()[2]))
    z1 = m.bounding_box()[5]
    slabs = []
    keep = CrossSection.batch_boolean([CrossSection.square((200, 2.4), True).rotate(a) for a in (10, 55, 100, 145)], OpType.Add)
    for k in range(3, int(z1 / dz) - 3):
        c = m.slice((k + .5) * dz).simplify(.03)
        d = first
        while True:
            a = c.offset(-d, JoinType.Round, 2, 12)
            if a.is_empty() or a.area() < 1:
                break
            a = a.offset(-.5, JoinType.Round, 2, 12).offset(.5, JoinType.Round, 2, 12)      # skip slivers
            cutter = a - a.offset(-gap, JoinType.Round, 2, 12) - keep
            if cutter.area() > .2:
                slabs.append(Manifold.extrude(cutter, dz + .002).translate((0, 0, k * dz)))
            d += step + gap
    return whole((m - Manifold.batch_boolean(slabs, OpType.Add)).simplify(.01), name)


def lugs(r, z, play=0., lead=None):
    """Three lugs on a skirt of radius r, or (with play) the grooves they slide in: down from height `lead`, then round."""
    out = 1.6
    P = [(r - 1, z - out - 1 - play * 1.42), (r + out + play, z - .01), (r + out + play, z + .01), (r - 1, z + out + 1 + play * 1.42)]
    parts = []
    for a in (0, 120, 240):
        if lead is None:
            parts.append(ring(P, a - 9, 18))
        else:
            parts += [ring(P, a - 11, 48), ring([(r - 1, z), (r + out + play, z), (r + out + play, lead), (r - 1, lead)], a - 11, 22)]
    return add(parts)


def round_field(outline, lo, hi, h, extra):
    """Mesh a sculpted shape: a turned outline with `extra(x, y, z, rho, th, f)` carved on it."""
    ax3, P = grid(lo, hi, h)
    x, y, z = [p.astype(np.float32) for p in P]
    rho, th = np.hypot(x, y), np.arctan2(y, x)
    f = extra(x, y, z, rho, th, outline)
    f = even(f, h).astype(np.float32)
    printable(f, h, .95)
    f = np.maximum(soften(f, 1), -z)
    return mesh(f, ax3, h, "working")


def lotus(z, rho, th, R, n, z0, high, depth=1.9, shift=0., wide=.97):
    """A row of raised lotus petals round radius R(z)."""
    pitch = 2 * math.pi / n
    u = ((th + shift * pitch + pitch / 2) % pitch - pitch / 2) * R
    e = petal(u, (z - z0) / high, R * pitch / 2 * wide, .5)
    lift = depth * smooth(0, .9, e) - .75 * smooth(1.5, 2.2, e) + .6 * smooth(.8, .3, np.abs(u)) * smooth(1.5, 2.5, e)
    lift = lift * smooth(0, 3.5, z - z0) - .3 * smooth(1.5, 0, z - z0)               # the foot of a petal grows out of the wall
    return np.maximum(np.maximum((rho - R - lift) * .8, np.maximum(z0 - z, z - z0 - high)), .1 - e)


# ---------- 17 incense urn ----------
K = .66                                             # the outside is sculpted at full size and scaled; pocket, hose, walls and lock stay in real mm
RIM, SK = 50 * K, 21.3                              # height of the bowl's rim, radius of the lid's skirt
SEAT, RISE = RIM - 10, 11.5 * (1 - K)               # height the lid sits at, and how far its dome is lifted to meet the bowl
BOWL = ([0, 2.4, 3.4, 13, 32, 41, 44, 50], [30, 30, 29.2, 29.2, 37, 39.4, 39.4, 39.4])
LID = ([0, 7, 11.5, 13.5, 14.5, 25, 35, 43, 47], [38.8, 38.8, 38.8, 37, 34.5, 28, 19.5, 11, 8.4])


def urn_bowl(h=.35):
    def carve(x, y, z, rho, th, _):
        R = np.interp(z, *BOWL).astype(np.float32)
        f = np.maximum((rho - R) * .8, z - 50)
        f = np.minimum(f, lotus(z, rho, th, R, 12, 16, 25))
        f = np.minimum(f, lotus(z, rho, th, R - .8, 12, 16, 25, shift=.5))
        s = (th / (2 * math.pi) * 40 + .5) % 1 - .5         # beaded band under the rim
        bead = np.sqrt((s * 2 * math.pi / 40 * 39.4) ** 2 + (z - 45.6) ** 2 + (rho - 39.2) ** 2) - 2.0
        f = np.minimum(f, np.maximum(bead, 11 - np.abs(y)))     # none behind the handles
        for a in (-90, 30, 150):                            # three clawed feet
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            Q = (x * c + y * s_, -x * s_ + y * c, z)
            leg = join(limb(Q, (31, 0, 3), (31.5, 0, 28), 6.8, 5.2), ball(Q, (35, 0, 1.5), (8, 7.6, 7)), 2.5)
            leg = leg + .7 * groove(np.abs(Q[1]) - 2.4, .6) * smooth(7, 5, z) * smooth(33, 35, Q[0])
            f = join(f, leg, 1.5)
        for e in (-1, 1):                                   # naga-head handles
            Q = (e * x, y, z)
            neck = limb(Q, (24, 0, 14), (43.5, 0, 38), 4.4, 3.2)
            hood = ball(Q, (43.6, 0, 44), (4.2, 8.0, 10)) + .45 * groove(np.abs(y) - 5.4, .45) * smooth(44, 45, Q[0])
            arm = join(join(neck, hood, 2), ball(Q, (47, 0, 50.5), (4.2, 3.3, 3.2)), 1.2)
            for g in (-1, 1):
                arm = np.minimum(arm, ball(Q, (48.6, g * 2.5, 51.4), (1.1, 1.0, 1.1)))
            f = join(f, arm, 1.2)
        return f
    m = round_field(None, (-54, -44, -2), (54, 44, 56), h, carve).scale((K,) * 3)
    # inside: drum, flared bowl, and the seat for the lid
    r = SK + GAP
    seat = [(r - 1.6, RIM - 14), (r, RIM - 12), (r, RIM - 3.8 + GAP), (r + 3.8, RIM), (r + 3.8, RIM + 9), (0, RIM + 9)]
    m = m - (prism(ngon(39.8 * K, 96), RIM, RIM + 9))                      # room for the lid to turn past the handles
    low = widen(m ^ box(-60, 60, -60, 60, 0, RIM - 13.5), ring([(0, -1), (17.6, -1), (17.6, 9), (r - 1.6, RIM - 17), (r - 1.6, RIM - 13), (0, RIM - 13)]), 1.7)
    m = cut(m, low - foot(m, 4), ring([(0, RIM - 16), (r - 1.6, RIM - 16)] + seat), lugs(SK, RIM - 7.4, GAP, RIM + 2).rotate((0, 0, 60)))
    # cradle: two cross walls with a round notch for the airstone, standing on the bed
    w, L = STONE
    zc = 2.5 + w / 2                                        # middle of the stone, and of the hose
    notch = along_y([(-w / 2, 30), *[(-w / 2 * math.cos(a), zc - w / 2 * math.sin(a)) for a in np.linspace(0, math.pi, 13)], (w / 2, 30)], -30, 30)
    walls = add([box(-24, 24, y - .84, y + .84, 0, zc + 1) for y in (-L * .27, L * .27)]) - notch
    m = add(m, walls ^ prism(ngon(18.6, 48), 0, 30))
    m = cut(m, slit((0, 5, -1), "y", 40, HOSE, zc + HOSE / 2 + 6.5))
    intake = [turn(slit((dx, -13.5, 3), "y", -30, HOLE - .4, 9), a) for a in (60, -60, 180) for dx in (-6.2, 0, 6.2) if a != 180]
    return dense(whole(cut(m, intake), "urn bowl"), "urn bowl")


def urn_lid(h=.35):
    def carve(x, y, z, rho, th, _):
        R = np.interp(z, *LID).astype(np.float32)
        f = np.maximum((rho - R) * .8, z - 47)
        f = np.minimum(f, lotus(z, rho, th, R, 10, 14.5, 17, 1.7, wide=.8))
        f = np.minimum(f, lotus(z, rho, th, R, 10, 29, 14, 1.4, .5, .78))
        r = np.interp(z, [44, 48, 49.5, 52, 55, 58.5, 62, 65, 67], [8.4, 6.6, 7.8, 9.4, 9.2, 7.0, 4.4, 2.4, 1.2])
        b = np.maximum((rho - r * (1 - .05 * (1 + np.cos(8 * th)) * smooth(48, 51, z) * smooth(66, 60, z))) * .8, np.maximum(44 - z, z - 67))
        return np.minimum(f, b)
    m = round_field(None, (-42, -42, -2), (42, 42, 69), h, carve).scale((K,) * 3).translate((0, 0, RISE)) + prism(ngon(SK, 96), 0, 9)
    m = m ^ ring([(0, 0), (SK, 0), (SK, 6.2), (SK + 5.8, 12), (60, 12), (60, 80), (0, 80)])
    m = add(m, lugs(SK, 2.6))
    lid = [(0, -1), (SK - 2.5, -1), (SK - 2.5, 9)] + [(np.interp(z, *LID) * K - 2.1, z * K + RISE) for z in (14.5, 25, 35, 43)] + [(0, 50 * K + RISE)]
    m = cut(m, ring(lid), box(-60, 60, -60, 60, -5, 0))
    def flame(w, z0, high):
        z0, high = z0 * K + RISE, high * K
        return along_y([(-w * .3, z0), (w * .3, z0), (w / 2, z0 + w * .5), (w / 2, z0 + high * .45), (0, z0 + high), (-w / 2, z0 + high * .45), (-w / 2, z0 + w * .5)], -60, 0)
    holes = [turn(flame(HOLE, 15.5, 13), 36 * k + 18 + 90) for k in range(10)] + [turn(flame(HOLE - .8, 29.5, 10.5), 36 * k + 90) for k in range(10)]
    holes += [turn(flame(2.4, 42.6, 6.2), 72 * k + 90) for k in range(5)]          # lets the last bubble out of the peak
    return dense(whole(cut(m, holes), "urn lid"), "urn lid")


def incense_urn(h=.35):
    return [("17a_urn_bowl", urn_bowl(h), []), ("17b_urn_lid", urn_lid(h), [])]


# ---------- 18 living stupa ----------
DECK = 8.                  # height the core stands at
STRAND, PITCH, COURSE = .42, 1.5, .5                  # the core's weave: strand width (one printed line), spacing, height of a course
PROFILE = [(0, 19.9), (43, 19.9), (46.5, 18.6), (49, 17.7), (51.8, 17.6), (66, 3.8)]      # the core's (height, radius). It must pass through the dome's MOUTH
FOAM = (18., 45.)          # the foam core's pocket: width (a multiple of 2 PITCH) and height of the sponge block
SKIRT = 21.5
MOUTH = SKIRT - 1.26       # inner radius of the dome's skirt, which is three printed lines thick
KS = .64                   # scale of the dome's heights; walls, screens and lock stay in real mm


def diamonds(half, z0, z1, pitch, deep, w=HOLE - .2):
    """Staggered rows of diamond holes, cut toward -y from `deep`."""
    out, row, tall = [], 0, w * 1.5
    z = z0 + tall / 2
    while z + tall / 2 <= z1:
        n = int((half - w / 2 - (pitch / 2 if row % 2 else 0)) / pitch)
        xs = [(i + (.5 if row % 2 else 0)) * pitch for i in range(-n - (row % 2), n + 1)]
        out += [along_y([(x - w / 2, z), (x, z - tall / 2), (x + w / 2, z), (x, z + tall / 2)], -80, deep) for x in xs]
        z, row = z + tall / 2 + 1.1, row + 1
    return out


def stupa_base():
    P, Q = redented(29), redented(26.2)
    lv = [(0, P), (3, P), (3.5, off(P, -.5)), (3.5, Q), (16, Q), (16 + 2.4 * SC, off(Q, 2.4)), (25.4, off(Q, 2.4)), (25.9, off(Q, 1.9))]
    m, r = stack(lv), SKIRT + GAP
    top, ledge = m.bounding_box()[5], 11.
    seat = ring([(0, 0), (r - 1.4, 0), (r - 1.4, top - ledge), (r, top - ledge + 1.4), (r, top - 3 + GAP), (r + 3, top), (r + 3, top + 5), (0, top + 5)])
    low = widen(m ^ box(-60, 60, -60, 60, 0, top - ledge), ring([(0, -1), (r - 1.4, -1), (r - 1.4, top), (0, top)]), 1.7, rise=.9)
    m = cut(m, low - foot(m, 5), seat, lugs(SKIRT, top - 6.6, GAP, top + 2).rotate((0, 0, 60)))
    keep = 12.8
    screens = [turn(add(diamonds(keep, 4.2, 14.5, 5.4, -15)), 90 * k) for k in range(4)]
    m = cut(m, screens)
    bars = cut(add([box(-30, 30, y - .84, y + .84, 0, DECK) for y in (-9, 0, 9)]), [slit((x, 0, 1.6), "y", 50, 4, 5.6).translate((0, -25, 0)) for x in (-15, -9, -3, 3, 9, 15)])
    # the core stands on these, above a space that feeds every channel from the screens. They run into the walls at both ends, stopping .6 mm behind the outer face
    m = add(m, bars ^ prism(off(Q, -.6), 0, DECK))
    return dense(whole(m, "stupa base"), "stupa base"), top


def stupa_dome():
    """Its skirt is 6.5 mm deep and it sits 9.5 mm below the top of the base."""
    n, up = 48, 9.5
    prof = [(z * KS, q) for z, q in [(0, SKIRT + 3), (3, SKIRT + 3.4), (27, SKIRT + 3), (41, SKIRT + 1), (53, SKIRT - 2), (61, 16.3), (68, 11.8), (73, 9)]]
    m = stack([(0, ngon(SKIRT, n)), (6.5, ngon(SKIRT, n))] + [(z + up, ngon(r, n)) for z, r in prof])
    at = lambda z: float(np.interp(z, *zip(*prof)))
    b, o = 2.1 * SC, 1.1                                    # height of a band's slope, how far it stands out
    bands = [stack([(up + z, ngon(at(z) + o - 2.1, n)), (up + z + b, ngon(at(z) + o, n)), (up + z + b + 1.6, ngon(at(z) + o, n)), (up + z + b + 3.4, ngon(at(z) - 1, n))]) for z in (3 * KS, 47 * KS)]
    line = [(1.2, 0.), (3.4, 1.3)] + [(z * KS, 1.3) for z in (27, 41, 53, 61, 66)] + [(70 * KS, .2)]
    ribs = [turn(add([hull(*[(x, -y, up + z) for x in (-1.3, 1.3) for (z, a) in pair for y in (at(z) + a, at(z) - 2)]) for pair in zip(line, line[1:])]), 45 * k + 22.5) for k in range(8)]
    c = up + 71 * KS
    cap = [stack([(c, redented(7.8)), (c + 4.6, redented(7.8)), (c + 4.6 + 1.4 * SC, redented(9.2)), (c + 9.6, redented(9.2)), (c + 10.1, redented(8.7))])]
    z, r, sp = c + 9.6, 6.6, [(c + 8.8, ngon(6.6, 24))]
    while r > 2.2:
        sp += [(z + .6, ngon(r * .8, 24)), (z + .6 + r * .2 * SC, ngon(r, 24)), (z + 1.3 + r * .2 * SC, ngon(r, 24))]
        z, r = z + 1.4 + r * .2 * SC, r * .82
    sp += [(z + 1, ngon(1.5, 24)), (z + 4.2, ngon(2.2, 24)), (z + 7.5, ngon(1, 24))]
    m = add(m, bands, ribs, cap, stack(sp), lugs(SKIRT, 2.9))
    room = [(0, -1), (MOUTH, -1), (MOUTH, up + 36 * KS)] + [(at(z * KS) - 2.2, up + z * KS) for z in (46, 53)] + [(13.4, up + 61 * KS), (5.6, up + 73.2 * KS), (0, up + 73.2 * KS + 5.6)]
    m = cut(m, widen(m, ring(room), 2.1, 10, rise=1.), box(-60, 60, -60, 60, -5, 0))
    screens = [turn(add(diamonds(7.2, up + 9.5, up + 46 * KS, 5.2, -10)), 45 * k) for k in range(8)]
    vents = [turn(slit((0, -7, up + 60 * KS), "y", -30, 3., 6), 45 * k) for k in range(8)] + [turn(slit((0, -2.5, c + .6), "y", -30, 2.4, 3.4), 90 * k) for k in range(4)]
    return dense(whole(cut(m, screens, vents), "stupa dome"), "stupa dome")


def serpentine(r):
    """One unbroken line filling a circle of radius r with strands along x, PITCH apart."""
    n, path = int(r / PITCH), []
    for k in range(-n, n + 1):
        x = math.sqrt(max(r * r - (k * PITCH) ** 2, 0))
        if x > PITCH / 2:
            e = 1 if len(path) % 4 else -1
            path += [(e * x, k * PITCH), (-e * x, k * PITCH)]
    dot = ngon(STRAND / 2 / math.cos(math.pi / 12), 12)
    return CrossSection.batch_boolean([CrossSection.batch_hull([CrossSection([dot + p]), CrossSection([dot + q])]) for p, q in zip(path, path[1:])], OpType.Add)


def stupa_core():
    """A woven block: every course is one serpentine strand, a single printed line wide, and every other course is turned 90 degrees.

    Strands show their tops and undersides as well as their sides, and gain surface as a film of bacteria thickens them, where a tunnel loses it.
    cm2 per cm3, clean / with a 0.15 mm film: this weave 21 / 24, straight tunnels 1.7 mm wide 15 / 13. Water can also enter from every side.
    Keep the courses aligned: staggering them looks finer, but nothing over 0.5 mm could then fall through. Aligned shafts pass 1 mm.
    Every second pair of courses is mirrored, so the strand's U-turns swap sides and leave taller windows in the outside.
    The strands are bridges held every PITCH mm. The top follows the inside of the dome."""
    n, parts = round(PROFILE[-1][0] / COURSE), []
    for k in range(n):
        r = float(np.interp((k + 1) * COURSE, *zip(*PROFILE))) - STRAND / 2
        c = serpentine(r)
        c = c.mirror((1, 0)) if k % 4 > 1 else c
        parts.append(Manifold.extrude(c.rotate(90 * (k % 2)), COURSE).translate((0, 0, k * COURSE)))
    return whole(add(parts), "stupa core")


def pocket(k):
    """Half-size of the foam core's pocket in course k: how far its cut strands stop from the middle, and which strands are cut.

    Above the foam it closes by one PITCH every second course. Each course is cut to suit the one below, so every new edge strand
    lies on strand ends and no strand has to cross the open pocket."""
    half, s = FOAM[0] / 2, k - round(FOAM[1] / COURSE)
    at = lambda q: half if q < 0 else max(half - PITCH * (q // 2 + 1), 0.)
    return at(s), at(s - 1)


def around(r, end, cross):
    """Like serpentine(), but strands less than `cross` from the middle stop `end` short of it, leaving a square pocket."""
    n, main, side = int(r / PITCH), [], []                  # side: the far halves of the cut strands
    for k in range(-n, n + 1):
        y, x = k * PITCH, math.sqrt(max(r * r - (k * PITCH) ** 2, 0))
        if x <= PITCH / 2:
            continue
        if end > .01 and abs(y) < cross - .01:
            tip = end + (.1 if end < FOAM[0] / 2 else 0)          # the ends that reach out over the pocket stop a little short
            main.append((y, -x, -tip, True))
            side.append((y, tip, x, True))
        else:
            main.append((y, -x, x, False))
    dot = ngon(STRAND / 2 / math.cos(math.pi / 12), 12)
    line = lambda p, q: CrossSection.batch_hull([CrossSection([dot + p]), CrossSection([dot + q])])
    out = []
    for rows in (main, side):
        for i, (y, a, b, inner) in enumerate(rows):
            out.append(line((a, y), (b, y)))
            if i + 1 < len(rows):
                y2, a2, b2, inner2 = rows[i + 1]
                if i % 2:                                   # U-turns swap ends, as in one continuous line
                    out.append(line((a, y), (a2, y2)))
                elif inner == inner2:                       # never across the pocket
                    out.append(line((b, y), (b2, y2)))
    return CrossSection.batch_boolean(out, OpType.Add)


def stupa_foam_core():
    """The woven core with a square pocket for a block of sponge, pushed in from underneath. The outside is the same as stupa_core()'s.

    The base's bars hold the sponge in. The weave closes over it in steps, so there is no roof to support."""
    n, parts = round(PROFILE[-1][0] / COURSE), []
    for k in range(n):
        r = float(np.interp((k + 1) * COURSE, *zip(*PROFILE))) - STRAND / 2
        c = around(r, *pocket(k))
        c = c.mirror((1, 0)) if k % 4 > 1 else c
        parts.append(Manifold.extrude(c.rotate(90 * (k % 2)), COURSE).translate((0, 0, k * COURSE)))
    return whole(add(parts), "stupa foam core")


def living_stupa():
    base, _ = stupa_base()
    return [("18a_stupa_base", base, []), ("18b_stupa_dome", stupa_dome(), []), ("18c_stupa_core", stupa_core(), []), ("18d_stupa_foam_core", stupa_foam_core(), [])]


if __name__ == "__main__":
    import os
    import sys
    from solid import write_stl
    for name, m, _ in (incense_urn(.5 if "draft" in sys.argv else .35) if "urn" in sys.argv else living_stupa()):
        b = m.bounding_box()
        print(name, [round(v, 1) for v in b], "cm3", round(m.volume() / 1000, 1), "cm2", round(m.surface_area() / 100), "tris", m.num_tri(), "bodies", len(m.decompose()))
        write_stl(m, os.path.join(sys.argv[1], name + ".stl"))
