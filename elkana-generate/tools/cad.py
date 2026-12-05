"""Shared helpers for code-built STL designs (manifold3d + trimesh).

    import sys; sys.path.insert(0, "<elkana tools folder>")
    from cad import *

BED and CLEAR come from the user's printer settings (~/.elkana/config.json).
"""
import pathlib

import numpy as np
import trimesh
from manifold3d import Manifold

from elkana_config import BED, CLEAR, PRINTER  # noqa: F401


# ---------- primitives ----------
def box(x0, y0, z0, x1, y1, z1):
    """Axis-aligned box from corner (x0,y0,z0) to (x1,y1,z1)."""
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def hull(points):
    return Manifold.hull_points([tuple(map(float, p)) for p in points])


def prism_xz(profile, y0, y1):
    """Extrude a convex XZ profile along Y."""
    return hull([(x, y, z) for (x, z) in profile for y in (y0, y1)])


def cyl(h, r, r2=None, center=False, seg=96):
    """Cylinder along Z."""
    return Manifold.cylinder(h, r, r if r2 is None else r2, circular_segments=seg, center=center)


def rounded_box(x, y, z, r, seg=48):
    """Box from origin with vertical edges rounded by r."""
    corners = [cyl(z, r, seg=seg).translate([cx, cy, 0]) for cx in (r, x - r) for cy in (r, y - r)]
    return Manifold.compose(corners).hull()


# ---------- conversion / orientation ----------
def to_manifold(tm):
    return Manifold(trimesh_mesh(tm))


def trimesh_mesh(tm):
    from manifold3d import Mesh
    return Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32))


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


def rot(tm, axis, deg):
    tm = tm.copy()
    tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(deg), axis))
    return tm


def to_bed(tm):
    """Move a mesh so it sits on z=0 at the origin corner."""
    tm = tm.copy()
    tm.apply_translation(-tm.bounds[0])
    return tm


# ---------- checks ----------
def overhangs(tm, angle=45.0, first_layer=0.2):
    """Area (mm2) of faces pointing down steeper than `angle` from vertical, above the first layer,
    and the (min, max) height where they are. Faces on the bed don't count."""
    n, c, a = tm.face_normals, tm.triangles_center, tm.area_faces
    m = (n[:, 2] < -np.sin(np.radians(angle)) - 1e-3) & (c[:, 2] > tm.bounds[0][2] + first_layer)
    if not m.any():
        return 0.0, None
    return float(a[m].sum()), (float(c[m, 2].min()), float(c[m, 2].max()))


def check(tm, name="part"):
    problems = []
    if not tm.is_watertight:
        problems.append("not watertight")
    if tm.volume <= 0:
        problems.append("non-positive volume (inverted normals?)")
    ext = tm.extents
    if any(e > b for e, b in zip(sorted(ext[:2]), sorted(BED[:2]))) or ext[2] > BED[2]:
        problems.append(f"too big for the {PRINTER['model']} bed {BED} - split it or use another plate")
    if tm.bounds[0][2] < -1e-6:
        problems.append("below bed (z<0)")
    return problems


def export_parts(parts, out_dir):
    """parts: {filename: trimesh (already in print orientation)}. Writes STLs, prints a report."""
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ok = True
    for name, tm in parts.items():
        tm = to_bed(tm)
        probs = check(tm, name)
        ok &= not probs
        tm.export(out / name)
        print(f"{name:24s} {np.round(tm.extents, 1)} mm  {tm.volume/1000:6.1f} cm3  "
              f"{'OK' if not probs else 'PROBLEM: ' + ', '.join(probs)}")
    return ok


def interference(a, b):
    """Overlap volume (mm3) of two manifolds; 0 means they don't collide."""
    return (a ^ b).volume()
