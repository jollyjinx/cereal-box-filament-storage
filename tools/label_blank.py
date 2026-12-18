"""Native SolidCraft face, reinforced fingers and curved end catches."""

DIMENSIONS = {
    "LabelWidth": (41.9, "Overall face width"),
    "LabelHeight": (20, "Overall face height"),
    "FaceThickness": (1, "Plate thickness including lettering"),
    "BottomRadius": (4, "Lower corner radius in reading view"),
    "TopRadius": (0.9, "Upper corner radius"),
    "FaceBevel": (0.25, "Chamfer around the lettering face"),
    "SlotWidth": (34.1, "Measured opening between the ends of the slot"),
    "SlotHeight": (4.8, "Height of the slot near its centre"),
    "SlotOffset": (0.2, "Slot centre above the face centre"),
    "LatchWall": (2.6, "Depth of the lid latch"),
    "SeatGap": (0.6, "Axial clearance to the start of the return ramp"),
    "TipDepth": (1.4, "Combined depth of return, crest and entry ramp"),
    "ClipDepth": ("LatchWall + SeatGap + TipDepth", "Projection behind the face"),
    "OverallDepth": ("ClipDepth + FaceThickness", "Face and clip together"),
    "FingerWidth": (6.4, "Width of each of the four central fingers"),
    "FingerThickness": (0.9, "Central spring wall thickness"),
    "FingerOffset": (3.8, "Distance from centre to each pair of fingers"),
    "FingerGap": (0.27, "Stem clearance at the straight edge"),
    "ArchRelief": (0.12, "Extra clearance under the curved edge"),
    "RootRadius": (0.45, "Inside fillet on the central spring roots"),
    "HookReach": (0.5, "Projection and depth of the 45 degree return"),
    "HookLand": (0.2, "Flat at the crest for one full print layer"),
    "GuideGap": (0.3, "Radial clearance at each rounded end"),
    "GuideWidth": (0.9, "Wall thickness of the two end springs"),
    "GuideHeight": (2, "Chord across the outside of each curved stem"),
    "GuideLead": (0.15, "Radial setback at the tip of an end hook"),
    "EndRadius": (1.65, "Assumed radius of each rounded slot end"),
    "EndOffset": (0, "End centres relative to the face centre in Y"),
    "EndFootWidth": (2.8, "Inward width at the plate before the root blend"),
    "EndStemWidth": (1.15, "Inward width below the retaining ramp"),
    "EndRibWidth": (1.5, "Breadth of the reinforcing rib across the slot"),
    "EndRootRadius": (0.5, "Inside fillet at each reinforced foot"),
    "GridGap": (4, "Spacing between neighbouring faces"),
}


def command(action, **params):
    return dict(command=action, params=params)


def blank_steps():
    for key, (value, comment) in DIMENSIONS.items():
        yield command(
            "parameters.add",
            name=key,
            unit="mm",
            expression=str(value),
            comment=comment,
        )
    yield command(
        "solid.box",
        name="Label face",
        body_name="Label",
        length="LabelWidth",
        width="LabelHeight",
        height="FaceThickness",
        corner=["-LabelWidth/2", "-LabelHeight/2", "ClipDepth"],
    )
    for side, y in (("Bottom", -10), ("Top", 10)):
        yield command(
            "solid.fillet",
            body="Label",
            name=side + " corners",
            edges=[[-20.95, y, 5.1], [20.95, y, 5.1]],
            radius=side + "Radius",
        )
    yield command(
        "solid.chamfer",
        body="Label",
        name="Face edge",
        edges=[[0, -10, 5.6]],
        distance="FaceBevel",
    )
    for side, sign in (("Left", "-"), ("Right", "")):
        yield command(
            "sketch.create",
            name=side + " hook sections",
            plane="YZ",
            offset=sign + "FingerOffset - FingerWidth/2",
        )
        for direction, relief in (("+", " - ArchRelief"), ("-", "")):

            def edge(extra=""):
                return (
                    f"SlotOffset {direction} (SlotHeight/2 - FingerGap{relief}{extra})"
                )

            inside = edge(" - FingerThickness")
            yield command(
                "sketch.line",
                closed=True,
                points=[
                    [inside, "ClipDepth"],
                    [edge(), "ClipDepth"],
                    [edge(), "TipDepth"],
                    [edge(" + HookReach"), "TipDepth - HookReach"],
                    [edge(" + HookReach"), "TipDepth - HookReach - HookLand"],
                    [edge(" - GuideLead"), "0 mm"],
                    [inside, "0 mm"],
                ],
            )
        yield command("sketch.solve")
        yield command("sketch.finish")
        yield command(
            "solid.extrude",
            name=side + " snap fingers",
            operation="join",
            distance="FingerWidth",
            targets=["Label"],
        )
    yield command(
        "solid.fillet",
        body="Label",
        name="Finger root blends",
        edges=[[x, y, 4.6] for x in (-3.8, 3.8) for y in (-1.03, 1.31)],
        radius="RootRadius",
    )

    # Revolve a hook about each rounded end of the opening. The outward
    # edge follows the slot so the corners do not dig in during insertion.
    # The second sketch coordinate in the XZ plane is negative world Z.
    for side, sign in (("Left", "-"), ("Right", "")):
        yield command(
            "sketch.create", name=side + " end profile", plane="XZ", offset="EndOffset"
        )

        def radial(extra=""):
            return f"{sign}(SlotWidth/2 - GuideGap{extra})"

        inside = radial(" - GuideWidth")
        yield command(
            "sketch.line",
            closed=True,
            points=[
                [inside, "-ClipDepth"],
                [radial(), "-ClipDepth"],
                [radial(), "-TipDepth"],
                [radial(" + HookReach"), "-TipDepth + HookReach"],
                [radial(" + HookReach"), "-TipDepth + HookReach + HookLand"],
                [radial(" - GuideLead"), "0 mm"],
                [inside, "0 mm"],
            ],
        )
        yield command("sketch.solve")
        yield command("sketch.finish")
        yield command(
            "solid.revolve",
            name=side + " outward catch",
            axis={
                "origin": [sign + "(SlotWidth/2 - EndRadius)", "EndOffset", 0],
                "dir": [0, 0, 1],
            },
            angle="2 * asin(GuideHeight / (2 * (EndRadius - GuideGap)))",
            direction="symmetric",
            operation="join",
            targets=["Label"],
        )
    # Extend the inner faces only. The rib overlaps the middle of the
    # curved wall. Its broad foot tapers to a thinner flexing section.
    yield command(
        "sketch.create",
        name="End rib profiles",
        plane="XZ",
        offset="EndOffset - EndRibWidth/2",
    )
    for sign in ("-", ""):

        def inward(width):
            return f"{sign}(SlotWidth/2 - GuideGap - ({width}))"

        overlap = inward("GuideWidth * 0.6")
        inner = inward("EndStemWidth")
        yield command(
            "sketch.line",
            closed=True,
            points=[
                [overlap, "-ClipDepth"],
                [inward("EndFootWidth"), "-ClipDepth"],
                [inward("EndStemWidth + 0.3 mm"), "-ClipDepth + 0.9 mm"],
                [inner, "-TipDepth"],
                [inner, "0 mm"],
                [overlap, "0 mm"],
            ],
        )
    yield command("sketch.solve")
    yield command("sketch.finish")
    yield command(
        "solid.extrude",
        name="Inward end reinforcements",
        operation="join",
        distance="EndRibWidth",
        targets=["Label"],
    )
    yield command(
        "solid.fillet",
        body="Label",
        name="End rib transitions",
        edges=[[x, 0, 3.7] for x in (-15.3, 15.3)],
        radius="0.8 mm",
    )
    yield command(
        "solid.fillet",
        body="Label",
        name="End spring root blends",
        edges=[[x, 0, 4.6] for x in (-13.95, 13.95)],
        radius="EndRootRadius",
    )
