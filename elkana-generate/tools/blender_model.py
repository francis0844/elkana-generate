"""Blender side of the layerling route: shape the free-form parts of any model in Blender, then finish
them in Layerling (reference/blender.md).

Runs inside Blender 4.2+ (tested on 5.3), in the user's open Blender through blender_live.py, or
headless with  <blender> -b --factory-startup --python <script>.

Blender makes the forms that are hard to build from boxes and cylinders: curved bodies, ergonomic
grips, organic or sculpted shapes, lofts, sweeps, turned profiles and soft transitions. Layerling adds
everything that needs an exact size afterwards: holes, threads, slots, hinges, snaps, lids, fits,
mounting faces, text, plates, checks and export. Don't model exact functional features in Blender.

Frame (1 unit = 1 mm, the scene is set to millimetres) = Layerling's frame:
  the bed is z = 0 and z is up (Layerling's elevation), the front faces -y (Layerling's +z),
  x is the same. Model each part where it sits in the assembled design; blender_layerling.py places it
  in Layerling at that same spot, so Layerling features line up with it.

    import sys; sys.path.insert(0, '<tools>'); import importlib, blender_model as bm; importlib.reload(bm)
    bm.setup('Pebble Soap Dish', palette=['#F8F4E9', '#579051'])
    bm.guide_box('soap bar 90 x 60 x 25', (90, 60, 25), (0, 0, 8))
    dish = bm.extrude('dish', 0, bm.superellipse(120, 85, 3.2, 96), 14, round_top=5, round_bottom=2)
    bm.brush(dish, (0, 0, 14), 48, -4, facing=(0, 0, 1))   # press a soft hollow into the top only
    bm.snapshot('<...>/pebble_soap_dish_iso.png', 'iso')
    m = bm.export('<layerling_dir>/source/blender/pebble_soap_dish',
                  blend='<layerling_dir>/source/blender/pebble_soap_dish.blend')

Then: <python> <tools>/blender_layerling.py <...>/manifest.json --project-id <id>
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

import blender_clicker as _bc

# Shared helpers (same behaviour as for clickers)
live, show, to_mesh, relax, brush, mirror_x = _bc.live, _bc.show, _bc.to_mesh, _bc.relax, _bc.brush, _bc.mirror_x
MAX_TRIANGLES = 300_000      # per part: heavier meshes make Layerling slow and its booleans fail
COLL = {'part': 'Model Parts', 'guide': 'Model Guides'}


# ---------------------------------------------------------------- scene
def _material(slot):
    sc = bpy.context.scene
    pal = list(sc.get('model_palette', ['#D0D0D0']))
    name = f'Model slot {slot + 1}'
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    col = _bc._hex(pal[slot] if slot < len(pal) else '#FF00FF')
    mat.diffuse_color = col
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = col
        bsdf.inputs['Roughness'].default_value = .5
    return mat


def _paint(obj):
    if obj.get('model_slot') is not None and obj.type == 'MESH':
        obj.data.materials.clear()
        obj.data.materials.append(_material(int(obj['model_slot'])))
    return obj


def setup(title, palette, reset=True):
    """Millimetre scene with the Model Parts / Model Guides collections. reset=True empties the scene
    (use one Blender file per design)."""
    sc = bpy.context.scene
    if reset:
        for o in list(sc.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    us = sc.unit_settings
    us.system, us.scale_length, us.length_unit = 'METRIC', .001, 'MILLIMETERS'
    sc['model_title'], sc['model_palette'] = title, list(palette)
    for k in COLL.values():
        _bc._collection(k)
    _bc._clear_collection(COLL['guide'])
    for i in range(len(palette)):
        _material(i)
    for area in getattr(bpy.context.screen, 'areas', []) or []:
        if area.type == 'VIEW_3D':
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.clip_start, sp.clip_end = .05, 5000
                    sp.shading.color_type = 'MATERIAL'
    try:
        import elkana_config as c
        bed = (c.CFG.get('printer') or {}).get('bed')
        if bed:
            w, d = bed[0], bed[1]
            _guide(f'guide: print bed {w} x {d}', [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)],
                   [(0, 1), (1, 2), (2, 3), (3, 0)])
    except Exception:
        pass
    return sc


def _guide(name, verts, edges):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], list(edges), [])
    o = bpy.data.objects.new(name, me)
    _bc._collection(COLL['guide']).objects.link(o)
    o.display_type, o.hide_render, o.hide_select = 'WIRE', True, True
    o['model_guide'] = True
    return o


def guide_box(name, size, center=(0, 0, 0)):
    """Wire box for something the model must hold, fit in or clear: a soap bar, a shelf gap, a phone.
    center is the box's centre. Guides are never exported."""
    (sx, sy, sz), (cx, cy, cz) = size, center
    v = [(cx + x * sx / 2, cy + y * sy / 2, cz + z * sz / 2) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    e = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    return _guide('guide: ' + name, v, e)


def guide_cylinder(name, radius, height, center=(0, 0, 0), n=48):
    """Wire cylinder standing on z (a bottle, a pole, a cup). center is its bottom centre."""
    cx, cy, cz = center
    v = [(cx + radius * math.cos(2 * math.pi * i / n), cy + radius * math.sin(2 * math.pi * i / n), cz + h)
         for h in (0, height) for i in range(n)]
    e = [(i, (i + 1) % n) for i in range(n)] + [(n + i, n + (i + 1) % n) for i in range(n)] + [(i, n + i) for i in range(0, n, n // 4)]
    return _guide('guide: ' + name, v, e)


def part(obj, name=None, slot=0):
    """Tag a finished object as a part of the model: one exported STL, one Layerling object, coloured
    with palette[slot]."""
    if name:
        obj.name = name
    obj['model_part'], obj['model_slot'] = obj.name, int(slot)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    _bc._collection(COLL['part']).objects.link(obj)
    _paint(obj)
    show(frame=False)                      # the user sees each part arrive
    return obj


def parts():
    return [o for o in bpy.context.scene.objects if o.get('model_part') and not o.hide_get()]


# ---------------------------------------------------------------- 2D outlines
def ellipse(w, d, n=64, center=(0, 0)):
    return [(center[0] + w / 2 * math.cos(2 * math.pi * i / n), center[1] + d / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]


def superellipse(w, d, power=3.0, n=96, center=(0, 0)):
    """A squircle: power 2 is an ellipse, 3-4 a soft rounded rectangle, higher gets boxier."""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        out.append((center[0] + w / 2 * math.copysign(abs(c) ** (2 / power), c),
                    center[1] + d / 2 * math.copysign(abs(s) ** (2 / power), s)))
    return out


def rounded_rect(w, d, r, n=96, center=(0, 0)):
    r = min(r, w / 2, d / 2)
    return resample(fillet([(w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2), (-w / 2, -d / 2)], r, 12), n, center)


def fillet(points, radius, segments=8, closed=True):
    """Round every corner of a 2D polyline (radius per corner: a number or a list)."""
    pts = [Vector(p) for p in points]
    k = len(pts)
    rs = radius if isinstance(radius, (list, tuple)) else [radius] * k
    out = []
    for i in range(k):
        p = pts[i]
        if not closed and i in (0, k - 1) or not rs[i]:
            out.append(tuple(p))
            continue
        a, b = pts[i - 1], pts[(i + 1) % k]
        u, v = (a - p), (b - p)
        r = min(rs[i], u.length / 2, v.length / 2)
        u.normalize(), v.normalize()
        p0, p1 = p + u * r, p + v * r
        for j in range(segments + 1):
            t = j / segments
            q = p0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + p1 * t * t
            out.append((q.x, q.y))
    return out


def resample(points, n, center=(0, 0), closed=True):
    """n points evenly along a closed 2D outline (lofts need the same count on every section)."""
    pts = [Vector(p) for p in points] + ([Vector(points[0])] if closed else [])
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(seg)
    out, i, acc = [], 0, 0.0
    for j in range(n):
        s = total * j / (n if closed else n - 1)
        while i < len(seg) - 1 and acc + seg[i] < s:
            acc += seg[i]
            i += 1
        t = 0 if seg[i] == 0 else (s - acc) / seg[i]
        q = pts[i].lerp(pts[i + 1], min(1, max(0, t)))
        out.append((q.x + center[0], q.y + center[1]))
    return out


# ---------------------------------------------------------------- forms
def _obj_from_bm(name, b):
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    me = bpy.data.meshes.new(name)
    b.to_mesh(me)
    b.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    return o


def _rings_solid(name, rings, cap_ends=True, closed_loop=False):
    """Skin a list of 3D rings (same point count) into one closed surface."""
    b = bmesh.new()
    vs = [[b.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    span = range(len(vs)) if closed_loop else range(len(vs) - 1)
    for i in span:
        r0, r1 = vs[i], vs[(i + 1) % len(vs)]
        for j in range(n):
            b.faces.new((r0[j], r0[(j + 1) % n], r1[(j + 1) % n], r1[j]))
    if cap_ends and not closed_loop:
        b.faces.new(list(reversed(vs[0])))
        b.faces.new(vs[-1])
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    return _obj_from_bm(name, b)


def lathe(name, slot, profile, segments=128):
    """A turned solid (vase, knob, cup, bottle, lampshade, finial): profile is a CLOSED outline of
    (r, z) points in the half-plane r >= 0, revolved about the z axis. Points with r = 0 sit on the axis.
    Round the profile's corners with fillet() first for soft rims."""
    b = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([b.verts.new((0, 0, z))])
        else:
            rings.append([b.verts.new((r * math.cos(2 * math.pi * j / segments), r * math.sin(2 * math.pi * j / segments), z))
                          for j in range(segments)])
    k = len(rings)
    for i in range(k):
        a, c = rings[i], rings[(i + 1) % k]
        if len(a) == 1 and len(c) == 1:
            continue
        for j in range(segments):
            if len(a) == 1:
                b.faces.new((a[0], c[j], c[(j + 1) % segments]))
            elif len(c) == 1:
                b.faces.new((a[j], a[(j + 1) % segments], c[0]))
            else:
                b.faces.new((a[j], a[(j + 1) % segments], c[(j + 1) % segments], c[j]))
    return part(_obj_from_bm(name, b), name, slot)


def extrude(name, slot, outline, height, z=0.0, round_top=0.0, round_bottom=0.0, segments=6):
    """A prism from a 2D outline (any shape), with soft rounded top and bottom edges in mm."""
    b = bmesh.new()
    bot = [b.verts.new((x, y, z)) for x, y in outline]
    top = [b.verts.new((x, y, z + height)) for x, y in outline]
    n = len(outline)
    for j in range(n):
        b.faces.new((bot[j], bot[(j + 1) % n], top[(j + 1) % n], top[j]))
    fb, ft = b.faces.new(list(reversed(bot))), b.faces.new(top)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for face, r in ((ft, round_top), (fb, round_bottom)):
        if r > 0 and face.is_valid:
            bmesh.ops.bevel(b, geom=list(face.edges), offset=r, segments=segments, profile=.5,
                            affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    return part(_obj_from_bm(name, b), name, slot)


def loft(name, slot, sections, axis='z'):
    """Skin between 2D sections: [(position, outline), ...] along `axis`; every outline gets the same
    point count (resampled). Handles, grips, spouts, tapering bodies, a shape that morphs from a circle
    into a square. Ends are capped flat; soften them afterwards with bevel() or brush()."""
    n = max(len(o) for _, o in sections)
    rings = []
    for pos, outline in sections:
        pts = resample(outline, n)
        if axis == 'z':
            rings.append([(x, y, pos) for x, y in pts])
        elif axis == 'x':
            rings.append([(pos, x, y) for x, y in pts])
        else:
            rings.append([(x, pos, y) for x, y in pts])
    return part(_rings_solid(name, rings), name, slot)


def sweep(name, slot, path, radius, closed=False, taper=None, resolution=12):
    """A round tube along a smooth 3D path (hooks, handles, wire-like frames, rings, cable guides).
    radius in mm; taper is an optional list of radius factors, one per path point. Ends are capped."""
    cu = bpy.data.curves.new(name + ' path', 'CURVE')
    cu.dimensions, cu.resolution_u = '3D', resolution
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = radius, 6, True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(path) - 1)
    for i, p in enumerate(path):
        bp = sp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
        bp.radius = taper[i] if taper else 1.0
    sp.use_cyclic_u = closed
    tmp = bpy.data.objects.new(name + ' path', cu)
    bpy.context.scene.collection.objects.link(tmp)
    obj = to_mesh(tmp, name, remove=True)
    bpy.data.curves.remove(cu) if cu.users == 0 else None
    remesh(obj, max(.15, radius / 12))
    return part(obj, name, slot)


def blob(name, slot, balls, resolution=.4, threshold=.6):
    """Soft organic form from blended spheres/ellipsoids: (x, y, z, r) or (x, y, z, rx, ry, rz), with a
    trailing 'cut' to carve. Radii come out as given."""
    mb = bpy.data.metaballs.new(name + ' meta')
    mb.resolution = mb.render_resolution = resolution
    mb.threshold = threshold
    for bl in balls:
        cut = len(bl) and bl[-1] == 'cut'
        bl = [v for v in bl if v != 'cut']
        x, y, z = bl[:3]
        rx, ry, rz = (bl[3],) * 3 if len(bl) == 4 else bl[3:6]
        r = min(rx, ry, rz)
        el = mb.elements.new()
        el.type = 'ELLIPSOID' if (rx, ry, rz) != (r, r, r) else 'BALL'
        el.co, el.radius = (x, y, z), r * _bc._META_GAIN
        el.size_x, el.size_y, el.size_z = rx / r, ry / r, rz / r
        el.stiffness, el.use_negative = 2.0, bool(cut)
    tmp = bpy.data.objects.new(name + ' meta', mb)
    bpy.context.scene.collection.objects.link(tmp)
    return part(to_mesh(tmp, name, remove=True), name, slot)


# ---------------------------------------------------------------- shaping
def _keep(obj, fn):
    fn()
    return _paint(obj)


def remesh(obj, voxel=.3, smooth=0):
    """Fuse overlapping pieces into one closed surface (voxel size in mm). Follow with decimate()."""
    return _keep(obj, lambda: _bc.remesh(obj, voxel, smooth))


def decimate(obj, ratio=.3):
    return _keep(obj, lambda: _bc.decimate(obj, ratio))


def soften(obj, levels=2):
    """Subdivision surface: turns a coarse box-like cage into a smooth organic form."""
    m = obj.modifiers.new('soften', 'SUBSURF')
    m.levels = m.render_levels = levels
    return _keep(obj, lambda: _bc._apply(obj))


def bevel(obj, width, segments=4, angle=30):
    """Round every edge sharper than `angle` degrees by `width` mm (soft, hand-friendly edges)."""
    m = obj.modifiers.new('bevel', 'BEVEL')
    m.width, m.segments, m.limit_method, m.angle_limit = width, segments, 'ANGLE', math.radians(angle)
    m.harden_normals = False
    return _keep(obj, lambda: _bc._apply(obj))


def shell(obj, thickness, inward=True):
    """Hollow a closed form into a wall `thickness` mm thick (vases, lamp shades, covers). Open the
    top afterwards with cut() or leave the opening to Layerling."""
    m = obj.modifiers.new('shell', 'SOLIDIFY')
    m.thickness, m.offset, m.use_even_offset, m.use_quality_normals = thickness, -1 if inward else 1, True, True
    return _keep(obj, lambda: _bc._apply(obj))


def _boolean(obj, other, op, tolerant=False):
    m = obj.modifiers.new(op.lower(), 'BOOLEAN')
    m.operation, m.object, m.solver = op, other, 'EXACT'
    if tolerant:                       # operands that fold or touch themselves (offset surfaces)
        m.use_self, m.use_hole_tolerant = True, True
    _bc._apply(obj)
    bpy.data.objects.remove(other, do_unlink=True)
    return _paint(obj)


def union(obj, other):
    """Join `other` into `obj` exactly (other is consumed). For soft blends use remesh() instead."""
    return _boolean(obj, other, 'UNION')


def cut(obj, cutter, keep=False, tolerant=False):
    """Carve a free-form shape out of `obj`. The cutter is consumed unless keep=True (use keep=True to
    make two colour parts meet without overlapping: cut(body, bow_tie, keep=True)). Exact functional
    holes, slots and threads are Layerling's job, not this."""
    if keep:
        tmp = cutter.copy()
        tmp.data = cutter.data.copy()
        bpy.context.scene.collection.objects.link(tmp)
        return _boolean(obj, tmp, 'DIFFERENCE', tolerant)
    return _boolean(obj, cutter, 'DIFFERENCE', tolerant)


def box(name, size, center):
    """A plain box mesh (a cutter: flatten a base, trim a part). Not tagged as a part."""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    for v in b.verts:
        v.co = Vector((v.co.x * size[0] + center[0], v.co.y * size[1] + center[1], v.co.z * size[2] + center[2]))
    return _obj_from_bm(name, b)


def _inside(pt, poly):
    x, y = pt
    ins = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i - 1], poly[i]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


def inlay(obj, name, slot, outline, depth=1.0, raised=.4, axis='y', side=-1, cut_body=False):
    """A colour patch on a curved surface: lapels, a belly patch, eyes, brows, stripes, a logo.
    outline: closed 2D outline seen along `axis` ('y': points (x, z) seen from the front or back; 'x': (y, z);
    'z': (x, y) seen from above); side -1 takes the surface facing -axis (the front for 'y'), +1 the other.
    The patch follows the surface inside the outline, reaches `depth` mm into the part and stands `raised`
    mm proud of it (at least .3: a patch exactly flush shares the surface and the cut leaves open edges);
    Returns the new part. Keep art at least 1.0 mm wide; the outline's edge follows the mesh's triangles,
    so remesh obj finely first.
    The patch overlaps `obj`. Separate the colours in Layerling (its cuts are exact and robust): group a
    copy of each patch as a hole with the body (blender_layerling.py --subtract does it). cut_body=True cuts
    it here instead; that works on simple forms but often leaves open edges on dense sculpted bodies."""
    ax = 'xyz'.index(axis)
    o2 = [i for i in range(3) if i != ax]
    want = Vector([0, 0, 0])
    want[ax] = side
    b = _bc._tri_bmesh(obj)
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(b)

    def keep(f):
        c = f.calc_center_median()
        if f.normal.dot(want) < .3 or not _inside((c[o2[0]], c[o2[1]]), outline):
            return False
        hit = tree.ray_cast(c + want * .05, want)      # seen from that side, not behind a hand or an arm
        return hit[0] is None
    drop = [f for f in b.faces if not keep(f)]
    bmesh.ops.delete(b, geom=drop, context='FACES')
    if not b.faces:
        b.free()
        raise ValueError(f'inlay {name}: no surface of {obj.name} inside the outline, facing that way')
    piece = _obj_from_bm(name, b)
    m = piece.modifiers.new('thick', 'SOLIDIFY')
    m.thickness = depth + raised
    m.offset = (raised - depth) / (raised + depth)
    m.use_rim, m.use_rim_only, m.use_even_offset, m.use_quality_normals = True, False, False, True
    _bc._apply(piece)
    _bc.remesh(piece, .12)                  # one clean closed patch (the solidified edge can fold)
    if cut_body:
        cut(obj, piece, keep=True)
    return part(piece, name, slot)


# ---------------------------------------------------------------- checks and export
def check(obj):
    """Problems that stop Layerling from using the part: open edges, inside out, empty."""
    return _bc.check_part(obj)


def export(out_dir, blend=None):
    """Write one closed STL per tagged part (in the assembled position, Blender frame) and manifest.json
    for blender_layerling.py. Fix every listed problem before importing."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.stl'):
        old.unlink()
    sc = bpy.context.scene
    pal = list(sc.get('model_palette', []))
    man = dict(title=sc.get('model_title', ''), palette=pal, blend=str(blend) if blend else None,
               live=live(), frame='blender: z up from the bed, front -y, mm', parts=[])
    used = set()
    names = [o.name for o in parts()]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        man['problems'] = [f'two parts are both named {n}: give every part its own name' for n in sorted(dup)]
    for o in sorted(parts(), key=lambda o: o.name):
        slot = int(o.get('model_slot', 0))
        problems = check(o)
        b = _bc._tri_bmesh(o)
        safe = re.sub(r'[^a-z0-9]+', '_', o.name.lower()).strip('_') or 'part'
        if safe in used:                   # 'eye -1' and 'eye 1' must not share a file
            k = 2
            while f'{safe}_{k}' in used:
                k += 1
            safe = f'{safe}_{k}'
        used.add(safe)
        f = out / f'{safe}.stl'
        _bc._write_stl(b, f)
        xs, ys, zs = ([v.co[i] for v in b.verts] or [0] for i in range(3))
        tris = len(b.faces)
        zmin = min(zs)
        bed = sum(f.calc_area() for f in b.faces if f.normal.z < -.99 and max(v.co.z for v in f.verts) < zmin + .05)
        if tris > MAX_TRIANGLES:
            problems.append(f'{tris:,} triangles (max {MAX_TRIANGLES:,}): bm.decimate it')
        man['parts'].append(dict(name=o.name, slot=slot, hex=pal[slot] if slot < len(pal) else None, file=str(f),
                                 bounds=[[min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]],
                                 size=[round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
                                 volume=round(b.calc_volume(signed=True), 1), triangles=tris,
                                 bed_contact_mm2=round(bed), problems=problems))
        b.free()
    if not man['parts']:
        man.setdefault('problems', []).append('no parts tagged (bm.part)')
    (out / 'manifest.json').write_text(json.dumps(man, indent=1))
    if blend:
        Path(blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend), copy=True)
    for p in man['parts']:
        print(f"{p['name']:28s} slot {p['slot'] + 1} {'x'.join(f'{s:g}' for s in p['size'])} mm "
              f"{p['volume']:10.1f} mm3 {p['triangles']:8,d} tris, flat on bed {p['bed_contact_mm2']} mm2 {p['problems'] or 'ok'}")
    for q in man.get('problems', []):
        print('PROBLEM', q)
    show('iso')
    if not live():
        print('NOTE: modelled headless, so the user did not see it: use blender_live.py when Blender can open')
    return man


def snapshot(path, view='iso', size=900, guides=False):
    """Flat-colour render of the tagged parts ('front', 'side', 'back', 'top', 'iso'). Look before exporting."""
    return _bc.snapshot(path, view, size, guides, objs=parts())
