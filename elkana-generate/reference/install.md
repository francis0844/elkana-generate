# Install / repair (`/elkana-generate install`)

Sets up, on macOS, Windows or Linux, for every AI app on the computer (Claude Code, Claude desktop, Codex,
Cursor, Gemini CLI, Windsurf, VS Code Copilot, OpenCode):

| Piece | What for |
|---|---|
| Git, Node.js ≥ 22.18, Python 3.10–3.13 | needed by the rest |
| OpenSCAD (development snapshot) + preferences | parametric models, live preview (automatic reload, Customizer on) |
| BOSL2 library | rounding, threads, hinges, joiners in OpenSCAD |
| Python environment `~/.elkana/venv` | export checks, fit checks, preview renders, slicing estimates |
| Tools `~/.elkana/tools` | scad.py, check.py, render.py, slice.py, make_3mf.py, product.py, lyl.py, layerling_app.py, cad.py, elkana_config.py, clicker_kit.py, blender_clicker.py, blender_live.py, blender_model.py, blender_layerling.py |
| Blender ≥ 4.2 + uv | sculpts the clickers (`recipes/clicker.md` section 3) and shapes the free-form parts of every Layerling design (`blender.md`). macOS: Homebrew (`blender` cask, `uv`); Windows: winget; Linux: printed for the user |
| MCP for Blender add-on | `scripts/setup_blender.py` installs the add-on that ships with the pinned connector package (`mcp-for-blender@2.6.6`) into the folder Blender reports, enables it and saves Blender's preferences. It listens on localhost only, telemetry stays off, its server starts when Blender opens. Then a headless test: a clicker sculpt and a turned model part |
| Layerling in `~/layerling` | local copy of the Layerling editor, built for production |
| Layerling server at login | macOS LaunchAgent `com.elkana.layerling`; Windows Startup shortcut; Linux systemd user service `elkana-layerling` |
| "Layerling" app | macOS `~/Applications/Layerling.app`, a native window built with swiftc (one dedicated editor per chat); Windows Start menu and desktop shortcuts to the same app launcher (Edge or Chrome) |
| MCP connectors `layerling` and `blender` + the skills | `scripts/register_clients.py` adds the connectors (`blender` runs `uvx mcp-for-blender@2.6.6`) and the skills (`elkana-generate`, Layerling's `layerling-mcp-skill`) to every AI app it finds: Claude Code, Claude desktop (connector + an upload zip), Codex, Cursor, Gemini CLI, Windsurf, VS Code Copilot, OpenCode, `~/.agents/skills`. Token kept in a private file |
| Settings `~/.elkana/config.json` | printer, nozzle, bed, materials, filaments, clearances, workspace, folder structure, tool paths |

Everything is idempotent: what exists is kept (an existing Layerling install or app is reused), so running
install again is also the way to **update** the skill and tools or **repair** a broken setup.

## 1. Tell the user what's about to happen

One short paragraph: what gets installed, that it takes roughly 10–20 minutes the first time (Layerling's
build and the Blender download, about 400 MB, are the slow parts), that nothing needs administrator rights except possibly Homebrew on a Mac (their
password, typed by them), and that their designs stay on their computer.

## 2. Run the installer

Find this skill's folder (the folder containing this file's `reference/`), then:

- **macOS**: `bash "<skill>/scripts/install.sh"`
- **Windows** (PowerShell): `powershell -ExecutionPolicy Bypass -File "<skill>\scripts\install.ps1"`
- **Linux**: `bash "<skill>/scripts/install.sh"` (it hands over to `install-linux.sh`; system packages are
  printed for the user to install, never installed with sudo by the AI)
- **Only the AI apps** (tools already there, or a new AI app was installed):
  `<python> "<skill>/scripts/register_clients.py"` (`--list`, `--only cursor,gemini`, `--check`, `--remove`, `--no-blender`)
- **Only Blender** (add-on, test sculpt, paths): `<python> "<skill>/scripts/setup_blender.py"` (`--check`,
  `--blender <path>`), then `register_clients.py` again for the connector

Run it in the background or with a long timeout (≥ 20 min); show progress to the user now and then.
`--check` / `-Check` only reports. `--dev` / `-Dev` skips Layerling's production build (use it if the build
fails on a low-memory machine).

Read the status lines: `OK` / `DONE` fine, `SKIP` optional, `WARN` worth a mention, `MISSING` = something only
the user can do (it says how). Exit code 0 = ready, 2 = see "STILL TO DO".

Never type passwords for the user and never bypass a system prompt: if Homebrew or the macOS developer tools
need installing, give the user the exact line or button, wait, then run the installer again.

## 3. Ask the printer questions (first install, or when `configured` isn't true)

Ask in one round, each with a recommended default (use the question tool if there is one):

1. **Printer** (brand + model) - sets the bed size. Common beds (check against the maker's spec):
   Bambu Lab X1C / X1E / P1S / P1P / P2S / A1 256×256×256 · A1 mini 180×180×180 · H2D 350×320×325 ·
   Prusa MK4/MK4S 250×210×220 · Prusa CORE One 250×220×270 · Prusa MINI+ 180×180×180 ·
   Creality K1/K1C 220×220×250 · K1 Max 300×300×300 · Ender-3 V3 220×220×250 · Elegoo Neptune 4 Pro 225×225×265.
   Anything else: ask for the bed size.
2. **Nozzle** (default 0.4 mm).
3. **Materials** they print (default PLA and PETG) and the **filament brand/line** for colour names
   (default the printer's own, e.g. Bambu Basic).
4. **Build plate** (e.g. Textured PEI), and the **workspace folder** for designs (default `~/Documents/Elkana`).

Save (values are JSON where needed):

```
<python> <tools>/elkana_config.py set printer.brand="Bambu Lab" printer.model=P2S printer.nozzle=0.4 \
  'printer.bed=[256,256,256]' 'printer.materials=["PLA","PETG"]' 'printer.filament_brand="Bambu Basic"' \
  'printer.plate="Textured PEI"' 'workspace="/Users/me/Documents/Elkana"' configured=true
```

(On Windows quote each argument with double quotes and escape inner quotes, or write the JSON file
directly; keep the existing `paths` section.) Then create `<workspace>/designs`.

Then ask the folder question from `structure.md` (one folder for everything) and the filament question from
`filament.md` (which spools they have), in the same round if the question tool allows, otherwise right
after, and save them. Also ask whether they sell their prints: if yes, their shop's name, link and product
categories (`elkana_config.py set 'shop.name="..."' 'shop.url="..."' 'shop.categories=[...]'`; read the
categories from the shop page when they give a link); if no, product info is still made, with plain
categories (`shop.product_info=false` turns it off).

## 4. Check it works

- `<python> <tools>/elkana_config.py` shows the settings and paths.
- OpenSCAD: build the clearance test into a scratch folder:
  copy `<templates>/clearance_test.scad` to `<workspace>/designs/clearance_test/`, add nothing, and run
  `openscad -o <scratch>/bar.stl -D 'part="bar"' clearance_test.scad` (quick smoke test).
- Blender: the installer's `clicker sculpt test in Blender` line is OK. With Blender open, port 9876 on
  127.0.0.1 is listening and `claude mcp get blender` (Claude Code) says Connected.
- Layerling: the server answers at `paths.layerling_url`; `<python> <tools>/layerling_app.py new` opens the
  app with a fresh design and returns its editor number and project ID. The MCP equivalent is `layerling_new_project`.

## 5. Finish with a guide for the user

Tell them, briefly and only what applies:

1. **Restart their AI apps** (Claude Code, Codex, Cursor, …, or start a new session) so the `layerling` MCP tools
   and the skill load. In apps without slash commands they start with "use elkana-generate to make …".
2. **What they still have to do**: anything the installer listed as MISSING (with its exact step).
3. **Opening the tools**: the **Layerling** app (Applications / Start menu); it starts the server if needed
   and must have a design open while the AI builds in it. **Blender** must be open while the AI sculpts a
   clicker live; the AI clears the scene that is open in it, so keep other Blender work saved and closed. **OpenSCAD** opens by itself when a design starts.
4. **Recommended first print**: the clearance test (`/elkana-generate openscad clearance test`) to calibrate
   fits; tell the AI which hole slides and which is snug.
5. **How to start**: `/elkana-generate a desk hook for a 20 mm rail` (Codex: `$elkana-generate ...`),
   `/elkana-generate layerling ...`, `/elkana-generate openscad ...`, `/elkana-generate help`.
6. Where their designs and settings live, and that running install again updates everything.

## Troubleshooting

- Two Layerling launchers on Windows: the Elkana Start menu and desktop shortcuts should point to
  `%USERPROFILE%\.elkana\bin\layerling-app.vbs`. Keep one server active on the configured address.
  If an older standalone task also starts Layerling there, verify which server is active before
  disabling its duplicate startup entry. Keep existing project files and browser profiles.

- Layerling not answering: macOS `launchctl kickstart -k gui/$(id -u)/com.elkana.layerling`, logs in
  `~/Library/Logs/Layerling/`; Windows run `wscript "%USERPROFILE%\.elkana\bin\layerling-server.vbs"`, log in
  `%USERPROFILE%\.elkana\layerling-server.log`. Build problems: `~/.elkana/layerling-build.log`; retry with
  `--dev`.
- `layerling_list_editors` empty: a design must be open in the app; after a server restart reload the app page.
- MCP tools missing in the AI: restart the client; check `claude mcp list` / `~/.codex/config.toml`. Meanwhile
  use `lyl.py`.
- Blender connector fails to connect: open Blender (its add-on server starts with it). Check Edit >
  Preferences > Add-ons > "MCP for Blender" is ticked and the N panel's MCP tab shows the server running
  on port 9876. Only one AI app can drive Blender at a time. Without it, clickers still sculpt headless.
- Blender add-on outdated after an update of the pinned connector version: run `uvx mcp-for-blender@<version>
  install-addon`, then restart Blender.
- Port 3000 taken by another program: set `LAYERLING_PORT=3100` before running the installer.
- OpenSCAD without the Manifold backend (old stable version): it still works, just slower; install the
  development snapshot for speed.
- Updating Layerling: use `layerling update` and follow `maintenance.md` to verify installation and activation.
