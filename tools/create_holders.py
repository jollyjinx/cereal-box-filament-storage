"""Build native SolidCraft cradles and optionally refresh matching Bambu projects."""

import os
import shutil
import subprocess
from tempfile import TemporaryDirectory
import argparse
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image
import trimesh as tm

from geometry import BUILD, read, solid, replace_mesh, model, mesh
from holder_geometry import design, cmd, BASE, RING, LID
from check_holders import verify_assembly
from holder_previews import plate_views

MAIN = "3D/3dmodel.model"
CONFIG = "Metadata/model_settings.config"
PLATE = "Metadata/plate_1.json"
PROFILE = "Metadata/project_settings.config"
RELS = "3D/_rels/3dmodel.model.rels"
OUT = BUILD / "holders"


def xml(node):
    return ET.tostring(node, encoding="utf-8", xml_declaration=True)


def plate_poses(chamber, p):
    poses = {
        5: f"1 0 0 0 1 0 0 0 1 {92 if chamber else 128} 128 0",
        1: f"1 0 0 0 0 1 0 -1 0 {170 if chamber else 128} {(92 if chamber else 186)+p['GaugeZ']} {-p['DisplayY']}",
    }
    if chamber:
        poses[3] = (
            f"1 0 0 0 -1 0 0 0 -1 170 {170+p['BoxY']} {p['BoxTop']+p['LidThickness']}"
        )
    return poses


def plate_layout(src, parts, names, p):
    root = ET.fromstring(src.read(MAIN))
    cfg = ET.fromstring(src.read(CONFIG))
    rel = ET.fromstring(src.read(RELS))
    cuts = ET.fromstring(src.read("Metadata/cut_information.xml"))
    plate = json.loads(src.read(PLATE))
    chamber = 3 in parts
    title = (
        "Lightweight spool holder "
        + ("with" if chamber else "without")
        + " desiccant box"
    )
    metadata = {
        "Title": title,
        "Description": "Kichly 4 L insert with a snap-in ring for a 41 mm hygrometer.",
        "ProfileTitle": "PETG, 0.4 mm nozzle, 0.2 mm layers",
        "Thumbnail_Small": "/Metadata/plate_1.png",
    }
    for node in root.findall("{*}metadata"):
        key = node.get("name")
        if key in metadata:
            node.text = metadata[key]
        elif key not in (
            "License",
            "Designer",
            "Application",
            "BambuStudio:3mfVersion",
            "Copyright",
            "Thumbnail_Middle",
        ):
            root.remove(node)

    poses = plate_poses(chamber, p)
    for i, transform in poses.items():
        root.find(f".//{{*}}item[@objectid='{i+1}']").set("transform", transform)
        cfg.find(f"assemble/assemble_item[@object_id='{i+1}'][@instance_id='0']").set(
            "transform", transform
        )

    entries = dict(zip(sorted(parts), plate["bbox_objects"], strict=True))
    plate["bbox_objects"] = []
    for i, m in parts.items():
        for node in cfg.find(f"object[@id='{i+1}']").iter():
            if "face_count" in node.attrib:
                node.set("face_count", str(len(m.faces)))
            if node.get("key", "").startswith("source_offset_"):
                node.set("value", "0")
            if node.get("key") == "name":
                node.set("value", names[i])
        pose = root.find(f".//{{*}}item[@objectid='{i+1}']").get("transform")
        item = solid(m).transform(np.fromstring(pose, sep=" ").reshape(4, 3).T.copy())
        x, y, _, u, v, _ = item.bounding_box()
        margin = 0 if i == 1 and not chamber else 4.67
        entries[i].update(
            name=names[i],
            area=item.slice(0.1).area(),
            bbox=[x - margin, y - margin, u + margin, v + margin],
        )
        plate["bbox_objects"].append(entries[i])
    boxes = np.array([o["bbox"] for o in plate["bbox_objects"]])
    plate["bbox_all"] = [*boxes.min(axis=0)[:2], *boxes.max(axis=0)[2:]]
    plate["first_layer_time"] = 0.0
    ET.register_namespace("", root.tag[1:].split("}")[0])
    ET.register_namespace(
        "p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
    )
    main = xml(root)
    ET.register_namespace("", rel.tag[1:].split("}")[0])
    return {
        MAIN: main,
        CONFIG: xml(cfg),
        PLATE: json.dumps(plate).encode(),
        RELS: xml(rel),
        "Metadata/cut_information.xml": xml(cuts),
    }


def object_xml(i, m):
    header = f"""<model unit="millimeter" xml:lang="en-US"
 xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
 xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
 requiredextensions="p"><resources><object id="{i}" type="model"
 p:UUID="{i:08x}-febd-4362-b18b-fc155240731e"><mesh></mesh></object></resources></model>"""
    return replace_mesh(header.encode(), m)


def package(src, target, parts, names, p, cover):
    files = {
        p: src.read(p)
        for p in [
            "[Content_Types].xml",
            "_rels/.rels",
            PROFILE,
            "Metadata/slice_info.config",
            "Metadata/filament_sequence.json",
        ]
    }
    files.update(plate_layout(src, parts, names, p))
    files.update({model(i): object_xml(i, m) for i, m in parts.items()})
    files.update(plate_views(parts, files[MAIN]))
    image = Image.open(
        cover if cover.exists() else BytesIO(files["Metadata/plate_1.png"])
    )
    for size, width in [("3mf", 240), ("small", 251), ("middle", 680)]:
        buf = BytesIO()
        image.resize(
            (width, round(width * image.height / image.width)), Image.Resampling.LANCZOS
        ).save(buf, format="PNG")
        files[f"Auxiliaries/.thumbnails/thumbnail_{size}.png"] = buf.getvalue()
    with ZipFile(target, "w", ZIP_DEFLATED) as out:
        for path, data in files.items():
            out.writestr(path, data)


def write_stl(m, path):
    m = m.copy()
    if path.name == "snap-in-ring.stl":
        m.vertices = m.vertices[:, [0, 2, 1]] * (1, -1, 1)
    if path.name == "desiccant-lid.stl":
        m.vertices *= (1, -1, -1)
    m.apply_translation(-m.bounds.mean(axis=0))
    m.apply_translation([0, 0, -m.bounds[0, 2]])
    m.export(path)
    loaded = tm.load_mesh(path)
    assert loaded.is_volume and min(loaded.area_faces) > 0 and loaded.bounds[0, 2] == 0
    assert abs(loaded.volume - m.volume) < 0.1


def fit_sample(parts, p, folder):
    # Keep both spring roots and the full nose. Leave the rear edge straight.
    end = p["SpringTip"] + p["SpringLength"] + 3
    assert end < p["DisplayY"] + 21
    nose = mesh(solid(parts[5]).trim_by_plane((0, -1, 0), -end))
    nose.apply_translation([0, -end - 6, 0])
    ring = tm.load_mesh(folder / "snap-in-ring.stl")
    ring.apply_translation([0, -ring.bounds[0, 1] + 6, 0])
    target = folder / "holder-fit-test.stl"
    tm.util.concatenate([nose, ring]).export(target)
    sample = tm.load_mesh(target)
    assert sample.is_volume and len(sample.split()) == 2
    assert all(abs(m.bounds[0, 2]) < 1e-5 for m in sample.split())


def verify(target, names, profile):
    with ZipFile(target) as z:
        assert z.testzip() is None
        if profile is not None:
            assert profile == z.read(PROFILE)
        cfg = ET.fromstring(z.read(CONFIG))
        placed = {}
        for item in ET.fromstring(z.read(MAIN)).findall(".//{*}item"):
            i = int(item.get("objectid")) - 1
            m = read(z, i)
            assert (
                m.is_volume
                and m.area_faces.min() > 1e-9
                and len(solid(m).decompose()) == 1
            )
            counts = [
                int(n.get("face_count"))
                for n in cfg.find(f"object[@id='{i+1}']").iter()
                if "face_count" in n.attrib
            ]
            assert counts == [len(m.faces)] * 2
            t = np.fromstring(item.get("transform"), sep=" ").reshape(4, 3)
            placed[i] = solid(m).transform(t.T.copy())
            assert abs(placed[i].bounding_box()[2]) < 1e-6
            x, y, _, u, v, _ = placed[i].bounding_box()
            assert min(x, y) > 5 and max(u, v) < 251
        assert placed.keys() == names.keys()
        for a, b in combinations(placed.values(), 2):
            assert (a ^ b).is_empty()
        if 3 not in placed:
            gap = placed[1].min_gap(placed[5], 1)
            assert gap > 0.19, f"Nested ring gap {gap:.4f} mm is too small"
            print(f"Nested ring clearance {gap:.4f} mm")
        print(target.name, "passed", len(placed), "parts")


def assemble(box, sc, raw, export):
    steps = [] if export else list(design(box))
    steps.extend(
        [
            cmd("parameters.list", filter="user"),
            cmd("inspect.interference"),
            cmd("view.apply", view="iso"),
        ]
    )
    cli = (
        os.environ.get("SOLIDCRAFT_CLI")
        or shutil.which("solidcraft-cli")
        or "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli"
    )
    args = [
        cli,
        "run",
        "-",
        "--in" if export else "--save",
        sc,
        "--out",
        raw,
        "--flat-faces",
        "compact",
        "--curved-faces",
        "chord",
        "--chord",
        "0.003",
        "--results",
    ]
    proc = subprocess.run(args, input=json.dumps(steps), text=True, capture_output=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr[-1200:] + proc.stdout[-1000:])
    results = json.loads(proc.stdout)
    for step, r in zip(steps, results, strict=True):
        if step["command"] == "sketch.solve":
            assert r["status"] == "solved" and r["dof"] == 0, r
    report = results[-2]
    assert not any(
        report[k] for k in ("count", "unchecked", "truncated", "budget_exceeded")
    ), report
    params = {v["name"]: v["value"] for v in results[-3]["parameters"]}
    parts = {}
    with ZipFile(raw) as z:
        for obj in ET.fromstring(z.read(MAIN)).findall(".//{*}object"):
            i = {BASE: 5, RING: 1, LID: 3}[obj.get("name")]
            parts[i] = tm.Trimesh(
                [[v.get(a) for a in "xyz"] for v in obj.findall(".//{*}vertex")],
                [
                    [v.get("v" + a) for a in "123"]
                    for v in obj.findall(".//{*}triangle")
                ],
                process=False,
            )
    verify_assembly(parts, params)
    return dict(sorted(parts.items())), params


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--export",
        action="store_true",
        help="Re-export saved designs without changing them",
    )
    parser.add_argument("--folder", type=Path, default=OUT)
    options = parser.parse_args()
    folder = options.folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder) as temp:
        staging = Path(temp)
        for box in (False, True):
            variant = ("with" if box else "without") + "-desiccant-box"
            project = folder / f"spool-holder-{variant}.3mf"
            sc = project.with_suffix(".sc")
            if sc.exists() and not options.export:
                parser.error(f"{sc} already exists. Use --export or another --folder.")
            print(sc.name)
            parts, p = assemble(
                box,
                sc if options.export else staging / sc.name,
                staging / "raw.3mf",
                options.export,
            )
            names = {1: "snap-in-ring.stl", 5: f"base-{variant}.stl"}
            if box:
                names[3] = "desiccant-lid.stl"
            assert names.keys() == parts.keys()
            for i, m in parts.items():
                target = staging / names[i]
                if target.exists():
                    assert (
                        m.export(file_type="stl") == ring
                    ), "Both designs must share one ring"
                else:
                    write_stl(m, target)
                    if i == 1:
                        ring = m.export(file_type="stl")
            if not box:
                fit_sample(parts, p, staging)
            if project.exists():
                with ZipFile(project) as src:
                    target = staging / project.name
                    package(src, target, parts, names, p, project.with_suffix(".png"))
                    verify(target, names, src.read(PROFILE))
            else:
                print("No matching Bambu template. Skipping plate packaging.")
        for path in staging.iterdir():
            if path.name != "raw.3mf":
                path.replace(folder / path.name)


if __name__ == "__main__":
    main()
