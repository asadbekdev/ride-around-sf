"""Stage 2: land, parcels, the street graph with measured widths, the road surface, bridges."""
import collections, re
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Polygon, box, Point
from shapely.ops import polygonize, substring, unary_union
from common import *
from s1_read import osm, dem, H_at
import s2_kerbs
BOX = box(I0*T, J0*T, I1*T, J1*T)
CLS = ['motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street','busway','service','cycleway','path','pedestrian','motorway_link']
DRIVE = {'trunk':1,'primary':2,'secondary':3,'tertiary':4,'residential':5,'unclassified':6,'living_street':7,'busway':8,'motorway':0,'motorway_link':13,'trunk_link':13,'primary_link':3,'secondary_link':4,'tertiary_link':5,'residential_link':5,'closed':12,'alley':9}      # the last two: x_today.py
num = lambda s, d: float(m.group()) if s and (m := re.search(r'\d+(\.\d+)?', s)) else d

def make_land():
    _, ways, _ = osm()
    coast = [LineString(w[2]) for w in ways if w[3].get('natural') == 'coastline']
    lines = unary_union([l.intersection(BOX) for l in coast] + [BOX.exterior])
    faces = list(polygonize(lines)); tree = STRtree(faces); score = collections.Counter()
    for l in coast:   # land lies to the left of a coastline way; z grows southward, so left of (dx,dz) is (dz,-dx)
        c = np.asarray(l.coords); a, b = c[:-1], c[1:]; d = b - a; n = np.hypot(*d.T); ok = n > .5; m = (a + b)[ok] / 2; d = d[ok] / n[ok, None]
        p = shapely.points(m + np.stack([d[:, 1], -d[:, 0]], 1) * .3); q = shapely.points(m - np.stack([d[:, 1], -d[:, 0]], 1) * .3)
        for i in tree.query(p, 'intersects')[1]: score[i] += 1
        for i in tree.query(q, 'intersects')[1]: score[i] -= 1
    land = unary_union([f for i, f in enumerate(faces) if score[i] > 0]); print('land km2', land.area / 1e6, 'faces', len(faces)); return land

def make_parcels():
    seen, out = set(), []
    for r in json.load(gzip.open(os.path.join(RAW, 'parcels.json.gz'))):
        if not r.get('shape') or r['mapblklot'] in seen: continue
        seen.add(r['mapblklot'])
        for ring in r['shape']['coordinates']:
            x, z = project(*np.array(ring[0]).T[:2]); p = Polygon(np.stack([x, z], 1))
            if not p.is_valid: p = shapely.make_valid(p)
            if p.area > 5: out.append((r['blklot'], p, r.get('zoning_code', '')))
    print('parcels', len(out)); return out

def solid(areas):
    """Outlines of what stands on the ground: a street may not be wider than the houses leave it."""
    return [g for _, g, t in areas if t.get('building', 'no') not in ('no', 'roof', 'carport') and g.area > 12 and t.get('location') != 'underground' and not str(t.get('layer', '')).startswith('-') and num(t.get('min_height'), 0) < 3 and not num(t.get('building:min_level'), 0)]

def fit(e, E, old, deg):
    """Width of a street of x_today.py. So narrow, or with so many lanes, that by the rule of graph.kerb() nobody parks there. An end without a joint stops at the kerb of the street it comes to."""
    e['wl'] = e['wr'] = e['half']; e['sw'] = 2.4 if e['c'] == 12 else 1.2; e['bike'] = int(e['c'] == 12 and e['wheels'])
    while 2 * e['half'] - e['lanes'] * 3 - 1.7 * e['bike'] >= 1.85: e['lanes'] += 1
    l = LineString(e['p']); cut = [0., 0.]
    for k, n in enumerate((e['a'], e['b'])):
        if deg[n] > 1: continue
        at = Point(e['p'][-k]); near = shapely.unary_union([o.buffer(max(f['wl'], f['wr']) - .4) for o, f in zip(old, E) if o.distance(at) < 1])
        while not near.is_empty and cut[k] < l.length * .4 and near.contains(l.interpolate(l.length - cut[k] if k else cut[k])): cut[k] += .25
    l = substring(l, cut[0], l.length - cut[1]); e['p'] = np.asarray(l.coords); e['len'] = l.length

def make_graph():
    nodes, ways, areas = osm(); parcels = stage('parcels', make_parcels)
    use = collections.Counter(); W = []
    for id, ids, pts, t in ways:
        h = t.get('highway')
        if h not in DRIVE or t.get('area') == 'yes': continue
        W.append((ids, pts, t, DRIVE[h]))
        for i in ids: use[i] += 1
        use[ids[0]] += 1; use[ids[-1]] += 1
    E = []; N = {}
    def node(i, p):
        if i not in N: N[i] = (len(N), p)
        return N[i][0]
    for ids, pts, t, c in W:
        s = 0
        for k in range(1, len(ids)):
            if use[ids[k]] > 1 or k == len(ids) - 1:
                P = pts[s:k+1]
                if np.hypot(*(P[1:] - P[:-1]).T).sum() > .5:
                    ow = {'yes': 1, '1': 1, '-1': -1}.get(t.get('oneway'), 1 if c == 0 or t.get('junction') == 'roundabout' else 0)
                    if ow == -1: P = P[::-1]
                    a, b = (ids[s], ids[k]) if ow != -1 else (ids[k], ids[s])
                    lanes = num(t.get('lanes'), {0: 4, 1: 3, 2: 4, 3: 3, 13: 1}.get(c, 2) / (2 if ow and c in (2, 3) else 1))
                    cy = {v for k2, v in t.items() if k2.startswith('cycleway') and ':' not in k2[9:].replace(':right', '').replace(':left', '').replace(':both', '')}
                    bike = 2 if cy & {'track', 'separate'} else 1 if cy & {'lane'} else 0
                    lay = num(t.get('layer'), 0) * (-1 if t.get('layer', '').startswith('-') else 1); up = c == 8 and lay > 0 and t.get('bridge', 'no') in ('no', '')      # the bus deck on the second floor of the Transit Center: not a street
                    E.append(dict(a=node(a, P[0]), b=node(b, P[-1]), p=np.asarray(P), name=t.get('name', ''), c=c, ow=abs(ow), lanes=max(1, lanes), bike=bike,
                        bridge=t.get('bridge', 'no') not in ('no', ''), tunnel=up or t.get('tunnel', 'no') not in ('no', 'building_passage'), layer=lay, foot=t.get('bicycle') != 'no' and c not in (0, 13) and not up, under=t.get('tunnel') == 'building_passage' or t.get('covered', 'no') != 'no',
                        half=num(t.get('half'), 0), wheels=t.get('wheels') != 'no', shut=t.get('motor_vehicle') == 'no' or t.get('name') == 'Market Street' and t.get('motor_vehicle') == 'destination', slow=t.get('highway') == 'residential' and t.get('motor_vehicle') == 'destination'))      # half: known width, streets of x_today.py; wheels: bicycles go there; shut: nobody parks there
                s = k
    # measure how far the parcels stand from the centre line on both sides, and any parallel street in between
    pt = STRtree([p for _, p, _ in parcels]); old = [LineString(e['p']) for e in E if not e['half']]; lt = STRtree(old); rays, who = [], []      # those of x_today.py come last and do not push the others aside
    for i, e in enumerate(E):
        l = LineString(e['p']); n = max(1, int(l.length // 12)); e['len'] = l.length
        if e['half']: continue
        for k in range(n):
            d = l.length * (k + .5) / n; a, b = l.interpolate(max(0, d - 1)), l.interpolate(min(l.length, d + 1)); dx, dz = b.x - a.x, b.y - a.y; q = np.hypot(dx, dz) or 1; dx /= q; dz /= q; m = l.interpolate(d)
            for side, (nx, nz) in enumerate(((dz, -dx), (-dz, dx))): rays.append(LineString([(m.x, m.y), (m.x + nx * 32, m.y + nz * 32)])); who.append((i, side))   # side 0 = left of travel
    R = np.array(rays, object); print('rays', len(R))
    def first(tree, geoms, skip=None):
        r, g = tree.query(R, 'intersects')
        if skip is not None: k = np.array([skip(who[a][0], b) for a, b in zip(r, g)]); r, g = r[k], g[k]
        d = shapely.distance(shapely.get_point(R[r], 0), shapely.intersection(R[r], np.array(geoms, object)[g])); o = np.full(len(R), np.inf); np.minimum.at(o, r, d); return o
    dp = first(pt, [p for _, p, _ in parcels]); share = lambda i, j: i != j and not ({E[i]['a'], E[i]['b']} & {E[j]['a'], E[j]['b']}) and E[i]['bridge'] == E[j]['bridge'] and not E[j]['tunnel']
    dl = first(lt, old, share); acc = collections.defaultdict(list)
    hs = solid(areas); dh = first(STRtree(hs), hs); dh[dh < 1] = np.inf       # nearer than that: the street runs through the house
    for (i, s), a, b, c in zip(who, dp, dl, dh): acc[i, s].append((a, b, c))
    deg = collections.Counter(n for e in E for n in (e['a'], e['b']))
    xs, ys = [6, 9, 12, 15, 18, 21, 25, 30, 38, 60], [.9, 1.4, 2.1, 3.0, 3.9, 4.5, 4.9, 5.2, 6.5, 6.5]; lotline = np.full((len(E), 2), np.nan); pave = np.zeros(len(E)); cap = np.zeros(len(E))
    for i, e in enumerate(E):
        if e['half']: fit(e, E, old, deg); continue
        lane = (e['lanes'] * 3.3 + (0 if e['c'] in (0, 1, 13) else (4.4 if not e['ow'] else 2.4)) + (1.8 if e['bike'] else 0)) / 2; half = []; row = []
        for s in (0, 1):
            v = np.array(acc[i, s]); a = v[:, 0]; a = a[(a > 1.2)]; row.append(np.median(a) if len(a) >= max(1, len(v) * .4) else np.inf); half.append(np.median(v[:, 1]))
        tot = sum(r if np.isfinite(r) and r < 31 else lane + 3.5 for r in row); sw = np.interp(tot, xs, ys); w = []
        for s in (0, 1):
            if e['bridge'] or e['c'] in (0, 13): x = lane + .6
            elif half[s] < row[s] and half[s] < 31: x = min(lane, half[s] - .8)             # a parallel carriageway: leave a median
            elif np.isfinite(row[s]) and row[s] < 31: x = min(row[s] - sw, lane * 1.9 + 2); lotline[i, s] = row[s]
            else: x = lane
            wall = np.percentile(np.minimum(np.array(acc[i, s])[:, 2], 99), 12, method='lower') - .5 if not e['bridge'] and not e['under'] else 99
            w.append(float(np.clip(min(x, max(wall, 1.6)), 1.6 if wall < x else 2.0, 17)))
        chord = np.hypot(*(e['p'][-1] - e['p'][0]))
        if e['name'] == 'Lombard Street' and e['len'] > chord * 1.03 and e['ow'] and e['c'] == 5 or 1.12 * chord < e['len'] < 300 and e['c'] == 5 and chord > 20 and e['ow']: w = [min(w[0], 2.4), min(w[1], 2.4)]
        if max(w) <= 2.4: lotline[i] = np.nan      # Lombard Street and its like
        e['wl'], e['wr'], e['sw'] = w[0], w[1], float(sw); pave[i] = sw; cap[i] = lane * 1.9 + 2
    # rails in the street: 1 light rail / streetcar, 2 cable car
    rail = [(LineString(p), 2 if (t.get('cable_car') or 'cable' in (t.get('name', '') + t.get('operator', '') + t.get('note', '')).lower() or t.get('gauge') == '1067') else 1) for _, _, p, t in ways if t.get('railway') in ('tram', 'light_rail') and t.get('tunnel', 'no') == 'no']
    rt = STRtree([r for r, _ in rail]); mids = shapely.points([LineString(e['p']).interpolate(.5, normalized=True).coords[0] for e in E])
    for e in E: e['rail'] = 0
    for i, j in zip(*rt.query(mids, 'dwithin', 5)): E[i]['rail'] = max(E[i]['rail'], rail[j][1])
    with open(os.path.join(STAGE, 'drift.pkl'), 'wb') as f: pickle.dump(s2_kerbs.settle(E, hs, [p for _, p, _ in parcels], lotline, pave, cap, [r for r, _ in rail]), f)      # s3_ground.py moves the yards by it
    for e in E:
        if e['slow']: e['c'] = 6      # Slow Streets: residents only. Fewer and slower cars (features/cars), the wires stay
    P = np.zeros((len(N), 2)); 
    for k, p in N.values(): P[k] = p
    print('graph', len(P), 'nodes', len(E), 'edges', collections.Counter(CLS[e['c']] for e in E), 'rail', collections.Counter(e['rail'] for e in E)); return P, E, rail

def make_road():
    P, E, _ = stage('graph', make_graph); parts = []; at = collections.defaultdict(list)
    for e in E:
        if e['bridge'] or e['tunnel'] or e['c'] == 0 and e['layer'] > 0: continue
        l = LineString(e['p']); at[e['a']].append(min(e['wl'], e['wr'])); at[e['b']].append(min(e['wl'], e['wr']))
        # single_sided: positive is left of the line in a y-up plane; our z points down the page, so left and right swap
        # in short overlapping pieces: a strip along a street that comes back to itself would fill the whole block inside
        for q in ([e['p']] if len(e['p']) < 7 and e['len'] < 90 else [e['p'][k:k + 4] for k in range(0, max(1, len(e['p']) - 2), 2)]): c = LineString(q); parts += [c.buffer(-e['wl'], single_sided=True, join_style='mitre', mitre_limit=1.5), c.buffer(e['wr'], single_sided=True, join_style='mitre', mitre_limit=1.5)]
        if len(e['p']) > 2: parts.append(LineString(e['p'][1:-1]).buffer(min(e['wl'], e['wr']), quad_segs=6) if len(e['p']) > 3 else Point(e['p'][1]).buffer(min(e['wl'], e['wr']), quad_segs=6))
    parts += [Point(P[n]).buffer(min(w), quad_segs=6) for n, w in at.items() if len(w) > 1]
    raw = unary_union([p for p in parts if not p.is_empty]).buffer(.05).buffer(-.05); full = raw.buffer(3.2, quad_segs=5).buffer(-3.2, quad_segs=5)
    # rounding the corners also swallows medians: give those back
    lost = [g for g in getattr(full.difference(raw), 'geoms', []) if g.area > 14]; med = [m for g in lost for m in getattr(g.buffer(-.55).buffer(.5, quad_segs=3), 'geoms', [g.buffer(-.55).buffer(.5, quad_segs=3)]) if m.area > 10]
    full = full.difference(unary_union(med)).simplify(.04)
    # no house may stand in the street: the kerb goes round its corner, as long as a way through is left
    hs = solid(osm()[2]); near = STRtree([LineString(e['p']) for e in E])
    ring = [np.asarray(r.coords) for p in getattr(full, 'geoms', [full]) for r in (p.exterior, *p.interiors)]; ring = shapely.linestrings(np.concatenate([np.stack([c[:-1], c[1:]], 1) for c in ring])); hit = [hs[k] for k in np.unique(STRtree(hs).query(ring, 'dwithin', s2_kerbs.LEAST)[1])]; i, j = near.query_nearest(hit, all_matches=False); l = near.geometries[j]; to = shapely.shortest_line(l, np.array(hit, object)[i]); p, q = shapely.get_point(to, 0), shapely.get_point(to, -1); t = shapely.line_locate_point(l, p); d = shapely.get_coordinates(shapely.line_interpolate_point(l, t + .3)) - shapely.get_coordinates(shapely.line_interpolate_point(l, np.maximum(t - .3, 0))); o = shapely.get_coordinates(q) - shapely.get_coordinates(p)
    off = np.full(len(hit), .7); off[i] = [E[k]['cut'][int(r)] for k, r in zip(j, d[:, 0] * o[:, 1] - d[:, 1] * o[:, 0] > 0)]      # on its side of the nearest street
    keep = unary_union([LineString(e['p']).buffer(max(e['wl'], e['wr']) if e['under'] else min(e['wl'], e['wr'], 1.9), quad_segs=3) for e in E if not (e['bridge'] or e['tunnel'] or e['c'] == 0 and e['layer'] > 0)])
    full = full.difference(unary_union([g.buffer(d, join_style='mitre') for g, d in zip(hit, off)]).difference(keep)).buffer(-.5, quad_segs=3).buffer(.5, quad_segs=3).simplify(.04); full = unary_union([g for g in getattr(full, 'geoms', [full]) if g.area > 25]); print('houses at the kerb', len(hit))
    # where the map lets a street end a step before its bridge, the last bit of road reaches over the water
    land = stage('land', make_land); shapely.prepare(land); lip = [LineString(e['p']).buffer(max(e['wl'], e['wr'])) for e in E if not e['bridge'] and not e['tunnel'] and not land.contains(l := LineString(e['p'])) and l.difference(land).length < 4 and l.difference(land).within(BOX.buffer(-9))]
    full = full.intersection(unary_union([land, *lip])); print('road km2', full.area / 1e6, 'medians', len(med)); return full

def make_decks():
    """Height along every bridge edge, relaxed so that ends meet the ground and spans clear what is below."""
    P, E, _ = stage('graph', make_graph); H = dem(); G = H_at(H, P[:, 0], P[:, 1]); br = [e for e in E if e['bridge'] and not e['tunnel']]
    touch = collections.defaultdict(set); 
    for e in E:
        for n in (e['a'], e['b']): touch[n].add(e['bridge'])
    ns = sorted({n for e in br for n in (e['a'], e['b'])}); fixed = {n for n in ns if False in touch[n]}
    ground = [LineString(e['p']) for e in E if not e['bridge'] and not e['tunnel']]; gt = STRtree(ground); low = {}
    for n in ns:
        under = len(gt.query(Point(P[n]), 'dwithin', 9)) > 0; low[n] = max(G[n], SEA) + (6.2 if under else 3.5)
    gg = [e for e in br if 'Golden Gate Bridge' in e['name']]; bay = [e for e in br if 'Bay Bridge' in e['name']]
    for e in gg:
        for n in (e['a'], e['b']):
            if G[n] < 45: low[n] = 74.
    for e in bay:
        for n in (e['a'], e['b']):
            if G[n] < 3: low[n] = 58.
    y = {n: G[n] if n in fixed else max(low[n], G[n]) for n in ns}; nb = collections.defaultdict(list)
    for e in br: w = 1 / max(e['len'], 2); nb[e['a']].append((e['b'], w)); nb[e['b']].append((e['a'], w))
    for _ in range(3000):
        for n in ns:
            if n not in fixed: y[n] = max(sum(y[m] * w for m, w in nb[n]) / sum(w for _, w in nb[n]), low[n])
    for e in br: e['ya'], e['yb'] = float(y[e['a']]), float(y[e['b']])
    print('decks', len(br)); return [(e['a'], e['b'], e['ya'], e['yb']) for e in br]
land = lambda: stage('land', make_land); parcels = lambda: stage('parcels', make_parcels); graph = lambda: stage('graph', make_graph); road = lambda: stage('road', make_road); decks = lambda: stage('decks', make_decks)
if __name__ == '__main__': land(); graph(); road(); decks()
