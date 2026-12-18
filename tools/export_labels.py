"""Export the saved SolidCraft inscriptions as a two-colour Bambu project."""

from copy import deepcopy
from io import BytesIO
from uuid import uuid5, NAMESPACE_URL
import argparse
from pathlib import Path
import json
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

import manifold3d as md
import numpy as np
from PIL import Image, ImageDraw
import trimesh as tm

from geometry import model, solid, replace_mesh
from create_labels import CLI, Sheet
from label_blank import command


def export_geometry(tmp, design):
    # Read the saved file once. Take a mid-depth section of the actual letters
    # to avoid tiny cap triangles and use matching contours for both colours.
    raw = tmp / "export.3mf"
    # In a disposable CLI session export the lettering, then rewind before the
    # first copy to recover the exact current blank without any inlay cuts.
    with ZipFile(design) as sc:
        features = json.loads(sc.read("document.json"))["features"]
    marker = next(i for i, f in enumerate(features) if f["name"] == "Position 1")
    if any(f["type"].startswith("mesh_") for f in features):
        raise ValueError("This exporter expects the native parametric sheet.")
    query = json.dumps(
        [
            command("parameters.list", filter="user"),
            command(
                "file.export",
                path=str(raw),
                flat_faces="compact",
                curved_faces="chord",
                chord=0.005,
            ),
            command("timeline.rollback", position=marker),
        ]
    )
    run = subprocess.run(
        [
            CLI,
            "run",
            "-",
            "--in",
            design,
            "--out",
            tmp / "blank.stl",
            "--results",
            "--flat-faces",
            "compact",
            "--curved-faces",
            "chord",
            "--chord",
            "0.005",
        ],
        input=query,
        capture_output=True,
        text=True,
    )
    if run.returncode:
        raise RuntimeError(run.stderr[-2000:] + run.stdout[-500:])
    values = json.loads(run.stdout)[0]["parameters"]
    dims = {p["name"]: p["value"] for p in values if p["unit"] == "mm"}
    blank = tm.load_mesh(tmp / "blank.stl")
    assert blank.is_volume and len(blank.split()) == 1
    assert np.allclose(
        blank.extents, [dims["LabelWidth"], dims["LabelHeight"], dims["OverallDepth"]]
    )
    assert np.isclose(blank.bounds[0, 2], 0)
    if dims["FaceThickness"] <= 0.4 or dims["GridGap"] <= 0:
        raise ValueError(
            "Use a positive grid gap and a face thicker than the 0.4 mm inlays."
        )
    return raw, values, dims, blank


def inscriptions(raw, values, keys, centres, depth):
    params = {p["name"]: p["text"] for p in values if p.get("text")}
    with ZipFile(raw) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    assert all(not i.get("transform") for i in root.findall(".//{*}item"))
    groups = [[] for _ in keys]
    for obj in root.findall(".//{*}object"):
        name = obj.get("name")
        if name.startswith("Label"):
            continue
        idx = int(re.fullmatch(r"Text ([1-9]\d*)(?: \(\d+\))?", name)[1]) - 1
        vertices = [
            [float(v.get(a)) for a in "xyz"] for v in obj.findall(".//{*}vertex")
        ]
        faces = [
            [int(f.get(a)) for a in ("v1", "v2", "v3")]
            for f in obj.findall(".//{*}triangle")
        ]
        glyph = tm.Trimesh(vertices, faces, process=False)
        assert glyph.is_volume and np.allclose(glyph.bounds[:, 2], [depth - 0.4, depth])
        section = solid(glyph).slice(depth - 0.2)
        assert section.area() > 0
        groups[idx].append(section)
    for key, (x, y), sections in zip(keys, centres, groups, strict=True):
        name = (params[key + "Line1"] + " " + params.get(key + "Line2", "")).strip()
        if not sections:
            raise ValueError(f"{key} – no lettering found")
        profile = md.CrossSection.batch_boolean(sections, md.OpType.Add)
        if abs(profile.area() - sum(s.area() for s in sections)) > 1e-5:
            raise ValueError(f"{key} – overlapping lettering")
        # Rotate 180 degrees around Y for face-down printing.
        profile = profile.translate((-x, -y)).mirror((1, 0)).simplify(0.002)
        yield name, profile


def parts(blank, profile):
    # The two material volumes have separate local origins.
    front = blank.bounding_box()[2]
    ink = profile.extrude(0.4).translate((0, 0, front))
    if (ink - blank).volume() > 1e-6 or (
        profile.offset(0.6) - blank.slice(front + 0.001)
    ).area() > 1e-6:
        raise ValueError("Lettering too large. Reduce the letter height in SolidCraft.")
    base = blank - ink
    assert len(base.decompose()) == 1 and (base ^ ink).volume() < 1e-6
    assert abs(base.volume() + ink.volume() - blank.volume()) < 1e-5
    for part in (base, ink.translate((0, 0, -front - 0.2))):
        data = part.to_mesh64()
        m = tm.Trimesh(data.vert_properties, data.tri_verts, process=False)
        assert m.is_volume and m.area_faces.min() > 0
        yield m


def reading_side(blank, profiles, centres):
    # Draw the actual front and bevel sections with the print transform undone.
    extent = np.max(np.abs(centres), axis=0) * 2 + [51, 29]
    scale = 20 if len(centres) > 5 else 32
    size = tuple(np.ceil(extent * scale).astype(int))
    image = Image.new("RGB", size, "#e3e8ee")
    draw = ImageDraw.Draw(image)
    body = solid(blank)
    bevel = body.slice(blank.bounds[0, 2] + 0.4)
    face = body.slice(blank.bounds[0, 2] + 0.001)
    for (x, y), ink in zip(centres, profiles, strict=True):
        centre = np.array(size) / 2 + np.array([x, -y]) * scale

        def draw_section(section, color, shift=0):
            contours = []
            for loop in section.to_polygons():
                u, v = loop.T
                area = np.roll(u, 1) @ v - np.roll(v, 1) @ u
                contours.append((area, loop))
            for area, loop in sorted(contours, key=lambda a: -abs(a[0])):
                pts = centre + [0, shift * scale] - loop * scale
                draw.polygon(list(map(tuple, pts)), color if area > 0 else "white")

        draw_section(bevel, "#bdc6d0", 0.45)
        draw_section(bevel, "#a4afbd")
        draw_section(face, "white")
        draw_section(ink, "#1d232b")
    return image.resize((size[0] // 2, size[1] // 2), Image.Resampling.LANCZOS)


def previews(blank, profiles, design, centres, origin):
    cover = reading_side(blank, profiles, centres)
    cover.save(design.with_suffix(".png"))
    images = {
        f"Auxiliaries/.thumbnails/thumbnail_{size}.png": cover.resize(
            (w, round(w * cover.height / cover.width)), Image.Resampling.LANCZOS
        )
        for size, w in [("3mf", 512), ("middle", 1000), ("small", 256)]
    }
    plate = {
        key: Image.new("RGBA", (512, 512))
        for key in ["plate", "plate_no_light", "pick", "top"]
    }
    draws = {key: ImageDraw.Draw(im) for key, im in plate.items()}
    for i, (x, y) in enumerate(centres):
        points = (blank.vertices[:, :2] + [origin[0] + x, origin[1] + y]) * [2, -2] + [
            0,
            512,
        ]
        for j in np.argsort(blank.triangles_center[:, 2]):
            if blank.face_normals[j, 2] <= 0:
                continue
            poly = list(map(tuple, points[blank.faces[j]]))
            g = 242 if blank.triangles_center[j, 2] < 0 else 153
            for key, draw in draws.items():
                color = (10 + i, 4, 0, 255) if key == "pick" else (g, g, g, 255)
                draw.polygon(poly, color)
    images.update({f"Metadata/{k}_1.png": im for k, im in plate.items()})
    for path, im in images.items():
        data = BytesIO()
        im.save(data, format="PNG")
        yield path, data.getvalue()


def build(tmp, src, sheet):
    design, keys = sheet.design, sheet.keys
    raw, values, dims, blank = export_geometry(tmp, design)
    centres = sheet.centres(dims)
    depth = dims["OverallDepth"]
    # Shift the full sheet away from the X1 exclusion zone and purge tower.
    origin = (132, 115) if len(keys) > 5 else (128, 128)
    files = {
        k: src.read(k)
        for k in [
            "[Content_Types].xml",
            "_rels/.rels",
            "Metadata/project_settings.config",
            "Metadata/slice_info.config",
            "Metadata/filament_sequence.json",
        ]
    }
    if np.any(
        np.max(np.abs(centres), axis=0) + blank.extents[:2] / 2
        > np.minimum(origin, 256 - np.array(origin))
    ):
        raise ValueError("The sheet extends beyond the print plate.")
    blank.vertices = blank.vertices * [-1, 1, -1] + [0, 0, depth / 2]
    body = solid(blank)
    config = ET.fromstring(src.read("Metadata/model_settings.config"))
    main = "3D/3dmodel.model"
    doc = ET.fromstring(src.read(main))
    ET.register_namespace("", doc.tag[1:].split("}")[0])
    ET.register_namespace(
        "p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
    )
    for node in doc.findall("{*}metadata"):
        if node.get("name") == "Title":
            node.text = design.stem
        elif node.get("name") not in [
            "Application",
            "BambuStudio:3mfVersion",
            "Designer",
            "License",
            "Copyright",
        ]:
            doc.remove(node)
    resources, build = doc.find("{*}resources"), doc.find("{*}build")
    plate, assemble = config.find("plate"), config.find("assemble")
    # Clone the first two-colour label with unique object, part and instance IDs.
    prod = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
    rel = "3D/_rels/3dmodel.model.rels"
    links = ET.fromstring(src.read(rel))
    template = src.read(model(1))
    base_obj = config.find("object[@id='3']")
    instance = plate.find("model_instance")
    assembly = assemble.findall("assemble_item[@object_id='3']")
    first, item, link = resources[0], build[0], links[0]
    for obj in config.findall("object"):
        config.remove(obj)
    for child in plate.findall("model_instance"):
        plate.remove(child)
    for parent in (resources, build, assemble, links):
        del parent[:]
    profiles = []
    for i, (name, profile) in enumerate(
        inscriptions(raw, values, keys, centres, depth), 1
    ):
        profiles.append(profile)
        try:
            a, b = parts(body, profile)
        except (ValueError, AssertionError) as err:
            raise ValueError(f"{keys[i-1]} {name} – {err}") from err
        uid = str(3 * i)

        def identifier(tag):
            return str(uuid5(NAMESPACE_URL, f"{design.stem}/{i}/{tag}"))

        resource, placed, relation = map(deepcopy, (first, item, link))
        resource.set("id", uid)
        resource.set(prod + "UUID", identifier("object"))
        placed.set("objectid", uid)
        placed.set(prod + "UUID", identifier("item"))
        relation.set("Target", "/" + model(i))
        relation.set("Id", f"rel-{i}")
        links.append(relation)
        resources.append(resource)
        build.append(placed)
        obj = deepcopy(base_obj)
        config.insert(i - 1, obj)
        obj.set("id", uid)
        obj.find("metadata[@key='name']").set("value", name)
        obj.find("metadata[@face_count]").set(
            "face_count", str(len(a.faces) + len(b.faces))
        )
        parts_xml = template
        for j, (component, part, m) in enumerate(
            zip(resource[0], obj.findall("part"), (a, b), strict=True)
        ):
            pid = str(3 * i - 2 + j)
            component.set(prod + "path", "/" + model(i))
            component.set(prod + "UUID", identifier(f"component{j}"))
            component.set("objectid", pid)
            z = depth / 2 if j == 0 else 0.2
            component.set("transform", f"1 0 0 0 1 0 0 0 1 0 0 {z}")
            part.find("metadata[@key='source_offset_y']").set("value", "0")
            part.find("metadata[@key='source_offset_z']").set("value", str(z))
            part.find("metadata[@key='matrix']").set(
                "value", f"1 0 0 0 0 1 0 0 0 0 1 {2*z} 0 0 0 1"
            )
            part.set("id", pid)
            part.set("uuid", identifier(f"part{j}"))
            part.find("metadata[@key='source_object_id']").set("value", str(i - 1))
            part.find("mesh_stat").set("face_count", str(len(m.faces)))
            tag = f'<object id="{pid}" p:UUID="{identifier(f"mesh{j}")}"'
            parts_xml = re.sub(
                rf'<object id="{j+1}" p:UUID="[^"]+"'.encode(), tag.encode(), parts_xml
            )
        meshes = iter((a, b))
        files[model(i)] = re.sub(
            b"<mesh>.*?</mesh>",
            lambda m: replace_mesh(m[0], next(meshes)),
            parts_xml,
            flags=re.S,
        )
        inst = deepcopy(instance)
        inst.find("metadata[@key='object_id']").set("value", uid)
        inst.find("metadata[@key='identify_id']").set("value", str(1033 + i))
        plate.append(inst)
        x, y = centres[i - 1]
        transform = f"1 0 0 0 1 0 0 0 1 {origin[0]+x} {origin[1]+y} 0"
        placed.set("transform", transform)
        for ref in assembly:
            row = deepcopy(ref)
            row.set("object_id", uid)
            if "volume_id" not in row.attrib:
                row.set("transform", transform)
            else:
                row.set(
                    "transform", resource[0][int(row.get("volume_id"))].get("transform")
                )
            assemble.append(row)
        print(i, name, len(a.faces), len(b.faces), flush=True)
    files[main] = ET.tostring(doc, encoding="utf-8", xml_declaration=True)
    ET.register_namespace("", links.tag[1:].split("}")[0])
    files[rel] = ET.tostring(links, encoding="utf-8", xml_declaration=True)
    files["Metadata/model_settings.config"] = ET.tostring(
        config, encoding="utf-8", xml_declaration=True
    )
    files.update(previews(blank, profiles, design, centres, origin))
    target = design.with_suffix(".3mf")
    draft = target.with_suffix(".3mf.tmp")
    with ZipFile(draft, "w", compression=ZIP_DEFLATED) as out:
        for path, data in files.items():
            out.writestr(path, data)
    draft.replace(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sample", action="store_true", help="Export the five-label sample"
    )
    parser.add_argument("--template", type=Path, help="Two-colour Bambu label project")
    parser.add_argument("--design", type=Path, help="Override the saved sheet path")
    args = parser.parse_args()
    sheet = Sheet(args.sample)
    if args.design:
        sheet.design = args.design.resolve()
    template = args.template or sheet.design.with_suffix(".3mf")
    with TemporaryDirectory() as work, ZipFile(template) as src:
        build(Path(work), src, sheet)
