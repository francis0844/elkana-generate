# Mechanical parts and closures

Read this for any design or revision with mating parts, connectors, hinges, sliders, latches, or lids.

## Choose the mechanism before previews

- Prefer integrated and captured features that assemble dry. Use positive snap retention as the default
  for lids and joints where a snap can survive the expected material, load, and number of cycles.
  Use a snug retained dovetail for a fixed sliding joint, a captive hinge with built-in pivot bosses
  and matching sockets for a moving joint, or a printed shoulder bolt with a printed retainer when a
  separate pivot is needed. Use a printed screw-on lid when it suits the shape and use.
- Keep loose dowels, glue, and heat-set inserts out of the default assembly. If the design needs
  hardware beyond the existing drawer and wall-mount exceptions, explain the reason and get approval
  before previewing. Wall-mount hardware is separate from the printed joints.
- Design retention and motion separately. Use a latch, stop, shoulder, or thread to retain the part.
  Give the moving surfaces calibrated running clearance to prevent binding and limit wobble while
  keeping the closed lid or door snug. On a bolted pivot, the shoulder takes the clamp load so
  tightening the retainer leaves the moving part free. A plain hole alone does not retain a pivot.
- Include an accessible grip, finger recess, pull tab, or release in the closed position. Check that
  a finger can reach it with the back against the wall, with neighboring parts installed, and with
  the intended contents in place. For a flip-down bin, show the finger access, pivot, and opening
  stop in the preview brief. Account for loaded opening, overtravel, and pinch points.
- If a part must fit an existing base, use measured mating dimensions and the actual base geometry
  where available. Ask for missing critical measurements. Record the assembly order, insertion
  direction, release method, and expected load in the brief.

## Verify the exported parts

1. Measure the actual mating features in the final print STLs and compare them to the approved brief,
   any existing base, and the assembled CAD. Check that the slicer project contains these same
   revisions, orientations, and features. A matching render or product description is insufficient.
2. Check the installation path, including room for fingers or tools and space for the snap to flex.
   Verify full engagement and capture after seating. Check closed and open stops and intermediate
   travel with the base and adjacent parts in place. Where a snap intentionally interferes during
   assembly, check its deflection and layer direction instead of ignoring the collision.
3. Check grip and release access while closed. Use the printer's calibrated clearances if applicable.
   Account for material, print orientation, hole shrinkage, and contact from first-layer expansion.
   Record which interfaces are running, snug, threaded, or flexing and their actual clearances.
4. If a critical fit is unproven for the printer, material, and orientation, provide a small test fit
   using the actual mating geometry. For example, print just the boss and socket or a short segment
   of the lid and rim. Include a few clearance variants when needed and tell the user how to check
   insertion, movement, wobble, and release before printing the full model. Distinguish CAD and
   slicer verification from physical fit testing.
5. Include the assembly and release steps with the design. Describe which features are printed
   in place, which snap or slide together, and any retained fastener that has to be installed.
