"""Render the published meshes with Blender. Run after public_models.py."""

from pathlib import Path
import math
import sys
import zipfile
import xml.etree.ElementTree as ET
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images"
preview = "--preview" in sys.argv
if preview:
    OUT = ROOT / ".local" / "mit"


def model(name):
    with zipfile.ZipFile(ROOT / "models" / (name + ".3mf")) as z:
        return ET.fromstring(z.read("3D/3dmodel.model"))


def objects(name):
    root = model(name)
    return [
        obj for obj in root.findall(".//{*}object") if obj.find("{*}mesh") is not None
    ]


def mesh(obj, colour, place, angle=0, front=False, offset=0, transform=None):
    vertices = []
    for p in obj.findall(".//{*}vertex"):
        x, y, z = [float(p.get(k)) for k in "xyz"]
        if transform is not None:
            x, y, z = transform @ Vector((x, y, z))
        z += offset
        if front:
            x, z = -x, 5.6 - z
        vertices.append((x * 0.1, y * 0.1, z * 0.1))
    faces = [
        [int(t.get("v" + k)) for k in "123"] for t in obj.findall(".//{*}triangle")
    ]
    geo = bpy.data.meshes.new(obj.get("name"))
    geo.from_pydata(vertices, [], faces)
    body = bpy.data.objects.new(geo.name, geo)
    sc.collection.objects.link(body)
    body.location = Vector(place) * 0.1
    body.rotation_euler.z = angle
    body.data.materials.append(materials[colour])
    if colour in ("frame", "lid", "ring"):
        bevel = body.modifiers.new("Edge highlights", "BEVEL")
        bevel.width = 0.012
        bevel.segments = 3
        bevel.limit_method = "ANGLE"
        bevel.angle_limit = 0.46
        bevel.harden_normals = True


def label(index, x, y, angle=0, front=True):
    mesh(labels[index * 2], "face", (x, y, 0), angle, front, 2.8)
    mesh(labels[index * 2 + 1], "text", (x, y, 0), angle, front, 0.2)


def holder(box, x, y, angle):
    for part in box_parts if box else open_parts:
        colour = {"snap-in-ring": "ring", "desiccant-lid": "lid"}.get(
            part.get("name"), "frame"
        )
        mesh(part, colour, (x, y, 0), angle)


def setup(width, elevation, ratio=4 / 3, dark=False):
    global sc, materials
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4 if preview else 20
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 720 if preview else (2400 if ratio < 1.3 else 1800)
    sc.render.resolution_y = round(sc.render.resolution_x / ratio)
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.9, 1, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    materials = {}
    for name, color in dict(
        face=(0.88, 0.9, 0.93),
        text=(0.008, 0.012, 0.02),
        frame=(0.026, 0.24, 0.28),
        ring=(0.99, 0.24, 0.042),
        lid=(0.09, 0.49, 0.5),
        ground=(0.055, 0.105, 0.15) if dark else (0.47, 0.55, 0.61),
    ).items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = 0.42
        materials[name] = mat
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.001))
    bpy.context.object.data.materials.append(materials["ground"])
    for loc, power, size in [
        ((-14, -10, 20), 4700, 7),
        ((12, 15, 12), 1600, 9),
        ((15, -6, 9), 600, 10),
    ]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
    bpy.ops.object.camera_add(
        location=(0, -40 * math.cos(elevation), 40 * math.sin(elevation))
    )
    sc.camera = bpy.context.object
    sc.camera.rotation_euler = (math.pi / 2 - elevation, 0, 0)
    sc.camera.data.type = "ORTHO"
    sc.camera.data.ortho_scale = width * 0.1


def save(name):
    OUT.mkdir(exist_ok=True, parents=True)
    sc.render.filepath = str(OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def open_plate(name, size, centres, caption_text):
    """Place complete 3MF builds at the given frame centres in bed coordinates."""
    from mathutils import Matrix

    bed_x, bed_y = size
    setup(bed_y * 1.43, math.radians(61))
    bpy.context.scene.objects["Plane"].location.z = -0.5
    for key, rgb in [
        ("plate", (0.027, 0.038, 0.052)),
        ("grid", (0.102, 0.132, 0.157)),
        ("ink", (0.65, 0.72, 0.77)),
    ]:
        mat = materials["ground"].copy()
        mat.name = key
        shader = mat.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*rgb, 1)
        shader.inputs["Roughness"].default_value = 0.78
        materials[key] = mat

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.25))
    plate = bpy.context.object
    plate.dimensions = (bed_x / 10, bed_y / 10, 0.5)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    plate.data.materials.append(materials["plate"])
    bevel = plate.modifiers.new("Plate edge", "BEVEL")
    bevel.width = 0.18
    bevel.segments = 6
    for across, span, length in [(True, bed_y, bed_x), (False, bed_x, bed_y)]:
        limit = (span - 6) // 20
        for i in range(-limit, limit + 1):
            bpy.ops.mesh.primitive_plane_add(
                size=1, location=(0, i, 0.001) if across else (i, 0, 0.001)
            )
            line = bpy.context.object
            width = 0.028 if i % 5 == 0 else 0.014
            run = (length - 6) / 10
            line.dimensions = (run, width, 0) if across else (width, run, 0)
            line.data.materials.append(materials["grid"])

    bpy.ops.object.text_add(location=(0, -bed_y / 20 + 1.05, 0.003))
    caption = bpy.context.object
    caption.data.body = (
        f"{caption_text}     /     {len(centres)} SETS     /     {bed_x} × {bed_y} mm"
    )
    caption.data.size = bed_y / 345
    caption.data.align_x = "CENTER"
    caption.data.align_y = "CENTER"
    caption.data.materials.append(materials["ink"])

    root = model("spool-holder-without-desiccant-box")
    parts = {obj.get("id"): obj for obj in root.findall(".//{*}object")}
    items = root.findall("./{*}build/{*}item")
    frame = next(
        i for i in items if parts[i.get("objectid")].get("name").startswith("base-")
    )
    origin = Vector(list(map(float, frame.get("transform").split()[9:])))
    for item in items:
        part = parts[item.get("objectid")]
        values = list(map(float, item.get("transform").split()))
        # 3MF uses row vectors. Convert to Blender's column-vector convention.
        pose = Matrix([values[i : i + 3] for i in (0, 3, 6)]).transposed().to_4x4()
        pose.translation = Vector(values[9:]) - origin
        colour = "ring" if part.get("name") == "snap-in-ring" else "frame"
        for x, y, angle in centres:
            mesh(part, colour, (x - bed_x / 2, y - bed_y / 2, 0), angle, transform=pose)
    save(name)


open_plate(
    "08-open-holder-print-bed", (256, 256), [(x, 128, 0) for x in (48, 128, 208)], "X2D"
)
open_plate(
    "09-h3c-print-bed",
    (330, 320),
    [(x, 119, 0) for x in (45, 125, 205, 285)] + [(165, 266, math.pi / 2)],
    "H3C",
)
if "--plate-only" in sys.argv:
    sys.exit(0)


open_parts = objects("spool-holder-without-desiccant-box")
box_parts = objects("spool-holder-with-desiccant-box")
labels = objects("filament-labels")
setup(275, 0.86)
holder(True, -63, -5, -0.33)
holder(False, 15, 4, -0.33)
for i, n in enumerate([1, 15, 27, 22, 4]):
    label(n, 104, -69 + i * 32, 0.025)
save("01-filament-storage")
setup(117, 1.08, dark=True)
for i, n in enumerate([1, 15, 27, 22, 4, 0]):
    label(n, (-25, 25)[i % 2], 27 - (i // 2) * 29, 0, i != 5)
save("02-label-detail")
for front in (True, False):
    setup(246, math.pi / 2 if front else 1.06, 1.18, dark=True)
    for i in range(40):
        r, c = divmod(i, 5)
        label(i, (c - 2) * 45.9, (3.5 - r) * 24, 0, front)
    save("03-labels-front" if front else "04-labels-print-bed")
