"""Accurate preview images (orthographic z-buffer renderer with outlines).

CLI:   python render.py out.png part1.stl part2.stl ...   (one panel per STL)
API:   render_panels([ (items, elev, azim, title), ... ], "out.png")
       where items = [(trimesh_or_manifold, "#color"), ...]
       photo(items, "out.png", elev, azim): a product picture (smooth shading, soft light, ground shadow,
       warm studio background), used for the shop images.
Camera: azim -120 looks from the front-left (front of a model = -Y side).
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import trimesh

PALETTE = ["#d4d4d4", "#f0a050", "#86acd6", "#9ccc7a", "#d98cb3", "#e6d36a"]


def _as_trimesh(m):
    if isinstance(m, trimesh.Trimesh):
        return m
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))


def _view(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    fwd = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return np.stack([right, up, -fwd])


def render(items, elev=25, azim=-120, size=900, pad=0.06):
    R = _view(elev, azim)
    light = R.T @ np.array([-0.35, 0.6, 0.75]); light /= np.linalg.norm(light)
    tris, cols, obj = [], [], []
    for k, (m, color) in enumerate(items):
        tm = _as_trimesh(m)
        s = 0.42 + 0.58 * np.clip(tm.face_normals @ light, 0, 1)
        tris.append(tm.vertices[tm.faces])
        cols.append(np.array(matplotlib.colors.to_rgb(color))[None] * s[:, None])
        obj.append(np.full(len(tm.faces), k))
    tris, cols, obj = np.concatenate(tris), np.concatenate(cols), np.concatenate(obj)
    P = tris @ R.T
    lo, hi = P[..., :2].reshape(-1, 2).min(0), P[..., :2].reshape(-1, 2).max(0)
    scale = size * (1 - 2 * pad) / (hi - lo).max()
    P[..., :2] = (P[..., :2] - lo) * scale + (size - (hi - lo) * scale) / 2
    zbuf = np.full((size, size), -np.inf); img = np.ones((size, size, 3)); fid = -np.ones((size, size), int)
    for i, tri in enumerate(P):
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        xa, xb = int(max(min(x0, x1, x2), 0)), int(min(max(x0, x1, x2) + 1, size))
        ya, yb = int(max(min(y0, y1, y2), 0)), int(min(max(y0, y1, y2) + 1, size))
        if xa >= xb or ya >= yb:
            continue
        X, Y = np.meshgrid(np.arange(xa, xb) + .5, np.arange(ya, yb) + .5)
        a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
        b = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
        c = 1 - a - b
        z = a * z0 + b * z1 + c * z2
        sub = zbuf[ya:yb, xa:xb]
        upd = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (z > sub + 1e-6)
        sub[upd] = z[upd]
        img[ya:yb, xa:xb][upd] = cols[i]
        fid[ya:yb, xa:xb][upd] = i
    f = np.maximum(fid, 0)
    key = np.where(fid >= 0, obj[f] * 1000 + np.round(cols[f].sum(-1) * 40), -1)
    zf = np.where(np.isfinite(zbuf), zbuf, -1e9)
    edge = np.zeros(fid.shape, bool)
    for d in ((0, 1), (1, 0)):
        edge |= (key != np.roll(key, (-d[0], -d[1]), (0, 1))) | \
                (np.abs(zf - np.roll(zf, (-d[0], -d[1]), (0, 1))) > 2.0)
    img[edge] *= 0.35
    return img[::-1]


def render_panels(panels, out, panel_size=6.0):
    """panels: list of (items, elev, azim, title)."""
    fig, axs = plt.subplots(1, len(panels), figsize=(panel_size * len(panels), panel_size + 0.5))
    axs = np.atleast_1d(axs)
    for ax, (items, el, az, title) in zip(axs, panels):
        ax.imshow(render(items, el, az)); ax.set_title(title, fontsize=13); ax.axis("off")
    plt.tight_layout()
    plt.savefig(out, dpi=90, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


def _blur(a, r):
    """Fast soft blur: three box blurs of radius r (≈ gaussian)."""
    r = max(int(r), 1)
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode="edge"), axis=ax)
            a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return a


def _raster(tris, cols, size, want_color=True):
    """Rasterize projected triangles (N,3,3) with per-corner colours (N,3,3). Returns zbuf, img, face id."""
    zbuf = np.full((size, size), -np.inf)
    img = np.zeros((size, size, 3)) if want_color else None
    fid = -np.ones((size, size), int)
    for i, tri in enumerate(tris):
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        xa, xb = int(max(min(x0, x1, x2), 0)), int(min(max(x0, x1, x2) + 1, size))
        ya, yb = int(max(min(y0, y1, y2), 0)), int(min(max(y0, y1, y2) + 1, size))
        if xa >= xb or ya >= yb:
            continue
        X, Y = np.meshgrid(np.arange(xa, xb) + .5, np.arange(ya, yb) + .5)
        a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
        b = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
        c = 1 - a - b
        z = a * z0 + b * z1 + c * z2
        sub = zbuf[ya:yb, xa:xb]
        upd = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (z > sub + 1e-6)
        if not upd.any():
            continue
        sub[upd] = z[upd]
        fid[ya:yb, xa:xb][upd] = i
        if want_color:
            C = cols[i]
            img[ya:yb, xa:xb][upd] = (a[upd, None] * C[0] + b[upd, None] * C[1] + c[upd, None] * C[2])
    return zbuf, img, fid


def photo(items, out=None, elev=22, azim=-125, size=1600, bg=("#f6f3ee", "#e7e1d8"), ss=2, pad=0.10):
    """Product picture of the meshes in `items` [(mesh, "#hex"), ...], standing as they are (z up).

    Smooth shading with a soft key light, fill and a little plastic sheen, thin outlines, a blurred
    contact shadow on the ground and a warm studio background. Writes a PNG when `out` is given and
    returns the image (H, W, 3 floats)."""
    N = size * ss
    R = _view(elev, azim)
    key = R.T @ np.array([-0.45, 0.55, 0.70]); key /= np.linalg.norm(key)
    fill = R.T @ np.array([0.6, 0.1, 0.8]); fill /= np.linalg.norm(fill)
    eye = R.T @ np.array([0, 0, 1.0])
    half = key + eye; half /= np.linalg.norm(half)
    tris, cols, obj, flat = [], [], [], []
    zmin = min(_as_trimesh(m).bounds[0][2] for m, _ in items)
    for k, (m, color) in enumerate(items):
        tm = _as_trimesh(m)
        sm = tm.smooth_shaded if len(tm.faces) < 400000 else tm
        vn = sm.vertex_normals[sm.faces]                                   # (F,3,3)
        base = np.array(matplotlib.colors.to_rgb(color))
        lum = base @ [0.3, 0.59, 0.11]
        if lum < 0.2:                                                      # black plastic reads as charcoal
            base = base + (0.2 - lum) * 0.9
        dif = np.clip(vn @ key, 0, 1)
        fil = np.clip(vn @ fill, 0, 1)
        spec = np.clip(vn @ half, 0, 1) ** 40
        amb = 0.40 + 0.12 * vn[..., 2]                                     # sky above, ground below
        shade = amb + 0.55 * dif + 0.15 * fil
        top = 0.93 if lum > 0.85 else 1.0                                  # keep white from clipping
        rim = (1 - np.abs(vn @ eye)) ** 3 * (0.05 + 0.20 * (lum < 0.25))
        c = np.clip(base[None, None] * shade[..., None] * top
                    + ((0.10 + 0.25 * (lum < 0.25)) * spec + rim)[..., None], 0, 1)
        tris.append(sm.vertices[sm.faces]); cols.append(c); obj.append(np.full(len(sm.faces), k))
        fv = tm.vertices.copy(); fv[:, 2] = zmin
        flat.append(fv[tm.faces])
    tris, cols, obj, flat = np.concatenate(tris), np.concatenate(cols), np.concatenate(obj), np.concatenate(flat)
    P, F = tris @ R.T, flat @ R.T
    pts = np.concatenate([P[..., :2].reshape(-1, 2), F[..., :2].reshape(-1, 2)])
    lo, hi = pts.min(0), pts.max(0)
    scale = N * (1 - 2 * pad) / (hi - lo).max()
    off = (N - (hi - lo) * scale) / 2
    for A in (P, F):
        A[..., :2] = (A[..., :2] - lo) * scale + off
        A[..., 2] *= scale
    zbuf, img, fid = _raster(P, cols, N)
    _, _, sfid = _raster(F, None, N, want_color=False)
    # background: soft vertical gradient (top -> bottom), then the contact shadow
    t0, t1 = (np.array(matplotlib.colors.to_rgb(c)) for c in bg)
    g = np.linspace(0, 1, N)[:, None, None]
    back = (t1 * g + t0 * (1 - g)) * np.ones((N, N, 3))   # row 0 = bottom after the flip below
    shadow = _blur((sfid >= 0).astype(float), N * 0.012) * 0.22 + _blur((sfid >= 0).astype(float), N * 0.045) * 0.12
    back *= (1 - shadow)[..., None]
    hit = fid >= 0
    res = np.where(hit[..., None], img, back)
    # thin outlines on silhouettes and creases between parts / depth jumps
    f = np.maximum(fid, 0)
    keyid = np.where(hit, obj[f], -1)
    zf = np.where(hit, zbuf, -1e12)
    edge = np.zeros(hit.shape, bool)
    for d in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        edge |= (keyid != np.roll(keyid, d, (0, 1))) | (np.abs(zf - np.roll(zf, d, (0, 1))) > 3.0 * ss)
    res[edge & hit] *= 0.55
    res = res[::-1]
    res = res.reshape(size, ss, size, ss, 3).mean((1, 3))
    if out:
        plt.imsave(out, np.clip(res, 0, 1))
    return res


if __name__ == "__main__":
    out, files = sys.argv[1], sys.argv[2:]
    panels = [([(trimesh.load(f, force="mesh"), PALETTE[i % len(PALETTE)])], 28, -120,
               f.split("/")[-1]) for i, f in enumerate(files)]
    render_panels(panels, out)
    print("wrote", out)
