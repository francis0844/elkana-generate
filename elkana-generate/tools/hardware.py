"""Generic placeholders for bought, non-printed hardware (a pump, a screw, a magnet...), so the
product pictures can show an included-but-not-printed part fitted in place next to the printed ones.

These are stand-ins, not accurate models of any real product: good enough to read at a glance in a
studio photo. Each shape is built pointing +Z ("up", away from the part it mounts to) with its origin
at the attachment point (see ATTACH_POS); `attach_point()` finds that point in the scene and the
caller (product.py) translates the shape there.
"""
import numpy as np
import trimesh

HARDWARE_HEX = "#c9ccd1"  # neutral satin grey/chrome: reads as "not printed" against filament colours
ATTACH_POS = ("top", "bottom", "center", "front", "back")


def _cyl(radius, height, sections=48):
    return trimesh.creation.cylinder(radius=radius, height=height, sections=sections)


def _move(mesh, dx=0.0, dy=0.0, dz=0.0):
    mesh.apply_translation([dx, dy, dz])
    return mesh


def pump(diameter_mm=28, collar_mm=None, tube_mm=140, shaft_mm=35, head_mm=16, spout_mm=24, **_):
    """A 28/400-style soap or lotion pump: a collar that screws onto the neck, a dip tube running
    down into the bottle, and a short shaft up to the press head with a forward spout. Origin = the
    neck opening (bottom of the collar)."""
    collar_mm = collar_mm or diameter_mm * 1.18
    collar = _move(_cyl(collar_mm / 2, 12), dz=6)
    tube = _move(_cyl(diameter_mm * 0.09, tube_mm), dz=-tube_mm / 2)
    shaft = _move(_cyl(collar_mm * 0.22, shaft_mm), dz=12 + shaft_mm / 2)
    head = _move(trimesh.creation.box((collar_mm * 0.75, collar_mm * 0.95, head_mm)),
                 dz=12 + shaft_mm + head_mm / 2)
    spout = _cyl(diameter_mm * 0.09, spout_mm, sections=24)
    spout.apply_transform(trimesh.transformations.rotation_matrix(np.radians(90), [1, 0, 0]))
    _move(spout, dy=-(collar_mm * 0.48 + spout_mm / 2), dz=12 + shaft_mm + head_mm * 0.6)
    return trimesh.util.concatenate([collar, tube, shaft, head, spout])


def screw(head_mm=7, shaft_mm=3.5, length_mm=25, **_):
    """A countersunk wood screw, head up, shaft down into the hole. Origin = top of the head."""
    head = trimesh.creation.cone(radius=head_mm / 2, height=head_mm * 0.5)
    head.apply_transform(trimesh.transformations.rotation_matrix(np.radians(180), [1, 0, 0]))
    _move(head, dz=-head_mm * 0.25)
    shaft = _move(_cyl(shaft_mm / 2, length_mm), dz=-head_mm * 0.5 - length_mm / 2)
    return trimesh.util.concatenate([head, shaft])


def magnet(diameter_mm=10, thickness_mm=3, **_):
    """A disc magnet, sitting flat. Origin = centre of its top face."""
    return _move(_cyl(diameter_mm / 2, thickness_mm), dz=-thickness_mm / 2)


def block(width_mm=20, depth_mm=20, height_mm=20, **_):
    """Generic placeholder box for anything without a dedicated shape. Origin = centre of the top face."""
    return _move(trimesh.creation.box((width_mm, depth_mm, height_mm)), dz=-height_mm / 2)


SHAPES = {"pump": pump, "screw": screw, "magnet": magnet, "block": block}


def build(shape, params=None):
    return SHAPES.get(shape, block)(**(params or {}))


def attach_point(meshdict, where):
    """`where` = "part:pos" (pos in ATTACH_POS, default "top"). Returns the world-space point on
    `meshdict[part]`'s bounding box, or None if `part` isn't in the scene."""
    part, _, pos = where.partition(":")
    m = meshdict.get(part)
    if m is None:
        return None
    b = m.bounds
    cx, cy = (b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2
    pos = pos or "top"
    if pos == "bottom":
        return np.array([cx, cy, b[0][2]])
    if pos == "center":
        return np.array([cx, cy, (b[0][2] + b[1][2]) / 2])
    if pos == "front":                      # -Y side (render.py convention)
        return np.array([cx, b[0][1], (b[0][2] + b[1][2]) / 2])
    if pos == "back":
        return np.array([cx, b[1][1], (b[0][2] + b[1][2]) / 2])
    return np.array([cx, cy, b[1][2]])      # "top"
