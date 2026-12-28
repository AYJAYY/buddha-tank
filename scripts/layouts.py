"""Example tank layouts. Run with the bundled Python to check that parts fit the tank and do not overlap:
python scripts/layouts.py"""
import glob
import os

# prefix, x, y, rotation, and optionally the height it stands on. The front is at -y and the substrate top at z = 0
PLINTH = 24         # height of the lotus plinth's top
CUBE = (355, 355, 330)                          # tank interior: width, depth, height above the substrate
TANKS = {"long_tank": (762, 305, 270)}          # 20 gallon long, 30 x 12 x 12 in; every other layout uses the cube
LAYOUTS = {
    "lost_city": [      # every part except the painted Bayon tower
        ("12", 0, 22, 0), ("01", 0, 22, 0, PLINTH), ("15", -62, 133, 0), ("03", -145, 145, 12), ("02", -135, 95, 6), ("07", 22, 147, 0), ("10", 125, 126, -10),
        ("09", -109, 40, 12), ("04", 122, 44, -14), ("06", -164, -10, 0), ("05", 156, -50, -78), ("11b", 92, -40, 0), ("11a", 36, -56, 0),
        ("13a", -80, -34, 0), ("13b", -26, -64, 0), ("08a", 58, -82, 25), ("08b", 62, -104, 10), ("08c", -4, -122, -20), ("08d", 112, -122, 15),
        ("08e", -140, -130, 30), ("08f", 44, -148, 0), ("14", -120, -84, 14)],
    "angkor_avenue": [
        ("01", 0, 104, 0), ("03", -122, 112, 14), ("04", 88, 124, -10), ("05", -128, 10, 58), ("07", 138, 4, -62), ("11b", -62, 14, 0),
        ("11a", 58, 14, 0), ("08a", -74, -84, 35), ("08c", 72, -80, -25), ("08d", 16, -122, 10), ("08f", -34, -128, 0), ("14", 124, -84, -14)],
    "sunken_canyon": [
        ("09", -100, 92, 14), ("10", 104, 96, -14), ("02", 6, 128, 0), ("13a", -140, -14, 0), ("13b", 126, -8, 0), ("14", 4, 36, 0), ("11a", 66, 24, 0),
        ("08e", -84, -44, 20), ("08b", 60, -40, -15), ("08f", 92, -92, 40), ("08a", -14, -98, -18)],
    "ruined_quarter": [
        ("06", -156, 132, 0), ("02", 10, 122, -6), ("04", 86, 122, -10), ("07", 136, 4, -64), ("05", -110, -22, 16), ("11b", -52, 48, 0),
        ("13b", 44, -52, 0), ("08a", -58, -98, -22), ("08d", 112, -98, 25), ("08b", -132, -92, 10), ("08c", 8, -128, 12), ("14", -8, -2, 0)],
    "zen_shrine": [
        ("12", 0, 8, 0), ("14", 0, 8, 0, PLINTH), ("11a", 92, 18, 0), ("10", -108, 104, 12), ("03", 120, 112, -14), ("05", 14, 138, 0), ("13a", -144, -34, 0),
        ("13b", 142, -30, 0), ("11b", 66, 88, -8), ("08e", -96, -92, 0), ("08d", 74, -94, -14), ("08f", 0, -112, 0)],
    "naga_buddha": [    # the Buddha as centrepiece
        ("12", 0, 14, 0), ("14", 0, 14, 0, PLINTH), ("02", 0, 138, 0), ("03", -82, 130, 8), ("04", 122, 112, -10), ("11b", -106, 18, 0),
        ("11a", 92, 8, 0), ("13a", -140, -40, 0), ("13b", 140, -44, 0), ("08a", -72, -96, 28), ("08b", 78, -92, 10), ("08f", 10, -122, 0)],
    "bayon_tower": [    # the painted centrepiece
        ("16", 0, 18, 0), ("03", -84, 122, 8), ("15", 122, 108, -10), ("11b", -128, 14, 10), ("11a", 100, 6, 0), ("05", -124, -76, 24),
        ("13b", 136, -62, 0), ("08a", -40, -104, 20), ("08e", 72, -96, -10), ("08f", 14, -126, 0)],
    "long_tank": [      # every part in the set, spread out
        ("12", 30, 16, 0), ("01", 30, 16, 0, PLINTH), ("09", -308, 86, 14), ("02", -216, 112, 8), ("16", -128, 92, 0), ("15", -42, 112, 0), ("03", 236, 116, 6), ("07", 104, 126, 0),
        ("04", 182, 108, -10), ("10", 312, 98, -14), ("05", -352, -34, 72), ("06", 366, 22, -90), ("13a", -248, 2, 0), ("13b", 250, 2, 0),
        ("11b", -24, -70, 0), ("11a", 72, -66, 0), ("08a", -138, -84, 25), ("08e", -262, -70, 20), ("08c", 26, -118, -15), ("08b", 126, -78, 10),
        ("08d", 206, -94, 15), ("08f", 286, -72, 0), ("14", 168, 0, -6)],
}

if __name__ == "__main__":
    from hang import load
    here = os.path.dirname(os.path.abspath(__file__))
    feet, used = {}, set()
    for name, parts in LAYOUTS.items():
        w, d, _ = TANKS.get(name, CUBE)
        spots = []
        for p, x, y, r, *z in parts:
            if p not in feet:
                m = load(glob.glob(os.path.join(here, "..", "stl", p + "*.stl"))[0])
                feet[p] = (m.rotate((180, 0, 0)) if p == "12" else m).project()
            spots.append((p, feet[p].rotate(r).translate((x, y)), z[0] if z else 0))
            used.add(p)
        bad = [f"{p} leaves the tank {[round(v) for v in f.bounds()]}" for p, f, _ in spots if max(-f.bounds()[0], f.bounds()[2]) > w / 2 - 2 or max(-f.bounds()[1], f.bounds()[3]) > d / 2 - 2]
        bad += [f"{a[0]} overlaps {b[0]} by {(a[1] ^ b[1]).area():.0f} mm2" for i, a in enumerate(spots) for b in spots[:i]
                if a[2] == b[2] and (a[1] ^ b[1]).area() > .5]
        print(f"{name}: {len(parts)} parts", *(bad or ["ok"]), sep="\n   ")
    print(len(used), "different parts used")
