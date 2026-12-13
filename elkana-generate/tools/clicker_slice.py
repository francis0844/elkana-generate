"""Slice a clicker collection for Bambu Studio (AMS, up to three filaments).

    <python> <tools>/clicker_slice.py <data.json> <3mf_dir> plates   [--only Category ...]
    <python> <tools>/clicker_slice.py <data.json> <3mf_dir> orders   [--only slug ...] [--jobs 4]

plates  one <Category>_<MAT>.3mf per category plate (all its bases and caps, 0.16 mm, by layer).
orders  one "Single orders/<Category>/<Title>.3mf" per clicker for made-to-order printing: base and cap
        on one plate, printed by object, BASE FIRST, then the cap. Each design is sliced four ways
        (baseline, fine 12 %, 0.18 mm, 0.20 mm) and the cheapest is kept only if it adds no AMS changes,
        no time, and its outer walls and top surfaces still match the baseline (>= 98.5 % within
        0.68 mm per filament). Results go to "Single order comparison.csv" (grams, changes, minutes).
Material comes from the user's filaments (PETG unless every palette colour is another material).
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import re
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import xml.etree.ElementTree as E

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import slice as sl  # noqa: E402
import elkana_config as cfgmod  # noqa: E402

PLATE = dict(curr_bed_type='Textured PEI Plate', wall_loops='3', sparse_infill_density='15%', sparse_infill_pattern='gyroid',
             top_shell_layers='5', bottom_shell_layers='5', brim_type='no_brim', enable_support='1', support_type='tree(auto)',
             support_on_build_plate_only='1', support_threshold_angle='27', support_top_z_distance='0.24',
             flush_into_infill='1', seam_position='back', enable_prime_tower='1', wall_generator='arachne')
# Shared plates print every layer of all five clickers together, so nearly every layer needs colour changes:
# a 0.20 mm standard-speed profile with 10 % infill, 4 shells and an 0.8 flush cuts a plate's grams by about
# a quarter and its time by about 30 % against the 0.16 mm high-quality profile, with the same look.
PLATE_PROCESS = ('0.20mm', 'Standard')
PLATE_ECO = dict(layer_height='0.2', sparse_infill_density='10%', top_shell_layers='4', bottom_shell_layers='4',
                 flush_multiplier='0.8')
VARIANTS = {
    'baseline': {},
    'fine': dict(sparse_infill_density='12%'),
    'balanced': dict(sparse_infill_density='12%', layer_height='0.18'),
    'economy': dict(sparse_infill_density='12%', layer_height='0.2', top_shell_layers='4', bottom_shell_layers='4'),
}
NS = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'


def material_for(records):
    conf = cfgmod.load() if hasattr(cfgmod, 'load') else json.loads((Path.home() / '.elkana/config.json').read_text())
    spools = conf.get('filaments', [])
    used = {h.upper() for r in records for h in r['palette']}
    mats = {s['material'].upper() for s in spools if s.get('hex', '').upper() in used}
    for m in ('PETG', 'PLA'):
        if m in mats:
            return m
    return 'PETG'


def meta(el, k, v):
    E.SubElement(el, 'metadata', key=k, value=str(v))


def write_source(items, path, plate_name, palette):
    """items: [(name, part, x, y)]; writes an unsliced Bambu 3MF with one multi-volume object per part."""
    model = E.Element('model', {'unit': 'millimeter', 'xmlns': NS, 'xmlns:BambuStudio': 'http://schemas.bambulab.com/package/2021'})
    E.SubElement(model, 'metadata', name='BambuStudio:3mfVersion').text = '1'
    res, build = E.SubElement(model, 'resources'), E.SubElement(model, 'build')
    conf, plate = E.Element('config'), E.Element('plate')
    meta(plate, 'plater_id', 1)
    meta(plate, 'plater_name', plate_name)
    idx = 0
    for name, part, x, y in items:
        parts = []
        for v in part['volumes']:
            idx += 1
            slot = palette.index(v['hex'].upper()) + 1
            parts.append((idx, slot))
            m = trimesh.load(v['file'])
            o = E.SubElement(res, 'object', id=str(idx), type='model')
            mesh = E.SubElement(o, 'mesh')
            vv, ff = E.SubElement(mesh, 'vertices'), E.SubElement(mesh, 'triangles')
            for a, b, c in m.vertices:
                E.SubElement(vv, 'vertex', x='%.6f' % a, y='%.6f' % b, z='%.6f' % c)
            for a, b, c in m.faces:
                E.SubElement(ff, 'triangle', v1=str(a), v2=str(b), v3=str(c))
        idx += 1
        o = E.SubElement(res, 'object', id=str(idx), type='model', name=name)
        comps = E.SubElement(o, 'components')
        co = E.SubElement(conf, 'object', id=str(idx))
        meta(co, 'name', name)
        meta(co, 'extruder', parts[0][1])
        for pid, slot in parts:
            E.SubElement(comps, 'component', objectid=str(pid))
            p = E.SubElement(co, 'part', id=str(pid), subtype='normal_part')
            meta(p, 'name', f'{name} {slot}')
            meta(p, 'extruder', slot)
        lo, hi = np.array(part['bounds'])
        E.SubElement(build, 'item', objectid=str(idx), printable='1',
                     transform=f'1 0 0 0 1 0 0 0 1 {x - (lo[0] + hi[0]) / 2} {y - (lo[1] + hi[1]) / 2} {-lo[2]}')
        ins = E.SubElement(plate, 'model_instance')
        meta(ins, 'object_id', idx)
        meta(ins, 'instance_id', 0)
        meta(ins, 'identify_id', idx + 100)
    conf.append(plate)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', E.tostring(model))
        z.writestr('Metadata/model_settings.config', E.tostring(conf))


class Slicer:
    def __init__(self, material):
        self.exe, profiles = sl.find_bambu()
        self.p = sl.Profiles(profiles)
        self.machine = self.p.machine()
        self.process = self.p.pick('process', '0.16mm', self.machine, prefer=('High Quality',))
        self.fil = self.p.pick('filament', f'Generic {material}', self.machine, prefer=('0.4 nozzle',))
        self.material = material

    def run(self, work, source, target, palette, overrides, process=None):
        work.mkdir(parents=True, exist_ok=True)
        proc = self.p.pick('process', process[0], self.machine, prefer=(process[1],)) if process else self.process
        (work / 'machine.json').write_text(json.dumps(self.p.flatten('machine', self.machine)))
        (work / 'process.json').write_text(json.dumps(self.p.flatten('process', proc, {**PLATE, **overrides})))
        fl = []
        for k, h in enumerate(palette, 1):
            (work / f'f{k}.json').write_text(json.dumps(self.p.flatten('filament', self.fil, dict(default_filament_colour=h, filament_colour=h))))
            fl.append(f'f{k}.json')
        cmd = [str(self.exe), '--orient', '0', '--arrange', '0', '--load-settings', 'machine.json;process.json',
               '--load-filaments', ';'.join(fl), '--slice', '0', '--export-3mf', str(target), str(source)]
        with (work / 'log').open('w') as log:
            q = subprocess.run(cmd, cwd=work, stdout=log, stderr=subprocess.STDOUT, timeout=3600)
        if q.returncode or not Path(target).exists():
            raise RuntimeError(f'slice failed ({q.returncode}): {(work / "log").read_text()[-800:]}')


def stats(path):
    with zipfile.ZipFile(path) as z:
        g = z.read('Metadata/plate_1.gcode')
        info = E.fromstring(z.read('Metadata/slice_info.config')).find('plate')
    start = g.find(b'; start printing object')
    body = g[start:] if start >= 0 else g
    changes = len(re.findall(rb'^T(\d)\s*$', body, re.M))
    w = re.search(rb'^; total filament weight \[g\]\s*:\s*([\d., ]+)', g, re.M)
    grams = sum(float(x) for x in w[1].split(b',') if x.strip()) if w else float(info.find("metadata[@key='weight']").get('value'))
    seconds = int(info.find("metadata[@key='prediction']").get('value'))
    names = {o.get('identify_id'): o.get('name') for o in info.findall('object')}
    order = [names.get(k.decode()) for k, _ in itertools.groupby(re.findall(rb'^; start printing object, unique label id: (\d+)', g, re.M))]
    return dict(grams=round(grams, 2), changes=changes, seconds=seconds, order=order, gcode=g)


def surface(g, step=.3):
    """Outer-wall and top-surface extrusion points per filament, on a 0.3 mm grid."""
    tool, x, y, z, take, pts = 0, 0., 0., 0., False, {}
    for ln in g.split(b'\n'):
        if ln.startswith(b'; FEATURE:') or ln.startswith(b';TYPE:'):
            take = ln.split(b':', 1)[1].strip() in (b'Outer wall', b'Top surface', b'Overhang wall')
        elif ln[:1] == b'T' and ln[1:].strip().isdigit():
            tool = int(ln[1:])
        elif ln.startswith(b'G1') or ln.startswith(b'G0'):
            e = None
            for tok in ln.split(b';')[0].split()[1:]:
                k, v = tok[:1], tok[1:]
                try:
                    f = float(v)
                except ValueError:
                    continue
                if k == b'X': x = f
                elif k == b'Y': y = f
                elif k == b'Z': z = f
                elif k == b'E': e = f
            if take and e and e > 0:
                pts.setdefault(tool, set()).add((round(x / step), round(y / step), round(z / step)))
    return {k: np.array(sorted(v), float) * step for k, v in pts.items()}


def coverage(a, b, tol=.68):
    from scipy.spatial import cKDTree
    if not a or a.keys() != b.keys():
        return 0.
    out = 1.
    for k in a:
        ab = (cKDTree(a[k]).query(b[k], distance_upper_bound=tol)[0] < tol).mean()
        ba = (cKDTree(b[k]).query(a[k], distance_upper_bound=tol)[0] < tol).mean()
        out = min(out, ab, ba)
    return out


def plates(records, out, s, only):
    cats = []
    for r in records:
        if r['category'] not in cats:
            cats.append(r['category'])
    for cat in cats:
        if only and cat not in only:
            continue
        group = [r for r in records if r['category'] == cat]
        palette = group[0]['palette']
        if any(r['palette'] != palette for r in group):
            raise SystemExit(f'{cat}: every clicker on a plate must share one palette')
        items = []
        for n, r in enumerate(group):
            for part in r['parts']:
                x = 46 + 52 * n if len(group) <= 4 else 30 + 49 * n
                items.append((part['name'], part, x, 86 if part['type'] == 'base' else 150))
        work = out / '.work' / cat.replace(' ', '_')
        work.mkdir(parents=True, exist_ok=True)
        write_source(items, work / 'source.3mf', cat, palette)
        target = out / f"{cat.replace(' ', '_')}_{s.material}.3mf"
        try:
            s.run(work, work / 'source.3mf', target, palette, PLATE_ECO, process=PLATE_PROCESS)
        except RuntimeError:   # Bambu sometimes calls a 0.20 mm plate unprintable (Pet Corner); 0.18 mm slices
            s.run(work, work / 'source.3mf', target, palette, dict(PLATE_ECO, layer_height='0.18'), process=PLATE_PROCESS)
            print(f'{cat}: 0.20 mm was refused by the slicer, using 0.18 mm', flush=True)
        st = stats(target)
        print(f"{cat}: {st['grams']} g, {st['seconds'] // 60} min, {st['changes']} changes -> {target.name}", flush=True)


def order(r, out, s):
    base = next(p for p in r['parts'] if p['type'] == 'base')
    cap = next(p for p in r['parts'] if p['type'] == 'cap')
    work = out / '.work' / 'orders' / r['slug']
    work.mkdir(parents=True, exist_ok=True)
    write_source([(base['name'], base, 70, 128), (cap['name'], cap, 186, 128)], work / 'source.3mf', r['title'], r['palette'])
    res = {}
    for name, extra in VARIANTS.items():
        t = work / f'{name}.3mf'
        s.run(work / name, work / 'source.3mf', t, r['palette'], dict(print_sequence='by object', **extra))
        st = stats(t)
        if st['order'] != [base['name'], cap['name']]:
            raise RuntimeError(f"{r['title']}: print order {st['order']} is not base first")
        res[name] = st
    b = res['baseline']
    ref = surface(b['gcode'])
    pick, cov = 'baseline', 1.
    for name in sorted(['fine', 'balanced', 'economy'], key=lambda n: (res[n]['grams'], res[n]['changes'], res[n]['seconds'])):
        c = res[name]
        if c['grams'] > b['grams'] + .001 or c['changes'] > b['changes'] or c['seconds'] > b['seconds']:
            continue
        cv = coverage(ref, surface(c['gcode']))
        if cv >= .985:
            pick, cov = name, cv
            break
    dest = out / 'Single orders' / r['category'] / f"{r['title']}.3mf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(work / f'{pick}.3mf', dest)
    c = res[pick]
    layer = {'baseline': .16, 'fine': .16, 'balanced': .18, 'economy': .20}[pick]
    return {'Keychain': r['title'], 'Category': r['category'], 'Layer height (mm)': layer,
            'Baseline PETG (g)' if s.material == 'PETG' else 'Baseline (g)': b['grams'], 'Order (g)': c['grams'],
            'Saved (%)': round(100 * (b['grams'] - c['grams']) / b['grams'], 1),
            'Baseline AMS changes': b['changes'], 'Order AMS changes': c['changes'],
            'Order minutes': round(c['seconds'] / 60, 1), 'Surface match': round(cov, 3), 'File': str(dest)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data')
    ap.add_argument('out')
    ap.add_argument('what', choices=['plates', 'orders'])
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    records = json.loads(Path(a.data).read_text())
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    s = Slicer(material_for(records))
    if a.what == 'plates':
        plates(records, out, s, a.only)
        return
    todo = [r for r in records if not a.only or r['slug'] in a.only]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        rows = list(pool.map(lambda r: order(r, out, s), todo))
    csvf = out / 'Single order comparison.csv'
    old = {row['Keychain']: row for row in csv.DictReader(csvf.open(encoding='utf-8-sig'))} if csvf.exists() else {}
    old.update({row['Keychain']: row for row in rows})
    with csvf.open('w', encoding='utf-8-sig', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(old.values())
    for row in rows:
        print(f"{row['Keychain']}: {row['Order (g)']} g, {row['Order AMS changes']} changes, {row['Order minutes']} min "
              f"({row['Layer height (mm)']} mm, saved {row['Saved (%)']} %)", flush=True)


if __name__ == '__main__':
    main()
