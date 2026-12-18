"""Render one assembled spool holder with Blender in background mode."""

from pathlib import Path
import bpy
import sys
import zipfile
import xml.etree.ElementTree as ET
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 10
sc.cycles.max_bounces = 4
sc.cycles.use_denoising = True
sc.render.resolution_x = 1440
sc.render.resolution_y = 1080
sc.render.resolution_percentage = 100
sc.world = bpy.data.worlds.new("Sky")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.82, 0.9, 1, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.48
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"


def color(obj, c):
    m = bpy.data.materials.new(obj.name)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*c, 1)
    shader.inputs["Roughness"].default_value = 0.38
    obj.data.materials.append(m)


def point(obj, target=(0, 0, 0.4)):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


target = Path(sys.argv[sys.argv.index("--") + 1])
with zipfile.ZipFile(target) as z:
    for i, name, c in [
        (5, "Base", (0.036, 0.265, 0.29)),
        (1, "Snap-in ring", (0.96, 0.256, 0.048)),
        (3, "Lid", (0.11, 0.47, 0.47)),
    ]:
        if i == 3 and "3D/Objects/object_3.model" not in z.namelist():
            continue
        root = ET.fromstring(z.read(f"3D/Objects/object_{i}.model"))
        v = []
        for p in root.findall(".//{*}vertex"):
            x, y, h = [float(p.get(j)) for j in "xyz"]
            v.append(Vector((x, y, h)) * 0.1)
        f = [
            [int(p.get("v" + j)) for j in "123"] for p in root.findall(".//{*}triangle")
        ]
        me = bpy.data.meshes.new(name)
        me.from_pydata(v, [], f)
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        color(ob, c)
        mod = ob.modifiers.new("Edges", "BEVEL")
        mod.width = 0.014
        mod.segments = 3
        mod.limit_method = "ANGLE"
        mod.angle_limit = 0.46
        mod.harden_normals = True
bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 0, -0.001))
color(bpy.context.object, (0.72, 0.76, 0.8))
for pos, power, size in [
    ((-8, -10, 23), 4600, 14),
    ((9, 13, 16), 3250, 12),
    ((17, -7, 7), 1100, 10),
]:
    bpy.ops.object.light_add(type="AREA", location=pos)
    l = bpy.context.object
    l.data.energy = power
    l.data.shape = "DISK"
    l.data.size = size
    point(l)
bpy.ops.object.camera_add(location=(28, -16, 26))
sc.camera = bpy.context.object
point(sc.camera, (0, 0, 1.65))
sc.camera.data.type = "ORTHO"
sc.camera.data.ortho_scale = 24.8
sc.render.filepath = str(target.with_suffix(".png"))
bpy.ops.render.render(write_still=True)
