# Product info (every design)

Every design also gets a product page for selling the print, next to its other files:

```
<root>/Product/<name>/
  product.md                 readable product sheet
  product.json               the same data, for importing into a shop
  images/<name>_01_hero.png   main listing photo
  images/<name>_02_angle.png  the same product from a different angle

<root>/Product ZIPs/
  <name>_product.zip         product.md + product.json + images/, ready to upload or send
```

It holds:
1. **Product name**
2. **Description**
3. **Size**: the assembled size and each piece's size (W × D × H, mm and inches), with how many of each
4. **Print time** (hours, per plate when there are several)
5. **Filament** (grams)
6. **Two realistic product photos** in the agreed colours. The main listing photo shows the whole
   product in a plausible setting. The second shows the same product from a clearly different angle,
   revealing a useful feature, detail or way it is used.
7. **Category**
8. **Other materials needed**: anything not printed (magnets, screws, bulbs, felt pads), or "none"
9. **Care** (optional): cleaning, heat, dishwasher

Sizes, hours and grams come from the STLs and sliced 3MF. The two approved concept previews become
the product images when they match the finished design. Settings: `shop` in the settings file (`name`, `url`, `categories`, `currency`,
`product_info` true/false to switch this off).

## Listing text (after preview approval)

Get the path from `elkana_config.py paths <name> --make` (`product_json`) and write:

```json
{
 "title": "Stackable Desk Drawer",
 "category": "Organizers",
 "description": "A slim drawer for the small things that go missing on a desk...\n\n- Slides out smoothly and stops before it falls\n- Stacks: add another on top, no screws\n- Made to order in your colour",
 "extra_materials": [{"name": "Felt pads", "qty": 4, "note": "optional, for glass desks"}],
 "care": "Wipe with a damp cloth. Keep PLA away from heat (hot cars, dishwashers).",
 "pieces": {"drawer": {"name": "Drawer"}, "housing": {"name": "Frame"}}
}
```

- **title**: what a buyer would search for, plain and specific ("Wall-Mounted Spray Bottle Holder", not the
  file name). Title Case. Mention the key size when it matters ("for 20 mm Rails").
- **category**: one of the shop's categories (`shop.categories` in the settings); several are allowed comma
  separated ("Office, Household"). If none are set, pick a plain one (Household, Organizers, Office, Decor,
  Toys & Games, Tools) and say so.
- **description**: written for the buyer, not the printer. One short paragraph saying what it is, where it
  goes and what it holds; then 3–5 bullet lines (`- `) with the real features (fits, mechanism, no screws,
  drains water); end with one line on the material when it matters ("PETG: handles water and soap").
  Warm, plain, specific. No print tips, no made-up claims (only what the design really does), no
  exclamation marks, no "perfect", "ultimate" or "game-changer".
- **extra_materials**: every bought item the finished product needs (screws with size, magnets with size,
  bulb socket, double-sided tape), as `{"name", "qty", "note"}`. Empty list when everything is printed.
  When the item is fitted onto or into the assembled product and would be visible in the product pictures
  (a pump, a knob, a bulb — not a loose screw or a strip of tape), add `"render"` to show its position and fit in optional private CAD reference renders, in a neutral hardware grey (never a filament colour, so it reads as
  "not printed"): `{"shape": "pump", "attach": "bottle:top", "diameter_mm": 28, "tube_mm": 145}`.
  - `shape`: `pump` (a 28/400-style soap/lotion pump — collar, dip tube, shaft and press head with a
    spout), `screw` (countersunk, head up), `magnet` (a flat disc), or `block` (a plain box, for anything
    else — better than nothing). See `tools/hardware.py` for each shape's parameters and defaults.
  - `attach`: `"<part>:<top|bottom|center|front|back>"` — `<part>` is a piece's STL stem (the same key as
    in `pieces`); the placeholder's origin lands on that point of the part's **assembled** position, so
    this only works when `product.py` is given `--assembly` (OpenSCAD's own product step always is).
  - Optional `rotate` (degrees about Z) and `colour` (a hex or spool name, overriding the hardware grey).
  - The placeholders are excluded from size, weight and piece measurements. Specify the actual fitted
    hardware and its finish in the photo prompts.
- **care**: optional, one or two sentences.
- **pieces** (optional): a nicer name per part (key = STL file name without `.stl`; `hook` also covers
  `hook_1`, `hook_2`...) and, for a multi-colour design, `"colour"` per part (a spool colour name).

**Part colours** come from, in this order: `pieces.<part>.colour` in product.json; the OpenSCAD design's
`colors` list; the saved Layerling project (each top-level object's colour, matched to the STL by name, so
name the Layerling objects like their STL files: object "Base" → `base.stl`); otherwise the main colour
from the print settings. `product.md` lists them ("colours: Black (Bottle), White (Base sleeve)").

**Hand-kept fields.** `product.py` rewrites `product.md` from `product.json` on every run, and only
`dimensions`, `size`, `print`, `images`, `colour`, `part_colours` and `design` are measured. Every other key
in product.json is kept as written, so put hand-written facts there, never only in product.md:
- `colours_per_set`: `{"Set name": "Colour, Colour, Colour"}` replaces the colour list on the Material line
  ("colours per set: Fruit Stall (Red, Green, Black); ...").
- `print` keeps any key it does not measure. A `print` with `orders` (a collection whose orders are
  sliced separately, such as a clicker set) is kept whole rather than rebuilt from one 3MF, and the
  Print section shows `material_note` (added after the material as written), the single-order range
  from `single_order` or the orders, an order table from `orders`
  (`[{"title", "category", "grams", "minutes", "ams_changes"}]`) and a batch-plate line from `plates`
  (`[{"plate", "grams", "minutes"}]`). Update those numbers in product.json when the files are resliced.
- `extra_md`: `{"Section heading": "markdown"}` adds text at the end of that section of product.md, or a
  new section before the product images when the heading is not there.

## Two realistic listing photographs for every model

Clicker and regenerate create their two listing images after CAD. All other model workflows use this preview step. After
clarifying the brief, use the current client's image generator. In Codex, use the built-in image tool.
On an update, use existing product photos or other available views as references and describe the
requested change. For a new design, use the clarified brief and any user-supplied references.

Generate exactly **two images total per preview round**, one image per call. This limit applies across
all AI clients and providers. Turn off variants, automatic retries, collages and extra angles.

1. **Main listing photo.** Show the whole product clearly in a believable setting, doing what it was
   designed to do. For example, show the keychain attached to keys or the organizer holding its intended
   items.
2. **Alternate-angle photo.** Show the same product and finish from a clearly different camera angle.
   Use the first image as a reference when the image tool supports it. Pick a view that shows a useful
   detail or another way to see the same use.

For every generation, regeneration and update, including clickers, use photographic lighting and show the physical product in a plausible setting with appropriate contents or hardware. Use CAD screenshots, slicer thumbnails and technical renders only as private geometry references. The first photo shows the entire product. The second uses a clearly different viewpoint and demonstrates the defining feature: pull a drawer in its actual direction, swing a pivot, turn a lid, press a key, slide mating modules together, or show identical compatible units seated in their stack. Pick a physically valid pose from the model. For a fixed product, show another informative angle in use.

Use the proposed dimensions for scale and specify geometry, piece count, visible text, agreed colours,
print texture and fitted hardware. Keep props secondary. Use natural light and realistic plastic.
Inspect both for consistency with the brief, especially shape, proportions, colours and hardware.
Label them as concept previews. Present the two images once in the chat and ask for approval or
changes. If the client already shows the two tool outputs inline, refer to them in the approval message. Keep both image files accessible for the build turn. Approval must match the current brief
and preview pair.

If the user requests tweaks, revise the brief while the CAD work stays paused. Generate a replacement
pair only when the user explicitly requests revised images. Each requested replacement round has the same
two-image limit. If a call fails or an image needs correction, tell the user and get permission before
running an additional generation. If image generation is unavailable, explain the blocker and wait at
the preview step.

## Package the approved images after CAD

- Build and validate the printable model after approval. Compare the finished shape, dimensions, agreed
  colours and visible hardware with the approved images. Use technical CAD views internally for checks.
  If the final design would differ materially from the previews, resolve the discrepancy with the user
  before packaging. Generate another pair only on explicit request.
- OpenSCAD's `scad.py` prepares product data. For Layerling, export the assembled STLs to a scratch
  folder using the print STL basenames. Run
  `<python> <tools>/product.py <name> --assembly <scratch>/<part>.stl ... --no-images` to update
  measurements and keep the assembly in `.assembly/`.
- For clickers, set `recipe` to `clicker` in the product metadata. Render the hero and feature photos with
  `<blender> -b --factory-startup --python <tools>/clicker_photo.py -- <data.json> <file> hero|feature` (see
  `recipes/clicker.md`, section 7) when Blender is set up. Run `<python> <tools>/product.py <name> --photos <hero-file> <angle-file>` with the **reviewed realistic hero and feature photos** in that order. For after-CAD workflows generate the pair from the finished geometry. If the image tool is unavailable, retain the draft and report the missing photos before publishing. Include `--stl-dir <folder>` if using a nonstandard STL location. This writes
  both images to `images/`, rebuilds `product.json` and `product.md` (keeping the hand-kept fields above), and writes the archive to
  `product_zip` under `Product ZIPs/`. Verify the ZIP
  and manifest list exactly two images.
- Keep the technical CAD preview with the print files. Share it separately only on request. Text-only
  and slicing refreshes can use `--no-images` to preserve the photos.
