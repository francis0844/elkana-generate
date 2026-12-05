#!/bin/bash
# Elkana Generate - installer for macOS and Linux, for every AI app on this computer
# (Claude Code, Claude desktop, Codex, Cursor, Gemini CLI, Windsurf, VS Code Copilot, OpenCode).
#
#   bash install.sh                 install or update everything (tools, OpenSCAD, Layerling, the skill)
#   bash install.sh --check         only report what is installed, change nothing
#   bash install.sh --dev           skip Layerling's production build (low-memory computers)
#   bash install.sh --apps-only     only add the skill + connector to the AI apps (tools already installed)
#   bash install.sh --remove        take the skill + connector out of every AI app (tools stay)
HERE="$(cd "$(dirname "$0")" && pwd)"
SKILL="$HERE/elkana-generate"
[ -f "$SKILL/SKILL.md" ] || { echo "The elkana-generate folder must sit next to this file."; exit 1; }
chmod +x "$SKILL"/scripts/*.sh 2>/dev/null

APPS=0; REMOVE=0; PASS=()
for a in "$@"; do
  case "$a" in --apps-only) APPS=1 ;; --remove) REMOVE=1 ;; *) PASS+=("$a") ;; esac
done
if [ $APPS = 1 ] || [ $REMOVE = 1 ]; then
  PY="$HOME/.elkana/venv/bin/python"; [ -x "$PY" ] || PY="$(command -v python3)"
  [ -n "$PY" ] || { echo "Python 3 is needed. Run  bash install.sh  first."; exit 1; }
  R=(); [ $REMOVE = 1 ] && R+=(--remove)
  exec "$PY" "$SKILL/scripts/register_clients.py" --skill "$SKILL" ${R[@]+"${R[@]}"} ${PASS[@]+"${PASS[@]}"}
fi
case "$(uname)" in
  Darwin) exec bash "$SKILL/scripts/install.sh" ${PASS[@]+"${PASS[@]}"} ;;
  Linux)  exec bash "$SKILL/scripts/install-linux.sh" ${PASS[@]+"${PASS[@]}"} ;;
  *)      echo "On Windows, double-click install.cmd (or run install.ps1 in PowerShell)."; exit 1 ;;
esac
