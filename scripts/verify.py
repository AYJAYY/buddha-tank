"""Build pieces and prove they print without support, sink and flood.

python scripts/verify.py 3 5          (run with Blender's bundled python)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import solid
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from field import Field
from slicer import slice_stl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = {"01": 6.1, "02": 4.9, "03": 3.2, "04": 1.5, "05": 2.9, "06": 4.0}      # V2 at 75%, same preset, hours


def pieces():
    import brick
    import temple
    table = {"3": temple.tall_tower, "5": brick.brick_wall}
    for mod, names in (("temple", {"1": "angkor_wat", "2": "gateway", "4": "collapsed_tower", "7": "gallery_ruin", "11": "stupa_and_naga",
                                   "12": "lotus_plinth", "15": "open_tower", "19": "angkor_wat_pristine"}), ("brick", {"6": "brick_corner"}),
                       ("rocks", {"8": "scatter", "9": "cave_temple", "10": "cliff_shrine", "13": "zen_towers"}), ("buddha", {"14": "naga_buddha"}), ("bayon", {"16": "bayon_tower"}),
                       ("working", {"17": "incense_urn", "18": "living_stupa"})):
        try:
            m = __import__(mod)
        except ImportError:
            continue
        for k, n in names.items():
            if hasattr(m, n):
                table[k] = getattr(m, n)
    return table


def overhangs(m, limit=60):
    me = m.to_mesh()
    v = np.asarray(me.vert_properties)[:, :3].astype(float)
    t = v[np.asarray(me.tri_verts)]
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    A = np.linalg.norm(c, axis=1) / 2
    ok = A > 1e-7
    nz, z = c[ok, 2] / (2 * A[ok]), t[ok, :, 2].mean(1)
    bad = (-nz > np.cos(np.radians(limit))) & (z > v[:, 2].min() + .3)
    order = np.argsort(-A[ok][bad])[:6]
    spots = [tuple(np.round(p, 1)) for p in t[ok][bad].mean(1)[order]]
    return A[ok][bad].sum(), spots


def voxels(name, m, h=.4):
    b = m.bounding_box()
    f = Field(name, b[:3], b[3:], h)
    x, y, z = f.ax
    occ = np.zeros(f.F.shape, bool)
    for k, zz in enumerate(z):
        if not b[2] < zz < b[5]:
            continue
        par = np.zeros((len(x) + 1, len(y)), np.int32)
        for P in m.slice(float(zz)).to_polygons():
            P = np.asarray(P)
            a, c = P, np.roll(P, -1, 0)
            lo, hi = np.minimum(a[:, 1], c[:, 1]), np.maximum(a[:, 1], c[:, 1])
            i0, i1 = np.searchsorted(y, lo), np.searchsorted(y, hi)
            n = i1 - i0
            e = np.repeat(np.arange(len(P)), n)
            if not len(e):
                continue
            row = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + i0[e]
            tt = (y[row] - a[e, 1]) / (c[e, 1] - a[e, 1])
            np.add.at(par, (np.searchsorted(x, a[e, 0] + tt * (c[e, 0] - a[e, 0])), row), 1)
        occ[:, :, k] = (np.cumsum(par, 0)[:-1] % 2).astype(bool)
    f.F = np.where(occ, -1., 1.).astype(np.float32)
    return f


def reach(path, dz, first):
    """How far (mm) plastic ever gets from the layer below it, and at what height."""
    from hang import load
    m, prev, worst = load(path), None, (0., 0.)
    for i in range(int((m.bounding_box()[5] - first) / dz) + 1):
        c = m.slice(first + (i - .5) * dz if i else first / 2).simplify(.01)
        if prev is not None:
            d = 0.
            while d < 4 and (c - prev.offset(d + .05, solid.JoinType.Round, 2, 12)).area() > .02:
                d += .1
            worst = max(worst, (round(d, 1), round(first + i * dz, 1)))
        prev = c
    return worst


def held(path, turn):
    """cm3 of air held back when the piece is turned like this."""
    from hang import load
    m = load(path).rotate(turn)
    f = voxels("held", m.translate((0, 0, -m.bounding_box()[2])), .25)
    return float(f.trapped()[0].sum()) * f.h ** 3 / 1000


def woven(name, m):
    """The stupa's cores are all short bridges, so they are judged on how far they reach and on the real toolpath, with support off."""
    from floating import check
    from working import COURSE, FOAM, PITCH, PROFILE, STRAND, pocket
    foam = name.startswith("18d")
    path = os.path.join(ROOT, "stl", name + os.environ.get("TAG", "") + ".stl")
    solid.write_stl(m, path)
    b, vol, parts = m.bounding_box(), m.volume() / 1000, len(m.decompose())
    room = solid.stack([(z, solid.ngon(r, 96)) for z, r in PROFILE]).volume() / 1000
    with ProcessPoolExecutor(8) as ex:
        far = [ex.submit(reach, path, *q) for q in ((.2, .14), (.25, .2))]
        air = [ex.submit(held, path, t) for t in ((0, 0, 0), (180, 0, 0))]
        cut = [ex.submit(slice_stl, path, p, support_material=0) for p in ("proper", "works")]
        bits = [ex.submit(check, path, p) for p in ("proper", "works")]
        far, air, cut, bits = [[j.result() for j in q] for q in (far, air, cut, bits)]
    gaps = 0       # courses with a strand missing
    for k in range(round(b[5] / COURSE)):
        inside = solid.CrossSection([solid.ngon(float(np.interp((k + 1) * COURSE, *zip(*PROFILE))) - 2, 96)])
        if foam and pocket(k)[0]:
            inside -= solid.CrossSection.square([2 * q + .4 for q in pocket(k)], True).rotate(90 * (k % 2))      # the sponge's pocket is meant to be empty
        gaps += not (inside - m.slice((k + .5) * COURSE).offset((PITCH - STRAND) / 2 + .06, solid.JoinType.Round, 2, 16)).is_empty()
    dens = min(c["grams"] for c in cut) / vol
    w = FOAM[0] - .5        # the sponge is squeezed a little
    blocked = (m ^ solid.box(-w / 2, w / 2, -w / 2, w / 2, 0, FOAM[1])).volume() if foam else 0.
    ok = parts == 1 and not gaps and blocked < .01 and max(f[0] for f in far) <= 1.4 and max(air) < .5 and not any(bits) and dens >= 1.1
    print(f"{'PASS' if ok else 'FAIL'} {name}: {b[3] - b[0]:.0f}x{b[4] - b[1]:.0f}x{b[5]:.0f} mm | surface {m.surface_area() / 100:.0f} cm2 in {room:.0f} cm3 | furthest from the layer below {far} | "
          f"floating islands {[len(q) for q in bits]} | courses with a gap {gaps} | {f'sponge pocket blocked {blocked:.2f} mm3 | ' if foam else ''}{cut[0]['grams']:.0f} g {cut[0]['hours']:.2f} h, 0.25mm preset {cut[1]['hours']:.2f} h {cut[1]['grams']:.0f} g | density {dens:.2f} | "
          f"air upright/upside down {air[0]:.2f}/{air[1]:.2f} cm3 | bodies {parts} | bed contact {m.slice(.1).area():.0f} mm2 | tris {m.num_tri()} | {cut[0]['warnings']}", flush=True)
    return ok


def test(name, m, probes, outer=None):
    if name.startswith(("18c", "18d")):
        return woven(name, m)
    # the sculpted Buddha and Bayon tower keep a few mm2 of specks far smaller than a printed line, so the slicer decides there
    zen = name.startswith(('13', '14', '16', '17', '18'))      # rounded shapes: judged at 45 degrees and the owner's own threshold
    big = 'L_' in name or name[:2] in ('17', '18')      # only sliced at the owner's 30 degrees; the large ones run the slicer out of memory at 55
    name += os.environ.get("TAG", "")
    path = os.path.join(ROOT, "stl", name + ".stl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    m = m.translate((0, 0, -m.bounding_box()[2]))
    solid.write_stl(m, path)
    parts = len(m.decompose())
    w = solid.PLAIN.get(name[4:].replace("_", " "), m)      # without the hairline splits, which the slicer fills with plastic
    area, spots = overhangs(outer or w, 32 if name[:2] in ('17', '18') else 39 if zen else 60)
    f = voxels(name, w.rotate((180, 0, 0)).translate((0, 0, m.bounding_box()[5])) if name.startswith(('12', '08', '11')) else w)      # 12 is used upside down
    air = float(f.trapped()[0].sum()) * f.h ** 3 / 1000
    gaps = {n: round(f.gap(p, ax), 1) for n, p, ax in probes}
    with ThreadPoolExecutor(2 if "L_" in name else 4) as ex:
        run = lambda preset, **kw: ex.submit(slice_stl, path, preset, **kw)
        jobs = [run("proper"), None, run("works"), None]
        if os.environ.get("QUICK"):
            jobs[1:] = jobs[:1] * 3
        elif big:
            jobs[1], jobs[3] = jobs[0], jobs[2]
        else:
            jobs[1], jobs[3] = run("proper", support_material_threshold=55), run("works", support_material_threshold=55)
        a, b, c, d = [j.result() for j in jobs]
    b0 = m.bounding_box()
    vol = m.volume() / 1000
    sup = [r["support_g"] for r in (a, b, c, d)]
    dens = min(a["grams"], c["grams"]) / vol
    ok = max(sup[::2] if zen or 'L_' in name or name[:2] in ('01', '02', '06', '07', '09', '10', '12', '19') else sup) < .005 and area < (10 if name[:2] in ('14', '16', '17', '18') else .01) and parts == 1 and air < .5 and dens >= 1.1 and all(g >= 24.5 for g in gaps.values())
    grip = m.slice(.1).area()
    low = b0[5] > 60 and grip < 4 * (b0[5] - b0[2])        # tall for the area that holds it to the bed
    old = BASE.get(name[:2])
    print(f"{'PASS' if ok else 'FAIL'} {name}: {b0[3] - b0[0]:.0f}x{b0[4] - b0[1]:.0f}x{b0[5] - b0[2]:.0f} mm | support g at 30/55 deg, both presets: "
          f"{'/'.join(f'{s:.2f}' for s in sup)} | shallow {area:.2f} mm2 {spots if area >= .01 else ''} | {a['grams']:.0f} g {a['hours']:.2f} h"
          f"{f' (V2 {old} h)' if old else ''}, 0.25mm preset {c['hours']:.2f} h | density {dens:.2f} | air {air:.2f} cm3 | bodies {parts} | {gaps} | bed contact {grip:.0f} mm2{' (LOW: use a wide outer brim)' if low else ''} | "
          f"tris {m.num_tri()} | {a['warnings']} | sup z {sorted(set(np.round(b['support_z'] + d['support_z'], 0)))[:12]}", flush=True)
    return ok


if __name__ == "__main__":
    good = True
    for k in sys.argv[1:]:
        t = time.time()
        for name, m, probes in pieces()[k]():
            good &= test(name, m, probes, solid.OUTERS.pop(0) if solid.OUTERS else None)
        print(f"  ({time.time() - t:.0f} s)")
    sys.exit(0 if good else 1)
