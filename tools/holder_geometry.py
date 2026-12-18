"""Parametric SolidCraft features in assembly coordinates (front is negative Y)."""

BASE, RING, LID = "Cradle", "Snap ring", "Vented lid"

# Values are in millimetres. Keys with expressions are dependent dimensions.
FRAME = {
    "FrameLength": (196.8, "Distance between the two rounded ends"),
    "FrameWidth": (67, "Width across both rails"),
    "FloorThickness": (3, "Frame and spring thickness"),
    "EndRadius": (3, "Blend at changes in the perimeter"),
    "WaistWidth": (53.6, "Narrow section behind the display"),
    "WindowWidth": (46, "Main opening between the rails"),
    "RearBrace": (6, "Depth of the rear crossbar"),
    "SpoolDiameter": (200, "Nominal flange diameter"),
    "RadiusClearance": (1.5, "Extra curvature radius at the rolling surface"),
    "SeatRadius": ("SpoolDiameter/2 + RadiusClearance", "Cradle arc radius"),
    "SpoolAxis": (-1, "Spool centre along the frame"),
    "SeatRise": (0.35, "Minimum seat height above the floor"),
    "GuideSpan": (51, "Distance between the inner guide faces"),
    "GuideWidth": (2.8, "Width of the raised inner lip"),
    "GuideRise": (3, "Height of the guide above the seat"),
    "RailFront": (-42, "Start of the spool rails"),
    "RailRear": (61.5, "End of the spool rails"),
    "RailRound": (1.15, "Top edge blend at both ends"),
    "PortWidth": (13, "Width of each lightening port"),
    "PortPost": (5, "Rear rail web"),
    "PortFloor": (1, "Web above the floor"),
}
JOINT = {
    "DisplayInset": (6, "Front edge to the flat face of the ring"),
    "DisplayY": ("-FrameLength/2 + DisplayInset", "Display face position"),
    "FootLength": (13, "Length of each socket along the frame"),
    "FootDepth": (2.75, "Insertion below the seat"),
    "FootOutside": (22.6, "Half span across the outside faces"),
    "SocketGap": (0.15, "Side clearance at the fixed socket wall"),
    "EndGap": (0.2, "Clearance at either end of a foot"),
    "SpringEdge": (19.4, "Inside edge of the foot socket"),
    "SpringWidth": (1.8, "Width of each flexure"),
    "SpringGap": (1.2, "Deflection relief behind each spring"),
    "SpringLength": (15.4, "Root to free end"),
    "SpringTip": ("DisplayY + 0.6 mm", "Free end of each spring"),
    "HookReach": (0.75, "Detent projection and 45 degree ramp depth"),
    "HookFlat": (0.25, "Height of the tooth land"),
    "HookLength": (2.6, "Tooth length along the spring"),
    "HeelGap": (0.15, "Clearance at the foot heel"),
    "NeckGap": (0.13, "Clearance at the tooth crest"),
}
GAUGE = {
    "GaugeDiameter": (41, "Hygrometer barrel diameter"),
    "GaugeClearance": (0.2, "Radial clearance around the barrel"),
    "BoreDiameter": ("GaugeDiameter + 2 * GaugeClearance", "Through bore"),
    "ClipWidth": (6, "Width of a gauge clip"),
    "ClipClearance": (0.25, "Clearance each side of a clip"),
    "ClipProjection": (1.6, "Projection beyond the barrel"),
    "ClipPreload": (0.35, "Nominal compression per clip"),
    "GrooveSpan": (
        "GaugeDiameter + 2 * (ClipProjection - ClipPreload)",
        "Across groove bottoms",
    ),
    "GrooveWidth": ("ClipWidth + 2 * ClipClearance", "Width of both grooves"),
    "RingDiameter": (48.8, "Outside diameter of the ring"),
    "RingThickness": (3, "Thickness along the gauge axis"),
    "RingLift": (0.25, "Distance from the ring bottom to the deck"),
    "GaugeZ": ("FloorThickness + RingDiameter/2 + RingLift", "Display centre height"),
    "RibHeight": (17, "Gusset height at the display face"),
}
BIN = {
    "BoxWidth": (54, "Outside width of the bead compartment"),
    "BoxDepth": (28, "Outside depth of the bead compartment"),
    "BoxFront": (64, "Front wall position along the cradle"),
    "BoxHeight": (20, "Height from the deck to the underside of the lid"),
    "BoxWall": (1.6, "Wall thickness"),
    "BoxCorner": (4, "Outer corner radius"),
    "BoxY": ("BoxFront + BoxDepth/2", "Centre of the compartment"),
    "BoxTop": ("FloorThickness + BoxHeight", "Lid seat height"),
    "LidThickness": (1.6, "Vent plate thickness"),
    "LidGap": (0.2, "Lateral clearance of the lid guides"),
    "LidCatch": (0.5, "Retention ridge projection"),
    "LidArm": (1.2, "Lid finger thickness"),
    "LidReach": (6, "Depth of each catch below the rim"),
    "VentWidth": (1.4, "Maximum slot width for bead retention"),
    "VentLength": (5, "Length of each of the 39 slots"),
}


def cmd(action, **params):
    return {"command": action, "params": params}


def polygon(points):
    return cmd("sketch.line", points=points, closed=True)


def mirrored(half):
    return half + [[f"-({x})", y] for x, y in reversed(half)]


def operation(target, mode):
    return dict(
        operation=mode,
        **({"body_name": target} if mode == "new" else {"targets": [target]}),
    )


def section(name, plane, offset, curves, distance, target=BASE, mode="cut"):
    yield cmd("sketch.create", plane=plane, offset=offset, name=name + " profile")
    yield from curves
    yield cmd("sketch.solve")
    yield cmd("sketch.finish")
    yield cmd("solid.extrude", name=name, distance=distance, **operation(target, mode))


def block(name, center, size, target=BASE, mode="join"):
    return cmd(
        "solid.box",
        center=center,
        length=size[0],
        width=size[1],
        height=size[2],
        name=name,
        **operation(target, mode),
    )


def fillet(name, points, radius, body=BASE):
    return cmd("solid.fillet", body=body, edges=points, radius=radius, name=name)


def frame(box):
    # A tapered nose leaves room for the narrow grip recess of the container.
    half = [
        ["9 mm", "-FrameLength/2"],
        ["22 mm", "-FrameLength/2 + 3 mm"],
        ["30 mm", "-FrameLength/2 + 7 mm"],
        ["31 mm", "DisplayY + 4 mm"],
        ["WaistWidth/2", "DisplayY + 22 mm"],
        ["FrameWidth/2", "RailFront - 1 mm"],
        ["FrameWidth/2", "FrameLength/2 - 18 mm"],
        ["30 mm", "FrameLength/2 - 9 mm"],
        ["23 mm", "FrameLength/2 - 4 mm"],
        ["9 mm", "FrameLength/2"],
    ]
    yield from section(
        "Tapered frame",
        "XY",
        0,
        [polygon(mirrored(half))],
        "FloorThickness",
        BASE,
        "new",
    )
    corners = [
        (9, -98.4),
        (22, -95.4),
        (30, -91.4),
        (31, -88.4),
        (26.8, -70.4),
        (33.5, -43),
        (33.5, 80.4),
        (30, 89.4),
        (23, 94.4),
        (9, 98.4),
    ]
    yield fillet(
        "Perimeter blends",
        [[s * x, y, 1.5] for x, y in corners for s in (-1, 1)],
        "EndRadius",
    )
    half = [
        ["WindowWidth/2 - 6 mm", "DisplayY + 21 mm"],
        ["WindowWidth/2", "DisplayY + 27 mm"],
    ]
    if box:
        half += [
            ["WindowWidth/2", "BoxFront - 10 mm"],
            ["WindowWidth/2 - 6 mm", "BoxFront - 4 mm"],
        ]
    else:
        half += [
            ["WindowWidth/2", "15 mm"],
            ["RingDiameter/2 + PrintGap", "35 mm"],
            ["RingDiameter/2 + PrintGap", "FrameLength/2 - 14 mm"],
            ["21 mm", "FrameLength/2 - RearBrace - 4 mm"],
            ["9 mm", "FrameLength/2 - RearBrace"],
        ]
    yield from section(
        "Floor opening", "XY", 0, [polygon(mirrored(half))], "FloorThickness + 1 mm"
    )
    yield fillet(
        "Opening blends",
        [
            [s * x, y, 1.5]
            for s in (-1, 1)
            for x, y in (
                [(17, -71.4), (23, -65.4)]
                + (
                    [(23, 54), (17, 60)]
                    if box
                    else [(24.6, 84.4), (21, 88.4), (9, 92.4)]
                )
            )
        ],
        "EndRadius",
    )


def sockets():
    # A continuous U cut leaves a spring attached at the rear. Positive sketch
    # Y in the XZ plane is downward, so increasing depth cuts into the deck.
    start = "DisplayY - EndGap"
    end = "DisplayY + FootLength + EndGap"
    root = "SpringTip + SpringLength"
    relief = "SpringEdge - SpringWidth - SpringGap"
    half = [
        (relief, start),
        ("FootOutside + SocketGap", start),
        ("FootOutside + SocketGap", end),
        ("SpringEdge + SpringGap", end),
        ("SpringEdge + SpringGap", root),
        ("SpringEdge", root),
        ("SpringEdge", "SpringTip"),
        ("SpringEdge - SpringWidth", "SpringTip"),
        ("SpringEdge - SpringWidth", root),
        (relief, root),
    ]
    yield from section(
        "Flexure slots",
        "XY",
        0,
        [
            polygon([[s + x if not s else f"-({x})", y] for x, y in half])
            for s in ("", "-")
        ],
        "FloorThickness + 1 mm",
    )
    yield fillet(
        "Spring root relief",
        [[s * x, -76.4, 1.5] for x in (16.4, 17.6, 19.4, 20.6) for s in (-1, 1)],
        "0.55 mm",
    )
    pts = [
        ("SpringEdge", "0 mm"),
        ("SpringEdge + HookReach", "HookReach"),
        ("SpringEdge + HookReach", "HookReach + HookFlat"),
        ("SpringEdge", "2*HookReach + HookFlat"),
    ]
    yield from section(
        "Spring detents",
        "XZ",
        "SpringTip + 0.15 mm",
        [
            polygon([[f"{s}({x})", f"-FloorThickness + {z}"] for x, z in pts])
            for s in ("", "-")
        ],
        "HookLength",
        BASE,
        "join",
    )


def rails():
    for side, s in (("Left", "-"), ("Right", "")):
        yield block(
            side + " rail stock",
            [
                f"{s}(FrameWidth + GuideSpan)/4",
                "(RailFront+RailRear)/2",
                "FloorThickness + 16 mm",
            ],
            ["(FrameWidth-GuideSpan)/2", "RailRear-RailFront", "32 mm"],
        )
    for name, x, axis, rise in [
        ("Guide arcs", "-FrameWidth/2 - 1 mm", "X", "GuideRise"),
        ("Left spool seat", "-GuideSpan/2 - GuideWidth", [-1, 0, 0], "0 mm"),
        ("Right spool seat", "GuideSpan/2 + GuideWidth", "X", "0 mm"),
    ]:
        yield cmd(
            "solid.cylinder",
            base=[x, "SpoolAxis", f"FloorThickness + SeatRise + SeatRadius + {rise}"],
            axis=axis,
            radius="SeatRadius",
            height="FrameWidth + 2 mm",
            name=name,
            **operation(BASE, "cut"),
        )
    for name, x, z1, z2 in [("Guide", 26.9, 15, 27.9), ("Seat", 31, 12, 24.9)]:
        yield fillet(
            name + " end rounds",
            [[s * x, y, z] for s in (-1, 1) for y, z in [(-42, z1), (61.5, z2)]],
            "RailRound",
        )
    right = "RailRear-PortPost"
    left = right + "-PortWidth"
    low = "FloorThickness + PortFloor"
    # Asymmetric 45 degree roof maximises the remaining web on the low side.
    profile = [
        [left, low],
        [right, low],
        [right, low + " + PortWidth - 4 mm"],
        [right + " - 2 mm", low + " + PortWidth - 2 mm"],
    ]
    yield from section(
        "Rail windows",
        "YZ",
        "-FrameWidth/2 - 1 mm",
        [polygon(profile)],
        "FrameWidth + 2 mm",
    )
    yield fillet(
        "Window corners",
        [
            [s * 31, y, z]
            for s in (-1, 1)
            for y, z in [(43.5, 4), (56.5, 4), (56.5, 13), (54.5, 15)]
        ],
        "0.85 mm",
    )


def design(box):
    settings = {**FRAME, **JOINT, **GAUGE}
    if box:
        settings.update(BIN)
    else:
        settings["PrintGap"] = (0.2, "Lateral clearance around the nested ring")
    for key, (value, comment) in settings.items():
        yield cmd(
            "parameters.add",
            name=key,
            unit="mm",
            expression=str(value),
            comment=comment,
            favorite=key
            in {
                "SpoolDiameter",
                "FrameWidth",
                "FrameLength",
                "GaugeDiameter",
                "ClipPreload",
                "HookReach",
                "BoxHeight",
                "LidGap",
                "VentWidth",
                "PrintGap",
            },
        )
    yield from frame(box)
    yield from sockets()
    yield from rails()
    yield from ring()
    if box:
        yield from chamber()
    for name, colour in [(BASE, "#227977"), (RING, "#F47B34")] + (
        [(LID, "#55BBAC")] if box else []
    ):
        yield cmd(
            "appearance.assign", bodies=[name], name=name + " finish", color=colour
        )


def ring():
    yield cmd(
        "solid.cylinder",
        base=[0, "DisplayY", "GaugeZ"],
        axis="Y",
        diameter="RingDiameter",
        height="RingThickness",
        name="Instrument bezel",
        **operation(RING, "new"),
    )
    # The display looks toward -Y, its upper left clip is 30 degrees from vertical.
    yield cmd(
        "solid.cylinder",
        base=[0, "DisplayY - 1 mm", "GaugeZ"],
        axis="Y",
        diameter="BoreDiameter",
        height="RingThickness + 2 mm",
        name="Gauge bore",
        **operation(RING, "cut"),
    )
    corners = []
    for u, v in [(1, 1), (1, -1), (-1, -1), (-1, 1)]:
        corners.append(
            [
                f"({u}*cos(60 deg)*GrooveSpan - ({v})*sin(60 deg)*GrooveWidth)/2",
                f"-GaugeZ + ({u}*sin(60 deg)*GrooveSpan + ({v})*cos(60 deg)*GrooveWidth)/2",
            ]
        )
    yield from section(
        "Clip recesses at 11 and 5",
        "XZ",
        "DisplayY - 1 mm",
        [polygon(corners)],
        "RingThickness + 2 mm",
        RING,
    )
    rib = [
        ["DisplayY", "FloorThickness"],
        ["DisplayY + FootLength", "FloorThickness"],
        ["DisplayY + FootLength", "FloorThickness + 2 mm"],
        ["DisplayY + RingThickness", "FloorThickness + RibHeight"],
        ["DisplayY", "FloorThickness + RibHeight"],
    ]
    for side, x in [("Left", "-FootOutside"), ("Right", "SpringEdge + HeelGap")]:
        yield from section(
            side + " buttress",
            "YZ",
            x,
            [polygon(rib)],
            "FootOutside - SpringEdge - HeelGap",
            RING,
            "join",
        )
    neck = "SpringEdge + HookReach + NeckGap"
    heel = "SpringEdge + HeelGap"
    path = [
        (neck, "0 mm"),
        (neck, "HookReach + 0.2 mm"),
        (heel, "2*HookReach + 0.2 mm + NeckGap - HeelGap"),
        (heel, "FootDepth - HookReach"),
        ("SpringEdge + HeelGap + HookReach", "FootDepth"),
        ("FootOutside - 0.35 mm", "FootDepth"),
        ("FootOutside", "FootDepth - 0.35 mm"),
        ("FootOutside", "0 mm"),
    ]
    yield from section(
        "Twin snap feet",
        "XZ",
        "DisplayY",
        [
            polygon([[f"{s}({x})", f"-FloorThickness + ({d})"] for x, d in path])
            for s in ("", "-")
        ],
        "FootLength",
        RING,
        "join",
    )


def chamber():
    def rectangle(inset):
        a, b = f"BoxWidth/2 - ({inset})", f"BoxDepth/2 - ({inset})"
        return cmd(
            "sketch.rectangle.rounded",
            p0=[f"-({a})", f"BoxY - ({b})"],
            p1=[a, f"BoxY + ({b})"],
            radius=f"BoxCorner - ({inset})",
        )

    yield from section(
        "Bead compartment",
        "XY",
        "FloorThickness",
        [rectangle("0 mm"), rectangle("BoxWall")],
        "BoxHeight",
        BASE,
        "join",
    )
    yield block(
        "Lid release ports",
        [0, "BoxY", "BoxTop - LidReach + 1.5 mm"],
        ["BoxWidth + 2 mm", "6.6 mm", "1.6 mm"],
        BASE,
        "cut",
    )
    yield from section(
        "Lid plate", "XY", "BoxTop", [rectangle("0 mm")], "LidThickness", LID, "new"
    )
    yield block(
        "Thumb ledge",
        [0, "BoxFront + BoxDepth + 1.5 mm", "BoxTop + LidThickness/2"],
        ["14 mm", "3 mm", "LidThickness"],
        LID,
    )
    yield fillet("Thumb ledge corners", [[-7, 95, 23.8], [7, 95, 23.8]], "1.4 mm", LID)
    for name, s in (("Front", "-"), ("Rear", "+")):
        yield block(
            name + " lid fence",
            [
                0,
                f"BoxY {s} (BoxDepth/2 - BoxWall - LidGap - LidArm/2)",
                "BoxTop - 1.5 mm",
            ],
            ["BoxWidth - 16 mm", "LidArm", "3 mm"],
            LID,
        )
    # Detents at the sides spring inward as the lid enters the chamber.
    x = "BoxWidth/2 - BoxWall - LidGap"
    end = "LidReach - 1.5 mm"
    path = [
        (x + " - LidArm", "0 mm"),
        (x, "0 mm"),
        (x, end + " - LidCatch"),
        (x + " + LidCatch", end),
        (x, end + " + LidCatch"),
        (x, "LidReach - 0.45 mm"),
        (x + " - 0.45 mm", "LidReach"),
        (x + " - LidArm", "LidReach"),
    ]
    yield from section(
        "Lid spring catches",
        "XZ",
        "BoxY - 3 mm",
        [
            polygon([[f"{s}({a})", f"-BoxTop + ({b})"] for a, b in path])
            for s in ("", "-")
        ],
        "6 mm",
        LID,
        "join",
    )
    vents = []
    for i in range(-6, 7):
        for j in range(-1, 2):
            x = f"{i} * (BoxWidth - 14 mm)/12"
            y = f"BoxY + ({j}) * (BoxDepth - 15 mm)/2"
            vents.append(
                polygon(
                    [
                        [x + dx + "VentWidth/2", y + dy + "VentLength/2"]
                        for dx, dy in (("-", "-"), ("+", "-"), ("+", "+"), ("-", "+"))
                    ]
                )
            )
    yield from section("Air slots", "XY", "BoxTop", vents, "LidThickness + 1 mm", LID)
