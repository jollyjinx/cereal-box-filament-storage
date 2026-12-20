"""Build both multi-set plates from the portable single open holder."""

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

SINGLE = "spool-holder-without-desiccant-box.3mf"
MODEL = "3D/3dmodel.model"
# Frame centres in mm and whether to turn the whole set 90 degrees CCW.
LAYOUTS = {
    "open-holder-3x-x2d": [(x, 128, False) for x in (48, 128, 208)],
    "open-holder-5x-h3c": [(x, 119, False) for x in (45, 125, 205, 285)]
    + [(165, 266, True)],
}


def plate_xml(source, stem):
    root = ET.fromstring(source)
    ET.register_namespace("", root.tag[1:].split("}")[0])
    root.find("{*}metadata[@name='Title']").text = stem
    parts = {obj.get("name"): obj.get("id") for obj in root.findall(".//{*}object")}
    build = root.find("{*}build")
    items = list(build)
    assert len(items) == 2
    assert {i.get("objectid") for i in items} == {
        parts["base-without-desiccant-box"],
        parts["snap-in-ring"],
    }
    frame = next(
        i for i in items if i.get("objectid") == parts["base-without-desiccant-box"]
    )
    cx, cy = map(float, frame.get("transform").split()[9:11])
    # Share the two meshes. Rotate each instance about the frame, including
    # the translation row of the ring's 3MF transform.
    for item in items:
        build.remove(item)
        for x, y, turn in LAYOUTS[stem]:
            pose = list(map(float, item.get("transform").split()))
            pose[9] -= cx
            pose[10] -= cy
            if turn:
                for j in (0, 3, 6, 9):
                    pose[j], pose[j + 1] = -pose[j + 1], pose[j]
            pose[9] += x
            pose[10] += y
            instance = ET.Element(item.tag, item.attrib.copy())
            instance.set("transform", " ".join(f"{v:.12g}" if v else "0" for v in pose))
            build.append(instance)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def write_plates(folder):
    with ZipFile(folder / SINGLE) as source:
        for stem in LAYOUTS:
            xml = plate_xml(source.read(MODEL), stem)
            with ZipFile(folder / (stem + ".3mf"), "w", ZIP_DEFLATED) as out:
                for name in ("[Content_Types].xml", "_rels/.rels"):
                    out.writestr(name, source.read(name))
                out.writestr(MODEL, xml)


if __name__ == "__main__":
    write_plates(Path(__file__).resolve().parents[1] / "models")
