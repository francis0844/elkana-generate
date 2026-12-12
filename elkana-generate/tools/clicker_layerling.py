"""Load a clicker collection into ONE live Layerling project: one print plate per category plus
assembled reference plates, every base and cap as a single multicolour object.

    <python> <tools>/clicker_layerling.py <data.json> <project.lyl> [--editor N | --project-id ID]
                                          [--only slug ...] [--no-reference]

data.json is the collection file written by clicker_kit.save_records(). Plates are created or renamed
in category order (first appearance). Re-running resumes: parts already placed (tracked in
<data>.layerling.json) are skipped; use --only to re-import revised designs (delete their old objects first).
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
from clicker_kit import CAP_Z  # noqa: E402

PER_REF_PLATE = 25


def categories(records):
    out = []
    for r in records:
        if r['category'] not in out:
            out.append(r['category'])
    return out


def import_part(part, label, cx, cz, x, y, z):
    """Import one printed part (all its colour volumes) and place its footprint centre at (x, y)."""
    obj, mtl, offset = ['mtllib colors.mtl'], [], 1
    for v in part['volumes']:
        m = trimesh.load(v['file'])
        mat = f"c{v['slot']}"
        h = v['hex']
        mtl += [f'newmtl {mat}', 'Kd ' + ' '.join(str(int(h[a:a + 2], 16) / 255) for a in (1, 3, 5))]
        obj += [f"o {part['name']}_{mat}", f'usemtl {mat}']
        obj += ['v %.5f %.5f %.5f' % (p[0], p[2], -p[1]) for p in m.vertices]
        obj += ['f %d %d %d' % tuple(f) for f in m.faces + offset]
        offset += len(m.vertices)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as ar:
        ar.writestr(part['name'] + '.obj', '\n'.join(obj))
        ar.writestr('colors.mtl', '\n'.join(mtl))
    ans = call('import_file', fileName=part['name'] + '.zip', base64=base64.b64encode(buf.getvalue()).decode(), timeoutMs=120000)
    bodies = ans.get('objects', ans.get('imported', ans.get('bodies')))
    if not bodies:
        raise RuntimeError(f"import failed for {part['name']}: {str(ans)[:800]}")
    (blo, bhi) = part['bounds']
    ids = []
    for v in part['volumes']:
        a = next(o for o in bodies if o['color'].lower() == v['hex'].lower() and o['id'] not in ids)
        lo, hi = trimesh.load(v['file']).bounds
        call('update_object', id=a['id'], name=f"{label} {v['hex']}",
             x=cx + x + (lo[0] + hi[0]) / 2 - (blo[0] + bhi[0]) / 2,
             z=cz - y - ((lo[1] + hi[1]) / 2 - (blo[1] + bhi[1]) / 2),
             elevation=z + lo[2])
        time.sleep(.09)
        ids.append(a['id'])
    if len(ids) > 1:
        gid = call('group_objects', ids=ids, timeoutMs=120000)['object']['id']
        time.sleep(.1)
        call('update_object', id=gid, name=label, multicolor=True)
    else:
        gid = ids[0]
        call('update_object', id=gid, name=label)
    time.sleep(.09)
    return gid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data')
    ap.add_argument('project')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--editor', type=int)
    g.add_argument('--project-id')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--no-reference', action='store_true')
    a = ap.parse_args()
    use_editor(number=a.editor) if a.editor else use_editor(project_id=a.project_id)
    records = json.loads(Path(a.data).read_text())
    cats = categories(records)
    nref = 0 if a.no_reference else -(-len(records) // PER_REF_PLATE)
    names = cats + ([f'Assembled (reference)'] if nref == 1 else
                    [f'Assembled {k * PER_REF_PLATE + 1}–{min(len(records), (k + 1) * PER_REF_PLATE)} (reference)' for k in range(nref)])
    plates = call('build_plates', action='list')['plates']
    for j, n in enumerate(names):
        if j >= len(plates):
            call('build_plates', action='add', name=n)
        elif plates[j]['name'] != n:
            call('build_plates', action='rename', plate=j + 1, name=n)
    plates = call('build_plates', action='list')['plates']
    for j in range(len(plates), len(names), -1):   # drop empty leftover plates from an earlier run
        if not plates[j - 1]['ids']:
            call('build_plates', action='remove', plate=j)
    plates = call('build_plates', action='list')['plates']
    progress = Path(a.data).with_suffix('.layerling.json')
    done = json.loads(progress.read_text()) if progress.exists() else {}
    if a.only:
        done = {k: v for k, v in done.items() if k.split('|')[1] not in a.only}

    # Print plates: bases in a front row, caps behind, one column per design (max 5 per plate).
    for j, cat in enumerate(cats):
        group = [r for r in records if r['category'] == cat]
        if len(group) > 5:
            raise SystemExit(f'{cat}: {len(group)} designs; keep 3 to 5 per plate (split the category)')
        call('build_plates', action='show', plate=j + 1)
        cx, cz = plates[j]['centerX'], plates[j]['centerZ']
        pitch = 48 if len(group) == 5 else 54
        for n, r in enumerate(group):
            for part in r['parts']:
                key = f"print|{r['slug']}|{part['type']}"
                if key in done or (a.only and r['slug'] not in a.only):
                    continue
                x = (n - (len(group) - 1) / 2) * pitch
                y = -40 if part['type'] == 'base' else 40
                done[key] = import_part(part, f"{r['title']} {part['type'].title()}", cx, cz, x, y, 0)
                progress.write_text(json.dumps(done))
                print(j + 1, r['title'], part['type'], flush=True)
    # Reference plates: every clicker assembled, cap seated at rest.
    for k in range(nref):
        j = len(cats) + k
        call('build_plates', action='show', plate=j + 1)
        cx, cz = plates[j]['centerX'], plates[j]['centerZ']
        chunk = records[k * PER_REF_PLATE:(k + 1) * PER_REF_PLATE]
        cols = min(5, len(chunk))
        rows = -(-len(chunk) // cols)
        for n, r in enumerate(chunk):
            x, y = (n % cols - (cols - 1) / 2) * 48, ((rows - 1) / 2 - n // cols) * 46
            for part in r['parts']:
                key = f"ref|{r['slug']}|{part['type']}"
                if key in done or (a.only and r['slug'] not in a.only):
                    continue
                z = CAP_Z if part['type'] == 'cap' else 0
                done[key] = import_part(part, f"{r['title']} {part['type'].title()} (assembled)", cx, cz, x, y, z)
                progress.write_text(json.dumps(done))
    call('build_plates', action='show', plate=1)
    call('save_project', path=str(Path(a.project).expanduser()), overwrite=True, history=0, timeoutMs=300000)
    out = call('build_plates', action='list')['plates']
    print(json.dumps([(p['name'], len(p['ids']), p['outsideIds']) for p in out]))


if __name__ == '__main__':
    main()
