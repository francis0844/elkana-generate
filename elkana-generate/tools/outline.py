#!/usr/bin/env python3
"""Turn a picture of a character into a print-ready outlined SVG (/elkana-generate convert).

  outline.py <image> [name] [--size 40] [--line 0.6] [--gap 0.5] [--mode auto|lines|colour|draw]
             [--background auto|keep|remove] [--detail low|normal|high] [--edits edits.json] [--out DIR]

Every line is redrawn from its centre line at one width in millimetres, so thin strokes in the
picture still print. Writes <name>.svg (real mm size), <name>.png (transparent) and <name>_check.png
(picture next to the outline, with a mm grid; gaps tighter than --gap are marked red).

--edits is a JSON file, coordinates in mm from the top-left corner (the grid on the check picture):
  {"erase": [[[x,y],[x,y],[x,y]]],
   "add":   [{"points": [[x,y],[x,y]], "width": 0.6, "closed": false}],
   "fill":  [[[x,y],[x,y],[x,y]]],
   "dots":  [{"at": [x,y], "d": 1.2}]}
Erase runs first, so a line can be removed and redrawn in the same file.
"""
import argparse, json, pathlib, re, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy import ndimage as ndi
from skimage import measure, morphology
import cv2

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

DETAIL = {  # colours looked for, smallest colour area kept (mm2), smallest mark kept (mm2)
    "low": (4, 6.0, 0.40),
    "normal": (6, 2.5, 0.15),
    "high": (9, 1.0, 0.05),
}


def settings():
    try:
        import elkana_config as c
        root = c.root()
        return float(c.CFG["printer"].get("nozzle", 0.4)), root, pathlib.Path(c.CFG["workspace"]).expanduser()
    except Exception:
        return 0.4, None, pathlib.Path.cwd()


def disk(radius_px):
    r = max(1, int(round(radius_px)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def dilate(mask, radius_px):
    return cv2.dilate(mask.astype(np.uint8), disk(radius_px)) > 0


def erode(mask, radius_px):
    return cv2.erode(mask.astype(np.uint8), disk(radius_px)) > 0


def drop_small(mask, min_px):
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    if not n:
        return mask
    size = np.bincount(lab.ravel())
    keep = size >= min_px
    keep[0] = False
    return keep[lab]


def prune(skel, ink, min_px):
    """Cut the short forks a centre line grows at square or bumpy stroke ends."""
    skel = np.pad(skel, 1)
    width = np.pad(ndi.distance_transform_edt(ink), 1)
    around = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    count = lambda: ndi.convolve(skel.astype(np.uint8), np.ones((3, 3), np.uint8), mode="constant") - skel
    for _ in range(2):
        n = count()
        for y, x in zip(*np.nonzero(skel & (n == 1))):
            path, cur, seen = [(y, x)], (y, x), {(y, x)}
            while len(path) < 200:
                nxt = [(cur[0] + dy, cur[1] + dx) for dy, dx in around
                       if skel[cur[0] + dy, cur[1] + dx] and (cur[0] + dy, cur[1] + dx) not in seen]
                if not nxt:
                    break                                    # a free-standing stroke: keep it
                cur = nxt[0]
                if n[cur] >= 3:                              # reached a junction
                    poke = np.hypot(cur[0] - y, cur[1] - x) + width[y, x] - width[cur]  # how far it sticks out
                    if len(path) < 3 * width[cur] and poke < max(min_px, 0.5 * width[cur]):
                        for q in path:
                            skel[q] = False
                    break
                seen.add(cur)
                path.append(cur)
        skel = morphology.skeletonize(skel)
    return skel[1:-1, 1:-1]


def find_character(rgb, alpha, how):
    """Mask of the character and a word saying how it was found."""
    h, w = alpha.shape
    if (alpha < 128).mean() > 0.01:
        return alpha >= 128, "transparency"
    if how == "keep":
        return np.ones((h, w), bool), "whole picture"
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    edge = max(2, min(h, w) // 100)
    border = np.concatenate([lab[:edge].reshape(-1, 3), lab[-edge:].reshape(-1, 3),
                             lab[:, :edge].reshape(-1, 3), lab[:, -edge:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    if (np.linalg.norm(border - bg, axis=1) < 14).mean() > 0.85:  # plain backdrop
        like = np.linalg.norm(lab - bg, axis=2) < 14
        lab_cc, _ = ndi.label(like)
        touching = np.unique(np.concatenate([lab_cc[0], lab_cc[-1], lab_cc[:, 0], lab_cc[:, -1]]))
        mask = ~np.isin(lab_cc, touching[touching > 0])
        how_found = "plain background removed"
    else:  # busy backdrop: GrabCut, assuming the character is away from the very edge
        scale = min(1.0, 700 / max(h, w))
        small = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        gm = np.zeros(small.shape[:2], np.uint8)
        sh, sw = gm.shape
        rect = (int(sw * .03), int(sh * .03), int(sw * .94), int(sh * .94))
        cv2.setRNGSeed(1)
        cv2.grabCut(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), gm, rect, np.zeros((1, 65)), np.zeros((1, 65)), 6,
                    cv2.GC_INIT_WITH_RECT)
        fg = np.isin(gm, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
        mask = cv2.resize(fg, (w, h), interpolation=cv2.INTER_NEAREST) > 0
        how_found = "busy background removed (check the cut-out)"
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, disk(max(h, w) / 250)) > 0
    mask = ndi.binary_fill_holes(drop_small(mask, 0.002 * h * w))
    if mask.mean() < 0.02:
        return np.ones((h, w), bool), "whole picture (no background found)"
    return mask, how_found


def looks_like_line_art(rgb, mask):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    s, v = hsv[..., 1][mask], hsv[..., 2][mask]
    plain = ((v < 90) | ((v > 200) & (s < 40))).mean()
    return plain > 0.9


def colour_edges(rgb, mask, ink, k, min_region_px):
    """Centre lines where two clearly different colour areas meet."""
    smooth = cv2.bilateralFilter(cv2.medianBlur(rgb, 5), 9, 50, 9)
    lab = cv2.cvtColor(smooth, cv2.COLOR_RGB2LAB).astype(np.float32)
    use = mask & ~dilate(ink, 2)
    px = lab[use]
    if len(px) < k * 10:
        return np.zeros_like(mask)
    sample = px[:: max(1, len(px) // 40000)]
    cv2.setRNGSeed(1)
    _, _, centres = cv2.kmeans(sample, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 4,
                               cv2.KMEANS_PP_CENTERS)
    # shades of one colour (soft shading) count as one area
    parent = list(range(k))
    for i in range(k):
        for j in range(i + 1, k):
            d = centres[i] - centres[j]
            if np.hypot(d[1], d[2]) < 12 and abs(d[0]) < 55:
                parent = [parent[i] if p == parent[j] else p for p in parent]
    dist = np.stack([np.linalg.norm(lab - c, axis=2) for c in centres])
    label = np.array(parent)[dist.argmin(0)] + 1
    label[~use] = 0
    keep = np.zeros_like(mask)
    for v in np.unique(label[label > 0]):
        keep |= drop_small(label == v, min_region_px)
    if not keep.any():
        return keep
    _, (iy, ix) = ndi.distance_transform_edt(~keep, return_indices=True)
    label = label[iy, ix]
    label = cv2.medianBlur(label.astype(np.uint8), 9)
    label[~mask] = 0
    edges = np.zeros_like(mask)
    a, b = label[:, :-1], label[:, 1:]
    edges[:, :-1] |= (a != b) & (a > 0) & (b > 0)
    a, b = label[:-1], label[1:]
    edges[:-1] |= (a != b) & (a > 0) & (b > 0)
    return edges


def to_polygons(black, ppmm):
    """Smooth closed outlines (mm) around the black areas."""
    soft = cv2.GaussianBlur(np.pad(black, 3).astype(np.float32), (0, 0), 1.0)
    out = []
    for c in measure.find_contours(soft, 0.5):
        c = measure.approximate_polygon(c, 0.7)
        if len(c) >= 4:
            out.append([((p[1] - 3 + 0.5) / ppmm, (p[0] - 3 + 0.5) / ppmm) for p in c[:-1]])
    return out


def rasterise(polys, shape, ppmm, ss=1):
    """Even-odd fill of the outlines, as a bool image."""
    canvas = np.zeros((shape[0] * ss, shape[1] * ss), np.uint8)
    for p in polys:
        one = np.zeros_like(canvas)
        pts = np.round((np.array(p) * ppmm * ss - 0.5) * 16).astype(np.int32)
        cv2.fillPoly(one, [pts], 1, cv2.LINE_8, 4)
        canvas ^= one
    return canvas > 0


def apply_edits(black, edits, ppmm, line):
    img = Image.fromarray((black * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    P = lambda pts: [(x * ppmm, y * ppmm) for x, y in pts]
    for poly in edits.get("erase", []):
        d.polygon(P(poly), fill=0)
    for s in edits.get("add", []):
        pts = P(s["points"])
        if s.get("closed"):
            pts = pts + pts[:1]
        w = max(line, float(s.get("width", line))) * ppmm
        d.line(pts, fill=255, width=int(round(w)), joint="curve")
        for x, y in pts:
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)
    for poly in edits.get("fill", []):
        d.polygon(P(poly), fill=255)
    for dot in edits.get("dots", []):
        x, y = P([dot["at"]])[0]
        r = max(line, float(dot.get("d", line))) * ppmm / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return np.array(img) > 127


def check_picture(path, source, black, tight, ppmm):
    h, w = black.shape
    scale = 900 / max(h, w)
    size = (int(w * scale), int(h * scale))
    right = np.full((h, w, 3), 255, np.uint8)
    right[black] = (20, 20, 20)
    right[tight] = (230, 30, 30)
    panels = [source.resize(size, Image.LANCZOS), Image.fromarray(right).resize(size, Image.LANCZOS)]
    pad, top = 34, 22
    sheet = Image.new("RGB", (2 * (size[0] + pad) + 10, size[1] + top + 10), "white")
    try:
        font = ImageFont.load_default(size=13)
    except TypeError:
        font = ImageFont.load_default()
    for i, panel in enumerate(panels):
        x0 = pad + i * (size[0] + pad)
        sheet.paste(panel, (x0, top))
        d = ImageDraw.Draw(sheet, "RGBA")
        step = 5 if max(h, w) / ppmm <= 80 else 10
        for mm in range(0, int(w / ppmm) + 1, step):
            x = x0 + mm * ppmm * scale
            d.line([(x, top), (x, top + size[1])], fill=(0, 110, 255, 60))
            d.text((x - 5, 4), str(mm), fill=(0, 80, 200), font=font)
        for mm in range(0, int(h / ppmm) + 1, step):
            y = top + mm * ppmm * scale
            d.line([(x0, y), (x0 + size[0], y)], fill=(0, 110, 255, 60))
            d.text((x0 - 24, y - 7), str(mm), fill=(0, 80, 200), font=font)
    sheet.save(path)


def main():
    nozzle, root, workspace = settings()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("name", nargs="?")
    ap.add_argument("--size", type=float, default=40.0, help="longest side of the drawing in mm (default 40)")
    ap.add_argument("--line", type=float, help="line width in mm (default 1.5 x nozzle)")
    ap.add_argument("--gap", type=float, help="smallest white gap wanted in mm (default 1.25 x nozzle)")
    ap.add_argument("--mode", choices=["auto", "lines", "colour", "draw"], default="auto")
    ap.add_argument("--background", choices=["auto", "keep", "remove"], default="auto")
    ap.add_argument("--detail", choices=list(DETAIL), default="normal")
    ap.add_argument("--no-silhouette", action="store_true", help="don't add a line around the whole character")
    ap.add_argument("--edits", help="JSON of strokes to add or erase (mm)")
    ap.add_argument("--out", help="output folder")
    a = ap.parse_args()

    line = a.line or round(1.5 * nozzle, 2)
    gap = a.gap or round(1.25 * nozzle, 2)
    if line < nozzle * 1.1:
        line = round(nozzle * 1.1, 2)
        print(f"note: line width raised to {line} mm, the thinnest a {nozzle} mm nozzle prints reliably")
    name = re.sub(r"[^\w\-]+", "_", a.name or pathlib.Path(a.image).stem).strip("_") or "outline"
    if a.out:
        out = pathlib.Path(a.out)
    else:
        out = root / "SVG" / name if root else workspace / "designs" / name / "svg"

    pic = ImageOps.exif_transpose(Image.open(a.image)).convert("RGBA")
    if max(pic.size) > 2400:
        pic.thumbnail((2400, 2400), Image.LANCZOS)
    arr = np.array(pic)
    alpha = arr[..., 3]
    flat = Image.new("RGBA", pic.size, "white")
    flat.alpha_composite(pic)
    rgb = np.array(flat.convert("RGB"))
    mask, found = find_character(rgb, alpha, a.background)

    # crop to the character and scale so that `size` mm is exactly its longest side
    ys, xs = np.nonzero(mask)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    cw, ch = box[2] - box[0], box[3] - box[1]
    ppmm = min(30.0, 3200 / a.size)
    margin = int(round(line * ppmm)) + 4
    scale = (a.size * ppmm - 2 * margin) / max(cw, ch)
    if scale <= 0:
        sys.exit("--size is too small for this line width")
    new = (max(1, int(round(cw * scale))), max(1, int(round(ch * scale))))
    crop = Image.fromarray(rgb[box[1]:box[3], box[0]:box[2]]).resize(new, Image.LANCZOS)
    cmask = Image.fromarray((mask[box[1]:box[3], box[0]:box[2]] * 255).astype(np.uint8)).resize(new, Image.BILINEAR)
    source = ImageOps.expand(crop, margin, "white")
    rgb = np.array(source)
    mask = np.array(ImageOps.expand(cmask, margin, 0)) > 127
    h, w = mask.shape

    mode = a.mode
    if mode == "auto":
        mode = "lines" if looks_like_line_art(rgb, mask) else "colour"
    n_colours, region_mm2, mark_mm2 = DETAIL[a.detail]
    half = line * ppmm / 2

    black = np.zeros((h, w), bool)
    if mode != "draw":
        grey = cv2.GaussianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (0, 0), 0.8)
        if mode == "lines":
            thresh, _ = cv2.threshold(grey[mask].reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            ink = (grey <= min(max(thresh, 90), 190)) & dilate(mask, 2)
        else:
            value = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)[..., 2]
            hat = cv2.morphologyEx(grey, cv2.MORPH_BLACKHAT, disk(1.2 * ppmm))
            ink = ((value < 75) | ((hat > 45) & (grey < 140))) & dilate(mask, 2)
        ink = drop_small(ink, mark_mm2 * ppmm ** 2)

        # wide black areas: small ones (pupils, noses) stay solid, big ones become an outline
        radius = max(half * 1.6, 0.55 * ppmm)
        core = cv2.morphologyEx(ink.astype(np.uint8), cv2.MORPH_OPEN, disk(radius)) > 0
        core = drop_small(core, 1.2 * ppmm ** 2)             # smaller = just a place where lines meet
        lab, n = ndi.label(core)
        sizes = np.bincount(lab.ravel(), minlength=1)
        small = sizes <= 9.0 * ppmm ** 2
        small[0] = False
        seeds = small[lab]
        filled = ink & dilate(seeds, radius) if seeds.any() else seeds   # grow back into the corners
        parts, _ = ndi.label(ink, structure=np.ones((3, 3)))
        part_size = np.bincount(parts.ravel())
        whole = [i for i in np.unique(parts[seeds]) if i and part_size[i] <= 12.0 * ppmm ** 2]
        # small round-ish blobs (pupils, dots) keep their own size instead of becoming a thin line
        whole += [r.label for r in measure.regionprops(parts)
                  if r.area <= 12.0 * ppmm ** 2 and r.solidity > 0.85 and r.axis_minor_length > line * ppmm * 0.8
                  and r.axis_major_length < 2.2 * r.axis_minor_length]
        filled |= np.isin(parts, whole)
        big = core & ~seeds
        big_full = (dilate(big, radius) & ink) if big.any() else big
        rim = big_full & ~erode(big_full, 1)
        thin = ink & ~filled & ~big_full
        thin = drop_small(thin, mark_mm2 * ppmm ** 2)
        skel = prune(morphology.skeletonize(ink), ink, 2)
        near = dilate(filled | big_full, 2)
        centre = (skel & ~near) | morphology.skeletonize(rim)
        centre |= skel & dilate(thin, 2) & ~erode(filled | big_full, half)   # keep strokes joined

        if mode == "colour":
            edges = colour_edges(rgb, mask, ink, n_colours, region_mm2 * ppmm ** 2)
            edges &= ~dilate(ink, 3)  # a drawn line already covers these
            edges = drop_small(edges, 1.5 * ppmm)
            centre |= edges

        black = dilate(centre, half) | filled

    if mode == "colour" and not a.no_silhouette:
        solid_mask = ndi.binary_fill_holes(drop_small(mask, 2 * ppmm ** 2))
        rim = solid_mask & ~erode(solid_mask, 1)
        rim &= ~dilate(black | (ink if mode != "draw" else False), 3)
        black |= dilate(drop_small(rim, 0.8 * ppmm), half)

    if a.edits:
        black = apply_edits(black, json.loads(pathlib.Path(a.edits).read_text(encoding="utf-8")), ppmm, line)

    # slivers of white too small to survive printing are filled in
    holes, n = ndi.label(~black)
    if n:
        depth = ndi.maximum(ndi.distance_transform_edt(~black), holes, np.arange(1, n + 1))
        sliver = np.concatenate([[False], np.atleast_1d(depth) < gap * ppmm * 0.35])
        black |= sliver[holes]
    if not black.any():
        sys.exit("nothing to draw: try --mode colour, --background keep, or --mode draw with --edits")

    polys = to_polygons(black, ppmm)
    black = rasterise(polys, (h, w), ppmm)

    # gaps tighter than `gap`: white that a gap-wide disk cannot reach, long enough to matter
    white = ~black
    r = gap * ppmm / 2
    reach = cv2.morphologyEx(np.pad(white, int(r) + 2, constant_values=True).astype(np.uint8), cv2.MORPH_OPEN, disk(r))
    p = int(r) + 2
    tight = white & ~(reach[p:p + h, p:p + w] > 0)
    lab, n = ndi.label(tight, structure=np.ones((3, 3)))
    tight_mm = 0.0
    keep = np.zeros(n + 1, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        extent = np.hypot(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) / ppmm
        if extent >= 1.0:  # shorter bits are just inside corners
            keep[i] = True
            tight_mm += extent
    tight = keep[lab]

    out.mkdir(parents=True, exist_ok=True)
    W, H = w / ppmm, h / ppmm
    d = "".join("M" + "L".join(f"{x:.3f},{y:.3f}" for x, y in p) + "Z" for p in polys)
    svg = out / f"{name}.svg"
    svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.3f}mm" height="{H:.3f}mm" '
                   f'viewBox="0 0 {W:.3f} {H:.3f}">\n  <path fill="#000000" fill-rule="evenodd" d="{d}"/>\n</svg>\n',
                   encoding="utf-8")
    big = rasterise(polys, (h, w), ppmm, ss=2)
    aa = cv2.resize(big.astype(np.uint8) * 255, (w, h), interpolation=cv2.INTER_AREA)
    png = np.zeros((h, w, 4), np.uint8)
    png[..., 3] = aa
    Image.fromarray(png).save(out / f"{name}.png")
    check_picture(out / f"{name}_check.png", source, black, tight, ppmm)

    ys, xs = np.nonzero(black)
    print(f"character:  {found}")
    print(f"mode:       {mode}, detail {a.detail}")
    print(f"drawing:    {(xs.max() - xs.min() + 1) / ppmm:.1f} x {(ys.max() - ys.min() + 1) / ppmm:.1f} mm")
    print(f"lines:      {line} mm wide (nozzle {nozzle} mm)")
    print(f"tight gaps: about {tight_mm:.0f} mm under {gap} mm" + ("  (red on the check picture)" if tight_mm else ""))
    print(f"svg:        {svg}")
    print(f"png:        {out / (name + '.png')}")
    print(f"check:      {out / (name + '_check.png')}")


if __name__ == "__main__":
    main()
