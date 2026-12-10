# Folder structure (`/elkana-generate structure`)

Asks for **one folder** that holds everything, and organizes it into a subfolder per file type, with a
subfolder per design for source and product files. Product ZIPs share a single folder. Every later design saves there automatically, whichever tool builds it.
Run it again any time to see or change the folder; install asks it too.

```
<root>/                       e.g. ~/Documents/Elkana
  OpenSCAD/<name>/<name>.scad            editable parametric source (+ .build/ scratch)
  STL/<name>/<part>.stl, preview.png     one STL per part, in print orientation
  Layerling/<name>/<name>.lyl            one project with print plates and assembly reference plates
  3MF/<name>/<name>_<MATERIAL>.3mf       sliced, print-ready, with this design's print settings inside
  3MF/<name>/<name>_print.json           the recommended print settings (see print-settings.md)
  Product/<name>/product.md, product.json, images/   product info for selling it (product.md)
  Product ZIPs/<name>_product.zip                    packaged product info and photos
  SVG/<name>/<name>.svg, .png, _check.png            outlined character art (made by `convert`)
```

Settings: `folders.root`, `folders.per_design` (default true: the `<name>/` subfolders) and
`folders.auto_3mf` (default true). Without a root, archives go to `<workspace>/Product ZIPs/` and other files go to `<workspace>/designs/<name>/`.

## 1. Show what's set now

`<python> <tools>/elkana_config.py structure`, then tell the user in one or two lines.

## 2. Ask (one round, each with a recommended default)

1. **The folder for everything**: default the workspace (settings `workspace`, e.g. `~/Documents/Elkana`),
   or the folder already set. The user can type any path ("Other").
2. **Make the print-ready 3MF automatically?** (only for a Bambu Lab printer, settings `printer.brand`):
   default yes. If Bambu Studio isn't installed, say 3MFs need it (free from bambulab.com); they start
   appearing once it's installed. For other printers skip this and say their slicer makes the print file.

The per-design subfolders stay on (don't ask unless the user brings it up).

## 3. Check and save

- Accept any path the computer allows: absolute (`/Users/me/3D`, `D:\3D`), `~/...`, `%USERPROFILE%\...`.
  A bare name ("Prints") means a folder of that name inside the workspace. Turn it into a full path.
- Create the root and its six subfolders now (`OpenSCAD`, `STL`, `Layerling`, `3MF`, `Product`, `Product ZIPs`) and make sure they are
  writable; if not, say so and ask again.
- Save (JSON values; quote the path):

```
<python> <tools>/elkana_config.py set 'folders.root="/Users/me/Documents/Elkana"' folders.auto_3mf=true
```

  Windows: double quotes around the argument, forward slashes in the path
  (`"folders.root=\"C:/Users/me/Documents/Elkana\""`).

## 4. Confirm

Show the tree above with their real folder and an example design, and say whether 3MFs will be made
automatically (`structure` prints it). Existing designs stay where they are; offer to move them only if
the user asks.

## How the tools use it

- `<python> <tools>/elkana_config.py paths <name> --make`: the exact paths for a design (creates the
  folders): `scad`, `stl_dir`, `preview`, `layerling`, `threemf_dir`,
  `print_settings`, `threemf_enabled`, `product_dir`, `product_json`, `product_md`, `product_zip`. Run it at
  the start of every design and use those paths.
- `scad.py` writes STLs + preview into `stl_dir` and, when 3MFs are on, slices the 3MF with the design's
  `print_settings` file (`--material` overrides its material; `--no-3mf` to skip while iterating).
- Layerling designs: export print STLs into `stl_dir`, save the single editable project to `layerling`,
  then `<python> <tools>/make_3mf.py <name>` and `<python> <tools>/product.py <name> --assembly ... --no-images`.
- `scad.py` also prepares product info in `product_dir` (`--no-product` to skip).
  Follow `product.md` to get preview approval before CAD and package the approved images after the build.
