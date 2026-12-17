# Generate a new model

Used by `/elkana-generate`, `/elkana-generate layerling` and `/elkana-generate openscad`.
Read `design-rules.md` first. For a revision or the `update` command, start at section 6.

## 0. Preflight (quietly, before talking)

1. Load the settings: `<python> <tools>/elkana_config.py`. If the file is missing, stop and offer `install`.
   If `configured` is not true, ask the printer questions from `install.md` (step 3) together with the design
   questions. Carry the answers forward and save them after approval.
2. Folders: if no root folder is set (`elkana_config.py structure`) and this is the user's first design,
   mention once that `/elkana-generate structure` lets them choose where files go; meanwhile use the defaults.
   Filaments: `elkana_config.py filament`. If none are set, mention `/elkana-generate filament` once.
3. Check the tool that may be used:
   - OpenSCAD: `paths.openscad` exists.
   - Layerling: `paths.layerling_url` answers (curl / Invoke-WebRequest). The Layerling app starts the server
     itself. Claim the design and allocate this conversation's dedicated editor as described in `layerling.md` for both new models and revisions.
     Blender (used with Layerling, `blender.md`): `paths.blender` exists.
   If the user picked a tool that isn't installed, say so and offer `install` or the other tool.

## 1. Ask first (rule 1)

From the user's description, work out what you don't know, and ask it in one round (up to 4 questions with
a question tool; group small ones). Every question gets a recommended default so the user can say "defaults".
Typical questions:

- **Key sizes**: the outside size, or what it must fit/hold (measure the object: phone, rail, bottle ...).
  Ask for the real measurement of anything it attaches to.
- **Use and load**: what it holds, how heavy, indoors/outdoors/heat (car, dishwasher → PETG/ASA).
- **Moving parts and fits**: hinges, lids, drawers, threads, snaps, stacking.
- **Style**: e.g. minimal/modern, rounded/soft, technical, decorative; any text or logo.
- **Material**: from the user's materials (settings), with a recommendation and why.
- **Colours**: suggest the palette from rule 5, naming the parts or printable features that receive each colour and why.
- **Tool** (only for plain `/elkana-generate`): OpenSCAD or Layerling, with a recommendation:
  - *OpenSCAD* (recommend for mechanical parts: fits, moving parts, threads, exact dimensions, things they'll
    resize later): fully parametric, every size is a slider, the AI checks fits automatically. Cheaper in AI
    usage (one script instead of many tool calls).
  - *Layerling + Blender* (recommend for shape-based designs, anything with curved, flowing, organic or
    sculpted forms, and designs they want to edit by hand afterwards, like in Tinkercad): Blender shapes the
    free-form parts and Layerling adds the exact features, shape by shape in the Layerling editor; they watch
    both, then push, drag and round edges themselves. Costs more AI usage (each shape is a separate step).

If the description is already complete, still confirm the important assumptions (size, material, colours,
tool) in one short round. Then wait for the answers. When they arrive, continue to the preview step.

## 2. Preview for approval

Before previewing, apply the one-piece and printed-joinery rules in `design-rules.md`. If a body needs a
split, explain why and show how the printed joint assembles. Call out any needed drawer or wall-mount hardware.
For connectors, closures, or moving parts, apply `mechanical.md` and agree on the assembly path,
retention, and finger access before preview approval.
After clarifying the brief, follow the preview workflow in `product.md`. Show the two realistic images
and ask the user to approve the design or request changes. End the turn at this point. Keep the brief,
two image paths, and the existing design identity for updates in the conversation so the next turn
can resume cleanly. Before approval, keep project lookup and inspection read-only. Wait to create
project directories, open a new CAD design, edit geometry, write settings, export or slice.

### After the user approves, plan the build

On approval, resume with the approved brief and the same two files. For a revision, resume at section 6,
step 3, using its existing paths.

Describe the parts and how they fit together, each part's print orientation, where supports are needed and
why, the joint or mechanism, and the filament-saving idea. For Layerling, also say per part what Blender
shapes and what Layerling adds (`blender.md`). Name the design (`snake_case_name`) and get its folders:
`<python> <tools>/elkana_config.py paths <name> --make` → `scad`, `stl_dir`, `preview`, `layerling`,
`threemf_dir`, `print_settings`, `threemf_enabled`, `product_dir`, `product_json`, `product_zip`.
Use exactly these paths for every file. If the source path already belongs to a design, resolve
whether to update it or create a separate design before building. Then write the design's print settings
to `print_settings` (`print-settings.md`, rule 8) and mention the main ones in the plan (e.g. "PETG, 0.20 mm, 3 walls, 15 %
gyroid, no supports"). Also write the product text to `product_json` (`product.md`, rule 10: title,
description, category, other materials, care); mention the title and category in the plan.

## 3. Build where the user can watch

- OpenSCAD → follow `openscad.md`.
- Layerling → follow `layerling.md`, with the free-form parts shaped in Blender first (`blender.md`).

Build in visible steps: main body first, then cuts/holes, then details and edge rounding, saving as you go.

## 4. Check (design-rules.md, "Verify")

Run the checks, fix what fails, and review the technical CAD preview privately.
For mechanical parts, verify the final exported parts and slicer project against `mechanical.md`. Check that the model
matches the approved concept. If a functional or printability constraint materially changes what was
approved, explain the change and get approval before proceeding with that change.

## 5. Deliver

1. Files, in the user's folders (from `paths`):
   - `<stl_dir>/<part>.stl`, one per part, in print orientation, and `<stl_dir>/preview.png` (the assembly
     in its colours plus the print layout)
   - the source, either `<scad>` or one `<layerling>` project with print plates first and assembly reference plates after them
   - `<print_settings>`, and when `threemf_enabled`: `<threemf_dir>/<name>_<MATERIAL>.3mf`, sliced with those
     settings and ready to print (`scad.py` makes it; for Layerling run `make_3mf.py <name>`). Report its
     print time, grams and plates from the slicer output, and any slicer warning with what it means.
   - the product info in `<product_dir>` (product.md, product.json and images) and the archive at
     `<product_zip>`, packaged using `product.md`.
2. Send or link the print files and product ZIP. The two images already shown for approval are the
   product images. Link them if needed and share the technical CAD preview only on request.
3. Report, short:
   - what it is and how it works (fits, mechanism, how to assemble)
   - each part: orientation, supports (none, or where and why), colour
   - print plates: how many and what's on each. List any assembly reference plates separately.
   - filament: volume/grams and the saving versus solid; print time if sliced
   - print settings: each one with its short reason (they're already in the 3MF)
   - product: title, category, size, print time, grams, pictures, other materials needed (one line)
   - anything uncertain (clearances not yet tested, a snap fit to try first)
   - which parts Blender shaped (live or headless) and which features Layerling added
   - how to change it: which slider/parameter (OpenSCAD), which object (Layerling) or the Blender model
     script (`<layerling_dir>/source/blender/<name>_model.py`) for a shaped part

## 6. Update an existing design

Use this workflow automatically for revisions to a design made earlier in the current conversation,
including plain requests like "make the lid 3 mm taller." From a new chat, use
`$elkana-generate update desk_hook make the opening 22 mm` or give the full `.scad` or `.lyl` path.
`update` by itself asks for the design and changes that are missing.

1. **Identify the source before writing.** In the same chat, use the design identity already established
   there, including the canonical source path, original output paths and Layerling project ID when
   available. From a new chat, resolve the supplied name or path against the configured design folders,
   legacy workspace and, for Layerling, the app's Designs list. Use `elkana_config.py paths <name>`
   without `--make` to look up candidates. Check that the source actually exists, and use the original
   locations if the configured root has since changed. If the target is missing or several sources could
   match, ask for the exact design. Avoid picking by recency or the currently open editor alone.
2. **Preview the proposed update.** Clarify the changes and apply the one-piece and printed-joinery
   rules in `design-rules.md`. For mechanical revisions, apply `mechanical.md` from the brief through
   final export checks. Use the current design as a read-only reference and show the two realistic previews of the updated design. Follow section 2 and
   `product.md`. Wait for explicit approval before editing the existing project or its outputs.
3. **Edit the existing source in the original tool.** Read the current source first and preserve hand edits
   outside the requested change. In OpenSCAD, edit the same `.scad` file and retain its Customizer
   parameters. In Layerling, open the matching entry from Designs, verify its project ID and edit the
   existing objects and plates. Change a Blender-shaped part in its model script and swap it in
   (`blender.md`, "Revisions"). Section “Connecting” in `layerling.md` covers a closed editor. Save back
   to the verified original `.lyl` path. An in-place update keeps one design name and one source file.
   Use scratch space for any temporary validation.
4. **Rebuild affected outputs at their original paths.** Apply the checks for the changes and refresh the
   affected STLs, preview, configured 3MF and product data. Preserve existing output names and settings
   wherever they still apply. Keep removed parts' old STLs out of the new slice and product package,
   and retire obsolete files only once they are verified as derived outputs for this design and the
   replacement has passed checks. Replace the product images and ZIP using the approved update
   previews. Use the existing image filenames and the `product_zip` path in the dedicated ZIP folder.
5. **Confirm the update.** Verify that the updated source and affected files are at their original paths.
   For Layerling, verify the same project ID and the print and assembly plates. Report what changed and
   link the original source and rebuilt outputs. Use that same design as the target for the next
   follow-up in the chat.
