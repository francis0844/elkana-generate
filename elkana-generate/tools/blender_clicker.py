"""Blender side of the clicker pipeline: sculpt the look in Blender, keep the mechanics in clicker_kit.

Runs inside Blender 4.2+ (tested on 5.3): through the Blender MCP's run-Python tool, or headless with
    Blender -b --python-expr "import sys; sys.path.insert(0, '<tools>'); import blender_clicker as bc; ..."

Blender only makes the outer sculpt of the base and the cap, one object per colour piece. clicker_kit
still adds the switch seat, cross socket, travel clearance, liner and eyelet, welds the colours and
runs every check. Never model the switch pocket or the eyelet in Blender.

Frame (1 Blender unit = 1 mm, the scene is set to millimetres):
  base   stands on the bed at z = 0, the front faces -y, the switch centred on x = y = 0.
  cap    is sculpted where it sits when assembled: its open skirt at z = CAP_Z (16.2). export() moves it
         down to the kit's cap frame (skirt at z = 0) by itself.
  The objects in the "Clicker Guides" collection show the fixed limits. They are never exported.

    import sys; sys.path.insert(0, '<tools>'); import importlib, blender_clicker as bc; importlib.reload(bc)
    bc.setup('Lily Frog', palette=['#579051', '#F8F4E9', '#242328'])
    body = bc.blob('body', 'base', 0, [(0, 0, 8, 14, 13, 9), (0, -3, 3, 15, 13, 5)])
    head = bc.blob('head', 'cap', 0, [(0, 0, 22, 13, 12, 8), (-6, -2, 30, 3.4), (6, -2, 30, 3.4)])
    bc.brush(head, (0, -12, 24), 5, -0.8)            # press in a soft cheek line
    bc.snapshot('/tmp/frog_front.png', 'front'); bc.snapshot('/tmp/frog_side.png', 'side')
    m = bc.export('<layerling_dir>/source/blender/lily_frog', blend='<layerling_dir>/source/blender/lily_frog.blend')

Then in the kit build script: k.add_blender('<layerling_dir>/source/blender/lily_frog/manifest.json').
"""
from __future__ import annotations

import json
import math
import re
import struct
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

CAP_Z = 16.2          # cap skirt height above the bed at rest (clicker_kit.CAP_Z)
TRAVEL = 4.0          # press stroke (clicker_kit.TRAVEL)
MAX_TRIANGLES = 200_000   # per base or cap: heavier multicolour parts show in one colour in Layerling
KINDS = ('base', 'cap')
_last_draw = 0.0
COLL = {'base': 'Clicker Base', 'cap': 'Clicker Cap', 'guide': 'Clicker Guides'}


# ---------------------------------------------------------------- scene
def _collection(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def _clear_collection(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)


def _hex(h):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, 1.0)


def _material(slot):
    sc = bpy.context.scene
    pal = list(sc.get('clicker_palette', ['#D0D0D0', '#F0F0F0', '#303030']))
    name = f'Clicker slot {slot + 1}'
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    col = _hex(pal[slot] if slot < len(pal) else '#FF00FF')
    mat.diffuse_color = col
    if mat.use_nodes is False:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF') if mat.node_tree else None
    if bsdf:
        bsdf.inputs['Base Color'].default_value = col
        bsdf.inputs['Roughness'].default_value = .45
    return mat


def setup(title, palette, view='front', reset=True):
    """Millimetre scene, the Base / Cap / Guides collections and the fixed limits as wire guides.
    reset=True removes every object from the scene (the Blender file of this design only)."""
    sc = bpy.context.scene
    if reset:
        for o in list(sc.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    us = sc.unit_settings
    us.system, us.scale_length, us.length_unit = 'METRIC', .001, 'MILLIMETERS'
    sc['clicker_title'], sc['clicker_palette'], sc['clicker_view'] = title, list(palette), view
    sc['clicker_order'] = 0
    for k in COLL.values():
        _collection(k)
    _clear_collection(COLL['guide'])
    for i in range(len(palette)):
        _material(i)
    for area in getattr(bpy.context.screen, 'areas', []) or []:
        if area.type == 'VIEW_3D':
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.clip_start, sp.clip_end = .05, 2000
                    sp.overlay.grid_scale = 1
                    sp.shading.color_type = 'MATERIAL'
    _guides()
    return sc


def _guide_mesh(name, verts, edges=(), faces=()):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], list(edges), list(faces))
    o = bpy.data.objects.new(name, me)
    _collection(COLL['guide']).objects.link(o)
    o.display_type = 'WIRE'
    o.hide_render = True
    o.hide_select = True
    o['clicker_guide'] = True
    return o


def _ring(name, r, z, n=48, sx=1.0, sy=1.0):
    v = [(sx * r * math.cos(2 * math.pi * i / n), sy * r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    return _guide_mesh(name, v, [(i, (i + 1) % n) for i in range(n)])


def _box(name, x0, y0, z0, x1, y1, z1):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    e = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    return _guide_mesh(name, v, e)


def _guides():
    h = 20.7 / 2
    _box('guide: switch housing (the kit fills this in the base)', -h, -h, 0, h, h, 13)
    _ring('guide: cap skirt rest height, min radius 11.3', 11.3, CAP_Z)
    _ring('guide: cap pressed (4 mm stroke): keep 4 mm gap under overhangs', 11.3, CAP_Z - TRAVEL)
    for z, r in ((CAP_Z, 10.8), (CAP_Z + 7.5, 10.9)):
        _ring(f'guide: cap inner cone r {r} at z {z:.1f} (cap must cover it)', r, z)
    _ring('guide: cap ceiling at least here (cap >= 9.5 mm tall)', 6.55, CAP_Z + 9.5)
    _box('guide: base height limit 26 mm', -22.5, -22.5, 26, 22.5, 22.5, 26)
    _box('guide: keychain limit 45 mm (eyelet included)', -22.5, -22.5, 0, 22.5, 22.5, 0)
    _box('guide: target size 38 mm', -19, -19, 0, 19, 19, 0)


def part(obj, kind, slot, order=None):
    """Tag an object as a colour piece of the base or the cap. A later order paints over an earlier one
    where they overlap, as in clicker_kit."""
    if kind not in KINDS:
        raise ValueError("kind is 'base' or 'cap'")
    sc = bpy.context.scene
    if order is None:
        order = int(sc.get('clicker_order', 0))
        sc['clicker_order'] = order + 1
    obj['clicker_part'], obj['clicker_slot'], obj['clicker_order'] = kind, int(slot), int(order)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    _collection(COLL[kind]).objects.link(obj)
    if obj.type in ('MESH', 'CURVE', 'META', 'SURFACE', 'FONT'):
        obj.data.materials.clear()
        obj.data.materials.append(_material(int(slot)))
    show(frame=False)                      # the user sees each piece arrive
    return obj


def live():
    """True when this runs in the user's open Blender (through blender_live.py or the MCP), so they watch."""
    return not bpy.app.background


def show(view=None, frame=True):
    """Live Blender only: solid colour shading, optionally frame the clicker (view 'front', 'side',
    'top' or 'iso'), and redraw now so the user watches the sculpt grow mid-script. Headless: nothing."""
    if not live():
        return
    wm = bpy.context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space = area.spaces.active
            space.shading.type, space.shading.color_type = 'SOLID', 'MATERIAL'
            region = next((r for r in area.regions if r.type == 'WINDOW'), None)
            if region is None or not frame:
                continue
            try:
                with bpy.context.temp_override(window=win, area=area, region=region):
                    if view in ('front', 'side', 'top'):
                        bpy.ops.view3d.view_axis(type={'front': 'FRONT', 'side': 'RIGHT', 'top': 'TOP'}[view])
                    elif view == 'iso':
                        r3d = space.region_3d
                        r3d.view_rotation = (-Vector(_VIEWS['iso'])).to_track_quat('-Z', 'Y')
                        r3d.view_perspective = 'PERSP'
                    bpy.ops.view3d.view_all(center=False)
            except Exception as e:             # a viewport that can't be framed never stops the sculpt
                print('show:', e)
    global _last_draw
    now = time.time()
    if frame or now - _last_draw > .4:      # a few redraws a second is enough to watch; each one logs a line
        _last_draw = now
        try:
            bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
        except Exception:
            pass


# ---------------------------------------------------------------- sculpting helpers
def blob(name, kind, slot, balls, resolution=.3, threshold=.6, smooth=0, order=None):
    """Soft organic form from blended ellipsoids (metaballs), converted to a watertight mesh.
    balls: (x, y, z, r) spheres or (x, y, z, rx, ry, rz) ellipsoids, radii in mm. Add a negative ball
    with a trailing 'cut' to carve: (x, y, z, rx, ry, rz, 'cut'). Neighbouring balls melt together, so
    keep separate features apart or make them separate parts. The result is close to the given radii."""
    mb = bpy.data.metaballs.new(name + ' meta')
    mb.resolution = mb.render_resolution = resolution
    mb.threshold = threshold
    for b in balls:
        cut = len(b) and b[-1] == 'cut'
        b = [v for v in b if v != 'cut']
        x, y, z = b[:3]
        rx, ry, rz = (b[3], b[3], b[3]) if len(b) == 4 else b[3:6]
        r = min(rx, ry, rz)
        el = mb.elements.new()
        el.type = 'ELLIPSOID' if (rx, ry, rz) != (r, r, r) else 'BALL'
        el.co = (x, y, z)
        el.radius = r * _META_GAIN
        el.size_x, el.size_y, el.size_z = rx / r, ry / r, rz / r
        el.stiffness = 2.0
        el.use_negative = bool(cut)
    tmp = bpy.data.objects.new(name + ' meta', mb)
    bpy.context.scene.collection.objects.link(tmp)
    obj = to_mesh(tmp, name, remove=True)
    if smooth:
        relax(obj, smooth)
    return part(obj, kind, slot, order)


# Metaball radius gain so a single ball with threshold .6 and stiffness 2 comes out at the given radius.
_META_GAIN = 1.741   # measured on Blender 5.3: radius r alone gives r * 1.149 / 2 across without it


def to_mesh(obj, name=None, remove=False):
    """Apply modifiers (or convert a metaball, curve or text) into a new plain mesh object."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    me.transform(obj.matrix_world)
    new = bpy.data.objects.new(name or obj.name, me)
    (obj.users_collection[0] if obj.users_collection else bpy.context.scene.collection).objects.link(new)
    for k in ('clicker_part', 'clicker_slot', 'clicker_order'):
        if k in obj:
            new[k] = obj[k]
    if remove:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if isinstance(data, bpy.types.MetaBall) and data.users == 0:
            bpy.data.metaballs.remove(data)
        elif isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
        new.name = name or new.name
    return new


def remesh(obj, voxel=.25, smooth=0, tries=6):
    """Voxel remesh in place: fuses overlapping pieces into one watertight surface, then relaxes it.
    Where two surfaces graze within a voxel the remesher can leave a pinch (non-manifold edge), so the
    result is checked and, if needed, remeshed again at slightly smaller voxel sizes (the grid then
    falls differently). Large fuses of many thin sheets still pinch: make those separate parts of the
    same slot instead, and clicker_kit unites them exactly."""
    orig = obj.data.copy()
    for k in range(tries):
        if k:
            old = obj.data
            obj.data = orig.copy()
            if old.users == 0:
                bpy.data.meshes.remove(old)
        mod = obj.modifiers.new('remesh', 'REMESH')
        mod.mode, mod.voxel_size, mod.use_smooth_shade = 'VOXEL', voxel * (1 - .06 * k), True
        _apply(obj)
        if smooth:
            relax(obj, smooth)
        if not _pinches(obj):
            break
    else:
        print(f'remesh: {obj.name} still has pinched edges after {tries} tries')
    bpy.data.meshes.remove(orig)
    return obj


def decimate(obj, ratio=.2, tries=4):
    """Cut the triangle count in place (collapse), keeping the shape. Voxel remeshing makes far more
    triangles than a print needs, and Layerling draws a multicolour part in one colour when it is too
    heavy, so finish every remeshed piece with this. If the result pinches, it retries with more
    triangles."""
    orig = obj.data.copy()
    for k in range(tries):
        if k:
            old = obj.data
            obj.data = orig.copy()
            if old.users == 0:
                bpy.data.meshes.remove(old)
        mod = obj.modifiers.new('decimate', 'DECIMATE')
        mod.decimate_type, mod.ratio, mod.use_collapse_triangulate = 'COLLAPSE', min(1.0, ratio * 1.6 ** k), True
        _apply(obj)
        if not _pinches(obj):
            break
    else:
        old = obj.data
        obj.data = orig.copy()
        if old.users == 0:
            bpy.data.meshes.remove(old)
        print(f'decimate: {obj.name} kept at full resolution (it pinched when reduced)')
    bpy.data.meshes.remove(orig)
    return obj


def _pinches(obj):
    bm = _tri_bmesh(obj)
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return bad


def relax(obj, iterations=6, factor=.5):
    """Laplacian-style smoothing that keeps the volume (corrective smooth), applied in place."""
    mod = obj.modifiers.new('relax', 'CORRECTIVE_SMOOTH')
    mod.iterations, mod.factor, mod.use_only_smooth, mod.rest_source = iterations, factor, True, 'ORCO'
    mod.smooth_type = 'SIMPLE'
    _apply(obj)
    return obj


def _apply(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    old = obj.data
    obj.modifiers.clear()
    obj.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    if obj.get('clicker_slot') is not None:
        obj.data.materials.clear()
        obj.data.materials.append(_material(int(obj['clicker_slot'])))


def brush(obj, center, radius, strength, mode='inflate', direction=None, facing=None):
    """A sculpt brush stroke as code, on a dense mesh (blob or remesh first).
    mode 'inflate': push along the normals (strength > 0 swells, < 0 dents);
         'grab':    move along `direction` (x, y, z), e.g. pull a snout forward;
         'flatten': pull towards the plane through `center` with normal `direction`;
         'smooth':  relax the surface inside the radius.
    Smooth falloff: full strength at the centre, nothing at `radius` (mm).
    facing (x, y, z): move only the surface turned that way (e.g. (0, 0, 1) presses a top without
    pushing the underside up off the bed when the part is thinner than the radius)."""
    c = Vector(center)
    me = obj.data
    inv = obj.matrix_world.inverted()
    cl = inv @ c
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    d = Vector(direction).normalized() if direction else None
    fc = Vector(facing).normalized() if facing else None
    rounds = max(1, int(abs(strength))) if mode == 'smooth' else 1
    for _ in range(rounds):
        moves = []
        for v in bm.verts:
            dist = (v.co - cl).length
            if dist >= radius or (fc is not None and v.normal.dot(fc) < .2):
                continue
            t = dist / radius
            w = (1 - t * t) ** 2
            if mode == 'inflate':
                moves.append((v, v.normal * strength * w))
            elif mode == 'grab':
                moves.append((v, d * strength * w))
            elif mode == 'flatten':
                h = (v.co - cl).dot(d)
                moves.append((v, -d * h * min(1.0, abs(strength)) * w))
            elif mode == 'smooth':
                nb = [e.other_vert(v).co for e in v.link_edges]
                if nb:
                    avg = sum(nb, Vector()) / len(nb)
                    moves.append((v, (avg - v.co) * .5 * w))
            else:
                raise ValueError(mode)
        for v, m in moves:
            v.co += m
    bm.to_mesh(me)
    bm.free()
    me.update()
    return obj


def mirror_x(obj):
    """Make a part symmetric about x = 0 (keeps the -x half, mirrors it, fuses the seam)."""
    mod = obj.modifiers.new('mirror', 'MIRROR')
    mod.use_axis = (True, False, False)
    mod.use_bisect_axis = (True, False, False)
    mod.use_clip = True
    mod.use_mirror_merge = True
    _apply(obj)
    return obj


# ---------------------------------------------------------------- checks and export
def _tri_bmesh(obj, dz=0.0):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bm.transform(Matrix.Translation((0, 0, -dz)) @ obj.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def check_part(obj):
    """Problems that stop the kit from using this piece: holes, non-manifold edges, inside-out, empty."""
    bm = _tri_bmesh(obj)
    out = []
    if not bm.faces:
        out.append('no surface')
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    if bad:
        out.append(f'{bad} open or non-manifold edges (run bc.remesh on it)')
    vol = bm.calc_volume(signed=True)
    if vol <= 0.01:
        out.append(f'volume {vol:.2f} mm3: empty or inside out')
    bm.free()
    return out


def _write_stl(bm, path):
    with open(path, 'wb') as f:
        f.write(b'blender_clicker'.ljust(80, b' '))
        f.write(struct.pack('<I', len(bm.faces)))
        for face in bm.faces:
            n = face.normal
            f.write(struct.pack('<3f', n.x, n.y, n.z))
            for v in face.verts:
                f.write(struct.pack('<3f', v.co.x, v.co.y, v.co.z))
            f.write(b'\0\0')


def parts():
    sc = bpy.context.scene
    ps = [o for o in sc.objects if o.get('clicker_part') in KINDS and not o.hide_get()]
    return sorted(ps, key=lambda o: (o['clicker_part'], int(o.get('clicker_order', 0))))


def export(out_dir, blend=None):
    """Write one watertight STL per tagged piece (cap moved down to its own frame) and manifest.json for
    clicker_kit's Clicker.add_blender(). Returns the manifest; fix every listed problem before building."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.stl'):
        old.unlink()
    sc = bpy.context.scene
    man = dict(title=sc.get('clicker_title', ''), palette=list(sc.get('clicker_palette', [])),
               view=sc.get('clicker_view', 'front'), cap_z=CAP_Z, blend=str(blend) if blend else None,
               live=live(), parts=[])
    for o in parts():
        kind, slot, order = o['clicker_part'], int(o['clicker_slot']), int(o.get('clicker_order', 0))
        problems = check_part(o)
        bm = _tri_bmesh(o, CAP_Z if kind == 'cap' else 0.0)
        safe = re.sub(r'[^a-z0-9]+', '_', o.name.lower()).strip('_') or 'part'
        f = out / f'{kind}_{order:03d}_s{slot}_{safe}.stl'
        _write_stl(bm, f)
        zs = [v.co.z for v in bm.verts] or [0]
        xs = [v.co.x for v in bm.verts] or [0]
        ys = [v.co.y for v in bm.verts] or [0]
        man['parts'].append(dict(kind=kind, slot=slot, order=order, name=o.name, file=str(f),
                                 bounds=[[min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]],
                                 volume=round(bm.calc_volume(signed=True), 2), triangles=len(bm.faces),
                                 problems=problems))
        bm.free()
    for kind in KINDS:
        if not any(p['kind'] == kind for p in man['parts']):
            man.setdefault('problems', []).append(f'no {kind} parts tagged')
        tris = sum(p['triangles'] for p in man['parts'] if p['kind'] == kind)
        if tris > MAX_TRIANGLES:
            man.setdefault('problems', []).append(
                f'{kind} has {tris:,} triangles (max {MAX_TRIANGLES:,}): bc.decimate its remeshed pieces')
    (out / 'manifest.json').write_text(json.dumps(man, indent=1))
    if blend:
        Path(blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend), copy=True)
    for p in man['parts']:
        print(f"{p['kind']:4s} slot {p['slot'] + 1} {p['name']:24s} {p['volume']:9.1f} mm3 {p['triangles']:8,d} tris {p['problems'] or 'ok'}")
    for q in man.get('problems', []):
        print('PROBLEM', q)
    show('iso')                            # leave the finished clicker framed for the user
    if not live():
        print('NOTE: sculpted headless, so the user did not see it: use blender_live.py when Blender can open')
    return man


# ---------------------------------------------------------------- quick look
_VIEWS = {'front': (0, -1, 0), 'side': (1, 0, 0), 'back': (0, 1, 0), 'top': (0, 0, 1), 'iso': (.62, -.78, .55)}


def snapshot(path, view='front', size=900, guides=False, objs=None):
    """Orthographic flat-colour render of the tagged parts, assembled. Works headless and through MCP:
    look at it (front and side) before exporting."""
    sc = bpy.context.scene
    ps = parts() if objs is None else list(objs)
    if not ps:
        raise ValueError('no parts tagged yet')
    pts = [o.matrix_world @ Vector(c) for o in ps for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    mid, span = (lo + hi) / 2, max((hi - lo).length, 10)
    d = Vector(_VIEWS[view]).normalized()
    cam_data = bpy.data.cameras.new('clicker snapshot')
    cam_data.type, cam_data.ortho_scale, cam_data.clip_end = 'ORTHO', span * 1.08, span * 10
    cam = bpy.data.objects.new('clicker snapshot', cam_data)
    sc.collection.objects.link(cam)
    cam.location = mid + d * span * 3
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    hidden = []
    for o in sc.objects:
        if (o.get('clicker_guide') or o.get('model_guide')) and not guides and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
        elif (o.get('clicker_guide') or o.get('model_guide')) and guides:
            o.hide_render = False
    keep = dict(engine=sc.render.engine, camera=sc.camera, x=sc.render.resolution_x, y=sc.render.resolution_y,
                pct=sc.render.resolution_percentage, path=sc.render.filepath, film=sc.render.film_transparent)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_object_outline = 'STUDIO', 'MATERIAL', True, True
    sc.camera = cam
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.filepath = str(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        sc.render.engine, sc.camera = keep['engine'], keep['camera']
        sc.render.resolution_x, sc.render.resolution_y = keep['x'], keep['y']
        sc.render.resolution_percentage, sc.render.filepath = keep['pct'], keep['path']
        sc.render.film_transparent = keep['film']
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(cam_data)
        if guides:
            for o in sc.objects:
                if o.get('clicker_guide') or o.get('model_guide'):
                    o.hide_render = True
    return str(path)
