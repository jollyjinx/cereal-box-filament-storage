---
name: cereal-box-filament-storage
description: Build and verify two snap-in spool holders and editable SolidCraft label sheets for a Kichly 4 L box.
---

# Project guide

Read README.md for build commands, file names, print settings and export instructions. Use English for documentation, CLI output, model metadata, feature names and parameters. Work from the repository root. Keep local models under `build/`. Never send a print job as part of validation.

## Source and outputs

- `tools/geometry.py` provides mesh conversion and 3MF helpers. Use `tools/public_models.py` for the public copy in `models/`. Only this directory supplies release CAD, STL and portable 3MF files. Keep printer profiles and working files in the ignored `build/` directory.
- `tools/holder_geometry.py` defines both native SolidCraft assemblies. `tools/create_holders.py` builds both from scratch or reads saved designs with `--export`. Both paths write STLs and refresh existing matching Bambu plates. Keep body names Cradle, Snap ring and Vented lid. The two designs must export the same ring. Use `--folder PATH` for experiments.
- `tools/check_holders.py` checks the exported geometry. `tools/holder_previews.py` renders the plate views. Run Blender in background mode with `--python tools/render_holder.py -- PATH.3mf` for each assembled preview, then run `--export` again to embed them. Refresh gallery images 06 and 07 after design changes.
- `tools/label_blank.py` defines the native blank and clip. `tools/create_labels.py` builds the full sheet, sample or standalone blank without inputs. Preserve the 67 full-sheet text favourites, seven height parameters and default line placements. Every hook sketch and lettering sketch must solve with zero degrees of freedom. Check that the joins change the label body.
- `tools/export_labels.py` exports the lettering, then rolls a temporary CLI session back to just before `Position 1` to export the current blank. Keep this marker and the body names stable. Only the Bambu export requires a matching two-colour plate template. Preserve customised SC files before rebuilding from defaults.
- Use Python 3.12 without optimisation. The generators use assertions for geometry checks. Tested with SolidCraft CLI 0.66.0 and Blender 5.3. Rebuilding the full sheet can take a minute or two.

## Geometry checks

All distances are in millimetres. Holder meshes 1, 3 and 5 are the ring, perforated lid and base. The open variant excludes mesh 3 and its references. Preserve the source printer and filament mappings. Check the build transforms in `3D/3dmodel.model` and both triangle counts per part in `Metadata/model_settings.config`.

All meshes share assembly coordinates. The 196.8 × 67 deck spans Z = 0 to 3. The front is negative Y. The display face sits at −92.4 and the gauge axis is at Z = 27.65. For printing rotate the ring 90° around X and the lid 180° around X. The open plate nests the ring at (0, 58) relative to the frame. The X2D profile gave 0.50 clearance between extrusions on layer one and 0.20 on layers 2–15 after accounting for line widths.

Both feet insert 2.75 into the frame. Each 1.8 spring has 1.2 relief and 0.6 nominal engagement. The 41.4 bore has 6.5 wide grooves at 11 and 5 o’clock with bottoms 43.5 apart and 0.35 nominal preload per clip. Check 2.8 of ring travel and 6 of lid travel at 0.05 increments with the springs displaced. Check for an undercut with rigid springs. These geometric checks do not predict forces. Test parameter changes on a temporary CLI session, including FrameWidth, SpoolDiameter, GaugeDiameter, HookReach and BoxHeight. Verify no interference, zero sketch DOF and closed volumes.

The blank measures 41.9 × 20 × 5.6. Four 6.4 × 0.9 stems have 0.45 root blends. Two symmetric revolutions hook the short ends of the slot. The end ribs grow towards the centre only. Check the 2.8 foot width before the 0.5 root fillet, the 1.15 shoulder and the 1.5 rib breadth. At 0.3 above the face, the tapered section measures 2.35 across X. Increasing EndFootWidth or EndStemWidth should leave the 34.5 crest span unchanged. The return ramps start 3.2 behind the plate. The hooks project 0.5 with a 0.2 land. The nominal latch opening is 34.1 × 4.8 with a 2.6 wall. The 1.65 end radius is an estimate. Use `tools/check_label.py` to check six sections and export the face-down STL. Nominal end span is 33.5 at the stems and 34.5 at the crests. The clearance test uses rigid sections displaced inward. The user confirmed the reinforced clip fits their lid. No fatigue test has been reported. Check six clip paths on layers 6–28 at 0.2 layer height.

The sheet exporter takes a lettering section at OverallDepth − 0.2, mirrors X and creates flush 0.4 inlays. Text parameters follow `Row1Column1Line1` and `Row1Column1Line2` for the two lines. Single-line labels have only the first parameter. Preserve the five- and forty-label layouts with 4 mm gaps. The large plate is centred at (132, 115). For toolpath checks account for the X1 Carbon profile’s (0, 2) nozzle offset. The initial filament can differ between sheets.

## Validate and package

Slice each file into its own temporary directory. Inspect return_code, total_used_g, warnings and the G-code header. The local X2D end code reports T65279 and T65535 as invalid commands. Validate small lettering on both colour layers.

```sh
for project in build/*/*.3mf; do
    out=$(mktemp -d)
    /Applications/BambuStudio.app/Contents/MacOS/BambuStudio --outputdir "$out" --slice 1 "$project"
    cat "$out/result.json"
    head -n 8 "$out/plate_1.gcode"
done
python3 tools/release.py --local-models
```

`python3 tools/release.py` creates the source archive and a separate Thingiverse gallery under `dist/`. Update the explicit file lists when adding sources or gallery images. The optional local archive checks parameter bindings, labels, object names and face counts. It requires the complete build including the Blender previews. All archives exclude third-party source files and repository history.

Show the two photos of earlier prints at the top of README.md and first in the Thingiverse gallery. Use the boxes as the cover, followed by the printed parts. Keep the note explaining that AI edits illustrate the rectangular labels. Check the order on the live page after saving. Only use the JPEG copies listed in `README_PHOTOS` with camera and location metadata removed. Keep camera originals and prompts private.

In the cover photo, only the white inserts have straight lower edges. Preserve the sloping sides and curved lower rims of the clear plastic latches. Check both outlines against the camera photo before replacing the cover.

Follow the photos with the nine PNGs in the order listed in THINGIVERSE.md. Render files 01–04 and 08–09 with Blender in background mode using `--python tools/render_gallery.py`. Check the straight bottom edge, front reading order and six hooks before publishing. File 05 shows the clip in SolidCraft. Files 06 and 07 show the holder assemblies.

For images 08 and 09 alone, use `blender --background --factory-startup --python tools/render_gallery.py -- --plate-only`. Both views read the two portable multi-set 3MF files. Keep the single set and regenerate both layouts with `python3 tools/holder_plates.py` after changing the open holder. The public model generator also runs this step. Keep each ring nested when turning the fifth set. Slice with auto-arrange off and check six X2D and ten H3C object IDs. Both plates were sliced with Bambu Studio 02.09.02.65, textured PEI, PETG HF and no brims. The H3C log also contained ZFiller diagnostics and T65535.

The MakerWorld listing uses the two Bambu Studio profiles for the open holder. Keep the 4:3 cover under `build/gallery/` and the three metadata-free photo copies in `build/gallery/photos/`. Order them as boxes, loose parts and the mounted PLA tag. Identify the first two as earlier test prints and disclose the AI-edited cover. Keep renders separate from real photos. Link to Thingiverse for the labels.

The Git repositories use MIT. Include LICENSE in every Git distribution. The Thingiverse and MakerWorld editions use CC BY 4.0. Keep the licence in their 3MF metadata and CAD attribution files consistent with the listings. Keep the local archive private. Do not publish, change licensing or rewrite history without instructions.
