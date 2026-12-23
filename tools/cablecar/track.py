"""The three cable car lines as the map has them -> public/cablecar/lines.json. The ground feature paints its rails from the same ways, so cars that follow these lines stand on the painted track.
  .venv/bin/python tools/cablecar/track.py          (needs raw/stage/osm.pkl)
Each line is a loop of two legs, a leg is a chain of the map's ways. Stops are the surveyed places where cars stand (their middle)."""
import json, os, pickle, re, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pipeline'))
from common import *
nodes, ways, areas = pickle.load(open(os.path.join(STAGE, 'osm.pkl'), 'rb')); W = {w[0]: w for w in ways}
POWELL_UP = [680987100, 772766521, 144344606, 775883291, 775883299, 775883293, 144344604]; POWELL_DOWN = [775883287, 144801045, 772506993, 775883301, 775883298, 775883297, 144344607, 772766520, 775883295, 680987099]
LEGS = {'powell-hyde': [POWELL_UP + [144346228, 706527727, 775883278, 775883289, 706527720, 197979146, 197979148, 775883285, 680987101], [680987098, 775883284, 142961078, 144346227, 197979147, 197979143, 770522067, 144346225] + POWELL_DOWN],
        'powell-mason': [POWELL_UP + [144801036, 706527723, 775883277, 144779083, 775883282, 680987097], [680987096, 144779080, 775883280] + POWELL_DOWN[1:]],
        'california': [[30035709, 680987090, 144783747, 775883305, 142961076, 775883303, 775883309, 680987094, 142961068], [-142961068, -680987094, 775883311, 142961070, 775883312, 680987092, -680987090, -30035709]]}
def chain(ids, name):
    out, last = [], None
    for i in ids:
        w = W[abs(i)]; p, n = w[2], w[1]
        if i < 0: p, n = p[::-1], n[::-1]
        if last is not None and n[0] != last: print('  gap in', name, 'before', i, 'of', np.hypot(*(p[0] - out[-1])).round(2))
        out += list(p[1:] if last == n[0] else p); last = n[-1]
    return np.array(out)
def ring(i): p = W[i][2][:-1]; c = p.mean(0); return [round(float(c[0]), 2), round(float(c[1]), 2), round(float(np.hypot(*(p - c).T).mean()), 2)]
tables = {'market': ring(197974389), 'beach': ring(197979144), 'bay': ring(667569434)}; print(tables)
stops = [(project(x, z), t['name']) for x, z, t in nodes if t.get('railway') == 'tram_stop' and re.search('Powell|Hyde|Mason|Jackson|Washington|California|Taylor|Bay|Beach', t.get('name', '')) and not t.get('route_ref')]
def on(p, q):
    a, b = p[:-1], p[1:]; d = b - a; L = np.hypot(*d.T); s0 = np.r_[0, np.cumsum(L)]; t = np.clip(((q - a) * d).sum(1) / np.maximum(L, 1e-6) ** 2, 0, 1); r = np.hypot(*(q - a - d * t[:, None]).T); k = r.argmin(); return r[k], s0[k] + t[k] * L[k]
out = {'tables': tables, 'lines': []}
for name, legs in LEGS.items():
    l = {'name': name, 'legs': []}
    for k, ids in enumerate(legs):
        p = chain(ids, f'{name} {k}'); ends = {'powell-hyde': ('market', 'beach'), 'powell-mason': ('market', 'bay')}.get(name)      # tracks end at the rim of the turntable; the car's middle goes on to its centre
        if ends: p = np.vstack([tables[ends[k]][:2], p, tables[ends[1 - k]][:2]])
        L = np.hypot(*np.diff(p, axis=0).T).sum(); st = []
        for q, n in stops:
            r, s = on(p, np.array(q, float))
            if r < .45: st.append([round(float(s), 1), n])
        st.sort(); l['legs'].append({'pts': [round(float(v), 2) for v in p.ravel()], 'stops': st}); print(name, k, len(p), 'points', round(L), 'm', len(st), 'stops'); print('   ', [(s, n) for s, n in st])
    out['lines'].append(l)
# where two tracks lie closer than two cars are wide: only one car (or cars of one direction) at a time. [name, [[line, leg, from, to, group] ..]]
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point; from shapely.ops import unary_union
R, HALF = {}, 0.5
for i, l in enumerate(out['lines']):
    for k, g in enumerate(l['legs']):
        p = np.array(g['pts']).reshape(-1, 2); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, s[-1], HALF); q = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]; v = np.gradient(q, axis=0); R[i, k] = (t, q, v / np.hypot(*v.T)[:, None], s[-1])
meet = []
for a in R:
    for b in R:
        if a >= b: continue
        d, k = cKDTree(R[b][1]).query(R[a][1]); idx = np.where(d < 2.56)[0]
        for r in np.split(idx, np.where(np.diff(idx) > 12)[0] + 1) if len(idx) else []:
            u, w = (R[a][0][r[0]], R[a][0][r[-1]]), sorted((R[b][0][k[r[0]]], R[b][0][k[r[-1]]])); c = (R[a][2][r] * R[b][2][k[r]]).sum(1).mean(); kind = 'cross' if abs(c) < .5 else 'same' if c > 0 else 'end'
            meet.append((a, b, *map(float, u), *map(float, w), kind))
for m in meet: print('  meet', m)
zones = []
for name, kind, want in (('powell x california', 'cross', lambda a, b: b[0] == 2), ('jackson x mason', 'cross', lambda a, b: b[0] == 1)):
    parts = {}
    for a, b, u0, u1, w0, w1, k in meet:
        if k == kind and want(a, b) and a[0] != 2:
            for q, x0, x1 in ((a, u0, u1), (b, w0, w1)): o = parts.get(q, (1e9, -1e9)); parts[q] = (min(o[0], x0), max(o[1], x1))
    zones.append([name, [[*q, round(x[0] - 1.4, 1), round(x[1] + 1.4, 1), int(q[0] == 2) if 'calif' in name else i] for i, (q, x) in enumerate(parts.items())]])
for a, b, u0, u1, w0, w1, k in meet:
    if k == 'same' and u0 > 50: zones.append(['washington + mason', [[*a, u0 - 1.5, u0 + 6, 0], [*b, w0 - 1.5, w0 + 6, 1]]])
    if k == 'end' and a[0] == 2 and b[0] == 2: zones.append(['tail', [[*a, max(0, u0 - 2) if u0 > 100 else 0, R[a][3] if u0 > 100 else u1 + 2, -1], [*b, 0 if u0 > 100 else w0 - 2, w1 + 2 if u0 > 100 else R[b][3], -1]]])
TURN = 5.6
for name, parts in (('market', [(0, 0), (1, 0), (0, 1), (1, 1)]), ('beach', [(0, 0), (0, 1)]), ('bay', [(1, 0), (1, 1)])):
    away = (lambda q: q[1] == 0) if name == 'market' else (lambda q: q[1] == 1); zones.append(['table ' + name, [[*q, 0, TURN, -1] if away(q) else [*q, R[q][3] - TURN, R[q][3], -1] for q in parts]])
out['zones'] = [[n, [[*map(int, q[:2]), round(float(q[2]), 1), round(float(q[3]), 1), int(q[4])] for q in p]] for n, p in zones]
for z in out['zones']: print('zone', z)
f = os.path.join(ROOT, 'public', 'cablecar', 'lines.json'); json.dump(out, open(f, 'w'), separators=(',', ':')); print(os.path.getsize(f), 'bytes')
# the same tracks once more, straightened, for the cars feature: nobody parks on them (src/features/cablecar/clear.ts)
lean, seen = [], []
for l in out['lines']:
    for q in l['legs']:
        s = LineString(np.array(q['pts']).reshape(-1, 2)).simplify(.08); new = s if not seen else s.difference(unary_union(seen).buffer(.35)); seen.append(s)
        for p in getattr(new, 'geoms', [new]):
            if p.length > 3: lean.append([round(float(c) * 10) for c in np.array(p.coords).ravel()])
# in a bend the ends of a car swing out: where they pass
for l in out['lines']:
    for q in l['legs']:
        s = LineString(np.array(q['pts']).reshape(-1, 2)); run = []; h = 4.61 if l['name'] == 'california' else 4.2; b = 2.55 if h > 4.3 else 2.02
        for at in np.arange(5, s.length - 5, 1.):
            a, c = np.array(s.interpolate(at + b).coords[0]), np.array(s.interpolate(at - b).coords[0]); m, d = (a + c) / 2, (a - c) / np.hypot(*(a - c))
            for e in (0, 1):
                p = m + d * (h - .5) * (1 - 2 * e)
                if s.distance(Point(p)) > .22: run.append((e, at, p))
        for e in (0, 1):
            r = [x for x in run if x[0] == e]
            for g in np.split(np.arange(len(r)), [i for i in range(1, len(r)) if r[i][1] - r[i - 1][1] > 1.5]) if r else []:
                if len(g) > 1: lean.append([round(float(c) * 10) for c in np.array(LineString([r[i][2] for i in g]).simplify(.08).coords).ravel()])
f = os.path.join(ROOT, 'src', 'features', 'cablecar', 'tracks.json'); json.dump(lean, open(f, 'w'), separators=(',', ':')); print(len(lean), 'pieces', os.path.getsize(f), 'bytes')
