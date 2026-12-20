"""Package the source and Thingiverse gallery, optionally including a separate local model bundle."""

import argparse
from hashlib import sha256
import json
import shutil
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from holder_plates import LAYOUTS, MODEL, SINGLE, plate_xml

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
README_PHOTOS = ["images/printed-boxes.jpg", "images/printed-parts.jpg"]
GALLERY = [
    "THINGIVERSE.md",
    *README_PHOTOS,
    "images/01-filament-storage.png",
    "images/08-open-holder-print-bed.png",
    "images/09-h3c-print-bed.png",
    "images/02-label-detail.png",
    "images/03-labels-front.png",
    "images/04-labels-print-bed.png",
    "images/05-parametric-clip.png",
    "images/06-holder-with-box.png",
    "images/07-open-holder.png",
]
SOURCES = [
    ".gitignore",
    "LICENSE",
    "tools/public_models.py",
    "tools/holder_plates.py",
    "tools/render_gallery.py",
    "AGENTS.md",
    "README.md",
    *GALLERY,
    "requirements.txt",
    "tools/geometry.py",
    "tools/holder_geometry.py",
    "tools/holder_previews.py",
    "tools/create_holders.py",
    "tools/check_holders.py",
    "tools/render_holder.py",
    "tools/create_labels.py",
    "tools/label_blank.py",
    "tools/check_label.py",
    "tools/export_labels.py",
    "tools/release.py",
]
HOLDERS = ["spool-holder-with-desiccant-box", "spool-holder-without-desiccant-box"]
LABELS = ["filament-labels", "sample-labels"]


def check_project(path, expected_count):
    with ZipFile(path) as z:
        assert z.testzip() is None
        doc = ET.fromstring(z.read("3D/3dmodel.model"))
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        assert (
            len(doc.findall(".//{*}item"))
            == len(cfg.findall("object"))
            == expected_count
        )
        assert len(cfg.findall("plate/model_instance")) == expected_count
        assert not any(n.endswith((".gcode", ".webp")) for n in z.namelist())
        ids = {obj.get("id"): obj for obj in cfg.findall("object")}
        names = []
        for item in doc.findall(".//{*}item"):
            obj = ids.pop(item.get("objectid"))
            names.append(obj.find("metadata[@key='name']").get("value"))
            source = doc.find(f".//{{*}}object[@id='{item.get('objectid')}']")
            total = 0
            parts = obj.findall("part")
            components = source.findall(".//{*}component")
            assert len(parts) == len(components) > 0
            for part, component in zip(parts, components):
                key = component.get("objectid")
                assert key == part.get("id")
                file = component.get(
                    "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path"
                )
                mesh = ET.fromstring(z.read(file.lstrip("/"))).find(
                    f".//{{*}}object[@id='{key}']"
                )
                count = len(mesh.findall(".//{*}triangle"))
                assert count > 0 and count == int(
                    part.find("mesh_stat").get("face_count")
                )
                total += count
            assert total == int(obj.find("metadata[@face_count]").get("face_count"))
        return names


def check_label_design(path):
    with ZipFile(path) as z:
        doc = json.loads(z.read("document.json"))
        assert not any(path.endswith(".mesh") for path in z.namelist())
    assert not any(f["type"].startswith("mesh_") for f in doc["features"])
    assert {"LabelWidth", "LabelHeight", "HookReach", "LatchWall", "GridGap"} <= {
        p["name"] for p in doc["params"]
    }
    assert sum(f["type"] == "revolve" for f in doc["features"]) == 2
    assert {
        "Left outward catch",
        "Right outward catch",
        "Finger root blends",
        "Inward end reinforcements",
        "End spring root blends",
    } <= {f["name"] for f in doc["features"]}
    return doc


def check_sheet(folder, name, n):
    doc = check_label_design(folder / (name + ".sc"))
    params = {p["name"]: p["text"] for p in doc["text_params"]}
    assert set(params) <= set(doc["favorites"])
    sketches = [
        f["sketch"]
        for f in doc["features"]
        if f["type"] == "sketch" and f["name"].startswith("Lettering ")
    ]
    assert len(sketches) == n
    printed = check_project(folder / (name + ".3mf"), n)
    for i, sketch in enumerate(sketches):
        row, col = divmod(i, 5 if n == 40 else 2)
        words = []
        for j, link in enumerate(sketch["links"], 1):
            key = f"Row{row+1}Column{col+1}Line{j}"
            source = link["source"]
            assert source["exprs"]["text"] == key
            value = params.pop(key)
            assert source["text"] == value
            words.append(value)
        assert " ".join(words).strip() == printed[i], (name, i, words, printed[i])
    assert not params


def model_files():
    folder = ROOT / "build"
    files = []
    rings = set()
    for stem, n in zip(HOLDERS, (3, 2)):
        path = folder / "holders" / (stem + ".3mf")
        with ZipFile(path.with_suffix(".sc")) as z:
            doc = json.loads(z.read("document.json"))
            assert not any(name.endswith(".mesh") for name in z.namelist())
            assert not any(f["type"].startswith("mesh_") for f in doc["features"])
            assert {
                "FrameLength",
                "FrameWidth",
                "SpoolDiameter",
                "GaugeDiameter",
                "ClipPreload",
                "HookReach",
            } <= set(doc["favorites"])
            assert ("BoxHeight" in doc["favorites"]) == (n == 3)
            assert ("PrintGap" in doc["favorites"]) == (n == 2)
        names = check_project(path, n)
        with ZipFile(path) as z:
            rings.add(z.read("3D/Objects/object_1.model"))
        assert names == ["snap-in-ring.stl"] + (
            ["desiccant-lid.stl"] if n == 3 else []
        ) + [stem.replace("spool-holder", "base") + ".stl"]
        files.extend("build/holders/" + stem + ext for ext in (".sc", ".3mf", ".png"))
    assert len(rings) == 1, "Holder projects must contain the same snap-in ring"
    for part in (
        "snap-in-ring",
        "holder-fit-test",
        "desiccant-lid",
        "base-with-desiccant-box",
        "base-without-desiccant-box",
    ):
        files.append("build/holders/" + part + ".stl")
    for stem, n in zip(LABELS, (40, 5)):
        check_sheet(folder / "labels", stem, n)
        files.extend("build/labels/" + stem + ext for ext in (".sc", ".3mf", ".png"))
    check_label_design(folder / "labels" / "label-blank.sc")
    files.extend(["build/labels/label-blank.sc", "build/labels/label-fit-test.stl"])
    return files


def portable_files():
    files = []
    for stem, n in zip(HOLDERS + LABELS, (3, 2, 40, 5)):
        path = ROOT / "models" / (stem + ".3mf")
        with ZipFile(path) as z:
            assert z.testzip() is None
            assert set(z.namelist()) == {
                "[Content_Types].xml",
                "_rels/.rels",
                "3D/3dmodel.model",
            }
            root = ET.fromstring(z.read("3D/3dmodel.model"))
            assert root.find("{*}metadata[@name='License']").text == "MIT"
            assert len(root.findall(".//{*}item")) == n
            assert len(root.findall(".//{*}mesh")) == n * (2 if stem in LABELS else 1)
        files.append("models/" + path.name)
    with ZipFile(ROOT / "models" / SINGLE) as source:
        for stem, centres in LAYOUTS.items():
            path = ROOT / "models" / (stem + ".3mf")
            with ZipFile(path) as z:
                assert z.testzip() is None
                assert sorted(z.namelist()) == sorted(source.namelist())
                doc = z.read(MODEL)
                assert doc == plate_xml(source.read(MODEL), stem), path
                items = ET.fromstring(doc).findall("./{*}build/{*}item")
                assert (
                    len(items)
                    == len({i.get("transform") for i in items})
                    == 2 * len(centres)
                )
            files.append("models/" + path.name)
    for stem in HOLDERS + LABELS + ["label-blank"]:
        path = ROOT / "models" / (stem + ".sc")
        with ZipFile(path) as z:
            assert not any(n.endswith(".mesh") for n in z.namelist())
            doc = json.loads(z.read("document.json"))
            assert not any(f["type"].startswith("mesh_") for f in doc["features"])
        if stem not in HOLDERS:
            check_label_design(path)
        files.append("models/" + path.name)
    for part in [
        "snap-in-ring",
        "holder-fit-test",
        "label-fit-test",
        "desiccant-lid",
        "base-with-desiccant-box",
        "base-without-desiccant-box",
    ]:
        files.append("models/" + part + ".stl")
    return files


def thingiverse_files(portable):
    """Stage an explicit upload list without any local slicer profiles."""
    folder = DIST / "thingiverse-upload"
    folder.mkdir(exist_ok=True)
    with ZipFile(folder / "SolidCraft-CAD.zip", "w", ZIP_DEFLATED) as cad:
        for name in portable:
            src = ROOT / name
            if src.suffix == ".sc":
                cad.write(src, src.name)
            elif src.suffix == ".stl":
                shutil.copyfile(src, folder / src.name)
            else:
                with ZipFile(src) as z, ZipFile(
                    folder / src.name, "w", ZIP_DEFLATED
                ) as out:
                    for part in z.namelist():
                        data = z.read(part)
                        if part == "3D/3dmodel.model":
                            assert (
                                data.count(b'<metadata name="License">MIT</metadata>')
                                == 1
                            )
                            data = data.replace(
                                b'<metadata name="License">MIT</metadata>',
                                b'<metadata name="License">CC BY 4.0</metadata>',
                            )
                        out.writestr(part, data)
        cad.writestr(
            "Attribution.txt",
            "Cereal Box Filament Storage by Patrick Stein (jollyjinx)\nThingiverse edition: Creative Commons Attribution 4.0 International\nhttps://creativecommons.org/licenses/by/4.0/\nhttps://github.com/jollyjinx/cereal-box-filament-storage\n",
        )
    for image in GALLERY[1:]:
        shutil.copyfile(ROOT / image, folder / Path(image).name)
    expected = {
        Path(name).name for name in portable + GALLERY[1:] if not name.endswith(".sc")
    } | {"SolidCraft-CAD.zip"}
    assert {p.name for p in folder.iterdir() if not p.name.startswith(".")} == expected


def package(name, paths):
    dest = DIST / (name + ".zip")
    tmp = dest.with_suffix(".tmp")
    with ZipFile(tmp, "w", ZIP_DEFLATED) as out:
        for path in paths:
            src = ROOT / path
            assert not src.is_symlink() and src.resolve().is_relative_to(ROOT)
            out.write(src, "cereal-box-filament-storage/" + path)
    with ZipFile(tmp) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(paths))
    tmp.replace(dest)
    print(sha256(dest.read_bytes()).hexdigest(), dest.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local-models",
        action="store_true",
        help="Also package local models after checking the four projects",
    )
    args = parser.parse_args()
    DIST.mkdir(exist_ok=True)
    portable = portable_files()
    thingiverse_files(portable)
    package("cereal-box-filament-storage-source", SOURCES)
    package(
        "cereal-box-filament-storage-models",
        ["LICENSE", "README.md", *GALLERY, *portable],
    )
    package("cereal-box-filament-storage-thingiverse", GALLERY)
    if args.local_models:
        package("cereal-box-filament-storage-local", SOURCES + model_files())
