"""Catalogue sheet and example tank layouts, rendered from the finished STLs.
blender --background --python scripts/lineup.py -- catalogue|blend|(a name in layouts.py)"""
import glob
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

import common as K
import config as C
from layouts import CUBE, LAYOUTS, TANKS

NAMES = ["1  Angkor Wat", "2  Ruined gateway", "3  Tall tower", "4  Collapsed tower", "5  Brick temple wall", "6  Brick corner",
         "7  Gallery ruin", "8  Scatter, 6 parts", "9  Cave temple", "10  Cliff shrine", "11  Stupa + naga", "12  Lotus plinth", "13  Zen rock towers", "14  Naga Buddha", "15  Open tower", "16  Bayon face tower"]
SCATTER = {"08a": (-17, 16, 8), "08b": (28, 16, 0), "08c": (-32, -10, 15), "08d": (4, -12, -12), "08e": (43, -9, 20), "08f": (50, 18, 0)}


def material(name, col, rough=.8, emit=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission"].default_value = (*col, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def load(prefix, x, y, rz=0, z=0, mat=None):
    path = glob.glob(os.path.join(C.STL_DIR, prefix + "*.stl"))[0]
    bpy.ops.import_mesh.stl(filepath=path)
    ob = bpy.context.object
    ob.location, ob.rotation_euler = (x, y, z), (0, 0, math.radians(rz))
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def slab(name, x0, x1, y0, y1, z0, z1, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object
    o.name, o.scale = name, (x1 - x0, y1 - y0, z1 - z0)
    o.data.materials.append(mat)
    return o


def area(loc, target, energy, size, col=(1, 1, 1)):
    l = bpy.data.lights.new("area", "AREA")
    l.energy, l.size, l.color = energy, size, col
    o = bpy.data.objects.new("area", l)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def place(prefix, x, y, r, mat):
    ob = load(prefix, x, y, r, mat=mat)
    if prefix == "12":                                      # printed upside down, shown the right way up
        ob.rotation_euler = (math.pi, 0, math.radians(r))
        ob.location.z = ob.dimensions.z
    return ob


def catalogue(mat, render=True):
    white = material("label", (.9, .9, .85), emit=1.2)
    spots = [(n % 4 * 128, -(n // 4) * 188) for n in range(12)] + [(n * 128, -664) for n in range(4)]          # these are tall, so the last row sits lower
    for n, (x, y) in enumerate(spots):
        if n == 7:
            for k, (dx, dy, r) in SCATTER.items():
                load(k, x + dx, y + dy, r, mat=mat)
        elif n == 10:
            load("11a", x - 36, y, 12, mat=mat)
            load("11b", x + 24, y - 16, 12, mat=mat)
        elif n == 12:
            load("13a", x - 30, y, 15, mat=mat)
            load("13b", x + 30, y, 15, mat=mat)
        else:
            ob = place(f"{n + 1:02d}", x, y + {11: 14, 15: 10}.get(n, 0), {5: 10, 6: -20, 11: 14, 15: -14}.get(n, 24), mat)
            if n == 5:                                      # its origin is the corner, so centre it
                ob.location.x -= 28
                ob.location.y += 24
        cu = bpy.data.curves.new("t", "FONT")
        cu.body, cu.size, cu.align_x, cu.resolution_u = NAMES[n], 10.5, "CENTER", 24
        t = bpy.data.objects.new("t", cu)
        t.location, t.rotation_euler = (x, y - 62, 5), (math.radians(40), 0, 0)
        cu.materials.append(white)
        bpy.context.collection.objects.link(t)
    if not render:
        for ob in [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons) > 600000]:
            bpy.context.view_layer.objects.active = ob      # a lighter Buddha keeps the .blend under GitHub's limit
            d = ob.modifiers.new("light", "DECIMATE")
            d.ratio = .3
            bpy.ops.object.modifier_apply(modifier=d.name)
        return
    slab("floor", -900, 1400, -1400, 900, -3, 0, material("floor", (.02, .023, .028)))
    s = bpy.context.scene
    s.cycles.samples = 110
    s.render.resolution_x, s.render.resolution_y = 3840, 4300
    c = (192, -332, 20)
    area((-300, -520, 800), c, 4.0e7, 260, (1, .95, .88))
    area((850, 80, 600), c, 1.5e7, 400, (.75, .85, 1))
    s.camera.data.type, s.camera.data.ortho_scale = "ORTHO", 602
    K.shoot("catalogue", c, -90, 40, 1500)


def tank(name, mat):
    W, D, H = TANKS.get(name, CUBE)
    w, d = W / 2, D / 2
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=int(W * .85), y_subdivisions=int(D * .85), size=1)
    g = bpy.context.object
    g.scale = (W, D, 1)
    bpy.ops.object.transform_apply(scale=True)
    for scale, k in ((9, 6), (3, 2.6)):
        t = bpy.data.textures.new("g", "VORONOI" if scale == 3 else "CLOUDS")
        t.noise_scale = scale if scale == 3 else 45
        m = g.modifiers.new("d", "DISPLACE")
        m.texture, m.strength, m.mid_level, m.texture_coords = t, k, .5, "LOCAL"
    g.data.materials.append(material("substrate", (.012, .012, .014), .95))
    slab("back", -w, w, d, d + 4, -20, H, material("black", (.004, .004, .005), .6))
    for p, x, y, r, *z in LAYOUTS[name]:
        ob = place(p, x, y, r, mat)
        ob.location.z += z[0] if z else 0 if p == "12" else -1 if p.startswith("08") else -5
    glass = material("edge", (.10, .16, .18), .3)
    for x in (-w, w):
        slab("edge", x - 1, x + 1, -d - 1, -d + 1, -12, H, glass)
    for x in ((-W / 4, W / 4) if W > 500 else (0,)):
        area((x + 40, -40, 420), (x, 0, 0), 3.6e6, 130, (.92, .97, 1))
        area((x - 260, -520, 330), (x, 0, 40), 4.2e6, 120, (1, .93, .84))
    s = bpy.context.scene
    s.cycles.samples = 96
    s.render.resolution_x, s.render.resolution_y = (2400, 900) if W > 500 else (1920, 1200)
    s.camera.data.lens = 50
    K.shoot("layout_" + name, (0, 0, 60 if W > 500 else 42), -90, 20, W * (1.42 if W > 500 else 1.02) + D * .85)


if __name__ == "__main__":
    mode = sys.argv[-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="io_mesh_stl")
    K.setup_scene(48)
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    mat = K.stone_material()
    if mode in ("catalogue", "blend"):
        catalogue(mat, mode == "catalogue")
        if mode == "blend":
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.ROOT, "aquarium_set.blend"), compress=True)
    else:
        tank(mode, mat)
    print("LINEUP done", mode)
