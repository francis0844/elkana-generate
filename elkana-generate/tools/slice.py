"""Slice STLs with Bambu Studio's command line into a 3MF, and report print time and grams.

    python slice.py --material pla  out.3mf  a.stl b.stl ...
    python slice.py --material petg --quality fine out.3mf a.stl
    python slice.py --settings <name>_print.json out.3mf a.stl b.stl   # the design's recommended settings

A settings file (written by the AI for each design, see reference/print-settings.md) holds the print
settings recommended for that design; they are saved inside the 3MF, so Bambu Studio opens with them:
    {"material": "PETG", "colour": "Jade White", "hex": "#FFFFFF", "quality": "standard",
     "walls": 3, "infill": 15, "infill_pattern": "gyroid", "top_layers": 5, "bottom_layers": 4,
     "supports": false, "brim": false, "ironing": false, "plate": "textured", "seam": "aligned",
     "nozzle_temp": null, "bed_temp": null, "bambu": {<any raw Bambu Studio process key>: <value>},
     "why": {"walls": "...", ...}}
Command-line options override the file.

Only for Bambu Lab printers (the printer comes from ~/.elkana/config.json). Every part goes on
the plate(s) by Bambu Studio's auto-arrange; parts that don't fit spill onto more plates.
Bambu Studio's command line does not resolve the "inherits" chain of its system profiles,
so this script flattens each profile chain itself and picks the profiles that list the
user's printer as compatible.
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from elkana_config import CFG, MAC, PRINTER, WINDOWS  # noqa: E402

CANDIDATES = [
    ("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio", "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"),
    (r"C:\Program Files\Bambu Studio\bambu-studio.exe", r"C:\Program Files\Bambu Studio\resources\profiles\BBL"),
]
LAYER = {"draft": "0.24mm", "standard": "0.20mm", "fine": "0.16mm", "extra-fine": "0.12mm"}
PLATES = {"textured": "Textured PEI Plate", "smooth": "High Temp Plate", "cool": "Cool Plate",
          "engineering": "Engineering Plate"}
MATERIAL = {"pla": "Bambu PLA Basic", "petg": "Bambu PETG Basic", "abs": "Bambu ABS", "asa": "Bambu ASA",
            "tpu": "Bambu TPU 95A", "pla-matte": "Bambu PLA Matte", "generic-pla": "Generic PLA",
            "generic-petg": "Generic PETG"}


def find_bambu():
    p = CFG["paths"].get("bambu_studio")
    for exe, prof in ([(p, str(pathlib.Path(p).parent.parent / "Resources/profiles/BBL") if MAC else
                        str(pathlib.Path(p).parent / "resources/profiles/BBL"))] if p else []) + CANDIDATES:
        if exe and pathlib.Path(exe).exists() and pathlib.Path(prof).exists():
            return pathlib.Path(exe), pathlib.Path(prof)
    raise SystemExit("Bambu Studio not found: open the STLs in your slicer instead.")


class Profiles:
    def __init__(self, root):
        self.root, self.idx = root, {}

    def index(self, kind):
        if kind not in self.idx:
            d = {}
            for f in (self.root / kind).glob("*.json"):
                try:
                    d[json.loads(f.read_text(encoding="utf-8"))["name"]] = f
                except Exception:
                    pass
            self.idx[kind] = d
        return self.idx[kind]

    def flatten(self, kind, name, overrides=None):
        idx, chain, n = self.index(kind), [], name
        while n:
            data = json.loads(idx[n].read_text(encoding="utf-8"))
            chain.append(data)
            n = data.get("inherits")
        merged = {}
        for d in reversed(chain):
            merged.update(d)
        merged.pop("inherits", None)
        merged.update({"name": name, "from": "system"})
        for k, v in (overrides or {}).items():
            old = merged.get(k)
            merged[k] = [v] * max(1, len(old)) if isinstance(old, list) and not isinstance(v, list) else v
        return merged

    def machine(self):
        want = CFG["printer"].get("slicer_machine")
        names = self.index("machine")
        if want in names:
            return want
        model, noz = str(PRINTER["model"]).lower(), f"{float(PRINTER['nozzle']):g} nozzle"
        hits = [n for n in names if n.endswith(noz) and model in n.lower().replace("bambu lab ", "")]
        hits.sort(key=len)
        if not hits:
            raise SystemExit(f"No Bambu Studio machine profile for {PRINTER['model']} {noz}; "
                             "set printer.slicer_machine in ~/.elkana/config.json")
        return hits[0]

    def pick(self, kind, prefix, machine, prefer=()):
        hits = []
        for n in self.index(kind):
            if n.startswith(prefix) and "@BBL" in n:
                if machine in self.flatten(kind, n).get("compatible_printers", []):
                    hits.append(n)
        if not hits:
            raise SystemExit(f"No {kind} profile '{prefix}...' for {machine}")
        hits.sort(key=lambda n: (not any(p in n for p in prefer), len(n)))
        return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("stls", nargs="+")
    ap.add_argument("--settings", help="the design's print settings JSON")
    ap.add_argument("--material", choices=MATERIAL)
    ap.add_argument("--quality", choices=LAYER)
    ap.add_argument("--walls", type=int, help="wall loops (profile default is usually 2)")
    ap.add_argument("--infill", type=int, help="sparse infill %% (default 15)")
    ap.add_argument("--supports", action="store_true")
    ap.add_argument("--brim", action="store_true")
    ap.add_argument("--plate", choices=PLATES)
    a = ap.parse_args()
    S = json.loads(pathlib.Path(a.settings).read_text(encoding="utf-8")) if a.settings else {}
    a.material = a.material or str(S.get("material", "pla")).lower()
    if a.material not in MATERIAL:
        raise SystemExit(f"material {a.material}: use one of {', '.join(MATERIAL)}")
    a.quality = a.quality or S.get("quality", "standard")
    a.plate = a.plate or S.get("plate", "textured")
    a.walls = a.walls or S.get("walls")
    a.infill = a.infill if a.infill is not None else S.get("infill")
    a.supports = a.supports or bool(S.get("supports"))
    a.brim = a.brim or bool(S.get("brim"))
    if "bambu" not in str(PRINTER.get("brand", "")).lower():
        raise SystemExit(f"Slicing here is only for Bambu Lab printers; open the STLs in your slicer for the {PRINTER['model']}.")

    exe, root = find_bambu()
    P = Profiles(root)
    machine = P.machine()
    noz = f"{float(PRINTER['nozzle']):g} nozzle"
    process = P.pick("process", LAYER[a.quality], machine, prefer=("Standard", "High Quality"))
    filament = P.pick("filament", MATERIAL[a.material], machine, prefer=(noz,))

    proc_over = {"curr_bed_type": PLATES[a.plate]}
    if a.walls:
        proc_over["wall_loops"] = str(a.walls)
    if a.infill is not None:
        proc_over["sparse_infill_density"] = f"{a.infill}%"
    if a.supports:
        proc_over["enable_support"] = "1"
    if a.brim:
        proc_over["brim_type"] = "outer_only"
    for key, bambu in (("infill_pattern", "sparse_infill_pattern"), ("top_layers", "top_shell_layers"),
                       ("bottom_layers", "bottom_shell_layers"), ("seam", "seam_position")):
        if S.get(key) is not None:
            proc_over[bambu] = str(S[key])
    if S.get("ironing"):
        proc_over["ironing_type"] = "top"
    if a.supports:
        proc_over.setdefault("support_type", "tree(auto)")
    proc_over.update({k: str(v) for k, v in (S.get("bambu") or {}).items()})
    fil_over = {}
    if S.get("hex"):
        fil_over["default_filament_colour"] = fil_over["filament_colour"] = S["hex"]
    if S.get("nozzle_temp"):
        fil_over["nozzle_temperature"] = fil_over["nozzle_temperature_initial_layer"] = str(S["nozzle_temp"])
    if S.get("bed_temp"):
        bed_key = {"textured": "textured_plate_temp", "smooth": "hot_plate_temp", "cool": "cool_plate_temp",
                   "engineering": "eng_plate_temp"}[a.plate]
        fil_over[bed_key] = fil_over[bed_key + "_initial_layer"] = str(S["bed_temp"])
    out = pathlib.Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    stls = [str(pathlib.Path(s).resolve()) for s in a.stls]
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        td = pathlib.Path(td)
        files = {}
        for key, kind, name, over in [("machine", "machine", machine, None), ("process", "process", process, proc_over),
                                      ("filament", "filament", filament, fil_over)]:
            p = td / f"{key}.json"
            p.write_text(json.dumps(P.flatten(kind, name, over), indent=1), encoding="utf-8")
            files[key] = str(p)
        cmd = [str(exe), "--orient", "0", "--arrange", "1",
               "--load-settings", f"{files['machine']};{files['process']}", "--load-filaments", files["filament"],
               "--slice", "0", "--outputdir", str(td), "--export-3mf", out.name, *stls]
        r = subprocess.run(cmd, cwd=td, capture_output=True, text=True)
        res_file = td / "result.json"
        res = json.loads(res_file.read_text(encoding="utf-8")) if res_file.exists() else {}
        made = td / out.name
        if r.returncode != 0 or not made.exists():
            print("SLICE FAILED:", res.get("error_string", ""), file=sys.stderr)
            print("\n".join(r.stdout.splitlines()[-15:] + r.stderr.splitlines()[-15:]), file=sys.stderr)
            sys.exit(1)
        shutil.move(str(made), str(out))

    print(f"wrote {out}")
    print(f"  {machine} | {filament} | {process} | {PLATES[a.plate]}")
    shown = {k: v for k, v in proc_over.items() if k != "curr_bed_type"}
    if shown or fil_over:
        print("  settings saved in the 3MF:", ", ".join(f"{k}={v}" for k, v in {**shown, **fil_over}.items()))
    for pl in res.get("sliced_plates", []):
        t = pl.get("total_predication", 0)
        grams = sum(f.get("total_used_g", 0) for f in pl.get("filaments", []))
        print(f"  plate {pl['id']}: {int(t // 3600)} h {int(t % 3600 // 60)} min, {grams:.0f} g filament, "
              f"{len(pl.get('objects', []))} parts")
        if pl.get("warning_message"):
            print("  WARNING:", pl["warning_message"])


if __name__ == "__main__":
    main()
