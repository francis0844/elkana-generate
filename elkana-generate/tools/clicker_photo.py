"""Realistic listing photos for clickers, rendered in Blender (Cycles) from the kit's colour regions.

    <blender> -b --factory-startup --python <tools>/clicker_photo.py -- <data.json> <out.png> hero|feature
              [--index N] [--samples 160] [--size 1600]

hero:    the whole product at rest on a light oak table, near-frontal so the face reads centred, with a
         split ring and short chain through the eyelet. For a collection (several records in data.json)
         every clicker stands in one row.
feature: one clicker (--index, default 0) from the other side, a fingertip pressing the cap down its stroke.

Built in, so the photos never show these again:
- the colour regions are smoothed only across bends under 60 degrees: the crisp edges of eyes, mouths and
  other inlays stay sharp instead of bleeding as dark streaks into the colour around them;
- dark colours (black faces) get a satin finish, so surrounding petals don't reflect in them and read as
  chips; light colours keep a soft PETG gloss with 0.2 mm layer lines;
- Standard colour view, so the filament colours come out as their spool hex, not washed out.
"""
import json
import math
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
DATA, OUT, MODE = argv[:3]


def opt(name, default, kind=int):
    return kind(argv[argv.index(name) + 1]) if name in argv else default


INDEX, SAMPLES, SIZE = opt('--index', 0), opt('--samples', 160), opt('--size', 1600)
CAP_Z, TRAVEL, SPACING = 16.2, 4.0, 52.0
SMOOTH_UNDER = 60          # degrees: sharper edges (inlay walls are 90) stay crisp

records = json.load(open(DATA))
if MODE == 'feature':
    records = [records[INDEX]]
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1,)


def plastic(hexcol):
    m = bpy.data.materials.new(f'PETG {hexcol}')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hexcol)
    dark = sum(srgb(hexcol)[:3]) < .3
    b.inputs['Roughness'].default_value = .55 if dark else .32
    b.inputs['Coat Weight'].default_value = 0 if dark else .15
    # 0.2 mm layer lines
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type, wave.bands_direction = 'BANDS', 'Z'
    wave.inputs['Scale'].default_value = 5.0
    wave.inputs['Distortion'].default_value = 0
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .18
    bump.inputs['Distance'].default_value = .03
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    nt.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def simple(name, hexcol, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hexcol)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def load(path, offset, mat):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.selected_objects[0]
    o.location = Vector(offset)
    o.data.materials.append(mat)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(SMOOTH_UNDER))
    return o


def tube_ring(name, centre, u, v, R, r, mat, turns=1.0, pitch=0.0, seg=160):
    """A wire loop (or a split ring's double turn) along centre + R(cos t u + sin t v)."""
    u, v = Vector(u).normalized(), Vector(v).normalized()
    w = u.cross(v).normalized()
    bm = bmesh.new()
    n = int(seg * turns)
    rings = []
    for i in range(n + 1):
        t = 2 * math.pi * turns * i / n
        p = Vector(centre) + R * (math.cos(t) * u + math.sin(t) * v) + w * pitch * t / (2 * math.pi)
        tan = (-math.sin(t) * u + math.cos(t) * v).normalized()
        side = tan.cross(w).normalized()
        up = side.cross(tan).normalized()
        rings.append([bm.verts.new(p + r * (math.cos(a) * side + math.sin(a) * up))
                      for a in (2 * math.pi * k / 16 for k in range(16))])
    for a, b in zip(rings, rings[1:]):
        for k in range(16):
            bm.faces.new((a[k], a[(k + 1) % 16], b[(k + 1) % 16], b[k]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o


def keyring(eyelet, origin, steel):
    """Split ring through the eyelet, leaning out and up off the table, and a short chain lying on it."""
    up = Vector((0, 0, 1))
    out = Vector((eyelet[0], eyelet[1], 0)).normalized()
    side = up.cross(out).normalized()
    R, lean = 7.0, math.radians(38)
    P = Vector(origin) + Vector((eyelet[0], eyelet[1], 2.8))
    C = P + R * (out * math.cos(lean) + up * math.sin(lean))
    a = (P - C).normalized()
    tube_ring('split ring', C, a, (-a).cross(out.cross(up)).normalized(), R, .55, steel, turns=1.9, pitch=1.15)
    p0 = C + up * R * .2 + out * R * .9
    for i in range(7):
        t = i / 6
        pos = p0 + out * 4.2 * i + side * 10.5 * t * t - up * (p0.z - 1.1) * min(1, t * 1.8)
        d = (out + side * t * .6).normalized()
        flat = d.cross(up).normalized()
        v = up if (i % 2 == 0) == (i <= 2) else flat
        tube_ring(f'link{i}', pos, d, v, 2.4, .45, steel, seg=48)


# ---------------------------------------------------------------- the clickers
press = TRAVEL if MODE == 'feature' else 0.0
mats, top_z = {}, 0.0
xs = [(i - (len(records) - 1) / 2) * SPACING for i in range(len(records))]
for x, rec in zip(xs, records):
    for part in rec['parts']:
        dz = CAP_Z - press if part['type'] == 'cap' else 0
        for v in part['volumes']:
            mats.setdefault(v['hex'], plastic(v['hex']))
            o = load(v['file'], (x, 0, dz), mats[v['hex']])
            top_z = max(top_z, max((o.matrix_world @ Vector(c)).z for c in o.bound_box))
steel = simple('steel', '#D1D1D6', .22, 1.0)
if len(records) == 1 and records[0].get('eyelet'):
    keyring(records[0]['eyelet'], (xs[0], 0, 0), steel)

# ---------------------------------------------------------------- setting: oak table, soft wall
bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 60, 0))
table = bpy.context.active_object
oak = bpy.data.materials.new('oak')
oak.use_nodes = True
nt = oak.node_tree
b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .55
tc, mp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeMapping')
mp.inputs['Scale'].default_value = (.004, .045, .004)
wv = nt.nodes.new('ShaderNodeTexWave')
wv.inputs['Scale'].default_value = 3
wv.inputs['Distortion'].default_value = 2.5
wv.inputs['Detail'].default_value = 4
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = srgb('#C9A27A')
ramp.color_ramp.elements[1].color = srgb('#E2C49E')
nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
table.data.materials.append(oak)
bpy.ops.mesh.primitive_plane_add(size=1400, location=(0, 300, 200), rotation=(math.radians(90), 0, 0))
bpy.context.active_object.data.materials.append(simple('wall', '#EFE6DA', .8))

# ---------------------------------------------------------------- finger (feature) and camera
spread = max(1.0, (xs[-1] - xs[0] + 45) / 62)       # pull back just enough for a row of clickers
if MODE == 'feature':
    skin = simple('skin', '#E2B49A', .5)
    sb = skin.node_tree.nodes['Principled BSDF']
    sb.inputs['Subsurface Weight'].default_value = .25
    sb.inputs['Subsurface Radius'].default_value = (1.0, .45, .3)
    sb.inputs['Subsurface Scale'].default_value = 1.5
    d = Vector((-.45, .55, .95)).normalized()            # finger axis, from the tip back up
    tip = Vector((0, 1.0, top_z - .4))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1)
    me = bpy.data.meshes.new('finger')
    bm.to_mesh(me)
    bm.free()
    f = bpy.data.objects.new('finger', me)
    sc.collection.objects.link(f)
    f.scale = (8.2, 7.4, 34)
    f.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    f.location = tip + d * 33.6
    f.data.materials.append(skin)
    f.data.shade_smooth()
    look, cam_pos = Vector((0, 0, 17)), Vector((62, -112, 58))
else:
    look, cam_pos = Vector((4, 0, 15)), Vector((-14, -140, 70)) * spread   # near-frontal: faces read centred

cam_data = bpy.data.cameras.new('cam')
cam_data.lens, cam_data.sensor_width = 85, 36
cam_data.dof.use_dof, cam_data.dof.aperture_fstop = True, 5.6 * spread
cam_data.dof.focus_distance = (look - cam_pos).length
cam_data.clip_start, cam_data.clip_end = 1, 8000
cam = bpy.data.objects.new('cam', cam_data)
sc.collection.objects.link(cam)
cam.location = cam_pos
cam.rotation_euler = (look - cam_pos).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam


def area(name, loc, size, power, colour=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size, ld.energy, ld.color = size * spread, power * spread ** 2, colour
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc) * spread
    lo.rotation_euler = (Vector((0, 0, 12)) - lo.location).to_track_quat('-Z', 'Y').to_euler()


area('key', (-150, -120, 200), 180, 6.0e5, (1, .97, .92))
area('fill', (190, -90, 90), 220, 1.8e5, (.92, .95, 1))
area('rim', (40, 200, 160), 120, 2.2e5)
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = srgb('#F4EEE6')
w.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
sc.world = w

sc.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL' if sys.platform == 'darwin' else 'OPTIX'
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = True
    sc.cycles.device = 'GPU'
except Exception:
    pass                                                  # CPU render works too, just slower
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = -.35
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('WROTE', OUT)
