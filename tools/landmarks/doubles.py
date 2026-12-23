"""Ordinary buildings that stand inside a landmark (docs/landmarks.md). Run after a rebuild of the city: .venv/bin/python tools/landmarks/doubles.py
Compares the city with the one of commit ec68342, where every landmark's outlines were still whole. Prints lines for src/features/landmarks/taken.json; nothing printed = nothing doubled.
The outlines are met twice: in the tiles (near) and as boxes in far.bin (from afar), whose middles differ. Neighbours that a printed circle would take along are named."""
import json, math, os, subprocess, sys, tempfile
import numpy as np, shapely
from shapely import Polygon, STRtree
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R + '/pipeline')
from common import unpack
T, RAD, WAS = 256, 1.5, 'ec68342'
C = {n: [(q['x'], q['z'], q['r'], q.get('note', '')) for q in json.load(open(f'{R}/src/features/{n}/taken.json'))] for n in ('landmarks', 'bridges', 'fuel', 'sites')}
MINE, ALL = C['landmarks'] + C['bridges'], [q for l in C.values() for q in l]
hit = lambda x, z, L: next((q for q in L if (x - q[0]) ** 2 + (z - q[1]) ** 2 < q[2] ** 2), None)
TILES = sorted({(int((q[0] + a) // T), int((q[1] + b) // T)) for q in MINE for a in (-150, 0, 150) for b in (-150, 0, 150)})
def near(base):
    """Outline and middle (mean of its points, as in core/shapes.ts) of the buildings around the landmarks."""
    for i, j in TILES:
        f = f'{base}/public/world/tiles/{i}_{j}.bin'
        if not os.path.exists(f): continue
        a = unpack(f)[1]; p = r = 0
        if 'b_h' not in a: continue
        P = a['b_pts'].reshape(-1, 2) / 50
        for n in a['b_rings']:
            for q in range(int(n)):
                c = int(a['b_ring'][r]); r += 1
                if not q: ring = P[p:p + c] + (i * T, j * T); yield (shapely.make_valid(Polygon(ring)), *map(float, ring.mean(0)))
                p += c
def far(base):
    a = unpack(base + '/public/world/far.bin')[1]; x, z, w, d, y = a['x'] / 4, a['z'] / 4, a['w'] / 10, a['d'] / 10, a['yaw'] * math.pi / 255; on = np.zeros(len(x), bool)
    for q in MINE: on |= (abs(x - q[0]) < 150) & (abs(z - q[1]) < 150)
    for k in np.flatnonzero(on):
        c, s = math.cos(y[k]), math.sin(y[k]); yield Polygon([(x[k] + u * c - v * s, z[k] + u * s + v * c) for u, v in ((-w[k] / 2, -d[k] / 2), (w[k] / 2, -d[k] / 2), (w[k] / 2, d[k] / 2), (-w[k] / 2, d[k] / 2))]), float(x[k]), float(z[k])
with tempfile.TemporaryDirectory() as old:
    names = [f'public/world/tiles/{i}_{j}.bin' for i, j in TILES]; there = set(subprocess.run(['git', 'ls-tree', '-r', '--name-only', WAS, 'public/world/tiles'], cwd=R, capture_output=True, text=True, check=True).stdout.split())
    subprocess.run(['tar', '-x', '-C', old], input=subprocess.run(['git', 'archive', WAS, *[n for n in names if n in there]], cwd=R, capture_output=True, check=True).stdout, check=True)
    gone = [(g, h[3]) for g, x, z in near(old) if (h := hit(x, z, MINE))]
tree = STRtree([g for g, _ in gone]); found, rest = [], []
for L, tail in ((near(R), 'a part of it'), (far(R), 'a part of it from afar')):
    for g, x, z in L:
        if hit(x, z, ALL): continue
        for k in tree.query(g, predicate='intersects'):
            o = gone[k][0].intersection(g).area
            if o > .3 * max(g.area, 1) or tail == 'a part of it' and o > .3 * gone[k][0].area:
                if not hit(x, z, [(q['x'], q['z'], q['r']) for q in found]): found.append(dict(x=round(x, 1), z=round(z, 1), r=RAD, note=f'{gone[k][1]}, {tail}'))
                break
        else: rest.append((x, z))
for q in found: print(' ' + json.dumps(q) + ',')
for x, z in rest:
    if (h := hit(x, z, [(q['x'], q['z'], q['r'], q['note']) for q in found])): print('takes along a neighbour:', round(x, 1), round(z, 1), h, file=sys.stderr)
print(len(found), 'doubled', file=sys.stderr)
