"""Catalogue sheet and example tank layouts, rendered from the finished STLs.
blender --background --python scripts/lineup.py -- catalogue|temple|ruins|rocks|blend"""
import glob
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

import common as K
import config as C

NAMES = ["1  Angkor Wat", "2  Ruined gateway", "3  Tall tower", "4  Collapsed tower", "5  Brick temple wall", "6  Brick corner",
         "7  Gallery ruin", "8  Scatter, 6 parts", "9  Cave temple", "10  Cliff shrine", "11  Stupa + naga", "12  Lotus plinth", "13  Zen rock towers"]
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
    spots = [(n % 4 * 128, -(n // 4) * 188) for n in range(12)] + [(192, -564)]
    for n, (x, y) in enumerate(spots):
        if n == 7:
            for k, (dx, dy, r) in SCATTER.items():
                load(k, x + dx, y + dy, r, mat=mat)
        elif n == 10:
            load("11a", x - 22, y, 20, mat=mat)
            load("11b", x + 20, y, 20, mat=mat)
        elif n == 12:
            load("13a", x - 30, y, 15, mat=mat)
            load("13b", x + 30, y, 15, mat=mat)
        else:
            ob = place(f"{n + 1:02d}", x, y + (14 if n == 11 else 0), {5: 10, 6: -20, 11: 14}.get(n, 24), mat)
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
        return
    slab("floor", -900, 1400, -1400, 900, -3, 0, material("floor", (.02, .023, .028)))
    s = bpy.context.scene
    s.cycles.samples = 110
    s.render.resolution_x, s.render.resolution_y = 3840, 4000
    c = (192, -286, 20)
    area((-300, -520, 800), c, 4.0e7, 260, (1, .95, .88))
    area((850, 80, 600), c, 1.5e7, 400, (.75, .85, 1))
    s.camera.data.type, s.camera.data.ortho_scale = "ORTHO", 548
    K.shoot("catalogue", c, -90, 40, 1500)


LAYOUTS = {   # prefix, x, y, rotation; the tank interior is 355 x 355, substrate top is z = 0
    "temple": [("01", -78, 85, 8), ("12", 55, -10, 0), ("11b", -18, -55, 0), ("11a", 138, 40, 0), ("03", 118, 118, -15), ("13b", -110, -55, 0),
               ("08a", -60, -110, 25), ("08e", 110, -100, 40), ("08c", 30, -115, -20)],
    "ruins": [("02", -100, 80, 20), ("04", 112, 92, -14), ("05", 8, 125, 0), ("12", 0, -5, 0), ("07", 118, -35, 70), ("13a", -112, -40, 0),
              ("08a", -75, -100, -30), ("08d", 40, -112, 15), ("08f", -15, -120, 0)],
    "rocks": [("09", -95, 88, 10), ("10", 95, 95, -10), ("12", 0, -20, 0), ("06", -140, -60, 40), ("11b", 90, -25, 0),
              ("13a", 122, -70, 0), ("13b", 82, -95, 0), ("08e", -40, -118, 0), ("08b", 30, -120, 0)],
}


def tank(name, mat):
    sub = material("substrate", (.012, .012, .014), .95)
    stand = material("placeholder", (.10, .13, .16), .7)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=300, size=355)
    g = bpy.context.object
    for scale, k in ((9, 6), (3, 2.6)):
        t = bpy.data.textures.new("g", "VORONOI" if scale == 3 else "CLOUDS")
        t.noise_scale = scale if scale == 3 else 45
        d = g.modifiers.new("d", "DISPLACE")
        d.texture, d.strength, d.mid_level, d.texture_coords = t, k, .5, "LOCAL"
    g.data.materials.append(sub)
    slab("back", -178, 178, 177, 181, -20, 330, material("black", (.004, .004, .005), .6))
    for p, x, y, r in LAYOUTS[name]:
        ob = place(p, x, y, r, mat)
        ob.location.z += 0 if p == "12" else -1 if p.startswith("08") else -5
        if p == "12":                                       # plain stand-in, about the size of the owner's Buddha bust
            for loc, sc in (((x, y, 42), (36, 24, 20)), ((x, y - 2, 86), (23, 23, 31)), ((x, y, 116), (13, 13, 13)), ((x, y, 131), (8, 8, 9))):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=loc)
                bpy.context.object.scale = sc
                bpy.ops.object.shade_smooth()
                bpy.context.object.data.materials.append(stand)
    glass = material("edge", (.10, .16, .18), .3)
    for x in (-178, 178):
        slab("edge", x - 1, x + 1, -179, -177, -12, 330, glass)
        slab("edge", x - 1, x + 1, -178, 178, 328, 330, glass)
    slab("edge", -178, 178, -179, -177, 328, 330, glass)
    area((0, -60, 420), (0, -40, 0), 2.6e6, 160, (.92, .97, 1))
    area((-250, -600, 330), (0, 0, 60), 1.6e6, 200, (1, .95, .9))
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = 1300, 1200
    s.camera.data.lens = 50
    K.shoot("layout_" + name, (0, 10, 105), -90, 13, 760)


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
