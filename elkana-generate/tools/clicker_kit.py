"""Clicker kit: the shared mechanics, sculpting helpers and checks for 3D keychain clickers.

Every clicker made with this kit has the same MX-style switch seat, keycap socket, travel clearance and
keyring eyelet. Only the sculpted body (base) and the moving sculpt (cap) change per design.

Coordinates (millimetres):
  base  - modeled standing on the bed: z = 0 is the print-bed face, the front faces -y.
  cap   - modeled in its own frame: z = 0 is the open skirt, the top points +z.
          Assembled, the cap skirt sits CAP_Z = 16.2 above the bed; pressed it travels TRAVEL = 4 mm.
  Colours are palette slots 0, 1, 2 (at most three per clicker and per plate).

Typical use (one design script per collection, see recipes/clicker.md):

    from clicker_kit import *
    k = Clicker('Frog', category='Pond Pals', palette=['#579051', '#F8F4E9', '#242328'])
    k.base.append((0, vessel([(0, 11), (1.5, 13.4), (13, 14.1), (16, 13.4)])))
    k.cap.append((0, orb(0, 0, 7.4, 13, 11.8, 10)))
    k.inlay(k.cap, 2, face(0, 9))            # flush face art on the cap front
    record = k.build(stl_dir, parts_dir)     # welds colours, cuts the mechanics, checks, exports
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

C, M = md.CrossSection, md.Manifold

# ---------------------------------------------------------------- proven mechanics (do not change)
# Measured from the user's Primot reference 3MF and printed in PETG across 90 Pocket clickers.
SEAT = 13.93                 # plate seat (clip opening), square, sharp corners
SEAT_Z0, SEAT_Z1 = 8.28, 10.00
POCKET = (15.61, 15.55)      # lower pocket for the switch housing and pins, corner radius 1.9
POCKET_Z0, POCKET_Z1 = 1.88, 7.80   # 45-degree chamfer from 7.80 to 8.28 guides the clips
RECESS = 20.30               # keycap guide recess, corner radius 1.3, from z 10.0
CAP_Z = 16.2                 # cap skirt height above the bed at rest
TRAVEL = 4.0                 # modeled press stroke
RUN_CLEARANCE = 0.78         # running clearance around the moving sculpt through its stroke
CAP_CAVITY = 15.72           # cap skirt cavity (r 1.5), tapering to 13.10 at z 7.2
STEM_D, STEM_FLARE = 5.51, 7.73   # stem post, flaring into the ceiling
CROSS, CROSS_ARM, CROSS_DEPTH = 4.038, 1.194, 7.30   # plus-shaped stem socket (tight on the switch)
HOLE_D = 4.5                 # keyring hole through the fixed base
EYELET = (4.7, 4.4, 5.6)     # eyelet half-width, half-depth and height
LIMITS = dict(longest_min=30.0, longest_max=45.0, target=(38.0, 45.0))

# ---------------------------------------------------------------- 2D helpers (CrossSection, x/y)
def ell(x, y, a, b):
    return C.circle(1, 56).scale([a, b]).translate([x, y])


def rect(x, y, w, h, r=0.5):
    return C.square([w - 2 * r, h - 2 * r], True).offset(r, circular_segments=20).translate([x, y])


def poly(points, r=0.8):
    p = np.array(points, dtype=float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) < 0:
        p = p[::-1]
    return C([p]).offset(-r).offset(r, circular_segments=24)


def line(pts, r):
    return C.compose([C.batch_hull([ell(*a, r, r), ell(*b, r, r)]) for a, b in zip(pts, pts[1:])])


def eye(x, y, r=1.0):
    return ell(x, y, r, r * 1.23)


def smile(x, y, w=2.0, r=0.5):
    return line([(x - w, y + .6), (x - w * .5, y - .25), (x, y - .5), (x + w * .5, y - .25), (x + w, y + .6)], r)


def face(x=0.0, y=0.0, w=4.0):
    """Two eyes and a smile, centred on (x, y) in the front (x, z) plane, for inlay()."""
    return eye(x - w, y) + eye(x + w, y) + smile(x, y - 1.8)


def dots(x, y, a=1.25, b=1.5):
    return ell(x, y, a, b) + ell(-x, y, a, b)


def heart(scale=1.0):
    t = np.linspace(0, 2 * np.pi, 100, endpoint=False)
    pts = zip(.66 * 16 * np.sin(t) ** 3 * scale, .69 * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) * scale + 2)
    return poly(list(pts), .4)


def scallop(n, r, d):
    t = np.arange(160) * 2 * np.pi / 160
    a = r + d * np.cos(n * t)
    return poly(list(zip(a * np.cos(t), a * np.sin(t))), .3)


# ---------------------------------------------------------------- 3D helpers (Manifold)
def slab_z(z0, z1):
    return M.cube([400, 400, z1 - z0]).translate([-200, -200, z0])


def ex(s, z, h):
    return s.extrude(h).translate([0, 0, z])


def loft(s, levels):
    """Loft one outline through [(z, scale), ...] levels."""
    loops = s.simplify(.004).to_polygons()
    xy = np.concatenate(loops)
    n = len(xy)
    tri = md.triangulate(loops)
    faces = list(tri[:, ::-1])
    verts = []
    for layer, (z, a) in enumerate(levels):
        verts.extend(np.column_stack((xy * a, np.full(n, z))))
        if layer:
            start = 0
            for loop in loops:
                for k in range(len(loop)):
                    i, j, b = start + k, start + (k + 1) % len(loop), (layer - 1) * n
                    faces.extend([(b + i, b + j, b + n + j), (b + i, b + n + j, b + n + i)])
                start += len(loop)
    faces.extend(tri + (len(levels) - 1) * n)
    return M(md.Mesh64(np.array(verts, dtype=float), np.array(faces, dtype=np.uint64)))


def orb(x, y, z, a, b, c, n=28):
    return M.sphere(1, n).scale([a, b, c]).translate([x, y, z])


def cone(x, y, z, rad, top, h, n=36):
    return M.cylinder(h, rad, top, n).translate([x, y, z])


def union(items):
    items = [m for m in items if not m.is_empty()]
    return M.batch_boolean(items, md.OpType.Add) if items else M()


def unite(*items):
    return union(list(items))


def rot(shape, a):
    return shape.rotate([0, 0, a])


def both(fn):
    """Mirror a feature: fn(-1) + fn(1) (3D solids or 2D outlines)."""
    return fn(-1) + fn(1)


def radial(count, fn):
    return union([rot(fn(k), k * 360 / count) for k in range(count)])


def seed(x, y, z, a, b, c, tilt=0, angle=0):
    return rot(orb(0, 0, 0, a, b, c).rotate([tilt, 0, 0]), angle).translate([x, y, z])


def vessel(profile, n=48, ribs=0, amp=0.0, aspect=1.0):
    """Round body of revolution: profile is [(z, radius), ...]; ribs/amp add fluting; aspect squashes y."""
    t = np.arange(n) * 2 * np.pi / n
    r = 1 + amp * np.cos(ribs * t)
    outline = C([np.stack([r * np.cos(t), aspect * r * np.sin(t)], axis=1)])
    return loft(outline, profile)


def front_slab(shape, y, depth):
    """Extrude a front-view (x, z) outline along +y starting at y - depth."""
    return shape.extrude(depth).rotate([90, 0, 0]).translate([0, y, 0])


def hoop(x, y, z, a, b, width, depth):
    """A front-facing ring (handle, ear rim, porthole)."""
    return front_slab(ell(x, z, a, b) - ell(x, z, a - width, b - width), y + depth / 2, depth)


def block(x, y, z, w, d, h, r=2):
    return ex(rect(x, y, w, d, r), z, h)


def box_body(w, d, h, r=3):
    """Rounded box base with soft top and bottom edges (toasters, phones, boxes)."""
    return loft(rect(0, 0, w, d, r), [(0, .94), (1, 1), (h - 2, 1), (h, .96)])


def box_cap(w, d, h, r=3):
    return loft(rect(0, 0, w, d, r), [(0, .93), (1, 1), (h - 2, 1), (h, .88)])


# ---------------------------------------------------------------- colour handling
def weld(items, cut):
    """Union coloured parts into one solid; later features take their own colour where they overlap.
    Returns (solid, {slot: region})."""
    compact = []
    for col, m in items:
        if compact and compact[-1][0] == col:
            compact[-1] = (col, compact[-1][1] + m)
        else:
            compact.append((col, m))
    total = union([m for _, m in compact]) - cut
    regions = {}
    for col, m in compact:
        for k in regions:
            if k != col:
                regions[k] = regions[k] - m
        regions[col] = regions.get(col, M()) + m
    return total, {k: v - cut for k, v in regions.items()}


def clean(m, min_vol=.01):
    """Drop zero-volume slivers left by booleans and simplification."""
    pieces = m.decompose()
    keep = [p for p in pieces if p.volume() > min_vol]
    return m if len(keep) == len(pieces) else union(keep)


def write(m, path, tol=.002):
    me = clean(clean(m).simplify(tol)).to_mesh()
    tm = trimesh.Trimesh(me.vert_properties[:, :3], me.tri_verts)
    tm.export(path)
    return tm


def to_manifold(t):
    return M(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def mesh(path, x=0.0, y=0.0, z=0.0):
    """A watertight mesh file (STL, OBJ, PLY), e.g. a piece sculpted in Blender, as a solid in mm."""
    t = trimesh.load(str(path), force='mesh', process=True)
    t.merge_vertices()
    trimesh.repair.fix_normals(t)
    m = to_manifold(t)
    if m.status() != md.Error.NoError or m.is_empty():
        raise ValueError(f'{Path(path).name}: not a closed solid ({m.status()}); remesh it in Blender')
    return m.translate([x, y, z]) if (x or y or z) else m


# ---------------------------------------------------------------- the clicker
class Clicker:
    """One keychain clicker: a fixed sculpted base with the switch seat and eyelet, and a moving sculpt."""

    def __init__(self, title, category, palette, slug=None):
        if not 1 <= len(palette) <= 3:
            raise ValueError('a clicker uses one to three colours')
        self.title, self.category, self.palette = title, category, [p.upper() for p in palette]
        self.slug = slug or title.lower().replace(' ', '_').replace('-', '_')
        self.base, self.cap = [], []          # [(slot, Manifold), ...] in painting order
        self._art = {}                        # id(part) -> art, so inlays survive the housing rebuild
        self.art_problems = []                # inlays that landed on something in front of the body
        self.kit_only = None                  # reason this design is not sculpted in Blender (crisp geometry)
        self.eyelet_side = 1                  # +1 right, -1 left, 'back' (+y) or 'front' (-y)
        self.eyelet_y = 1.7                   # eyelet position along the edge for left/right
        self.eyelet_x = 0.0                   # ... and for back/front
        self.view = 'front'                   # 'front': stands up, seen from -y; 'top': lies on its back,
                                              # face and button point up (+z), seen from above

    def add_blender(self, manifest):
        """Add the pieces sculpted in Blender (blender_clicker.export) to the base and the cap, in their
        painting order. Call it before inlay(), so the flush art lands on the Blender surface."""
        man = json.loads(Path(manifest).read_text())
        bad = man.get('problems', []) + [f"{p['name']}: {q}" for p in man['parts'] for q in p['problems']]
        if bad:
            raise ValueError(f'{self.title}: fix the Blender parts first: {bad}')
        for p in sorted(man['parts'], key=lambda p: (p['kind'], p['order'])):
            if not 0 <= p['slot'] < len(self.palette):
                raise ValueError(f"{p['name']}: colour slot {p['slot'] + 1} is not in the palette")
            (self.base if p['kind'] == 'base' else self.cap).append((p['slot'], mesh(p['file'])))
        if man.get('view'):
            self.view = man['view']
        self.blender = man.get('blend')
        self.blender_live = bool(man.get('live'))
        return self

    # Flush artwork: project a front-view outline onto the surface so it prints as a shallow
    # inlay in its own colour, never a raised sticker or a detail that wraps down the sides.
    def inlay(self, parts, slot, art, depth=1.65, proud=.143, view='front', onto=None):
        """proud: how far the art stands out of the curved surface (0.143 mm reads crisply; 0 = flush).
        onto: the one body to press the art onto (e.g. a Blender head). Without it the art follows the
        frontmost surface, so a petal or frill in front of the face would tear the art's edge.
        view 'front': art is drawn in the front (x, z) plane and projected onto the -y face.
        view 'top': art is drawn in the (x, y) plan and projected down onto the upward face."""
        g = union([m for _, m in parts])
        surf = onto if onto is not None else g
        skin = art.extrude(depth).refine_to_length(1.6).to_mesh64()
        pts = np.array(skin.vert_properties[:, :3])
        verts, thin = [], {}
        back = 1.435                          # the art reaches this deep behind the surface it lands on

        def solid(hits, axis):
            # The first thing the ray meets is thinner than the art's depth and the body sits behind it, past
            # a gap: the art landed on a petal, frill or ear in front of the body and its edge tears there.
            # A ray grazing the rim of a rounded shape (a cheek, a fry, a cherry) is thin too, but hits it
            # side-on and nothing visible tears, so only a piece facing the art (within ~55 degrees) counts.
            if len(hits) < 3 or abs(hits[0].normal[axis]) < .57:
                return 99
            p = [h.position[axis] for h in hits[:3]]
            return abs(p[1] - p[0]) if abs(p[2] - p[0]) < 12 else 99
        for u, v, d in pts:
            if view == 'top':
                hits = surf.ray_cast([u, v, 90], [u, v, -40])
                top = hits[0].position[2] if hits else 8
                thin[(round(u, 3), round(v, 3))] = solid(hits, 2) < back if hits else False
                verts.append([u, v, top - 1.435 + d * 4.3])
            else:
                hits = surf.ray_cast([u, -40, v], [u, 40, v])
                front = hits[0].position[1] if hits else -8
                thin[(round(u, 3), round(v, 3))] = solid(hits, 1) < back if hits else False
                verts.append([u, front + 1.435 - d * 4.3, v])
        stray = sum(thin.values())
        self.art_stray = [k for k, t in thin.items() if t]       # where, in the art's own (u, v) plane
        if stray:
            self.art_problems.append(
                f'inlay (slot {slot + 1}): {stray} art points land on a thin piece (petal, frill, ear) in front '
                f'of the body, so the art tears there: pass onto=<the body> (e.g. the Blender head) or move the '
                f'art clear of it')
        relief = M(md.Mesh64(np.array(verts), np.array(skin.tri_verts, dtype=np.uint64)))
        shift = [0, 0, proud] if view == 'top' else [0, -proud, 0]
        parts.append((slot, relief ^ (g.translate(shift) if proud else g)))
        self._art[id(parts[-1][1])] = (slot, art, view)
        return parts[-1][1]

    def _mechanics(self):
        b, c = list(self.base), list(self.cap)
        if not b or not c:
            raise ValueError(f'{self.title}: needs base and cap sculpts')
        # Close the hidden switch housing even under decorative shapes with narrow feet.
        b.insert(0, (b[0][0], loft(rect(0, 0, 20.7, 20.7, 2), [(0, .94), (1, 1), (13, 1)])))
        c.insert(0, (c[0][0], cone(0, 0, 0, 10.8, 10.9, 7.5)))
        capraw = union([m for _, m in c])
        floorcut = M.cube([200, 200, 60]).translate([-100, -100, -60])
        cavity = loft(rect(0, 0, CAP_CAVITY, CAP_CAVITY, 1.5), [(-.1, 1), (7.2, 13.1 / CAP_CAVITY)])
        post = loft(ell(0, 0, STEM_D / 2, STEM_D / 2), [(0, 1), (5.42, 1), (7.26, STEM_FLARE / STEM_D)])
        cross = ex(rect(0, 0, CROSS, CROSS_ARM, .001) + rect(0, 0, CROSS_ARM, CROSS, .001), -.1, CROSS_DEPTH)
        c.append((c[0][0], post))
        cap, cap_regions = weld(c, cross + floorcut + (cavity - post))
        # Running clearance swept through the stroke, cut through every fixed detail.
        low = CAP_Z - TRAVEL
        maxh = max(17.41, max(m.bounding_box()[5] for _, m in b))
        sections = [capraw.slice(h) for h in np.arange(.003, max(.5, maxh - low + .21), .2)]
        outline = C.compose(sections).simplify(.028).offset(RUN_CLEARANCE, circular_segments=20)
        swept = ex(outline, low, max(8, maxh))
        cut = (loft(rect(0, 0, *POCKET, 1.9), [(POCKET_Z0, 1), (POCKET_Z1, 1), (SEAT_Z0 + .001, .938)])
               + ex(rect(0, 0, SEAT, SEAT, .001), SEAT_Z0, SEAT_Z1 - SEAT_Z0 + .001)
               + ex(rect(0, 0, RECESS, RECESS, 1.3), SEAT_Z1, 2.21) + swept)
        # Continuous liner wall around the guide and socket corners so no rim breaks open.
        housing = rect(0, 0, RECESS, RECESS, 1.3)
        rim = (outline + housing).hull().offset(1.68, circular_segments=40)
        liner = loft(rim, [(5.1, .67), (9.4, .82), (12.18, 1), (16.8, 1), (17.35, .988)]) + ex(housing.offset(1.36), 7.3, 5.1)
        # The liner takes the colour of the body around the top edge, so it never shows as a stray ring.
        edge = liner ^ slab_z(13.5, 17.4)
        touch = {}
        for col, mesh in b[1:]:
            touch[col] = touch.get(col, 0) + (mesh ^ edge).volume()
        rebuilt = [(max(touch, key=touch.get) if touch and max(touch.values()) > 0 else b[0][0], liner)]
        for col, mesh in b:
            if id(mesh) in self._art:
                slot, art, view = self._art[id(mesh)]
                self.inlay(rebuilt, slot, art, view=view)
            else:
                rebuilt.append((col, mesh))
        b = rebuilt
        # Keyring eyelet on the fixed base, clear of the sculpt.
        s = self.eyelet_side
        a, d, h = EYELET
        if s in ('back', 'front'):
            # On the back (+y) or front (-y) edge, at x = eyelet_x, just past the outline there.
            sy = 1 if s == 'back' else -1
            rx = self.eyelet_x
            strip = union([m for _, m in b]).project() ^ C.square([6.0, 400.0], True).translate([rx, 0])
            y0, y1 = strip.bounds()[1], strip.bounds()[3]   # outline extent near x = eyelet_x
            hy = sy * ((y1 if sy > 0 else -y0) + 2.5)
            eye_shape = ell(rx, hy, d, a) + C.batch_hull([ell(rx, hy - sy * 5.5, 4, 3.4), ell(rx, hy, 4, 3.4)])
        else:
            xs = [m.bounding_box()[3] if s > 0 else -m.bounding_box()[0] for _, m in b]
            rx = s * max(19.4, max(xs) + .9)
            hy = self.eyelet_y
            eye_shape = ell(rx, hy, a, d) + C.batch_hull([ell(rx - s * 5.5, hy, 3.4, 4), ell(rx, hy, 3.4, 4)])
        # The eyelet takes the colour of the body it grows out of, so it adds no colour changes.
        eye_solid = ex(eye_shape, 0, h)
        touch = {}
        for col, mesh in b:
            touch[col] = touch.get(col, 0) + (mesh ^ eye_solid).volume()
        b.append((max(touch, key=touch.get) if max(touch.values()) > 0 else b[0][0], eye_solid))
        hole = ex(ell(rx, hy, HOLE_D / 2, HOLE_D / 2), -1, 60)
        base, base_regions = weld(b, cut + hole + floorcut)
        return base, base_regions, cap, cap_regions, (rx, hy)

    def sculpt_route(self):
        if getattr(self, 'blender_live', None) is not None:
            return 'blender live' if self.blender_live else 'blender headless'
        why = self.kit_only or getattr(type(self), 'legacy', None)
        return f'kit: {why}' if why else 'kit'

    def _sculpt_problems(self):
        """With Blender set up, every design is sculpted in it (recipes/clicker.md section 3). Kit-only is
        allowed only with a stated reason: k.kit_only = 'all crisp geometry: soda crate'."""
        if getattr(self, 'blender_live', None) is not None or self.kit_only or getattr(type(self), 'legacy', None):
            return []
        try:
            import sys
            sys.path.insert(0, str(Path(__file__).parent))
            import elkana_config as c
            if not (c.CFG.get('paths') or {}).get('blender'):
                return []
        except Exception:
            return []
        return ['not sculpted in Blender: sculpt it live (blender_live.py, recipe section 3) and add_blender '
                "its manifest, or for all-crisp geometry set k.kit_only = '<reason>'"]

    def build(self, stl_dir, parts_dir, min_region=.01):
        """Weld, cut the mechanics, check and export. Returns the design record for the other tools."""
        stl_dir, parts_dir = Path(stl_dir).resolve(), Path(parts_dir).resolve()
        stl_dir.mkdir(parents=True, exist_ok=True)
        parts_dir.mkdir(parents=True, exist_ok=True)
        base, bregions, cap, cregions, eyelet = self._mechanics()
        problems = check(base, cap) + self.art_problems + self._sculpt_problems()
        record = dict(title=self.title, slug=self.slug, category=self.category, palette=self.palette,
                      eyelet=list(eyelet), view=self.view, parts=[], problems=problems)
        if getattr(self, 'blender', None):
            record['blender'] = self.blender
        record['sculpt'] = self.sculpt_route()
        for typ, solid, regions in [('base', base, bregions), ('cap', cap, cregions)]:
            name = f'{self.slug}_{typ}'
            tm = write(solid, stl_dir / f'{name}.stl')
            vols = []
            for slot, vol in sorted(regions.items()):
                if vol.volume() < min_region:
                    continue
                path = parts_dir / f'{name}_{slot}.stl'
                write(vol, path)
                vols.append(dict(file=str(path), slot=slot + 1, hex=self.palette[slot]))
            record['parts'].append(dict(type=typ, name=name, stl=str(stl_dir / f'{name}.stl'),
                                        volumes=vols, bounds=tm.bounds.tolist()))
        lo = np.minimum(*[np.array(p['bounds'][0]) + [0, 0, CAP_Z if p['type'] == 'cap' else 0] for p in record['parts']])
        hi = np.maximum(*[np.array(p['bounds'][1]) + [0, 0, CAP_Z if p['type'] == 'cap' else 0] for p in record['parts']])
        size = (hi - lo).round(2).tolist()
        record['assembled_mm'] = size
        longest = max(size[0], size[1])
        if longest > LIMITS['longest_max']:
            problems.append(f'too big for a keychain: {longest:.1f} mm longest (max {LIMITS["longest_max"]})')
        if longest < LIMITS['longest_min']:
            problems.append(f'smaller than the switch housing allows: {longest:.1f} mm')
        return record


def check(base, cap):
    """Digital checks every clicker must pass. Returns a list of problems (empty = pass)."""
    out = []
    for nm, m in [('base', base), ('cap', cap)]:
        if m.is_empty():
            out.append(f'{nm} is empty')
            continue
        n = len([p for p in m.decompose() if p.volume() > .01])
        if n != 1:
            out.append(f'{nm} is {n} separate pieces (floating fragments)')
    # Travel: the cap must clear the base at nine positions over the full stroke.
    for t in np.linspace(0, TRAVEL, 9):
        v = (base ^ cap.translate([0, 0, CAP_Z - t])).volume()
        if v > .05:
            out.append(f'cap collides with base at {t:.1f} mm of travel ({v:.2f} mm3)')
            break
    # The cap needs a closed roof over the switch cavity (which reaches z 7.2): at least 1.2 mm.
    roof = ex(rect(0, 0, 13.1, 13.1, 1.5), 7.25, 1.2)
    if (cap ^ roof).volume() < .97 * roof.volume():
        out.append('cap roof over the switch is thinner than 1.2 mm (make the cap at least 9.5 mm tall)')
    # The seat must still be the exact clip opening.
    sl = base.slice((SEAT_Z0 + SEAT_Z1) / 2)
    holes = [p for p in sl.to_polygons() if np.ptp(np.array(p)[:, 0]) < 14.5 and np.ptp(np.array(p)[:, 1]) < 14.5]
    if not any(abs(np.ptp(np.array(p)[:, 0]) - SEAT) < .05 for p in holes):
        out.append('switch plate seat is not 13.93 mm')
    return out


def check_regions(record, tol=.2):
    """Every colour region must touch the rest of its part (no detached colour pieces)."""
    out = []
    for part in record['parts']:
        whole = to_manifold(trimesh.load(part['stl']))
        for v in part['volumes']:
            r = to_manifold(trimesh.load(v['file']))
            for piece in r.decompose():
                if piece.volume() < .02 or (whole - piece).volume() < .01:
                    continue
                grown = (piece + piece.translate([0, 0, tol]) + piece.translate([0, 0, -tol])
                         + piece.translate([tol, 0, 0]) + piece.translate([-tol, 0, 0]))
                if (grown ^ (whole - piece)).volume() < 1e-4:
                    out.append(f"{part['name']} slot {v['slot']}: detached colour piece ({piece.volume():.2f} mm3)")
    return out


def save_records(records, path):
    """Merge records into a collection data file (keeps order: category, then title)."""
    path = Path(path)
    old = {r['slug']: r for r in json.loads(path.read_text())} if path.exists() else {}
    old.update({r['slug']: r for r in records})
    path.write_text(json.dumps(list(old.values()), indent=1))
    return path


def collection_photos(records, hero_path, feature_path, feature_slug=None):
    """Two CAD renders for the product package: every clicker assembled, and one pressed."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from render import photo
    cols = 5 if len(records) > 16 else 4
    scene, pressed = [], []
    feature_slug = feature_slug or records[0]['slug']
    for i, r in enumerate(records):
        for part in r['parts']:
            for v in part['volumes']:
                m = trimesh.load(v['file'])
                m.apply_translation([0, 0, CAP_Z if part['type'] == 'cap' else 0])
                if r['slug'] == feature_slug:
                    p = m.copy()
                    p.apply_translation([0, 0, -TRAVEL if part['type'] == 'cap' else 0])
                    pressed.append((p, v['hex']))
                m.apply_translation([(i % cols - (cols - 1) / 2) * 53, -(i // cols) * 50, 0])
                scene.append((m, v['hex']))
    photo(scene, Path(hero_path), elev=45, azim=-92, size=1400, ss=1)
    photo(pressed, Path(feature_path), elev=30, azim=-113, size=1050, ss=1)
