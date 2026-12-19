---
name: elkana-generate
description: Design printable models in live Layerling (with Blender shaping the free-form parts) or OpenSCAD and deliver checked STLs, a configured 3MF and a product ZIP with images and listing details. Use regenerate for an original Layerling design inspired by an STL or 3MF, update for an existing design, clicker for themed mechanical switch clickers, and convert for printable SVG outlines from pictures. Use calculate to automatically slice and price the current model in pesos. Use layerling update to check and install local application updates, and git to connect a product repository. Modeling chats use dedicated editors and package two realistic listing photographs. Other commands select or install tools, organize the workspace, record filament or show help.
argument-hint: "[install | layerling update | git | structure | filament | help | update | regenerate | convert | clicker | calculate | layerling | openscad] [design name, picture or path] [request]"
---

# elkana-generate

Every generated or revised physical product, including clickers, gets exactly two realistic listing images in its product ZIP. Follow `reference/product.md` for the hero and feature view. Clicker and regenerate start directly in Layerling and make their listing images from the finished design. Other model workflows use the approved concept pair when it represents the finished product accurately.

For every model brief, proactively suggest colours for distinct parts or features using rule 5 in `reference/design-rules.md`. A single-piece print can also use AMS accents.

## Route the request

A follow-up that changes a design already built in this conversation uses the **update** workflow
automatically. For clicker revisions, follow the Layerling project rules in `recipes/clicker.md`. For other revisions, keep the original design name, CAD tool, source path and output paths. Carry those details
forward in the chat after each build. Use the new-model workflow only when the user requests a new
design, copy or variant.

Match the exact `layerling update` command before the `layerling` design route. Read the first word the user gave after the skill name (in Claude Code it is `$ARGUMENTS`; in Codex,
the words after `$elkana-generate`; in other apps (Cursor, Gemini CLI, VS Code, …), the user's request). Then read the reference file it points to and follow it.
Reference paths are relative to this skill's folder.

| First word | What to do | Read |
|---|---|---|
| `layerling update` (exact two-word command) | Check upstream and install the local Layerling application update | `reference/maintenance.md` |
| `git` | Connect or change the destination repository for finished products | `reference/publishing.md` |
| `regenerate` | Read the purpose and fit requirements from an STL or 3MF, then design a new product from scratch in live Layerling | `recipes/regenerate.md` |
| `calculate` | Calculate per-item and total costs for the current model, automatically slicing it when needed | `reference/calculate.md` |
| `convert` | Turn a picture of a character into an outlined SVG with lines wide enough to print. No concept previews or CAD | `reference/convert.md` |
| `clicker` | Create one or a bulk set of cute 3D keychain clickers (base + moving cap sculpted in Blender, on an MX-style switch), up to three of the user's colours, optimised for AMS, in one Layerling project with a plate per category | `recipes/clicker.md` |
| `install` | Set up or repair everything on this computer, ask the printer questions, then guide the user | `reference/install.md` |
| `structure` | Choose the one folder for all files (subfolders OpenSCAD, STL, Layerling, 3MF, Product) | `reference/structure.md` |
| `filament` | Set or update the filaments the user has (the only colours the AI may use) | `reference/filament.md` |
| `update` | Update an existing design in place, including from another chat | `reference/generate.md`, section 6 |
| `help` | Show the full user guide | `reference/help.md` (present it to the user, formatted; don't run anything) |
| `layerling` | New model of any kind, built in Layerling with Blender shaping its free-form parts (don't ask which tool) | `reference/generate.md`, then `reference/layerling.md` and `reference/blender.md` |
| `openscad` | New model, built in OpenSCAD (don't ask which tool) | `reference/generate.md`, then `reference/openscad.md` |
| a new-model request, or no request and no active design | New model; ask which tool as part of the questions | `reference/generate.md` |
| a recipe name (see `recipes/`) | A specialised generator, e.g. a future `keychain` | `recipes/<name>.md`, which builds on `reference/generate.md` |

For a new model, the rest of the words describe what to make. For `update`, use
`update <design name or source path> <requested changes>`, or `update <requested changes>` when the
target is clear from the chat. If the design or requested change is missing, ask for the missing detail.

Always read `reference/design-rules.md` before designing anything: it holds the rules every model follows.
For connectors, moving parts and closures, also read `reference/mechanical.md`.
For the 3MF and its print settings read `reference/print-settings.md`; for colours, the user's filaments
(`elkana_config.py filament`, see `reference/filament.md`); for the product info (shop text, pictures,
zip) read `reference/product.md`. After verifying the final ZIP, publish every configured non-clicker product using `reference/publishing.md`. Clickers receive the same gallery and local ZIP.

## Clickers are sculpted in live Blender

Every clicker design, one or a batch of 50, is sculpted in Blender while the user watches: start with
`<python> <tools>/blender_live.py --check` (it opens Blender) and run each sculpt through `blender_live.py`.
Don't judge from the chat's tool list whether Blender is connected, and don't reuse earlier kit-only designs
to save time. Details and the only exceptions are in `recipes/clicker.md`, section 3.

## Layerling designs use Blender too

Every Layerling design (`layerling`, `regenerate`, Layerling updates, plain requests built in Layerling),
whatever the object, is made with Blender and Layerling together: Blender shapes the free-form parts
(curves, turned and lofted bodies, grips, organic and sculpted forms) live in the user's open Blender,
Layerling adds every exact feature (holes, threads, fits, hinges, text), the plates and the checks.
Follow `reference/blender.md`; skip Blender only for an all-crisp design, said in the plan.

## Layerling projects

Each chat owns one dedicated editor on the shared local server. Claim the design and bind its project ID and editor number as described in `reference/layerling.md`.

Save one editable `<name>.lyl` per design. Put the print layout on the first plate and any additional
print plates. Put assembled views on separately named reference plates in the same project. Only the
print plates feed print checks, print STLs and slicer output. See `reference/layerling.md`.

## Where things live

- Settings: `~/.elkana/config.json` (Windows: `%USERPROFILE%\.elkana\config.json`): printer, nozzle, bed,
  materials, fit clearances, workspace folder and the paths of every tool. Show them with
  `<python> <tools>/elkana_config.py` and change them with `... elkana_config.py set key=value`.
- `<python>` = `~/.elkana/venv/bin/python` (Windows `%USERPROFILE%\.elkana\venv\Scripts\python.exe`).
- `<tools>` = `~/.elkana/tools` (`scad.py`, `check.py`, `render.py`, `slice.py`, `make_3mf.py`, `product.py`, `lyl.py`, `layerling_app.py`, `cad.py`, `outline.py`, `clicker_kit.py`, `clicker_layerling.py`, `clicker_slice.py`, `blender_clicker.py`, `blender_live.py`, `clicker_photo.py`, `blender_model.py`, `blender_layerling.py`).
- `<blender>` = `paths.blender` in the settings: Blender, which sculpts clickers and shapes the free-form parts
  of Layerling designs (live in the user's open Blender through `blender_live.py`, headless only as a fallback).
- Designs: in the user's root folder (`structure`): `<root>/OpenSCAD`, `/STL` (+ preview.png), `/Layerling`,
  `/3MF` and `/Product`, one subfolder per design inside each. Get a design's exact paths with
  `<python> <tools>/elkana_config.py paths <name> --make`. Without a root folder, everything goes to
  `<workspace>/designs/<name>/` (workspace default `~/Documents/Elkana`).
- 3MF: made automatically (sliced, ready to print, with the design's recommended print settings inside)
  when a root folder is set, the printer is a Bambu Lab and Bambu Studio is installed.
- Filaments: the user's spools (`filaments` in the settings); colours are picked only from these.
- Product info lives in `<root>/Product/<name>/` (product.md, product.json and images).
  Outlined SVGs from `convert` go to `<root>/SVG/<name>/`.
  Product archives go to `<root>/Product ZIPs/<name>_product.zip`. Use the `product_zip` path from
  `elkana_config.py paths`. Shop name, link and categories are in `shop` in the settings.

If `~/.elkana/config.json` or `<tools>` is missing, the computer isn't set up yet: tell the user and offer
to run `install` first (`/elkana-generate install` in Claude Code, `$elkana-generate install` in Codex).

## Talking to the user

- Plain words, short. Explain choices in one line each (why this orientation, why this wall).
- Ask with the client's question tool when there is one (Claude Code: AskUserQuestion, up to 4 questions with
  a recommended option first); otherwise as a short numbered list with a recommended default for each, so the
  user can answer "defaults".
- Never start a print and never send anything to the printer: the user slices and prints.
