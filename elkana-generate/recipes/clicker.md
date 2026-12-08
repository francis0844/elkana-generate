# Personalized mechanical clicker

Use this recipe for `$elkana-generate clicker [brief]`. Follow the normal generation workflow in
`../reference/generate.md`, including design rules, mechanical fit checks, available filament,
preview approval and print delivery. Treat reference meshes as visual or dimensional references.
An STL alone does not identify a switch standard, print settings, or filament colors.

## Start with the person and theme

1. Ask “What exact name or nickname should appear on the clicker?” Preserve the spelling, case,
   spaces, punctuation and accents. Check that the chosen font renders every character.
2. Then ask “What theme would you like?” Accept any user-specified theme. For a broad theme such
   as Pokémon, Naruto, NBA or One Piece, invite a favorite character, team, symbol or color.
   Carry forward answers already supplied, including a preferred layout or CAD tool.
3. Use the user's print-tested Toothless sample fit by default. Assume the same switch and keycap.
   Ask for different hardware measurements only when the user wants to change that interface.

## Print-tested switch and keycap fit

Use `../templates/clicker_reference_socket_negative.stl` as a subtractive tool in OpenSCAD or
Layerling. It contains one repeated lettering socket extracted from the printed reference STL.
Its cavity floor is at Z=0 and it is centered in XY. Leave 1.883 mm beneath that floor by default.
Subtract one copy per switch at 1:1 scale in millimetres. Rotate and position the socket to suit
the layout. Align its top with the rim and extend the top opening through any added decoration.
Keep the cutter off the print plates and out of the print STLs.

Check the exported cavity against the cutter. Its lower pocket spans 15.614 × 15.556 mm, its
narrow seat spans 13.932 × 13.931 mm, and its upper keycap recess spans 20.300 × 20.297 mm.
The upper recess starts 8.117 mm above the cavity floor and extends another 7.639 mm to the rim.
Preserve the stepped and sloped surfaces. The recess defines clearance for the user's physical
keycap. A replacement printed cap would also need its stem interface. Keep artwork clear of
the recess throughout travel and leave room for the user's thumb.

## Compose the design

Suggest two short, distinct layout ideas in words using this person's name and theme. Recommend one
and let the user choose or combine them. Integrate the motif into the lettering, the outline, or the
click target itself. For example, weave a dragon tail through the letters with a wing forming the
backplate, or arc a name over a basketball hoop with the cap as the ball. Consider horizontal, curved,
diagonal, compact badge and vertical arrangements. The composition and switch location can change
independently of the orientation used to print the parts. Keep the name readable in the hand and the
cap reachable with a thumb. Adapt long names by reshaping the layout before thinning the lettering.

After the brief is settled, show exactly two concept previews of the **same chosen design**, including
the fitted keycap, per `../reference/product.md`. Wait for approval before creating or editing CAD.

## Build and verify

- Build the approved silhouette and lettering around a dimensioned switch seat. Keep the seat, pocket
  depth, clip ledges and cap clearance independently adjustable in the chosen CAD tool. Provide a
  continuous rim where the switch clips engage and clearance below for the housing and unbent pins.
- Check the path for inserting the switch, engaging both clips, seating the keycap on its stem and
  removing it for service. Reserve space for the cap skirt and thumb from rest to full depression.
  Keep letters, decoration, walls and support material clear of that swept space. Check that pulling
  the cap will not release the switch carrier. Prefer a one-piece printed body and dry assembly.
- Check the smallest strokes, counters and motif connections at the configured nozzle width in the
  sliced preview. Inspect the final STL seat and surrounding features against the reference cutter or alternate hardware dimensions.
  For an untested interface, include a small seat coupon cut from the final geometry in the same
  material and print orientation. Ask the user to check clip retention, cap travel and return.
- Deliver the editable CAD, print-oriented STL for each printed part, configured 3MF and normal
  product package. List the switch and matching keycap as supplied hardware, with installation steps.
  Keep hardware reference bodies out of print plates and exports. Report which fits were checked
  digitally and which still need the physical switch and cap.
