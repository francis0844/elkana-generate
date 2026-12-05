"""Check exported STLs before printing (use it on Layerling exports too).

    python check.py part1.stl part2.stl ...
    python check.py --fit housing.stl drawer.stl@0,-30,0 cap.stl     # overlap check, optional move dx,dy,dz

Reports size, volume, watertightness, bed fit, separate pieces and overhangs (> 45 deg, above the
first layer). --fit loads the files where they are (assembly position) and prints the overlap
volume of every pair: ~0 means no collision.
"""
import argparse
import itertools
import pathlib
import sys

import numpy as np
import trimesh

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cad import check, overhangs, to_manifold  # noqa: E402


def load(spec):
    path, _, move = spec.partition("@")
    tm = trimesh.load(path, force="mesh")
    if move:
        tm = tm.copy()
        tm.apply_translation([float(v) for v in move.split(",")])
    return pathlib.Path(path).name + (f"@{move}" if move else ""), tm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stls", nargs="+")
    ap.add_argument("--fit", action="store_true", help="pairwise overlap check in assembly position")
    a = ap.parse_args()
    items = [load(s) for s in a.stls]
    ok = True
    if a.fit:
        for (n1, t1), (n2, t2) in itertools.combinations(items, 2):
            ov = (to_manifold(t1) ^ to_manifold(t2)).volume()
            print(f"{n1} vs {n2}: overlap {ov:.3f} mm3 {'OK' if ov <= 1e-3 else 'COLLISION'}")
            ok &= ov <= 1e-3
    else:
        for n, tm in items:
            probs = check(tm, n)
            pieces = len(tm.split(only_watertight=False))
            ov, zr = overhangs(tm)
            ovs = f"overhang {ov:.0f} mm2 at z {zr[0]:.1f}-{zr[1]:.1f}" if ov > 1 else "no overhangs"
            print(f"{n:28s} {np.round(tm.extents, 1)} mm  {tm.volume / 1000:6.1f} cm3  pieces {pieces}  {ovs}  "
                  f"{'OK' if not probs else 'PROBLEM: ' + '; '.join(probs)}")
            ok &= not probs
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
