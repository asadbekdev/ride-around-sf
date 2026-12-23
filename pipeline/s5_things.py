"""Stage 5: trees, street furniture, parked cars and shared scooters."""
import collections
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from common import *
from s1_read import osm, dem
import s2_streets as S
from s3_ground import stage as _s, aloft, make_covers
from s4_buildings import buildings, road_cells
TREES = ['plane','evergreen','blossom','ginkgo','palm_fan','palm_feather','eucalyptus','cypress','pine','olive','cordyline','redwood']
PROPS = ['signal','stop','lamp','hydrant','bench','postbox','bin','bus_stop','meter','scooter','bike_rack','cabinet','namesign','drinking_water','news']
DICE = {'bit_generator': 'PCG64', 'state': {'state': 88378049154376593350591668133282979517, 'inc': 7937318808080196428804369945471644491}, 'has_uint32': 1, 'uinteger': 2860524440}
def tree_kind(s):
    s = s.lower()
    for k, w in ((4, ('washingtonia', 'trachycarpus', 'brahea', 'livistona', 'chamaerops')), (5, ('phoenix', 'syagrus', 'archontophoenix', 'butia', 'palm')), (10, ('cordyline', 'dracaena', 'yucca')), (11, ('sequoia', 'metasequoia', 'calocedrus')),
        (6, ('eucalyptus', 'corymbia', 'melaleuca', 'agonis')), (7, ('cupressus', 'hesperocyparis', 'cypress')), (8, ('pinus', 'juniperus', 'cedrus', 'araucaria', 'podocarpus', 'afrocarpus', 'pine')), (3, ('ginkgo', 'populus', 'quercus robur')),
        (2, ('prunus', 'pyrus', 'malus', 'crataegus', 'jacaranda', 'magnolia x', 'cercis', 'lagerstroemia', 'robinia')), (9, ('olea', 'maytenus', 'callistemon', 'acacia', 'arbutus', 'leptospermum', 'schinus', 'geijera', 'salix')),
        (0, ('platanus', 'liquidambar', 'ulmus', 'acer', 'tilia', 'fraxinus', 'quercus', 'zelkova', 'celtis', 'gleditsia', 'pistacia'))):
        if any(a in s for a in w): return k
    return 1

class Kerbs:
    """Nearest kerb to a spot, and the direction that leads away from the road."""
    def __init__(s, road):
        a, b = [], []
        for p in getattr(road, 'geoms', [road]):
            for r in [p.exterior, *p.interiors]:
                c = np.asarray(r.coords); c = c[::-1] if r.is_ccw != (r is p.exterior) else c; a.append(c[:-1]); b.append(c[1:])     # road on the left (y-up sense)
        s.a, s.b = np.concatenate(a), np.concatenate(b); s.t = STRtree(shapely.linestrings(np.stack([s.a, s.b], 1)))
    def near(s, p, reach=30):
        i, k, d = (lambda r: (r[0][0], r[0][1], r[1]))(s.t.query_nearest(shapely.points(p), max_distance=reach, return_distance=True, all_matches=False))
        a, b = s.a[k], s.b[k]; v = b - a; L = np.maximum((v ** 2).sum(1), 1e-9); t = np.clip(((p[i] - a) * v).sum(1) / L, 0, 1); q = a + v * t[:, None]; n = np.stack([v[:, 1], -v[:, 0]], 1) / np.sqrt(L)[:, None]
        return i, q, n, ((p[i] - q) * n).sum(1), d     # n leads off the road; signed distance: positive = on the pavement

def cleared():
    """Lots on which no tree of the city's list stands any more: building sites and gas stations, as x_sites.py and x_fuel.py laid them out for the last built city."""
    L = []; f = os.path.join(ROOT, 'public', 'sites', 'sites.json'); g = os.path.join(ROOT, 'public', 'fuel', 'fuel.json')
    if os.path.exists(f): L += [Polygon(np.reshape(b['lot'], (-1, 2))).buffer(0) for b in json.load(open(f))['big']]
    if os.path.exists(g): L += [Polygon(np.reshape(t[1:], (-1, 2)) / 100 + (b['x'], b['z'])) for b in json.load(open(g)) for t in b['t'] if t[0] != 2]
    return [p for p in L if p.is_valid and p.area > .01]
def setbacks(P, E):
    """How far from its end nodes each street leaves the crossing."""
    at = collections.defaultdict(list)
    for k, e in enumerate(E):
        if e['tunnel']: continue
        for n, q in ((e['a'], e['p']), (e['b'], e['p'][::-1])):
            l = np.cumsum(np.r_[0, np.hypot(*np.diff(q, axis=0).T)]); j = min(np.searchsorted(l, 8), len(q) - 1); d = q[j] - q[0]; at[n].append((k, d / (np.hypot(*d) or 1)))
    for n, v in at.items():
        for k, d in v:
            m = 0.
            for k2, d2 in v:
                if k2 == k: continue
                s = abs(d[0] * d2[1] - d[1] * d2[0]); w = max(E[k2]['wl'], E[k2]['wr'])
                if s > .35: m = max(m, min(w / s, 16))
            E[k]['sa' if E[k]['a'] == n else 'sb'] = m
    for e in E: e.setdefault('sa', 0.); e.setdefault('sb', 0.)
    return at

def fresh(P, E, n):
    """The streets of x_today.py, from number n on: they keep back from the others at a crossing; the others stand as they did."""
    keep = [(e['sa'], e['sb']) for e in E[:n]]
    for e in E: e.pop('sa', 0); e.pop('sb', 0)
    setbacks(P, E)
    for e, (a, b) in zip(E, keep): e['sa'], e['sb'] = a, b
def zones(bus, E):
    """Which spots lie in a bus stop: 21 m before the pole to 6.5 m past it, on its side of the street. The same choice of the street and the same rule as in src/features/cars/stops.ts."""
    own = [k for k, e in enumerate(E) if e['foot'] and not e['tunnel'] and e['c'] in (1, 2, 3, 4, 5, 6, 7)]; t = STRtree([LineString(E[k]['p']) for k in own]); Z = []; arcs = collections.defaultdict(list)
    for x, z, yaw in bus:
        f = np.array([np.sin(yaw), np.cos(yaw)]); best = None; top = 9
        for j in t.query(Point(x, z), 'dwithin', 26):
            e, l = E[own[j]], t.geometries[j]; s = l.project(Point(x, z)); a, b = (np.array(l.interpolate(min(max(s + v, 0), l.length)).coords[0]) for v in (-.3, .3)); d = (b - a) / (np.hypot(*(b - a)) or 1); o = (x, z) - np.array(l.interpolate(s).coords[0]); side = d[0] * o[1] - d[1] * o[0]; far = np.hypot(*o); back = far - (e['wr'] if side > 0 else e['wl'])
            if back > top or back < -1 or abs(far - abs(side)) > .5 or side <= 0 and e['ow'] or (f[0] * d[1] - f[1] * d[0]) * (1 if side > 0 else -1) < .8: continue
            top = back; best = (own[j] * 2 + (side <= 0), s, back)
        if best is None or any(abs(s - best[1]) < 30 for s in arcs[best[0]]): continue
        arcs[best[0]].append(best[1]); Z.append((x, z, *f, best[2]))
    Z = np.array(Z); tz = STRtree(shapely.points(Z[:, :2]))
    def inside(p):
        a, b = tz.query(shapely.points(p), 'dwithin', 27); d = p[a] - Z[b, :2]; f = Z[b, 2:4]; out = (d * f).sum(1); along = d[:, 1] * f[:, 0] - d[:, 0] * f[:, 1]; r = np.zeros(len(p), bool); r[a[(out > -.5) & (out < Z[b, 4] + 3.4) & (along > -21) & (along < 6.5)]] = True; return r
    return inside
def at_len(q, l, s):
    j = np.clip(np.searchsorted(l, s, 'right') - 1, 0, len(q) - 2); d = q[j+1] - q[j]; n = np.hypot(*d) or 1; return q[j] + d * ((s - l[j]) / n), d / n

def make():
    rng = np.random.default_rng(11); nodes, _, areas = osm(); P, E, _ = S.graph(); old = [e for e in E if not e['half']]; now = [(e['wl'], e['wr']) for e in E]
    for e in E: e['wl'], e['wr'] = e.get('was', (e['wl'], e['wr']))
    setbacks(P, old); fresh(P, E, len(old)); dealt = [(e.pop('sa'), e.pop('sb')) for e in E]      # as long as each street was when its cars were dealt out (s2_kerbs.py has made some streets narrower since)
    for e, w in zip(E, now): e['wl'], e['wr'] = w
    at = setbacks(P, old); fresh(P, E, len(old)); K = Kerbs(S.road()); B = STRtree([b['g'] for b in buildings() if not b['gone']]); cov = stage('covers', make_covers); land = S.land(); shapely.prepare(land)
    rt = STRtree(road_cells()); on = lambda tree, p, d=0: np.isin(np.arange(len(p)), tree.query(shapely.points(p), 'dwithin', d)[0] if d else tree.query(shapely.points(p), 'intersects')[0])
    # --- trees
    t = [r for r in json.load(gzip.open(os.path.join(RAW, 'trees.json.gz'))) if r.get('latitude') and r.get('planttype', 'Tree') == 'Tree']; p = np.stack(project([float(r['longitude']) for r in t], [float(r['latitude']) for r in t]), 1)
    kind = np.array([tree_kind(r.get('species', '')) for r in t]); size = np.array([min(float(r.get('mapdbh') or 6), 40) for r in t])
    i, q, n, s, d = K.near(p, 14); inb = on(B, p, .8); fix = (s < .5) | inb[i]; p[i[fix]] = q[fix] + n[fix] * .75; ok = ~on(B, p, .5) & ~on(rt, p, .25) & shapely.contains(land, shapely.points(p)); p, kind, size = p[ok], kind[ok], size[ok]
    o = [(project(x, z), tree_kind(g.get('species', '') + g.get('genus', '') + (' pine' if g.get('leaf_type') == 'needleleaved' else ''))) for x, z, g in nodes if g.get('natural') == 'tree']; op = np.array([a for a, _ in o]); ok = ~on(STRtree(shapely.points(p)), op, 4) & ~on(B, op, .5) & ~on(rt, op, .3) & ~on(STRtree([g for _, g, t in areas if aloft(t)]), op)      # the trees of a roof park do not stand under the house
    TP = [p, op[ok]]; TK = [kind, np.array([k for _, k in o])[ok]]; TS = [size, rng.uniform(6, 22, ok.sum())]
    wood = [g for g in cov['wood'] if g.area > 60]; mix = np.array([6, 7, 8, 6, 7, 8, 1, 11, 9])
    bare = STRtree([g for k in ('pitch', 'plaza', 'water', 'sand', 'service') for g in cov[k]]); lead_of = lambda c: mix[((np.floor(c[:, 0] / 70 + np.sin(c[:, 1] / 90)) * 73856093 + np.floor(c[:, 1] / 70 + np.sin(c[:, 0] / 80)) * 19349663).astype(np.int64) % 9)]
    for g in wood:
        m = int(g.area / 48); x0, z0, x1, z1 = g.bounds; c = rng.uniform((x0, z0), (x1, z1), (int(m * (x1-x0) * (z1-z0) / g.area) + 1, 2)); c = c[shapely.contains_xy(g, c)]
        if len(c): c = c[~on(B, c, 1.5) & ~on(rt, c, 2.2) & ~on(bare, c, .8)]
        if len(c): TP.append(c); TK.append(np.where(rng.random(len(c)) < .6, lead_of(c), mix[rng.integers(0, 9, len(c))])); TS.append(rng.uniform(8, 30, len(c)))
    TP, TK, TS = np.concatenate(TP), np.concatenate(TK), np.concatenate(TS); path = STRtree(cov['path']); over = STRtree([LineString(e['p']).buffer(max(e['wl'], e['wr']) + 1.2, cap_style='flat') for e in E if e['bridge'] and not e['tunnel']]); ok = ~on(path, TP, .3) & ~on(over, TP);      # nor through a deck
    if len(ls := cleared()): lots = on(STRtree(ls), TP, .3); ok &= ~lots; print('trees on building sites and gas stations, taken away', int(lots.sum()))
    TP, TK, TS = TP[ok], TK[ok], TS[ok]; print('trees', len(TP), collections.Counter(TREES[k] for k in TK))
    # --- signs and signals: one for every way into a crossing
    pr = []; add = lambda k, x, z, yaw, v=0: pr.append((k, x, z, yaw, v)); xy = lambda f: np.array([project(x, z) for x, z, g in nodes if f(g)])
    sig, stp = STRtree(shapely.points(xy(lambda g: g.get('highway') == 'traffic_signals'))), STRtree(shapely.points(xy(lambda g: g.get('highway') == 'stop'))); deg = np.array([len({k for k, _ in at.get(n, [])}) for n in range(len(P))]); ctl = np.zeros(len(P), np.uint8)
    pp = shapely.points(P); ctl[np.unique(stp.query(pp, 'dwithin', 16)[0])] = 1; ctl[np.unique(sig.query(pp, 'dwithin', 16)[0])] = 2; ctl[deg < 3] = 0; busy = []
    for k, e in enumerate(E):
        if e['bridge'] or e['tunnel'] or e['c'] in (0, 13) or e['half']: continue
        l = np.cumsum(np.r_[0, np.hypot(*np.diff(e['p'], axis=0).T)])
        for end in (1, 0):       # coming to b along the line, and to a against it
            if end == 0 and e['ow']: continue
            c = ctl[e['b'] if end else e['a']]
            if not c: continue
            sb = (e['sb'] if end else e['sa']) + 2.6; 
            if sb > l[-1] - 2: continue
            q, d = at_len(e['p'], l, l[-1] - sb if end else sb); d = d if end else -d; w = e['wr'] if end else e['wl']; r = np.array([-d[1], d[0]]); s = q + r * (w + .65); add(0 if c == 2 else 1, s[0], s[1], np.arctan2(d[0], d[1])); busy.append(s)
            if c == 2: f = (P[e['b']] if end else P[e['a']]) + d * (sb - .6) + r * (w + .65); add(0, f[0], f[1], np.arctan2(d[0], d[1]), 1)
    # --- things the map knows, set on the pavement
    for k, f in ((3, lambda g: g.get('emergency') == 'fire_hydrant'), (4, lambda g: g.get('amenity') == 'bench'), (5, lambda g: g.get('amenity') == 'post_box'), (6, lambda g: g.get('amenity') == 'waste_basket'), (7, lambda g: g.get('highway') == 'bus_stop'), (10, lambda g: g.get('amenity') == 'bicycle_parking'), (11, lambda g: g.get('man_made') == 'street_cabinet'), (13, lambda g: g.get('amenity') == 'drinking_water')):
        p = xy(f); i, q, n, s, d = K.near(p, 9); yaw = rng.uniform(0, 6.28, len(p)); yaw[i] = np.arctan2(-n[:, 0], -n[:, 1]); mv = (s < .55) | (np.isin(i, np.flatnonzero(on(B, p, .3)))); p[i[mv]] = q[mv] + n[mv] * (.8 if k != 7 else 1.3); keep = ~on(B, p, .15) & ~on(rt, p)
        for a, y in zip(p[keep], yaw[keep]): add(k, a[0], a[1], y)
    # --- lamps, cars at the kerb, hydrants where the map has none
    hyd = [(x, z) for k, x, z, *_ in pr if k == 3]; cars = []; keepoff = STRtree(shapely.points(np.array(hyd + [(x, z) for k, x, z, *_ in pr if k == 7])))
    # garages' drives, from the last built city (x_drives.mjs): nobody parks in front of them
    dv = np.fromfile(f, np.float32).reshape(-1, 3) if os.path.exists(f := os.path.join(RAW, 'drives.bin')) else np.zeros((0, 3), np.float32); vt = STRtree(shapely.points(dv[:, :2].astype(float)))
    rng.bit_generator.state = DICE       # where the dice stood in the city of December 21: whatever changes in the parks, the cars at the kerb are dealt as they were
    for ke, e in enumerate(E):
        if e['bridge'] or e['tunnel'] or e['c'] in (0, 1, 8, 13) or e['half'] and not e['name'].endswith(('Kennedy Promenade', 'Dunes')): continue      # of the streets without cars only these have lamps
        rows = lambda wl, wr, spare: [g for g in (1, -1) if e['ow'] or (wr if g > 0 else wl) >= 3.9][:2 if spare >= 3.8 else 1 if spare >= 1.9 else 0]      # the same rule as graph.kerb(): half a street of 2 m is a lane, not a place to park
        q = e['p']; l = np.cumsum(np.r_[0, np.hypot(*np.diff(q, axis=0).T)]); L = l[-1]; a, b = e['sa'] + 5.5, L - e['sb'] - 5.5; spare = e['wl'] + e['wr'] - e['lanes'] * 3.0 - (1.7 if e['bike'] else 0) - (3 if e['rail'] == 1 and e['lanes'] < 3 else 0)
        if b - a > 8 and 'Golden Gate Bridge' not in e['name']:
            for s, side in zip(np.arange(a + 6, b, 34), range(99)):
                c, d = at_len(q, l, s); r = np.array([-d[1], d[0]]); sg = 1 if (side + int(q[0][0])) % 2 else -1; w = e['wr'] if sg > 0 else e['wl']; c = c + r * sg * (w + .6); add(2, c[0], c[1], np.arctan2(-r[0] * sg, -r[1] * sg), int(e['c'] in (2, 3)))
        # the dice fall as they did before s2_kerbs.py moved the kerbs: the same cars, nearer to the middle, and a row less where there is no room for it any more
        l0, r0 = e.get('was', (e['wl'], e['wr'])); room = rows(e['wl'], e['wr'], spare) if b - a > 8 else []; a, b = dealt[ke][0] + 5.5, L - dealt[ke][1] - 5.5
        if b - a > 8 and 'Golden Gate Bridge' not in e['name']:
            dealt_ = rows(l0, r0, spare + l0 + r0 - e['wl'] - e['wr'])
            for sg in dealt_ + [g for g in room if g not in dealt_]:
                die = rng if sg in dealt_ else np.random.default_rng([ke, sg + 1])      # a row that has room only now
                w, w0 = (e['wr'], r0) if sg > 0 else (e['wl'], l0); s = a + die.uniform(1.5, 4); line = LineString(q); shut = []
                for v in vt.query(line, 'dwithin', w0 + 1.5) if len(dv) else ():
                    t = line.project(vt.geometries[v]); c, d = at_len(q, l, t); m = ((dv[v, 1] - c[1]) * d[0] - (dv[v, 0] - c[0]) * d[1]) * sg
                    if min(abs(m - w), abs(m - w0)) < 1.6: shut.append((t - dv[v, 2] - 2.35, t + dv[v, 2] + 2.35))
                shut.sort(); u = 0
                while s < b - 2.5:
                    while u < len(shut) and shut[u][1] <= s: u += 1
                    if u < len(shut) and shut[u][0] < s: s = shut[u][1] + die.uniform(.01, .3); continue
                    if die.random() < .76:
                        c, d = at_len(q, l, s); r = np.array([-d[1], d[0]]); h = d if sg > 0 or e['ow'] else -d; c = c + r * sg * (w - 1.08 + die.normal(0, .06)); cars.append((c[0], c[1], np.arctan2(h[0], h[1]) + die.normal(0, .012), die.integers(256), ke if sg in room else -1, r[0] * sg, r[1] * sg))
                    s += die.uniform(5.5, 6.4) + (3.2 if die.random() < .16 else 0)
    cars = np.array(cars); cars = cars[cars[:, 4] >= 0]; ok = ~on(keepoff, cars[:, :2], 3.6) & on(rt, cars[:, :2]) & ~on(rt, cars[:, :2] + cars[:, 5:7] * 1.5) & ~on(STRtree(shapely.points(cars[:, :2])), cars[:, :2] + 1e5)
    # no car stands where another street, or the other half of a divided one, has its lane
    nr = [k for k, e in enumerate(E) if not (e['bridge'] or e['tunnel']) and e['c'] != 0]; lt = STRtree([LineString(E[k]['p']) for k in nr]); ci, li = lt.query(shapely.points(cars[:, :2]), 'dwithin', 6.); own = cars[:, 4].astype(int)
    for c, j in zip(ci, li):
        k = nr[j]; e = E[k]
        if k == own[c] or {e['a'], e['b']} & {E[own[c]]['a'], E[own[c]]['b']} and e['name'] == E[own[c]]['name'] and e['ow'] == E[own[c]]['ow']: continue
        l = lt.geometries[j]; t = l.project(Point(*cars[c, :2])); a0, b0 = l.interpolate(max(0, t - .5)), l.interpolate(min(l.length, t + .5)); f = (b0.x - a0.x, b0.y - a0.y); o = cars[c, :2] - np.array(l.interpolate(t).coords[0]); right = -f[1] * o[0] + f[0] * o[1] > 0; w = e['wr'] if right else e['wl']
        if np.hypot(*o) < (1.6 + max(-.6, min(.45 * w, w - 2.8)) if right or not e['ow'] else 1.9): ok[c] = False
    # and none on the track of a cable car (the same rule as src/features/cablecar/clear.ts)
    if os.path.exists(f := os.path.join(os.path.dirname(os.path.abspath(__file__)), '../src/features/cablecar/tracks.json')): tk = STRtree([LineString(np.reshape(t, (-1, 2)) / 10) for t in json.load(open(f))]); h = np.stack([np.sin(cars[:, 2]), np.cos(cars[:, 2])], 1) * 1.9; ok &= ~on(tk, cars[:, :2], 2.6) & ~on(tk, cars[:, :2] + h, 2.25) & ~on(tk, cars[:, :2] - h, 2.25)
    # nor on a streetcar's (the same rule as src/features/streetcar/clear.ts), nor in a bus stop, nor where no car may drive: Market Street. All this after the dice are thrown: the other cars stay where they were
    if os.path.exists(f := os.path.join(os.path.dirname(os.path.abspath(__file__)), '../src/features/streetcar/tracks.json')): tk = STRtree([LineString(np.reshape(t, (-1, 2)) / 10) for t in json.load(open(f))]); h = np.stack([np.sin(cars[:, 2]), np.cos(cars[:, 2])], 1) * 1.9; ok &= ~on(tk, cars[:, :2], 2.42) & ~on(tk, cars[:, :2] + h, 2.42) & ~on(tk, cars[:, :2] - h, 2.42)
    was = int(ok.sum()); ok &= ~zones([(x, z, yaw) for k, x, z, yaw, _ in pr if k == 7], E)(cars[:, :2]); print('parked in bus stops, taken away', was - int(ok.sum())); shut = np.array([e['shut'] or e['c'] == 12 for e in E]); ok &= ~shut[cars[:, 4].astype(int)]
    # the whole car on the road, and no wall within 60 cm of it
    f = np.stack([np.sin(cars[:, 2]), np.cos(cars[:, 2])], 1); box_ = lambda l, w: shapely.polygons(np.stack([cars[:, :2] + f * l * i + np.stack([f[:, 1], -f[:, 0]], 1) * w * j for i, j in ((.5, .5), (.5, -.5), (-.5, -.5), (-.5, .5))], 1)); wall = STRtree([b['g'] for b in buildings() if not b['gone'] and b['mn'] < 3]); hug = np.zeros(len(cars), bool); hug[wall.query(box_(4.6, 1.9), 'dwithin', .6)[0]] = True; out = np.zeros(len(cars), bool); out[K.t.query(box_(4., 1.5), 'intersects')[0]] = True; print('parked at a wall or over a kerb, taken away', int((ok & (hug | out)).sum())); ok &= ~hug & ~out
    # two streets may have put cars on the same spot
    ct = STRtree(shapely.points(cars[:, :2])); a, b = ct.query(shapely.points(cars[:, :2]), 'dwithin', 4.4); ok[np.maximum(a, b)[a != b]] = False; cars = cars[ok]; sb = STRtree(shapely.points(np.array(busy))); cars = cars[~on(sb, cars[:, :2], 3.2)]; cars = cars[np.hypot(cars[:, 0] - 2540, cars[:, 1] + 2450) > 15]     # the last: a free view where every ride begins (START in features/journey)
    # --- shared scooters, set out by rule and by chance (no operator's data): in small rows at the kerb by shops, bus stops, bicycle racks and corners, more of them where the city is busy
    r9 = np.random.default_rng(99); from s3_ground import city; sf = city().buffer(-60); shapely.prepare(sf); shop = np.array([(b['g'].centroid.x, b['g'].centroid.y) for b in buildings() if b['trade'] > 0 and not b['gone']]); stop = np.array([(x, z) for k, x, z, *_ in pr if k == 7]); rack = np.array([(x, z) for k, x, z, *_ in pr if k == 10]); corner = P[deg >= 3]
    A = np.concatenate([a[shapely.contains_xy(sf, a)] for a in (shop, stop, rack, corner)]); busy9 = np.bincount(STRtree(shapely.points(shop)).query(shapely.points(A), 'dwithin', 160)[0], minlength=len(A)); w9 = .25 + np.minimum(busy9, 40) / 10; pick = A[r9.choice(len(A), 1150, replace=False, p=w9 / w9.sum())] + r9.normal(0, 7, (1150, 2)); i, q, n, s, d = K.near(pick, 26)
    for a, m in zip(q, n):
        t9 = np.array([-m[1], m[0]]); y9 = np.arctan2(m[0], m[1]) + r9.normal(0, .15); far9 = r9.uniform(.55, .9)
        for j in range(1 + min(int(r9.geometric(.5)) - 1, 5)):
            c = a + m * far9 + t9 * (j * .62 + r9.normal(0, .04)); c1 = c[None]
            if not on(B, c1, .4)[0] and not on(rt, c1, .2)[0]: add(9, c[0], c[1], y9 + r9.normal(0, .09))
    # nothing stands in the road, in a wall or in another thing. Signals, stops and lamps at skewed crossings go back to the kerb
    pr = np.array(pr); f = np.flatnonzero((pr[:, 0] < 3) & on(rt, pr[:, 1:3])); p = pr[f, 1:3].copy(); i, q, n, s, d = K.near(p, 16); p[i] = q + n * .65; lost = on(rt, p); pr[f, 1:3] = p; pr = np.delete(pr, f[lost], 0); print('moved out of the road', len(f), 'dropped', int(lost.sum())); xz = pr[:, 1:3]; bad = on(B, xz, .1); a, b = STRtree(shapely.points(xz)).query(shapely.points(xz), 'dwithin', .55); bad[np.maximum(a, b)[a != b]] = True; pr = pr[~bad]; near = on(STRtree(shapely.points(pr[:, 1:3])), TP, .7); TP, TK, TS = TP[~near], TK[~near], TS[~near]
    print('cars', len(cars), 'props', {PROPS[int(k)]: v for k, v in collections.Counter(pr[:, 0]).items()}); return dict(trees=(TP, TK, TS), props=pr, cars=cars, ctl=ctl, setb=[(e['sa'], e['sb']) for e in E])
things = lambda: stage('things', make)
if __name__ == '__main__': things()
