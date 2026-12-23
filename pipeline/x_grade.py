"""Streets as engineers build them: along a block one smooth line, crossings nearly a plane, across the road no more than a slight tilt. Last step of the stage `dem` (s1_read.py), after single places where the survey knows the ground better (SURVEY, FILL), so all that stands on the ground follows; works on whatever widths the graph has.
   .venv/bin/python pipeline/x_grade.py      tries it on the stages as they are and prints what would change (writes nothing)
The heights come from the laser survey (raw/heights.npz) where it agrees with the old height model within FAR, else from that model. In the last 9 m before a deck neither is right (walls, quays): there the street goes on as it came."""
import collections
import numpy as np, shapely, scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy import ndimage
from shapely import STRtree
from shapely.geometry import LineString
from common import *
STEP = 2.5; FAR = .8                 # metres between points of a profile; survey and model may differ by so much
CROSS, BLOCK, FAST = 3.2, 12., 18.   # stiffness in metres, at a crossing, inside a block, on freeways: waves shorter than six times that go
OFF = float(os.environ.get("OFF", .5))      # so far the road may be from the surveys where a deck begins
TILT = .03; TWIST = 11.              # steepest slope across a road; metres from the crossing's edge until its plane has turned into that
FLAT, SOFT = 3.2, 6.5                 # beyond the kerb: so far the ground goes with the road, and in so many metres more it is the old ground again
poly = lambda *p: shapely.Polygon(p); box = shapely.box
# where the ground of the map is wrong and the survey saw it right: outline, metres until its heights hold in full. The outlines keep off the shore and the ends of the bridges, whose heights are fixed, and stay 14 m from each other
poly = lambda *p: shapely.Polygon(p)
SURVEY = {
    'the Mission, 14th to 18th Street': (poly((1290, 440), (2100, 440), (2110, 880), (1290, 900)), 12),
    'Mission Rock': (poly((4226, -730), (4395, -734), (4412, -720), (4416, -645), (4405, -580), (4376, -580), (4376, -525), (4304, -525), (4304, -494), (4226, -494)), 8),
    'Pier 70': (poly((4572, 1285), (4634, 1285), (4634, 1180), (4735, 1188), (4735, 1125), (4766, 1125), (4766, 1180), (4880, 1180), (4870, 1330), (4775, 1330), (4775, 1376), (4600, 1376), (4572, 1335)), 8),
    'Hunters View': (poly((4975, 3670), (5110, 3670), (5260, 3690), (5290, 3790), (5290, 3930), (5000, 3930), (4985, 3860), (4975, 3800)), 8),
    'the top of Yerba Buena': (poly((5955, -4660), (6100, -4685), (6250, -4685), (6302, -4602), (6338, -4620), (6352, -4642), (6418, -4644), (6420, -4560), (6372, -4500), (6360, -4440), (6425, -4400), (6450, -4368), (6536, -4368), (6536, -4312), (6490, -4284), (6440, -4284), (6400, -4300), (6330, -4316), (6300, -4345), (6180, -4345), (5960, -4345), (5930, -4420), (5985, -4480), (5985, -4570)), 8),
    'the circle at Mission Creek': (poly((3590, -95), (3810, -95), (3815, -16), (3950, -16), (3950, 88), (3680, 90), (3630, 30), (3576, 2), (3572, -60)), 8),
    'Alice Griffith': (poly((4500, 5440), (4530, 5440), (4640, 5520), (4655, 5560), (4615, 5590), (4600, 5640), (4560, 5692), (4500, 5725), (4485, 5715), (4560, 5590), (4595, 5540)), 8),
    'Summit Way': (poly((-3536, 6012), (-3440, 6012), (-3300, 6030), (-3230, 6090), (-3196, 6110), (-3225, 6180), (-3225, 6235), (-3262, 6235), (-3310, 6190), (-3400, 6146), (-3536, 6146)), 6),
    'the hill at Yosemite Slough': (poly((4660, 5000), (4720, 4945), (4850, 4940), (4865, 5000), (4850, 5060), (4800, 5085), (4745, 5060), (4680, 5030)), 10),
    'the lawns on top of the Presidio\'s tunnel': (poly((-1772, -3590), (-1772, -3700), (-1690, -3752), (-1600, -3752), (-1488, -3790), (-1454, -3786), (-1442, -3770), (-1440, -3718), (-1424, -3712), (-1424, -3644), (-1464, -3630), (-1470, -3585), (-1500, -3560), (-1560, -3578), (-1700, -3575)), 8)}
# building pits and heaps of soil the survey saw in there: the ground around goes on through them
FILL = [box(4752, 1214, 4850, 1296), box(3728, -52, 3770, -8)]
at = lambda H, x, z: ndimage.map_coordinates(H, [(np.asarray(z) - J0 * T) / CELL, (np.asarray(x) - I0 * T) / CELL], order=1, mode='nearest')
ease = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1))

def seen(H):
    """The heights of the survey inside the outlines of SURVEY, at the edge from the ground just outside on; flat or evenly sloping ground through those of FILL."""
    from scipy.spatial import cKDTree; from scipy.interpolate import RBFInterpolator; G = np.load(os.path.join(RAW, 'heights.npz'))['ground']; H = H.copy()
    for g, soft in [*SURVEY.values(), *((g, 0) for g in FILL)]:
        b = g.buffer(14).bounds; c0, r0, c1, r1 = int((b[0] - I0 * T) // CELL), int((b[1] - J0 * T) // CELL), int((b[2] - I0 * T) // CELL) + 2, int((b[3] - J0 * T) // CELL) + 2; x, z = np.meshgrid(np.arange(c0, c1) * CELL + I0 * T, np.arange(r0, r1) * CELL + J0 * T); h = H[r0:r1, c0:c1]; k = shapely.contains_xy(g, x, z); far = shapely.distance(g.exterior, shapely.points(x, z)); o = ~k & (far < (14 if soft else 9)); X, O = np.stack([x[k], z[k]], 1), np.stack([x[o], z[o]], 1)
        if soft: d, q = cKDTree(O).query(X, 5); v = 1 / d ** 2; w = np.clip(far[k] / soft, 0, 1); h[k] = (h[o][q] * v).sum(1) / v.sum(1) * (1 - w) + G[r0:r1, c0:c1][k] / 100. * w
        else: h[k] = RBFInterpolator(O, h[o], kernel='linear', smoothing=8)(X)
    return H

def streets():
    import s2_streets as S; from x_bridges import deck_edges
    P, E, _ = S.graph(); D = set(deck_edges(P, E)[0]); return P, E, D, [k for k, e in enumerate(E) if k not in D and not e['tunnel'] and not e['bridge'] and e['p'][:, 1].min() > -6950]

class Net:
    """The middle lines in steps of STEP. e, s: edge and metres along it, of every sample (ends twice); i: its point; a point of the graph is shared by all that meet there."""
    def __init__(N, H):
        N.P, N.E, N.D, N.plain = streets(); P, E = N.P, N.E; X = [P]; nn = len(P); N.idx = {}; N.d = {}; N.near = collections.defaultdict(list)
        for k in N.plain:
            e = E[k]; n = max(1, int(np.ceil(e['len'] / STEP))); q = shapely.get_coordinates(shapely.line_interpolate_point(LineString(e['p']), np.linspace(0, e['len'], n + 1)[1:-1])).reshape(-1, 2)
            N.idx[k] = np.r_[e['a'], np.arange(nn, nn + len(q)), e['b']]; nn += len(q); X.append(q); N.d[k] = max(e['len'] / n, .3); N.near[e['a']].append(k); N.near[e['b']].append(k)
        N.X = np.concatenate(X); N.n = nn; G = np.load(os.path.join(RAW, 'heights.npz'))['ground'].astype(np.float32) / 100; G = np.pad(G, ((0, H.shape[0] - G.shape[0]), (0, H.shape[1] - G.shape[1])), mode='edge')
        N.i = np.concatenate([N.idx[k] for k in N.plain]); N.k = np.concatenate([np.full(len(N.idx[k]), k) for k in N.plain]); N.s = np.concatenate([np.arange(len(N.idx[k])) * N.d[k] for k in N.plain]); N.long = np.array([e['len'] for e in E])[N.k]; N.step = np.concatenate([np.full(len(N.idx[k]), N.d[k]) for k in N.plain])
        t = []
        for k in N.plain: q = N.X[N.idx[k]]; g = np.gradient(q, axis=0) if len(q) > 1 else q; t.append(g / (np.hypot(*g.T)[:, None] + 1e-9))
        N.t = np.concatenate(t); N.r = np.stack([-N.t[:, 1], N.t[:, 0]], 1)      # to the right
        # how far each sample is from the end of a deck, along the street
        tied = {n for k in N.D for n in (E[k]['a'], E[k]['b'])} & set(N.near); N.tied = tied; near = np.isin(np.arange(nn), list(tied)); big = {n for k in N.D if 'Golden Gate' in E[k]['name'] or 'Eisenhower' in E[k]['name'] for n in (E[k]['a'], E[k]['b'])}; loose = sorted(tied - big); T_ = shapely.STRtree(shapely.points(P[loose])) if loose else None      # the two big bridges have heights of their own: the road comes to them as surveyed
        far = shapely.distance(shapely.points(N.X), T_.geometries[T_.nearest(shapely.points(N.X))]) if loose else np.full(nn, 99.); N.far = far
        h, g = at(H, *N.X.T), at(G, *N.X.T); w = np.array([min(e['wl'], e['wr']) for e in E])[N.k] * .6
        see = lambda x, z: (at(H, x, z), at(G, x, z))
        L, R, M = (see(*(N.X[N.i] + N.r * (w * o)[:, None]).T) for o in (-1, 1, 0)); lim = FAR + 1.2 * (far[N.i] < 26); trust = ((np.abs(M[0] - M[1]) < lim) & (np.abs(L[0] - L[1]) < lim) & (np.abs(R[0] - R[1]) < lim)).astype(float); v = [a * (1 - trust) + b * trust for a, b in (L, R, M)]
        mean = (v[0] + v[1] + 2 * v[2]) / 4; c = np.bincount(N.i, minlength=nn); N.obs = np.bincount(N.i, mean, nn) / np.maximum(c, 1); N.obs = np.where(c > 0, N.obs, h); N.tilt = (v[1] - v[0]) / np.maximum(2 * w, 1.5); N.h = h
        q = np.array(loose, int); z = at(G, *P[q].T); d = np.abs(z - h[q]); u = d < 4; N.end = q[u], np.minimum(z, h[q])[u] - OFF, np.maximum(z, h[q])[u] + OFF      # where a deck begins: between what the two surveys say, a step more either way (the laser's grid mixes the end with what lies below)
        # crossings: how far the plane reaches from each point of the graph
        N.R = np.zeros(len(P)); half = lambda k: max(E[k]['wl'], E[k]['wr'])
        for n, l in N.near.items():
            if len(l) < 3: continue
            u = [N.away(k, n) for k in l]
            for a, k in enumerate(l): N.R[n] = max([N.R[n]] + [min(half(j), 17) for b, j in enumerate(l) if b != a and abs(u[a] @ u[b]) < .8])
    def away(N, k, n): i = N.idx[k]; i = i if N.E[k]['a'] == n else i[::-1]; j = i[min(len(i) - 1, 2)]; v = N.X[j] - N.X[n]; return v / (np.hypot(*v) + 1e-9)

def solve(N, L):
    """Least squares: near what was measured, stiff along the street, plane round the crossings. L: stiffness at every sample. Unknowns: the points, then two slopes for each crossing."""
    r, c, v, b = [], [], [], []; m = 0; cr = np.flatnonzero(N.R > 0); g = np.full(len(N.P), -1); g[cr] = N.n + np.arange(len(cr)) * 2; n = N.n + 2 * len(cr)
    def rows(cols, vals, rhs): nonlocal m; q = len(rhs); r.append(np.repeat(np.arange(m, m + q), cols.shape[1])); c.append(cols.ravel()); v.append(vals.ravel()); b.append(rhs); m += q
    w = np.zeros(N.n); w += np.bincount(N.i, N.step / 2 * np.where((N.s < .1) | (N.s > N.long - .1), 1, 2), N.n); w = np.sqrt(np.maximum(w, 1e-4) * np.where(N.far < 9, .04, 1)); rows(np.arange(N.n)[:, None], w[:, None], w * N.obs)
    q, z = N.held; o = np.full(len(q), 4.); rows(q[:, None], o[:, None], o * z)
    q = np.array([(N.E[k]['a'], N.E[k]['b'], N.E[k]['len']) for k in N.D if N.E[k]['len'] < 8 and N.E[k]['a'] in N.near and N.E[k]['b'] in N.near]).reshape(-1, 3); o = 2 / np.maximum(q[:, 2], 1); rows(q[:, :2].astype(int), np.stack([o, -o], 1), np.zeros(len(q)))      # both ends of a deck of a few metres lie level
    A, B, C, da, db, l = [], [], [], [], [], []; at0 = np.r_[0, np.cumsum([len(N.idx[k]) for k in N.plain])]
    for q, k in enumerate(N.plain):
        i = N.idx[k]
        if len(i) > 2: A.append(i[:-2]); B.append(i[1:-1]); C.append(i[2:]); da.append(np.full(len(i) - 2, N.d[k])); db.append(da[-1]); l.append(L[at0[q] + 1:at0[q + 1] - 1])
    tri = [], [], [], [], [], []; first = dict(zip(N.plain, at0))
    for p, ks in N.near.items():      # whatever runs on straight through a point of the graph
        for a in range(len(ks)):
            for q in range(a):
                k, j = ks[a], ks[q]; u = N.away(k, p) @ N.away(j, p)
                if u > -.8 or k == j: continue
                ia, ib = N.idx[k], N.idx[j]; ea, eb = N.E[k]['a'] == p, N.E[j]['a'] == p; tri[0].append(ia[1] if ea else ia[-2]); tri[1].append(p); tri[2].append(ib[1] if eb else ib[-2]); tri[3].append(N.d[k]); tri[4].append(N.d[j]); tri[5].append(min(L[first[k] + (0 if ea else len(ia) - 1)], L[first[j] + (0 if eb else len(ib) - 1)]))
    A, B, C, da, db, l = (np.concatenate([*x, np.array(y)]) for x, y in zip((A, B, C, da, db, l), tri)); dm = np.maximum((da + db) / 2, 1.); f = l ** 2 / np.sqrt(dm); da, db = np.maximum(da, 1.), np.maximum(db, 1.); rows(np.stack([A, B, C], 1).astype(int), np.stack([f / da, -f / da - f / db, f / db], 1), np.zeros(len(f)))
    AB = np.array([(e['a'], e['b']) for e in N.E])[N.k]
    for end, d in ((0, N.s), (1, N.long - N.s)):      # the plane of a crossing
        p = AB[:, end]; q = np.flatnonzero((N.R[p] > 0) & (d < N.R[p] + 1.2) & (d > .1) & (N.i != p)); i, p = N.i[q], p[q]; x = N.X[i] - N.X[p]; o = np.full(len(q), 2.2); rows(np.stack([i, p, g[p], g[p] + 1], 1), np.stack([o, -o, -o * x[:, 0], -o * x[:, 1]], 1), np.zeros(len(q)))
    rows(np.arange(N.n, n)[:, None], np.full((n - N.n, 1), .3), np.zeros(n - N.n)); M = sp.csr_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), (m, n)); y = sla.splu((M.T @ M).tocsc() + sp.identity(n, format='csc') * 1e-9, permc_spec='MMD_AT_PLUS_A', diag_pivot_thresh=0, options=dict(SymmetricMode=True)).solve(M.T @ np.concatenate(b))
    G = np.zeros((len(N.P), 2)); G[cr] = y[N.n:].reshape(-1, 2); return y[:N.n], G

def profiles(N):
    """Height and tilt at every sample, slopes of the plane at every point of the graph. A block that is really bent more than a stiff line allows gets a softer one."""
    fast = np.array([e['c'] in (0, 13) for e in N.E])[N.k]; R = np.array([(N.R[e['a']], N.R[e['b']]) for e in N.E])[N.k]; off = np.minimum(np.where(R[:, 0] > 0, N.s - R[:, 0], 99), np.where(R[:, 1] > 0, N.long - N.s - R[:, 1], 99)); mid = np.where(fast, FAST, BLOCK); inv = ease(off / 14); y = None; cnt = np.bincount(N.k, minlength=len(N.E))
    N.held = N.end[0][:0], N.end[1][:0]
    for turn in range(3):
        L = np.where(fast, mid, CROSS + (mid - CROSS) * inv); y, G = solve(N, L); q = np.sqrt(np.bincount(N.k, np.minimum(np.abs(y[N.i] - N.obs[N.i]), 2) ** 2, len(N.E)) / np.maximum(cnt, 1)); print('  round', turn, 'off the survey by (median, 95, 99 %)', *np.round(np.percentile(q[N.plain], (50, 95, 99)), 3), 'softer blocks', int((q > .13).sum()), flush=True)
        if not turn: mid = mid * np.clip(.13 / np.maximum(q, .01), .4, 1)[N.k]
        p, lo, hi = N.end; w = (y[p] < lo) | (y[p] > hi) | np.isin(p, N.held[0]); N.held = p[w], np.clip(y[p], lo, hi)[w]
    # points without a crossing: the slope of what meets there, level across
    tilt = np.zeros(len(N.i)); a = 0; plane = N.R > 0
    for k in N.plain:
        n = len(N.idx[k]); t = np.clip(ndimage.gaussian_filter1d(N.tilt[a:a + n], 12 / N.d[k], mode='nearest'), -TILT, TILT) if not fast[a] else np.clip(ndimage.gaussian_filter1d(N.tilt[a:a + n], 20 / N.d[k], mode='nearest'), -.05, .05); e = N.E[k]; s, r = N.s[a:a + n], N.r[a:a + n]
        for p, d in ((e['a'], s), (e['b'], e['len'] - s)):
            if plane[p]: f = 1 - ease((d - N.R[p]) / min(TWIST, max(e['len'] * .45, 1))); t = t * (1 - f) + np.clip(r @ G[p], -.3, .3) * f
            elif p in N.tied: t = t * ease((d - 4) / 12)
        tilt[a:a + n] = t; a += n
    acc = collections.defaultdict(list); a = 0
    for k in N.plain:
        i = N.idx[k]; n = len(i)
        for p, u, v, z in ((N.E[k]['a'], 0, min(2, n - 1), a), (N.E[k]['b'], n - 1, max(n - 3, 0), a + n - 1)):
            if not plane[p]: x = N.X[i[v]] - N.X[i[u]]; d = np.hypot(*x) + 1e-9; acc[p] += [(*(x / d), (y[i[v]] - y[i[u]]) / d), (*N.r[z], tilt[z])]
        a += n
    for p, l in acc.items(): q = np.array(l); G[p] = np.linalg.lstsq(np.r_[q[:, :2], np.eye(2) * .05], np.r_[q[:, 2], 0, 0], rcond=None)[0]
    return y, tilt, G

def lay(H, N, y, tilt, G):
    """Into the grid of the land. Every node near a street takes the height of the road there, as if it went on to both sides."""
    out = H.copy(); reach = FLAT + SOFT; ls = np.array([LineString(N.E[k]['p']) for k in N.plain], object); W = np.array([max(N.E[k]['wl'], N.E[k]['wr']) for k in N.plain]); WL, WR = (np.array([N.E[k][w] for k in N.plain]) for w in ('wl', 'wr')); n0 = np.r_[0, np.cumsum([len(N.idx[k]) for k in N.plain])]; ab = np.array([(N.E[k]['a'], N.E[k]['b']) for k in N.plain]); long = np.array([N.E[k]['len'] for k in N.plain]); D = np.array([N.d[k] for k in N.plain]); hot = np.zeros(H.shape, bool); g = np.floor((N.X[N.i] - (I0 * T, J0 * T)) / CELL).astype(int); g = g[(g >= 0).all(1) & (g[:, 0] < H.shape[1]) & (g[:, 1] < H.shape[0])]; hot[g[:, 1], g[:, 0]] = True; hot = ndimage.binary_dilation(hot, np.ones((3, 3)), 7); rows = np.argwhere(hot); val = np.zeros(len(rows)); near = np.zeros(len(rows)); tied = np.isin(np.arange(len(N.P)), list(N.tied))
    for q0 in range(0, len(rows), 400000):
        rc = rows[q0:q0 + 400000]; pt = np.stack([rc[:, 1] * CELL + I0 * T, rc[:, 0] * CELL + J0 * T], 1); pts = shapely.points(pt); b, a = STRtree(pts).query(ls, 'dwithin', W + reach); d = shapely.distance(pts[a], ls[b]); s = shapely.line_locate_point(ls[b], pts[a]); u = np.clip(s / D[b], 0, n0[b + 1] - n0[b] - 1 - 1e-6); i = u.astype(int); f = u - i; j = n0[b] + i; Y = y[N.i[j]] * (1 - f) + y[N.i[j + 1]] * f; t = tilt[j] * (1 - f) + tilt[j + 1] * f; c = N.X[N.i[j]] * (1 - f)[:, None] + N.X[N.i[j + 1]] * f[:, None]; r = N.r[j] * (1 - f)[:, None] + N.r[j + 1] * f[:, None]; o = ((pt[a] - c) * r).sum(1); V = Y + t * np.clip(o, -W[b] - 5, W[b] + 5)
        past = np.zeros(len(a)); K = np.where(o > 0, WR[b], WL[b])      # the kerb on this side
        for end, on in ((0, s < .01), (1, s > long[b] - .01)):      # beyond an end: the plane there goes on
            p = ab[b, end]; x = pt[a] - N.P[p]; j = np.where(end, n0[b + 1] - 1, n0[b]); past = np.where(on, np.abs((x * N.t[j]).sum(1)), past); x *= np.minimum(1, (W[b] + 5) / (np.hypot(*x.T) + 1e-9))[:, None]; V = np.where(on, y[p] + (G[p] * x).sum(1), V)
        dead = ((s < .01) & tied[ab[b, 0]] | (s > long[b] - .01) & tied[ab[b, 1]]) & (past > 5.7); w = np.where(dead, 1e-4, 1) / (1 + (d / 3) ** 4) * (1 + 40 * ease((K + 1.5 - d) / 1.5)); F = (1 - ease((d - K - FLAT) / SOFT)) * np.where(dead, 0, 1)      # under a deck the old ground stays
        S = np.bincount(a, w, len(rc)); val[q0:q0 + len(rc)] = np.bincount(a, w * V, len(rc)) / np.maximum(S, 1e-30); m = np.zeros(len(rc)); np.maximum.at(m, a, F); near[q0:q0 + len(rc)] = m
    h = H[rows[:, 0], rows[:, 1]]; near = np.where((h < SEA) & (near < .999), 0, near); near = np.where(near < .999, near * (1 - ease((np.abs(val - h) - .8) / 1.6)), near)      # a bank or a wall behind the pavement stays where it is
    new = h + (val - h) * near; out[rows[:, 0], rows[:, 1]] = new; return out.astype(np.float32)

def under(H, edges, y, tied):
    """No land above a deck. edges: dicts p, a, b, len, wl, wr with the deck's heights y at equal steps; tied: points where a deck meets a street, there the land comes up to the road."""
    P, E, D, plain = streets(); out = H.copy(); roads = np.array([LineString(E[k]['p']) for k in plain], object); W = np.array([max(E[k]['wl'], E[k]['wr']) for k in plain]); tree = STRtree(roads); n = 0
    for e, v in zip(edges, y):
        l = LineString(e['p']); w = max(e['wl'], e['wr']) + 2.6; q = (e['p'] - (I0 * T, J0 * T)) / CELL; a = np.maximum(np.floor(q.min(0) - w / CELL).astype(int), 0); b = np.ceil(q.max(0) + w / CELL).astype(int) + 1; sub = out[a[1]:b[1], a[0]:b[0]]
        if not sub.size: continue
        gx, gz = np.meshgrid(np.arange(a[0], a[0] + sub.shape[1]) * CELL + I0 * T, np.arange(a[1], a[1] + sub.shape[0]) * CELL + J0 * T); pt = shapely.points(gx, gz); s = shapely.line_locate_point(l, pt); at_ = np.interp(s / l.length * (len(v) - 1), np.arange(len(v)), v); end = np.minimum(np.where(e['a'] in tied, s, 99), np.where(e['b'] in tied, l.length - s, 99)); most = at_ - .03 - .3 * ease((end - 3) / 7); hit = (shapely.distance(l, pt) < w) & (s > .01) & (s < l.length - .01) & (sub > most) & (sub < at_ + 4.5)
        i = np.argwhere(hit)
        if not len(i): continue
        r, k = tree.query(pt[hit], 'dwithin', 17); own = np.array([bool({E[plain[j]]['a'], E[plain[j]]['b']} & {e['a'], e['b']}) for j in k], bool); m = shapely.line_locate_point(roads[k], pt[hit][r]); no = np.unique(r[~own & (shapely.distance(pt[hit][r], roads[k]) < W[k] - 1.5) & (m > .01) & (m < shapely.length(roads[k]) - .01)]); hit[tuple(i[no].T)] = False; n += int(hit.sum()); sub[hit] = most[hit]
    print('land taken away under decks: nodes', n); return out

def whole():
    """The land as the tiles have it, in one grid; where there is no tile, the stage `dem`."""
    import s1_read, glob; H = s1_read.dem().copy()
    for f in glob.glob(os.path.join(OUT, 'tiles', '*.bin')):
        i, j = map(int, os.path.basename(f)[:-4].split('_')); d = unpack(f)[1]['h'].reshape(67, 67).astype(int); d[:, 0] = np.cumsum(d[:, 0]); h = np.cumsum(d, 1) / 100.; r, c = (j - J0) * 64, (i - I0) * 64; H[r:r + 65, c:c + 65] = h[1:66, 1:66]
    return H
def into(H, was):
    """Writes a grid back into the tiles, those that change."""
    n = 0; P = np.pad(H, 1, mode='edge'); hot = np.pad(np.abs(H - was) > .004, 1)
    for t in json.load(open(os.path.join(OUT, 'index.json')))['tiles']:
        r, c = (t[1] - J0) * 64, (t[0] - I0) * 64
        if not hot[r:r + 67, c:c + 67].any(): continue
        f = os.path.join(OUT, 'tiles', f'{t[0]}_{t[1]}.bin'); m, a = unpack(f); a = dict(a); h = np.round(P[r:r + 67, c:c + 67] * 100).astype(int); d = np.diff(h, axis=1, prepend=0); d[1:, 0] = np.diff(h[:, 0]); a['h'] = d.astype(np.int16).ravel(); pack(f, m, a); n += 1
    return n

def grade(H):
    t = time.time(); N = Net(H); print('grade: streets', len(N.plain), 'points', N.n, 'crossings', int((N.R > 0).sum()), f'{time.time() - t:.0f}s', flush=True); y, tilt, G = profiles(N); out = lay(H, N, y, tilt, G); d = np.abs(out - H); print('grade: nodes moved more than 5, 20, 50, 100 cm:', *[int((d > v).sum()) for v in (.05, .2, .5, 1)], 'most', round(float(d.max()), 1), f'{time.time() - t:.0f}s', flush=True); return out
if __name__ == '__main__':
    import sys; import s1_read; H = s1_read.dem(); out = grade(H); np.save(os.path.join(ROOT, 'shots', 'hills', 'try.npy'), out)
