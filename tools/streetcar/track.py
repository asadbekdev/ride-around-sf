"""The F line as the map has it -> public/streetcar/line.json. The ground feature paints its rails, and furniture hangs its wires, from the same ways, so what follows this line stands on the painted track and under the wire.
  .venv/bin/python tools/streetcar/track.py          (needs raw/stage/osm.pkl and raw/sf.osm.pbf; after every new map)
One closed ring: 17th & Castro - Market St - the Embarcadero - Jefferson St - Jones - Beach St - the Embarcadero - Market St - Noe - 17th.
stops: [metre where the nose stands, name, island 0/1, metres from the middle of the track to where people wait, metres of platform behind the nose]."""
import json, os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pipeline'))
from common import *
import osmium
OUTBOUND, INBOUND = 2007934, 2007933          # the two route relations: to the Castro, to the Wharf
nodes, ways, areas = pickle.load(open(os.path.join(STAGE, 'osm.pkl'), 'rb')); W = {w[0]: w for w in ways}; rel, want = {}, set()
class Routes(osmium.SimpleHandler):
    def relation(s, r):
        if r.id in (OUTBOUND, INBOUND): rel[r.id] = [(m.type, m.ref, m.role) for m in r.members]; want.update(m.ref for m in r.members if m.type == 'n')
class Places(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.at = {}
    def node(s, n):
        if n.id in want: s.at[n.id] = (np.array(project(n.location.lon, n.location.lat), float), dict(n.tags))
Routes().apply_file(os.path.join(RAW, 'sf.osm.pbf')); P = Places(); P.apply_file(os.path.join(RAW, 'sf.osm.pbf'))
pts, seen = [], set()
for r in (INBOUND, OUTBOUND):
    for t, i, role in rel[r]:
        if t != 'w' or role: continue
        p, ids = W[i][2], W[i][1]
        if i in seen: continue                        # the ends of the two routes overlap
        assert not pts or np.hypot(*(p[0] - pts[-1])) < .05, ('gap before', i)
        seen.add(i); pts += list(p if not pts else p[1:])
p = np.array(pts); assert np.hypot(*(p[0] - p[-1])) < .05, 'the ring does not close'
a, d = p[:-1], np.diff(p, axis=0); L = np.hypot(*d.T); s0 = np.r_[0, np.cumsum(L)]; total = s0[-1]
def on(q, lo=0., hi=1e9):
    """Nearest metre of the ring between lo and hi, distance, side (right of the way > 0)."""
    t = np.clip(((q - a) * d).sum(1) / np.maximum(L, 1e-6) ** 2, 0, 1); v = q - a - d * t[:, None]; r = np.hypot(*v.T); s = s0[:-1] + t * L; r = np.where((s >= lo) & (s <= hi), r, 1e9); k = r.argmin(); side = (d[k][0] * v[k][1] - d[k][1] * v[k][0]) / max(L[k], 1e-6); return s[k], r[k], side
stops = []; half = sum(np.hypot(*np.diff(W[i][2], axis=0).T).sum() for t, i, role in rel[INBOUND] if t == 'w' and not role)
for r, lo, hi in ((INBOUND, 0, half), (OUTBOUND, half - 5, total)):
    m = rel[r]
    for (t, i, role), (t2, i2, _) in zip(m, m[1:]):
        if t != 'n' or role != 'stop' or P.at[i][1].get('railway') != 'tram_stop': continue
        s, off, _ = on(P.at[i][0], lo, hi)
        if off > .5: continue          # the last stop of a route is the first of the other
        name = P.at[i][1]['name']
        if t2 == 'w': q = [on(v, s - 60, s + 12) for v in W[i2][2]]; end = max(v[0] for v in q); long = end - min(v[0] for v in q); far = np.mean([v[2] for v in q]); island = 1; s = min(s, end - .4) if long > 3 else s
        else: far = on(P.at[i2][0], s - 30, s + 30)[2]; island = 0; long = 0
        if any(abs(s - x[0]) < 40 for x in stops) or total - s < 1: continue        # each end of the line is in both routes
        stops.append([round(float(s), 1), name, island, round(float(far), 2), round(float(long), 1)])
stops.sort()
near = [(i, j) for i in range(0)]
from scipy.spatial import cKDTree
t = np.arange(0, total, 1.); q = np.c_[np.interp(t, s0, p[:, 0]), np.interp(t, s0, p[:, 1])]; tree = cKDTree(q); close = 1e9
for i, l in enumerate(tree.query_ball_point(q, 6.)):
    for j in l:
        if min(abs(i - j), len(t) - abs(i - j)) > 40: g = np.hypot(*(q[i] - q[j])); close = min(close, g); near += [(i, j, round(g, 2))] if g < 2.75 else []
print('ring', round(total), 'm', len(p), 'points,', len(stops), 'stops; the two tracks come as close as', round(close, 2), 'm;', near[:12], len(near))
for s in stops: print('  ', s)
f = os.path.join(ROOT, 'public', 'streetcar', 'line.json'); json.dump({'pts': [round(float(v), 2) for v in p[:-1].ravel()], 'stops': stops}, open(f, 'w'), separators=(',', ':')); print(os.path.getsize(f), 'bytes')
# ---- where two cars would touch: the crossing at Noe Street, and tight curves side by side, where the tails swing out
def zones(pts, half=7.2, wide=2.74, truck=3.47):
    """Pairs of stretches [a, b, c, d]: while a car's middle is within a..b, no other car's may be within c..d."""
    import shapely; from scipy.spatial import cKDTree
    p = np.array(pts, float).reshape(-1, 2); p = np.vstack([p, p[:1]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; L = s[-1]; n = int(L); step = L / n
    at = lambda q: np.stack([np.interp(q % L, s, p[:, k]) for k in (0, 1)], -1); w = np.exp(-(np.arange(-3, 3.1, .5) / 1.3) ** 2 / 2); w /= w.sum(); i = np.arange(n) * step; m = sum(k * at(i + o) for k, o in zip(w, np.arange(-3, 3.1, .5)))
    ring = lambda q: np.stack([np.interp(q % n, np.arange(n + 1), np.r_[m[:, k], m[0, k]]) for k in (0, 1)], -1); f, r = ring(np.arange(n) + truck / step), ring(np.arange(n) - truck / step); c = (f + r) / 2; d = f - r; d /= np.hypot(*d.T)[:, None]; e = np.c_[-d[:, 1], d[:, 0]]
    box = shapely.polygons(np.stack([c + d * half * a + e * wide / 2 * b for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))], 1)); pairs = cKDTree(c).query_pairs(15, output_type='ndarray'); g = np.abs(pairs[:, 0] - pairs[:, 1]); g = np.minimum(g, n - g); pairs = pairs[g > 45]; pairs = pairs[shapely.intersects(box[pairs[:, 0]], box[pairs[:, 1]])]; out = []
    for a, b in pairs[np.argsort(pairs[:, 0])]:
        for z in out:
            if z[0] - 4 <= a <= z[1] + 4 and z[2] - 6 <= b <= z[3] + 6: z[0], z[1], z[2], z[3] = min(z[0], a), max(z[1], a), min(z[2], b), max(z[3], b); break
        else: out.append([a, a, b, b])
    out = [z for z in out if not any(y is not z and y[0] <= z[0] and y[1] >= z[1] and y[2] <= z[2] and y[3] >= z[3] for y in out)]
    return [[round(float(v) * step + o, 1) for v, o in zip(z, (-1, 1, -1, 1))] for z in out]
out = json.load(open(f)); out['zones'] = zones(out['pts']); json.dump(out, open(f, 'w'), separators=(',', ':')); print('zones', out['zones'], os.path.getsize(f), 'bytes')
# ---- for src/features/streetcar/clear.ts: the track again, coarse, in decimetres, so that nobody parks on it
import shapely
q = np.array(out['pts']).reshape(-1, 2); q = np.vstack([q, q[:1]]); t = [np.round(np.array(shapely.LineString(q[i:i + 60]).simplify(.12).coords) * 10).astype(int).ravel().tolist() for i in range(0, len(q) - 1, 59)]
f = os.path.join(ROOT, 'src', 'features', 'streetcar', 'tracks.json'); json.dump(t, open(f, 'w'), separators=(',', ':')); print('tracks.json', os.path.getsize(f), 'bytes')
