# Print settings for each design

For every design the AI recommends the print settings that suit it, writes them to the design's
`<print_settings>` file (`<root>/3MF/<name>/<name>_print.json`, from `elkana_config.py paths`), and the
3MF is sliced with them, so they are **saved inside the 3MF**: Bambu Studio opens it with these settings
already set. Without 3MFs (no Bambu printer or no Bambu Studio) still write the file and list the
settings in the report, so the user can set them in their slicer.

## The file

```json
{
 "material": "PETG",
 "colour": "Black", "hex": "#000000",
 "quality": "standard",
 "walls": 3, "infill": 15, "infill_pattern": "gyroid",
 "top_layers": 5, "bottom_layers": 4,
 "supports": false, "brim": false, "ironing": false,
 "plate": "textured", "seam": "aligned",
 "nozzle_temp": null, "bed_temp": null,
 "part_colours": {},
 "bambu": {},
 "why": {"walls": "3 walls: the drawer rails take the load", "infill": "..."}
}
```

| Key | Values | Saved in the 3MF as |
|---|---|---|
| `material` | pla, petg, abs, asa, tpu, pla-matte (one the user has) | the filament profile |
| `colour`, `hex` | the spool from the user's filaments | filament colour |
| `quality` | draft 0.24 · standard 0.20 · fine 0.16 · extra-fine 0.12 mm layers | the process profile |
| `walls` | wall loops | `wall_loops` |
| `infill`, `infill_pattern` | %, grid / gyroid / cubic / crosshatch / honeycomb / lightning ... | `sparse_infill_density`, `sparse_infill_pattern` |
| `top_layers`, `bottom_layers` | shell layers | `top_shell_layers`, `bottom_shell_layers` |
| `supports` | true for necessary support (tree supports) | `enable_support`, `support_type` |
| `brim` | true for tall thin parts, small footprints, warp-prone corners | `brim_type` |
| `ironing` | true for a flat top surface that shows | `ironing_type` |
| `plate` | textured / smooth / cool / engineering | the bed type |
| `seam` | aligned / nearest / back / random | `seam_position` |
| `nozzle_temp`, `bed_temp` | only to change the filament's default | filament temperatures |
| `part_colours` | `{"<stl name>": spool colour or #hex}`, only for parts not in the main colour | a 3MF per colour |
| `bambu` | any other Bambu Studio process key, e.g. `{"wall_generator": "arachne"}` | as given |
| `why` | one short reason per non-default choice | (for the report only) |

Leave out what should stay at the printer's profile default.

## Choosing them (start from these, adjust to the design)

- **Quality**: standard 0.20 for most; fine 0.16 for small detailed parts, text or curved tops seen up
  close; draft 0.24 for big plain utility parts (faster).
- **Walls**: 2 for decorative/light parts; 3 for parts that take load or PETG structural parts; 4+ for
  threads, hinges, clips, screw bosses and thin load paths (strength comes from walls more than infill).
- **Infill**: 10–15 % for boxes, holders, decorative parts; 20–30 % for brackets, hooks, mounts under load;
  40 %+ only for small, highly loaded parts. Pattern: gyroid (strong in all directions, good for PETG),
  grid/crosshatch (fast, fine for boxes), lightning (cosmetic parts only, saves the most filament).
- **Top/bottom layers**: 5/4 at 0.2 mm (enough for a closed top over low infill); more for watertight parts.
- **Supports**: start off. Enable removable supports where needed for a reliable one-piece print or to
  preserve strength or function (rule 3). In the slicer preview, verify they reach the intended areas and
  can be removed. Report where and why they are used.
- **Brim**: on for a footprint under ~10 × 10 mm, tall parts (height > 3× the base), or ABS/ASA corners.
- **Ironing**: only for a visible flat top (lids, plaques); it adds time.
- **Plate**: the user's (`printer.plate`); textured PEI hides first-layer marks, PETG needs glue on smooth.
- Least filament (rule 2): prefer fewer walls + lower infill where strength allows, and say what it saves.

## When

- Write the file after the design is agreed and before the build (scad.py slices with it), or before
  `make_3mf.py` for Layerling designs.
- Show the main choices in the plan (one line), and in the delivery report list each setting with its
  `why`. If the user changes a setting later, update the file and re-run `make_3mf.py <name>` (no rebuild).
- For an AMS accent within one physical part, use slicer painting or aligned material volumes grouped in one object. Confirm the intended colours and filament assignments in the sliced preview. Keep the part printable in one piece without glue.
- For separate physical parts printed by colour, `make_3mf.py` and `scad.py` write one 3MF per
  colour: `<name>_<MATERIAL>.3mf` for the main colour and `<name>_<MATERIAL>_<Colour>.3mf` for each other
  one, listed in `<name>_<MATERIAL>.files.json`; product time and grams cover all of them. Tell the user
  which file holds which parts. A part's colour comes from `part_colours` in the settings file
  (`{"drawer": "White"}`), then `pieces.<part>.colour` in product.json, then its Layerling or OpenSCAD colour
  when that is one of the user's filaments. Don't merge colours into one multi-plate 3MF from the command
  line: Bambu Studio records the wrong filament for every plate not on filament 1.
