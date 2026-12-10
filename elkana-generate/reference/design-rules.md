# Design rules (every model, every tool)

Read the user's settings first (`<python> <tools>/elkana_config.py`): printer model, nozzle, bed size,
materials, filament brand, clearances. The numbers below assume a 0.4 mm nozzle; scale walls with the nozzle
(a wall is a whole number of lines, line ≈ nozzle width).

## The rules

1. **Ask before building.** For every new model or significant change, ask the clarifying questions first,
   each with a recommended default, and wait for the answers. Don't model, export or render before that.
2. **Least filament without losing strength.** Size walls to the load, open up big flat areas with visible
   cut-outs or frames, use a smaller footprint where it doesn't matter. Keep load paths, hinges, threads,
   clips and snap arms solid. Report the filament (volume or grams) and the saving against a plain solid design.
   - Don't model hidden ribs or cells inside flat parts: the slicer's infill hollows solid volume better
     (tested: a ribbed underside used *more* filament than a solid one). Save with visible cut-outs, thinner
     sections or less footprint instead.
3. **One piece by default, with support where needed.** Keep each continuous body in one print when it
   fits the bed and can print reliably. Use orientation, chamfers, teardrop holes and short bridges to avoid
   unnecessary support. Use localized, removable supports when they are needed to keep the body in one piece
   or preserve its strength or function. Never split a body solely to avoid supports. Say where support is
   needed, why, and how it can be removed.
4. **Print orientation.** Deliver every part already lying on its print face (flat side down, open side up,
   layer lines across the load, not along it). The user opens the STL and prints.
5. **Propose a multicolour palette whenever the design benefits from it.** Apply this to new designs,
   regenerations and revisions. Honour the user's chosen colours. Otherwise name each colour and where it
   goes, with a reason: a cream housing and terracotta drawers distinguish the moving parts; a light
   legend on a dark one-piece AMS cap improves readability. Add further accents when the theme or
   function calls for them, within the printer's capabilities and any recipe limit (three for clickers).
   Choose one colour when requested, when only one suitable spool is available, or when a uniform finish
   serves the object better, such as a plain fluted vase whose texture is the feature.
   Use compatible spools from the recorded inventory. If it is empty, suggest named colours from the
   configured filament line and identify availability as unconfirmed. Carry the chosen palette through
   the CAD preview, sliced print files and listing photos.
6. **As many plates as the design needs.** Never shrink, cramp or compromise a design to fit one plate.
   Split parts over as many plates as it takes, each part in its best orientation with room around it, and
   say how many plates and what goes on each. If a body must be split, for example because it exceeds the
   bed, choose a secure all-printed joint such as a snug, retained dovetail, a locking snap, or a printed bolt
   and nut. Check assembly access, retention, and play under the expected load. Explain the split and joint
   before preview approval. Split printed pieces must join using printed parts alone. Heat-set brass inserts,
   metal assembly screws, and other non-printed connectors are excluded from split seams. Functional drawer
   assemblies can use hardware when needed. Wall-mounting screws can attach the product to the wall.
   Show any needed drawer or wall-mount hardware in the plan and list it in the assembly instructions.
7. **Deliver into the user's folders.** One STL per part, in print orientation, plus `preview.png`, in the
   STL folder; the source in the OpenSCAD or Layerling folder; and, when 3MFs are on (root folder set, Bambu
   Lab printer, Bambu Studio installed), one print-ready 3MF in the material agreed for the design, in the
   3MF folder. No extra per-material versions unless asked. Paths: `elkana_config.py paths <name> --make`.
8. **Recommend the print settings.** For every design, choose the settings that suit it (layer height,
   walls, infill and pattern, top/bottom layers, brim, ironing, supports, plate) and write them to the
   design's print settings file, so they are saved inside the 3MF (`print-settings.md`). Report each with a
   short reason.
9. **Never print.** Don't start a print or send files to the printer.
10. **Product info, every design.** Write the product text (title, buyer-facing description, category from
    the user's shop categories, other materials needed, care) and make the product folder and ZIP with
    sizes, print hours, grams and the two approved previews, a main listing photo and an alternate
    angle (`product.md`). Skip packaging when `shop.product_info` is false. Preview approval still
    applies to CAD creation and updates.

## Mechanical parts

Use the dry-assembly, retention, finger-access, and fit checks in `mechanical.md` for any mating
parts, moving parts, or closures, including revisions.

## Rules of thumb (0.4 mm nozzle)

- Walls ≥ 1.6 mm (4 lines) for boxes, ≥ 2 mm for structural parts; 3 wall loops for PETG parts that take load.
- Floors/roofs ≥ 1.2 mm (6 layers at 0.2 mm).
- Text: ≥ 5 mm tall, 0.6 mm deep/raised.
- Holes printed vertically come out slightly small: add clearance and chamfer the entry.
- Fit clearances per side come from the settings (`clearance`: slide / loose / press; defaults 0.40 / 0.30 /
  0.15 mm). Until the user has printed the clearance test (`templates/clearance_test.scad`), say they are
  estimates. When they report which hole fits, update them with `elkana_config.py set clearance.slide=...
  clearance.tested=true`.
- PETG strings more and fits a little tighter than PLA: add ~0.05 mm to slide fits for PETG.
- Snap fits and springs: flexing arms ≥ 1.2 mm thick, long (≥ 10× the deflection), printed so the layers run
  along the arm; PETG flexes better than PLA.
- Printed threads: use 45° flanks (a 90° included-angle profile), which print without supports; chamfer the
  run-out so no thin feather edge is left.
- Touching parts in an assembly should exactly touch, not overlap by 0.01 mm, or the fit check flags them.

## Verify before showing anything

- Every STL: watertight, positive volume, fits the bed, lying on z = 0, sensible overhang report
  (`<python> <tools>/check.py part.stl ...`).
- Assemblies: parts don't overlap in their assembled positions, including moving positions (drawer pulled
  out, lid open, hinge turned) (`scad.py` does this from `fit_poses`; for Layerling exports use
  `check.py --fit a.stl b.stl@dx,dy,dz`).
- For each split seam, check that the printed joint can assemble, stays retained, and has clearance tight
  enough to limit wobble under the expected load. Distinguish CAD checks from a physically tested fit.
- Strength-critical features are solid (hinges, threads, clips, load paths).
- Look at `preview.png` yourself before showing it.
- Filament: report volume (cm³) or, on a Bambu printer with Bambu Studio installed, real grams and print time
  from `<python> <tools>/slice.py --material pla <scratch>/est.3mf <stls>` (scratch file, not delivered).
