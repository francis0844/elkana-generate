"""Reads the user's elkana-generate settings (written by `/elkana-generate install`).

Location: ~/.elkana/config.json (or $ELKANA_HOME/config.json). Every value has a default,
so the tools still run before install has asked the printer questions.
"""
import json
import os
import pathlib
import shutil
import sys

HOME = pathlib.Path(os.environ.get("ELKANA_HOME", pathlib.Path.home() / ".elkana"))
CONFIG_FILE = HOME / "config.json"

DEFAULTS = {
    "printer": {
        "brand": "Bambu Lab", "model": "P2S", "nozzle": 0.4,
        "bed": [256, 256, 256], "plate": "Textured PEI",
        "materials": ["PLA", "PETG"], "filament_brand": "Bambu Basic",
    },
    "clearance": {"slide": 0.40, "loose": 0.30, "press": 0.15, "tested": False},
    "workspace": str(pathlib.Path.home() / "Documents" / "Elkana"),
    # One folder for everything (set with `/elkana-generate structure`): <root>/OpenSCAD, /STL,
    # /Layerling, /3MF, each with a subfolder per design. root None = <workspace>/designs/<name>/.
    "folders": {"root": None, "per_design": True, "auto_3mf": True},
    # The user's filament spools (set with `/elkana-generate filament`): the only colours to suggest.
    # Each: {"material": "PLA", "line": "Bambu PLA Basic", "colour": "Jade White", "hex": "#FFFFFF", "note": ""}
    "filaments": [],
    # Product info for selling the prints (a Product/<name>/ folder + zip per design): the shop's
    # name, link and categories (the AI picks a category from this list).
    "shop": {"product_info": True, "name": None, "url": None, "categories": [], "currency": None},
    "paths": {},
}


def load():
    cfg = json.loads(json.dumps(DEFAULTS))
    if CONFIG_FILE.exists():
        user = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


CFG = load()
PRINTER = CFG["printer"]
BED = tuple(float(x) for x in PRINTER["bed"])
CLEAR = {k: float(CFG["clearance"][k]) for k in ("slide", "loose", "press")}
WINDOWS = sys.platform.startswith("win")
MAC = sys.platform == "darwin"


def openscad():
    """Path of the OpenSCAD command-line binary."""
    p = CFG["paths"].get("openscad")
    if p and pathlib.Path(p).exists():
        return p
    found = shutil.which("openscad")
    if found:
        return found
    for c in ["/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
              "/Applications/OpenSCAD-Nightly.app/Contents/MacOS/OpenSCAD",
              r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
              r"C:\Program Files\OpenSCAD\openscad.com",
              r"C:\Program Files\OpenSCAD (Nightly)\openscad.exe",
              r"C:\Program Files\OpenSCAD\openscad.exe"]:
        if pathlib.Path(c).exists():
            return c
    raise SystemExit("OpenSCAD not found. Run `/elkana-generate install` first.")


def openscad_app():
    """What to open for the live preview (GUI)."""
    if MAC:
        for c in ["/Applications/OpenSCAD.app", "/Applications/OpenSCAD-Nightly.app"]:
            if pathlib.Path(c).exists():
                return c
    exe = openscad()
    return exe.replace("openscad.com", "openscad.exe")


def _dir(p):
    return pathlib.Path(os.path.expandvars(os.path.expanduser(str(p))))


PRODUCT_ZIPS_FOLDER = "Product ZIPs"

SUBFOLDERS = {"openscad": "OpenSCAD", "stl": "STL", "layerling": "Layerling", "3mf": "3MF", "product": "Product"}


def root():
    r = CFG["folders"].get("root")
    return _dir(r) if r else None


def design_paths(name, make=False):
    """Where design `name` saves each kind of file, following the user's folder structure.

    With a root folder: <root>/OpenSCAD/<name>/<name>.scad, <root>/STL/<name>/*.stl + preview.png,
    <root>/Layerling/<name>/<name>.lyl, <root>/3MF/<name>/<name>_<MAT>.3mf + <name>_print.json,
    <root>/Product/<name>/product.md + product.json + images/,
    <root>/Product ZIPs/<name>_product.zip.
    The per-design subfolder is left out when per_design is false.
    Without a root, archives go to <workspace>/Product ZIPs/ and other files
    go under <workspace>/designs/<name>/.
    make=True creates the folders.
    """
    r = root()
    workspace = _dir(CFG["workspace"])
    legacy = workspace / "designs" / name
    per = CFG["folders"].get("per_design", True)
    def where(kind, legacy_sub):
        if not r:
            return legacy / legacy_sub if legacy_sub else legacy
        base = r / SUBFOLDERS[kind]
        return base / name if per else base
    d = {
        "scad_dir": where("openscad", ""),
        "stl_dir": where("stl", "stl"),
        "layerling_dir": where("layerling", "layerling"),
        "threemf_dir": where("3mf", "print"),
        "product_dir": where("product", "product"),
    }
    d["scad"] = d["scad_dir"] / f"{name}.scad"
    d["preview"] = d["stl_dir"] / "preview.png"
    d["layerling"] = d["layerling_dir"] / f"{name}.lyl"
    d["print_settings"] = d["threemf_dir"] / f"{name}_print.json"
    d["product_json"] = d["product_dir"] / "product.json"
    d["product_md"] = d["product_dir"] / "product.md"
    d["product_zip"] = (r or workspace) / PRODUCT_ZIPS_FOLDER / f"{name}_product.zip"
    d["threemf_enabled"] = threemf_enabled()
    if make:
        for k in ("scad_dir", "stl_dir", "layerling_dir", "threemf_dir", "product_dir"):
            d[k].mkdir(parents=True, exist_ok=True)
        d["product_zip"].parent.mkdir(parents=True, exist_ok=True)
    return d


def bambu_studio():
    p = CFG["paths"].get("bambu_studio")
    if p and pathlib.Path(p).exists():
        return p
    for c in ["/Applications/BambuStudio.app/Contents/MacOS/BambuStudio", r"C:\Program Files\Bambu Studio\bambu-studio.exe"]:
        if pathlib.Path(c).exists():
            return c
    return None


def threemf_enabled():
    """Make a print-ready 3MF for every design: the user set a root folder (3MF on), prints on a Bambu Lab
    printer, and Bambu Studio is installed."""
    return bool(root()) and CFG["folders"].get("auto_3mf", True) and "bambu" in str(PRINTER.get("brand", "")).lower() \
        and bambu_studio() is not None


def _save(data):
    HOME.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=1), encoding="utf-8")


def _raw():
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8")) if CONFIG_FILE.exists() else {}


if __name__ == "__main__":
    # python elkana_config.py                          show the settings (with defaults filled in)
    # python elkana_config.py set printer.model=P2S printer.nozzle=0.4 'printer.bed=[256,256,256]' configured=true
    # python elkana_config.py set-paths openscad=/path/to/openscad ...      (used by the installer)
    # python elkana_config.py paths <design_name> [--make]   where that design's files go (creates folders)
    # python elkana_config.py structure                       the folder structure in use
    # python elkana_config.py filament [list|add <json>|remove <n|text>|clear]   the user's filaments
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("show", [])
    if cmd == "show":
        print(json.dumps(CFG, indent=1))
    elif cmd == "paths":
        d = design_paths(args[0], make="--make" in args)
        print(json.dumps({k: str(v) if isinstance(v, pathlib.Path) else v for k, v in d.items()}, indent=1))
    elif cmd == "structure":
        r = root()
        if r:
            print(f"Root folder: {r}")
            for kind, sub in SUBFOLDERS.items():
                ext = {"openscad": ".scad", "stl": ".stl + preview.png", "layerling": ".lyl", "3mf": ".3mf + print settings",
                       "product": "product.md, product.json, images"}[kind]
                print(f"  {sub + '/':12s}{ext}" + ("   (one subfolder per design)" if CFG["folders"].get("per_design", True) else ""))
        else:
            print(f"No root folder set. Design files go to {_dir(CFG['workspace']) / 'designs' / '<name>'}")
        print(f"  {PRODUCT_ZIPS_FOLDER}/  product ZIPs")
        print(f"3MF made automatically: {'yes' if threemf_enabled() else 'no (needs a root folder, 3MF on, a Bambu Lab printer and Bambu Studio)'}")
    elif cmd == "filament":
        # filament list | add '<json object or list>' | remove <index or colour> | clear
        sub = args[0] if args else "list"
        data = _raw()
        spools = data.get("filaments", [])
        if sub == "add":
            new = json.loads(args[1])
            spools += new if isinstance(new, list) else [new]
        elif sub == "remove":
            for key in args[1:]:
                if key.isdigit():
                    spools.pop(int(key) - 1)
                else:
                    spools = [f for f in spools if key.lower() not in (f"{f.get('material','')} {f.get('colour','')}").lower()]
        elif sub == "clear":
            spools = []
        elif sub != "list":
            raise SystemExit("filament list | add <json> | remove <n or text> | clear")
        if sub != "list":
            data["filaments"] = spools
            _save(data)
        if not spools:
            print("No filaments set: colours come from the filament brand (run /elkana-generate filament).")
        for i, f in enumerate(spools, 1):
            print(f"{i:2d}. {f.get('material',''):5s} {f.get('colour',''):20s} {f.get('hex',''):8s} {f.get('line','')}"
                  + (f"  ({f['note']})" if f.get("note") else ""))
    elif cmd in ("set", "set-paths"):
        data = _raw()
        for kv in args:
            key, _, val = kv.partition("=")
            if cmd == "set-paths":
                key, v = "paths." + key, val
            else:
                try:
                    v = json.loads(val)
                except ValueError:
                    v = val
            node = data
            *parents, last = key.split(".")
            for k in parents:
                node = node.setdefault(k, {})
            if v == "" and cmd == "set-paths":
                node.pop(last, None)
            else:
                node[last] = v
        _save(data)
        print(json.dumps(data, indent=1))
    else:
        raise SystemExit(f"unknown command {cmd}")
