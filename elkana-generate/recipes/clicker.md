# 3D keychain clickers

Use this recipe for `clicker [brief]`. It makes one clicker, or a bulk collection of them. Each one is a
cute, sculpted keychain charm that clicks with a real MX-style switch: a **fixed sculpted base** (the
body, with the switch seat and keyring eyelet) and a **moving sculpted cap** (the head, lid or top) that
presses onto the switch stem. Both parts print in one piece each with AMS colours. Nothing is glued.

The mechanics never change from one clicker to the next. Only the sculpt and the size change.
`<tools>/clicker_kit.py` holds them and every design uses it. Never redraw the switch seat, cross socket,
travel clearance or eyelet by hand.

Start directly. No concept previews: once the brief is clear, sculpt in Blender, build and show the result in Layerling.
This recipe has no pricing or catalog step. Product photos and the ZIP are made as usual (see the end).

## 1. Brief

Read `../reference/design-rules.md` and the user's filaments (`<python> <tools>/elkana_config.py filament`).
Ask only what is missing, in one round with recommended defaults:

- **What**: one subject ("a frog"), or a bulk count and theme ("20 cute animals", "50 mixed: animals,
  characters, everyday things"). For bulk, propose category names and design names in the build message.
  Don't wait for approval.
- **Size**: default 38–45 mm along the longest side, keyring eyelet included. 45 mm is the maximum.
- **Material**: default PETG. Use only spools of that material from the user's filaments.
- Hardware is the same for every clicker: one MX-style (Cherry-type) switch, plus a keyring (split ring
  and chain). There is no separate keycap, because the sculpted cap is the keycap.

## 2. Design rules (from the clickers the user approved)

**Look and creativity**
- Cute and playful for kids, girls, boys and adults: chubby proportions, a big head on a small body, soft
  rounded forms, simple happy faces (dot eyes, small smile, blush), bright clear colour blocks.
- **Truly 3D**, sculpted in the round. Never a flat plaque with a picture on it, and never a plain box or
  cylinder base unless the subject is that shape (toaster, camera, jar).
- **The base is shaped like the subject**: a body, outfit, pot, cup or vehicle hull. The cap is the
  natural moving part: a head, lid, hat, bun top or dome. Each design in a collection needs its own
  silhouette, so don't just recolour one body.
- Bulk mixes: animals, characters (original ones only, no copyrighted characters), food and everyday
  things that can be made cute. No Christmas or other seasonal decor unless asked.
- Name every design with a short, cute title ("Pleated Bao", "Reed Capybara").

**Vary the clicker type: the button belongs to the object**
The user rejected collections where every design is the same "round base + head cap". The press must be
the part of the object that would move or invite a poke, on a body shaped freely for that object. Mix
these types in every collection (no type more than about a third of it):

| Type | What you press | Examples |
|---|---|---|
| Character head | The head on a body | animals, people, monsters |
| Object-in-holder | The thing pushed back into its holder | toast in a toaster, lava in a volcano, a dragon in its egg |
| One-of-many | One item among fixed copies | one donut in a box, one egg in a carton, one paw bean |
| Shell or back | The shell, roof or back on a body | snail shell, turtle shell, house roof |
| Food stack | The top layer | burger bun, nigiri fish, cake slice, sandwich |
| Front-press | A big button, face or door on the top of a body lying flat | game pad, washing machine door, cat face, phone screen |
| Flower or centre | The middle of something radial | flower centre, cupcake top, ice cream scoop in a cone |

- The base can be any shape the object needs: a toaster box, a mountain, a rice block, a long snail body,
  a flat controller. The switch need not be in the middle of the body (`k.eyelet_x`, off-centre
  bodies such as the donut box with its fixed mini donut next to the press).
- **Front-press designs** are modelled lying on their backs: the face, door or button points up (+z) and
  the art is drawn in the (x, y) plan. Set `view='top'` on the inlays and on the design so the renders
  look from above.
- Add play details that make sense for the object: a toaster lever, sesame seeds, sprinkles, toe beans,
  water and a sock behind a washer door, drips on lava.

**Shape limits for free-form clickers (from the kit)**
- The cap needs at least about 11.3 mm radius at its skirt (z 0) and 21.8 mm width wherever it covers the
  kit's internal cone (z 0–7.5); thinner caps show the cone. Keep the cap's ceiling at z ≥ 8.2.
- The base always gets a liner collar to z 17.35 around the cap. A cap that is wide low down (below about
  cap z 5.4 for a 17.4 mm base) makes that collar grow, so widen the cap only above that height, with a
  narrower neck below (the nigiri's white rice neck under the fish).
- Anything below a wide cap overhang needs at least 4 mm of gap for the press travel.
- Longest side 30–45 mm including the eyelet. Move the eyelet to the back or front
  (`k.eyelet_side = 'back'` / `'front'`, `k.eyelet_x`) when the sides are busy. It takes the colour of
  the base part it touches most.
- Keep the base at most about 26 mm tall: taller bases fail Bambu's by-object "too tall" check in single
  orders (an open donut-box lid at 34 mm did).
- A collection where each design has its own palette gets one plate per design (`category = title`).

**Colour and AMS (up to 3 colours, fewest filament changes)**
- At most **3 colours per clicker**. In bulk, every clicker on one plate shares the **same 3-spool
  palette**, so the AMS is loaded once per plate. Pick only from the user's filaments in the chosen
  material, and use their real hex values.
- Slot 1 (palette[0]) is the main body colour and carries most of the volume. Slots 2 and 3 are accents.
- **Keep the base one colour where possible** and put the colour detail on the cap. Single orders print
  by object, base first, so a one-colour base costs no filament changes.
- **No raised side details.** Colour art must be flush, as an inlay or a shallow surface skin, never a
  bump standing out from the side. Raised side features look wrong from the side, and each colour band
  that climbs the height adds AMS changes on every layer.
- **Keep every model fully 3D.** Never flatten a face or cut a flat plane into the cap so it can print
  face-down: the user rejected that look. Caps stay rounded and print upright. Cut AMS changes only in
  ways that don't change the look.
- **Keep the face compact in height.** Eyes, mouth and blush sit close together on the curved front. Each
  layer that holds a second colour costs changes, so a face 6 mm tall costs about half as much as one
  12 mm tall.
- Put accents of the same colour in the same height band, and reuse a colour that is already on that
  layer (eyes and mouth share the line colour). Avoid scattered dots at many heights.
- Merge tiny accents into a neighbouring colour when they don't add to the cuteness, for example a
  lighter belly patch that nobody sees. Never cut a feature that makes the design cute just to save
  changes.
- The smallest colour feature is 1.0 mm wide (strokes) or 1.2 mm across (dots), so it holds on a 0.4 mm
  nozzle.
- Colour pieces must be welded into the part (the kit's `weld` does this): no loose fragments and no
  pieces to glue on.

**Mechanics (fixed: from `clicker_kit.py`)**

| Feature | Value |
|---|---|
| Switch plate seat (clip opening) | 13.93 × 13.93 mm, sharp corners, z 8.28–10.00 |
| Lower pocket (housing and pins) | 15.61 × 15.55 mm, r 1.9, z 1.88–7.80, 45° lead-in chamfer to 8.28 |
| Keycap guide recess | 20.30 mm square, r 1.3, from z 10.00 |
| Cap cross socket | plus shape 4.04 mm across, 1.19 mm arms, 7.30 mm deep, in a 5.51 mm stem post |
| Cap skirt cavity | 15.72 mm square, r 1.5, tapering to 13.10 at 7.2 mm |
| Cap rest height / travel | skirt 16.2 mm above the bed; 4.0 mm press stroke |
| Running clearance | 0.78 mm around the cap's swept outline, cut through every fixed detail |
| Keyring hole | 4.5 mm through a 5.6 mm tall eyelet on the base (wall ≥ 2 mm) |

The kit also closes the switch housing under decorative feet and adds a continuous liner wall around
the guide (so the rim never breaks open). These values were measured from the user's reference clicker
and printed in PETG across 90 designs. Change them only if the user supplies a different switch.

## 3. Sculpt in Blender (every design, single or bulk)

Blender makes the **look**: the outer sculpt of the base and the cap, one object per colour piece.
`clicker_kit.py` still makes the **mechanics** and runs every check (section 4). Never model the switch
pocket, socket, liner or eyelet in Blender. `<tools>/blender_clicker.py` (`bc`) is the bridge.

**Every clicker is sculpted in Blender, and the user watches it live.** This holds for one design and for
a batch of 50 alike; there is no bulk shortcut. Before the first design, in this order:

1. Tell the user in one line that Blender will open and they can watch each clicker being sculpted.
2. Start it and check the live link: `<python> <tools>/blender_live.py --check`. It opens Blender when it
   isn't running and waits for the MCP add-on. Don't decide from the tool list whether Blender is connected:
   apps often load the Blender connector's tools only on demand (in Claude Code, ToolSearch
   `select:mcp__blender__execute_blender_code,mcp__blender__look`), and `blender_live.py` needs none of them.
3. Run each design's sculpt **in the open Blender**: `<python> <tools>/blender_live.py
   <layerling_dir>/source/blender/<slug>_sculpt.py`. `bc.part` redraws as each piece arrives and
   `bc.export` leaves the finished clicker framed, so the user sees every design. For a batch, run the
   designs one after another (one script each, or one per category), never all at once in the background.
   When the Blender connector's tools are loaded, also use its `look` to check the viewport.
4. Only if `blender_live.py` exits with code 3 (Blender can't be opened or reached) run the same script
   headless, `<blender> -b --factory-startup --python <script>`, and tell the user right away that there
   is no live view this time and why. (`<blender>` is `paths.blender` in the settings.)

Keep each design's sculpt code in its file, so a revision can re-run it. The manifest records whether a
sculpt ran live, and every build record carries `sculpt` ('blender live', 'blender headless' or 'kit: …');
report it per design at the end.

```python
import sys; sys.path.insert(0, '<tools>'); import importlib, blender_clicker as bc; importlib.reload(bc)
bc.setup('Lily Frog', palette=PAL)          # mm scene, Base / Cap / Guides collections, limit guides
body = bc.blob('body', 'base', 0, [(0, 0, 8.5, 15, 14, 9.5), (-8, -9, 2.2, 4.5, 4, 2.4), (8, -9, 2.2, 4.5, 4, 2.4)])
head = bc.blob('head', 'cap', 0, [(0, 0, 22, 13.2, 12.2, 7.5), (-6, -1.5, 28.3, 4.2), (6, -1.5, 28.3, 4.2)])
bc.brush(head, (0, -13, 21), 6, -0.5)       # sculpt strokes as code: inflate, grab, flatten, smooth
bc.snapshot('<...>/<slug>_front.png', 'front'); bc.snapshot('<...>/<slug>_side.png', 'side')
bc.export('<layerling_dir>/source/blender/<slug>', blend='<layerling_dir>/source/blender/<slug>.blend')
```

- Same frame as the kit: 1 unit = 1 mm, base on the bed at z 0, front facing -y, switch on x = y = 0.
  **Sculpt the cap where it sits assembled** (skirt at z 16.2); `export` moves it to the kit's cap frame.
- The wire objects in "Clicker Guides" show the fixed limits: switch housing, cap skirt (r 11.3) at rest
  and pressed, the inner cone the cap must cover, the cap ceiling, base height 26 mm and the 45 mm
  keychain square. Keep the sculpt within them; the section 2 shape limits still apply.
- Build forms from `bc.blob` (blended metaball ellipsoids; radii come out as given), shape them with
  `bc.brush`, `bc.mirror_x` and `bc.relax`, or use any bpy modelling (primitives, modifiers, curves,
  geometry nodes). Tag every finished piece with `bc.part(obj, 'base' | 'cap', slot)`, and finish
  anything built from several overlapping meshes with `bc.remesh(obj, .25, smooth=4)` so it is one
  closed surface. Later pieces paint over earlier ones where they overlap.
- Colour pieces from Blender follow the section 2 colour rules: a second-colour piece sits flush inside
  the body (belly patch, shell spiral), never a bump on the side. **Faces, blush and other thin art stay
  kit inlays** (`k.inlay`, after `add_blender`), because they must be flush and at least 1.0 mm wide.
- Look at the front and side snapshots before exporting (through the MCP, also its viewport capture).
  `export` writes one STL per piece and `manifest.json`, and lists problems per piece (open edges,
  inside out). Every piece must come back `ok`.
- **Keep it light: at most 200,000 triangles per base or cap** (`export` flags more). Voxel remeshing
  makes millions of triangles; Layerling then shows a multicolour cap in one colour and the face
  disappears. Finish every remeshed piece with `bc.decimate(obj, ratio)` (about .3 for a body, .07–.12
  for thin petals); it keeps the shape and retries with more triangles if the mesh would pinch.
- **Thin sheets (petals, leaves, frills) stay separate pieces**, each solidified and remeshed on its own;
  the kit unions them exactly. One remesh of many overlapping sheets leaves open edges. Use Solidify with
  `use_even_offset=False`: even offset throws long spikes from pointed or pinked tips.
- **Order of pieces sets colours.** The first piece added to `k.base` / `k.cap` colours the switch housing
  and stem socket, and a later piece paints over an earlier one. Add the main body first (the sculpt, or the
  holder) and thin bands, rims and trims after it, or thin slivers of a second colour run through every layer
  (twice the AMS changes, far more purge). When you swap kit shapes for a sculpt, keep the old order.
- **Faces are checked when they are inlaid.** `k.inlay` reports a problem when the art lands on a thin
  piece facing it (a petal, frill or ear) with the body behind: the art's edge would tear there.
  `build` lists it under problems; fix it before importing.
- **A face peeking out of petals:** lay out every ring that leaves the face window from the front (half
  a petal step either side of -y), so the window is mirror-symmetric around the face on x = 0. Press the
  face onto the head only, `k.inlay(k.cap, slot, art, onto=mesh('<head>.stl'))`, and keep the art at
  least 0.4 mm clear of petals in front of it; otherwise the art follows the petals and its edge tears.

**Kit-only is the exception, decided per design and said out loud.** Use the kit's own shapes (section 4)
for a whole design only when it is all crisp geometry with no character, animal, food curve or face
form (a soda crate, a brick, a game pad), and mark it in the build: `k.kit_only = 'all crisp geometry:
soda crate'`. List those designs in the plan you show the user before building. A character on a crisp
object (a bear in a crate) is sculpted: the crate may stay kit geometry, the bear is a Blender piece.
Reusing an earlier collection's kit designs is never a reason. When Blender is set up, `build` reports
any design with neither a Blender manifest nor `kit_only` as a problem. If Blender isn't set up at all,
stop and offer the `install` step instead of falling back to the kit.

## 4. Build (one script per design or collection)

With a Blender sculpt, the build script starts each design from the manifest:

```python
k = Clicker('Lily Frog', category='Pond Pals', palette=PAL)
k.add_blender('<layerling_dir>/source/blender/lily_frog/manifest.json')   # base and cap sculpt pieces
k.inlay(k.cap, 2, face(0, 6.5))                                          # flush face on the Blender head
records.append(k.build('<stl_dir>', '<layerling_dir>/source/parts'))
```

The kit-only version of the same design (no Blender):

Paths come from `<python> <tools>/elkana_config.py paths <name> --make`: `<name>` is the clicker for a
single design and the collection for bulk (e.g. `pocket_town`). Keep the build script and its working
files in `<layerling_dir>/source/`: `<name>_build.py`, `parts/` and `data.json`.

```python
import sys; sys.path.insert(0, '<tools>')
from clicker_kit import *          # helpers: ell rect poly line face eye smile dots heart scallop,
                                   # ex loft orb cone vessel seed both radial hoop front_slab block
                                   # box_body box_cap, union unite rot
PAL = ['#579051', '#F8F4E9', '#242328']   # body, accent, line colour from the user's filaments
records = []

k = Clicker('Lily Frog', category='Pond Pals', palette=PAL)
k.base.append((0, vessel([(0, 11), (1.5, 13.4), (7, 14.3), (13, 14.1), (16, 13.4)])))   # round body
k.base += [(0, both(lambda s: orb(s*8, -7, 2, 4.5, 4.1, 4.7)))]                         # feet
k.cap.append((0, orb(0, 0, 7.4, 13, 11.8, 10)))                                         # round head
k.cap.append((0, both(lambda s: orb(s*6, -2, 15, 3.4, 3.4, 3.4))))                     # eye bumps on top
k.inlay(k.cap, 2, face(0, 9))                               # face skin on the curved front
k.inlay(k.cap, 1, dots(5.5, 7.2, 1.3, 1.1))                 # blush, same height band as the face
records.append(k.build('<stl_dir>', '<layerling_dir>/source/parts'))
save_records(records, '<layerling_dir>/source/data.json')
for r in records: print(r['title'], r['assembled_mm'], r['problems'], check_regions(r))
```

- The base is modelled standing on the bed (z = 0, front facing -y, the switch centred on x = y = 0). The
  cap is modelled in its own frame with its open skirt at z = 0. Parts are lists of `(slot, solid)`: a
  later solid takes its own colour where it overlaps an earlier one.
- `k.eyelet_side = -1` puts the keyring eyelet on the left when the right side is busy (a tail or arm).
  `'back'` or `'front'` puts it on the back (+y) or front (-y) edge at `k.eyelet_x`.
- `k.inlay(parts, slot, art, view='top')` projects art drawn in the (x, y) plan down onto the top
  surface, for front-press designs; the default `view='front'` wraps art drawn in (x, z) onto the front.
  Set `k.view = 'top'` so the record and renders use the top view.
- `build()` welds the colours, cuts all the mechanics, checks the part and exports
  `<stl_dir>/<slug>_base.stl` and `_cap.stl`, plus one STL per colour region for the AMS.
- **Every design must come back with `problems == []` and `check_regions(r) == []`**: one piece per part,
  the cap clears the base at nine points along the full 4 mm stroke, the seat is exactly 13.93 mm, the
  size fits a keychain, and there are no detached colour pieces. Fix the sculpt and rebuild until clean.
- Look at it: render `collection_photos(records, hero, feature)` (CAD views) and inspect them, front and
  **side**. Fix side bumps, broken rims, floating bits and faces that read badly before going on.

## 5. Layerling project (one file, many plates)

Claim the design and get this chat's own editor as `../reference/layerling.md` describes. Then:

```
<python> <tools>/clicker_layerling.py <layerling_dir>/source/data.json <layerling> --editor <n>
```

This makes **one** `.lyl` with one print plate per category and one or more assembled reference plates
(every clicker with its cap seated), and saves it. Each base and cap is one multicolour object, printed
upright. Bulk collections use 3 to 5 designs per category plate (5 is the
maximum, so split a bigger category). A single clicker gets one print plate plus the reference plate.
The import resumes if it stops, but if the editor fell asleep or lost its connection partway, a
resumed run can leave half-grouped pieces and caps off their bases. Afterwards, `list_objects` must show
exactly one `<Title> Base` and one `<Title> Cap` per design on the print plates (no `Group` or `c1`
names), and every assembled cap at the same x/y as its base, raised 16.2 mm. If not, delete every object,
remove `source/data.layerling.json` and import again from the start. To revise designs, delete their old objects, rebuild them, and run
again with `--only <slug> ...`. Capture each plate (`capture_image`) and show the user.

## 6. Print files (AMS, PETG, Bambu)

```
<python> <tools>/clicker_slice.py <layerling_dir>/source/data.json <threemf_dir> plates
<python> <tools>/clicker_slice.py <layerling_dir>/source/data.json <threemf_dir> orders
```

- `plates`: `<Category>_PETG.3mf`, a whole category plate for batch printing (0.16 mm, 3 walls, 15 %
  gyroid, prime tower, flush into infill, tree supports from the plate only, textured PEI).
- `orders`: `Single orders/<Category>/<Title>.3mf`, **one keychain per print**, the way the user sells
  them. Base and cap sit on one plate and print **by object, base first, then the cap**. The tool slices
  four variants (baseline 0.16 mm, 12 % infill, 0.18 mm, 0.20 mm). It keeps the lightest one only if that
  one adds no AMS changes and no time, and its outer walls and top surfaces still match the baseline
  (≥ 98.5 % within 0.68 mm). It writes grams, AMS changes and minutes to
  `Single order comparison.csv`.
- Read the CSV. If a design needs many AMS changes (roughly over 60 per order), simplify its colour
  layout using section 2 (one-colour base, compact face, accents in one height band, no raised side bits).
  Keep the cap fully 3D and keep the look, rebuild and
  re-slice. Report the before and after.

## 7. Deliver

- Report per design: how it was sculpted (the record's `sculpt`), size, palette (spool names), checks passed, grams, AMS changes and print minutes
  for a single order. Give the paths to the `.lyl`, the STL folder and the 3MF folder.
- Installation, in one line per clicker: press the switch into the seat until both clips snap, thread
  the keyring through the eyelet, push the cap straight down onto the stem.
- Ask the user to print one clicker first to check the switch clip, the cap press fit and the return.
  For a switch other than the reference one, include a seat coupon cut from the final base.
- Product package: follow `../reference/product.md` with `recipe: "clicker"` in product.json, so the ZIP
  stays local and is never published. For bulk, one product covers the collection: the hero photo shows
  the whole set, and the feature photo shows one cap being pressed. Make the two realistic photos from the
  finished geometry with Blender (when `paths.blender` is set):

  ```
  <blender> -b --factory-startup --python <tools>/clicker_photo.py -- <layerling_dir>/source/data.json <scratch>/hero.png hero
  <blender> -b --factory-startup --python <tools>/clicker_photo.py -- <layerling_dir>/source/data.json <scratch>/feature.png feature --index 0
  ```

  The hero is near-frontal, so a face reads centred, with a split ring and chain (a collection stands in
  one row). The feature shows a fingertip pressing the cap from the other side. Don't write your own
  photo script and don't change these built-in settings, which stop the faults users have reported:
  smooth shading only under 60° (otherwise inlay edges bleed dark streaks into the colour around them),
  satin black (glossy black reflects petals that read as chips), and the Standard view (true spool
  colours). Zoom into the face in both renders before packaging: clean edges, no notches, no streaks.
  Without Blender, use the client's image tool, with the `collection_photos` CAD views as the reference.
- Don't price anything and don't make a catalog unless the user asks.

## Revisions

Revise in place: change the design's sculpt (`source/blender/<slug>_sculpt.py`, re-run live with
`blender_live.py`, or the saved `.blend`, then `bc.export` again) or its entry in the build script, rebuild only that design, and re-import
it with `clicker_layerling.py ... --only <slug>` (delete its old objects first). Re-slice with `--only`.
Keep the title, slug, category and palette unless asked. To recolour, change the palette in the script
and rebuild, then re-import and re-slice. Back up the `.lyl` and 3MF folder before a bulk change.
Build scripts with `Clicker.legacy = '...'` hold designs made before the Blender route; their kit designs may
be revised as they are, but a change to a character's shape is sculpted in Blender like a new design. Never
add `Clicker.legacy` to a new script.
