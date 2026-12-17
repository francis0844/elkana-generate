#!/bin/bash
# elkana-generate installer for macOS.
# Sets up everything the skill needs, skips whatever is already there, and can be run again
# at any time (it then updates the skill and the tools).
#
#   bash scripts/install.sh            install / update
#   bash scripts/install.sh --check    only report what is installed, change nothing
#   bash scripts/install.sh --dev      run Layerling as a dev server (no production build; slower to load)
#
# Every step prints one status line:  OK | DONE | SKIP | MISSING (with the fix) | WARN
# Exit code 0 = ready; 2 = something is MISSING that the user has to do (see the summary).

set -u
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ELKANA_HOME="${ELKANA_HOME:-$HOME/.elkana}"
PORT="${LAYERLING_PORT:-3000}"
URL="http://127.0.0.1:$PORT"
CHECK=0; DEV=0
for a in "$@"; do
  case "$a" in --check) CHECK=1 ;; --dev) DEV=1 ;; esac
done

MISSING=()
ok()   { printf 'OK      %s\n' "$1"; }
done_() { printf 'DONE    %s\n' "$1"; }
skip() { printf 'SKIP    %s\n' "$1"; }
warn() { printf 'WARN    %s\n' "$1"; }
miss() { printf 'MISSING %s\n' "$1"; MISSING+=("$1"); }
have() { command -v "$1" >/dev/null 2>&1; }
run()  { if [ $CHECK = 1 ]; then return 1; fi; "$@"; }

[ "$(uname)" = "Linux" ] && exec bash "$SKILL_DIR/scripts/install-linux.sh" "$@"
[ "$(uname)" = "Darwin" ] || { echo "This installer is for macOS and Linux. On Windows run scripts/install.ps1."; exit 1; }
echo "elkana-generate installer (macOS)  skill: $SKILL_DIR  home: $ELKANA_HOME"
[ $CHECK = 1 ] && echo "(check only: nothing will be changed)"
mkdir -p "$ELKANA_HOME/bin" 2>/dev/null

# Homebrew puts things in /opt/homebrew (Apple silicon) or /usr/local (Intel).
for p in /opt/homebrew/bin /usr/local/bin "$HOME/.local/bin"; do
  case ":$PATH:" in *":$p:"*) ;; *) [ -d "$p" ] && PATH="$p:$PATH" ;; esac
done
export PATH
BREW=""; have brew && BREW="$(command -v brew)"

need_brew() {  # $1 = what needs it
  if [ -z "$BREW" ]; then
    miss "Homebrew (needed to install $1). Open Terminal and run: /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"  - it asks for your Mac password. Then run the install again."
    return 1
  fi
}

# ---------- 1. Git ----------
if git --version >/dev/null 2>&1; then ok "Git $(git --version | awk '{print $3}')"
elif [ $CHECK = 1 ]; then miss "Git"
elif [ -n "$BREW" ]; then brew install git >/dev/null && done_ "Git (Homebrew)" || miss "Git: brew install git failed"
else xcode-select --install >/dev/null 2>&1; miss "Git: macOS is offering the Command Line Developer Tools in a window - click Install, wait, then run the install again."
fi

# ---------- 2. Node.js >= 22.18 ----------
node_ok() { have node && node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=18)?0:1)'; }
if node_ok; then ok "Node.js $(node -v)"
elif [ $CHECK = 1 ]; then miss "Node.js 22.18 or newer"
elif need_brew "Node.js"; then
  brew install node >/dev/null 2>&1; brew upgrade node >/dev/null 2>&1; hash -r
  node_ok && done_ "Node.js $(node -v) (Homebrew)" || miss "Node.js 22.18+: install it from https://nodejs.org (LTS), then run the install again."
fi
NODE="$(command -v node || true)"

# ---------- 3. Python 3.10-3.13 ----------
PY=""
for c in python3.12 python3.13 python3.11 python3.10 python3; do
  if have "$c" && "$c" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then PY="$(command -v $c)"; break; fi
done
if [ -n "$PY" ]; then ok "Python $("$PY" -V 2>&1 | awk '{print $2}')"
elif [ $CHECK = 1 ]; then miss "Python 3.10-3.13"
elif need_brew "Python"; then
  brew install python@3.12 >/dev/null 2>&1; hash -r
  PY="$(command -v python3.12 || true)"
  [ -n "$PY" ] && done_ "Python 3.12 (Homebrew)" || miss "Python 3.12: install it from https://www.python.org/downloads/ then run the install again."
fi

# ---------- 4. OpenSCAD (nightly: has the fast Manifold backend) ----------
find_openscad() {
  for c in /Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD /Applications/OpenSCAD-Nightly.app/Contents/MacOS/OpenSCAD "$HOME/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD"; do
    [ -x "$c" ] && { echo "$c"; return; }
  done
  have openscad && command -v openscad
}
OPENSCAD="$(find_openscad)"
if [ -n "$OPENSCAD" ]; then ok "OpenSCAD ($OPENSCAD)"
elif [ $CHECK = 1 ]; then miss "OpenSCAD"
elif need_brew "OpenSCAD"; then
  brew install --cask openscad@snapshot >/dev/null 2>&1 || brew install --cask openscad >/dev/null 2>&1
  OPENSCAD="$(find_openscad)"
  [ -n "$OPENSCAD" ] && done_ "OpenSCAD (Homebrew)" || miss "OpenSCAD: download the development snapshot from https://openscad.org/downloads.html#snapshots, drag it to Applications, then run the install again."
fi
if [ -n "$OPENSCAD" ] && [ $CHECK = 0 ]; then
  ln -sf "$OPENSCAD" "$ELKANA_HOME/bin/openscad"
  # Live preview while the AI edits the file: reload on save, show the Customizer sliders and the editor.
  defaults write org.openscad.OpenSCAD design.autoReload -int 1
  defaults write org.openscad.OpenSCAD launcher.showOnStartup -int 0
  defaults write org.openscad.OpenSCAD view.hideCustomizer -int 0
  defaults write org.openscad.OpenSCAD view.hideEditor -int 0
  ok "OpenSCAD preferences (automatic reload, Customizer, editor)"
fi

# ---------- 5. BOSL2 library ----------
LIBDIR="$HOME/Documents/OpenSCAD/libraries"
if [ -f "$LIBDIR/BOSL2/std.scad" ]; then
  ok "BOSL2 library"; [ $CHECK = 0 ] && git -C "$LIBDIR/BOSL2" pull -q >/dev/null 2>&1
elif [ $CHECK = 1 ]; then miss "BOSL2 library"
else
  mkdir -p "$LIBDIR" && git clone -q --depth 1 https://github.com/BelfrySCAD/BOSL2.git "$LIBDIR/BOSL2" && done_ "BOSL2 library" || miss "BOSL2: git clone https://github.com/BelfrySCAD/BOSL2.git \"$LIBDIR/BOSL2\""
fi

# ---------- 6. Python environment for checks + previews ----------
VPY="$ELKANA_HOME/venv/bin/python"
if [ -x "$VPY" ] && "$VPY" -c 'import manifold3d, trimesh, numpy, matplotlib, cv2, skimage' 2>/dev/null; then ok "Python environment ($ELKANA_HOME/venv)"
elif [ $CHECK = 1 ]; then miss "Python environment"
elif [ -n "$PY" ]; then
  "$PY" -m venv "$ELKANA_HOME/venv" && "$VPY" -m pip install -q --upgrade pip 2>>"$ELKANA_HOME/pip.log" && \
  "$VPY" -m pip install -q manifold3d trimesh numpy matplotlib scipy opencv-python-headless scikit-image 2>>"$ELKANA_HOME/pip.log" && done_ "Python environment (manifold3d, trimesh, matplotlib)" \
  || miss "Python packages: $VPY -m pip install manifold3d trimesh numpy matplotlib scipy opencv-python-headless scikit-image"
fi

# ---------- 7. Tools + templates ----------
if [ $CHECK = 0 ]; then
  mkdir -p "$ELKANA_HOME/tools" "$ELKANA_HOME/templates"
  cp "$SKILL_DIR"/tools/*.py "$ELKANA_HOME/tools/" && cp -R "$SKILL_DIR"/templates/* "$ELKANA_HOME/templates/" && done_ "tools -> $ELKANA_HOME/tools"
else [ -f "$ELKANA_HOME/tools/scad.py" ] && ok "tools" || miss "tools"
fi

# ---------- 7b. Blender (sculpts clickers) + uv + the MCP for Blender add-on ----------
have_blender() { ls /Applications/Blender*.app/Contents/MacOS/Blender "$HOME"/Applications/Blender*.app/Contents/MacOS/Blender >/dev/null 2>&1 || have blender; }
if ! have_blender && [ $CHECK = 0 ] && need_brew "Blender"; then
  echo "        installing Blender (about 400 MB) ..."
  brew install --cask blender >/dev/null 2>&1 && done_ "Blender (Homebrew)" || warn "brew install --cask blender failed"
fi
if ! have uvx && [ $CHECK = 0 ] && need_brew "uv"; then
  brew install uv >/dev/null 2>&1 && hash -r && done_ "uv (Homebrew)" || warn "brew install uv failed"
fi
if [ -x "$VPY" ]; then
  BARGS=(--elkana-home "$ELKANA_HOME"); [ $CHECK = 1 ] && BARGS+=(--check)
  "$VPY" "$SKILL_DIR/scripts/setup_blender.py" "${BARGS[@]}" || MISSING+=("Blender: see the Blender lines above")
else miss "Blender setup (needs the Python environment first)"
fi

# ---------- 8. Layerling (local copy, starts at login, opens as an app) ----------
responds() { curl -s -o /dev/null --max-time 2 "$URL/" ; }
LDIR=""
for d in "${LAYERLING_DIR:-}" "$HOME/layerling" "$HOME/Library/Application Support/Layerling/mcp-source"; do
  [ -n "$d" ] && [ -f "$d/scripts/layerling-mcp-server.mjs" ] && { LDIR="$d"; break; }
done
TOKEN_FILE="$ELKANA_HOME/layerling-token"
[ -s "$HOME/Library/Application Support/Layerling/mcp-token" ] && [ ! -s "$TOKEN_FILE" ] && TOKEN_FILE="$HOME/Library/Application Support/Layerling/mcp-token"
AGENT="$HOME/Library/LaunchAgents/com.elkana.layerling.plist"

if [ -n "$LDIR" ] && responds; then
  ok "Layerling running at $URL (source: $LDIR)"
elif [ $CHECK = 1 ]; then
  [ -n "$LDIR" ] && miss "Layerling is installed at $LDIR but not running" || miss "Layerling"
elif [ -z "$NODE" ] || ! git --version >/dev/null 2>&1; then
  miss "Layerling (needs Git and Node.js first)"
else
  if [ -z "$LDIR" ]; then
    LDIR="$HOME/layerling"
    echo "        downloading Layerling into $LDIR ..."
    git clone -q https://github.com/henmedia/layerling.git "$LDIR" || { miss "Layerling download failed: git clone https://github.com/henmedia/layerling.git ~/layerling"; LDIR=""; }
  fi
  if [ -n "$LDIR" ]; then
    echo "        installing Layerling's packages (a few minutes) ..."
    (cd "$LDIR" && npm install --no-audit --no-fund >/dev/null 2>&1) || warn "npm install reported errors (see: cd \"$LDIR\" && npm install)"
    MODE=dev
    if [ $DEV = 0 ]; then
      echo "        building Layerling (a few minutes) ..."
      (cd "$LDIR" && npm run build >"$ELKANA_HOME/layerling-build.log" 2>&1) && MODE=start || warn "production build failed (log: $ELKANA_HOME/layerling-build.log) - using the dev server instead"
    fi
    [ -s "$TOKEN_FILE" ] || { openssl rand -hex 24 > "$TOKEN_FILE"; chmod 600 "$TOKEN_FILE"; }
    cat > "$ELKANA_HOME/bin/layerling-server" <<EOF
#!/bin/sh
# Starts the local Layerling server (used by the login item com.elkana.layerling).
cd "$LDIR" || exit 1
export PATH="$(dirname "$NODE"):/usr/bin:/bin:/usr/sbin:/sbin"
export PORT=$PORT HOSTNAME=127.0.0.1 NEXT_TELEMETRY_DISABLED=1
export LAYERLING_MCP_REMOTE=true LAYERLING_MCP_TOKEN="\$(cat "$TOKEN_FILE")"
exec "$NODE" node_modules/next/dist/bin/next $MODE apps/web -p $PORT -H 127.0.0.1
EOF
    chmod 755 "$ELKANA_HOME/bin/layerling-server"
    mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs/Layerling"
    cat > "$AGENT" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.elkana.layerling</string>
  <key>ProgramArguments</key><array><string>/bin/sh</string><string>$ELKANA_HOME/bin/layerling-server</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>LimitLoadToSessionType</key><string>Aqua</string>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/Layerling/server.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/Layerling/server-error.log</string>
</dict></plist>
EOF
    launchctl bootout "gui/$(id -u)" "$AGENT" >/dev/null 2>&1
    launchctl bootstrap "gui/$(id -u)" "$AGENT" && echo "        starting Layerling ..."
    for _ in $(seq 1 90); do responds && break; sleep 2; done
    responds && done_ "Layerling installed ($MODE mode), starts at login, $URL" || miss "Layerling did not start; see ~/Library/Logs/Layerling/server-error.log"
  fi
fi

# Launcher app (only if the user has none yet)
# The Layerling app: a native window (one window, one editor; the AI opens designs in it with
# layerling-app://new). Built with swiftc; without it, a Chrome/Edge app window as a fallback.
APPDIR="$HOME/Applications/Layerling.app"; [ -d "/Applications/Layerling.app" ] && [ ! -d "$APPDIR" ] && APPDIR="/Applications/Layerling.app"
SERVER_LABEL="com.elkana.layerling"
[ -f "$HOME/Library/LaunchAgents/com.layerling.local-server.plist" ] && [ ! -f "$AGENT" ] && SERVER_LABEL="com.layerling.local-server"
if [ -d "$APPDIR" ] && grep -q "layerling-app" "$APPDIR/Contents/Info.plist" 2>/dev/null; then ok "Layerling app ($APPDIR)"
elif [ $CHECK = 1 ]; then miss "Layerling app (native window)"
elif [ -n "$LDIR" ] && command -v swiftc >/dev/null 2>&1; then
  mkdir -p "$(dirname "$APPDIR")"
  [ -d "$APPDIR" ] && mv "$APPDIR" "$ELKANA_HOME/Layerling.app.old.$(date +%s)"
  bash "$SKILL_DIR/scripts/build-layerling-app.sh" "$APPDIR" "$URL" "$SERVER_LABEL" \
    && done_ "Layerling app in $APPDIR (its own window, also in Launchpad/Spotlight)" \
    || warn "could not build the Layerling app; see the swiftc errors above"
elif [ -d "$APPDIR" ]; then warn "Layerling app is an older version (to upgrade: xcode-select --install, then run install again)"
elif [ -n "$LDIR" ]; then
  mkdir -p "$HOME/Applications"
  cat > "$ELKANA_HOME/layerling-app.applescript" <<EOF
-- Fallback (no swiftc): opens the local Layerling in a Chrome/Edge app window; starts the server first.
on isUp()
	try
		do shell script "curl -s -o /dev/null --max-time 1 $URL/"
		return true
	on error
		return false
	end try
end isUp
if not isUp() then
	try
		do shell script "launchctl kickstart gui/\$(id -u)/$SERVER_LABEL"
	end try
	repeat 120 times
		if isUp() then exit repeat
		delay 0.5
	end repeat
end if
tell application "System Events"
	set hasChrome to exists file "/Applications/Google Chrome.app"
	set hasEdge to exists file "/Applications/Microsoft Edge.app"
end tell
if hasChrome then
	do shell script "open -a 'Google Chrome' --args --app=$URL/"
else if hasEdge then
	do shell script "open -a 'Microsoft Edge' --args --app=$URL/"
else
	open location "$URL/"
end if
EOF
  osacompile -o "$HOME/Applications/Layerling.app" "$ELKANA_HOME/layerling-app.applescript" >/dev/null 2>&1 \
    && warn "Layerling app made as a Chrome window (for the native app: xcode-select --install, then run install again)" \
    || warn "could not make the Layerling app; open $URL in Chrome instead"
fi

# ---------- 9. MCP connector launcher (used by every AI app) ----------
WRAP="$ELKANA_HOME/bin/layerling-mcp"
if [ -n "$LDIR" ] && [ $CHECK = 0 ] && [ -x "$VPY" ]; then
  cat > "$WRAP" <<EOF
#!/bin/sh
# Starts Layerling's MCP server for an AI client (Claude Code, Codex). The token stays in a private file.
export LAYERLING_URL="$URL"
[ -s "$TOKEN_FILE" ] && export LAYERLING_MCP_TOKEN="\$(cat "$TOKEN_FILE")"
export LAYERLING_MCP_OPEN_EDITOR=0
exec "$VPY" "$ELKANA_HOME/tools/layerling_mcp.py" "$NODE" "$LDIR/scripts/layerling-mcp-server.mjs"
EOF
  chmod 755 "$WRAP"; done_ "MCP launcher $WRAP"
fi
# ---------- 10. The skill + the connector in every AI app (Claude, Codex, Cursor, Gemini, VS Code, ...) ----------
RPY="$PY"; [ -x "$VPY" ] && RPY="$VPY"
if [ -n "$RPY" ]; then
  RARGS=(--skill "$SKILL_DIR"); [ $CHECK = 1 ] && RARGS+=(--check)
  [ -n "$LDIR" ] && RARGS+=(--layerling-dir "$LDIR" --wrap "$WRAP")
  "$RPY" "$SKILL_DIR/scripts/register_clients.py" "${RARGS[@]}" || miss "AI apps: see the lines above"
else miss "AI apps: needs Python first"
fi

# ---------- 11. Bambu Studio (optional, for print time / grams) ----------
BAMBU=""; [ -x /Applications/BambuStudio.app/Contents/MacOS/BambuStudio ] && BAMBU=/Applications/BambuStudio.app/Contents/MacOS/BambuStudio
[ -n "$BAMBU" ] && ok "Bambu Studio (slicing estimates)" || skip "Bambu Studio not found (optional: only for print-time / gram estimates on Bambu printers)"

# ---------- 12. Settings file ----------
if [ $CHECK = 0 ] && [ -x "$VPY" ]; then
  "$VPY" "$ELKANA_HOME/tools/elkana_config.py" set-paths \
    "openscad=${OPENSCAD:-}" "layerling_dir=${LDIR:-}" "layerling_url=$URL" "layerling_mcp=$WRAP" \
    "layerling_token_file=$TOKEN_FILE" "python=$VPY" "tools=$ELKANA_HOME/tools" "templates=$ELKANA_HOME/templates" \
    "bambu_studio=$BAMBU" "skill=$HOME/.claude/skills/elkana-generate" >/dev/null && done_ "settings $ELKANA_HOME/config.json"
  WS="$("$VPY" -c 'import sys; sys.path.insert(0, sys.argv[1]); import elkana_config as c; print(c.CFG["workspace"])' "$ELKANA_HOME/tools")"
  mkdir -p "$WS/designs" && ok "workspace $WS"
fi
if [ -x "$VPY" ] && "$VPY" -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1])).get("configured") else 1)' "$ELKANA_HOME/config.json" 2>/dev/null; then
  ok "printer settings"
else
  warn "printer settings not asked yet (the AI asks them next: printer, nozzle, bed, materials)"
fi

echo
if [ ${#MISSING[@]} -eq 0 ]; then echo "READY"; exit 0; fi
echo "STILL TO DO (${#MISSING[@]}):"; for m in "${MISSING[@]}"; do echo " - $m"; done
exit 2
