# Building in Layerling

Layerling is an open-source browser CAD app (github.com/henmedia/layerling) running locally at
`paths.layerling_url` (default http://127.0.0.1:3000), opened through the "Layerling" app/shortcut the
installer made. The AI drives the open editor through Layerling's MCP server (`layerling_*` tools); the user
watches every shape appear and can edit by hand afterwards. Layerling's own skill `layerling-mcp-skill`
(installed next to this one) documents every tool; read it for anything not covered here.

Free-form parts (curved, turned, lofted, swept, organic or sculpted) are shaped in Blender first and
imported into the same project; Layerling then adds the exact features. Read `blender.md`.

## Connecting

1. **Reserve one design and one editor per conversation.** Use a stable chat ID (or generate a UUID once and keep it in this chat). Run `<python> <tools>/editor_session.py claim <design> <chat-id>` before creating or opening the model. Separate names can be edited at the same time across clients. If a name belongs to another chat, use a separate variant name or wait for that edit. Release with the same arguments and `release` after saving and verifying, or on cancellation. For an abandoned reservation, verify the owning chat has stopped before releasing it.
   - For a new chat, generate a launch UUID, keep it in the chat, and call the installed `layerling_app.py new --marker <uuid>` once. It opens a uniquely marked editor and returns the project ID and editor number. An updated MCP connector also offers `layerling_new_project` with the same behavior. Keep one server and a separate window or tab per conversation. Reuse only this chat's assigned window for subsequent operations.
   - For updates, identify the exact saved project before opening it. Use `layerling_app.py new --project-id <id> --marker <uuid>` for an existing app entry; if only the canonical .lyl is available, open it into this chat's newly allocated window with an explicit editor number. Verify the resulting project and save back to the original path. Check unsaved edits before editing a file already open elsewhere.
   - Record both IDs. Pass the bound editor number on every editor operation. List editors before resuming or retrying and confirm the project ID. A focused or similarly named window may belong to another chat. After a timeout inspect connected editors and the chat's launch marker before retrying creation.
2. If the `layerling_*` tools aren't loaded in this session (the client loads MCP servers only at start, so
   right after install they aren't), use the script client instead, same tools and arguments:
   `<python> <tools>/lyl.py list_editors`, `<python> <tools>/lyl.py create_shape '{"kind":"box",...}' --editor N`,
   or `from lyl import call, use_editor` in a Python script (faster for many steps). Tell the user that
   restarting Claude Code / Codex loads the native tools.
3. Tool schemas: `layerling_shape_settings` lists every shape kind's settings with units and limits.

### Reconnecting to an open editor

The user's word that a design is open is a fact; never ask them to open or reload it again before
doing these checks yourself.

1. **Find the editor by project, never by a remembered number.** `editorNumber` changes every time
   a design is reopened or the app reloads. Record the design's `projectId` and name, and at the
   start of every session (and after any "No open Layerling editor" error) call
   `layerling_list_editors` and pick the unique entry matching the bound project and editor. If the editor number changed, confirm the same project and chat ownership before rebinding.
   In scripts use `use_editor(project_id=..., project_name=...)`, not `use_editor(number=...)`.
2. **Empty list while the app is open: the editor is asleep, not closed.** An editor only appears
   while it sends heartbeats. A minimized window, the Windows lock screen or browser background
   throttling stops them and the server drops the editor. `use_editor` already brings the app
   forward with `layerling_app.py show` and keeps looking for 60 s.
3. **Check the server yourself.** `GET <LAYERLING_URL>/api/layerling-mcp` (with the bearer token
   from `~/.elkana/layerling-token`) returns the editors it sees. If the server answers with an
   empty list, the app is connected but sleeping. If it does not answer, Layerling's server is
   down: start it with the launcher.
4. **Wake the bridge.** Open the local Layerling URL (for example `http://127.0.0.1:3000/`) in your
   own browser tool (the built-in browser pane) and create or open a design there. This
   reconnected the user's sleeping editor in practice. Then list editors again, select the user's
   design by `projectId`, and close your own tab. Do all edits in the user's design, never in a
   copy you opened.
5. **Only then ask the user,** with what you found (server status, editors seen), to click into the
   Layerling window. To stop it recurring, suggest adding the Layerling address (for example
   `127.0.0.1:3000`) to Edge's "Never put these sites to sleep" list (Settings, System and
   performance) or keeping the window unminimized while the AI works.

### New versions and copies of a design

When the user asks for another version, variant or copy of an existing design, open it in the
chat’s own editor yourself. For a source open in a different chat, open the saved source in your own dedicated editor before saving the variant. Never ask the user to open, find or switch to a design, and do
not use computer use for it.

1. Get the new design name and its paths with `elkana_config.py paths <new name> --make`.
2. In the connected editor holding the source design (found by `projectId`), call
   `layerling_save_project` with the new version's `.lyl` path (`overwrite: false`). This writes a
   copy and leaves the source design unchanged.
3. Call `layerling_open_project` with that path in the same editor. The editor switches to the new
   design. Call `layerling_list_editors`, record the new `projectId` and use it from then on.
4. Do not use `layerling_new_design_from_selection` for versions: it leaves the copy waiting in the
   app's Designs overview, where no tool can open it into the editor.
5. If the editor is asleep or missing at any step, follow "Reconnecting to an open editor" first.
   Make only one copy: before retrying a step, list the editors and check whether the new design
   already exists.

## Workflow

For revisions, use the update workflow and the relevant check, export and save steps below. Keep the
existing print and assembly plates, and update the affected geometry on both.

1. **One project and one file per design.** Name a new project with `layerling_rename_project` and save it
   to the canonical `<layerling>` path from `elkana_config.py paths <name> --make`. Use that same project
   and path for revisions, keeping the user's edits. Assembly, fit checks, print layout and retries all
   happen in the same project. When resuming, read the scene and list the plates before creating anything.
2. **Build and check the assembly.** On plate 1, build the parts in their assembled poses: import the
   Blender-shaped parts (`blender_layerling.py`, `blender.md`) and build the crisp parts around them. Add cuts and edge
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
