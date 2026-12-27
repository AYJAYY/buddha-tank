"""Slice an STL with a copy of the owner's PETG presets and report support, time and weight.

The presets are only read. Everything written goes to a temporary folder.
"""
import os
import re
import subprocess
import sys
import tempfile
import uuid

PRUSA = r"C:\Program Files\Prusa3D\PrusaSlicer"
EXE = os.path.join(PRUSA, "prusa-slicer-console.exe")
OWNER = os.path.join(os.environ["APPDATA"], "eufyMake Studio Profile")
PRESETS = {"proper": "Normal - M5C 0.4mm - PETG - ProperSpeeds.ini", "works": "Normal - M5C 0.4mm - PETG - WORKS.ini",
           "buddha": "Normal - AJ - BUDDHATANK.ini"}
TMP = os.path.join(tempfile.gettempdir(), "fishtank_slices")


def _read(path):
    sec, cur = {}, None
    cur = sec.setdefault("", {})
    for line in open(path, encoding="utf8", errors="replace"):
        line = line.rstrip("\n")
        m = re.match(r"\[(.+)\]$", line)
        if m:
            cur = sec.setdefault(m[1], {})
        elif "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            cur[k.strip()] = v.strip()
    return sec


def config(preset, **override):
    """Stock M5C printer + the owner's print and filament settings."""
    sec = _read(os.path.join(PRUSA, "resources", "profiles", "Anker.ini"))

    def flat(kind, name):
        d, o = sec[f"{kind}:{name}"], {}
        for p in [x.strip() for x in d.get("inherits", "").split(";") if x.strip()]:
            o.update(flat(kind, p))
        o.update(d)
        return o
    base = {}
    for kind, name in (("printer", "AnkerMake M5C (0.4 mm nozzle)"), ("print", "Normal - M5C (0.4 mm nozzle) @ANKER"),
                       ("filament", "Generic PETG @ANKER")):
        base.update(flat(kind, name))
    own = _read(os.path.join(OWNER, "print", PRESETS[preset]))[""]
    keep = re.compile(r"(.*_speed|.*_acceleration|.*extrusion_width|perimeters|perimeter_generator|thin_walls|layer_height|first_layer_height|"
                      r"fill_density|fill_pattern|(top|bottom)_solid_layers|(top|bottom)_solid_min_thickness|support_material.*|"
                      r"ensure_vertical_shell_thickness|gap_fill_enabled|overhangs|extra_perimeters|brim_width|skirts)$")
    base.update({k: v for k, v in own.items() if keep.match(k) and (k in base or k.startswith("support_material"))})
    base = {k: v for k, v in base.items() if not k.startswith(("compatible", "inherits", "printer_model", "printer_variant",
                                                               "default_", "thumbnails", "post_process", "print_settings"))}
    base.update(support_material="1", support_material_auto="1", support_material_buildplate_only="0", dont_support_bridges="0")
    base.update({k: str(v) for k, v in override.items()})
    os.makedirs(TMP, exist_ok=True)
    path = os.path.join(TMP, f"{preset}_{uuid.uuid4().hex}.ini")
    with open(path, "w") as f:
        f.writelines(f"{k} = {v}\n" for k, v in base.items())
    return path


def slice_stl(stl, preset="proper", scale=1.0, keep=None, **override):
    ini = config(preset, **override)
    out = keep or os.path.join(TMP, f"{os.path.basename(stl)[:-4]}_{uuid.uuid4().hex}.gcode")
    cmd = [EXE, "--load", ini, "--center", "110,110", "--export-gcode", "-o", out]
    if scale != 1:
        cmd += ["--scale", str(scale)]
    r = subprocess.run(cmd + [stl], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    if not os.path.exists(out):
        raise RuntimeError(f"slicing failed for {stl}: {(r.stdout + r.stderr)[-600:]}")
    kind, sup, tot, last, moves = "", 0.0, 0.0, 0.0, 0
    grams, hours, z, sup_z = 0.0, 0.0, 0.0, []
    for line in open(out, encoding="utf8", errors="replace"):
        if line.startswith("G1"):
            m = re.search(r" E(-?[\d.]+)", line)
            if m and " X" in line:
                e = float(m[1])
                tot += max(e, 0)
                if kind.startswith("Support") and e > 0:
                    sup += e
                    if not sup_z or sup_z[-1] != z:
                        sup_z.append(z)
        elif line.startswith(";TYPE:"):
            kind = line[6:].strip()
        elif line.startswith(";Z:"):
            z = float(line[3:])
        elif line.startswith("; filament used [g]"):
            grams = float(line.split("=")[1])
        elif line.startswith("; estimated printing time (normal"):
            t = {u: int(n) for n, u in re.findall(r"(\d+)([dhms])", line.split("=")[1])}
            hours = t.get("d", 0) * 24 + t.get("h", 0) + t.get("m", 0) / 60 + t.get("s", 0) / 3600
    os.remove(ini)
    if not keep:
        os.remove(out)
    warn = [w.strip() for w in r.stdout.splitlines() if re.search(r"Floating|Loose|Low bed|Long bridging|Collapsing|empty layer", w)]
    return dict(grams=grams, hours=hours, support_g=grams * sup / max(tot, 1e-9), support_z=sup_z, warnings=warn)


if __name__ == "__main__":
    scale = float(sys.argv[1])
    for f in sys.argv[2:]:
        a = slice_stl(f, "proper", scale)
        b = slice_stl(f, "proper", scale, fill_density="100%", fill_pattern="rectilinear")
        print(f"BASE {os.path.basename(f):24s} total {a['grams']:5.0f} g  {a['hours']:4.1f} h  support {a['support_g']:4.0f} g"
              f"  | at 100% infill {b['grams']:5.0f} g {b['hours']:4.1f} h", flush=True)
