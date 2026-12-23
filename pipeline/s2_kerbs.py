"""Part of stage 2: where the kerbs are. make_graph() guesses the widths from the lots. Two things were wrong with that:
1. The city's data (lots, kerbs) lies about 1.2 m east and 0.6 m south of the houses, which come from the street map: the size of the step from NAD83 to WGS84. Streets slid towards the houses on one side. drift() measures the step square by square, and settle() moves the kerbs of every street by it, so that no house stands in front of its lot.
2. In narrow streets the guess ran up to the fronts. Where less than ROOM is left between kerb and wall (or less than LOOK, and the kerb is off by more than WRONG), the kerb goes to where it really is (raw/curbs.json.gz: DataSF "Curbs and Islands", emxt-b6yg, public domain) or, where that is not known, far enough from the walls for a pavement of its kind.
Lanes keep their room, parked cars do not: graph.kerb() and s5_things.py park only where the width allows it. tools/kerbs.py measures the result in the finished city."""
import concurrent.futures as cf
import numpy as np, shapely
from shapely import LineString, STRtree
from common import *
ROOM = 2.; WRONG = .8; LEAST = 1.3; STEP = 4.; LOOK = 3.2; SQ = 1024.
def real():
    """The real kerbs as single segments, simplified to 4 cm and kept in raw/curbs.npz (reading the original takes half a minute)."""
    f, g = os.path.join(RAW, 'curbs.json.gz'), os.path.join(RAW, 'curbs.npz')
    if not os.path.exists(g):
        if not os.path.exists(f): print('NO raw/curbs.json.gz: run fetch.py curbs'); return np.zeros((0, 2, 2))
        L = []
        def walk(c):
            if isinstance(c[0][0], (int, float)): q = np.array(c, float); L.append(np.stack(project(q[:, 0], q[:, 1]), 1)) if len(q) > 1 else None
            else: [walk(h) for h in c]
        for r in json.load(gzip.open(f)): walk(r['the_geom']['coordinates']) if r.get('the_geom', {}).get('coordinates') and r['the_geom']['type'] != 'Point' else None
        q = shapely.simplify(shapely.linestrings(np.concatenate(L), indices=np.repeat(np.arange(len(L)), [len(l) for l in L])), .04); np.savez_compressed(g, p=shapely.get_coordinates(q).astype(np.float32), n=shapely.get_num_coordinates(q))
    with np.load(g) as z: p, n = z['p'].astype(float), z['n']
    e = np.r_[0, np.cumsum(n)]; k = np.ones(len(p) - 1, bool); k[e[1:-1] - 1] = False; return np.stack([p[:-1], p[1:]], 1)[k]
def meet(tree, rays, o, least, most=None):
    """How far each ray runs before it first meets something; with `most`: the last thing it meets before that distance (the kerb at the wall, not the one of an island in the middle)."""
    a, b = tree.query(rays, 'intersects'); d = shapely.distance(shapely.points(o[a]), shapely.intersection(rays[a], tree.geometries[b])); k = d > least; a, d = a[k], d[k]
    if most is None: r = np.full(len(rays), np.inf); np.minimum.at(r, a, d); return r
    k = d < most[a]; r = np.full(len(rays), -np.inf); np.maximum.at(r, a[k], d[k]); r[~np.isfinite(r)] = np.inf; return r
def rays(p, a, b, step):
    """Points along a line from a to b, and the way to its right."""
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; L = l[-1]; a, b = (a, L - b) if L - b - a > step else (L * .3, L * .7); s = np.linspace(a, b, max(2, int((b - a) / step) + 1)); j = np.clip(np.searchsorted(l, s, 'right') - 1, 0, len(p) - 2); d = (p[j + 1] - p[j]) / np.maximum(l[j + 1] - l[j], 1e-6)[:, None]
    return p[j] + d * (s - l[j])[:, None], np.stack([-d[:, 1], d[:, 0]], 1)
def shoot(tree, o, n, reach, least, most=None):
    """meet() for many rays in short portions, three at a time."""
    f = lambda q: meet(tree, shapely.linestrings(np.stack([o[q], o[q] + n[q] * reach[q, None]], 1)), o[q], least, None if most is None else most[q])
    with cf.ThreadPoolExecutor(3) as ex: return np.concatenate(list(ex.map(f, np.array_split(np.arange(len(o)), 12))))
def drift(o, n, d):
    """How far the houses lie from their lots, as a smooth field: d is wall minus lot line along the ray n from o. Every front adds one line to the fit wall = lot + shift . n + setback. -> middles of the squares, their steps, the mean step: read by step()"""
    ok = np.isfinite(d) & (np.abs(d) < 5); o, n, d = o[ok], n[ok], d[ok]; key = np.floor(o / SQ).astype(int)
    def fit(n, d, x0, pull):
        A = np.c_[n, np.ones(len(n))]; x = x0.copy()
        for _ in range(25): q = 1 / np.maximum(np.abs(d - A @ x), .15); x = np.linalg.solve((A * q[:, None]).T @ A + pull * np.eye(3), (A * q[:, None]).T @ d + pull * x0)
        return x
    all_ = fit(n, d, np.zeros(3), 1e-6); K, i = np.unique(key, axis=0, return_inverse=True); i = i.ravel(); order = np.argsort(i, kind='stable'); X = [fit(n[q], d[q], all_, 300.)[:2] for q in np.split(order, np.flatnonzero(np.diff(i[order])) + 1)]; C = (K + .5) * SQ; X = np.array(X); print('houses lie', all_[:2].round(2), 'm east, south of their lots; squares', len(K), 'from', X.min(0).round(1), 'to', X.max(0).round(1))
    return C, X, all_[:2]
def step(D, p):
    """The step at some places: squares nearby, weighted by distance; the mean of the city where there are none."""
    C, X, mean = D; w = np.exp(-((np.asarray(p)[:, None] - C[None]) ** 2).sum(2) / (2 * (SQ * .6) ** 2)); return (w @ X + 1e-3 * mean) / (w.sum(1) + 1e-3)[:, None]
def tracks(E, rail):
    """How far the outermost rail in a street lies from its middle line, left and right (0: none): the kerb stays clear of the cars on it."""
    L = [LineString(e['p']) for e in E]; at = [([], []) for _ in E]; q, d = [], []
    for l in rail: s = np.arange(1, l.length - 1, 4); q.append(shapely.get_coordinates(shapely.line_interpolate_point(l, s))); d.append(shapely.get_coordinates(shapely.line_interpolate_point(l, s + .5)) - shapely.get_coordinates(shapely.line_interpolate_point(l, s - .5)))
    if not q: return np.zeros((len(E), 2))
    q, d = np.concatenate(q), np.concatenate(d); i, k = STRtree(L).query_nearest(shapely.points(q), max_distance=12, all_matches=False); l = np.array(L, object)[k]; s = shapely.line_locate_point(l, shapely.points(q[i])); a, b = (shapely.get_coordinates(shapely.line_interpolate_point(l, np.clip(s + v, 0, shapely.length(l)))) for v in (-.5, .5)); t = (b - a) / (np.hypot(*(b - a).T) + 1e-9)[:, None]; o = q[i] - (a + b) / 2
    for k_, along, side in zip(k, np.abs((t * d[i]).sum(1)), o[:, 1] * t[:, 0] - o[:, 0] * t[:, 1]):
        if along > .95: at[k_][int(side > 0)].append(abs(side))
    return np.array([[np.percentile(v, 90) if len(v) > 1 else 0 for v in a] for a in at])
def settle(E, houses, lots, row, sw, cap, rail):
    """Sets wl and wr anew. row[k, side]: the lot line the width was guessed from, nan where it was not (another carriageway, no lots); sides: 0 left, 1 right. sw: the pavement assumed then, cap: the widest it may be.
    e['was']: the widths before, e['cut']: how far a single house on its left and right keeps the kerb off. -> the result of drift()"""
    far = tracks(E, rail); own = [k for k, e in enumerate(E) if not (e['bridge'] or e['tunnel'] or e['under']) and e['c'] not in (0, 12, 13)]; O, N, who = [], [], []
    for e in E: e['was'] = e['wl'], e['wr']; e['cut'] = [LEAST, LEAST]
    for k in own:
        e = E[k]; m = max(e['wl'], e['wr']); q, n = rays(e['p'], m + 1, m + 1, STEP)
        for s in (0, 1): O.append(q); N.append(n if s else -n); who.append(np.full(len(q), k * 2 + s))
    O, N, who = map(np.concatenate, (O, N, who)); reach = np.array([(e['wl'], e['wr']) for e in E]).ravel()[who] + 8
    wall = shoot(STRtree(houses), O, N, reach, 1.); lot = shoot(STRtree(lots), O, N, reach, .8); K = real(); kerb = shoot(STRtree(shapely.linestrings(K)), O, N, reach, .8, np.where(np.isfinite(lot), lot + .1, 0)) if len(K) else np.full(len(O), np.inf)      # the last kerb before the lot line: not that of an island
    D = drift(O, N, wall - lot); by_ = np.concatenate([step(D, q) for q in np.array_split(O, 60)]); by_ = (by_ * N).sum(1); cut = np.flatnonzero(np.diff(who)) + 1; at = {int(who[q[0]]): q for q in np.split(np.arange(len(who)), cut)}; moved = 0; by = dict.fromkeys(('shifted', 'real', 'rule', 'alley'), 0); mid = lambda v: float(np.median(v[np.isfinite(v)])) if np.isfinite(v).mean() > .3 else None
    for k in own:
        e = E[k]; w = [e['wl'], e['wr']]; q0, q1 = at[k * 2], at[k * 2 + 1]
        # the shift across this street: the field's, but no house in front of its lot on either side
        t = float(np.median(by_[q1])); a, b = mid(wall[q1] - lot[q1]), mid(wall[q0] - lot[q0]); a, b = (v if v is not None and abs(v) < 6 else None for v in (a, b)); hi, lo = 99 if a is None else a, -99 if b is None else -b
        t = float(np.clip((hi + lo) / 2 if lo > hi else min(max(t, lo), hi), -4, 4)); new = list(w); lap = [99., 99.]; go = (-t, t)
        for s in (0, 1):
            if np.isfinite(row[k, s]) and row[k, s] < 31: new[s] = max(min(row[k, s] + go[s] - sw[k], cap[k]), 1.6); by['shifted'] += abs(new[s] - w[s]) > .05
        if sum(new) > sum(w): new = [v * sum(w) / sum(new) for v in new]      # never wider than it was
        base = list(new)
        for s, q in ((0, q0), (1, q1)):
            lap[s] = near = float(np.percentile(np.minimum(wall[q], 99), 12, method='lower')); T_ = kerb[q] + go[s]; known = np.isfinite(T_); gap = lot[q] - kerb[q]
            if near > new[s] + LOOK: continue
            r = float(np.median(T_[known])) if known.mean() > .4 and np.subtract(*np.percentile(T_[known], [75, 25])) < 1.6 else None; wide = float(np.median(gap[known])) if known.any() else None
            if near - new[s] >= ROOM and not (r is not None and 1.4 < r < new[s] - WRONG): continue
            rule = near - float(np.interp(near + new[1 - s], [3, 5, 7, 9, 12], [1.2, 1.4, 1.8, 2.2, 2.6]))
            if wide is not None and wide < 1.15: by['alley'] += 1; e['cut'][s] = max(.5, wide); new[s] = min(new[s], max(near - e['cut'][s], 1.6))      # the real one has hardly any pavement either
            elif r is not None and r > 1.4 and near - r > LEAST - .1: new[s] = min(new[s], r); by['real'] += 1
            else: new[s] = min(new[s], rule); by['rule'] += 1
        # room for the lanes comes before a wide pavement, but never at the cost of its last 1.3 m
        need = min(sum(base), max(3.2 if e['ow'] else 4.6, e['lanes'] * (2.75 if e['c'] in (1, 2, 3) else 2.5) + (1.5 if e['bike'] else 0) + (.6 if e['rail'] else 0))); lack = need - sum(new)
        if lack > 0: give = [max(0., min(base[s], lap[s] - LEAST) - new[s]) for s in (0, 1)]; u = sum(give); new = [new[s] + (give[s] * min(1, lack / u) if u > 0 else 0) for s in (0, 1)]
        new = [max(v, min(1.6, w[s]), min(w[s], far[k, s] + 1.5, lap[s] - LEAST) if far[k, s] else 0) for s, v in enumerate(new)]
        if sum(new) < 3.2: a = (3.2 - sum(new)) / 2; new = [v + a for v in new]
        moved += abs(new[0] - w[0]) + abs(new[1] - w[1]) > .05; e['wl'], e['wr'] = float(new[0]), float(new[1])
    print('kerbs set anew: edges', moved, 'of', len(own), by); return D
def lots_moved(par, D):
    """The lots where their houses are. Point by point, not lot by lot: neighbours keep their common line, or thousands of hair-thin gaps would make the ground a third heavier."""
    P = np.array(par, object); q = shapely.get_coordinates(P); return list(shapely.set_coordinates(P, q + np.concatenate([step(D, v) for v in np.array_split(q, 200)])))
