"""Bring the parts a Blender script exported (blender_model.export -> manifest.json) into this chat's
Layerling design, each at the spot it was modelled, named and coloured, ready for Layerling's exact
features (holes, threads, fits, text), plates, checks and export.

    <python> <tools>/blender_layerling.py <manifest.json> --project-id <id> [--plate N] [--only name ...]
                                         [--replace] [--dx MM --dz MM]

--plate N     put the parts on plate N (default: the plate shown now)
--only        import only these parts (by name)
--replace     re-import a re-sculpted part: a plain imported mesh with the part's name is deleted first;
              a part already combined with Layerling features (a group or cut, same name) is
              swapped in place: ungrouped, the old mesh dropped, the new one grouped with the same holes,
              fits and text. Fillets applied to the whole group are lost then: re-apply them.
--dx / --dz   shift everything (Layerling x / z, mm), e.g. to place it on another plate's centre
--subtract BODY:PIECE[,PIECE...]   (repeatable) separate colours: a copy of each piece goes into BODY
              as a hole, so the coloured patches (inlays, hair, shoes) and the body meet without
              overlapping. Layerling's cuts are exact; do this here, not in Blender.

Prints JSON: [{"name", "id", "size": [x, y, z], "triangles"}]. Blender frame (z up, front -y) maps to
Layerling's x = x, z = -y, elevation = z.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import trimesh

sys.path.insert(0, str(Path(__file__).parent))
from lyl import call, use_editor  # noqa: E402


def _objects():
    ans = call('list_objects')
    return ans.get('objects', ans if isinstance(ans, list) else [])


def import_part(p, dx=0.0, dz=0.0):
    m = trimesh.load(p['file'])
    hexc = p.get('hex') or '#D0D0D0'
    obj = ['mtllib colors.mtl', f"o {p['name']}", 'usemtl c']
    obj += ['v %.5f %.5f %.5f' % (v[0], v[2], -v[1]) for v in m.vertices]
    obj += ['f %d %d %d' % tuple(f) for f in m.faces + 1]
    mtl = ['newmtl c', 'Kd ' + ' '.join(str(int(hexc[a:a + 2], 16) / 255) for a in (1, 3, 5))]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as ar:
        ar.writestr(p['name'] + '.obj', '\n'.join(obj))
        ar.writestr('colors.mtl', '\n'.join(mtl))
    ans = call('import_file', fileName=p['name'] + '.zip', base64=base64.b64encode(buf.getvalue()).decode(),
               timeoutMs=180000)
    bodies = ans.get('objects', ans.get('imported', ans.get('bodies')))
    if not bodies:
        raise RuntimeError(f"import failed for {p['name']}: {str(ans)[:600]}")
    ids = [b['id'] for b in bodies]
    if len(ids) > 1:                      # a part that came in as several shells: keep it one object
        time.sleep(.2)
        gid = call('group_objects', ids=ids, timeoutMs=120000)['object']['id']
    else:
        gid = ids[0]
    (lo, hi) = m.bounds
    time.sleep(.15)
    call('update_object', id=gid, name=p['name'], color=hexc,
         x=dx + (lo[0] + hi[0]) / 2, z=dz - (lo[1] + hi[1]) / 2, elevation=lo[2])
    return dict(name=p['name'], id=gid, size=[round(float(s), 2) for s in hi - lo], triangles=len(m.faces))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifest')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--project-id')
    g.add_argument('--editor', type=int)
    ap.add_argument('--plate', type=int)
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--replace', action='store_true')
    ap.add_argument('--dx', type=float, default=0.0)
    ap.add_argument('--dz', type=float, default=0.0)
    ap.add_argument('--subtract', action='append', default=[])
    a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text())
    bad = [f"{p['name']}: {p['problems']}" for p in man['parts'] if p['problems']] + man.get('problems', [])
    if bad:
        print('Fix these in Blender first:\n  ' + '\n  '.join(bad))
        return 1
    use_editor(project_id=a.project_id) if a.project_id else use_editor(number=a.editor)
    if a.plate:
        call('build_plates', action='show', plate=a.plate)
    todo = [p for p in man['parts'] if not a.only or p['name'] in a.only]
    out = []
    for p in todo:
        combined = []
        if a.replace:
            same = [o for o in _objects() if o.get('name') == p['name']]
            plain = [o['id'] for o in same if _plain(o)]
            combined = [o for o in same if not _plain(o)]
            if plain:
                call('delete_objects', ids=plain)
                time.sleep(.2)
        new = import_part(p, a.dx, a.dz)
        if combined:
            new = swap_into(combined[0], new, p['name'])
        out.append(new)
        time.sleep(.1)
    for spec in a.subtract:
        body, pieces = spec.split(':', 1)
        res = subtract(man, out, body, [p for p in pieces.split(',') if p], a.dx, a.dz)
        out = [dict(o, id=res) if o['name'] == body else o for o in out]
    print(json.dumps(out, indent=1))
    return 0


def subtract(man, out, body, pieces, dx=0.0, dz=0.0):
    """Cut copies of `pieces` out of `body` (by part name) in Layerling; returns the body's new id."""
    ids = {o['name']: o['id'] for o in out}
    if body not in ids:
        ids.update({o['name']: o['id'] for o in _objects()})
    holes = []
    for name in pieces:
        p = next(q for q in man['parts'] if q['name'] == name)
        h = import_part(dict(p, name=f'{name} (cut)'), dx, dz)
        time.sleep(.15)
        call('update_object', id=h['id'], hole=True)
        holes.append(h['id'])
    time.sleep(.3)
    gid = call('group_objects', ids=[ids[body]] + holes, timeoutMs=300000)['object']['id']
    time.sleep(.3)
    hexc = next((q.get('hex') for q in man['parts'] if q['name'] == body), None)
    call('update_object', id=gid, name=body, **({'color': hexc} if hexc else {}))
    return gid


def _plain(o):
    return str(o.get('id', '')).startswith('uploaded-mesh-')


def swap_into(group, new, name):
    """Put the freshly imported mesh where the old one sat inside a group with Layerling features
    (holes, fits, text), keeping those features: ungroup, drop the old mesh, regroup the rest with the new
    one. (open_group/close_group can't do this: a group left with only holes turns them solid.)"""
    parts = call('ungroup_objects', ids=[group['id']], timeoutMs=120000).get('objects') or []
    time.sleep(.4)
    old = [o['id'] for o in parts if o.get('name') == name and not o.get('hole') and o.get('kind') == 'mesh']
    rest = [o['id'] for o in parts if o['id'] not in old]
    if len(old) != 1:
        gid = call('group_objects', ids=[o['id'] for o in parts], timeoutMs=180000)['object']['id']
        time.sleep(.3)
        call('update_object', id=gid, name=group.get('name') or name)
        new['note'] = (f"found {len(old)} meshes named {name} in '{name}' (expected 1, or nested deeper): "
                       'left the group as it was; the new mesh sits next to it, swap it by hand')
        return new
    call('delete_objects', ids=old)
    time.sleep(.3)
    gid = call('group_objects', ids=[new['id']] + rest, timeoutMs=180000)['object']['id']
    time.sleep(.3)
    call('update_object', id=gid, name=name)
    return dict(new, id=gid, replaced_in_group=group['id'])


if __name__ == '__main__':
    sys.exit(main())
