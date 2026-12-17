#!/usr/bin/env python3
"""Set up Blender for elkana-generate: clickers are sculpted in Blender (tools/blender_clicker.py) and the
free-form parts of Layerling designs are shaped there (tools/blender_model.py).

Called by the installers after the tools are copied, on macOS, Windows and Linux (standard library only):

    python setup_blender.py                    find Blender and uv, install + enable the MCP add-on, test
    python setup_blender.py --check            only report, change nothing
    python setup_blender.py --blender <path> --uvx <path>

It installs nothing big itself: the installers put Blender and uv on the computer first (Homebrew,
winget, or a step for the user on Linux). This script then
  1. finds Blender (4.2 or newer) and uvx,
  2. copies the "MCP for Blender" add-on that ships inside the pinned server package into the folder
     Blender itself reports, enables it and saves Blender's preferences (it listens on localhost only,
     telemetry stays off, its server starts with Blender),
  3. sculpts and exports a tiny test clicker headless with blender_clicker.py,
  4. records paths.blender and paths.uvx in ~/.elkana/config.json (register_clients.py then adds the
     `blender` connector to every AI app).
Status lines: OK | DONE | SKIP | WARN | MISSING. Exit code 0 = fine, 2 = something left to do.
"""
import argparse
import glob
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

WINDOWS = sys.platform.startswith("win")
MAC = sys.platform == "darwin"
BLENDER_MCP = "mcp-for-blender@2.6.6"     # keep equal to BLENDER_MCP in register_clients.py
ADDON_NAMES = ("MCP for Blender", "Blender MCP")
MIN_VERSION = (4, 2)
MISSING = []


def ok(m): print(f"OK      {m}")
def done(m): print(f"DONE    {m}")
def skip(m): print(f"SKIP    {m}")
def warn(m): print(f"WARN    {m}")
def miss(m): print(f"MISSING {m}"); MISSING.append(m)


def blender_candidates(home, configured):
    yield os.environ.get("BLENDER", "")
    yield configured or ""
    if MAC:
        for root in ("/Applications", str(home / "Applications")):
            yield f"{root}/Blender.app/Contents/MacOS/Blender"
            yield from sorted(glob.glob(f"{root}/Blender*.app/Contents/MacOS/Blender"), reverse=True)
    elif WINDOWS:
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            if base:
                yield from sorted(glob.glob(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe")),
                                  reverse=True)
                yield from sorted(glob.glob(os.path.join(base, "Programs", "Blender Foundation", "Blender*",
                                                         "blender.exe")), reverse=True)
        steam = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                             "Steam", "steamapps", "common", "Blender", "blender.exe")
        yield steam
    else:
        yield from sorted(glob.glob(str(home / "Applications" / "blender*" / "blender")), reverse=True)
        yield from sorted(glob.glob(str(home / ".local" / "share" / "blender*" / "blender")), reverse=True)
        yield from sorted(glob.glob(str(home / "blender*" / "blender")), reverse=True)
        yield "/snap/bin/blender"
    yield shutil.which("blender") or ""


def blender_version(exe):
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"Blender (\d+)\.(\d+)(?:\.(\d+))?", r.stdout or "")
    return tuple(int(x or 0) for x in m.groups()) if m else None


def find_blender(home, configured):
    seen = set()
    for c in blender_candidates(home, configured):
        if not c or c in seen or not os.path.isfile(c):
            continue
        seen.add(c)
        v = blender_version(c)
        if v:
            return c, v
    return None, None


def find_uvx(home, configured):
    names = ["uvx.exe", "uvx"] if WINDOWS else ["uvx"]
    for c in [os.environ.get("UVX", ""), configured or ""]:
        if c and os.path.isfile(c):
            return c
    for n in names:
        w = shutil.which(n)
        if w:
            return w
    for d in (home / ".local" / "bin", home / ".cargo" / "bin", pathlib.Path("/opt/homebrew/bin"),
              pathlib.Path("/usr/local/bin")):
        for n in names:
            if (d / n).is_file():
                return str(d / n)
    return None


def run_blender(exe, code, timeout=600, factory=False):
    """Run Python inside Blender headless; the result is the text between RESULT>> and <<RESULT."""
    args = [exe, "-b"] + (["--factory-startup"] if factory else []) + ["--python-expr", code]
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    m = re.search(r"RESULT>>(.*?)<<RESULT", r.stdout or "", re.S)
    if not m:
        tail = "\n".join(((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-8:])
        raise RuntimeError(tail or f"Blender exited with {r.returncode}")
    return json.loads(m.group(1))


STATE_CODE = r'''
import bpy, addon_utils, json
names = %r
mods = [m for m in addon_utils.modules(refresh=True) if m.bl_info.get("name") in names]
state = dict(addons_dir=bpy.utils.user_resource("SCRIPTS", path="addons", create=%s),
             module=mods[0].__name__ if mods else None,
             enabled=bool(mods) and addon_utils.check(mods[0].__name__)[1])
if %s and mods:
    addon_utils.enable(mods[0].__name__, default_set=True, persistent=True)
    bpy.context.preferences.use_preferences_save = True
    bpy.ops.wm.save_userpref()
    state["enabled"] = addon_utils.check(mods[0].__name__)[1]
    p = bpy.context.preferences.addons[mods[0].__name__].preferences
    state["port"] = getattr(p, "port", None)
    state["telemetry"] = getattr(p, "telemetry_consent", None)
print("RESULT>>" + json.dumps(state) + "<<RESULT")
'''

SMOKE_CODE = r'''
import sys, json; sys.path.insert(0, %r)
import blender_clicker as bc
bc.setup("Install Test", ["#579051", "#F8F4E9", "#242328"])
bc.blob("body", "base", 0, [(0, 0, 8, 15, 14, 9)])
bc.blob("head", "cap", 0, [(0, 0, 21.5, 13, 12, 7.5)])
m = bc.export(%r)
out = [[p["name"], p["problems"]] for p in m["parts"]] + m.get("problems", [])
import os, blender_model as bm
bm.setup("Install Test Model", ["#F8F4E9"])
bm.lathe("cup", 0, bm.fillet([(0, 0), (30, 0), (34, 60), (31, 60), (28, 3), (0, 3)], [0, 2, 1, 1, 0, 0]))
m = bm.export(os.path.join(%r, "model"))
out += [[p["name"], p["problems"]] for p in m["parts"]] + m.get("problems", [])
print("RESULT>>" + json.dumps(out) + "<<RESULT")
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="only report, change nothing")
    ap.add_argument("--blender", default=None, help="the Blender program (default: search)")
    ap.add_argument("--uvx", default=None, help="uvx (default: search)")
    ap.add_argument("--elkana-home", default=None)
    args = ap.parse_args()

    home = pathlib.Path.home()
    ehome = pathlib.Path(args.elkana_home or os.environ.get("ELKANA_HOME") or home / ".elkana")
    cfg_file = ehome / "config.json"
    try:
        paths = json.loads(cfg_file.read_text(encoding="utf-8")).get("paths", {})
    except (OSError, ValueError):
        paths = {}
    tools = pathlib.Path(paths.get("tools") or ehome / "tools")

    # 1. Blender and uv
    exe, ver = find_blender(home, args.blender or paths.get("blender"))
    if not exe:
        miss("Blender 4.2 or newer (sculpts clickers and the shaped parts of Layerling designs): install it from https://www.blender.org/download/ "
             "(macOS: brew install --cask blender; Windows: winget install BlenderFoundation.Blender; "
             "Linux: the tarball into ~/Applications, or snap install blender --classic), then run the install again")
    elif ver[:2] < MIN_VERSION:
        miss(f"Blender {'.'.join(map(str, ver))} at {exe} is too old: install 4.2 or newer from https://www.blender.org/download/")
        exe = None
    else:
        ok(f"Blender {'.'.join(map(str, ver))} ({exe})")
    uvx = find_uvx(home, args.uvx or paths.get("uvx"))
    if uvx:
        ok(f"uv ({uvx})")
    else:
        miss("uv (runs the Blender connector): install it from https://docs.astral.sh/uv/getting-started/installation/ "
             "(macOS: brew install uv; Windows: winget install astral-sh.uv), then run the install again")
    if not exe:
        return 2

    # 2. The MCP for Blender add-on, from the same pinned package as the connector
    try:
        st = run_blender(exe, STATE_CODE % (ADDON_NAMES, not args.check, False))
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        miss(f"Blender did not start in the background: {e}"); return 2
    if st["enabled"]:
        ok(f"MCP for Blender add-on enabled ({st['module']} in {st['addons_dir']})")
    elif args.check:
        miss("MCP for Blender add-on " + ("installed but not enabled" if st["module"] else "not installed"))
    elif not uvx:
        miss("MCP for Blender add-on (needs uv first)")
    else:
        env = dict(os.environ, BLENDERMCP_ADDONS_DIR=st["addons_dir"])
        if not st["module"]:
            r = subprocess.run([uvx, BLENDER_MCP, "install-addon"], capture_output=True, text=True, timeout=600, env=env)
            if r.returncode != 0:
                miss(f"MCP for Blender add-on: `{uvx} {BLENDER_MCP} install-addon` failed: "
                     + " ".join(((r.stdout or "") + (r.stderr or "")).split()[-30:]))
                return 2
        try:
            st = run_blender(exe, STATE_CODE % (ADDON_NAMES, True, True))
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            miss(f"MCP for Blender add-on: could not enable it: {e}"); return 2
        if st["enabled"]:
            done(f"MCP for Blender add-on enabled ({st['module']}, localhost:{st.get('port')}, "
                 f"telemetry {'on' if st.get('telemetry') else 'off'}; its server starts with Blender)")
        else:
            miss("MCP for Blender add-on: installed but Blender would not enable it. In Blender: Edit > Preferences > "
                 "Add-ons, search 'MCP', tick it")

    # 3. Headless sculpt test with the clicker bridge
    if (tools / "blender_clicker.py").is_file():
        with tempfile.TemporaryDirectory() as tmp:
            try:
                res = run_blender(exe, SMOKE_CODE % (str(tools), tmp, tmp), factory=True)
                bad = [r for r in res if isinstance(r, str) or r[1]]
                (miss if bad else ok)("Blender test (a clicker sculpt and a turned model part)" + (f": {bad}" if bad else ""))
            except (RuntimeError, OSError, subprocess.SubprocessError) as e:
                miss(f"Blender test failed: {e}")
    else:
        warn(f"{tools / 'blender_clicker.py'} not found: copy the tools first")

    # 4. Remember the paths (register_clients.py adds the `blender` connector from them)
    if not args.check:
        cfg_tool = tools / "elkana_config.py"
        vals = [f"blender={exe}"] + ([f"uvx={uvx}"] if uvx else [])
        if cfg_tool.is_file():
            subprocess.run([sys.executable, str(cfg_tool), "set-paths", *vals], capture_output=True, timeout=60)
            done(f"settings: paths.blender{' and paths.uvx' if uvx else ''}")
    return 2 if MISSING else 0


if __name__ == "__main__":
    sys.exit(main())
