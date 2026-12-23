"""Bridges: how high every deck runs, where the columns stand, the foot bridges. Writes public/bridges/bridges.bin.
   .venv/bin/python pipeline/x_bridges.py          (reads raw/stage; run it again whenever graph.bin was made anew)
   .venv/bin/python pipeline/x_bridges.py audit    lists steep and broken decks as the graph has them now"""
import sys, heapq, collections
import numpy as np, shapely, scipy.sparse as sp, scipy.sparse.linalg as sla
from shapely import STRtree
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from common import *
T0 = time.time(); say = lambda *a: print('%4.0fs' % (time.time() - T0), *a, flush=True)
from s1_read import osm, dem, H_at
import s2_streets as S
STEP = 12.; CLEAR = 6.6; ROOM = 4.4; CAP = .07; ROUND = 26.; OUTB = os.path.join(ROOT, 'public', 'bridges')
MOTOR = (0, 13)
OWN = [(1077.6, -1579.6, 95)]      # x, z, radius: places whose model in features/landmarks brings its own decks (the cathedral's plaza): no foot bridge of the map there
# the Golden Gate: middle of the south tower, unit vector to the north tower, 1280.2 m further on
GG0, GGU = np.array([-3549.8, -4885.6]), np.array([-.09246, -.99572])
# Bay Bridge, west span: node at the San Francisco end of the upper deck, direction of the bridge
BB0 = np.array([4129.5, -1798.4]); BBU = np.array([6194.6, -4226.4]) - BB0; BBL = np.hypot(*BBU); BBU /= BBL
SAS = np.array([6968.7, -5024.1])
def ease(x, pts):
    from scipy.interpolate import PchipInterpolator
    a = np.array(pts, float); return PchipInterpolator(a[:, 0], a[:, 1], extrapolate=True)(np.clip(x, a[0, 0], a[-1, 0]))
gg_profile = lambda u: ease(u, [(-700, 53.5), (-600, 57.6), (-460, 63.0), (-336, 67.0), (-160, 71.4), (0, 75.0), (200, 76.9), (420, 78.0), (640, 78.4), (860, 78.0), (1080, 76.9), (1280, 75.0), (1440, 73.6), (1620, 72.4), (1850, 71.5), (2100, 71.0)])
bay_profile = lambda d: ease(d, [(-60, 40.0), (0, 42.0), (311, 53.0), (665, 64.5), (1100, 73.0), (1450, 76.4), (1750, 77.0), (2050, 76.4), (2400, 73.0), (2833, 65.5), (3187, 58.6), (3319, 53.83)])
TRY = os.environ.get('HILLS')      # a folder with try.npy (x_grade.py): solves the decks on those heights and writes bridges.bin there
land_ = lambda: np.load(os.path.join(TRY, 'try.npy')) if TRY else dem()
def line(e): return LineString(e['p'])
def samples(e, step=0):      # short ones finer: where the wall of the ramp ends and the street below begins
    n = max(1, int(np.ceil(e['len'] / (step or STEP / 2 if e['len'] < 150 and 'Golden Gate' not in e.get('name', '') and 'Eisenhower' not in e.get('name', '') else STEP)))); l = line(e); return np.array([l.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)])

def deck_edges(P, E):
    """Indices of what is really a deck: bridges, plus pieces the map forgot to call one."""
    D = {i for i, e in enumerate(E) if e['bridge'] and not e['tunnel']}; extra = set(); at = collections.defaultdict(set)
    for i, e in enumerate(E): at[e['a']].add(i); at[e['b']].add(i)
    for i, e in enumerate(E):
        if i in D or e['tunnel']: continue
        if 'Golden Gate Bridge' in e['name'] and e['layer'] >= 1: extra.add(i)
        elif 'Eisenhower' in e['name'] and e['p'][:, 0].max() < 4200 and np.abs((e['p'] - BB0) @ np.array([BBU[1], -BBU[0]])).max() < 60: extra.add(i)      # lower deck of the Bay Bridge under the upper one
        elif e['len'] < (45 if e['c'] in MOTOR else 12) and at[e['a']] & D and at[e['b']] & D: extra.add(i)
    return sorted(D | extra), extra

def solve(edges, G, fixed, low, given, cap, bend=18., land=None, ties=(), level=(), room=None):
    """Heights along a net of edges: a stiff string pulled tight over what it has to clear. edges: dicts a, b, p, len, X (samples). Returns one array per edge."""
    ix = {}; idx = []; X = []; L = []; M = []; nn = 0; land = land or [np.full(len(l), -99.) for l in low]
    def new(p, lo, la):
        nonlocal nn; X.append(p); L.append(lo); M.append(la); nn += 1; return nn - 1
    for k, e in enumerate(edges):
        for n, q in ((e['a'], 0), (e['b'], -1)):
            if n not in ix: ix[n] = new(e['X'][q], low[k][q], land[k][q])
            else: L[ix[n]] = max(L[ix[n]], low[k][q]); M[ix[n]] = max(M[ix[n]], land[k][q])
        idx.append([ix[e['a']], *[new(e['X'][q], low[k][q], land[k][q]) for q in range(1, len(e['X']) - 1)], ix[e['b']]])
    L = np.array(L); fix = {ix[n]: y for n, y in fixed.items() if n in ix}
    for k, g in given.items():
        for q, y in zip(idx[k], g): fix.setdefault(q, y)
    nb = collections.defaultdict(list); h = {}
    for k, e in enumerate(edges):
        d = e['len'] / (len(idx[k]) - 1); h[k] = max(d, .5)
        for a, b in zip(idx[k][:-1], idx[k][1:]): nb[a].append((b, d, k)); nb[b].append((a, d, k))
    # nothing may be asked to climb faster than cap away from where it is tied to the ground
    def cone(share):
        best = {q: y for q, y in fix.items()}; heap = [(y, q) for q, y in fix.items()]; heapq.heapify(heap); done = set()
        while heap:
            y, q = heapq.heappop(heap)
            if q in done: continue
            done.add(q)
            for b, d, k in nb[q]:
                v = y + cap(edges[k]) * share * d
                if b not in fix and v < best.get(b, 1e9): best[b] = v; heapq.heappush(heap, (v, b))
        return np.array([best.get(q, 1e9) for q in range(nn)])
    def curve():      # how far below that line a road is that starts with the slope of its street and takes ROUND metres to reach the steepest grade
        way = {}
        for k, e in enumerate(edges):
            if k in given and isinstance(e['b'], tuple): q = idx[k]; way[q[0]] = min(way.get(q[0], 1), (given[k][0] - given[k][1]) / h[k])
        start = {q: float(np.clip(way.get(q, 0), -.16, .05)) for q in fix}; far = {q: 0. for q in fix}; heap = [(0., q, start[q]) for q in fix]; heapq.heapify(heap); off = {q: 0. for q in fix}
        while heap:
            s, q, m = heapq.heappop(heap)
            if s > far.get(q, 1e9) or s > ROUND: continue
            for b, d, k in nb[q]:
                if s + d < far.get(b, 1e9) and b not in fix: far[b] = s + d; c = cap(edges[k]); u = min(s + d, ROUND); off[b] = (c - m) * (u - u * u / 2 / ROUND); heapq.heappush(heap, (s + d, b, m))
        return np.array([off.get(q, .065 * ROUND / 2) for q in range(nn)]) if bend > 10 else 0
    low = curve(); L = np.maximum(np.minimum(L, cone(1.) - low), np.minimum(M, cone(.5) - low))
    if room:      # what crosses below keeps ROOM metres, even if the road then starts to climb at once
        W = np.full(nn, -99.)
        for k, v in enumerate(room): np.maximum.at(W, idx[k], v)
        L = np.maximum(L, np.minimum(W, cone(1.)))
    r, c, v = [], [], []
    def term(ids, w, s):
        for i, a in zip(ids, w):
            for j, b in zip(ids, w): r.append(i); c.append(j); v.append(a * b * s)
    for k in range(len(edges)):
        for a, b in zip(idx[k][:-1], idx[k][1:]): term((a, b), (1, -1), 1 / h[k])
    X = np.array(X)
    for q in range(nn):      # bending, along whatever runs on straight through the point
        l = nb[q]
        for i in range(len(l)):
            for j in range(i):
                (a, da, _), (b, db, _) = l[i], l[j]; u, w = X[a] - X[q], X[b] - X[q]; nu, nw = np.hypot(*u), np.hypot(*w)
                if nu < .3 or nw < .3 or u @ w > -.8 * nu * nw or min(da, db) < 2: continue
                term((a, q, b), (1 / da, -1 / da - 1 / db, 1 / db), bend ** 2 * 2 / (da + db))
    for k, q, j, s, w in ties:      # strips that share a piece of road lie at one height there
        t = s * (len(idx[j]) - 1); m = min(int(t), len(idx[j]) - 2); term((idx[k][q], idx[j][m], idx[j][m + 1]), (1, t - m - 1, m - t), 6 * w)
    for k, q, n, w in level: term((idx[k][q], ix[n]), (1, -1), w)      # where decks meet at an angle all of them are level
    A = sp.csr_matrix((v, (r, c)), (nn, nn)) + sp.identity(nn) * 1e-7; y = np.maximum(L, 0); isfix = np.zeros(nn, bool)
    for q, z in fix.items(): isfix[q] = True; y[q] = z
    act = np.zeros(nn, bool); seen = set()
    for it in range(60):      # which points rest on their lower limit
        known = isfix | act; y2 = np.where(isfix, y, L); un = np.flatnonzero(~known); kn = np.flatnonzero(known)
        if len(un): y2[un] = sla.spsolve(A[un][:, un].tocsc(), -A[un][:, kn] @ y2[kn] + 1e-7 * L[un])
        lam = A @ y2; new_ = ~isfix & ((act & (lam > 0)) | (~act & (y2 < L - 1e-4))); y = y2
        if (new_ == act).all() or (key := new_.tobytes()) in seen: break
        seen.add(key); act = new_
    y = np.where(isfix, y, np.maximum(y, L)); return [y[np.array(i)] for i in idx]

def approaches(P, E, H, edges, fixed, dset):
    """The last 24 m of every street that runs on straight into a deck, with their heights: the deck goes on with the slope the street has."""
    at = collections.defaultdict(list); out = []; way = lambda p: (p[min(1, len(p) - 1)] - p[0]) / (np.hypot(*(p[min(1, len(p) - 1)] - p[0])) + 1e-9)
    for i, e in enumerate(E):
        if i not in dset and not e['tunnel'] and not e['bridge']: at[e['a']].append(e['p']); at[e['b']].append(e['p'][::-1])
    for n in sorted({m for e in edges for m in (e['a'], e['b'])} & set(fixed)):
        for e in edges:
            if n not in (e['a'], e['b']) or not at[n]: continue
            u = way(e['p'] if e['a'] == n else e['p'][::-1]); p = min(at[n], key=lambda p: way(p) @ u)
            if way(p) @ u > -.8: continue      # the first point is the deck's own end
            l = LineString(p); m = min(l.length, 24.)
            if m < 3: continue
            k = max(1, int(m // 6)); X = np.array([l.interpolate(v).coords[0] for v in sorted({*(m * q / k for q in range(k + 1)), min(SLAB, m)})]); y = H_at(H, X[:, 0], X[:, 1]); y[0] = fixed[n]; out.append(dict(a=n, b=('street', n, e['id']), p=X, X=X, y=y, len=m, wl=3, wr=3, c=5, name='', layer=0))
    return out

SLAB = 4.2      # metres: so far a deck reaches out over the street it ends at, as the slabs behind a real abutment do (graph.ts, roads.ts)
def slabs(edges, ghosts):
    """Height of the street SLAB beyond both ends of every deck; none where no street goes on there."""
    out = np.full((len(edges), 2), -32768, np.int16); by = {g['b'][1:]: g for g in ghosts}
    for k, e in enumerate(edges):
        for q, n in enumerate((e['a'], e['b'])):
            g = by.get((n, e['id']))
            if g: s = np.r_[0, np.cumsum(np.hypot(*np.diff(g['X'], axis=0).T))]; out[k, q] = round(float(np.interp(SLAB, s, g['y'])) * 100)
    return out.ravel()

MOUTHS = (-1800, -3780, -1420, -3560)      # x0 z0 x1 z1: the Presidio's eastern tunnel, whose ends get a portal
def mouths(H):
    """Ends of tunnels: x, z, direction into the hill, half width, height of the road; centimetres, thousandths."""
    P, E, _ = S.graph(); at = collections.Counter(n for e in E if e['tunnel'] for n in (e['a'], e['b'])); out = []
    for e in E:
        if not e['tunnel'] or e['c'] not in MOTOR: continue
        for n, p in ((e['a'], e['p']), (e['b'], e['p'][::-1])):
            if at[n] > 1 or not (MOUTHS[0] < P[n][0] < MOUTHS[2] and MOUTHS[1] < P[n][1] < MOUTHS[3]): continue
            u = LineString(p).interpolate(6).coords[0] - P[n]; u /= np.hypot(*u); out += [*np.round(P[n] * 100), *np.round(u * 1000), round(max(e['wl'], e['wr']) * 100), round(float(H_at(H, P[n][:1], P[n][1:])[0]) * 100)]
    return np.array(out, np.int32)

def flat(edges):
    """Samples of decks inside a crossing of decks, with the point they are level with."""
    at = collections.defaultdict(list); out = []
    for k, e in enumerate(edges): at[e['a']].append((k, e['p'], 0)); at[e['b']].append((k, e['p'][::-1], 1))
    for n, l in at.items():
        u = [(p[1] - p[0]) / (np.hypot(*(p[1] - p[0])) + 1e-9) for _, p, _ in l]
        for i, (k, p, end) in enumerate(l):
            r = max([max(edges[j]['wl'], edges[j]['wr']) for m, (j, _, _) in enumerate(l) if m != i and abs(u[m] @ u[i]) < .9], default=0)
            if not r: continue
            X = edges[k]['X']; d = np.hypot(*(X - p[0]).T); out += [(k, q, n, 3.) for q in np.flatnonzero((d > .1) & (d < r + 2))]
    return out

def clearances(edges, H, roads, rtree, rh, cap, others=(), rounds=1, start=4.6, deckt=1.6):
    """Lower limit for every sample: land, streets below, decks below (given as polygons with a height)."""
    low = []; land = []
    for e in edges:
        x = e['X']; g = H_at(H, x[:, 0], x[:, 1]); d = np.hypot(*(np.roll(x, -1, 0) - x).T); nrm = np.stack([np.gradient(x[:, 1]), -np.gradient(x[:, 0])], 1); nrm /= np.hypot(*nrm.T)[:, None] + 1e-9
        for w in (e['wl'], -e['wr']): q = x + nrm * w; g = np.maximum(g, H_at(H, q[:, 0], q[:, 1]))
        land.append(np.maximum(g, SEA) + start); l = np.maximum(g, SEA) + .05; pts = shapely.points(x); a, b = rtree.query(pts, 'dwithin', 7.)
        for i, j in zip(a, b): l[i] = max(l[i], rh[j] + CLEAR + deckt - 1.6)
        low.append(l)
    return low, land

def crossings(edges, ground, H):
    """The least height at every sample over the streets on the ground that really cross below; those that begin where the deck ends do not count."""
    L = [line(e) for e in ground]; T_ = STRtree(L); out = []
    for e in edges:
        l = line(e); m = np.full(len(e['X']), -99.); d = l.length / (len(m) - 1)
        for j in T_.query(l, 'intersects'):
            f = ground[j]
            if {e['a'], e['b']} & {f['a'], f['b']}: continue
            for p in shapely.points(np.unique(shapely.get_coordinates(l.intersection(L[j])), axis=0)): q = l.project(p) / d; i = [int(q), min(int(q) + 1, len(m) - 1)]; m[i] = np.maximum(m[i], float(H_at(H, np.array([p.x]), np.array([p.y]))[0]) + ROOM)
        out.append(m)
    return out

def decks():
    P, E, _ = S.graph(); H = land_(); G = H_at(H, P[:, 0], P[:, 1]); ids, extra = deck_edges(P, E); dset = set(ids); on = collections.defaultdict(set)
    for i, e in enumerate(E):
        for n in (e['a'], e['b']): on[n].add(i in dset)
    edges = [dict(E[i], X=samples(E[i]), id=i) for i in ids]; fixed = {n: float(G[n]) for n in {m for e in edges for m in (e['a'], e['b'])} if False in on[n]}
    for n in fixed:      # a ramp that ends in a house's upper floor (map: building passage, layer 2): the bus deck of the Transit Center, 7.7 m up
        ways = [e for i, e in enumerate(E) if n in (e['a'], e['b']) and i not in dset]
        if ways and all(e['tunnel'] and e['layer'] >= 2 for e in ways): fixed[n] += 7.7; print('  into a house', n, round(fixed[n], 1))
    given = {}
    for k, e in enumerate(edges):
        x = e['X']; nm = e['name']
        if 'Golden Gate Bridge' in nm:
            u = (x - GG0) @ GGU; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(x, axis=0).T))]); y = gg_profile(u)
            for end in (0, -1):      # meet the road exactly at the ends
                n = (e['a'], e['b'])[end]
                if n in fixed and not ('layer' in e and False): dist = abs(s - s[end]); y = y + (fixed[n] - y[end]) * np.clip(1 - dist / min(260, s[-1]), 0, 1) ** 2 * (3 - 2 * np.clip(1 - dist / min(260, s[-1]), 0, 1))
            given[k] = y
        elif 'Eisenhower' in nm:
            d = (x - BB0) @ BBU; side = np.abs((x - BB0) @ np.array([BBU[1], -BBU[0]]))
            if x[:, 0].max() < 6290 and side.max() < 60:
                upper = e['layer'] >= 2; y = bay_profile(d) - (0 if upper else 8.4)
                if not upper: y = np.where(d < 30, np.interp(d, [-(131 - 20), 30], [28.3, bay_profile(30.) - 8.4]), y)
                given[k] = y
            elif x[:, 0].min() > 6380:
                q = x[:, 0]; y0 = np.interp(q, [6390, 6504, 6721, 6968, 7350, 9690], [60.7, 59.0, 57.5, 57.2, 55.0, 8.0]); 
                if e['p'][:, 0].max() < 6720 and e['layer'] == 2: y0 = np.interp(q, [6504, 6712], [fixed.get(e['a'], 51.9), 57.6])
                given[k] = y0
    # ties to the ground stay ties, except where a prescribed deck passes high over it
    for k, g in given.items():
        for n, q in ((edges[k]['a'], 0), (edges[k]['b'], -1)):
            if n in fixed and abs(fixed[n] - g[q]) > 2.5: print('  not tied to the ground:', edges[k]['name'], n, 'land %.1f deck %.1f' % (fixed[n], g[q])); del fixed[n]
    ground = [e for i, e in enumerate(E) if i not in dset and not e['tunnel'] and not e['bridge']]; R, rh = [], []
    for e in ground:
        x = samples(e); h = H_at(H, x[:, 0], x[:, 1])
        for a, b, c in zip(x[:-1], x[1:], (h[1:] + h[:-1]) / 2): R.append(LineString([a, b])); rh.append(max(c, SEA))
    tree = STRtree(R); cap = lambda e: CAP if e['c'] in MOTOR else .065; base, land = clearances(edges, H, R, tree, rh, cap); room0 = crossings(edges, ground, H)
    # the ramp's own street is not something to clear: near a tie, only the land counts (the cone in solve() does that)
    lay = np.array([e['layer'] for e in edges]); poly = [line(e).buffer(max(e['wl'], e['wr']) * .8, cap_style='flat') for e in edges]; pt = STRtree(poly); over = [[] for _ in edges]
    for k, e in enumerate(edges):
        a, b = pt.query(shapely.points(e['X']), 'dwithin', max(e['wl'], e['wr']) * .8)
        for q, j in zip(a, b):
            f = edges[j]
            if lay[j] >= lay[k] or {e['a'], e['b']} & {f['a'], f['b']}: continue
            over[k].append((q, j, line(f).project(Point(e['X'][q]), normalized=True)))
    at = collections.defaultdict(list); kin = set(); crossed = [{(q, j) for q, j, _ in o} for o in over]      # kin: decks that meet, or whose neighbours meet
    for k, e in enumerate(edges): at[e['a']].append(k); at[e['b']].append(k)
    nx = [{j for n in (e['a'], e['b']) for j in at[n]} for e in edges]
    for k in range(len(edges)):
        for j in nx[k]: kin.update((k, i) for i in nx[j] | {j})
    ghosts = approaches(P, E, H, edges, fixed, dset); n0 = len(edges); edges_, given_ = edges + ghosts, given | {n0 + k: g['y'] for k, g in enumerate(ghosts)}; free = [np.full(len(g['X']), -9.) for g in ghosts]; level = flat(edges); say('ready to solve'); y = None; ties = []; wide = STRtree([line(e) for e in edges])
    for r in range(5):
        low = [b.copy() for b in base]; room = [b.copy() for b in room0]
        if y is not None:
            for k, o in enumerate(over):
                for q, j, s in o: v = np.interp(s * (len(y[j]) - 1), np.arange(len(y[j])), y[j]); low[k][q] = max(low[k][q], v + CLEAR); room[k][q] = max(room[k][q], v + ROOM)
        y = solve(edges_, G, fixed, low + free, given_, cap, land=land + free, ties=ties, level=level, room=room + free)[:n0]; say('round', r); ties = []
        for k, e in enumerate(edges):      # merging ramps: where two strips overlap at nearly one height, tie them together
            a, b = wide.query(shapely.points(e['X']), 'dwithin', 20.)
            for q, j in zip(a, b):
                if r < 1 or j == k or (k, j) not in kin or (q, j) in crossed[k]: continue
                f = edges[j]; l = line(f); p = Point(e['X'][q]); s = l.project(p, normalized=True); d = l.distance(p); w = (max(e['wl'], e['wr']) + max(f['wl'], f['wr']) - d) / 2
                if s <= 0 or s >= 1 or w < .1 or abs(np.interp(s * (len(y[j]) - 1), np.arange(len(y[j])), y[j]) - y[k][q]) > 3.4: continue
                a2, b2 = l.interpolate(max(0, s - .01), normalized=True), l.interpolate(min(1, s + .01), normalized=True); u, v = np.array([b2.x - a2.x, b2.y - a2.y]), e['X'][min(q + 1, len(e['X']) - 1)] - e['X'][max(q - 1, 0)]
                if abs(u @ v) > .92 * np.hypot(*u) * np.hypot(*v): ties.append((k, q, j, s, min(w, 1.)))
    return P, E, H, G, edges, y, extra, fixed, over, slabs(edges, ghosts)

def columns(edges, y, H, over, buildings):
    """A column every 30 m or so, not in a street, on a deck below or in a house if there is a way round it."""
    _, E, _ = S.graph(); deck = {e['id'] for e in edges}; rp = []
    for i, f in enumerate(E):      # the streets in short pieces
        if i in deck or f['tunnel']: continue
        c = f['p'] if len(f['p']) > 2 or f['len'] < 60 else samples(f)
        for a, b in zip(c[:-1], c[1:]): rp.append(LineString([a, b]).buffer(max(f['wl'], f['wr']) + .2, quad_segs=1))
    rt = STRtree(rp); low = [line(e).buffer(max(e['wl'], e['wr']) + .4, cap_style='flat') for e in edges]; lt = STRtree(low); bt = STRtree(buildings); out = []
    def cost(p, r, yy, k):
        c = Point(p).buffer(r + .35, quad_segs=2); v = 0.
        for i in rt.query(c, 'intersects'): v += rp[i].intersection(c).area / c.area * 3
        for i in lt.query(c, 'intersects'):
            if i != k:
                s = line(edges[i]).project(Point(p), normalized=True); h = np.interp(s * (len(y[i]) - 1), np.arange(len(y[i])), y[i])
                if h < yy - 3: v += 5
        for i in bt.query(c, 'intersects'): v += 1.5
        return v
    for k, e in enumerate(edges):
        if 'Golden Gate Bridge' in e['name'] or 'Eisenhower' in e['name'] and (e['len'] > 500 or e['p'][:, 0].min() > 6715): continue
        l = line(e); n = len(y[k]) - 1; w = e['wl'] + e['wr']; Y = lambda s: np.interp(s / e['len'] * n, np.arange(n + 1), y[k]); s0 = 0.
        gap = 32 if w > 8 else 26; s = min(gap * .5, e['len'] / 2) if e['len'] > 22 else 1e9
        while s < e['len'] - 5:
            best = None
            for ds in (0, 3, -3, 6, -6, 9, -9, 12, -12):
                q = s + ds
                if q < 3 or q > e['len'] - 3: continue
                a, b = l.interpolate(max(q - 1, 0)), l.interpolate(min(q + 1, e['len'])); t = np.array([b.x - a.x, b.y - a.y]); t /= np.hypot(*t); r = np.array([-t[1], t[0]]); m = np.array(l.interpolate(q).coords[0]) + r * (e['wr'] - e['wl']) / 2; yy = Y(q); g = H_at(H, [m[0]], [m[1]])[0]
                if yy - g < 3.2: continue
                R = 1.05 if w > 13 else .85; sets = ([(0.,)] if w <= 13 else [(-w * .27, w * .27)]) + [(-w * .4, w * .4), (0.,), (-w * .25,), (w * .25,), (-w / 2 - 1.6, w / 2 + 1.6), (-w / 2 - 4, w / 2 + 4), (-w / 2 - 1.6, w * .2), (-w * .2, w / 2 + 1.6), (-w / 2 - 7, w / 2 + 7)]
                for z, o in enumerate(sets):
                    c = sum(cost(m + r * v, R, yy, k) for v in o) + abs(ds) * .012 + z * .06
                    if best is None or c < best[0] - 1e-6: best = (c, q, o, R)
                if best and best[0] < .03: break
            if best:
                c, q, o, R = best; p0 = l.interpolate(q)
                if c < .3 or q - s0 > 110 and c < 1.6:      # rather a long span than a column in somebody's lane
                    a, b = l.interpolate(max(q - 1, 0)), l.interpolate(min(q + 1, e['len'])); t = np.array([b.x - a.x, b.y - a.y]); t /= np.hypot(*t); r = np.array([-t[1], t[0]]); mid = (e['wr'] - e['wl']) / 2
                    for v in o: p = np.array(p0.coords[0]) + r * (v + mid); out.append((k, q, v + mid, float(H_at(H, [p[0]], [p[1]])[0]), R, c, len(o)))
                    s0 = q
                s = q + gap
            else: s += gap
    return out

def feet(H, dk, y):
    """Foot bridges: the ways of the map with their own small net."""
    _, W, _ = osm(); K = ('footway', 'path', 'cycleway', 'steps', 'pedestrian'); F = []; use = collections.Counter(); ground = set(); steps = collections.defaultdict(list)
    for id, ids, p, t in W:
        h = t.get('highway'); br = t.get('bridge', 'no') not in ('no', '')
        if h in K and br and t.get('bridge') != 'boardwalk' and t.get('footway') != 'crossing' and 'Golden Gate' not in str(t) and 'Bay Bridge Trail' not in t.get('name', '') and t.get('indoor') != 'yes' and t.get('covered') != 'yes' and 'level' not in t: F.append((ids, p, t, h))
        elif h == 'steps' and t.get('tunnel', 'no') == 'no': steps[ids[0]].append((ids, p, t, h)); steps[ids[-1]].append((ids, p, t, h))
        elif h: ground.update(ids)
    out = []; seen = set(); side = 0; up = {}; dl = [line(e) for e in dk]; dt = STRtree(dl)
    def pavement(p):
        """Does this path run on the pavement of a street's deck? Then the deck draws it already."""
        l = LineString(p); n = max(4, int(l.length / 6)); q = np.array([l.interpolate((k + .5) / n, normalized=True).coords[0] for k in range(n)]); d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; on = np.zeros(n, bool)
        for i, j in zip(*dt.query(shapely.points(q), 'dwithin', 22)):
            e = dk[j]
            if e['c'] in MOTOR: continue
            s = dl[j].project(Point(q[i])); a, b = (np.array(dl[j].interpolate(v).coords[0]) for v in (max(0, s - 2), s + 2)); u = (b - a) / (np.hypot(*(b - a)) + 1e-9)
            if 0 < s < e['len'] and abs(u @ d[i]) > .94 and dl[j].distance(Point(q[i])) < max(e['wl'], e['wr']) + 4.5: on[i] = True
        return on.mean() > .6
    for ids, p, t, h in F:
        if any(np.hypot(p[:, 0] - x, p[:, 1] - z).max() < r for x, z, r in OWN): continue
        if h != 'steps' and pavement(p):
            side += 1
            for n, q in zip(ids, p):          # what joins this path joins the deck
                j = min(dt.query(Point(q), 'dwithin', 22), key=lambda j: dl[j].distance(Point(q)) - dk[j]['wl'] + (99 if dk[j]['c'] in MOTOR else 0), default=None)
                if j is not None and dl[j].distance(Point(q)) < max(dk[j]['wl'], dk[j]['wr']) + 6: up[n] = float(np.interp(dl[j].project(Point(q)) / dk[j]['len'], np.linspace(0, 1, len(y[j])), y[j])) + .14
            continue
        if not (S.I0 * T < p[:, 0].min() and p[:, 0].max() < 6900 and S.J0 * T < p[:, 1].min() and p[:, 1].max() < S.J1 * T): continue
        L = LineString(p).length
        if L < 5 or t.get('area') == 'yes' or L > 400: continue
        w = S.num(t.get('width'), {'cycleway': 3.4, 'pedestrian': 4.}.get(h, 2.6)); out.append(dict(a=ids[0], b=ids[-1], p=p, len=L, wl=w / 2, wr=w / 2, steps=h == 'steps', layer=1, c=99, name=t.get('name', ''), wood=t.get('surface') == 'wood' or 'boardwalk' in str(t)))
        for n in (ids[0], ids[-1]):
            if n not in ground and id_free(n, F, ids):
                for s in steps.get(n, []):
                    if (key := (s[0][0], s[0][-1])) in seen: continue
                    seen.add(key); l2 = LineString(s[1]).length
                    if l2 > 3: out.append(dict(a=s[0][0], b=s[0][-1], p=s[1], len=l2, wl=1.2, wr=1.2, steps=True, layer=1, c=99, name='', wood=False, added=True))
    ends = collections.Counter(n for e in out for n in (e['a'], e['b'])); fixed = {}; joined = 0
    for e in out:
        e['X'] = samples(e, 4 if e['len'] < 60 else STEP)
        for n, q in ((e['a'], 0), (e['b'], -1)):
            if n in up: fixed[n] = up[n]; joined += 1
            elif n in ground or ends[n] == 1: fixed[n] = float(H_at(H, e['X'][[q], 0], e['X'][[q], 1])[0]) + .14
    P, E, _ = S.graph(); dset = {e['id'] for e in dk}; R, rh = [], []
    for i, e in enumerate(E):
        if i in dset or e['tunnel']: continue
        x = samples(e); hh = H_at(H, x[:, 0], x[:, 1])
        for a, b, c in zip(x[:-1], x[1:], (hh[1:] + hh[:-1]) / 2): R.append(LineString([a, b])); rh.append(c)
    for e, yy in zip(dk, y):
        for a, b, c in zip(e['X'][:-1], e['X'][1:], (yy[1:] + yy[:-1]) / 2): R.append(LineString([a, b])); rh.append(c)
    tree = STRtree(R); low = []; rh = np.array(rh)
    for e in out:
        x = e['X']; g = H_at(H, x[:, 0], x[:, 1]); l = np.maximum(g, SEA) + .35; a, b = tree.query(shapely.points(x), 'dwithin', 4.5)
        for i, j in zip(a, b):
            if rh[j] < g[i] + 12: l[i] = max(l[i], rh[j] + 5.5)
        low.append(l)
    print('paths that are pavements of a deck', side, 'ends joined to one', joined); cap = lambda e: .62 if e['steps'] else .12; yy = solve(out, None, fixed, low, {}, cap, bend=5.)
    def across(e, y2):
        """A crossing on the street deck itself, not a bridge over it."""
        hit = 0
        for x, h in zip(e['X'], y2): hit += any(dl[j].distance(Point(x)) < max(dk[j]['wl'], dk[j]['wr']) and abs(np.interp(dl[j].project(Point(x)) / dk[j]['len'], np.linspace(0, 1, len(y[j])), y[j]) - h) < 1.3 for j in dt.query(Point(x), 'dwithin', 12))
        return hit > .3 * len(y2)
    keep = [not across(e, v) for e, v in zip(out, yy)]; print('crossings on a deck left out', len(keep) - sum(keep)); return [e for e, k in zip(out, keep) if k], [v for v, k in zip(yy, keep) if k]
def id_free(n, F, ids): return True

def write():
    P, E, H, G, edges, y, extra, fixed, over, slab = decks(); say('decks'); report(edges, y, H)
    from x_grade import under, whole, into; was = H; H = under(H, edges, y, set(fixed))
    if TRY: np.save(os.path.join(TRY, 'after.npy'), H); pack(os.path.join(TRY, 'bridges.bin'), dict(edges=len(E), step=STEP), dict(e_id=np.array([e['id'] for e in edges], np.uint16), e_n=np.array([len(v) for v in y], np.uint16), y=np.round(np.concatenate(y) * 100).astype(np.int16), slab=slab)); return
    W = whole(); print('tiles with land taken away', into(np.where(H < was - .004, np.minimum(W, H), W), W))
    from s4_buildings import buildings; bl = [b['g'] for b in buildings() if not b['gone'] and b['mn'] < 3 and 'Tower' not in (b['name'] or '')]; C = columns(edges, y, H, over, bl); say('columns'); F, fy = feet(H, edges, y); print('columns', len(C), 'in the way', sum(c[5] > 1 for c in C), 'foot bridges', len(F), round(sum(e['len'] for e in F)), 'm')
    gl, gr = [], []
    for e in edges:
        x = e['X']; t = np.gradient(x, axis=0); t /= np.hypot(*t.T)[:, None]; r = np.stack([-t[:, 1], t[:, 0]], 1)
        for w, o in ((-e['wl'] - .5, gl), (e['wr'] + .5, gr)): q = x + r * w; o.append(np.maximum(H_at(H, q[:, 0], q[:, 1]), -3))
    cm = lambda v: np.round(np.concatenate(v) * 100).astype(np.int16); fg = [np.maximum(H_at(H, e['X'][:, 0], e['X'][:, 1]), -3) for e in F]
    n = pack(os.path.join(OUTB, 'bridges.bin'), dict(edges=len(E), step=STEP), dict(e_id=np.array([e['id'] for e in edges], np.uint16), e_n=np.array([len(v) for v in y], np.uint16), y=cm(y), slab=slab, mouth=mouths(H), gl=cm(gl), gr=cm(gr), layer=np.array([max(0, e['layer']) for e in edges], np.uint8), len=np.round([e['len'] for e in edges]).astype(np.uint16),
        c_e=np.array([c[0] for c in C], np.uint16), c_s=np.round([c[1] * 10 for c in C]).astype(np.uint16), c_o=np.round([c[2] * 10 for c in C]).astype(np.int16), c_g=np.round([c[3] * 100 for c in C]).astype(np.int16), c_r=np.round([c[4] * 100 for c in C]).astype(np.uint8), c_n=np.array([c[6] for c in C], np.uint8),
        f_n=np.array([len(e['X']) for e in F], np.uint16), f_p=np.round(np.concatenate([e['X'] for e in F]) * 10).astype(np.int32).ravel(), f_y=cm(fy), f_g=cm(fg), f_w=np.round([e['wl'] * 20 for e in F]).astype(np.uint8), f_k=np.array([e['steps'] | e['wood'] << 1 for e in F], np.uint8))); print('bridges.bin', n, 'bytes')
def report(edges, y, H):
    bad = 0
    for e, v in zip(edges, y):
        d = e['len'] / (len(v) - 1); g = np.abs(np.diff(v)) / d; c = v - H_at(H, e['X'][:, 0], e['X'][:, 1])
        if g.max() > .09 or c.min() < -.6: bad += 1; print('  %5d %-24s %-13s len %4d  worst grade %3.0f%%  lowest over the land %.1f  at %s' % (e['id'], e['name'][:24] or '-', S.CLS[e['c']], e['len'], g.max() * 100, c.min(), np.round(e['p'][0]).tolist()))
    print(len(edges), 'decks,', bad, 'odd')
def audit():
    P, E, _ = S.graph(); H = dem(); D = S.decks(); br = [(i, e) for i, e in enumerate(E) if e['bridge'] and not e['tunnel']]; L = []
    for (i, e), (a, b, ya, yb) in zip(br, D): L.append((abs(yb - ya) / max(e['len'], .1), i, e['name'] or '-', S.CLS[e['c']], round(e['len']), round(ya, 1), round(yb, 1), np.round(e['p'][0]).tolist()))
    for l in sorted(L, reverse=True):
        if l[0] > .09: print('%4.0f%%' % (l[0] * 100), *l[1:])
if __name__ == '__main__': audit() if 'audit' in sys.argv else write()
