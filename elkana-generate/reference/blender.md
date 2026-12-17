# Blender with Layerling (the `layerling` route)

Every model built in Layerling (`layerling`, plain `/elkana-generate` when Layerling is chosen, `regenerate`
and Layerling `update`s) is made by **Blender and Layerling together**, for any kind of object: household
items, organisers, holders, décor, gifts, toys, tools, figures, replacement parts. Clickers have their own
Blender route in `recipes/clicker.md`.

- **Blender shapes the free-form parts:** curved or flowing bodies, turned profiles (vases, cups, knobs,
  lamp shades), lofts that morph from one outline into another, swept tubes (hooks, handles, frames),
  ergonomic grips, soft pebble-like forms, sculpted characters and figures, twists, flutes, ribs and relief,
  soft rounded edges on curved outlines, organic transitions between parts.
- **Layerling makes everything with an exact size, and finishes the design:** footprints and walls that
  must fit something, holes, screw and magnet pockets, threads, slots, hinges, snaps, lids, drawers,
  mating faces, dovetails, text and labels, cut-outs for filament saving, the plates, print checks, STLs and
  the 3MF. Crisp parts (boxes, plates, brackets) stay Layerling shapes too, so the user can still push and
  round them by hand.

Blender never models exact functional features, and Layerling never fakes a free-form surface with stacked
boxes. A part can be both: a Blender body with Layerling holes, threads and text grouped into it.

## Decide per part, and say it in the plan

When planning the build (`generate.md`, section 2, after approval), list each part with where it is made:
"vase body: Blender (twisted fluted lathe) + Layerling (drain hole, saucer fit)", "wall bracket: Layerling".
Use Blender for every part or feature in the list above; it is how the design gets a form Layerling alone
can't make. A design with no free-form part at all (a plain box, a flat bracket, a gridfinity bin) is built
in Layerling only: say so in one line in the plan ("all crisp geometry, Blender not needed"). Never skip
Blender to save time or tool calls. If Blender isn't set up (`paths.blender` missing), say so and offer the
`install` step instead of flattening the design.

## Model in Blender while the user watches

1. Tell the user in one line that Blender will open and they can watch the shaped parts being made.
2. `<python> <tools>/blender_live.py --check` (opens Blender if needed and checks the live link). Don't
   decide from the chat's tool list whether Blender is connected; the script needs none of those tools.
3. Write the model script to `<layerling_dir>/source/blender/<name>_model.py` (`<layerling_dir>` is the
   folder of the design's `.lyl` from `elkana_config.py paths <name> --make`) and run it in the open
   Blender: `<python> <tools>/blender_live.py <that script>`. Keep the script: revisions edit and re-run it.
   When the Blender connector's tools are loaded, use its `look` to check the viewport as well.
4. Only if `blender_live.py` exits with code 3 (Blender can't be opened or reached) run the script headless,
   `<blender> -b --factory-startup --python <script>`, and tell the user right away there is no live view.

```python
import sys; sys.path.insert(0, '<tools>'); import importlib, blender_model as bm; importlib.reload(bm)
bm.setup('Twist Planter', palette=['#F8F4E9', '#579051'])        # mm scene, Model Parts / Guides, bed outline
bm.guide_cylinder('nursery pot 90 dia', 45, 85, (0, 0, 6))      # what it must hold or fit, as wire guides
prof = bm.fillet([(0, 0), (52, 0), (62, 70), (56, 110), (53, 110), (59, 70), (49, 3), (0, 3)], [0, 3, 0, 1.2, 1.2, 0, 0, 0])
body = bm.lathe('planter body', 0, prof)                        # turned solid from a closed (r, z) profile
bm.flutes(body, 14, 1.8); bm.twist(body, 45)
bm.snapshot('<layerling_dir>/source/blender/twist_planter_iso.png', 'iso')
bm.export('<layerling_dir>/source/blender/twist_planter', blend='<layerling_dir>/source/blender/twist_planter.blend')
```

- **Frame = Layerling's frame:** 1 unit = 1 mm, bed at z = 0, z up (Layerling's elevation), front -y
  (Layerling's +z), x the same. Model each part where it sits in the assembled design; it arrives in
  Layerling at that spot, so Layerling's holes and fits line up with it.
- **Forms** (`blender_model.py`, `bm`):
  - `lathe` turns a profile;
  - `extrude` lifts any outline with soft rounded top/bottom edges;
  - `loft` skins between sections (along x, y or z);
  - `sweep` runs a round tube along a smooth path, optionally tapering;
  - `blob` blends spheres and ellipsoids for organic forms.

  Outline helpers: `ellipse`, `superellipse` (squircle), `rounded_rect`, `fillet` (round any corner of a
  polyline), `resample`. Any bpy modelling also works (modifiers, curves, geometry nodes); tag each
  finished object with `bm.part(obj, name, slot)`.
- **Shaping:**
  - `soften` (subdivision) for a smooth form from a coarse cage;
  - `bevel` for soft edges;
  - `shell` hollows to a wall thickness;
  - `twist` and `flutes`;
  - `brush` for sculpt strokes (inflate, grab, flatten, smooth);
  - `mirror_x`;
  - `union` / `cut` for free-form booleans;
  - `remesh` fuses overlapping pieces into one closed surface, followed by `decimate`.
- **Colour details on a free-form surface** (lapels, eyes, labels, stripes): `bm.inlay(body, name, slot,
  outline, depth=1.0, raised=.4, axis='y', side=-1)` copies the visible patch of the body's surface inside the
  outline (seen along `axis` from `side`) and thickens it into a piece that sinks `depth` into the body and
  stands `raised` above it. It does **not** cut the body: cutting a body by a piece that shares its surface
  leaves open edges in Blender. The colour split is done in Layerling (`--subtract`, below), whose booleans
  are exact. `bm.box(name, size, center)` makes a cutter; `bm.cut(obj, cutter, keep=True)` keeps the cutter
  for a second cut. Every part needs its own name: `export` refuses two parts with the same name, because
  their STL files would overwrite each other.
- **Press only the face you mean:** pass `facing=(0, 0, 1)` to a `brush` stroke on a top surface when the
  part is thinner than the brush radius, or the underside is pushed up off the bed too.
- **Guides** (`guide_box`, `guide_cylinder`) show what the part must hold, fit or clear (a soap bar, a phone,
  a shelf gap); the print bed outline is added by `setup`. Guides are never exported.
- **Printability still applies** (`design-rules.md`): walls at least 3 lines (about 1.2 mm at 0.4), overhangs
  under about 50° or planned supports, a flat face to print on. `export` reports each part's flat bed
  contact (`flat on bed … mm2`); a part that prints on that face needs a real flat area there. If not, give it
  a flat base in Blender (`cut` with a box) or plan the print face and supports before importing.
- Look at the snapshot (and the viewport through `look`) before exporting. `export` writes one closed STL
  per part and `manifest.json` with size, volume, triangles and problems. **Every part must come back `ok`**:
  open or non-manifold edges → `remesh`; more than 300,000 triangles → `decimate` (Layerling gets slow and
  its cuts fail on heavy meshes).

## Bring the parts into Layerling and finish there

1. In the design's own editor (bound as in `layerling.md`, "Connecting"):
   `<python> <tools>/blender_layerling.py <...>/manifest.json --project-id <id> [--plate N]`
   It imports each part at its modelled position, named and in its palette colour, and prints the object IDs.
   For multicolour parts add `--subtract "BODY:PIECE,PIECE"` (once per body): each colour piece is
   imported a second time as a hole and cut out of the body, so the body and its pieces touch without
   overlapping and slice as clean AMS volumes. Then group each colour's pieces into one object per colour
   (`group_objects`), so every colour exports as one STL.
2. Add the exact features in Layerling: holes and pockets as hole shapes grouped with the Blender part,
   threads, hinges, fits, mating parts built around the imported body, text, extra crisp parts. Layerling
   cuts imported meshes cleanly (tested: an 8 mm hole and a 6 × 20 mm slot through a sculpted dish came out
   exact and watertight). Measure fits on the exported parts with `check.py --fit` as usual.
3. Imported parts are meshes: the user can move, scale, colour and cut them in Layerling, but Layerling's
   edge rounding and face pushing don't work on them. Do soft edges in Blender, crisp edits in Layerling.
4. Then the normal Layerling workflow: assembly reference plate, print plates, `lay_flat`, `check_print`,
   STL export, 3MF, product photos.

   A part made of two prints in different materials (a PLA head on a PETG body: they don't bond) joins with
   a keyed peg: a D-shaped peg on one part and a matching D socket in the other, 0.15 mm per side for a
   press fit, so the head can't turn. Slice each print as its own AMS 3MF with the `clicker_slice`
   helpers (`write_source` + `Slicer`), one multi-volume object per print. A small print gets
   `wipe_tower_x`/`wipe_tower_y` inside the bed, or the slicer can place the prime tower outside it. Keep
   supports in one colour: supports in a second colour add a colour change on nearly every layer.
   In product.json list each print as a row of `print.orders` with `orders_columns` (e.g.
   `["Print", "Filament"]`) and give the total in `single_order` (grams, hours) with `single_order_label`.

## Revisions to a Blender part

Edit `<layerling_dir>/source/blender/<name>_model.py`, re-run it with `blender_live.py`, then
`blender_layerling.py <manifest> --project-id <id> --only <part> --replace`. A plain imported part is
replaced; a part already grouped with Layerling holes, fits or text is swapped inside that group and keeps
them (fillets applied to the whole group must be re-applied). A part's name must stay the same between
runs for this. Changes to exact features are made in Layerling as before.

## Deliver

Keep `<layerling_dir>/source/blender/` (the model script, the `.blend` and the exported parts) with the
design: it is the editable source of the shaped parts, next to the `.lyl`. In the final report, say which
parts were shaped in Blender (live or headless) and which features Layerling added.
