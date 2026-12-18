"""Check the label clip in a nominal opening and export a face-down fit test."""

import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import trimesh as tm

from geometry import BUILD, solid
from create_labels import CLI
from label_blank import command


def check_clip(body, p):
    """Check individual stems, tip travel and capture in the assumed latch.

    The centre has two straight boundaries with extra clearance for the arch.
    Each end has a circular boundary. Deflection is prescribed, not a force
    prediction. Moving the crests inward until they pass the slot is the
    limiting case of straight insertion through a constant thickness wall.
    """
    assert body.is_volume and len(body.split()) == 1
    assert np.allclose(
        body.extents, [p["LabelWidth"], p["LabelHeight"], p["OverallDepth"]], atol=0.01
    )
    assert abs(body.bounds[0, 2]) < 0.001
    shape = solid(body)
    tip = p["TipDepth"]
    ramp = p["HookReach"]
    land = p["HookLand"]
    assert tip > ramp + land and p["ClipDepth"] - tip > p["LatchWall"]
    assert p["FingerOffset"] > p["FingerWidth"] / 2
    assert p["GuideHeight"] < 2 * (p["EndRadius"] - p["GuideGap"])

    def sections(z):
        parts = shape.slice(z).decompose()
        assert len(parts) == 6
        return sorted(parts, key=lambda a: tuple(np.round(a.bounds()[:2], 3)))

    stems = sections(tip + 0.1)
    crests = sections(tip - ramp - land / 2)
    roots = sections(p["ClipDepth"] - 0.02)
    leads = sections(0.02)
    # Probe the straight part of the reinforcement between the two fillets.
    feet = sections(p["ClipDepth"] - 0.3)
    shoulders = sections(tip)
    assert p["EndFootWidth"] > p["EndStemWidth"] > p["GuideWidth"]
    gaps = []
    for i, (stem, crest, root, lead) in enumerate(
        zip(stems, crests, roots, leads, strict=True)
    ):
        assert root.area() > stem.area() and len(crest.to_polygons()) == 1
        x, y, u, v = stem.bounds()
        if i in (0, 5):
            sign = -1 if i == 0 else 1
            centre = [sign * (p["SlotWidth"] / 2 - p["EndRadius"]), p["EndOffset"]]

            def gap(section, movement=0):
                points = section.to_polygons()[0] - centre - [sign * movement, 0]
                # Inside the arc centre the opening continues towards
                # the central fingers, with parallel walls at minimum.
                points[:, 0] = np.maximum(0, sign * points[:, 0])
                return p["EndRadius"] - np.linalg.norm(points, axis=1).max()

            def span(section):
                a, _, b, _ = section.bounds()
                return b - a

            expected_foot = (
                p["EndFootWidth"] + (p["EndStemWidth"] + 0.3 - p["EndFootWidth"]) / 3
            )
            assert abs(span(feet[i]) - expected_foot) < 0.01
            assert abs(span(shoulders[i]) - p["EndStemWidth"]) < 0.01
            assert root.area() > feet[i].area() > stem.area()
            assert gap(root) > 0 and gap(feet[i]) > 0
            assert abs(v - y - p["GuideHeight"]) < 0.01
            assert abs(gap(stem) - p["GuideGap"]) < 0.01
            assert (
                abs(max(abs(x), abs(u)) - (p["SlotWidth"] / 2 - p["GuideGap"])) < 0.01
            )
        else:
            assert np.allclose(
                [u - x, v - y], [p["FingerWidth"], p["FingerThickness"]], atol=0.01
            )
            above = y > p["SlotOffset"]

            def gap(section, movement=0):
                edge = section.bounds()[3 if above else 1]
                return p["SlotHeight"] / 2 - abs(edge - p["SlotOffset"]) + movement

            expected = p["FingerGap"] + (p["ArchRelief"] if above else 0)
            assert abs(gap(stem) - expected) < 0.01
        assert gap(lead) > 0 and gap(crest) < 0
        assert abs(gap(stem) - gap(crest) - ramp) < 0.01
        # The curved end catches need more travel at their corners.
        travel = next(d for d in np.arange(0, 0.61, 0.01) if gap(crest, d) > 0.01)
        assert travel < 0.6
        if i in (0, 5):
            inner = min(abs(x) for x in root.bounds()[::2])
            assert inner - travel > p["FingerOffset"] + p["FingerWidth"] / 2
        gaps.append((round(float(-gap(crest)), 2), round(float(travel), 2)))
    print("Crest engagement and inward travel (mm)", gaps)


def fit_test(design, target):
    with TemporaryDirectory() as folder:
        raw = Path(folder) / "blank.stl"
        run = subprocess.run(
            [
                CLI,
                "run",
                "-",
                "--in",
                design,
                "--out",
                raw,
                "--flat-faces",
                "compact",
                "--curved-faces",
                "chord",
                "--chord",
                "0.005",
                "--results",
            ],
            input=json.dumps([command("parameters.list", filter="user")]),
            text=True,
            capture_output=True,
        )
        if run.returncode:
            raise RuntimeError(run.stderr[-1000:] + run.stdout[-500:])
        p = {k["name"]: k["value"] for k in json.loads(run.stdout)[0]["parameters"]}
        body = tm.load_mesh(raw)
        check_clip(body, p)
        body.vertices = body.vertices * [-1, 1, -1] + [0, 0, body.bounds[1, 2]]
        body.export(raw)
        mesh = tm.load_mesh(raw)
        assert mesh.is_volume and len(mesh.split()) == 1 and mesh.bounds[0, 2] == 0
        target.write_bytes(raw.read_bytes())
        print(target, mesh.extents)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=BUILD / "labels")
    folder = parser.parse_args().folder.resolve()
    fit_test(folder / "label-blank.sc", folder / "label-fit-test.stl")
