#!/bin/bash
# elkana-generate installer for Linux (Ubuntu/Debian, Fedora, Arch and similar; no root needed).
# Sets up everything the skill needs, skips whatever is already there, and can be run again
# at any time (it then updates the skill and the tools). System packages (Git, Node.js, Python,
# OpenSCAD) it does not install itself: it prints the exact command for your distribution.
#
#   bash scripts/install-linux.sh            install / update
#   bash scripts/install-linux.sh --check    only report what is installed, change nothing
#   bash scripts/install-linux.sh --dev      run Layerling as a dev server (no production build)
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

echo "elkana-generate installer (Linux)  skill: $SKILL_DIR  home: $ELKANA_HOME"
[ $CHECK = 1 ] && echo "(check only: nothing will be changed)"
mkdir -p "$ELKANA_HOME/bin" 2>/dev/null
for p in "$HOME/.local/bin" "$ELKANA_HOME/bin"; do case ":$PATH:" in *":$p:"*) ;; *) PATH="$p:$PATH" ;; esac; done
export PATH

# The command that installs system packages on this distribution (printed, never run: it needs your password).
if have apt-get; then PKG="sudo apt-get install -y"
elif have dnf; then PKG="sudo dnf install -y"
elif have pacman; then PKG="sudo pacman -S --needed"
elif have zypper; then PKG="sudo zypper install -y"
else PKG="(your package manager) install"; fi
pkg() {  # $1 = apt name, $2 = dnf name, $3 = pacman name
  case "$PKG" in *apt-get*) echo "$PKG $1" ;; *dnf*) echo "$PKG $2" ;; *pacman*) echo "$PKG $3" ;; *) echo "$PKG $1" ;; esac
}

# ---------- 1. Git ----------
if git --version >/dev/null 2>&1; then ok "Git $(git --version | awk '{print $3}')"
else miss "Git: run  $(pkg git git git)  then run the install again"; fi

# ---------- 2. Node.js >= 22.18 ----------
node_ok() { have node && node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=18)?0:1)'; }
if node_ok; then ok "Node.js $(node -v)"
else miss "Node.js 22.18 or newer (distribution packages are often older): install the LTS from https://nodejs.org/en/download (or nvm: https://github.com/nvm-sh/nvm), then run the install again"; fi
NODE="$(command -v node || true)"

# ---------- 3. Python 3.10-3.13 with venv ----------
PY=""
for c in python3.12 python3.13 python3.11 python3.10 python3; do
  if have "$c" && "$c" -c 'import sys, venv, ensurepip; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then PY="$(command -v $c)"; break; fi
done
if [ -n "$PY" ]; then ok "Python $("$PY" -V 2>&1 | awk '{print $2}')"
else miss "Python 3.10-3.13 with venv: run  $(pkg 'python3 python3-venv python3-pip' 'python3 python3-pip' 'python python-pip')  then run the install again"; fi

# ---------- 4. OpenSCAD (development snapshot: has the fast Manifold backend) ----------
OPENSCAD=""
if have openscad && [ "$(command -v openscad)" != "$ELKANA_HOME/bin/openscad" ]; then OPENSCAD="$(command -v openscad)"
else
  for c in "$HOME"/Applications/OpenSCAD*.AppImage "$HOME"/.local/bin/OpenSCAD*.AppImage /opt/OpenSCAD*.AppImage; do
    [ -x "$c" ] && { OPENSCAD="$c"; break; }
  done
fi
if [ -z "$OPENSCAD" ] && have flatpak && flatpak info org.openscad.OpenSCAD >/dev/null 2>&1; then
  OPENSCAD="$ELKANA_HOME/bin/openscad-flatpak"
  if [ $CHECK = 0 ]; then
    printf '#!/bin/sh\nexec flatpak run --filesystem=home org.openscad.OpenSCAD "$@"\n' > "$OPENSCAD"; chmod 755 "$OPENSCAD"
  fi
fi
if [ -n "$OPENSCAD" ]; then
  ok "OpenSCAD ($OPENSCAD)"
  [ $CHECK = 0 ] && ln -sf "$OPENSCAD" "$ELKANA_HOME/bin/openscad"
  # Live preview while the AI edits the file: reload on save, Customizer and editor shown.
  CONF="$HOME/.config/OpenSCAD/OpenSCAD.conf"
  if [ $CHECK = 0 ] && [ -n "$PY" ]; then
    mkdir -p "$(dirname "$CONF")"
    "$PY" - "$CONF" <<'EOF' && ok "OpenSCAD preferences (automatic reload, Customizer, editor)"
import configparser, sys
p = sys.argv[1]; c = configparser.RawConfigParser(); c.optionxform = str; c.read(p)
for sec, key, val in [("design", "autoReload", "true"), ("launcher", "showOnStartup", "false"),
                      ("view", "hideCustomizer", "false"), ("view", "hideEditor", "false")]:
    c.has_section(sec) or c.add_section(sec); c.set(sec, key, val)
with open(p, "w") as f: c.write(f, space_around_delimiters=False)
EOF
  fi
else
  miss "OpenSCAD: download the development snapshot AppImage from https://openscad.org/downloads.html#snapshots into ~/Applications and make it executable (chmod +x), or run  $(pkg openscad openscad openscad)  (older, slower), then run the install again"
fi

# ---------- 5. BOSL2 library ----------
LIBDIR="$HOME/.local/share/OpenSCAD/libraries"
if [ -f "$LIBDIR/BOSL2/std.scad" ]; then
  ok "BOSL2 library"; [ $CHECK = 0 ] && git -C "$LIBDIR/BOSL2" pull -q >/dev/null 2>&1
elif [ $CHECK = 1 ]; then miss "BOSL2 library"
elif git --version >/dev/null 2>&1; then
  mkdir -p "$LIBDIR" && git clone -q --depth 1 https://github.com/BelfrySCAD/BOSL2.git "$LIBDIR/BOSL2" && done_ "BOSL2 library" || miss "BOSL2: git clone https://github.com/BelfrySCAD/BOSL2.git \"$LIBDIR/BOSL2\""
else miss "BOSL2 library (needs Git first)"
fi

# ---------- 6. Python environment for checks + previews ----------
VPY="$ELKANA_HOME/venv/bin/python"
if [ -x "$VPY" ] && "$VPY" -c 'import manifold3d, trimesh, numpy, matplotlib, cv2, skimage' 2>/dev/null; then ok "Python environment ($ELKANA_HOME/venv)"
elif [ $CHECK = 1 ]; then miss "Python environment"
elif [ -n "$PY" ]; then
  "$PY" -m venv "$ELKANA_HOME/venv" && "$VPY" -m pip install -q --upgrade pip 2>>"$ELKANA_HOME/pip.log" && \
  "$VPY" -m pip install -q manifold3d trimesh numpy matplotlib scipy opencv-python-headless scikit-image 2>>"$ELKANA_HOME/pip.log" && done_ "Python environment (manifold3d, trimesh, matplotlib)" \
  || miss "Python packages: $VPY -m pip install manifold3d trimesh numpy matplotlib scipy opencv-python-headless scikit-image (log: $ELKANA_HOME/pip.log)"
fi

# ---------- 7. Tools + templates ----------
if [ $CHECK = 0 ]; then
  mkdir -p "$ELKANA_HOME/tools" "$ELKANA_HOME/templates"
  cp "$SKILL_DIR"/tools/*.py "$ELKANA_HOME/tools/" && cp -R "$SKILL_DIR"/templates/* "$ELKANA_HOME/templates/" && done_ "tools -> $ELKANA_HOME/tools"
else [ -f "$ELKANA_HOME/tools/scad.py" ] && ok "tools" || miss "tools"
fi

# ---------- 7b. Blender (sculpts clickers) + uv + the MCP for Blender add-on ----------
# No sudo here: setup_blender.py finds Blender and uv, or says exactly what the user installs.
if [ -x "$VPY" ]; then
  BARGS=(--elkana-home "$ELKANA_HOME"); [ $CHECK = 1 ] && BARGS+=(--check)
  "$VPY" "$SKILL_DIR/scripts/setup_blender.py" "${BARGS[@]}" || MISSING+=("Blender: see the Blender lines above")
else miss "Blender setup (needs the Python environment first)"
fi

# ---------- 8. Layerling (local copy, starts at login as a user service, opens as an app) ----------
responds() { curl -s -o /dev/null --max-time 2 "$URL/" 2>/dev/null || wget -q -O /dev/null -T 2 "$URL/" 2>/dev/null; }
LDIR=""
for d in "${LAYERLING_DIR:-}" "$HOME/layerling"; do
  [ -n "$d" ] && [ -f "$d/scripts/layerling-mcp-server.mjs" ] && { LDIR="$d"; break; }
done
TOKEN_FILE="$ELKANA_HOME/layerling-token"
UNIT="$HOME/.config/systemd/user/elkana-layerling.service"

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
    if [ ! -s "$TOKEN_FILE" ]; then
      (umask 077; "${PY:-python3}" -c 'import secrets; print(secrets.token_hex(24))' > "$TOKEN_FILE")
    fi
    cat > "$ELKANA_HOME/bin/layerling-server" <<EOF
#!/bin/sh
# Starts the local Layerling server (used by the user service elkana-layerling).
cd "$LDIR" || exit 1
export PATH="$(dirname "$NODE"):/usr/local/bin:/usr/bin:/bin"
export PORT=$PORT HOSTNAME=127.0.0.1 NEXT_TELEMETRY_DISABLED=1
export LAYERLING_MCP_REMOTE=true LAYERLING_MCP_TOKEN="\$(cat "$TOKEN_FILE")"
exec "$NODE" node_modules/next/dist/bin/next $MODE apps/web -p $PORT -H 127.0.0.1
EOF
    chmod 755 "$ELKANA_HOME/bin/layerling-server"
    if have systemctl && systemctl --user show-environment >/dev/null 2>&1; then
      mkdir -p "$(dirname "$UNIT")"
      cat > "$UNIT" <<EOF
[Unit]
Description=Layerling 3D editor (local server for elkana-generate)

[Service]
ExecStart=/bin/sh $ELKANA_HOME/bin/layerling-server
Restart=on-failure

[Install]
WantedBy=default.target
EOF
      systemctl --user daemon-reload && systemctl --user enable --now elkana-layerling.service >/dev/null 2>&1
      echo "        starting Layerling ..."
      for _ in $(seq 1 90); do responds && break; sleep 2; done
      responds && done_ "Layerling installed ($MODE mode), starts at login, $URL" || miss "Layerling did not start; see: journalctl --user -u elkana-layerling"
    else
      nohup /bin/sh "$ELKANA_HOME/bin/layerling-server" >"$ELKANA_HOME/layerling-server.log" 2>&1 &
      for _ in $(seq 1 90); do responds && break; sleep 2; done
      responds && warn "Layerling started for this session only (no systemd user session); start it later with: sh $ELKANA_HOME/bin/layerling-server" \
        || miss "Layerling did not start; see $ELKANA_HOME/layerling-server.log"
    fi
  fi
fi

# Layerling app: a menu entry that opens the editor in its own Chrome/Chromium/Edge window.
DESKTOP="$HOME/.local/share/applications/layerling.desktop"
if [ $CHECK = 1 ]; then
  [ -f "$DESKTOP" ] && ok "Layerling app (menu entry)" || miss "Layerling app (menu entry)"
elif [ -n "$LDIR" ]; then
  cat > "$ELKANA_HOME/bin/layerling-app" <<EOF
#!/bin/sh
# Opens the local Layerling in an app window; starts the server first if needed.
up() { curl -s -o /dev/null --max-time 1 "$URL/" 2>/dev/null; }
if ! up; then
  systemctl --user start elkana-layerling.service 2>/dev/null || (nohup /bin/sh "$ELKANA_HOME/bin/layerling-server" >/dev/null 2>&1 &)
  i=0; while [ \$i -lt 120 ] && ! up; do sleep 0.5; i=\$((i+1)); done
fi
for b in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge brave-browser; do
  command -v \$b >/dev/null 2>&1 && exec \$b --app="$URL/\${1:-}"
done
exec xdg-open "$URL/\${1:-}"
EOF
  chmod 755 "$ELKANA_HOME/bin/layerling-app"
  if [ ! -f "$DESKTOP" ]; then
    mkdir -p "$(dirname "$DESKTOP")"
    cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Layerling
Comment=3D design editor (local)
Exec=$ELKANA_HOME/bin/layerling-app
Icon=applications-graphics
Categories=Graphics;3DGraphics;
Terminal=false
EOF
  fi
  done_ "Layerling app (menu entry, opens in a Chrome/Chromium window)"
fi

# ---------- 9. MCP connector launcher (used by every AI app) ----------
WRAP="$ELKANA_HOME/bin/layerling-mcp"
if [ -n "$LDIR" ] && [ $CHECK = 0 ] && [ -x "$VPY" ]; then
  cat > "$WRAP" <<EOF
#!/bin/sh
# Starts Layerling's MCP server for an AI app. The token stays in a private file.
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
BAMBU=""
if have bambu-studio; then BAMBU="$(command -v bambu-studio)"
else for c in "$HOME"/Applications/Bambu*Studio*.AppImage /opt/Bambu*Studio*.AppImage; do [ -x "$c" ] && { BAMBU="$c"; break; }; done; fi
[ -n "$BAMBU" ] && ok "Bambu Studio ($BAMBU)" || skip "Bambu Studio not found (optional: only for print-time / gram estimates on Bambu printers; the AppImage goes in ~/Applications)"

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
