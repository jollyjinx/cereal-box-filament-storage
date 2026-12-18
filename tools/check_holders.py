"""Dimensional and insertion checks on actual exported SolidCraft solids."""

from itertools import combinations
import numpy as np
import manifold3d as md
from geometry import solid


def clear(a, b):
    overlap = a ^ b
    assert overlap.volume() < 1e-5, (overlap.volume(), overlap.bounding_box())


def check_ring(r, p):
    y, z = p["DisplayY"], p["GaugeZ"]
    axis = np.array([-0.5, np.sqrt(3) / 2])
    cross = np.array([axis[1], -axis[0]])
    for depth in (0.01, p["RingThickness"] / 2, p["RingThickness"] - 0.01):

        def probe(offset, direction, expected):
            a = np.array([offset[0], y + depth, z + offset[1]])
            b = a + np.array([direction[0], 0, direction[1]]) * 35
            hit = r.ray_cast(a, b)[0].distance * 35
            assert abs(hit - expected) < 0.01, (hit, expected)

        for side in (-1, 1):
            for d in ([side, 0], [0, side]):
                probe((0, 0), d, p["BoreDiameter"] / 2)
            for shift in (-0.45, 0, 0.45):
                probe(
                    cross * shift * p["GrooveWidth"], side * axis, p["GrooveSpan"] / 2
                )
            for edge in (-1, 1):
                probe(
                    side * axis * (p["GrooveSpan"] + p["BoreDiameter"]) / 4,
                    edge * cross,
                    p["GrooveWidth"] / 2,
                )
    gauge = (
        md.Manifold.cylinder(17, p["GaugeDiameter"] / 2, quality=360)
        .rotate((-90, 0, 0))
        .translate((0, y, z))
    )
    clear(gauge, r)
    assert gauge.min_gap(r, 2) > p["GaugeClearance"] - 0.01
    return gauge


def flex_test(base, part, zone, warp, travel, lock_at):
    # Plate and moving part are in assembly coordinates. Split out only the
    # elastic material. At rest there must be a positive mechanical undercut.
    tips = base ^ zone
    fixed = base - zone
    flexed = tips.warp(warp)
    clear(base, part)
    overlap = (tips ^ part.translate((0, 0, lock_at))).volume()
    assert overlap > 0.1, "no retaining undercut"
    clear(flexed, fixed)
    for dz in np.linspace(0, travel, round(travel / 0.05) + 1):
        moved = part.translate((0, 0, dz))
        clear(fixed, moved)
        clear(flexed, moved)
    print(f"Checked {travel:g} mm travel, rigid undercut {overlap:.3f} mm³")


def symmetric(box):
    return box + box.mirror((1, 0, 0))


def snap_check(b, r, p):
    root = p["SpringTip"] + p["SpringLength"]
    tooth = p["SpringTip"] + 0.15 + p["HookLength"]
    edge = p["SpringEdge"] - p["SpringWidth"]
    reach = p["HookReach"] - p["HeelGap"] + 0.05
    assert 0 < reach * (root - p["SpringTip"]) / (root - tooth) < p["SpringGap"]
    assert p["FootDepth"] < p["FloorThickness"]
    zone = symmetric(
        md.Manifold.cube(
            (
                p["SpringWidth"] + p["HookReach"] + 0.3,
                p["SpringLength"] - 1,
                p["FloorThickness"] + 0.2,
            )
        ).translate((edge - 0.1, p["SpringTip"] - 0.1, -0.1))
    )

    def bend(q):
        x, y, z = q
        return x - np.sign(x) * reach * (root - y) / (root - tooth), y, z

    flex_test(b, r, zone, bend, p["FootDepth"] + 0.05, 1)


def lid_check(b, lid, p):
    mid = p["BoxY"]
    rim = p["BoxTop"]
    x = p["BoxWidth"] / 2 - p["BoxWall"] - p["LidGap"]
    # The lid moves up relative to the box. In the lid's frame the box
    # moves down, so reflect both around the XY plane for flex_test.
    arm = symmetric(
        md.Manifold.cube(
            (p["LidArm"] + p["LidCatch"] + 0.2, 6.2, p["LidReach"] + 0.1)
        ).translate((x - p["LidArm"] - 0.1, mid - 3.1, -rim))
    )
    travel = p["LidReach"]

    def bend(q):
        x, y, z = q
        return (
            x
            - np.sign(x)
            * (p["LidCatch"] - p["LidGap"] + 0.08)
            * (z + rim)
            / (travel - 1.5),
            y,
            z,
        )

    flex_test(lid.mirror((0, 0, 1)), b.mirror((0, 0, 1)), arm, bend, travel, 1)
    holes = lid.slice(rim + p["LidThickness"] / 2).to_polygons()
    assert len(holes) == 40
    for loop in sorted(holes, key=lambda a: np.ptp(a[:, 0]))[:39]:
        assert np.allclose(
            np.ptp(loop, axis=0), [p["VentWidth"], p["VentLength"]], atol=0.005
        )


def verify_assembly(parts, p):
    for mesh in parts.values():
        assert mesh.is_volume and mesh.area_faces.min() > 1e-9
        assert len(solid(mesh).decompose()) == 1
    bodies = {i: solid(m) for i, m in parts.items()}
    for a, b in combinations(bodies.values(), 2):
        clear(a, b)
    base, ring = bodies[5], bodies[1]
    assert np.allclose(
        parts[5].extents[:2], [p["FrameWidth"], p["FrameLength"]], atol=0.01
    )
    assert np.allclose(
        parts[1].extents[:2], [p["RingDiameter"], p["FootLength"]], atol=0.01
    )
    gauge = check_ring(ring, p)
    snap_check(base, ring, p)
    if 3 in parts:
        lid_check(base, bodies[3], p)
    else:
        rear = [h.position[1] for h in base.ray_cast((0, 70, 1), (0, 110, 1))]
        assert len(rear) == 2 and abs(rear[1] - rear[0] - p["RearBrace"]) < 0.01

    # A roll with two 4 mm flanges on the seats. Account for tessellation
    # at the tangent by lifting the clearance gauge by 0.02 mm.
    radius = p["SpoolDiameter"] / 2
    z = p["FloorThickness"] + p["SeatRise"]
    axis = p["SpoolAxis"]
    for s in (-1, 1):
        x = s * (p["GuideSpan"] / 2 + p["GuideWidth"] + 1)
        contact = base.ray_cast((x, axis, 40), (x, axis, -1))[0].position[2]
        assert abs(contact - z) < 0.01
        assert not base.ray_cast(
            (s * 24, p["RailRear"] - 9, z + 3), (s * 36, p["RailRear"] - 9, z + 3)
        )

    def roller(start, width, r):
        return (
            md.Manifold.cylinder(width, r, quality=360)
            .rotate((0, 90, 0))
            .translate((start, axis, z + radius + 0.02))
        )

    for width in (66, 68):
        roll = symmetric(roller(width / 2 - 4, 4, radius)) + roller(
            -width / 2 + 4, width - 8, radius - 10
        )
        for obstacle in [*bodies.values(), gauge]:
            clear(roll, obstacle)
    print("Bore, grooves, 17 mm gauge depth, arc contact and spool clearance passed")
