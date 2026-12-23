"""Back gardens: a fence along every lot line that has one, what each garden is made of, and the real trees in it, as the laser survey saw them.
Reads raw/stage/parcels.pkl (the city's lot lines), raw/heights.npz and public/world/tiles, changes none of them and writes public/yards/yards.bin. Run it after a rebuild of the city, x_parks.py or x_heights.py (about 3 min):
  .venv/bin/python -W ignore pipeline/x_yards.py [--on] [--try i,j ..]      (--on goes on where a run was stopped, --try writes nothing and draws these tiles to raw/yards_<i>_<j>.png)
Per tile, lengths from the tile's corner. run: i, j, then for fences, gardens and trees the first one and how many, then how many of the gardens are the tile's own (the others only reach into it).
  f_at x0 z0 x1 z1 (1/200 m, 32 m added: as in marks.bin)   f_how: look (3 bits) | on a street 8 | height over 1.5 m in decimetres << 4
  g_at x z of the middle of the house's back wall as the garden sees it   g_yaw the way from there into the garden (65536 to a turn, atan2(dx, dz))   g_size deep, half width, patio: from, to across (decimetres, the last two signed)   g_look: seed
  t_at x z   t_kind t_size t_high t_wide as in the tiles"""
import glob, multiprocessing as mp, pickle, sys, zlib
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage; from scipy.spatial import cKDTree
from common import *
ROAD, WALK, YARD, GRASS, PATH, SAND, WOOD, PITCH, PLAZA, SERVICE, WATER = range(11); S, M = 4, 40      # pixels a metre; how much is seen around a tile
HOME = (0, 1, 2, 3)      # kinds of houses that have gardens: victorian, stucco, box, modern_res
PLANE, EVER, BLOSSOM, GINKGO, FAN, DATE, GUM, CYPRESS, PINE, OLIVE, CORD, REDWOOD = range(12)
dice = lambda *s: zlib.crc32('/'.join(map(str, s)).encode()) / 2**32

def tile(i, j, keep={}):
    if (i, j) not in keep:
        p = f'{OUT}/tiles/{i}_{j}.bin'; keep[i, j] = unpack(p) if os.path.exists(p) else None
        if len(keep) > 24: del keep[next(iter(keep))]
    return keep[i, j]
class View:
    """Rasters of a tile and what lies around it: which ground, which lot, which house."""
    def __init__(s, i, j):
        s.x0, s.z0 = i * T - M, j * T - M; n = s.n = int((T + 2 * M) * S); m4, w4 = M // 4, 64; big = np.full((3 * w4, 3 * w4), WATER, np.uint8)
        for a_ in range(3):
            for b_ in range(3):
                t = tile(i + a_ - 1, j + b_ - 1)
                if t: big[b_ * w4:(b_ + 1) * w4, a_ * w4:(a_ + 1) * w4] = t[1]['cell'].reshape(64, 64)
        big = big[w4 - m4:2 * w4 + m4, w4 - m4:2 * w4 + m4]; cls = Image.fromarray(np.where(big == 255, WATER, big).astype(np.uint8).repeat(4 * S, 0).repeat(4 * S, 1)); d = ImageDraw.Draw(cls); bl = Image.new('I', (n, n), 0); e = ImageDraw.Draw(bl); s.kind, s.trees, s.ids = [-1], [], [0]; px = lambda q: ((np.asarray(q) - (s.x0, s.z0)) * S - .5).ravel().tolist()
        for a_ in (-1, 0, 1):
            for b_ in (-1, 0, 1):
                t = tile(i + a_, j + b_)
                if not t: continue
                m, a = t; X, Z = (i + a_) * T, (j + b_) * T
                P, I = a['gp'].reshape(-1, 2) * (T / 65535) + [X, Z], a['gi'].astype(int)
                for k, o, w in sorted(m['groups'], key=lambda g: g[0] == ROAD):
                    F = P[I[o:o + w]].reshape(-1, 3, 2); lo, hi = F.min(1), F.max(1)
                    for f in F[(hi[:, 0] > s.x0) & (lo[:, 0] < s.x0 + n / S) & (hi[:, 1] > s.z0) & (lo[:, 1] < s.z0 + n / S)]: d.polygon(px(f), int(k))
                if 't_pos' in a: s.trees.append(a['t_pos'].reshape(-1, 2) / 50 + [X, Z])
                if 'b_h' not in a: continue
                P = a['b_pts'].reshape(-1, 2) / 50 + [X, Z]; o = r = 0
                for b in range(len(a['b_h'])):
                    rings = a['b_ring'][r:r + int(a['b_rings'][b])]; g = P[o:o + int(rings[0])]; o += int(rings.sum()); r += len(rings)
                    if a['b_kind'][b] == 10 or a['b_min'][b] / 50 > 2.6 or g.min(0)[0] > s.x0 + n / S or g.min(0)[1] > s.z0 + n / S or g.max(0)[0] < s.x0 or g.max(0)[1] < s.z0: continue
                    s.kind.append(int(a['b_kind'][b])); s.ids.append(bool(((TAKEN[:, 0] - g[:, 0].mean()) ** 2 + (TAKEN[:, 1] - g[:, 1].mean()) ** 2 < TAKEN[:, 2] ** 2).any())); e.polygon(px(g), len(s.kind) - 1)
        s.cls, s.b = np.asarray(cls), np.asarray(bl); s.kind = np.array(s.kind); s.off = ndimage.distance_transform_edt(s.b == 0) / S; s.trees = np.concatenate(s.trees) if s.trees else np.zeros((0, 2))
    def lots(s, near):
        im = Image.new('I', (s.n, s.n), 0); d = ImageDraw.Draw(im); [d.polygon(((np.asarray(LOTS[k].exterior.coords) - (s.x0, s.z0)) * S - .5).ravel().tolist(), int(k) + 1) for k in near]; s.id = np.asarray(im)
    def at(s, p): q = np.floor((p - (s.x0, s.z0)) * S).astype(int).clip(0, s.n - 1); return q[..., 1], q[..., 0]

def garden(s, k, fine):
    """Fences and gardens of one lot."""
    g = LOTS[k]; box = g.bounds; F, G = [], []; p = np.asarray(shapely.geometry.polygon.orient(g.simplify(.15)).exterior.coords); e = np.diff(p, axis=0); L = np.hypot(*e.T); ok = L > .3; p, e, L = p[:-1][ok], e[ok], L[ok]; u = e / L[:, None]; out = np.stack([u[:, 1], -u[:, 0]], 1)
    smp = []      # one row a step along the edge: edge, metres along it, place
    for q in range(len(L)): t = (np.arange(max(1, int(L[q] / .25))) + .5) * L[q] / max(1, int(L[q] / .25)); smp.append(np.c_[np.full(len(t), q), t, p[q] + t[:, None] * u[q]])
    smp = np.concatenate(smp); E = smp[:, 0].astype(int); at = smp[:, 2:]; o = out[E]; oid = s.id[s.at(at + o * .7)]; oc = s.cls[s.at(at + o * .7)]; ic = s.cls[s.at(at - o * .7)]; street = (oid == 0) & np.isin(oc, (ROAD, WALK, PLAZA, SERVICE, PATH)) | np.isin(oc, (ROAD, WALK))
    d = np.arange(.25, 14, .5); ray = at[:, None] - o[:, None] * d[None, :, None]; r = s.at(ray); hit = (s.b[r] > 0) & (s.id[r] == k + 1); far = np.where(hit.any(1), d[hit.argmax(1)], 99.)
    n, plane = None, 1e9; best = 0
    for q in range(len(L)):
        w = street & (out[E] @ out[q] > .9)
        if w.sum() * .25 < 2.5: continue
        v = (far[w] < 9).mean() - np.median(np.minimum(far[w], 14)) * .02 + min(w.sum(), 60) * .001
        if v > best: best, n = v, out[E[w]].mean(0)
    x0, z0 = np.floor((np.array(box[:2]) - (s.x0, s.z0)) * S).astype(int).clip(0); x1, z1 = np.ceil((np.array(box[2:]) - (s.x0, s.z0)) * S).astype(int).clip(0, s.n); cut = np.s_[z0:z1, x0:x1]; mine = s.id[cut] == k + 1; Y, X = np.mgrid[z0:z1, x0:x1]; Q = np.stack([(X + .5) / S + s.x0, (Y + .5) / S + s.z0], -1); own = mine & (s.b[cut] > 0)
    if not own.any(): return F, G
    if n is not None: n /= np.hypot(*n); plane = np.percentile(Q[own] @ n, 97)
    # --- the fences
    back = at @ n < plane - .4 if n is not None else np.ones(len(at), bool); off = s.off[s.at(at)]; good = np.array([v - 1 in fine for v in oid.tolist()]); side = s.off[s.at(at + o * .9)], s.off[s.at(at - o * .9)]
    inner = (oid != k + 1) & ~street & ((oid != 0) & (oc == YARD) & (~good | (k + 1 < oid)) | np.isin(oc, (GRASS, WOOD))); outer = street & (far > np.where(o @ n > .9, 9, 3.2) if n is not None else far > 3.2) & (s.off[s.at(at + o * 1.)] > .3); w = back & (off > .35) & (ic == YARD) & (inner | outer) & ~((side[0] < .1) & (side[1] < .1)); look = dice(k, 'f')
    for q in range(len(L)):
        m = np.flatnonzero(E == q); v = ndimage.binary_closing(np.pad(w[m], 3), iterations=2)[3:-3]; lab, c = ndimage.label(v)
        for z in range(1, c + 1):
            z = m[lab == z]; t0, t1 = smp[z[0], 1] - .125, smp[z[-1], 1] + .125
            if t1 - t0 < .9: continue
            if z[0] > m[0]: t0 -= .3
            if z[-1] < m[-1]: t1 += .3
            F.append((*(p[q] + u[q] * t0), *(p[q] + u[q] * t1), k, bool(outer[z].mean() > .5)))
    # --- the garden: open ground behind the front of the house
    free = mine & (s.cls[cut] == YARD) & (s.off[cut] > .2)
    if n is not None: free &= Q @ n < plane - .6
    else: n = -out[L.argmax()]
    lab, c = ndimage.label(ndimage.binary_opening(free, ndimage.generate_binary_structure(2, 1), iterations=3))
    if not c: return F, G
    a = np.bincount(lab.ravel()); a[0] = 0
    turn = max(((L[q], u[q] * np.sign(u[q] @ n)) for q in range(len(L)) if abs(u[q] @ n) > .8), key=lambda v: v[0], default=(0, n))[1]; into = -turn; across = np.array([-into[1], into[0]])      # along the lot's side lines
    for z in np.argsort(-a)[:2]:
        if a[z] / S / S < 9: break
        q = Q[lab == z]; v, h = q @ into, q @ across; h0, h1 = np.percentile(h, (.5, 99.5)); v1 = np.percentile(v, 99.7); bins = ((h - h0) / .5).astype(int).clip(0, max(0, int((h1 - h0) / .5))); top = np.full(bins.max() + 1, 1e9); np.minimum.at(top, bins, v)      # where the wall of the house is, for every half metre across
        lev = np.round(top * 2.5); run = max(((sum(1 for _ in g_), k_) for k_, g_ in ((k_, list(g_)) for k_, g_ in __import__('itertools').groupby(range(len(lev)), key=lambda b: lev[b]))), key=lambda b: b[0])[1] if len(lev) else 0; B = np.flatnonzero(np.abs(top - run / 2.5) < .7); v0 = top[B].min() if len(B) else v.min(); t0, t1 = (h0 + B.min() * .5, min(h1, h0 + B.max() * .5 + .5)) if len(B) else (h0, h1)
        low = v.min(); mid = (h0 + h1) / 2; deep = v1 - v0; G.append((*(into * v0 + across * mid), np.arctan2(into[0], into[1]), min(deep, 25.4), min((h1 - h0) / 2, 25.4), t0 - mid, t1 - mid, k, a[z] / S / S, v0 - low))
    return F, G

def crowns(s, i, j):
    """The trees on yard ground, none where one stands already."""
    import x_parks as X
    x0, z0 = i * T, j * T; e = [(x0, z0), (x0 + T, z0), (x0 + T, z0 + T), (x0, z0 + T)]; oz, ox = int(z0) - 12 - int(J0 * T), int(x0) - 12 - int(I0 * T); w = int(T) + 24; NZ, NX = H['top'].shape
    if oz < 0 or ox < 0 or oz + w > NZ or ox + w > NX: return []
    top = H['top'][oz:oz + w, ox:ox + w].copy(); flag = H['flag'][oz:oz + w, ox:ox + w]; c = (np.arange(w) + .5); q = np.stack(np.meshgrid(c + x0 - 12, c + z0 - 12), -1); off = s.off[s.at(q)]; top[(off < .9) & (top > 0)] = 1; soil = s.cls[s.at(q)] == YARD
    if not soil.any(): return []
    top[~ndimage.binary_dilation(soil, iterations=4) & (top > 0)] = 1; leaf = ndimage.uniform_filter(((flag & 9) > 0).astype(float), 5)
    class Cut:
        def __getitem__(_, c): return top
    if not (top > 35).any(): return []
    C = X.crowns({'top': Cut()}, e); out = []; near = cKDTree(s.trees) if len(s.trees) else None
    for x, z, h, r in C:
        r0, c0 = s.at(np.array([x, z]))
        if s.cls[r0, c0] != YARD or s.off[r0, c0] < .7 or leaf[int(z - z0 + 12), int(x - x0 + 12)] < .28 or h > 34 or np.hypot(*(NOT - (x, z)).T).min() < 2: continue
        if near is not None and near.query((x, z))[0] < max(2.6, r * .9): continue
        v = dice(int(x * 4), int(z * 4)); slim = h / max(r, .8)
        if h > 9 and slim > 5.2: kind = FAN if v < .6 else REDWOOD
        elif h > 13: kind = [CYPRESS, PINE, GUM, EVER, REDWOOD][int(v * 5)] if slim > 2.6 else [CYPRESS, PINE, EVER, GUM][int(v * 4)]
        elif h > 6.5: kind = [EVER, EVER, EVER, PINE, BLOSSOM, CYPRESS, EVER, OLIVE, DATE, EVER, PLANE][int(v * 11)]
        elif h < 4.6 and r < 1.5: kind = [CORD, OLIVE, EVER, BLOSSOM, CORD][int(v * 5)]
        else: kind = [EVER, OLIVE, EVER, BLOSSOM, EVER, OLIVE][int(v * 6)]
        a, b = GROW[kind]; out.append((x, z, kind, min(60, max(3, (h - a) / b)), h, r))
    return out
NOT = np.array([(2701.4, -1430.9), (2691.4, -1440.3), (2695.9, -1435.7),      # no trees: lamps and the handrail on the steps of the Old Mint; what stood in the sheds of the piers when the survey flew over
    (2863.1, -4141.1), (2861.5, -4137.5), (2857.8, -4126.9), (2856.6, -4123.9), (2855.7, -4121.3), (2852.2, -4111.9), (2860.2, -4133.5), (2859.1, -4129.9), (2895, -4117), (2892.2, -4108.9), (2829.4, -4100.8), (2886.2, -4093.1), (2882, -4082), (2879.7, -4075.3), (2899, -4050), (3084.3, -4212.9), (3103.1, -4199.2), (3448, -3831), (3464.9, -3806.8), (3434.8, -3782.2), (3380.9, -3742.1), (3431.6, -3419.4), (3436.2, -3412), (3445.9, -3399), (3428.6, -3425.6), (3416.6, -3440.2), (3450.8, -3402.2), (3559.6, -3353.1), (3511.8, -3313.5), (3615.7, -3440.9), (3590.4, -3422.8), (3647.5, -3415.8), (3669.2, -3101.7), (3733.6, -3016.5), (3794.9, -2993.2), (3787.6, -2980.7), (3775.3, -2972.1), (3917.8, -3124.3), (4385, -1371.5), (4385, -1362.5), (4386.2, -1344.4)])
GROW = {PLANE: (4.2, .42), EVER: (3.5, .30), BLOSSOM: (3.1, .26), FAN: (3.6, .95), DATE: (5., .27), GUM: (7., 1.), CYPRESS: (4.6, .36), PINE: (4.6, .62), OLIVE: (3.1, .20), REDWOOD: (5., .92), CORD: (2.5, .24)}      # as in features/trees/place.ts

def work(t):
    i, j = t; own = tile(i, j)
    if own is None or not (own[1]['cell'] == YARD).any() and not any(k == YARD for k, *_ in own[0]['groups']): return t, [], [], []
    s = View(i, j); near = TREE.query(shapely.box(s.x0, s.z0, s.x0 + s.n / S, s.z0 + s.n / S)); s.lots(near); fine = set()
    I = np.unique(s.id[(s.b > 0)] * 4096 + s.b[s.b > 0], return_counts=True); own = {}
    for v, c in zip(*I): own.setdefault(int(v // 4096) - 1, []).append((int(c), int(s.kind[v % 4096]), s.ids[v % 4096]))
    for k in near.tolist():
        b = own.get(k)
        if b and 55 < AREA[k] < 2600 and max(b)[1] in HOME and max(b)[0] / S / S > 24 and not any(q for *_, q in b): fine.add(k)
    F, G = [], []; c = shapely.get_coordinates(shapely.centroid(GEO[near])); home = near[(c[:, 0] >= i * T) & (c[:, 0] < i * T + T) & (c[:, 1] >= j * T) & (c[:, 1] < j * T + T)]
    for k in home.tolist():
        if k in fine: f, g = garden(s, k, fine); F += f; G += g
    return t, F, G, crowns(s, i, j)
def draw(t, F, G, C):
    i, j = t; s = View(i, j); pal = np.array([(90, 90, 95), (190, 190, 185), (120, 150, 90), (90, 170, 80), (200, 170, 120), (230, 210, 160), (60, 110, 60), (150, 90, 60), (170, 170, 160), (110, 110, 120), (60, 110, 160)], np.uint8); a = pal[s.cls]; a[s.b > 0] = (215, 205, 195); im = Image.fromarray(a); d = ImageDraw.Draw(im); p = lambda x, z: ((x - s.x0) * S, (z - s.z0) * S)
    for g in G: x, z, yaw, deep, hw, t0, t1 = g[:7]; f = np.array([np.sin(yaw), np.cos(yaw)]); r = np.array([-f[1], f[0]]); o = np.array([x, z]); d.polygon([p(*(o + f * a_ + r * b_)) for a_, b_ in ((0, -hw), (deep, -hw), (deep, hw), (0, hw))], outline=(40, 40, 220)); d.line([p(*(o + r * t0)), p(*(o + r * t1))], (230, 40, 200), 4)
    for f in F: d.line([p(*f[:2]), p(*f[2:4])], (200, 30, 30) if not f[5] else (240, 140, 0), 3)
    for x, z, k, _, h, r in C: d.ellipse([*p(x - r, z - r), *p(x + r, z + r)], outline=(0, 80, 0), width=3)
    im.crop((M * S, M * S, s.n - M * S, s.n - M * S)).save(f'{RAW}/yards_{i}_{j}.png')
P = [q for q in pickle.load(open(os.path.join(STAGE, 'parcels.pkl'), 'rb')) if q[1].geom_type == 'Polygon']; GEO = np.array([q[1] for q in P]); GEO = GEO[np.unique(shapely.to_wkb(GEO), return_index=True)[1]]; GEO = GEO[np.argsort(-shapely.area(GEO), kind='stable')]; LOTS = GEO; AREA = shapely.area(GEO); TREE = shapely.STRtree(GEO); q = np.load(os.path.join(RAW, 'heights.npz')); H = {k: q[k] for k in ('top', 'flag')}
TAKEN = np.array([(q['x'], q['z'], q['r']) for f in glob.glob(os.path.join(ROOT, 'src/features/*/taken.json')) for q in json.load(open(f))])      # houses that are models of our own
if __name__ == '__main__':
    t0 = time.time(); some = [tuple(map(int, v.split(','))) for v in sys.argv[2:]] if '--try' in sys.argv else None; todo = some or [tuple(t) for t in json.load(open(f'{OUT}/index.json'))['tiles']]
    with mp.get_context('fork').Pool(min(8, len(todo))) as pool: 
        part = os.path.join(RAW, 'yards.part.pkl'); got = pickle.load(open(part, 'rb')) if '--on' in sys.argv and os.path.exists(part) else []; have = {q[0] for q in got}      # --on: goes on where a run was stopped
        for q in pool.imap(work, [t for t in todo if t not in have], chunksize=1 if some else 6):
            got.append(q)
            if len(got) % 200 == 0: print(len(got), 'of', len(todo), round(time.time() - t0), 's', flush=True); pickle.dump(got, open(part, 'wb'))
        if os.path.exists(part): os.remove(part)
    for t, F, G, C in got if some else []: print(t, 'fences', len(F), 'metres', round(sum(np.hypot(f[2] - f[0], f[3] - f[1]) for f in F)), 'gardens', len(G), 'm2', round(sum(g[8] for g in G)), 'trees', len(C)); draw(t, F, G, C)
    if not some:
        enc = lambda v, o: np.clip(np.round((np.asarray(v, float) - o + 32) * 200), 0, 65535).astype(np.uint16); run, f_at, f_how, g_at, g_yaw, g_size, g_look, t_at, t_kind, t_size, t_high, t_wide = ([] for _ in range(12)); spill = {}
        for (i, j), F, G, C in got:      # a fence belongs to the tile its middle is in; a garden to every tile it reaches into, the first of them its own
            for f in F: spill.setdefault((int((f[0] + f[2]) / 2 // T), int((f[1] + f[3]) / 2 // T)), ([], []))[0].append(f)
            for g in G:
                w = np.array([np.sin(g[2]), np.cos(g[2])]); r = np.array([-w[1], w[0]]) * g[4]; q = np.array(g[:2]) + np.array([-r, r, w * g[3] - r, w * g[3] + r]); lo, hi = np.floor(q.min(0) / T).astype(int), np.floor(q.max(0) / T).astype(int); mid = np.floor((np.array(g[:2]) + w * g[3] / 2) / T).astype(int)
                for a in range(lo[0], hi[0] + 1):
                    for b in range(lo[1], hi[1] + 1): spill.setdefault((a, b), ([], []))[1].append((*g, (a, b) == tuple(mid)))
        for (i, j), _, _, C in got:
            F, G = spill.get((i, j), ([], [])); G = sorted(G, key=lambda g: (not g[-1], -g[8]))
            if not (F or G or C): continue
            run += [i, j, len(f_how), len(F), len(g_yaw), len(G), len(t_kind), len(C), sum(g[-1] for g in G)]
            for f in F: v = dice(f[4], 'look'); f_at += [enc(f[0], i * T), enc(f[1], j * T), enc(f[2], i * T), enc(f[3], j * T)]; f_how.append(int(v * 8) | (8 if f[5] else 0) | int(dice(f[4], 'high') * 8 + (2 if f[5] else 0)) << 4)
            for g in G: g_at += [enc(g[0], i * T), enc(g[1], j * T)]; g_yaw.append(int(round(g[2] / 2 / np.pi * 65536)) & 65535); g_size += [int(g[3] * 10) & 255, int(g[4] * 10) & 255, int(np.clip(g[5] * 10, -127, 127)) & 255, int(np.clip(g[6] * 10, -127, 127)) & 255]; g_look.append(int(dice(g[7], 'garden', round(g[0])) * 65536))
            for x, z, k, d, h, r in C: t_at += [int(round((x - i * T) * 50)), int(round((z - j * T) * 50))]; t_kind.append(k); t_size.append(int(d)); t_high.append(int(h * 10)); t_wide.append(min(255, int(r * 10)))
        n = pack(os.path.join(ROOT, 'public', 'yards', 'yards.bin'), {'about': 'pipeline/x_yards.py'}, dict(run=np.array(run, np.int32), f_at=np.array(f_at, np.uint16), f_how=np.array(f_how, np.uint8), g_at=np.array(g_at, np.uint16), g_yaw=np.array(g_yaw, np.uint16), g_size=np.array(g_size, np.uint8), g_look=np.array(g_look, np.uint16), t_at=np.array(t_at, np.int16), t_kind=np.array(t_kind, np.uint8), t_size=np.array(t_size, np.uint8), t_high=np.array(t_high, np.uint16), t_wide=np.array(t_wide, np.uint8)))
        print('fences', len(f_how), 'gardens', len(g_yaw), 'trees', len(t_kind), 'most in a tile', np.array(run).reshape(-1, 9)[:, [3, 5, 7]].max(0), round(n / 1e6, 2), 'MB'); print('kinds', np.bincount(t_kind, minlength=12))
    print(round(time.time() - t0), 's')
