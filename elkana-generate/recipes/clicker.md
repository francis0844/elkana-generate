# Personalized mechanical clicker

Use this recipe for `$elkana-generate clicker [brief]`. For new clickers and clicker revisions, use the live Layerling editor.
Skip AI image generation and the generic two-image approval step, including during packaging.
Follow the shared mechanical checks, filament settings and print delivery workflow.

## Start with the person and theme

1. Ask “What exact name or nickname should appear on the clicker?” Preserve the spelling, case,
   spaces, punctuation and accents. Check that the chosen font renders every character.
2. Then ask “What theme would you like?” Accept any user-specified theme. For a broad theme such
   as Pokémon, Naruto, NBA or One Piece, invite a favorite character, team, symbol or color.
   Carry forward answers already supplied, including a preferred layout.
3. Use the user's print-tested Toothless sample fit by default. Assume the same switch and keycap.
   Ask for different hardware measurements only when the user wants to change that interface.

## Print-tested switch and keycap fit

Use `../templates/clicker_reference_socket_negative.stl` as a 1:1 imported mesh cutter in Layerling. It contains one repeated lettering socket extracted from the printed reference STL.
Its cavity floor is at Z=0 and it is centered in XY. Leave 1.883 mm beneath that floor by default.
Subtract one copy per switch at 1:1 scale in millimetres. Rotate and position the socket to suit
the layout. Align its top with the rim and extend the top opening through any added decoration.
Keep the cutter off the print plates and out of the print STLs.

Check the exported cavity against the cutter. Its lower pocket spans 15.614 × 15.556 mm, its
narrow seat spans 13.932 × 13.931 mm, and its upper keycap recess spans 20.300 × 20.297 mm.
The upper recess starts 8.117 mm above the cavity floor and extends another 7.639 mm to the rim.
Preserve the stepped and sloped surfaces. The upper recess is the pocket that the printed
keycap travels in (see below). Keep artwork clear of the pocket throughout travel and leave
room for the user's thumb.

In the print-tested Toothless reference body the letter pockets are full 20.30 × 20.30 mm
squares on a 22 mm pitch, leaving 1.7 mm walls between them. The motif pocket follows the
motif's silhouette (the Toothless head, 31.3 × 35.8 mm) from the top of the switch seat to the
rim, with the same switch seat centred beneath it. Use a 22 mm pitch by default and keep at
least 1.6 mm of wall between pockets in curved, diagonal or staggered layouts.

## Standard letter keycap

Every **letter** gets the same full keycap, copied from the user's print-tested reference
(`keycaps only.3mf`, the ELENA caps). Never cut the cap itself into the shape of the letter, and
never add rims, ledges or extra layers to it. This standard covers letter keys only; the theme
motif is free (see below). Build each letter cap from these measured values:

- **Outline:** 18.13 × 18.13 mm square at the skirt, corner radius 2.65 mm. The pocket stays the
  20.30 mm recess, which leaves about 1.05 mm per side.
- **Sides:** a straight, gentle taper of about 7.5° per side: 18.13 mm at the skirt, 15.23 mm
  where the top edge rounding starts, 0.8 mm below the top face.
- **Top:** flat. Round the top edge over 0.8 mm (a fillet, about 13.7 mm of flat top remains).
  Total height 11.83 mm from skirt to top.
- **Inside:** hollow, with a 2.0 mm top and 1.2 mm walls (cavity 15.72 mm at the skirt, tapering
  to 13.13 mm at the ceiling, corner radius about 1.5 mm).
- **Stem:** a 5.51 mm round stem from the ceiling down to the skirt, flush with it, with a 1.5 mm
  flare where it meets the ceiling. A cross of 4.04 × 1.19 mm runs through its full length.
- **Height on the switch:** the stem and skirt bottom sit at the print-tested stem interface, 6.2 mm
  above the upper recess floor (16.2 mm above the body's base with the default socket). At rest the
  cap stands about 10 mm above the rim; fully pressed (4 mm) the skirt stays 2.2 mm above the
  recess floor.
- **Legend:** inlay the letter flush into the top face, 0.8 mm deep, in a contrasting colour as a
  touching volume in the same slicer object. Use a heavy sans, at most 11.3 mm tall and 11 mm wide,
  in the glyph's own proportions (never stretched), centred, with strokes and gaps at least 0.8 mm.
  Preserve the name's case. Accents stay on their letter's cap.
- **Print orientation:** face down on the plate, stem pointing up, no supports, so the legend gets
  the smooth plate finish.

## Theme motif key

The motif key (a hat, a head, a logo) is a design element, not a letter: it does not follow the
letter keycap standard. Shape it freely to read clearly as the motif: a full 3D sculpt, relief,
texture or an inlaid flat cap are all fine. Keep only its function: the same switch interface, a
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
  sliced preview. Inspect the final STL seat and surrounding features against the reference cutter or alternate hardware dimensions.
  For an untested interface, include a small seat coupon cut from the final geometry in the same
  material and print orientation. Ask the user to check clip retention, cap travel and return.
- Deliver the editable CAD, print-oriented STL for each printed part, configured 3MF and normal
  product package using `product.py <name> --no-images`. Use the OpenLayerling assembly render for the technical preview. List the switch and keycap quantities and installation steps.
  Keep hardware reference bodies out of print plates and exports. Report which fits were checked
  digitally and which still need the physical switch and cap.
