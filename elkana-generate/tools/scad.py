"""Build an OpenSCAD design: export each part, check it, check fits, render preview.png.

    python scad.py <openscad folder>/<name>.scad                 # build everything
    python scad.py <name>.scad --open                            # also open it live in OpenSCAD
    python scad.py <name>.scad --material petg                   # 3MF for PETG instead of the first material
    python scad.py <name>.scad --no-3mf                          # skip the 3MF
    python scad.py <name>.scad --no-product                      # skip the product info (shop text + images)

Where files go follows the user's folder structure (`/elkana-generate structure`, settings `folders.root`):
STLs + preview.png into <root>/STL/<name>/, and, when the printer is a Bambu Lab with Bambu Studio
installed, a sliced, print-ready <root>/3MF/<name>/<name>_<MATERIAL>.3mf with the design's recommended
print settings (<root>/3MF/<name>/<name>_print.json) saved inside. Then the product info for the shop
(product.py): <root>/Product/<name>/product.md and product.json, with the archive in
<root>/Product ZIPs/<name>_product.zip.
After the build, product.py --photos packages the two approved concept previews. Without a root folder,
STLs go to stl/ next to the .scad file.

Conventions for a design's .scad file (see ../templates/example_stackable_drawer.scad):
  part = "assembly"; // [assembly, partA, partB]   <- every value except "assembly" is exported
  placed = false;   <- true: draw a part where it sits in the assembly (fit check);
                       false: in print orientation on the bed
  fit_poses = [ ... ];  (optional) extra `pose` values for the fit check (drawer positions, hinge angles)
  colors = ["#hex", ...];  (optional, in /* [Hidden] */) preview colour per part, in `part` order

Fit check: every pair of placed parts must not overlap (volume ~0).
"""
import argparse
import functools
import itertools
import json
import pathlib
import re
import subprocess
import sys

import numpy as np
import trimesh

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cad import check, overhangs, to_bed, to_manifold  # noqa: E402
from elkana_config import CFG, MAC, PRINTER, WINDOWS, design_paths, openscad, openscad_app, threemf_enabled  # noqa: E402
from render import PALETTE, render_panels  # noqa: E402


@functools.lru_cache(None)
def manifold_flag():
    """`--backend=manifold` is much faster, but only newer OpenSCAD builds have it."""
    try:
        h = subprocess.run([openscad(), "--help"], capture_output=True, text=True, timeout=60)
        return ["--backend=manifold"] if "backend" in (h.stdout + h.stderr) else []
    except Exception:
        return []


def scad_values(src, var):
    m = re.search(rf'^\s*{var}\s*=\s*[^;]+;\s*//\s*\[([^\]]+)\]', src, re.M)
    return [v.strip().strip('"') for v in m.group(1).split(",")] if m else []


def scad_list(src, var):
    m = re.search(rf'^\s*{var}\s*=\s*\[([^\]]*)\]\s*;', src, re.M)
    return [v.strip().strip('"') for v in m.group(1).split(",") if v.strip()] if m else []


def run_scad(scad, out, defines):
    args = [openscad(), *manifold_flag(), "-o", str(out)]
    for k, v in defines.items():
        args += ["-D", f"{k}={v}"]
    r = subprocess.run(args + [str(scad)], capture_output=True, text=True)
    log = r.stdout + r.stderr
    errors = [l for l in log.splitlines() if re.search(r"ERROR|WARNING", l)]
    if r.returncode != 0 or not pathlib.Path(out).exists():
        print(log[-2000:], file=sys.stderr)
        raise SystemExit(f"OpenSCAD failed for {defines}")
    return errors


def open_live(scad):
    app = openscad_app()
    if MAC:
        subprocess.Popen(["open", "-a", app, str(scad)])
    elif WINDOWS:
        subprocess.Popen([app, str(scad)], creationflags=0x00000008)  # DETACHED_PROCESS
    else:
        subprocess.Popen([app, str(scad)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scad")
    ap.add_argument("--open", action="store_true", help="open the design live in OpenSCAD")
    ap.add_argument("--no-fit", action="store_true")
    ap.add_argument("--material", help="material for the 3MF (default: the first of the user's materials)")
    ap.add_argument("--no-3mf", action="store_true", help="don't make the print-ready 3MF")
    ap.add_argument("--no-product", action="store_true", help="don't make the product info (text, images, zip)")
    a = ap.parse_args()

    scad = pathlib.Path(a.scad).resolve()
    src = scad.read_text(encoding="utf-8")
    here = scad.parent
    parts = [p for p in scad_values(src, "part") if p != "assembly"]
    if not parts:
        raise SystemExit('No `part = "assembly"; // [assembly, ...]` line found.')
    colors = scad_list(src, "colors")
    color = lambda i: colors[i] if i < len(colors) else PALETTE[i % len(PALETTE)]
    tmp = here / ".build"
    tmp.mkdir(exist_ok=True)
    name = scad.stem
    dp = design_paths(name, make=True)
    stl_dir = dp["stl_dir"] if CFG["folders"].get("root") else here / "stl"
    stl_dir.mkdir(parents=True, exist_ok=True)
    preview = stl_dir / "preview.png"

    print(f"{scad.name}: parts {parts}")
    ok = True
    meshes = {}
    for p in parts:
        out = stl_dir / f"{p}.stl"
        warns = run_scad(scad, out, {"part": f'"{p}"', "placed": "false"})
        tm = to_bed(trimesh.load(out, force="mesh"))
        tm.export(out)
        probs = check(tm, p) + warns
        ok &= not probs
        meshes[p] = tm
        ov, zr = overhangs(tm)
        ovs = f"overhang {ov:.0f} mm2 at z {zr[0]:.1f}-{zr[1]:.1f}" if ov > 1 else "no overhangs"
        print(f"  {p + '.stl':24s} {np.round(tm.extents, 1)} mm  {tm.volume / 1000:6.1f} cm3  {ovs}  "
              f"{'OK' if not probs else 'PROBLEM: ' + '; '.join(probs)}")

    first_placed = None
    if not a.no_fit:
        poses = scad_list(src, "fit_poses") or [None]
        print("  fit check (overlap between assembled parts, mm3):")
        for pose in poses:
            placed = {}
            for p in parts:
                d = {"part": f'"{p}"', "placed": "true"}
                if pose is not None:
                    d["pose"] = pose
                f = tmp / f"placed_{p}.stl"
                run_scad(scad, f, d)
                placed[p] = to_manifold(trimesh.load(f, force="mesh"))
            if first_placed is None:
                first_placed = {p: trimesh.load(tmp / f"placed_{p}.stl", force="mesh") for p in parts}
            worst = 0.0
            for (p1, m1), (p2, m2) in itertools.combinations(placed.items(), 2):
                ov = (m1 ^ m2).volume()
                worst = max(worst, ov)
                if ov > 1e-3:
                    ok = False
                    print(f"    pose {pose}: {p1} vs {p2} OVERLAP {ov:.3f}")
            print(f"    pose {pose if pose is not None else '-'}: {'OK' if worst <= 1e-3 else 'COLLISION'}")

    if first_placed:
        asm_items = [(first_placed[p], color(i)) for i, p in enumerate(parts)]
    else:
        asm = tmp / "assembly.stl"
        run_scad(scad, asm, {"part": '"assembly"'})
        asm_items = [(trimesh.load(asm, force="mesh"), color(0))]
    asm_files = []          # the assembly in its default pose, for the product pictures and sizes
    if first_placed:
        for p in parts:
            f = tmp / f"asm_{p}.stl"
            run_scad(scad, f, {"part": f'"{p}"', "placed": "true"})
            asm_files.append(str(f))
    else:
        f = tmp / "asm_assembly.stl"
        asm_items[0][0].export(f)
        asm_files.append(str(f))
    panels = [(asm_items, 25, -125, "Assembly")]
    panels += [([(meshes[p], color(i))], 28, -120, f"{p}.stl (print orientation)") for i, p in enumerate(parts)]
    render_panels(panels[:4], preview, panel_size=5)
    print(f"  STLs + preview: {stl_dir}")

    if ok and not a.no_3mf and threemf_enabled():
        ps = dp["print_settings"]
        S = json.loads(ps.read_text(encoding="utf-8")) if ps.exists() else {}
        mat = (a.material or S.get("material") or (PRINTER.get("materials") or ["PLA"])[0]).lower()
        out3 = dp["threemf_dir"] / f"{name}_{mat.upper()}.3mf"
        cmd = [sys.executable, str(pathlib.Path(__file__).with_name("slice.py")), "--material", mat]
        if ps.exists():
            cmd += ["--settings", str(ps)]
        else:
            print(f"  note: no print settings file {ps}; 3MF uses the standard profile")
        from make_3mf import part_colours
        cmd += ["--colours", json.dumps(part_colours(dp, parts, mat, {p: colors[i] for i, p in enumerate(parts)
                                                                      if i < len(colors)}))]
        r = subprocess.run(cmd + [str(out3), *[str(stl_dir / f"{p}.stl") for p in parts]], capture_output=True, text=True)
        print("  3MF:" if r.returncode == 0 else "  3MF FAILED:", (r.stdout + r.stderr).strip().replace("\n", "\n    "))
    if ok and not a.no_product and CFG.get("shop", {}).get("product_info", True):
        cmd = [sys.executable, str(pathlib.Path(__file__).with_name("product.py")), name, "--stl-dir", str(stl_dir),
               "--no-images", "--colors", json.dumps({p: color(i) for i, p in enumerate(parts)})]
        cmd += ["--assembly", *asm_files]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print("  product info:" if r.returncode == 0 else "  PRODUCT INFO FAILED:",
              ("\n" + r.stdout + r.stderr).rstrip().replace("\n", "\n  "))
    print("ALL OK" if ok else "SOME CHECKS FAILED")

    if a.open:
        open_live(scad)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
