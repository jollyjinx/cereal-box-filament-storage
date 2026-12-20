# Cereal Box Filament Storage

Build a lightweight spool holder and editable snap-in labels for a **Kichly 4 L cereal box**. Both holders use the same removable ring for a 41 mm hygrometer.

| Filament storage in use | Printed parts up close |
| :---: | :---: |
| [![Two boxes with PETG Matte and PLA matte labels and front-facing hygrometers](images/printed-boxes.jpg)](images/printed-boxes.jpg) | [![Two printed frames, a round hygrometer and five two-colour labels on a workbench](images/printed-parts.jpg)](images/printed-parts.jpg) |

The first two photos show earlier test prints, edited with AI to illustrate the current rectangular labels. Each label has a straight lower edge between rounded corners and six reinforced hooks. The renders show the downloadable models.

![Two spool holders with orange snap rings and five straight-edged labels](images/01-filament-storage.png)

[Download the models](models/) · [Thingiverse](https://www.thingiverse.com/thing:7454433) · [GitHub](https://github.com/jollyjinx/cereal-box-filament-storage) · [Gitmaster](https://gitmaster.jinx.eu/jnxpublic/cereal-box-filament-storage) · [MIT License](LICENSE)

| Choose | Parts | Estimated filament | Estimated time |
| --- | --- | ---: | ---: |
| Holder with desiccant box | Base with an integrated compartment, perforated lid and ring | 36.54 g PETG | 1 h 29 min |
| Holder without desiccant box | Open frame and ring, with room for desiccant sachets | 23.05 g PETG | 1 h 09 min |
| Filament labels | 40 labels in eight rows of five | 47.93 g PLA | 2 h 33 min |
| Sample labels | Five labels in two columns with the last label centred | 8.18 g PLA | 33 min |

Estimates include preparation time in Bambu Studio 02.09.02.65 with a 0.4 mm nozzle and 0.2 mm layers. They use an X2D for the holders and an X1 Carbon for the labels. Your printer and settings will affect these estimates.

## Start here

1. Print the [label fit test](models/label-fit-test.stl) and the [ring fit test](models/holder-fit-test.stl) in the materials you plan to use.
2. Choose the [holder with a compartment](models/spool-holder-with-desiccant-box.3mf) or the [open holder](models/spool-holder-without-desiccant-box.3mf). Individual STL files are in [models](models/).
3. Start with the [five-label sample](models/sample-labels.3mf) before printing the [full set of 40](models/filament-labels.3mf).

The 3MF files contain geometry in millimetres. Select your printer, plate and materials in the slicer. Keep the two volumes of each label together and assign contrasting filaments to the body and lettering. Check the first two layers in the preview. The editable SolidCraft files use the same names with a `.sc` extension. Both multi-set plates use [the open holder design](models/spool-holder-without-desiccant-box.sc).

## Licence

Copyright © 2026 Patrick Stein. The project code, documentation, CAD designs, printable geometry and gallery renders in this repository are available under the [MIT License](LICENSE). Keep the copyright and permission notice with copies. Separately installed software, dependencies and fonts retain their own licences. The Thingiverse edition is also offered under [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/).

## Customise a holder

| Integrated box and removable lid | Open frame for sachets |
| --- | --- |
| ![Cradle with a slotted lid and a front ring](images/06-holder-with-box.png) | ![Open frame with a rear brace and a front ring](images/07-open-holder.png) |
| `spool-holder-with-desiccant-box.sc` | `spool-holder-without-desiccant-box.sc` |

Open either file under `models/` in SolidCraft and choose **Change Parameters → Favorites**. The design shows the assembled parts. Each file is independent. Apply common fit changes to both files to keep the ring interchangeable.

| Parameter | Default (mm) | Effect |
| --- | ---: | --- |
| `FrameLength`, `FrameWidth` | 196.8, 67 | Overall footprint |
| `SpoolDiameter` | 200 | Sets the radius of both seats with 1.5 mm extra radius |
| `GaugeDiameter` | 41 | Sizes the bore and clip recesses together |
| `ClipPreload` | 0.35 | Nominal compression of each hygrometer clip |
| `HookReach` | 0.75 | Changes both frame detents and the matching ring feet |
| `PrintGap` | 0.2 | Lateral clearance for the nested ring on the open plate |
| `BoxHeight`, `LidGap`, `VentWidth` | 20, 0.2, 1.4 | Chamber height above the deck, lid clearance and slot width |

The default compartment measures 54 × 28 × 20 mm outside, excluding the lid. The lid has 39 slots measuring 1.4 × 5 mm. Use beads larger than the 1.6 mm side openings and check for fragments. Press both side catches inward and lift the rear tab to remove the lid.

## Print and assemble a holder

For a quick fit test, print `holder-fit-test.stl` first. It contains the complete ring and just the front of the frame. Keep the two pieces flat. The straight cut edge faces the spool. Use steps 2 and 3 to test the snap and the gauge.

1. Choose `spool-holder-with-desiccant-box.3mf` for loose beads or `spool-holder-without-desiccant-box.3mf` for sachets. Preserve the plate layout and print by layer without supports. On the open frame, the ring sits inside the base opening with **0.2 mm clearance**. Disable the ring brim and check the first layer for separation.
2. Remove the brim and check that both spring tabs at the rounded end can move. Face the flat side of the ring towards that end and the reinforcing ribs towards the spool. Press both feet straight down together until they engage.
3. Insert the hygrometer from the front. Align its clips at **11 and 5 o’clock** as seen from the display. The ring is sized for a 41 mm body, a 45 mm front rim and two 6 mm wide clips spanning 44.2 mm.
4. Fill the compartment and fit the perforated lid, or place sachets clear of the spool in the open frame.

The four individual holder STLs provide both bases, one shared `snap-in-ring.stl` and `desiccant-lid.stl`. Preview colours distinguish the parts. Both holders can be printed in a single colour. The fit checks cover geometry and simulated tab movement. The new designs still need a physical check for container fit, snap force and fatigue life. The clearance check uses 66 and 68 mm wide spools with 4 mm flanges and a 17 mm deep hygrometer body.

### Print several open holders on one plate

| X2D · 3 sets · 256 × 256 mm | H3C · 5 sets · 330 × 320 mm |
| :---: | :---: |
| [![Three open holders with their rings nested inside](images/08-open-holder-print-bed.png)](images/08-open-holder-print-bed.png) | [![Four open holders side by side and a fifth across the back of the H3C plate](images/09-h3c-print-bed.png)](images/09-h3c-print-bed.png) |
| [Download 3 sets for X2D](models/open-holder-3x-x2d.3mf) · 62.79 g · 2 h 32 min | [Download 5 sets for H3C](models/open-holder-5x-h3c.3mf) · 104.53 g · 3 h 31 min |

Each file includes one snap-in ring per open frame. The X2D plate holds three sets side by side. The H3C plate holds four side by side and a fifth turned 90° across the back. The parallel frames are 13 mm apart. The orange rings highlight placement. One colour is enough.

Select the matching printer and keep the saved scale and positions. **Leave auto-arrange off.** Print by layer without supports or brims. Check the first layer for a gap between each ring and frame. Estimates above are from Bambu Studio with PETG HF, a textured PEI plate, a 0.4 mm nozzle and 0.2 mm layers.

## Print the labels

![Five label faces with a straight bottom edge and one label showing the six catches](images/02-label-detail.png)

![All 40 labels in SolidCraft reading order](images/03-labels-front.png)

*The front view follows the row and column names in SolidCraft. The labels have a straight lower edge between rounded corners.*

![All 40 labels with six catches each on the back](images/04-labels-print-bed.png)

*Print with the clips facing up. Leave space for the purge tower and keep both colours in the first two layers.*

Use white PLA in slot 1 and black PLA in slot 2, or substitute two contrasting colours. Centre the label over the opening and press evenly. To remove it, release the end catches towards the centre and ease the label out from behind. Stop if it binds.

## Fit the clip

![Rear of the SolidCraft label with four wide central fingers and two curved end catches with tapered feet](images/05-parametric-clip.png)

**Print `label-fit-test.stl` first**, face down with the hooks up. The reinforced clip passed a physical fit test on a Kichly lid. All four central fingers have rounded roots. Two curved hooks engage the short ends of the opening. Each foot extends towards the centre of the label. The reinforcement tapers from 2.8 mm at the plate to 1.15 mm at the shoulder, keeping the outer hook positions unchanged.

The test assumes a 34.1 × 4.8 mm slot with a 2.6 mm wall and a 1.65 mm radius at each end. The radius is an estimate from the photos. Check that the hooks clear the back edge and spring out, that the label sits flat and that the latch opens and closes freely. Repeated insertion and removal have not been endurance tested.

The two sheets and `label-blank.sc` each contain their own native SolidCraft features. Edit the parameters in the sheet you plan to use. The standalone blank is a separate design.

| Change Parameters | Default | What changes |
| --- | --- | --- |
| `LabelWidth`, `LabelHeight`, `FaceThickness` | 41.9, 20, 1 mm | Face size and thickness |
| `SlotWidth`, `SlotHeight`, `LatchWall` | 34.1, 4.8, 2.6 mm | End positions, finger spacing and seating depth |
| `HookReach`, `FingerGap` | 0.5, 0.27 mm | Retaining lip and stem clearance |
| `FingerThickness`, `FingerWidth` | 0.9, 6.4 mm | Central spring cross section |
| `RootRadius`, `EndRootRadius` | 0.45, 0.5 mm | Inside blends at the central and end roots |
| `SeatGap`, `TipDepth` | 0.6, 1.4 mm | Extra distance behind the wall and hook length |
| `EndRadius`, `EndOffset` | 1.65, 0 mm | Radius and vertical position of the slot ends |
| `GuideGap`, `GuideWidth`, `GuideHeight` | 0.3, 0.9, 2 mm | Radial clearance, wall thickness and chord of the end springs |
| `EndFootWidth`, `EndStemWidth` | 2.8, 1.15 mm | Width towards the label centre at the plate and below each end hook |
| `EndRibWidth` | 1.5 mm | Width of the reinforcing rib across the slot |
| `GridGap` | 4 mm | Spacing between labels and their matching text positions |

The return ramp starts 3.2 mm from the plate (`LatchWall + SeatGap`). If the hooks cannot clear the wall, check the wall depth first. If the label rocks after engagement, reduce `SeatGap` in 0.1 mm steps. Keep `TipDepth` greater than `HookReach + HookLand`. The default 0.2 mm land keeps the crest printable. Check the hooks in the slicer after adjusting them.

## Edit the labels

Open `filament-labels.sc` or `sample-labels.sc` in SolidCraft. Select **Change Parameters → Favorites**. Count rows from the top and columns from the left with the lettering facing you.

| Parameter on the 40-label sheet | Current value | Position |
| --- | --- | --- |
| `Row2Column4Line1` | PLA | Upper line, second row, fourth column |
| `Row2Column4Line2` | Wood | Lower line of the same label |
| `Row8Column4Line1` | PVA | Centred single line |

Each existing line has a text parameter. The full sheet has 67 and the sample has seven. The last label on the sample sheet is `Row3Column1`. Its two parameters end in `Line1` and `Line2`. Parameters starting with `Height` control groups of labels. Check all affected labels after changing a height. The full design can take a minute or two to open.

Save the design before exporting. Use the SolidCraft view to identify rows and columns.

## Local tools

Run these commands from the repository root with Python 3.12 and [uv](https://docs.astral.sh/uv/). Install SolidCraft CLI for the CAD tools and Arial Rounded MT Bold for the labels. Set `SOLIDCRAFT_CLI` if the executable is outside PATH and the standard macOS app location.

### Regenerate the model files

The following commands build both holders, the blank and both label sheets from the Python definitions. Run them in a clean checkout. The generators protect existing designs in `build/`. The public model generator replaces the release files in `models/`. Back up custom edits first.

```sh
uv run --python 3.12 --with-requirements requirements.txt tools/create_holders.py
uv run --python 3.12 --with-requirements requirements.txt tools/create_labels.py --blank
uv run --python 3.12 --with-requirements requirements.txt tools/create_labels.py --sample
uv run --python 3.12 --with-requirements requirements.txt tools/create_labels.py
uv run --python 3.12 --with-requirements requirements.txt tools/public_models.py
python3 tools/release.py
```

For customised designs, save the two holder files under `build/holders/` and the three label files under `build/labels/`. Keep the body names and label positions. Run `tools/public_models.py` to check and export those designs. The geometry checks cover the gauge, spool, snap joints and two-colour inlays.

### Local slicer projects

If you use custom Bambu Studio settings, keep your matching projects under `build/` alongside the CAD files. Back them up before running `tools/create_holders.py --export` or `tools/export_labels.py` (add `--sample` for five labels). These commands refresh compatible plates in place. The portable export works without any Bambu Studio project.
