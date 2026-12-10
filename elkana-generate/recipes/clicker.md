# Personalized mechanical clicker

Use this recipe for `$elkana-generate clicker [brief]`. For new clickers and clicker revisions, use the live Layerling editor.
Start CAD directly. After the build, create the two realistic listing images required by `../reference/product.md`. Show the complete clicker and a second view of a key being pressed. Set `recipe` to `clicker` in product.json before packaging, including for revisions, so the ZIP stays local.
Follow the shared mechanical checks, filament settings and print delivery workflow.

## Start with the person and theme

1. Ask “What exact name or nickname should appear on the clicker?” Preserve the spelling, case,
   spaces, punctuation and accents. Check that the chosen font renders every character.
2. Then ask “What theme would you like?” Accept any user-specified theme. For a broad theme such
   as Pokémon, Naruto, NBA or One Piece, invite a favorite character, team, symbol or color.
   Carry forward answers already supplied, including a preferred layout.
3. Use the standard switch and keycap dimensions below. They are complete: never search for an
   earlier clicker, sample file or reference mesh to copy. Ask for other hardware measurements only
   when the user says they use a different switch or keycap.

## Switch socket: exact cut-out (tight fit)

Each key uses one MX-style mechanical switch (14 mm square plate cut-out, clip-in). Cut this socket
into the body once per switch. Heights are measured up from the body's base (the print-bed face,
Z = 0). Every opening is centred on the switch axis.

| Zone | From Z | To Z | Opening (X × Y) | Corners | Purpose |
|---|---|---|---|---|---|
| Solid floor | 0 | 1.88 | none | | closed base under the switch |
| Lower pocket | 1.88 | 7.80 | 15.61 × 15.56 mm | radius 1.9 mm | switch bottom housing and pins, room for the clips to spring out |
| Chamfer | 7.80 | 8.28 | tapers 45° from 15.61 × 15.56 to 14.63 × 14.60 mm | radius 1.9 → 0 | guides the clips; prints without support |
| Plate seat | 8.28 | 10.00 | **13.93 × 13.93 mm** | sharp | the tight fit: the switch top housing passes through and both clips snap under the 8.28 ledge |
| Keycap recess | 10.00 | rim, 17.64 | **20.30 × 20.30 mm** | radius 1.3 mm | the pocket the keycap travels in |

- The plate seat is 1.72 mm thick. Keep 13.93 mm exactly: wider and the switch rattles, narrower
  and it will not seat. Do not round or chamfer its edges.
- The rim (body top around the letters) is 17.64 mm above the base, so the recess is 7.64 mm deep.
  If decoration rises above the rim, carry the 20.30 mm opening straight up through it.
- Build the cut-out in Layerling from these primitives (rounded boxes plus a 45° chamfered step) and
  subtract one copy per switch. Keep the cutter off the print plates and out of the print STLs.
- Letter pockets sit on a 22.05 mm pitch in a row, which leaves 1.75 mm of wall between neighbouring
  recesses. Keep at least 1.6 mm of wall between recesses in curved, diagonal or staggered layouts.
- The motif key uses the same lower pocket, chamfer and 13.93 mm plate seat. Only its upper recess
  changes: it follows the motif's outline from Z = 10.00 to the rim, with at least 0.5 mm per side
  around the motif cap. Keep artwork clear of every recess throughout travel and leave room for the
  user's thumb.

## Standard letter keycap: exact dimensions

Every **letter** gets the same full keycap. Never cut the cap itself into the shape of the letter, and
never add rims, ledges or extra layers to it. This standard covers letter keys only; the theme motif
is free (see below). Heights here are measured on the cap standing as installed: H = 0 at the open
skirt, H = 11.83 at the top face.

- **Outline:** 18.13 × 18.13 mm square at the skirt, corner radius 2.65 mm. In the 20.30 mm recess
  that leaves 1.08 mm per side.
- **Sides:** a straight taper of 7.5° per side, from 18.13 mm at H = 0 to 15.21 mm at H = 11.10.
- **Top:** flat, 13.67 × 13.67 mm, with the top edge rounded by a 0.75 mm fillet between H = 11.10
  and H = 11.83. Total height 11.83 mm.
- **Inside:** hollow and open at the skirt. Walls 1.2 mm, top 1.85 mm. The cavity is 15.72 × 15.72 mm
  at the skirt (corner radius 1.5 mm) and tapers to 13.10 × 13.10 mm at the ceiling, H = 9.98
  (corner radius 1.8 mm).
- **Stem:** a round post 5.51 mm across, from the skirt plane (H = 0, flush) up to the ceiling. Its
  top 1.75 mm flares out to 7.73 mm where it joins the ceiling.
- **Stem socket (tight fit on the switch):** a plus-shaped hole through the stem's full length
  (H = 0 to 9.98), **4.04 mm across each way, arms 1.19 mm wide**. Keep these exactly: this is
  what grips the switch stem.
- **Height on the switch:** the skirt and stem bottom sit 6.20 mm above the plate seat top, at
  Z = 16.20 above the body's base. At rest the cap top is at Z = 28.03, 10.39 mm above the rim. Fully
  pressed (4 mm travel) the skirt stays 2.2 mm above the recess floor.
- **Legend:** inlay the letter flush into the top face, 0.8 mm deep, in a contrasting colour as a
  touching volume in the same slicer object. Use a heavy sans, at most 11.3 mm tall and 11 mm wide,
  in the glyph's own proportions (never stretched), centred, with strokes and gaps at least 0.8 mm.
  Preserve the name's case. Accents stay on their letter's cap.
- **Print orientation:** face down on the plate, stem pointing up, no supports, so the legend gets
  the smooth plate finish.

## Theme motif key

The motif key (a hat, a head, a logo) is a design element, not a letter: it does not follow the
letter keycap standard. Shape it freely to read clearly as the motif: a full 3D sculpt, relief,
texture or an inlaid flat cap are all fine. Keep only its function: the same 13.93 mm plate seat and the same stem socket (4.04 mm plus, 1.19 mm arms), a
pocket that fits its outline with at least 0.5 mm per side all round from rest to full travel,
and an orientation that prints cleanly (plate-only supports are fine under a 3D motif).

## Compose the design

Use one independent switch and moving keycap for **each letter occurrence**, plus a separate
switch and moving cap for the primary theme motif. Keep accents with their letter and spaces
as layout gaps. For MJade with Luffy's hat, provide six switches: M, J, a, d, e and the hat.
The motif key itself depresses. A decorative rope may visually link the composition but must clear
every moving cap. Each letter sits as a flush inlaid legend on its own standard letter keycap.

Use at most three distinct filament colors across the entire clicker, including the body,
caps, inlaid legends, motif and details. Reuse colors and represent extra detail with
relief or texture. Keep the same palette in the Layerling assembly, print settings and 3MF.
Use the requested arrangement or pick a playful horizontal, curved, diagonal or compact
layout that gives every key clearance. Carry forward earlier choices that still fit the brief.

## AMS color and surface design

Keep each functional part a single print. For an AMS, deliver one sliced project with at most
three filament assignments. Represent contrasting features such as a hatband or key legend as
painted surfaces or touching material volumes in the same slicer object. Export one solid STL per
physical part. Avoid loose cosmetic trim, glue, and separate color jobs. Verify object count,
filament assignments and actual tool changes in the sliced project.

Give each letter keycap the clean touch surface of the standard: a flat top with a rounded edge
and the flush legend. Model tactile relief into the base perimeter, such as
shallow rounded ribs. Keep the socket, stem, moving and bottom mating surfaces clear. Check the
texture and profiles at actual print resolution, plus each cap's clearance at full travel.

## Live preview and build

Once the name and theme are known, bring the Layerling app forward and follow
`../reference/layerling.md` for connecting, saving and exporting. Start directly in
the live editor. Show the base, switch seats, letter keycaps and the motif key
as they are built. Use one project and save its editable `.lyl` file.

For revisions, reopen the same Layerling design and verify its project ID. If the clicker
predates the Layerling workflow and has only an OpenSCAD source, use the existing
source and meshes as dimensional references. Create its Layerling project once, under
the original design name, preserve the original files and reuse that project thereafter.
Keep the assembled view on a named reference plate and export only the print plates.

## Build and verify

- Check that the number of seats and separately movable caps matches the letters plus the motif. Keep the seat, pocket
  depth, clip ledges and cap clearance editable in the Layerling design. Provide a
  continuous rim where the switch clips engage and clearance below for the housing and unbent pins.
- Check the path for inserting the switch, engaging both clips, seating the keycap on its stem and
  removing it for service. Check each key pressed alone with adjacent caps at rest, and adjacent keys pressed together. Reserve space for the cap skirt and thumb from rest to full depression.
  Keep letters, decoration, walls and support material clear of that swept space. Check that pulling
  the cap will not release the switch carrier. Prefer a one-piece printed body and dry assembly.
- Check every cap against its pocket at rest and at full travel: letter keycaps about 1.05 mm per
  side, the motif key at least 0.5 mm, lowest edges at least 0.5 mm above the recess floor when
  fully pressed, and no contact with neighbouring caps or the rim. Check each letter keycap against
  the standard's measurements, that its legend is flush and unstretched, and that it lies face
  down on the print plate.
- Check the smallest strokes, counters and motif connections at the configured nozzle width in the
  sliced preview. Inspect the final STL seat and surrounding features against the socket table above (or the user's alternate hardware dimensions).
  For an untested interface, include a small seat coupon cut from the final geometry in the same
  material and print orientation. Ask the user to check clip retention, cap travel and return.
- Deliver the editable CAD, print-oriented STL for each printed part, configured 3MF and normal
  product package using `product.py <name> --photos <hero> <feature>`. Use the Layerling assembly as a geometry reference. List the switch and keycap quantities and installation steps.
  Keep hardware reference bodies out of print plates and exports. Report which fits were checked
  digitally and which still need the physical switch and cap.
