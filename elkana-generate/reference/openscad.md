# Building in OpenSCAD

The source of truth is one `.scad` file per design, every size a Customizer slider. The user watches it
build in OpenSCAD's live preview (automatic reload is switched on by the installer).

## Workflow

For revisions, follow `generate.md`, section 6. Re-read and edit the existing source in place, then
build that same file. Verify the build destinations before running exports if the project predates the
current folder settings.

1. Get the design's folders (`elkana_config.py paths <name> --make`) and create the `scad` file there
   (`<root>/OpenSCAD/<name>/<name>.scad`) with the skeleton below and open it right away so the user sees it
   appear and update on every save:
   - macOS: `open -a /Applications/OpenSCAD.app <scad>` (or the app in `paths.openscad`)
   - Windows: start the OpenSCAD .exe next to `paths.openscad` with the file
   - or simply: `<python> <tools>/scad.py <scad> --open` once a first part exists
2. Build in visible steps (main body, save; then cuts, save; then details), so it grows in front of them.
3. Build and check: `<python> <tools>/scad.py <scad> [--material petg]`
   It exports every part into the STL folder in print orientation, checks each one (watertight, bed size,
   overhangs), checks the assembled parts don't overlap at every `fit_poses` value, renders `preview.png` in
   the `colors` you set, and, when 3MFs are on and every check passed, slices the print-ready 3MF into the
   3MF folder with the design's print settings file (write it first, `print-settings.md`; `--no-3mf` while
   iterating). Fix anything it reports. Then look at `preview.png`.
4. Grams and print time come from the 3MF step. Without 3MFs on a Bambu printer, estimate with
   `<python> <tools>/slice.py --material pla <scratch>.3mf <stl_dir>/*.stl` (scratch file, not delivered).

## File conventions (see `templates/example_stackable_drawer.scad`)

```openscad
// <What it is>. All sizes in mm.  Build: python scad.py <this file>
/* [View] */
part = "assembly"; // [assembly, body, lid]     <- every value but "assembly" becomes an STL
/* [Size] */
width = 80;   // [40:1:200]   outside width
wall = 2.0;   // [1.2:0.2:4]  side walls
/* [Fit] */
slide_clear = 0.40; // [0.1:0.05:0.8] per side, from the user's clearance settings
/* [Hidden] */
placed = false;     // true: draw a part where it sits in the assembly (fit check)
pose = 0;           // moving position used by the fit check (drawer pull, lid angle)
fit_poses = [0, 45];
colors = ["#f7e6de", "#6f5034"];  // preview colour per part, in `part` order (hex of the user's chosen spools)
$fn = 96;
```

- Every dimension is a Customizer parameter with a comment and a slider range, grouped in `/* [Tab] */`
  sections with clear names. No magic numbers inside modules: derive them from parameters.
- Fill the fit clearances from the user's settings (`clearance.slide / loose / press`).
- `part=<name>` with `placed=false` draws the part in **print orientation on the bed** (rule 4);
  `placed=true` draws it where it sits in the assembly; `pose` moves the moving part.
- `part="assembly"` shows everything together in colour.
- Minimize support with print orientation, teardrop horizontal holes, 45° chamfers and short bridges.
  Keep bodies in one piece where practical and use removable supports where needed (design rule 3).
- BOSL2 is installed: `include <BOSL2/std.scad>` for `cuboid(rounding=)`, fillets, `threading.scad`
  (printable threads), `screws.scad`, `joiners.scad` (dovetails, snap pins), `hinges.scad`.
- The user may edit the file or move sliders between turns: re-read it before every edit and keep their changes.
- Hex colours for the Bambu Basic palette (for `colors`): Jade White #ffffff, Beige #f7e6de, Light Gray
  #c7c9cc, Gray #8e9089, Dark Gray #545454, Black #000000, Cocoa Brown #6f5034, Bambu Green #00ae42,
  Orange #ff6a13, Cobalt Blue #0047bb, Blue Grey #5b6579, Red #c12e1f, Yellow #f4ee2a.
  (In previews, draw black as #2a2a2a so its shape stays readable.)

## Python checks OpenSCAD can't do

For things like stability (centre of mass over the footprint), thread phase or a custom overhang study,
load the exported STLs with trimesh/manifold3d in the elkana Python (`cad.py` has `to_manifold`,
`interference`, `overhangs`). Keep the `.scad` file the single source of geometry.

## Clearance test (once per printer/material)

`templates/clearance_test.scad`: a pin and a bar of holes with growing clearances. Offer it after install
and whenever fits matter and `clearance.tested` is false. When the user says which hole slides and which is
snug, save them: `elkana_config.py set clearance.slide=0.25 clearance.press=0.15 clearance.loose=0.20 clearance.tested=true`.
