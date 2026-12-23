"""Who is on the pavements of the Tenderloin, 6th Street, Civic Center and a few single places, and at midday between the offices: which scene stands where, and the ways round the blocks on which some of them walk.
Reads public/world, public/camps/camps.bin (places for people, tents), public/market/market.json (stands) and, through x_camps.Town, what the builders put into walls and kerbs; writes public/life/life.bin.
Same answer every time. Order after a world rebuild: x_camps, x_market, x_life:  .venv/bin/python pipeline/x_life.py [folder for maps]"""
import collections, subprocess, sys, tempfile, time
import numpy as np, shapely
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from shapely import STRtree
import x_camps as C
from x_camps import ROAD, WALK, YARD, PLAZA, S, STRIP, rnd, pick, rect, mark, busy
from common import *
Q = 2; R = S // Q                            # the map for ways: pixels of the working map a pixel, pixels a metre
# box: south, north, west, east. 'home': where people live outside, as many neighbours; 'work': offices
PARTS = [('home', [(37.7788, 37.7862, -122.4212, -122.4080), (37.7766, 37.7835, -122.4125, -122.4025)]), ('home', [(37.7636, 37.7666, -122.4227, -122.4157), (37.7683, 37.7707, -122.4203, -122.4018)]), ('work', [(37.7845, 37.7965, -122.4062, -122.3935)])]
#        metres along the wall, out from it; people; 1: is counted with those who have it hard
KINDS = dict(seat=(.95, 1.1, 1, 1), door=(2., .75, 1, 1), tent=(.95, 1.1, 1, 1), alone=(1., 1., 1, 1), push=(0, 0, 1, 1), chairs=(2.5, 1.05, 2, 0), cards=(2.2, 1.45, 4, 0), talk=(1.9, 1.75, 3, 0), keeper=(3., 1.35, 1, 0), plant=(1.1, 1.25, 1, 0), play=(4.6, 1.5, 3, 0),
    family=(0, 0, 3, 0), frame=(0, 0, 1, 0), trolley=(0, 0, 1, 0), wheels=(0, 0, 1, 0), sweeper=(3.6, 1.3, 1, 0), picker=(0, 0, 1, 0), outreach=(3.1, 1.6, 3, 0), wagon=(4., 1.5, 5, 0), kitchen=(0, 0, 26, 0), shuttle=(0, 0, 8, 0), office=(1.9, 1.75, 3, 0), badges=(0, 0, 2, 0), lean=(.9, .7, 1, 0))
K = {k: n for n, k in enumerate(KINDS)}; HARD = {k for k, v in KINDS.items() if v[3]}
SHUTTLES = ['Valencia Street', '24th Street', 'Van Ness Avenue', 'Divisadero Street', 'Lombard Street']
class Scene:
    def __init__(s, kind, x, z, yaw, seed, n=0, ring=-1, at=0., flag=0): s.kind, s.x, s.z, s.yaw, s.seed, s.n, s.ring, s.at, s.flag = kind, float(x), float(z), float(yaw), int(seed * 65535), n or KINDS[kind][2], ring, float(at), flag
# ------------------------------------------------------------------ ways round the blocks
SKIRT = .45                                # a wall drawn up to so many metres in front of its outline counts as its plinth: people move out by that much
def drawn(town):
    """Where the walls are really drawn (tools/life/walls.mjs), which may be in front of the outlines: far ones are in the way like everything else, near ones are kept in town.skirt."""
    f = os.path.join(tempfile.mkdtemp(), 'walls.bin'); subprocess.run(['node', os.path.join(ROOT, 'tools', 'life', 'walls.mjs'), f, *(f'{i}_{j}' for i, j in town.tiles)], check=True, cwd=ROOT); q = np.fromfile(f, np.float32).reshape(-1, 4); os.remove(f); os.rmdir(os.path.dirname(f))
    n = np.ceil(np.hypot(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * S * 1.5).astype(int) + 1; k = np.repeat(np.arange(len(q)), n); t = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / np.maximum(1, n[k] - 1); r, c = town.at(q[k, 0] + (q[k, 2] - q[k, 0]) * t, q[k, 1] + (q[k, 3] - q[k, 1]) * t)
    m = np.zeros_like(town.no); m[r, c] = True; m &= ~town.wall; d = ndimage.distance_transform_edt(~town.wall) / S; town.skirt = m & (d <= SKIRT); far = m & (d > SKIRT) & (d < 4); far &= ~town.no; town.no = town.no | far; town.drawn = town.wall | m; return int(far.sum())
def out_of(town, x, z, y, w, depth=1.):
    """How far the wall behind a scene w metres wide at (x, z) is drawn in front of its outline; None if something stands further out than a plinth."""
    g, h = np.meshgrid(np.arange(-w / 2, w / 2 + .05, .1), np.arange(-.1, depth, .06)); m = town.drawn[town.at(x + np.cos(y) * g + np.sin(y) * h, z - np.sin(y) * g + np.cos(y) * h)]
    if (m & (h > SKIRT)).any(): return None
    return max(0., float(h[m].max()) + .04) if m.any() else 0.
def field(town):
    """Metres to the nearest thing that is in the way, for every place one may walk on."""
    no = town.no | town.skirt | town.used | ~np.isin(town.cls, (WALK, PLAZA, YARD)); a, b = no.shape; return ndimage.distance_transform_edt(~no[:a // Q * Q, :b // Q * Q].reshape(a // Q, Q, -1, Q).any((1, 3))) / R
def cell(town, x, z, shape): return np.clip(((np.asarray(z) - town.oz) * R).astype(int), 0, shape[0] - 1), np.clip(((np.asarray(x) - town.ox) * R).astype(int), 0, shape[1] - 1)
def sides(town, E, D, box):
    """Places on the pavement along both sides of every street, one every 30 m: x, z, clearance."""
    out = []
    for e in E:
        if not e['ride'] or e['up'] or e['walk'] <= 0 or e['cls'] in ('motorway', 'motorway_link', 'busway'): continue
        l = shapely.LineString(e['p']); L = l.length; m = l.interpolate(L / 2)
        if L < 12 or not any(b[0] - 40 < m.x < b[2] + 40 and b[1] - 40 < m.y < b[3] + 40 for b in box): continue
        n = max(1, round(L / 30))
        for q in range(n):
            t = e['sa'] + 2 + (L - e['sa'] - e['sb'] - 4) * (q + .5) / n if L > e['sa'] + e['sb'] + 8 else L / 2; p, a, b = (np.array(l.interpolate(v).coords[0]) for v in (t, max(0, t - 1), min(L, t + 1))); d = (b - a) / (np.hypot(*(b - a)) or 1)
            for side, w in ((1, e['wr']), (-1, e['wl'])):
                o = np.arange(w + .4, w + max(e['walk'], 2) + 1.2, .25); X, Z = p[0] - d[1] * side * o, p[1] + d[0] * side * o; c = D[cell(town, X, Z, D.shape)]; k = int(np.argmax(np.minimum(c, 1.2) - .02 * np.arange(len(o))))
                if c[k] >= .5: out.append((X[k], Z[k], c[k], e['name'], side))
    return out
def leg(D, lab, yard, g, town, a, b):
    """The best way over the pavement from a to b, or None if it is much longer than straight on."""
    direct = np.hypot(*(b - a)); m = 14 + direct * .5; lo, hi = np.minimum(a, b) - m, np.maximum(a, b) + m; r0, c0 = (int(v[0]) for v in cell(town, lo[:1], lo[1:], D.shape)); r1, c1 = (int(v[0]) + 1 for v in cell(town, hi[:1], hi[1:], D.shape)); own = lab[r0:r1, c0:c1] == g; num = np.full(own.shape, -1); num[own] = np.arange(own.sum()); cost = 1 + 2.2 * np.clip(1.15 - D[r0:r1, c0:c1], 0, None) ** 2 + 5. * yard[r0:r1, c0:c1]; I, J, V = [], [], []
    for y, x, l in ((0, 1, 1.), (1, 0, 1.), (1, 1, 1.4142), (1, -1, 1.4142)):
        A = (slice(0, own.shape[0] - y), slice(max(0, -x), own.shape[1] - max(0, x))); B = (slice(y, None), slice(max(0, x), own.shape[1] + min(0, x))); m = own[A] & own[B]; I.append(num[A][m]); J.append(num[B][m]); V.append((cost[A][m] + cost[B][m]) / 2 * l / R)
    G = sparse.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (own.sum(),) * 2); (ra, rb), (ca, cb) = cell(town, [a[0], b[0]], [a[1], b[1]], D.shape); i, j = num[ra - r0, ca - c0], num[rb - r0, cb - c0]; most = 2.6 * direct + 22; dist, pre = dijkstra(G, directed=False, indices=i, return_predecessors=True, limit=most)
    if not np.isfinite(dist[j]): return None
    v = [j]
    while v[-1] != i: v.append(pre[v[-1]])
    rr, cc = np.nonzero(own); v = v[::-1]; return np.stack([(cc[v] + c0 + .5) / R + town.ox, (rr[v] + r0 + .5) / R + town.oz], 1)
def rings(town, E, box, D):
    """Closed ways on the pavement round every block: points (n, 2), clearance (n), closed or not."""
    ok = D >= .44; yard = (town.cls == YARD)[::Q, ::Q][:D.shape[0], :D.shape[1]]; lab, _ = ndimage.label(ok, np.ones((3, 3))); by = collections.defaultdict(list); out = []
    for w in sides(town, E, D, box): by[int(lab[cell(town, w[0], w[1], D.shape)])].append(w)
    for g in sorted(by, key=lambda g: (round(by[g][0][0]), round(by[g][0][1]))):
        W = by[g]
        if not g or len(W) < 4: continue
        P = np.array([w[:2] for w in W]); c = P.mean(0); P = P[np.argsort(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]))]; legs = [leg(D, lab, yard, g, town, P[k], P[(k + 1) % len(P)]) for k in range(len(P))]
        gap = [k for k, l in enumerate(legs) if l is None]; runs = [legs] if not gap else [legs[a + 1:b] if b > a else legs[a + 1:] + legs[:b] for a, b in zip(gap, gap[1:] + gap[:1])]
        for run in runs:
            if not run or any(l is None for l in run): continue
            p = np.concatenate([l[:-1] for l in run] + [run[-1][-1:]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
            if s[-1] < 70: continue
            n = int(s[-1] / .5); t = np.linspace(0, s[-1], n); p = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1); mode = 'nearest' if gap else 'wrap'; f = ndimage.gaussian_filter1d(p[:-1] if not gap else p, 3.4, axis=0, mode=mode); f = f if gap else np.vstack([f, f[:1]]); cl = D[cell(town, f[:, 0], f[:, 1], D.shape)]; f = np.where((cl >= .42)[:, None], f, p); cl = D[cell(town, f[:, 0], f[:, 1], D.shape)]
            q = np.asarray(shapely.LineString(f).simplify(.09).coords); a = np.searchsorted(np.r_[0, np.cumsum(np.hypot(*np.diff(f, axis=0).T))], np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); a = np.clip(a, 0, len(f) - 1); a[-1] = len(f) - 1
            out.append(dict(p=q, clear=np.array([cl[max(0, a[k - 1] if k else 0):a[k] + 1].min() for k in range(len(q))]), closed=not gap, lab=g, names=collections.Counter(w[3] for w in W)))
    return out, lab
def along(ring, x, z): l = shapely.LineString(ring['p']); p = shapely.Point(x, z); return l.project(p), l.distance(p)
# ------------------------------------------------------------------ what stands there already
def taken(town):
    """Tents, stands and the places camps keeps for people."""
    def box(x, z, yaw, w, d, back=None):
        g, h = np.meshgrid(np.arange(-w / 2, w / 2 + .05, .1), np.arange(-d / 2 if back is None else -back, d / 2 + .05 if back is None else d - back + .05, .1)); return x + np.cos(yaw) * g + np.sin(yaw) * h, z - np.sin(yaw) * g + np.cos(yaw) * h
    m, a = unpack(os.path.join(ROOT, 'public', 'camps', 'camps.bin')); have = set(town.tiles); pl = []
    for i, j, o, n, p, c in a['run'].reshape(-1, 6):
        if (int(i), int(j)) not in have: continue
        for k in range(o, o + n): w, d = m['size'][a['o_kind'][k]]; town.used[town.at(*box(i * T + a['o_x'][k] / 250, j * T + a['o_z'][k] / 250, a['o_yaw'][k] / 65536 * 2 * np.pi, w, d))] = True
        for k in range(p, p + c): pl.append((int(a['p_kind'][k]), i * T + a['p_x'][k] / 250, j * T + a['p_z'][k] / 250, a['p_yaw'][k] / 65536 * 2 * np.pi))
    f = os.path.join(ROOT, 'public', 'market', 'market.json')
    if os.path.exists(f):
        q = json.load(open(f)); names = q['kinds']
        for key, l in q['tiles'].items():
            if tuple(map(int, key.split('_'))) not in have: continue
            for k, x, z, yaw, w, *_ in l:
                kind = names[k]
                if kind == 'tent': b = box(x, z, yaw, 3.3, 5.2)
                elif kind in ('stand', 'rack', 'bags', 'gum', 'ride', 'flowers'): b = box(x, z, yaw, w + .3, 1.5, .1)
                else: b = box(x, z, yaw, 3.6, 4.)          # carts, with who serves and who buys
                r, c = ((np.asarray(b[1]) - town.oz) * S).astype(int), ((np.asarray(b[0]) - town.ox) * S).astype(int); on = (r >= 0) & (c >= 0) & (r < town.used.shape[0]) & (c < town.used.shape[1]); town.used[r[on], c[on]] = True
    return pl
# ------------------------------------------------------------------ choosing
class Wall:
    """Walls of one block with what C.Front knows about them, asked for free rectangles."""
    def __init__(s): s.F = []
def fronts(town, E, lab, box):
    ot = STRtree([shapely.Point((a + b) / 2) for a, b, _ in town.open]); road = [e for e in E if e['ride'] and not e['up'] and e['cls'] not in ('motorway', 'motorway_link')]; geo = [shapely.LineString(e['p']) for e in road]; tree = STRtree(geo); by = collections.defaultdict(list); stops, hyd = np.array(town.stops).reshape(-1, 2), np.array(town.hydrants).reshape(-1, 2)
    many = collections.Counter(); [many.update((e['a'], e['b'])) for e in road]; ends = {}; [ends.update({e['a']: e['p'][0], e['b']: e['p'][-1]}) for e in road]; cross = np.array([ends[n] for n, c in many.items() if c > 2])
    for f in town.fronts:
        o, u, n, L, id = f; m = o + u * L / 2 + n * 1.2
        if L < 1.9 or not any(b[0] < m[0] < b[2] and b[1] < m[1] < b[3] for b in box): continue
        k = int(tree.nearest(shapely.Point(m))); e = road[k]; q = geo[k].interpolate(geo[k].project(shapely.Point(m)))
        if geo[k].distance(shapely.Point(m)) > max(e['wl'], e['wr']) + e['walk'] + 4 or np.array([q.x - m[0], q.y - m[1]]) @ n < 0: continue
        F = C.Front([town.open[i] for i in ot.query(shapely.LineString([o, o + u * L]), 'dwithin', 5)], town, f); P = F.o + F.t[:, None] * F.u; F.name = e['name']; d = np.min(np.hypot(P[:, None, 0] - cross[None, :, 0], P[:, None, 1] - cross[None, :, 1]), 1); F.corner = d < 12; near = np.zeros(len(F.t), bool)
        for q, r in ((stops, 5.), (hyd, 1.5)):
            if len(q): v = q - F.o; a, b = v @ F.u, v @ F.n; near |= ((np.abs(F.t[:, None] - a[None]) < r) & (b[None] > -1) & (b[None] < 9)).any(1)
        F.near = near; d = np.arange(0, SKIRT + .06, 1 / S); m = town.skirt[town.at(P[:, None, 0] + d[None] * F.n[0], P[:, None, 1] + d[None] * F.n[1])]; F.push = np.where(m.any(1), (m * d[None]).max(1) + .08, 0.); H = np.array([town.height(*p) for p in P[::8] if (int(p[0] // T), int(p[1] // T)) in town.data]); F.steep = np.abs(np.gradient(H)).max() if len(H) > 1 else 0
        l = lab[cell(town, *(P[:, None] + np.array([.8, 1.4, 2.])[None, :, None] * F.n).reshape(-1, 2).T, lab.shape)]; l = l[l > 0]
        if len(l): F.id2 = (round(float(F.o[0]), 1), round(float(F.o[1]), 1)); by[int(np.bincount(l).argmax())].append(F)
    for l in by.values(): l.sort(key=lambda F: F.id2)
    return by
def spot(town, Fs, key, w, d, ban=(1, 2), want=(), corner=False, steep=.07, off=(), gap=0., near=None):
    """A free stretch of wall w metres long, d deep, the strip before it free too; the one with the lowest number. off: places to keep `gap` away from."""
    best = []; g = np.random.default_rng(int(rnd(key, 'spot') * 2 ** 32)); n = max(1, int(w * S) | 1)
    for F in Fs:
        r = g.random(len(F.t))
        if F.L < w + .1 or F.steep > steep: continue
        push = ndimage.maximum_filter1d(F.push, n); ok = ndimage.minimum_filter1d(F.clear, n) >= d + STRIP + push; ok &= ~ndimage.maximum_filter1d(np.isin(F.what, ban).astype(np.uint8), n).astype(bool) & ~ndimage.maximum_filter1d(F.near.astype(np.uint8), n).astype(bool) & (F.t > w / 2) & (F.t < F.L - w / 2) & (F.yard < 2.7) & (np.arange(len(F.t)) % 4 == 0)
        if not corner: ok &= ~F.corner
        k = np.flatnonzero(ok)
        if len(k): v = r[k] - (.5 * np.isin(F.what[k], want) if want else 0) - (.4 * F.corner[k] if corner == 2 else 0); best += [(float(a), F, float(F.t[q]), float(push[q])) for a, q in zip(v, k)]
    best.sort(key=lambda b: (b[0], b[1].id2, b[2]))
    for _, F, u, e in best[:400]:
        p = F.o + F.u * u + F.n * e
        if off and min(np.hypot(p[0] - q[0], p[1] - q[1]) for q in off) < gap or near is not None and np.hypot(p[0] - near[0], p[1] - near[1]) > near[2] or busy(town, F, u - w / 2, u + w / 2, d + e + 1.2): continue
        mark(town, F, u - w / 2, u + w / 2, d + e); return F, u, p, float(np.arctan2(*F.n))
    return None
def home(town, E, box, places, tell):
    """Tenderloin and the like: people of the camps' places, and at least as many neighbours in the same block."""
    D = field(town); ring0, lab = rings(town, E, box, D); W = fronts(town, E, lab, box); out = []; block = lambda x, z: next((int(v) for r in (.3, .8, 1.4, 2.) for v in lab[cell(town, x + r * np.cos(A8), z + r * np.sin(A8), lab.shape)] if v), 0); per = collections.defaultdict(lambda: [0, 0])
    def add(s, b): out.append(s); s.block = b; per[b][0 if s.kind in HARD else 1] += s.n; return s
    n = lambda y: np.array([np.sin(y), np.cos(y)]); T_ = lambda y: np.array([np.cos(y), -np.sin(y)]); seats = [(x, z, y) for k, x, z, y in places if k == 1]; lying = [q[1:] for q in places if q[0] in (1, 2)]; busyseat = set(); shut = 0
    for x, z, y in seats:           # outreach workers with somebody who sits at a wall: where the pavement is wide enough
        b = block(x + np.sin(y) * .8, z + np.cos(y) * .8); o = [s for s in out if s.kind == 'outreach']; p = np.array([x, z]) - n(y) * .3; e = out_of(town, *p, y, 2.6, 1.5); u = T_(y);
        if e is None: continue
        p = p + n(y) * e; d = np.arange(.35, 1.6 + STRIP, .12); a = np.arange(-.6, 2.5, .2)
        g = town.at(*(p + (a[:, None, None] * u + d[None, :, None] * n(y)).reshape(-1, 2)).T); hit = town.no[g] | town.used[g]
        if rnd('out', round(x, 1), round(z, 1)) < .5 and not hit.any() and all(np.hypot(s.x - x, s.z - z) > 150 for s in o) and not any(q != (x, z, y) and abs((np.array(q[:2]) - p) @ u - 1) < 2.6 and np.hypot(q[0] - x, q[1] - z) < 4.5 for q in lying): add(Scene('outreach', *p, y, rnd('o', round(x, 1), round(z, 1)), 3), b); g = town.at(*(p + (a[:, None, None] * u + np.arange(0, 1.6, .1)[None, :, None] * n(y)).reshape(-1, 2)).T); town.used[g] = True; busyseat.add((x, z, y))
    for k, x, z, y in places:
        r = rnd('keep', round(x, 1), round(z, 1)); b = block(x + np.sin(y) * .8, z + np.cos(y) * .8); s = rnd('seed', round(x, 2), round(z, 2)); p = np.array([x, z])
        if k < 3:
            e = out_of(town, *(p - n(y) * (.36 if k == 2 else .3)), y, 2. if k == 2 else 1.)
            if e is None: shut += 1; continue
            p = p + n(y) * e
        if k == 1:
            if (x, z, y) in busyseat or r > .58: continue
            f = sum(1 << i for i, sg in enumerate((1, -1)) if any(.5 < ((np.array(q[:2]) - p) @ T_(y)) * sg < 1.7 and np.hypot(q[0] - x, q[1] - z) < 1.8 and q not in busyseat and rnd('keep', round(q[0], 1), round(q[1], 1)) <= .58 for q in seats)); e = town.at(*(p + np.array([[u * T_(y) + (w - .3) * n(y) for w in (.12, .26, .4, .6)] for u in (-.62, -.47, -.32, .32, .47, .62)]).reshape(-1, 2)).T); f |= 4 * bool((town.used[e] | town.no[e]).any()); add(Scene('seat', *(p - n(y) * .3), y, s, flag=f), b)
        elif k == 2 and r < .72: add(Scene('door', *(p - n(y) * .36), y, s), b)
        elif k == 0 and r < .6: add(Scene('tent', *(p - n(y) * .3), y, s), b)
        elif k == 3 and r < .5: add(Scene('alone', x, z, y, s, flag=pick([0, 0, 1, 1, 2, 2], r * 2)), b)       # talking to himself, bent over, half bent over
        if k in (0, 1, 2) and out and out[-1].x and np.hypot(out[-1].x - x, out[-1].z - z) < .5 or k == 3: a, d = [(.95, 1.1), (.95, 1.1), (2., .75), (.8, .8)][k]; g, h = np.meshgrid(np.arange(-a / 2, a / 2, .1), np.arange(-.3 if k < 3 else -.4, d - .3, .1)); c = p + g[..., None] * T_(y) + h[..., None] * n(y); town.used[town.at(c[..., 0], c[..., 1])] = True
    name = lambda b: collections.Counter(F.name for F in W[b]).most_common(1)[0][0]; order = sorted((b for b in W if sum(F.L for F in W[b]) > 40), key=lambda b: W[b][0].id2); off = collections.defaultdict(list); ring_of = ways_of(ring0)
    kitchens(town, W, add, tell) if len(town.tiles) > 25 else 0
    for b in order:                 # loaded carts first: they count with the others
        hard = per[b][0]
        if b in ring_of and hard >= 4 and rnd('push', W[b][0].id2) < .62: add(Scene('push', 0, 0, 0, rnd('ps', W[b][0].id2), ring=b, at=rnd('pa', W[b][0].id2)), b)
    # neighbours: until there are more of them than of the others, a mixture that is drawn for each block. (what, how often, how many a block at most, further apart than)
    STILL = [('chairs', 5, 3, 24), ('cards', 2.6, 1, 85), ('talk', 5, 3, 18), ('keeper', 4, 2, 30), ('plant', 2.4, 1, 55), ('play', 2.2, 1, 120), ('lean', 2.4, 2, 20), ('sweeper', 2.4, 1, 100), ('wagon', 1.4, 1, 230)]; WALKS = [('family', 5, 3), ('frame', 2.6, 1), ('trolley', 3.6, 2), ('wheels', 1.5, 1), ('picker', 1.3, 1)]
    for b in order:
        key = W[b][0].id2; hard = per[b][0]; L = sum(F.L for F in W[b]); want = max(1.25 * hard + 2, L / 34 if hard else L / 60); have = collections.Counter(s.kind for s in out if getattr(s, 'block', 0) == b); dead = set()
        for i in range(60):
            if per[b][1] >= want: break
            opt = [(k, w) for k, w, m, _ in STILL if have[k] < m and k not in dead and (k != 'wagon' or hard > 3)] + ([(k, w) for k, w, m in WALKS if have[k] < m] if b in ring_of else [])
            if not opt: break
            q = rnd('what', key, i) * sum(w for _, w in opt); kind = opt[-1][0]
            for k, w in opt:
                q -= w
                if q < 0: kind = k; break
            sd = rnd('n', key, i)
            if kind in ('family', 'frame', 'trolley', 'wheels', 'picker'): have[kind] += 1; add(Scene(kind, 0, 0, 0, sd, {'family': pick([2, 2, 3, 3, 3, 4], rnd('f', key, i))}.get(kind, 1), b, rnd('a', key, i)), b); continue
            m = pick([1, 2, 2, 3], rnd('c', key, i)) if kind == 'chairs' else pick([2, 2, 3], rnd('c', key, i)) if kind == 'talk' else pick([3, 4], rnd('c', key, i)) if kind == 'cards' else 0; w, d, *_ = KINDS[kind]
            if kind == 'chairs': w = .8 * m + .35
            g = next(g for k, _, _, g in STILL if k == kind); s = spot(town, W[b], (key, i, kind), w, d, ban={'keeper': (1, 2), 'lean': (1, 2, 3)}.get(kind, (1, 2)), want={'keeper': (3,), 'plant': (5, 0), 'chairs': (0, 4, 5), 'lean': (0, 4)}.get(kind, ()), corner=2 if kind in ('cards', 'talk') else kind == 'lean', off=off[kind], gap=g)
            if not s: dead.add(kind); continue
            have[kind] += 1; off[kind].append(s[2]); add(Scene(kind, *s[2], s[3], sd, m), b)
    D = field(town); ring1, lab1 = rings(town, E, box, D); follow(town, out, ring0, ring1, tell); tell(shut, 'places of camps inside a wall'); balance = [(b, *per[b]) for b in order if per[b][0]]; tell(f"people outside {sum(p[0] for p in per.values())}, neighbours and helpers {sum(p[1] for p in per.values())}; blocks with fewer neighbours: {[(name(b), h, s) for b, h, s in balance if s < h]}"); return out, ring1
A8 = np.arange(8) * np.pi / 4
def length(r): return shapely.LineString(r['p']).length
def ways_of(ways):
    """The longest way of every block; not closed: whoever walks there turns round at its end."""
    out = {}
    for r in ways:
        if (r['closed'] or length(r) > 85) and (r['lab'] not in out or length(r) > length(out[r['lab']])): out[r['lab']] = r
    return out
def follow(town, out, old, new, tell):
    """The ways were worked out again with everybody in place: gives those who walk the new number of theirs."""
    lost = 0
    for s in list(out):
        if s.ring < 0: continue
        o = ways_of(old)[s.ring]; p = o['p'][len(o['p']) // 3]; c = [(along(r, *p)[1], k) for k, r in enumerate(new) if r['closed'] or length(r) > 60]; d, k = min(c) if c else (99, -1)
        if d > 2.5: out.remove(s); lost += 1; continue
        s.ring = k; r = new[k]; l = shapely.LineString(r['p']); q = l.interpolate(s.at, normalized=True); s.at *= l.length; s.x, s.z = q.x, q.y
    if lost: tell(f'{lost} walkers without a way round their block')
def kitchens(town, W, add, tell):
    """Two doors where a meal is given out: a table at a wall, and a line of places along it. The longest free walls of these streets."""
    did = []
    for street, least, most, west, east in (('Golden Gate Avenue', 18, 24, -122.4170, -122.4095), ('Ellis Street', 12, 16, -122.4170, -122.4100), ('Eddy Street', 12, 16, -122.4170, -122.4100)):
        best = None; west, east = (float(project(v, 37.783)[0]) for v in (west, east))
        for b in W:
            for F in W[b]:
                if F.name != street or F.L < 15 or F.steep > .045 or not west < F.o[0] < east: continue
                for way in (1, -1):
                    for a in np.arange(3.4, F.L - 9, .5):          # a: where the line begins, measured from the end the line runs away from
                        t = lambda v: v if way > 0 else F.L - v; u = [t(a - 3.2), t(a + .2)]; v = F.span(min(u), max(u))
                        if (F.clear - F.push)[v].min() < 2.0 + STRIP or np.isin(F.what[v], (2,)).any() or F.near[v].any() or town.used[town.at(*rect(F, min(u), max(u), 2.))].any(): continue
                        slot, x = [], a + .75
                        while x < F.L - .4 and len(slot) < most:
                            e = t(x); v = F.span(e - .32, e + .32)
                            if (F.clear - F.push)[v].min() >= .85 + STRIP and not np.isin(F.what[v], (1, 2)).any() and not F.near[v].any() and not town.used[town.at(*rect(F, e - .3, e + .3, .85))].any(): slot.append(x); x += .70 + .1 * rnd('gap', street, len(slot))
                            else: x += .2
                        if len(slot) < least: continue
                        d = np.isin(F.what[F.span(min(t(a - 3.5), t(a + .5)), max(t(a - 3.5), t(a + .5)))], (1,)).any(); v = len(slot) - .25 * (slot[-1] - a - .72 * len(slot)) + 4 * d - .02 * abs(F.L / 2 - a); v -= 6 * any(np.hypot(*(F.o - q)) < 160 for q in did)
                        if best is None or v > best[0] + 1e-6: best = (v, b, F, way, a, slot)
        if not best or len(did) > 1: tell(f'no kitchen on {street}') if not best else 0; continue
        _, b, F, way, a, slot = best; t = lambda v: v if way > 0 else F.L - v; e = float(F.push[F.span(min(t(a - 3.3), t(slot[-1] + .3)), max(t(a - 3.3), t(slot[-1] + .3)))].max()); p = F.o + F.u * t(a) + F.n * e; did.append(F.o); s = Scene('kitchen', *p, float(np.arctan2(*F.n)), rnd('kitchen', street), len(slot) + 4, flag=int(way * (F.u[0] * F.n[1] - F.u[1] * F.n[0]) < 0)); s.pts = np.array([F.o + F.u * t(x) + F.n * (.44 + e) for x in slot]); add(s, b); mark(town, F, min(t(a - 3.3), t(a + .3)), max(t(a - 3.3), t(a + .3)), 2. + e); [mark(town, F, t(x) - .36, t(x) + .36, .85 + e) for x in slot]; tell(f'kitchen on {street}: {len(slot)} places over {slot[-1] - a:.0f} m, lat {unproject(*p)[1]:.5f} lon {unproject(*p)[0]:.5f}')
def work(town, E, box, places, tell):
    """Around the offices: people with badges, standing with a cup of coffee and walking, most at midday."""
    D = field(town); ring0, lab = rings(town, E, box, D); W = fronts(town, E, lab, box); out = []; order = sorted((b for b in W if sum(F.L for F in W[b]) > 60), key=lambda b: W[b][0].id2); has = ways_of(ring0); off = []
    for b in order:
        key = W[b][0].id2; L = sum(F.L for F in W[b])
        for i in range(int(min(5, L / 75 + rnd('m', key)))):
            s = spot(town, W[b], (key, i, 'office'), 1.9, 1.75, off=off, gap=26, steep=.09)
            if s: off.append(s[2]); out.append(Scene('office', *s[2], s[3], rnd('of', key, i), pick([2, 2, 3, 3, 4], rnd('on', key, i))))
        if b in has: out += [Scene('badges', 0, 0, 0, rnd('bd', key, i), pick([1, 2, 2, 3], rnd('bn', key, i)), b, rnd('ba', key, i)) for i in range(int(min(5, L / 110 + .7)))]
        if rnd('sw', key) < .2 and (s := spot(town, W[b], (key, 'sweeper'), 3.6, 1.3)): out.append(Scene('sweeper', *s[2], s[3], rnd('sws', key)))
    D = field(town); ring1, _ = rings(town, E, box, D); follow(town, out, ring0, ring1, tell); return out, ring1
def shuttles(E, tell):
    """Bus stops at which commuters wait for a shuttle: every few blocks on the streets where these run."""
    G = [e for e in E if e['name'] in SHUTTLES and e['ride']]; geo = [shapely.LineString(e['p']) for e in G]; tree = STRtree(geo); out = []; at = []; tiles = {(int((x + a) // T), int((z + b) // T)) for e in G for x, z in e['p'] for a in (-15, 15) for b in (-15, 15)}
    for i, j in sorted(tiles):
        f = f'{OUT}/tiles/{i}_{j}.bin'
        if not os.path.exists(f): continue
        a = unpack(f)[1]
        if 'p_kind' in a: at += [(i * T + x / 50, j * T + z / 50, y / 65536 * 2 * np.pi) for x, z, k, y in zip(a['p_pos'][::2], a['p_pos'][1::2], a['p_kind'], a['p_yaw']) if k == 7]
    for x, z, y in sorted(at, key=lambda p: rnd('sh', round(p[0]), round(p[1]))):
        k = int(tree.nearest(shapely.Point(x, z))); e = G[k]; l = geo[k]; s = l.project(shapely.Point(x, z)); a, b = (np.array(l.interpolate(np.clip(s + v, 0, l.length)).coords[0]) for v in (-1, 1)); d = b - a
        if l.distance(shapely.Point(x, z)) > max(e['wl'], e['wr']) + 3 or abs(np.array([np.sin(y), np.cos(y)]) @ d) > .5 * np.hypot(*d) or any(np.hypot(x - o.x, z - o.z) < (430 if o.name == e['name'] else 150) for o in out): continue
        out.append(Scene('shuttle', x, z, y, rnd('shs', round(x), round(z)), pick([5, 6, 7, 8, 9], rnd('shn', round(x), round(z))))); out[-1].name = e['name']
    tell(f"shuttle stops {dict(collections.Counter(o.name for o in out))}"); return out
# ------------------------------------------------------------------ writing
def save(scenes, ways):
    """Scenes sorted by tile. run: tile i j, first scene, how many. Ways: whole centimetres from the first point on, clearance in 5 cm. A kitchen's line lies among the ways: closed 2."""
    t = lambda s: (int(s.x // T), int(s.z // T)); scenes.sort(key=lambda s: (t(s), round(s.x, 2), round(s.z, 2), s.kind)); used = sorted({s.ring for s in scenes if s.ring >= 0}); new = {r: k for k, r in enumerate(used)}; W = [(ways[r]['p'], ways[r]['clear'], int(ways[r]['closed'])) for r in used]
    for s in scenes:
        s.way = new.get(s.ring, -1)
        if hasattr(s, 'pts'): s.way = len(W); W.append((s.pts, np.full(len(s.pts), 1.), 2))
    run = []; [run.append([*t(s), k, 1]) if not run or tuple(run[-1][:2]) != t(s) else run[-1].__setitem__(3, run[-1][3] + 1) for k, s in enumerate(scenes)]; first, step, wide, head = [], [], [], []
    for p, c, closed in W: q = np.round(np.asarray(p) * 100).astype(np.int64); first += list(q[0]); d = np.diff(q, axis=0); assert np.abs(d).max(initial=0) < 32767; step += list(d.ravel()); wide += list(np.clip(np.floor(c / .05), 0, 255)); head += [len(q), closed]
    a = lambda f, d: np.array([f(s) for s in scenes], d); return pack(os.path.join(ROOT, 'public', 'life', 'life.bin'), dict(kinds=list(KINDS), size=[v[:2] for v in KINDS.values()], hard=[k for k in KINDS if k in HARD]), dict(run=np.array(run, np.int32).ravel(), kind=a(lambda s: K[s.kind], np.uint8), x=a(lambda s: s.x, np.float32), z=a(lambda s: s.z, np.float32), yaw=a(lambda s: round(s.yaw / (2 * np.pi) * 65536) % 65536, np.uint16), seed=a(lambda s: s.seed, np.uint16), n=a(lambda s: s.n, np.uint8), flag=a(lambda s: s.flag, np.uint8), way=a(lambda s: s.way, np.int16), at=a(lambda s: s.at, np.float32),
        w_head=np.array(head, np.uint16), w_first=np.array(first, np.int32), w_step=np.array(step, np.int16), w_wide=np.array(wide, np.uint8)))
def draw(town, scenes, ways, path):
    from PIL import Image, ImageDraw
    c = np.array([(70, 70, 76), (176, 172, 164), (120, 140, 110), (96, 140, 84), (190, 180, 150), (220, 210, 170), (70, 110, 70), (90, 150, 110), (200, 188, 170), (110, 108, 104), (120, 150, 190)], np.uint8)[np.minimum(town.cls, 10)]; c[town.used] = c[town.used] // 2 + np.array([20, 50, 110], np.uint8); c[town.no & np.isin(town.cls, (WALK, PLAZA, YARD))] = (190, 100, 190); c[town.wall] = (52, 44, 40); im = Image.fromarray(c[::2, ::2]); d = ImageDraw.Draw(im); P = lambda x, z: ((x - town.ox) * S / 2, (z - town.oz) * S / 2); g = np.random.default_rng(2)
    for r in ways: d.line([P(*p) for p in r['p']], tuple(int(v) for v in g.integers(120, 255, 3)) if r['closed'] else (255, 0, 0), 1)
    for s in scenes:
        x, z = P(s.x, s.z); col = (255, 90, 60) if s.kind in HARD else (90, 255, 120) if s.kind not in ('outreach', 'wagon', 'sweeper', 'picker', 'kitchen') else (90, 200, 255); d.ellipse([x - 3, z - 3, x + 3, z + 3], col); d.text((x + 5, z - 5), s.kind + str(s.n), col)
        if hasattr(s, 'pts'): [d.ellipse([a - 1, b - 1, a + 1, b + 1], (255, 255, 0)) for a, b in (P(*p) for p in s.pts)]
    im.save(path)
def main():
    t0 = time.time(); tell = lambda *a: print(*a, flush=True); E, _ = C.graph(); scenes, ways = [], []
    for k, (what, boxes) in enumerate(PARTS):
        box = []
        for la0, la1, lo0, lo1 in boxes: x0, z0 = project(lo0, la1); x1, z1 = project(lo1, la0); box.append((float(x0), float(z0), float(x1), float(z1)))
        town = C.Town(box); town.used[:] = False; tell(drawn(town), 'cells of walls in front of their outlines'); pl = [p for p in taken(town) if any(b[0] - 20 < p[1] < b[2] + 20 and b[1] - 20 < p[2] < b[3] + 20 for b in box)]; out, r = (home if what == 'home' else work)(town, E, box, pl, tell); tell(what, len(town.tiles), 'tiles', len(r), 'ways', sum(q['closed'] for q in r), 'closed', dict(collections.Counter(s.kind for s in out)), f'{time.time() - t0:.0f}s')
        if len(sys.argv) > 1: draw(town, out, r, os.path.join(sys.argv[1], f'part{k}.png'))
        for s in out: s.ring += len(ways) if s.ring >= 0 else 0
        scenes += out; ways += r; del town
    scenes += shuttles(E, tell); n = save(scenes, ways); tell(len(scenes), 'scenes', sum(s.n for s in scenes), 'people', n, 'bytes', f'{time.time() - t0:.0f}s')
if __name__ == '__main__': main()
