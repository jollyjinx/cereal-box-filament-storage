"""Generate portable model files directly from saved SolidCraft designs."""

from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
import shutil

from check_label import fit_test
from create_holders import assemble, write_stl, fit_sample, plate_poses
from create_labels import Sheet
from export_labels import export_geometry, inscriptions, parts
from geometry import BUILD, ROOT, replace_mesh, solid
from holder_plates import write_plates
from release import HOLDERS, LABELS, check_label_design

TYPES = b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
RELS = b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rel0" Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'


def write_plate(path, groups):
    model = ET.Element(
        "model",
        unit="millimeter",
        xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
        **{"xml:lang": "en-US"},
    )
    for key, value in [
        ("Title", path.stem),
        ("Designer", "Patrick Stein"),
        ("Copyright", "Copyright (c) 2026 Patrick Stein"),
        ("License", "MIT"),
    ]:
        ET.SubElement(model, "metadata", name=key).text = value
    resources = ET.SubElement(model, "resources")
    build = ET.SubElement(model, "build")
    colors = ET.SubElement(resources, "basematerials", id="1")
    for name, color in (("Body", "#FFFFFF"), ("Lettering", "#161616")):
        ET.SubElement(colors, "base", name=name, displaycolor=color)
    number = 2
    for name, volumes, transform in groups:
        ids = []
        for index, (m, offset) in enumerate(volumes):
            assert m.is_volume
            tag = ET.SubElement(
                resources,
                "object",
                id=str(number),
                type="model",
                name=name + (" lettering" if index else ""),
                pid="1",
                pindex=str(index),
            )
            tag.append(ET.fromstring(replace_mesh(b"<mesh></mesh>", m)))
            ids.append((str(number), offset))
            number += 1
        if len(ids) > 1:
            obj = ET.SubElement(
                resources, "object", id=str(number), type="model", name=name
            )
            components = ET.SubElement(obj, "components")
            for pid, z in ids:
                ET.SubElement(
                    components,
                    "component",
                    objectid=pid,
                    transform=f"1 0 0 0 1 0 0 0 1 0 0 {z}",
                )
            number += 1
        ET.SubElement(build, "item", objectid=str(number - 1), transform=transform)
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr(
            "3D/3dmodel.model",
            ET.tostring(model, encoding="utf-8", xml_declaration=True),
        )


def labels(tmp, sc, sample):
    sheet = Sheet(sample)
    raw, values, p, blank = export_geometry(tmp, sc)
    centres = sheet.centres(p)
    depth = p["OverallDepth"]
    blank.vertices = blank.vertices * [-1, 1, -1] + [0, 0, depth / 2]
    base = solid(blank)
    x0, y0 = (128, 128) if sample else (132, 115)
    for (x, y), (name, profile) in zip(
        centres, inscriptions(raw, values, sheet.keys, centres, depth), strict=True
    ):
        a, b = parts(base, profile)
        yield name, [(a, depth / 2), (b, 0.2)], f"1 0 0 0 1 0 0 0 1 {x0+x} {y0+y} 0"


def main():
    with TemporaryDirectory(dir=ROOT) as folder:
        tmp = Path(folder)
        for stem in ["label-blank", *LABELS, *HOLDERS]:
            group = "holders" if stem in HOLDERS else "labels"
            sc = tmp / (stem + ".sc")
            shutil.copyfile(BUILD / group / sc.name, sc)
            if group == "labels":
                check_label_design(sc)
            print(stem, flush=True)
            if stem == "label-blank":
                fit_test(sc, tmp / "label-fit-test.stl")
            elif stem in LABELS:
                write_plate(sc.with_suffix(".3mf"), labels(tmp, sc, stem == LABELS[1]))
            else:
                chamber = stem == HOLDERS[0]
                meshes, p = assemble(chamber, sc, tmp / "raw.3mf", True)
                poses = plate_poses(chamber, p)
                names = {
                    1: "snap-in-ring",
                    3: "desiccant-lid",
                    5: stem.replace("spool-holder", "base"),
                }
                for i, m in meshes.items():
                    write_stl(m, tmp / (names[i] + ".stl"))
                if not chamber:
                    fit_sample(meshes, p, tmp)
                write_plate(
                    sc.with_suffix(".3mf"),
                    [(names[i], [(m, 0)], poses[i]) for i, m in meshes.items()],
                )
        write_plates(tmp)
        dest = ROOT / "models"
        dest.mkdir(exist_ok=True)
        for path in tmp.iterdir():
            if path.name not in {"raw.3mf", "export.3mf", "blank.stl"}:
                path.replace(dest / path.name)


if __name__ == "__main__":
    main()
