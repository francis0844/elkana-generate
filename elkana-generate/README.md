# elkana-generate

An AI skill for **Claude Code**, **Codex**, **Cursor**, **Gemini CLI**, **Windsurf**, **VS Code Copilot** and **OpenCode** that designs 3D-printable models from a plain description,
builds them live in **OpenSCAD** or **Layerling**, checks them (fits, supports, bed size, filament) and
delivers print-ready STLs for your printer. Works on **macOS**, **Windows** and **Linux**.

## Get started

1. Put this `elkana-generate` folder anywhere on your computer (e.g. Downloads).
2. Open Claude Code (or the Code tab of the Claude desktop app) or Codex, and say:

   > Install the elkana-generate skill from `<path to this folder>` by running its installer.

   or run the installer yourself:
   - macOS (Terminal): `bash <path>/elkana-generate/scripts/install.sh`
   - Windows (PowerShell): `powershell -ExecutionPolicy Bypass -File <path>\elkana-generate\scripts\install.ps1`

3. Restart Claude Code / Codex, then run `/elkana-generate install` (Codex: `$elkana-generate install`) once:
   it finishes the setup, asks about your printer and tells you anything left to do.
4. Choose where files go: `/elkana-generate structure` (one folder, organized into OpenSCAD, STL, Layerling, 3MF and Product).
5. Tell it which filaments you have: `/elkana-generate filament` (only those colours get suggested).
6. Make something: `/elkana-generate a hook for a 20 mm rail`.

7. Build an original Layerling design from a reference model with `/elkana-generate regenerate <STL or 3MF> [brief]`.
8. Turn a character picture into printable outlines: `/elkana-generate convert <picture>`.
9. Calculate the print cost for the current model, slicing it automatically when needed: `/elkana-generate calculate`.

Use `/elkana-generate layerling update` to update the local app and `/elkana-generate git` to configure product publication. Each modeling chat uses its own Layerling editor. Every finished product ZIP contains a realistic hero and feature photo.

`/elkana-generate help` explains everything in detail (also in `reference/help.md`).

## What's inside

- `SKILL.md`: the skill (routes `install`, `structure`, `filament`, `help`, `regenerate`, `convert`, `calculate`, `layerling`, `openscad`, and new designs)
- `reference/`: the workflow, design rules, OpenSCAD and Layerling guides, install guide, help
- `scripts/install.sh`, `scripts/install.ps1`: installers (idempotent; run again to update)
- `tools/`: Python tools copied to `~/.elkana/tools` (build/check OpenSCAD designs, check STLs, render previews,
  Bambu Studio estimates, a Layerling MCP script client, picture-to-outline SVG)
- `templates/`: a clearance test and an example parametric design
- `recipes/`: specialised generators (add your own, see `recipes/README.md`)

Layerling is by henmedia (https://github.com/henmedia/layerling), OpenSCAD from https://openscad.org,
BOSL2 from https://github.com/BelfrySCAD/BOSL2: the installer downloads them from their official sources.
