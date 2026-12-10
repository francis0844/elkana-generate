"""Make the print-ready 3MF for a design from its STLs (Layerling designs, or after changing material).

    python make_3mf.py <design_name>                    # all STLs in the design's STL folder, first material
    python make_3mf.py <design_name> --material petg
    python make_3mf.py <design_name> --stl-dir <folder>  # STLs somewhere else

Writes <root>/3MF/<name>/<name>_<MATERIAL>.3mf (sliced by Bambu Studio, plates arranged, ready to send
to the printer), using the design's recommended print settings from <root>/3MF/<name>/<name>_print.json
when it exists (they are saved inside the 3MF). Parts in different colours get a 3MF per colour:
print settings "part_colours", then product.json pieces.<part>.colour, then the part's colour in the
Layerling project when it is one of your filaments. If the design has product info, its print time and
grams are refreshed too. Needs a root folder (`/elkana-generate structure`),
a Bambu Lab printer and Bambu Studio.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from elkana_config import CFG, PRINTER, design_paths, threemf_enabled  # noqa: E402
from product import _key, layerling_colours  # noqa: E402


def part_colours(dp, stems, material, source=None):
    """{stem: colour} for slice.py --colours. product.json wins; the design source's colours (`source`
    {stem: hex}, else the Layerling project) count only when they are one of the user's filaments, so
    preview-only colours never split the files."""
    info = json.loads(dp["product_json"].read_text(encoding="utf-8")) if dp["product_json"].exists() else {}
    pieces = info.get("pieces") or {}
    spools = {str(f.get("hex", "")).lower() for f in CFG.get("filaments", [])
              if str(f.get("material", "")).lower() == material.split("-")[0]}
    if source is None:
        lyl = layerling_colours(dp)
        source = {s: lyl.get(_key(s)) for s in stems}
    out = {}
    for s in stems:
        p = pieces.get(s) or pieces.get(re.sub(r"_\d+$", "", s)) or {}
        if p.get("colour"):
            out[s] = p["colour"]
        elif str(source.get(s) or "").lower() in spools:
            out[s] = source[s]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--material")
    ap.add_argument("--stl-dir")
    ap.add_argument("--quality")
    a = ap.parse_args()
    if not threemf_enabled():
        raise SystemExit("No 3MF: set a root folder with `/elkana-generate structure` (Bambu Lab printer + Bambu Studio needed).")
    dp = design_paths(a.name, make=True)
    stl_dir = pathlib.Path(a.stl_dir) if a.stl_dir else dp["stl_dir"]
    stls = sorted(str(p) for p in stl_dir.glob("*.stl"))
    if not stls:
        raise SystemExit(f"No STL files in {stl_dir}")
    ps = dp["print_settings"]
    S = json.loads(ps.read_text(encoding="utf-8")) if ps.exists() else {}
    mat = (a.material or S.get("material") or (PRINTER.get("materials") or ["PLA"])[0]).lower()
    out = dp["threemf_dir"] / f"{a.name}_{mat.upper()}.3mf"
    cmd = [sys.executable, str(pathlib.Path(__file__).with_name("slice.py")), "--material", mat]
    if ps.exists():
        cmd += ["--settings", str(ps)]
    else:
        print(f"note: no print settings file {ps}; using the printer's standard profile")
    if a.quality:
        cmd += ["--quality", a.quality]
    cmd += ["--colours", json.dumps(part_colours(dp, [pathlib.Path(s).stem for s in stls], mat))]
    r = subprocess.run(cmd + [str(out), *stls])
    if r.returncode == 0 and dp["product_json"].exists():
        # print time and grams changed: refresh the product info (text only, the pictures stay)
        subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("product.py")), a.name, "--no-images",
                        "--stl-dir", str(stl_dir)])
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
