---
name: elkana-generate
description: Design 3D-printable models (STL files) from a plain description, built live in OpenSCAD or Layerling, checked for fit, supports and filament use, and delivered in print orientation for the user's own printer, with a print-ready 3MF and product info for selling it (description, size, print hours, grams, category, two realistic product photos, zipped). Subcommands - convert (turn a picture of any character into a print-ready outlined SVG), clicker (personalized themed mechanical switch clicker), install (sets up OpenSCAD, BOSL2, Layerling, the MCP connector and the check tools on macOS, Windows or Linux, for Claude Code, Codex, Cursor, Gemini CLI, Windsurf, VS Code Copilot and OpenCode), structure (one folder for everything, organized into OpenSCAD, STL, Layerling, 3MF and Product subfolders), filament (record the filaments the user owns; only those colours are used), help (full guide), update (revise an existing design in place), layerling / openscad (choose the tool). Use whenever the user wants to create, design, model or remix something to 3D print, or types /elkana-generate or $elkana-generate.
argument-hint: "[install | structure | filament | help | update | convert | clicker | layerling | openscad] [design name, picture or path] [request]"
---

# elkana-generate

Turns "I need a ..." into print-ready STL files. Ask the design questions, then show two photorealistic
concept previews and wait for explicit approval before creating or editing the CAD model. Clickers and their revisions follow the live Layerling workflow in `recipes/clicker.md`, skip AI images and begin CAD directly. The two-image approval workflow applies
to other new designs, the `update` command and same-chat revisions, in every AI client. Use
`reference/product.md` for the two-image budget and preview review. After approval, build and check the
model in OpenSCAD or Layerling and deliver the print-ready files.

## Route the request

A follow-up that changes a design already built in this conversation uses the **update** workflow
automatically. For clicker revisions, follow the Layerling project rules in `recipes/clicker.md`. For other revisions, keep the original design name, CAD tool, source path and output paths. Carry those details
forward in the chat after each build. Use the new-model workflow only when the user requests a new
design, copy or variant.

Read the first word the user gave after the skill name (in Claude Code it is `$ARGUMENTS`; in Codex,
the words after `$elkana-generate`; in other apps (Cursor, Gemini CLI, VS Code, …), the user's request). Then read the reference file it points to and follow it.
Reference paths are relative to this skill's folder.

| First word | What to do | Read |
|---|---|---|
| `convert` | Turn a picture of a character into an outlined SVG with lines wide enough to print. No concept previews or CAD | `reference/convert.md` |
| `clicker` | Create a themed mechanical clicker with a switch for each letter and the theme motif, up to three colors, directly in live Layerling | `recipes/clicker.md` |
| `install` | Set up or repair everything on this computer, ask the printer questions, then guide the user | `reference/install.md` |
| `structure` | Choose the one folder for all files (subfolders OpenSCAD, STL, Layerling, 3MF, Product) | `reference/structure.md` |
| `filament` | Set or update the filaments the user has (the only colours the AI may use) | `reference/filament.md` |
| `update` | Update an existing design in place, including from another chat | `reference/generate.md`, section 6 |
| `help` | Show the full user guide | `reference/help.md` (present it to the user, formatted; don't run anything) |
| `layerling` | New model, built in Layerling (don't ask which tool) | `reference/generate.md`, then `reference/layerling.md` |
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
zip) read `reference/product.md`. Reuse the approved preview pair as the product images.

## Layerling projects

Save one editable `<name>.lyl` per design. Put the print layout on the first plate and any additional
print plates. Put assembled views on separately named reference plates in the same project. Only the
print plates feed print checks, print STLs and slicer output. See `reference/layerling.md`.

## Where things live

- Settings: `~/.elkana/config.json` (Windows: `%USERPROFILE%\.elkana\config.json`): printer, nozzle, bed,
  materials, fit clearances, workspace folder and the paths of every tool. Show them with
  `<python> <tools>/elkana_config.py` and change them with `... elkana_config.py set key=value`.
- `<python>` = `~/.elkana/venv/bin/python` (Windows `%USERPROFILE%\.elkana\venv\Scripts\python.exe`).
- `<tools>` = `~/.elkana/tools` (`scad.py`, `check.py`, `render.py`, `slice.py`, `make_3mf.py`, `product.py`, `lyl.py`, `layerling_app.py`, `cad.py`, `outline.py`).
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
