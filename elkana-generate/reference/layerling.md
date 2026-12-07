# Building in Layerling

Layerling is an open-source browser CAD app (github.com/henmedia/layerling) running locally at
`paths.layerling_url` (default http://127.0.0.1:3000), opened through the "Layerling" app/shortcut the
installer made. The AI drives the open editor through Layerling's MCP server (`layerling_*` tools); the user
watches every shape appear and can edit by hand afterwards. Layerling's own skill `layerling-mcp-skill`
(installed next to this one) documents every tool; read it for anything not covered here.

## Connecting

1. **Use the Layerling app.** After preview approval, call `layerling_new_project` once for a genuinely
   new design. It creates it in the open editor and returns its existing `editorNumber` and the new
   `projectId`. With multiple windows, pass the intended `editorNumber` if it is available. The
   launcher is only needed when there is no connected editor.
   Use one Layerling server and the same app launcher throughout. On Windows, the Start menu, desktop
   and MCP tool share a launcher. Windows serializes project creation across CLI and MCP processes.
   If MCP tools are unavailable, use `<python> <tools>/layerling_app.py new` once.
   For a revision, use the same project from the app's Designs list and get its editor number and project ID with `layerling_list_editors`.
   Use `layerling_app.py show` to bring the app forward. Follow `generate.md`, section 6, for revisions.
   Open the existing entry using the app's Designs list even when it is absent from the live editors.
   `layerling_open_project` imports a separate app entry. Use it only if you have confirmed that the
   verified `.lyl` is the sole copy and has no existing entry in Designs. Save changes to that same
   file and retain the resulting project ID for the rest of the conversation. If the app entry is
   uncertain, ask the user to identify or open it.
   - Pass the selected `editorNumber` to every call. Verify its project ID before editing or retrying
     after a connection loss. Ignore other editors and avoid `layerling_open_editor`, which opens a browser tab.
   - If launching times out or the project ID is still pending, check the editor list and the Designs
     list before retrying. Reuse the project if it was created.
2. If the `layerling_*` tools aren't loaded in this session (the client loads MCP servers only at start, so
   right after install they aren't), use the script client instead, same tools and arguments:
   `<python> <tools>/lyl.py list_editors`, `<python> <tools>/lyl.py create_shape '{"kind":"box",...}' --editor N`,
   or `from lyl import call, use_editor` in a Python script (faster for many steps). Tell the user that
   restarting Claude Code / Codex loads the native tools.
3. Tool schemas: `layerling_shape_settings` lists every shape kind's settings with units and limits.

## Workflow

For revisions, use the update workflow and the relevant check, export and save steps below. Keep the
existing print and assembly plates, and update the affected geometry on both.

1. **One project and one file per design.** Name a new project with `layerling_rename_project` and save it
   to the canonical `<layerling>` path from `elkana_config.py paths <name> --make`. Use that same project
   and path for revisions, keeping the user's edits. Assembly, fit checks, print layout and retries all
   happen in the same project. When resuming, read the scene and list the plates before creating anything.
2. **Build and check the assembly.** On plate 1, build the parts in their assembled poses. Add cuts and edge
   treatments and colour each part with its spool hex. Export by object ID for fit checks and product
   pictures. Use a scratch directory outside `<stl_dir>` and give each assembly STL the same basename
   as its eventual print STL. Use `check.py --fit` for overlaps in assembled and moving positions.
3. **Keep the assembled view on its own plate.** Use `layerling_build_plates` to add `Assembly (reference)`
   in this project. Use `layerling_array_objects` in row mode with `count: 2`, the assembled part IDs,
   and the difference in plate centres as `spacingX` and `spacingY` (Y is minus Layerling's z).
   Use the returned copy IDs to verify that the copies are on the reference plate with their relative
   poses and colours intact. The original IDs are the printable parts. Reuse the named plate on revisions,
   updating its geometry to match any changed print parts. Add another named reference plate only if the
   design needs another assembly view. Keep the same project ID throughout.
4. **Arrange the print plates.** Name the first plate `Print 1`. Lay the print parts flat with
   `layerling_lay_flat` and give them clearance. Add further `Print 2`, `Print 3`, etc. as needed and
   move the reference plates after the print plates with `layerling_build_plates`. Move only the print
   part IDs between print plates and verify their real bounds. Use the plate list to verify membership
   and report print and reference plates separately.
5. **Check and export only print parts.** Pass explicit print IDs to `layerling_check_print`. Export each
   part with `layerling_export_mesh` using its print plate number and ID so the export uses plate-local
   coordinates. Verify the print STLs with `check.py` and put only these STLs in `<stl_dir>`. Name each
   printed object to match its STL and keep its spool colour. Use the print STLs for `make_3mf.py <name>`
   when 3MFs are enabled. Use the assembly STLs from step 2 only for reference renders and
   `product.py <name> --assembly ... --no-images`. Package the two approved previews using `product.md`.
6. **Verify and save.** Inspect the print layout and assembled view. Select `Print 1` with
   `layerling_build_plates` (`action: "show"`, `plate: 1`) before saving the single editable project to
   `<layerling>`. Deliver that file, the print exports, the preview and product information.

## Coordinates (tested)

- `x` / `z` are the shape's centre on the plate, `elevation` its bottom. **+z is the front.** Exported STLs
  have y = −z and z = elevation.
- With `rotationX` / `rotationZ`, `elevation` is the bottom *before* turning (it turns about its centre):
  centre height = elevation + height/2. Check a rotated cutter's position by exporting it as a solid first.
- A roundedBox with `rotationX: 90` maps its height to depth, and its "top" edge fillet ends up at the **front**.
- Box `settings: {taperTopWidth, taperTopDepth}` makes trapezoid rails and dovetail grooves;
  `taperBottomWidth/Depth` the reverse; `extrudeTopOffsetZ` shifts the top face (negative = toward −z / back).
- Grouping a solid with holes cuts them; `group_objects` returns the new group's id.

## Shape recipes (tested)

- A cylinder, hirth, polygon or thread with `rotationZ: 90` lies along X with its top face pointing −X;
  with −90 it points +X.
- `teardrop` with `rotation: 90` runs along X, tip up; its elevation is the bottom of the round part.
- A polygon is stretched to its box: for a true hexagon give depth = width × 1.1547.
- `hull_objects` blends a cylinder into a foot box (hinge cheeks, barrels).
- `apply_edge_treatment` needs edge ids from `list_edges`; edge points are (x, elevation, z).
- Hinge teeth: `hirth` (teeth, toothSize, centerHoleSize). Two discs facing each other with rotationZ ±90 mesh.
- A 45° grip/undercut along an edge: a square bar (`width` = length, depth = height = d·√2) with
  `rotationX: 45`, centred on the edge, as a hole.
- Printed threads: `threadProfile: "custom", threadFlankAngle: 90` (45° flanks: no overhang). For a nut,
  group a polygon with a `threadRole: "bore"` thread (`threadClearance` 0.4, `threadChamfer` 1.0).
- Drawer catch (stop + click-shut): a sprung tongue in the housing floor (two 1 mm slots + a front slot, thinned
  to 1.6 mm from below), a 1 mm bump on it with a vertical back face (the stop) and a 45° front ramp; a channel
  under the drawer floor 0.2 mm shallower than the bump, a deeper detent at the closed position (the click),
  and a hole at the channel's end to press the bump down and take the drawer out.

- Any side profile (hooks, brackets): draw it as an SVG and `import_file` it (an extruded sketch), then set
  `height`. Lines and `A` arcs stay an exact sketch body (fillets/chamfers work); cubic Béziers come in as a
  mesh that refuses edge treatments, so build curves from arcs. `keepPagePosition: true` with one shared
  viewBox lines several profiles up. Print such parts on their side: the profile lies on the plate.
- Grooves that follow a profile's outline: `texture_surface` grooves, `projection: "cylinder"`, `axis: "z"`,
  `angle: 90` (along the outline) or `0` (across it), `inside: true`. Texture before grouping with holes;
  a back recess cut deeper than the grooves leaves a flat pad for tape.

## Gotchas

- `check_print` checks only the selection unless you pass `ids`.
- In one group, a hole cuts every solid in it, so a solid sitting inside a cavity (a bump on a floor)
  disappears. Group the body with its holes first, then group that result with the inner solid (overlap it
  0.1 mm so it unions).
- `layerling_open_group` / `close_group` edit a group's parts in place (delete details, change a fillet)
  without rebuilding; fillets applied to a whole group are lost on rebuild.
- Resetting `rotationZ` to 0 on a group doesn't always undo a turn: use `lay_flat`.
- A freshly created shape can be "not found" for a moment: wait ~0.5 s before grouping it.
- Make touching parts exactly touch, not overlap by 0.01 mm.
- If the server was restarted, bring the app forward and reload the current design. Verify the project ID before continuing.
