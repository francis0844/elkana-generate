# Regenerate from an STL or 3MF

Use `regenerate <reference.stl or reference.3mf> [brief]` with an attachment or local path. This command creates a new design. An explicit regenerate request takes precedence over the same-chat update shortcut.

## Turn the reference into a design brief

Inspect the source read-only. For STL, inspect the mesh bounds and connected shells. STL units are implicit, so confirm scale if a fit-critical measurement is ambiguous. For 3MF, inspect the model units, build items, component transforms and printable objects. Keep plate layouts distinct from assembled dimensions. If the file is missing, unreadable or contains only sliced toolpaths, ask for a geometry-bearing export.

Describe the job the product does, who uses it and any dimensions that matter for compatibility. Carry forward the user's requirements and the interfaces needed for fit. Treat the reference's silhouette, proportions, layout and construction as open design decisions.

When a reference mechanism suits the brief, recreate its moving parts as editable Layerling geometry. Preserve the relationships that make it work, such as a hinge's pivot axis, mating profiles, stop angle and retention. Design the surrounding body, layout and user-facing features independently. For example, a new flip-down organizer can use the reference hinge and opening stop while giving the bin a different shape, mounting layout and finger grip.

Follow `../reference/mechanical.md` to check the rebuilt mechanism in its new housing. Measure the reference clearances, adapt them to the printer and material where needed, and check assembly access, retention and interference throughout the full travel. Identify which fits still need a physical test.

Propose an original concept in a sentence: explain how its form and arrangement serve that job. Suggest useful features within that concept and proceed with the chosen direction directly in Layerling. For example, a reference tray that stores remotes flat might inspire a stepped upright dock with open-front cradles that expose each remote's controls. If the user needs flat storage, develop a different concept within that constraint.

## Build in live Layerling

Follow `../reference/layerling.md` to create one editable project under a fresh design name. Start with an empty scene and construct the new product from editable geometry. Use the input only for inspection, measurement and comparison. Keep its mesh, embedded thumbnails and slicer settings out of the deliverables. Before export, compare the assembled views and name the defining design decision visible in the new product. If it still reads as the reference with local edits or added accessories, revisit the overall form, layout or construction while preserving the required fits. Skip AI image generation and the concept-preview approval step. Let the user watch the design take shape in the editor.

Apply the standard design, mechanical and print checks to the new model. Save the editable project, export the print-oriented STLs and produce the configured 3MF from the new print plates. Use the new assembly and slice for dimensions, print time and filament usage.

## Package the finished product

Write the usual listing data from `../reference/product.md`. Export the finished parts in assembled positions to a scratch directory with the same basenames as the print STLs. Run:

```
<python> <tools>/product.py <name> --assembly <assembled-STL-paths...> --references
<python> <tools>/product.py <name> --photos <product-dir>/.photo-reference/hero.png <product-dir>/.photo-reference/angle.png
```

Between the two commands, inspect both CAD renders against the finished model. Show the whole assembly in the first and a useful feature from another angle in the second. If a material detail is lost in the STL render, capture the colored Layerling assembly from those angles and pass those images to `--photos`. Verify the final product ZIP opens, contains both distinct images, and includes the matching product.md and product.json with dimensions, category, hardware and print estimates. Identify the images as CAD renders in the handoff.
