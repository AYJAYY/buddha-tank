"""Blender side: load finished STLs with flat shading and render them."""
import math
import os

import bpy
from mathutils import Vector

import config as C


def load(name):
    bpy.ops.import_mesh.stl(filepath=os.path.join(C.STL_DIR, name + ".stl"))
    ob = bpy.context.selected_objects[0]
    for p in ob.data.polygons:
        p.use_smooth = False
    return ob


def stone_material():
    """Plain single-colour filament with darker crevices, nothing that flatters the model."""
    m = bpy.data.materials.new("stone")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .75
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 2.5
    ao.samples = 8
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .35
    ramp.color_ramp.elements[0].color = (.045, .05, .058, 1)
    ramp.color_ramp.elements[1].position = .85
    ramp.color_ramp.elements[1].color = (.2, .215, .235, 1)
    nt.links.new(ao.outputs["AO"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    return m


def setup_scene(samples=48, res=1000):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.resolution_x = s.render.resolution_y = res
    s.view_settings.view_transform = "Standard"
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.05, .056, .066, 1)
    for loc, energy, size, col in [((-190, -230, 260), 5.5e6, 60, (1, .96, .9)), ((260, -120, 140), 1.3e6, 120, (.75, .85, 1)),
                                   ((60, 260, 260), 3e6, 90, (.85, .92, 1))]:
        l = bpy.data.lights.new("key", "AREA")
        l.energy, l.size, l.color = energy, size, col
        o = bpy.data.objects.new("key", l)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 40)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 70
    cam.data.clip_end = 5000
    s.collection.objects.link(cam)
    s.camera = cam


def shoot(path, target, angle, elev, dist):
    a, e = math.radians(angle), math.radians(elev)
    t = Vector(target)
    cam = bpy.context.scene.camera
    cam.location = t + dist * Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    if not os.path.isabs(path):
        path = os.path.join(C.RENDER_DIR, path + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
