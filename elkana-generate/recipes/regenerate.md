# Regenerate from an STL or 3MF

Use `regenerate <reference.stl or reference.3mf> [brief]` with an attachment or local path. This command creates a new design. An explicit regenerate request takes precedence over the same-chat update shortcut.

## Read the reference and choose improvements

Inspect the source read-only. For STL, inspect the mesh bounds and connected shells. STL units are implicit, so confirm scale if a fit-critical measurement is ambiguous. For 3MF, inspect the model units, build items, component transforms and printable objects. Keep plate layouts distinct from assembled dimensions. If the file is missing, unreadable or contains only sliced toolpaths, ask for a geometry-bearing export.

Summarize what the object does and which measured interfaces must fit. Suggest a few concrete changes tied to the reference and the user's brief, such as improved finger access, a stronger joint or a useful new feature. Say which changes you are building and proceed directly unless an unresolved functional requirement needs the user's decision.

## Build in live Layerling

Follow `../reference/layerling.md` to create one editable project under a fresh design name. Build the chosen features from new geometry. Use the input only for inspection, measurement and comparison. Keep its mesh, embedded thumbnails and slicer settings out of the deliverables. Give the new design its own form, structure or function beyond changes to color or scale. Skip AI image generation and the concept-preview approval step. Let the user watch the design take shape in the editor.

Apply the standard design, mechanical and print checks to the new model. Save the editable project, export the print-oriented STLs and produce the configured 3MF from the new print plates. Use the new assembly and slice for dimensions, print time and filament usage.

## Package the finished product

Write the usual listing data from `../reference/product.md`. Export the finished parts in assembled positions to a scratch directory with the same basenames as the print STLs. Run:

```
<python> <tools>/product.py <name> --assembly <assembled-STL-paths...> --references
<python> <tools>/product.py <name> --photos <product-dir>/.photo-reference/hero.png <product-dir>/.photo-reference/angle.png
```

Between the two commands, inspect both CAD renders against the finished model. Show the whole assembly in the first and a useful feature from another angle in the second. If a material detail is lost in the STL render, capture the colored Layerling assembly from those angles and pass those images to `--photos`. Verify the final product ZIP opens, contains both distinct images, and includes the matching product.md and product.json with dimensions, category, hardware and print estimates. Identify the images as CAD renders in the handoff.
