"""Make a design's product info for selling it: product.md, product.json, product images and a zip.

    python product.py <name>                                   # after the STLs (and 3MF) exist
    python product.py <name> --assembly a.stl b.stl ...        # parts standing as they are used
    python product.py <name> --colors '{"base": "#FFFFFF"}'    # part colours (the most used one is the picture colour)
    python product.py <name> --photos hero.png angle.jpg        # publish two reviewed photos
    python product.py <name> --no-images                       # refresh metadata without touching photos
    python product.py <name> --references                      # render private CAD views on request

Writes into <root>/Product/<name>/ (`elkana_config.py paths <name>`):
  product.json   the product's text, written by the AI first (title, description, category, care,
                 extra_materials, pieces); this tool adds what it measures: size per piece, print time,
                 grams, images. Re-running keeps every key it does not measure (colours_per_set, extra_md,
                 hand keys inside print; a print with per-order "orders" is kept whole) and refreshes the rest.
  product.md     the same, readable: name, description, size, print hours, grams, images, category,
                 other materials needed.
  .photo-reference/   optional private CAD views from --references
  images/             <name>_01_hero.png and <name>_02_angle.png after --photos
The archive goes to <root>/Product ZIPs/<name>_product.zip and contains the product sheet,
product.json and published photos.

Sizes and print stats come from the STLs and sliced 3MF. Assembly STLs are kept in .assembly/
for reference and sizing on later runs. The image tool makes the photos, and --photos packages them.
"""
import argparse
import json
import math
import os
import pathlib
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import trimesh
from PIL import Image, ImageOps

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from elkana_config import CFG, PRINTER, design_paths  # noqa: E402
from render import PALETTE, photo  # noqa: E402
import hardware as hw  # noqa: E402

# product.json keys this tool works out on every run. Every other key in product.json is the AI's or the
# user's (text, colours_per_set, extra_md, ...) and is carried over unchanged.
MEASURED_KEYS = ("dimensions", "size", "print", "images", "colour", "part_colours", "design")
# Keys of "print" measured from the sliced 3MF; any other key in "print" is hand-kept.
PRINT_KEYS = ("source", "hours", "time", "grams", "material", "plates", "note")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fmt_time(sec):
    h, m = int(sec // 3600), int(round(sec % 3600 / 60))
    if m == 60:
        h, m = h + 1, 0
    return f"{h} h {m} min" if h else f"{m} min"


def fmt_size(e):
    mm = " × ".join(f"{v:.0f}" if v >= 20 else f"{v:.1f}" for v in e)
    inch = " × ".join(f"{v / 25.4:.1f}" for v in e)
    return f"{mm} mm ({inch} in)"


def read_3mf(path):
    """Print time (s) and grams per plate from a sliced Bambu 3MF."""
    plates = []
    with zipfile.ZipFile(path) as z:
        if "Metadata/slice_info.config" not in z.namelist():
            return plates
        root = ET.fromstring(z.read("Metadata/slice_info.config"))
    for pl in root.iter("plate"):
        md = {m.get("key"): m.get("value") for m in pl.findall("metadata")}
        fil = [{"type": f.get("type"), "color": f.get("color"), "grams": float(f.get("used_g") or 0)}
               for f in pl.findall("filament")]
        plates.append({"plate": int(md.get("index", len(plates) + 1)), "seconds": float(md.get("prediction") or 0),
                       "grams": float(md.get("weight") or sum(f["grams"] for f in fil)),
                       "parts": len(pl.findall("object")), "filaments": fil})
    return plates


def read_colour_set(path):
    """read_3mf of a design's 3MF plus the other-colour files slice.py listed in <stem>.files.json."""
    path = pathlib.Path(path)
    manifest = path.with_name(path.stem + ".files.json")
    files = [path]
    if manifest.exists():
        names = json.loads(manifest.read_text(encoding="utf-8"))
        files += [path.with_name(n) for n in names if n != path.name and path.with_name(n).exists()]
    plates = [p for f in files for p in read_3mf(f)]
    for i, p in enumerate(plates, 1):
        p["plate"] = i
    return plates


def spool_hex(name, material=None):
    for f in CFG.get("filaments", []):
        if f.get("colour", "").lower() == str(name).lower() and (not material or f.get("material", "").upper() == material.upper()):
            return f.get("hex")
    return None


def _key(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def layerling_colours(dp):
    """Read top-level part colours from the saved Layerling project."""
    out = {}
    project = dp["layerling"]
    legacy_assembly = project.with_name(f"{project.stem}_assembly.lyl")
    for f in (project, legacy_assembly):
        try:
            with zipfile.ZipFile(f) as z:
                d = json.loads(z.read("project.json"))
        except Exception:
            continue
        states = d.get("states") or []
        st = next((x for x in states if x.get("id") == d.get("sceneStateId")), states[-1] if states else {})
        roots = set(st.get("rootNodeIds") or [])
        for n in st.get("nodes", []):
            df = n.get("definition") or {}
            if (not roots or n.get("nodeId") in roots) and not df.get("hole") and df.get("name") and df.get("color"):
                out.setdefault(_key(df["name"]), df["color"])
        if out:
            break
    return out


def piece_label(stem, design):
    s = stem[len(design) + 1:] if stem.startswith(design + "_") and stem != design else stem
    return s.replace("_", " ").strip().capitalize() or design.replace("_", " ").capitalize()


def layout_row(meshes, gap_frac=0.25):
    """Place meshes (print orientation) side by side along X, on the ground, centred."""
    out, x = [], 0.0
    gap = max(m.extents[:2].max() for m in meshes) * gap_frac
    cols = max(1, math.ceil(math.sqrt(len(meshes) * 1.6)))
    rows = [meshes[i:i + cols] for i in range(0, len(meshes), cols)]
    y = 0.0
    for row in rows:
        x, depth = 0.0, max(m.extents[1] for m in row)
        for m in row:
            c = m.copy()
            c.apply_translation([x - c.bounds[0][0], y - c.bounds[0][1], -c.bounds[0][2]])
            out.append(c)
            x += c.extents[0] + gap
        y -= depth + gap
    return out


def reference_hardware(extra_materials, assembly):
    """Place schematic purchased parts in the CAD references."""
    hardware = []
    for e in extra_materials:
        r = e.get("render") if isinstance(e, dict) else None
        if not r:
            continue
        if not assembly:
            print(f"  note: extra_materials '{e['name']}' has a render but no --assembly was given; skipping its picture")
            continue
        where = r.get("attach")
        pt = hw.attach_point(assembly, where) if where else np.zeros(3)
        if pt is None:
            print(f"  note: extra_materials '{e['name']}' render.attach '{where}' isn't a part of this design; skipping its picture")
            continue
        mesh = hw.build(r.get("shape", "block"), {k: v for k, v in r.items() if k not in ("shape", "attach", "rotate", "colour")})
        if r.get("rotate"):
            mesh.apply_transform(trimesh.transformations.rotation_matrix(np.radians(r["rotate"]), [0, 0, 1]))
        mesh.apply_translation(pt)
        hardware.append((mesh, r.get("colour", hw.HARDWARE_HEX)))
    return hardware


def publish_photos(imgdir, name, sources):
    """Validate both photos before publishing them under the gallery filenames.

    Each photo is staged as a hidden file next to its final name and renamed into place. Never stage
    in a temporary subfolder: on a synced folder (iCloud Desktop & Documents) deleting that folder
    can reach the sync server before the move out of it does, and the sync then deletes the
    published hero from images/ a few seconds after this tool has exited.
    """
    files = [f"{name}_01_hero.png", f"{name}_02_angle.png"]
    imgdir.mkdir(parents=True, exist_ok=True)
    staged = []
    try:
        for source, filename in zip(sources, files):
            handle, temporary = tempfile.mkstemp(dir=imgdir, prefix=f".{filename}.", suffix=".tmp")
            os.close(handle)
            os.chmod(temporary, 0o644)          # mkstemp makes it owner-only; photos are shared files
            staged.append(pathlib.Path(temporary))
            with Image.open(source) as photo_file:
                ImageOps.exif_transpose(photo_file).convert("RGB").save(staged[-1], format="PNG")
        if staged[0].read_bytes() == staged[1].read_bytes():
            raise ValueError("The main photo and alternate angle must be different images.")
        for temporary, filename in zip(staged, files):
            temporary.replace(imgdir / filename)
    finally:
        for temporary in staged:
            temporary.unlink(missing_ok=True)
    for suffix in ("02_front", "03_side", "04_top", "05_parts"):
        (imgdir / f"{name}_{suffix}.png").unlink(missing_ok=True)
    return [
        {"file": f"images/{files[0]}", "alt": "Main product photo"},
        {"file": f"images/{files[1]}", "alt": "Product from another angle"},
    ]


def print_orders_md(pr):
    """Print section for per-order print data kept in product.json (collections such as clicker sets).

    print.material_note: added as written after the material ("(Bambu PETG), up to 3 colours per clicker")
    print.single_order:  {grams_min, grams_max, hours_min, hours_max} for one order
    print.orders:        [{title, category, grams, minutes, ams_changes}], one table row each
    print.orders_columns: names of the first two table columns (default ["Clicker", "Set"])
    print.plates:        [{plate, grams, minutes}] batch plates, listed on one line
    """
    orders = pr.get("orders") or []
    mat = pr.get("material") or ""
    out = [f"- **Material:** {mat}" + (f" {pr['material_note']}" if pr.get("material_note") else "")] if mat else []
    one = pr.get("single_order") or {}
    mins = [o["minutes"] for o in orders if o.get("minutes") is not None]
    grams = [o["grams"] for o in orders if o.get("grams") is not None]
    g_lo, g_hi = one.get("grams_min", min(grams, default=None)), one.get("grams_max", max(grams, default=None))
    # a single_order given by hand wins over the table's range (one order may need every row: body + head)
    t_lo = one["hours_min"] * 3600 if one.get("hours_min") else (min(mins) * 60 if mins else None)
    t_hi = one["hours_max"] * 3600 if one.get("hours_max") else (max(mins) * 60 if mins else None)
    if g_lo is not None and t_lo:
        g_txt = f"{g_lo:.0f} g" if round(g_lo) == round(g_hi) else f"{g_lo:.0f}–{g_hi:.0f} g"
        t_txt = fmt_time(t_lo) if round(t_lo / 60) == round(t_hi / 60) else f"{fmt_time(t_lo)} – {fmt_time(t_hi)}"
        out.append(f"- **{pr.get('single_order_label', 'One clicker (single order, base then cap)')}:** {g_txt}, {t_txt}")
    if orders:
        ams = any("ams_changes" in o for o in orders)
        head = pr.get("orders_columns") or ["Clicker", "Set"]      # e.g. ["Print", "Filament"] for other products
        out += ["", f"| {head[0]} | {head[1]} | Grams | Print time |" + (" AMS changes |" if ams else ""),
                "|---|---|---|---|" + ("---|" if ams else "")]
        out += [f"| {o.get('title', '')} | {o.get('category', '')} | {o.get('grams', 0):.1f} | "
                f"{fmt_time(o.get('minutes', 0) * 60)} |" + (f" {o.get('ams_changes', '')} |" if ams else "") for o in orders]
    named = [p for p in pr.get("plates") or [] if isinstance(p, dict) and p.get("minutes") is not None]
    if named:
        sizes = {sum(1 for o in orders if o.get("category") == p.get("plate")) for p in named}
        each = f" ({sizes.pop()} clickers each)" if len(sizes) == 1 and 0 not in sizes else ""
        out += ["", f"Batch plates{each}: " + "; ".join(
            f"{p['plate']} {p.get('grams', 0):.0f} g, {fmt_time(p['minutes'] * 60)}" for p in named)]
    return out


def add_extra_md(lines, extra_md):
    """product.json "extra_md": {"Section heading": "markdown"} is added at the end of that section
    (a new section before Product images when the heading is not in the sheet)."""
    if not isinstance(extra_md, dict):
        return lines
    for heading, text in extra_md.items():
        block = [str(text).rstrip()]
        starts = [i for i, l in enumerate(lines) if l == f"## {heading}"]
        if starts:
            end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
            while end > starts[0] + 1 and lines[end - 1] == "":
                end -= 1
            lines[end:end] = [""] + block
        else:
            at = next((i for i, l in enumerate(lines) if l == "## Product images"), len(lines))
            if at < len(lines):
                lines[at:at] = [f"## {heading}", ""] + block + [""]
            else:
                lines += ["", f"## {heading}", ""] + block
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--stl-dir")
    ap.add_argument("--assembly", nargs="*", default=[], help="STLs of the parts as they stand in use")
    ap.add_argument("--colors", help='JSON {"part": "#hex"} (part = STL file name without .stl)')
    photos = ap.add_mutually_exclusive_group()
    photos.add_argument("--photos", nargs=2, type=pathlib.Path, metavar=("HERO", "ANGLE"),
                        help="publish exactly two reviewed photorealistic product images")
    photos.add_argument("--no-images", action="store_true", help="refresh metadata only (default)")
    photos.add_argument("--references", action="store_true", help="render private CAD reference views")
    ap.add_argument("--size", type=int, default=1200, help="reference image size in pixels (square)")
    ap.add_argument("--publish-3mf", nargs="+", metavar="FILE", help="exact print files for publishing from a shared folder")
    ap.add_argument("--defer-publish", action="store_true", help="stage a reviewed archive for a bulk upload")
    a = ap.parse_args()

    name = a.name
    dp = design_paths(name, make=True)
    stl_dir = pathlib.Path(a.stl_dir) if a.stl_dir else dp["stl_dir"]
    stls = sorted(stl_dir.glob("*.stl"))
    if not stls:
        raise SystemExit(f"No STL files in {stl_dir}: build the design first.")
    pdir = dp["product_dir"]
    pjson = dp["product_json"]
    info = json.loads(pjson.read_text(encoding="utf-8")) if pjson.exists() else {}
    ps = dp["print_settings"]
    S = json.loads(ps.read_text(encoding="utf-8")) if ps.exists() else {}
    material = (S.get("material") or (PRINTER.get("materials") or ["PLA"])[0]).upper()

    # --- parts, colours, assembled positions ------------------------------------------------------
    parts = {p.stem: trimesh.load(p, force="mesh") for p in stls}
    asm = {}
    keep = pdir / ".assembly"          # the assembly is kept here, so later runs can reuse it
    if a.assembly:
        keep.mkdir(parents=True, exist_ok=True)
        for old in keep.glob("*.stl"):
            old.unlink()
        for f in a.assembly:
            shutil.copy(f, keep / re.sub(r"^(placed|asm)_", "", pathlib.Path(f).name))
    asm_files = a.assembly or sorted(str(f) for f in keep.glob("*.stl"))
    for f in asm_files:
        st = re.sub(r"^(placed|asm)_", "", pathlib.Path(f).stem)
        asm[st] = trimesh.load(f, force="mesh")
    reference_dir = pdir / ".photo-reference"
    colours_file = reference_dir / "colours.json"
    if a.colors:
        given = json.loads(a.colors)
        reference_dir.mkdir(parents=True, exist_ok=True)
        colours_file.write_text(json.dumps(given), encoding="utf-8")
    else:
        given = json.loads(colours_file.read_text(encoding="utf-8")) if colours_file.exists() else {}
    pinfo = info.get("pieces") or {}
    main_hex = S.get("hex") or spool_hex(S.get("colour", ""), material)

    lyl_cols = layerling_colours(dp)

    def part_hex(stem, i):
        """product.json pieces > --colors (OpenSCAD `colors`) > the Layerling project's part colours > main"""
        base = re.sub(r"_\d+$", "", stem)
        p = pinfo.get(stem) or pinfo.get(base) or {}
        if p.get("colour"):
            return spool_hex(p["colour"], material) or p["colour"]
        for k in (stem, base, stem[len(name) + 1:] if stem.startswith(name + "_") else stem,
                  base[len(name) + 1:] if base.startswith(name + "_") else base):
            if given.get(k):
                return given[k]
            if lyl_cols.get(_key(k)):
                return lyl_cols[_key(k)]
        return main_hex or PALETTE[i % len(PALETTE)]

    hexes = {st: part_hex(st, i) for i, st in enumerate(parts)}
    hexes = {k: (v if str(v).startswith("#") else spool_hex(v) or PALETTE[0]) for k, v in hexes.items()}
    if asm and set(asm) >= set(parts):
        scene = [(asm[st], hexes[st]) for st in parts]
    elif asm:
        scene = [(m, hexes.get(st, main_hex or PALETTE[0])) for st, m in asm.items()]
    else:
        scene = list(zip(layout_row(list(parts.values()), 0.15), [hexes[st] for st in parts]))
    area = {}
    for m, c in scene:                    # the main colour = the one covering the most surface
        area[str(c).lower()] = area.get(str(c).lower(), 0) + m.area
    main_col = max(area, key=area.get) if area else (main_hex or PALETTE[0])
    def cname(h):
        return next((f["colour"] for f in CFG.get("filaments", []) if str(f.get("hex", "")).lower() == str(h).lower()
                     and f.get("material", "").upper() == material), None) or \
            next((f["colour"] for f in CFG.get("filaments", []) if str(f.get("hex", "")).lower() == str(h).lower()), None) or h
    colour_name = cname(main_col)
    part_colours = {}
    for st in parts:                       # "Black (Bottle), White (Base sleeve)"
        lab = (pinfo.get(st) or pinfo.get(re.sub(r"_\d+$", "", st)) or {}).get("name") or piece_label(re.sub(r"_\d+$", "", st), name)
        part_colours.setdefault(lab, cname(hexes[st]))
    multi = len(set(str(h).lower() for h in hexes.values())) > 1

    # --- sizes (per piece, grouped: hook_1..hook_4 -> Hook × 4) -----------------------------------
    pieces = []
    for st, m in parts.items():
        e = np.asarray((asm[st] if st in asm else m).extents)
        base = re.sub(r"_\d+$", "", st)
        lab = (pinfo.get(st) or pinfo.get(base) or {}).get("name") or piece_label(base, name)
        for p in pieces:
            if p["key"] == base and np.allclose(p["size_mm"], e, atol=0.05):
                p["qty"] += 1
                break
        else:
            pieces.append({"key": base, "name": lab, "qty": 1, "size_mm": [round(float(v), 1) for v in e]})
    if scene:
        lo = np.min([m.bounds[0] for m, _ in scene], 0)
        hi = np.max([m.bounds[1] for m, _ in scene], 0)
        overall = [round(float(v), 1) for v in hi - lo]
    else:
        overall = pieces[0]["size_mm"]
    one = len(parts) == 1
    if not asm and not one:
        overall = None
    dims_text = fmt_size(overall) if one else (f"Assembled: {fmt_size(overall)}; " if overall else "") + "; ".join(
        f"{p['name']}{' × ' + str(p['qty']) if p['qty'] > 1 else ''}: {fmt_size(p['size_mm'])}" for p in pieces)

    # --- print time and filament from the sliced 3MF ----------------------------------------------
    tdir = dp["threemf_dir"]
    cands = [tdir / f"{name}_{material}.3mf"] + sorted(tdir.glob("*.3mf"), key=lambda p: -p.stat().st_mtime)
    threemf = next((c for c in cands if c.exists()), None)
    plates = read_colour_set(threemf) if threemf else []
    if plates:
        secs, grams = sum(p["seconds"] for p in plates), sum(p["grams"] for p in plates)
        printinfo = {"source": threemf.name, "hours": round(secs / 3600, 2), "time": fmt_time(secs),
                     "grams": round(grams, 1), "material": material,
                     "plates": [{"plate": p["plate"], "time": fmt_time(p["seconds"]), "grams": round(p["grams"], 1),
                                 "parts": p["parts"]} for p in plates]}
    else:
        vol = sum(m.volume for m in parts.values()) / 1000
        printinfo = {"source": None, "hours": None, "time": "not sliced yet", "grams": None, "material": material,
                     "note": f"solid volume {vol:.1f} cm3; slice the design (3MF) for real hours and grams"}
        print("  note: no sliced 3MF found, so print time and grams are missing")
    old_print = info.get("print") if isinstance(info.get("print"), dict) else {}
    if old_print.get("orders"):
        # Per-order print data (collections such as clicker sets) is kept as written: one sliced 3MF
        # cannot stand for every order, so it is not rebuilt from the 3MF.
        printinfo = old_print
        plates = old_print.get("plates") or []
        print("  note: kept the print data in product.json (it has per-order figures); edit it there to change it")
    else:
        printinfo = {**{k: v for k, v in old_print.items() if k not in PRINT_KEYS}, **printinfo}
    manual_print = bool(old_print.get("orders"))

    # --- images ----------------------------------------------------------------------------------
    images = info.get("images", [])
    if a.photos:
        if any(".photo-reference" in path.parts for path in a.photos):
            ap.error("Supply the reviewed realistic listing photos. Private CAD reference views cannot be published.")
        try:
            images = publish_photos(pdir / "images", name, a.photos)
            info["gallery_kind"] = "reviewed_product_photographs"
        except (OSError, ValueError) as error:
            ap.error(f"could not publish photos: {error}")
    elif a.references:
        reference_dir.mkdir(parents=True, exist_ok=True)
        references = scene + reference_hardware(info.get("extra_materials") or [], asm)
        for label, elevation, azimuth in (("hero", 22, -125), ("angle", 29, -35)):
            photo(references, reference_dir / f"{label}.png", elevation, azimuth, size=a.size)
        print(f"  CAD photo references: {reference_dir}")
        if not asm and len(parts) > 1:
            print("  note: these references show loose parts; supply assembled STLs before making photos")

    # --- product.json -----------------------------------------------------------------------------
    title = info.get("title") or name.replace("_", " ").title()
    cats = CFG.get("shop", {}).get("categories") or []
    cat = info.get("category") or ""
    if cats and cat and not all(c.strip() in cats for c in cat.split(",")):
        print(f"  note: category '{cat}' is not one of the shop's: {', '.join(cats)}")
    extra = [e if isinstance(e, dict) else {"name": str(e)} for e in (info.get("extra_materials") or [])]
    out = {k: v for k, v in info.items() if k not in MEASURED_KEYS}
    out.update({"title": title, "slug": info.get("slug") or slug(title), "category": cat,
                "description": info.get("description", ""), "extra_materials": extra,
                "dimensions": dims_text, "size": {"overall_mm": overall, "pieces": [
                    {k: p[k] for k in ("name", "qty", "size_mm")} for p in pieces]},
                "print": printinfo, "images": images, "colour": colour_name,
                "part_colours": part_colours if multi else {}, "design": name})
    pdir.mkdir(parents=True, exist_ok=True)
    pjson.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # --- product.md ---------------------------------------------------------------------------------
    L = [f"# {title}", ""]
    per_set = info.get("colours_per_set") if isinstance(info.get("colours_per_set"), dict) else {}
    sheet_material = printinfo.get("material") or material
    L += [f"**Category:** {cat or '_(to choose)_'}  ", f"**Material:** {sheet_material}" +
          (f" · colours per set: {'; '.join(f'{s} ({c})' for s, c in per_set.items())}" if per_set
           else f" · colours: {', '.join(f'{c} ({p})' for p, c in part_colours.items())}" if multi
           else f" · colour: {colour_name}" if colour_name else ""), ""]
    L += ["## Description", "", out["description"] or "_(to write)_", ""]
    L += ["## Size", ""]
    if one:
        L += [f"- {fmt_size(overall)} (W × D × H)", ""]
    else:
        L += ([f"- **Assembled:** {fmt_size(overall)} (W × D × H)", ""] if overall else
              ["Sizes as printed (assembled size not measured).", ""]) + ["| Piece | Qty | Size (W × D × H) |", "|---|---|---|"]
        L += [f"| {p['name']} | {p['qty']} | {fmt_size(p['size_mm'])} |" for p in pieces] + [""]
    L += ["## Print", ""]
    if manual_print:
        L += print_orders_md(printinfo)
    elif plates:
        L += [f"- **Print time:** {printinfo['time']} ({printinfo['hours']} h)",
              f"- **Filament:** {printinfo['grams']:.0f} g {material}"]
        if len(plates) > 1:
            L += [f"- **Plates:** {len(plates)}", "", "| Plate | Time | Filament | Parts |", "|---|---|---|---|"]
            L += [f"| {p['plate']} | {p['time']} | {p['grams']:.0f} g | {p['parts']} |" for p in printinfo["plates"]]
    else:
        L += ["- **Print time / filament:** not sliced yet (" + printinfo["note"] + ")"]
    L += ["", "## Other materials needed", ""]
    L += [f"- {e['name']}" + (f" × {e['qty']}" if e.get("qty") else "") + (f" ({e['note']})" if e.get("note") else "")
          for e in extra] or ["- None: everything is printed."]
    if info.get("care"):
        L += ["", "## Care", "", info["care"]]
    if images:
        L += ["", "## Product images", ""] + [f"![{i['alt']}]({i['file']})" for i in images]
    L = add_extra_md(L, info.get("extra_md"))
    dp["product_md"].write_text("\n".join(L) + "\n", encoding="utf-8")

    # --- zip ---------------------------------------------------------------------------------------
    zp = dp["product_zip"]
    paths = [pdir / image["file"] for image in images]
    if (info.get("gallery_kind") != "reviewed_product_photographs" or len(paths) != 2
            or not all(path.is_file() for path in paths) or paths[0].read_bytes() == paths[1].read_bytes()):
        print("Draft metadata saved. Supply two distinct reviewed photographs with --photos to finish this revision.")
        return
    with tempfile.NamedTemporaryFile(dir=zp.parent, suffix=".zip", delete=False) as temp:
        staged = pathlib.Path(temp.name)
    try:
        with zipfile.ZipFile(staged, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(dp["product_md"], "product.md")
            z.write(pjson, "product.json")
            for i in images:
                z.write(pdir / i["file"], i["file"])
        staged.replace(zp)
    finally:
        staged.unlink(missing_ok=True)

    print(f"  product: {title} | {cat or 'no category yet'} | {dims_text}")
    print("  print: " + ("per order, kept from product.json" if manual_print else
                         f"{printinfo['time']}, " + (f"{printinfo['grams']:.0f} g {material}" if plates else "grams unknown"))
          + f" | {len(images)} images | extra materials: {', '.join(e['name'] for e in extra) or 'none'}")
    print(f"  product files: {pdir}")
    print(f"  product ZIP: {zp}")
    if not info.get("description") or not cat:
        print("  note: product.json has no description or category yet; write them and run again")

    if (a.photos and not a.defer_publish and CFG.get("publishing", {}).get("repository")
            and info.get("recipe") != "clicker" and "clicker" not in name.lower()):
        from publish_product import publish
        publish(name, a.publish_3mf or [])


if __name__ == "__main__":
    main()
