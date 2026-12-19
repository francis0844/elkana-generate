# elkana-generate: help

**elkana-generate** turns a plain description into 3D-printable files. Tell it what you need ("a wall hook
for a 20 mm rail", "a stackable drawer 80 mm wide") and the AI:

1. **Asks** the questions needed to understand the design, including fit, size, materials and colours.
2. **For clickers and regenerate requests, opens the live Layerling project immediately after the brief. For other designs, shows two realistic concept previews** for approval before creating or editing CAD. One shows the
   product in real-world use, and the other shows the same design from another angle.
3. **Builds the model** in OpenSCAD or Layerling. Checks fit, bed size, supports and filament.
4. **Delivers** print-ready STLs, a 3MF when configured, and the product package with the images specified by the selected workflow.

Different chats can model concurrently, each in its own Layerling editor. Every finished model has a realistic hero photo and a second photo showing a different angle, movement, modular connection or stacking arrangement.

You slice and print it yourself: it never sends anything to your printer.

## Commands

In **Claude Code** type them as shown. In **Codex** write `$elkana-generate` instead of `/elkana-generate`
(e.g. `$elkana-generate install`), or just ask "use elkana-generate to ...".

| Command | What it does |
|---|---|
| `/elkana-generate install` | First-time setup or repair/update: installs OpenSCAD, the BOSL2 library, Layerling (with an app that starts it), a Python toolchain for checks and previews, connects Layerling to your AI (MCP), asks about your printer, then tells you what's left to do. Safe to run again any time. |
| `/elkana-generate <what you want>` | Design something new. The AI asks its questions, including whether to build it in OpenSCAD or Layerling, with a recommendation. |
| `/elkana-generate openscad <what you want>` | Same, built in OpenSCAD (no tool question). |
| `/elkana-generate layerling <what you want>` | Same, built in Layerling (no tool question), for any kind of object. Blender opens too and shapes the curved, organic or sculpted parts while you watch; Layerling adds the exact holes, fits and text and makes the print plates. |
| `/elkana-generate layerling update` | Check for a Layerling application update, install it locally and verify the running version. |
| `/elkana-generate git [repository]` | Connect an accessible repository for 3MFs and product ZIPs. Clickers stay local. |
| `/elkana-generate calculate [design or sliced 3MF]` | Calculate the peso cost and price per finished item from the most recent slice in this chat, including filament, time, electricity, allowances and margin. |
| `/elkana-generate update <design name or source path> <changes>` | Revise that design in place, including from a new conversation. |
| `/elkana-generate structure` | Choose one folder for all your files. It's organized into `OpenSCAD`, `STL`, `Layerling`, `3MF` and `Product` subfolders, with a subfolder per design in each. Run it again any time to see or change it. |
| `/elkana-generate filament` | Tell it which filament spools you have (material + colour). From then on the AI suggests and uses only those colours. Run it again whenever you buy or use up a spool: it updates the list. |
| `/elkana-generate clicker [brief]` | One clicker ("a frog") or a bulk set ("20 cute animals"). Each is a 3D keychain sculpted in Blender: the body holds a switch and the head or lid clicks. Same switch seat and cap connector every time, up to three of your colours, fewest AMS changes. Bulk goes in one Layerling project with a plate per category, plus a one-keychain 3MF per design for made-to-order printing. |
| `/elkana-generate regenerate <STL or 3MF> [brief]` | Use the reference to understand the job and required fits. Recreate useful mechanisms and moving parts in Layerling and design an original product around them. The product ZIP includes two realistic listing images and the product details. |
| `/elkana-generate convert <picture> [size]` | Turn a picture of any character into an outlined SVG (and transparent PNG) with lines wide enough to print, at a real mm size. |
| `/elkana-generate help` | This guide. |

Examples:

```
/elkana-generate a phone stand for an iPhone 16 Pro Max, adjustable angle
/elkana-generate openscad a stackable drawer, 80 mm wide and 40 mm high
/elkana-generate layerling a minimalist pen cup with my initials
/elkana-generate regenerate remote_tray.3mf design a compact way to store the same remotes
/elkana-generate openscad clearance test
/elkana-generate update desk_hook make the opening 22 mm
/elkana-generate calculate
/elkana-generate convert C:\Pictures\my_character.png 34 mm
```

## OpenSCAD or Layerling?

| | **OpenSCAD** | **Layerling + Blender** |
|---|---|---|
| Best for | mechanical parts: exact sizes, fits, hinges, threads, drawers, things you'll resize | shape-based designs, curved, organic or sculpted forms, and designs you want to tweak by hand afterwards |
| You see | the code and the live 3D preview update as the AI saves | Blender shaping the free-form parts, then every shape appear in the Layerling editor |
| Changing it later | drag the Customizer sliders, or ask the AI | push, drag, round edges yourself, or ask the AI (shaped parts are changed in their Blender script and swapped in, keeping their holes) |
| Fit checking | automatic, in every position | the AI exports and checks the parts |
| Where it opens | the OpenSCAD app | the Layerling app, one dedicated editor per chat on the shared local server |
| AI usage | lower (one script) | higher (every shape is a step), about 1.5–3× |

Not sure? Run plain `/elkana-generate` and take the recommendation.

## What every design follows

- **Questions first**: nothing is built before you've answered (or said "defaults").
- **Saved where you want**: every file goes into your chosen folders automatically (see `structure`).
- **Least filament, full strength**: walls sized to the load, open frames instead of solid slabs, strong parts
  kept solid; the saving is reported.
- **One piece by default**. The skill uses removable supports where needed and explains where and why.
- **Printed joints for necessary splits**. Snug, retained dovetails, locking snaps and printed bolts keep
  the assembly secure. Drawer hardware and wall-mounting screws are allowed where needed.
- **Mechanical parts** use dry assembly by default, with snug closures and accessible grips.
  The skill checks assembly, retention and motion, and provides a small test print for unproven critical fits.
- **Print orientation**: STLs come ready to print.
- **Colours**: a recommended main colour + accent, chosen only from the spools you have (see `filament`),
  with the reason.
- **Product info**: a buyer-facing name and description, the category (from your shop's categories), sizes,
  print hours, grams and two realistic product photos, zipped per design. Text and print estimates can
  be updated independently of the photos.
- **Print settings**: layer height, walls, infill, brim, ironing and supports picked for each design, with
  the reason, saved inside the 3MF so Bambu Studio opens ready to print.
- **As many plates as needed**: a design is never squeezed to fit one plate; you're told what goes on each.
- **Fits** use your printer's clearances. Print the **clearance test** once and tell the AI which hole fits,
  and every later design fits better.

## What you get, and where

Files go into the folder you chose with `/elkana-generate structure`, organized by type, each design in its
own subfolder. Product ZIPs share one folder:

| Subfolder | Files for a design called `desk_hook` |
|---|---|
| `STL/` | `desk_hook/*.stl` (one per part, in print orientation) and `desk_hook/preview.png` |
| `OpenSCAD/` | `desk_hook/desk_hook.scad`: the editable source with its sliders |
| `Layerling/` | `desk_hook/desk_hook.lyl` with print plates first and the assembled view on a reference plate |
| `3MF/` | `desk_hook/desk_hook_PLA.3mf`: sliced with the recommended settings, ready to send to a Bambu Lab printer from Bambu Studio; `desk_hook_print.json` lists those settings |
| `Product/` | `desk_hook/product.md` (name, description, size per piece, print hours, grams, category, other materials), `product.json` (the same, for a shop import), `images/` (two realistic product photos, main and alternate angle) |
| `Product ZIPs/` | `desk_hook_product.zip`, with the product information and images in one file |

3MFs are made automatically once the folder is set, if you print on a Bambu Lab printer and have Bambu Studio
installed; they use the material and colour you agreed for that design. Ask for a different setting
("use 4 walls", "add a brim") and the 3MF is remade without rebuilding the model. Before you set folders, everything goes to
`<workspace>/designs/<name>/` (workspace default: `Documents/Elkana`).

In the same conversation, say "make it 10 mm taller" or "round the corners" and the AI updates the
current design automatically. In a new conversation, use `update` with the design name or source path.
For revisions, you also get two previews of the proposed change before the AI edits the existing project.
Request revised images explicitly if you want another preview round.

## Your settings

`~/.elkana/config.json` (Windows `%USERPROFILE%\.elkana\config.json`) holds your printer, nozzle, bed size,
materials, filament brand, your filament spools, fit clearances, design folder, your shop (name, link,
categories) and tool locations. Ask the AI to change them
("my nozzle is now 0.6", "I switched to a Prusa MK4S"), or run install again.

## Requirements

- macOS 13+ or Windows 10/11, about 3 GB free space, internet for the install.
- Claude Code (CLI, desktop app Code tab, or IDE extension) or Codex. A chat in the browser can't install
  anything or open the apps.
- Optional: Bambu Studio, for the ready-to-print 3MF files and print time / gram estimates on Bambu Lab printers.

## Troubleshooting

- **The AI can't see the new-project tool**: run the full installer from the latest Elkana download
  and restart the AI client. For a new design, `layerling_app.py new` is the command-line equivalent.
- **Layerling opened in a browser tab**: run `/elkana-generate install` again; it upgrades the Layerling app
  so designs always open in its own window (on a Mac it needs the Xcode command line tools).
- **Layerling won't open**: run `/elkana-generate install` again; it repairs the server and the app.
- **OpenSCAD preview doesn't update**: in OpenSCAD turn on Design → Automatic Reload and Preview.
- **Parts too tight or loose**: print the clearance test and report which hole fits.

## Coming later

Specialised generators (clickers, keychains and more) will appear as extra commands, e.g.
`/elkana-generate keychain ...`. They follow the same questions, checks and delivery.
