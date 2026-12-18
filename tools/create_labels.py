"""Rebuild the editable SolidCraft sheet. This command is separate from printing."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import argparse
import os
import shutil
from label_blank import blank_steps, command
from geometry import BUILD

CLI = (
    os.environ.get("SOLIDCRAFT_CLI")
    or shutil.which("solidcraft-cli")
    or "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli"
)
SAMPLE = [["PETG matte", "PETG"], ["PLA", "ASA"], ["PLA matte"]]

ROWS = [
    ["PLA", "PLA matte", "PLA Silk", "PLA Pure", "ABS"],
    ["PLA translucent", "PLA Palette", "PLA Tough", "PLA Wood", "ABS CF"],
    ["PLA Marble", "PLA Metal", "PLA Sparkle", "PLA Galaxy", "ABS GF"],
    ["PETG", "PETG-CF", "PETG Matte", "PETG translucent", "PET-CF"],
    ["TPU 75A 2.8", "TPU 85A", "TPU 95A AMS", "TPU 90A", "TPU 95A-CF"],
    ["ASA", "ASA CF", "ASA GF", "ASA Aero", "PC"],
    ["PA6-GF", "PA6-CF", "PAHT-CF", "PPA-CF", "PPS-CF"],
    ["PLA support", "PLA/PETG support", "ABS support", "PVA", "PC FR"],
]


class Sheet:
    def __init__(self, sample=False):
        rows = SAMPLE if sample else ROWS
        self.design = (
            BUILD / "labels" / ("sample-labels.sc" if sample else "filament-labels.sc")
        )
        self.names = [name for row in rows for name in row]
        self.keys = [
            f"Row{r}Column{c}"
            for r, row in enumerate(rows, 1)
            for c in range(1, len(row) + 1)
        ]
        self.sample = sample
        self.positions = [
            (c - (len(row) - 1) / 2, (len(rows) - 1) / 2 - r)
            for r, row in enumerate(rows)
            for c in range(len(row))
        ]

    def centres(self, params):
        return [
            (
                x * (params["LabelWidth"] + params["GridGap"]),
                y * (params["LabelHeight"] + params["GridGap"]),
            )
            for x, y in self.positions
        ]

    def expressions(self):
        return [
            (f"{x} * (LabelWidth + GridGap)", f"{y} * (LabelHeight + GridGap)")
            for x, y in self.positions
        ]


SIZES = dict(
    SingleLine=8.4,
    Composite=6.4,
    LongComposite=5.5,
    TwoLine=6.7,
    Subtitle=4.6,
    LongSubtitle=4.1,
    Combined=4.9,
)


def design_steps(sheet):
    assert len(sheet.names) == (5 if sheet.sample else 40)
    for key, name in zip(sheet.keys, sheet.names):
        for number, value in enumerate(name.split(" ", 1), 1):
            yield command(
                "parameters.add",
                name=f"{key}Line{number}",
                unit="text",
                expression=value,
                favorite=True,
                comment=f"{key}, line {number}",
            )
    for size, height in SIZES.items():
        if sheet.sample and size not in ("SingleLine", "TwoLine", "Subtitle"):
            continue
        yield command(
            "parameters.add",
            name="Height" + size,
            unit="mm",
            expression=str(height),
            comment="Capital height in mm",
        )
    yield from blank_steps()
    positions = sheet.expressions()
    for i, (x, y) in enumerate(positions, 1):
        copy = i != len(positions)
        yield command(
            "solid.move",
            bodies=["Label"],
            translate=[x, y, 0],
            copy=copy,
            name=f"Position {i}",
            **(dict(body_name=f"Label {i}") if copy else {}),
        )
    for i, (key, name, (x, y)) in enumerate(zip(sheet.keys, sheet.names, positions), 1):
        main, _, extra = name.partition(" ")
        yield command(
            "sketch.create", plane="XY", offset="OverallDepth", name="Lettering " + key
        )

        def line(number, size, dy, spacing):
            return command(
                "sketch.text",
                text_expression=f"{key}Line{number}",
                height="Height" + size,
                at=[x, f"{y} + ({dy} mm)"],
                align="center",
                vertical_align="middle",
                letter_spacing=spacing,
                font="Arial Rounded MT Bold",
            )

        if extra:
            combo = main == "PLA/PETG"
            lower = extra in ["support", "Galaxy", "Sparkle"]
            line_y = -3.72 if lower else -4.4
            yield line(
                1, "Combined" if combo else "TwoLine", 3.06 if combo else 3.3, 0.15
            )
            if extra == "translucent":
                yield line(2, "LongSubtitle", -4.15, 0.28)
            else:
                yield line(2, "Subtitle", line_y, 0.53 if len(extra) <= 5 else 0.36)
        else:
            size = (
                "SingleLine"
                if len(main) <= 4
                else ("Composite" if len(main) == 6 else "LongComposite")
            )
            yield line(1, size, 0, 0.15)
        yield command("sketch.solve")
        yield command("sketch.finish")
        yield command(
            "solid.extrude",
            distance=-0.4,
            operation="cut",
            keep_removed=True,
            targets=[f"Label {i}" if i < len(sheet.names) else "Label"],
            name="Inlay " + key,
            body_name=f"Text {i}",
        )


def run(steps, output, source=None):
    cmd = [CLI, "run", "-", "--results", "--save", output]
    if source:
        cmd += ["--in", source]
    proc = subprocess.run(
        cmd,
        cwd=output.parent if not source else source.parent,
        input=json.dumps(steps),
        text=True,
        capture_output=True,
    )
    if proc.returncode:
        raise RuntimeError(proc.stderr[-1000:] + proc.stdout[-1500:])
    return json.loads(proc.stdout)


def check_features(steps, results):
    letters = []
    for step, result in zip(steps, results, strict=True):
        assert not result.get("warning") and not result.get("warnings"), (step, result)
        if step["command"] == "sketch.solve":
            assert result["status"] == "solved" and result["dof"] == 0
        if step["params"].get("operation") == "join":
            assert (
                result["changed_bodies"] == ["Label"] and not result["created_bodies"]
            ), result
        elif step["command"] == "solid.extrude":
            assert result["created_bodies"] and result["changed_bodies"], result
            letters.extend(result["created_bodies"])
    return letters


def make(work, path, sheet):
    steps = list(design_steps(sheet))
    draft = work / "Draft.sc"
    results = run(steps, draft)
    letters = check_features(steps, results)
    print("Letter bodies", len(letters), flush=True)
    plates = ["Label"] + [f"Label {i}" for i in range(1, len(sheet.names))]
    finish = [
        command("appearance.assign", bodies=plates, color="#F9F9F7", name="White")
    ]
    for i in range(0, len(letters), 100):
        finish.append(
            command(
                "appearance.assign",
                bodies=letters[i : i + 100],
                color="#181B20",
                name="Black",
            )
        )
    finish += [command("inspect.interference"), command("view.apply", view="top")]
    check = run(finish, path, draft)[-2]
    print({k: v for k, v in check.items() if k != "slowest"})
    assert (
        check["count"] == 0
        and not check["unchecked"]
        and not check["truncated"]
        and not check["budget_exceeded"]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument(
        "--sample", action="store_true", help="Build the five-label sample"
    )
    variants.add_argument(
        "--blank", action="store_true", help="Build a single unlettered label"
    )
    parser.add_argument("--output", type=Path, help="Save a new sheet at this path")
    args = parser.parse_args()
    sheet = Sheet(args.sample)
    if args.blank:
        sheet.design = BUILD / "labels" / "label-blank.sc"
    if args.output:
        sheet.design = args.output.resolve()
    sheet.design.parent.mkdir(parents=True, exist_ok=True)
    if sheet.design.exists():
        raise FileExistsError(f"Move {sheet.design} first to preserve edits.")
    with TemporaryDirectory() as folder:
        work = Path(folder)
        if args.blank:
            steps = [*blank_steps(), command("inspect.interference")]
            results = run(steps, work / sheet.design.name)
            check_features(steps, results)
            assert results[-1]["checked"] == 1 and not results[-1]["unchecked"]
        else:
            make(work, work / sheet.design.name, sheet)
        shutil.copyfile(work / sheet.design.name, sheet.design)
