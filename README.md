# Elkana Generate: install

Elkana Generate is an AI skill that turns "I need a ..." into print-ready 3D files. It builds the model live in
OpenSCAD or Layerling, checks fits, overhangs, bed size and filament, and hands over STLs, a sliced 3MF and
shop-ready product info. For new designs and revisions, it shows two realistic previews and waits for
your approval before building. Approved images go into the product package, and the archives are
collected in the `Product ZIPs` folder under your configured output directory.

This folder installs it on **macOS, Windows and Linux**, into **every AI app it finds** on the computer.

## Install

On each device, [download the repository ZIP](https://github.com/francis0844/elkana-generate/archive/refs/heads/main.zip)
and extract it, or clone the repository with Git. Open the extracted folder and run the installer for that device:

| Computer | Do this |
|---|---|
| **macOS** | Double-click **`install.command`**. If macOS blocks it, right-click it, choose Open, then Open again. Or in Terminal: `bash install.sh` |
| **Windows 10/11** | Double-click **`install.cmd`**. Or in PowerShell: `powershell -ExecutionPolicy Bypass -File install.ps1` |
| **Linux** | In a terminal: `bash install.sh` |

It takes 10 to 20 minutes the first time, mostly to build Layerling. You can run it again at any time: it keeps
what is already there, so running it again is also how you **update** or **repair** an install. It never asks for
administrator rights. On a Mac without Homebrew, and on Linux for system packages, it prints the one line for
you to run yourself.

Every line it prints starts with `OK`, `DONE`, `SKIP` (optional), `WARN` (worth a look) or `MISSING`.
`MISSING` lines tell you exactly what to do. Do it, then run the installer again.

Or let your AI do it. Open any of the apps below and say:

> Install the Elkana Generate skill by running `install.sh` (Windows: `install.ps1`) in `<this folder>`.

## Click-free Layerling projects

After approving a new design, Codex or Claude Code can call `layerling_new_project` to create it
in the open Layerling editor. The tool returns the same editor number and a new project ID. An Elkana
revision keeps the existing project ID. When no editor is connected, the tool uses Elkana's native launcher
on macOS or opens the editor in an app window or browser on Windows and Linux.
On Windows, the Start menu, desktop and MCP tool use the same launcher. Keep one Layerling server
active for that address. The Windows launcher rejects overlapping project creation requests.

On another device, download the latest repository and rerun the **full installer** above. Restart
your AI client so it discovers the tool. A skill-only install or `--apps-only` does not update the launch
scripts. The installer downloads Layerling from its upstream repository on a fresh setup and reuses an
existing installation. Updating Elkana's connector and updating Layerling itself are separate operations.

## Which AI apps

The installer adds two things to every app it finds: the **skill** (the instructions) and the **Layerling
connector** (an MCP server, so the AI can build in the Layerling editor). If an app isn't installed, it is
skipped. Install that app later and run `install.sh --apps-only` (Windows: `install.ps1 -AppsOnly`).

| App | Skill goes to | Connector goes to | How to start a design |
|---|---|---|---|
| Claude Code (terminal, and the Code tab of the Claude desktop app) | `~/.claude/skills` | `claude mcp add --scope user` | `/elkana-generate a hook for a 20 mm rail` |
| Codex (CLI, app, IDE extension) | `~/.codex/skills` | `~/.codex/config.toml` | `$elkana-generate a hook for a 20 mm rail` |
| Cursor | `~/.cursor/skills` | `~/.cursor/mcp.json` | ask in Agent chat: "use elkana-generate to make …" |
| Gemini CLI | `~/.gemini/skills` | `~/.gemini/settings.json` | "use the elkana-generate skill to make …" |
| Windsurf | `~/.codeium/windsurf/skills` | `~/.codeium/windsurf/mcp_config.json` | ask Cascade: "use elkana-generate to make …" |
| VS Code with GitHub Copilot (agent mode) | `~/.copilot/skills` | VS Code user `mcp.json` | ask in agent mode: "use elkana-generate to make …" |
| OpenCode | reads `~/.claude/skills` | `~/.config/opencode/opencode.json` | "use the elkana-generate skill to make …" |
| Other apps that read `~/.agents/skills` | `~/.agents/skills` | (add the connector by hand, below) | depends on the app |
| Claude desktop app, chat | upload `~/.elkana/elkana-generate.zip` in Settings > Capabilities | `claude_desktop_config.json` | see the note below |

**Claude desktop chat and claude.ai:** a chat there runs in Anthropic's cloud, not on your computer. It can't
run OpenSCAD or the check tools, so use the **Code tab** of the desktop app, which runs on your computer. The
Layerling connector does work in chat: the AI can build in Layerling from there.

**Restart each app** after installing (or start a new session) so it loads the skill and the connector.

## Then, once

1. Open your AI app and run the setup questions: `/elkana-generate install` (Codex: `$elkana-generate install`;
   other apps: "run the elkana-generate install"). It asks about your printer, nozzle, bed and materials.
2. Choose one folder for all your files: `/elkana-generate structure`.
3. Tell it which filaments you have: `/elkana-generate filament`.
4. Recommended first print: the clearance test (`/elkana-generate openscad clearance test`), so fits come out right.

Run `/elkana-generate calculate` to get the peso cost and price per finished item for the model discussed in the chat. The command automatically slices an unsliced 3MF, STL or other supported model with Bambu Studio.

The full guide is `/elkana-generate help`, or `elkana-generate/reference/help.md`.

## Options

| macOS / Linux | Windows | What it does |
|---|---|---|
| `bash install.sh --check` | `install.ps1 -Check` | only reports, changes nothing |
| `bash install.sh --dev` | `install.ps1 -Dev` | skips Layerling's production build (computers with little memory) |
| `bash install.sh --apps-only` | `install.ps1 -AppsOnly` | only adds the skill and connector to the AI apps |
| `bash install.sh --apps-only --only cursor,gemini` | `install.ps1 -AppsOnly` then the script below | only those apps |
| `bash install.sh --remove` | `install.ps1 -Remove` | takes the skill and connector out of every AI app (tools and designs stay) |

The app part on its own, with every option (`--list`, `--only`, `--all`, `--check`, `--remove`):
`python3 elkana-generate/scripts/register_clients.py --help`

Each config file it changes is copied once to `<file>.elkana-backup` first.

## Adding the connector to another app by hand

Any app that takes MCP servers can use Layerling. The command is the launcher the installer made:

- macOS / Linux: `~/.elkana/bin/layerling-mcp`
- Windows: `cmd /c %USERPROFILE%\.elkana\bin\layerling-mcp.cmd`

```json
{ "mcpServers": { "layerling": { "command": "/Users/<you>/.elkana/bin/layerling-mcp", "args": [] } } }
```

## What gets installed

| Piece | Where |
|---|---|
| Git, Node.js 22.18+, Python 3.10–3.13 | Homebrew (macOS) · winget (Windows) · your package manager (Linux, you run the printed line) |
| OpenSCAD (development snapshot) + BOSL2 | Applications / Program Files / AppImage, Flatpak or package · BOSL2 in OpenSCAD's library folder |
| Python tools and their environment | `~/.elkana/tools`, `~/.elkana/venv` |
| Layerling editor, starts at login | `~/layerling` · macOS LaunchAgent, Windows Startup, Linux systemd user service |
| Layerling app | macOS `~/Applications/Layerling.app` · Windows Start menu · Linux app menu |
| Settings | `~/.elkana/config.json` |
| Bambu Studio (optional, for 3MF, print time and grams) | install it yourself from bambulab.com; the installer finds it |

Your designs stay on your computer.

## If something goes wrong

- **Layerling not answering**: macOS `launchctl kickstart -k gui/$(id -u)/com.elkana.layerling`, logs in
  `~/Library/Logs/Layerling/`. Windows: `wscript "%USERPROFILE%\.elkana\bin\layerling-server.vbs"`. Linux:
  `systemctl --user restart elkana-layerling`, logs with `journalctl --user -u elkana-layerling`.
- **The AI doesn't see the skill or the Layerling tools**: restart the app. Check with `install.sh --check`.
- **Port 3000 is taken**: set `LAYERLING_PORT=3100` before running the installer.
- **Layerling build fails**: run it again with `--dev`. The build log is `~/.elkana/layerling-build.log`.
