"""Stage 1: street map -> plain projected geometry; elevation tiles -> one height grid."""
import osmium, math, os
from PIL import Image
from scipy import ndimage
import shapely
from shapely.geometry import Polygon, LineString, box
from shapely import wkb as WKB
from common import *
from x_today import mend
KEEP = ('highway','building','building:part','landuse','leisure','natural','railway','man_made','amenity','shop','tourism','emergency','barrier','waterway','bridge')
LL = (-122.530, 37.695, -122.345, 37.845)

def read_osm():
    nodes, ways, areas = [], [], []
    fab = osmium.geom.WKBFactory()
    class H(osmium.SimpleHandler):
        def node(s, n):
            if not len(n.tags): return
            o = n.location
            if LL[0] < o.lon < LL[2] and LL[1] < o.lat < LL[3] and any(k in n.tags for k in KEEP): nodes.append((o.lon, o.lat, dict(n.tags)))
        def way(s, w):
            if not any(k in w.tags for k in ('highway', 'railway', 'natural', 'man_made', 'barrier', 'waterway')): return
            try: pts = [(n.ref, n.lon, n.lat) for n in w.nodes if n.location.valid()]
            except Exception: return
            if len(pts) < 2 or not any(LL[0] < p[1] < LL[2] and LL[1] < p[2] < LL[3] for p in pts): return
            ids = [p[0] for p in pts]; x, z = project([p[1] for p in pts], [p[2] for p in pts])
            ways.append((w.id, ids, np.stack([x, z], 1), dict(w.tags)))
        def area(s, a):
            if not any(k in a.tags for k in ('building', 'building:part', 'landuse', 'leisure', 'natural', 'man_made', 'amenity', 'highway')): return
            try: g = shapely.from_wkb(fab.create_multipolygon(a))
            except Exception: return
            b = g.bounds
            if b[2] < LL[0] or b[0] > LL[2] or b[3] < LL[1] or b[1] > LL[3]: return
            g = shapely.transform(g, lambda c: np.stack(project(c[:, 0], c[:, 1]), 1))
            for p in g.geoms: areas.append((a.orig_id(), p, dict(a.tags)))
    H().apply_file(os.path.join(RAW, 'sf.osm.pbf'), locations=True)
    print('osm', len(nodes), 'nodes', len(ways), 'ways', len(areas), 'areas'); return nodes, ways, areas

def mosaic(z):
    d = os.path.join(RAW, 'dem', str(z)); f = [tuple(map(int, n[:-4].split('_'))) for n in os.listdir(d) if n.endswith('.png')]
    x0, y0 = min(a for a, _ in f), min(b for _, b in f); w, h = max(a for a, _ in f) - x0 + 1, max(b for _, b in f) - y0 + 1
    m = np.zeros((h * 256, w * 256), np.float32)
    for a, b in f:
        im = np.asarray(Image.open(os.path.join(d, f'{a}_{b}.png')).convert('RGB')).astype(np.float32)
        m[(b-y0)*256:(b-y0+1)*256, (a-x0)*256:(a-x0+1)*256] = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
    return m, x0, y0
def sample(m, x0, y0, z, X, Z):
    lon, lat = unproject(X, Z); n = 2 ** z * 256
    u = (lon + 180) / 360 * n - x0 * 256 - .5; v = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n - y0 * 256 - .5
    return ndimage.map_coordinates(m, [v, u], order=1, mode='nearest')
def heights():
    """H[r, c] at x = (I0*T + c*CELL), z = (J0*T + r*CELL)."""
    m, x0, y0 = mosaic(15); n = int(T / CELL)
    X = I0 * T + np.arange((I1 - I0) * n + 1) * CELL; Z = J0 * T + np.arange((J1 - J0) * n + 1) * CELL
    gx, gz = np.meshgrid(X, Z); H = sample(m, x0, y0, 15, gx, gz); return ndimage.gaussian_filter(H, 1.1).astype(np.float32)
def far_heights():
    """Hills around the bay: 256 m grid, 60 km across."""
    m, x0, y0 = mosaic(11); s = 250.; n = 260; ax = (np.arange(n) - n / 2) * s
    gx, gz = np.meshgrid(ax, ax); return s, n, sample(m, x0, y0, 11, gx, gz).astype(np.float32)
def osm(): n, w, a = stage('osm', read_osm); return n, mend(w), a      # the map as it is on disk; what is closed to cars today comes in here
def raised():
    """The survey follows the bay floor under piers and wharves: people walk on top of them."""
    from s2_streets import land; H = stage('dem_raw', heights); n = int(T / CELL); X = I0 * T + np.arange((I1 - I0) * n + 1) * CELL; Z = J0 * T + np.arange((J1 - J0) * n + 1) * CELL; gx, gz = np.meshgrid(X, Z)
    A = osm()[2]; pier = shapely.unary_union([g for _, g, t in A if t.get('man_made') == 'pier']); beach = shapely.unary_union([g.buffer(14) for _, g, t in A if t.get('natural') in ('sand', 'beach', 'wetland', 'mud', 'shoal')]); wet = shapely.unary_union([g for _, g, t in A if t.get('natural') == 'water'])
    low = np.argwhere(H < 3.2); x, z = gx[low[:, 0], low[:, 1]], gz[low[:, 0], low[:, 1]]; out = H.copy(); v = out[low[:, 0], low[:, 1]]; at = shapely.points(x, z)
    near = lambda g, d: np.isin(np.arange(len(at)), shapely.STRtree(list(getattr(g, 'geoms', [g]))).query(at, 'dwithin', d)[0]); L = near(land(), 6.) & ~near(beach, .01) & ~near(wet, .01); v[L] = np.maximum(v[L], 2.2); P = near(pier, 6.); v[P] = np.maximum(v[P], 3.0)
    out[low[:, 0], low[:, 1]] = v; print('raised', int((out > H).sum()), 'height nodes, of them on piers', int(P.sum())); import x_grade; return x_grade.grade(x_grade.seen(graded(out)))
def graded(H):
    """The survey sees the freeway, not the street that runs under it, and is rough where walls hold up a hill. Gives every street a run that can be ridden:
    under a deck it goes straight on (or lower, for headroom), and nowhere is it steeper than streets of its kind are. The land beside it follows within 10 m."""
    import heapq, collections, scipy.sparse as sp, scipy.sparse.linalg as sla; import s2_streets as S; from x_bridges import deck_edges; from shapely import STRtree
    P, E, _ = S.graph(); D, _ = deck_edges(P, E); D = set(D); plain = [k for k, e in enumerate(E) if k not in D and not e['tunnel'] and not e['bridge']]
    X = list(P); own = {}; nb = collections.defaultdict(list); steep = {0: .14, 13: .14, 1: .16, 2: .30, 3: .30, 4: .37}
    for k in plain:
        e = E[k]; l = LineString(e['p']); n = max(1, int(np.ceil(e['len'] / 3))); q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, e['len'], n + 1)[1:-1])); i = [e['a'], *range(len(X), len(X) + len(q)), e['b']]; X += list(q); own[k] = i; c = steep.get(e['c'], .40)
        for a, b in zip(i[:-1], i[1:]): d = max(e['len'] / n, .3); nb[a].append((b, d, c, k)); nb[b].append((a, d, c, k))
    X = np.array(X); h0 = H_at(H, X[:, 0], X[:, 1]); h = h0.copy(); G = h0[:len(P)]
    def spread(seeds, cost):       # the lowest value that anything asks of a point
        best = dict(seeds); heap = [(v, q) for q, v in best.items()]; heapq.heapify(heap)
        while heap:
            v, q = heapq.heappop(heap)
            if v > best[q]: continue
            for o in nb2[q]:
                w = v + cost(o)
                if w < best.get(o[0], 1e9): best[o[0]] = w; heapq.heappush(heap, (w, o[0]))
        return best
    # the highest a deck can run: from where it is tied to the ground upwards
    nb2 = collections.defaultdict(list); tied = set()
    for k in D: e = E[k]; nb2[e['a']].append((e['b'], e['len'])); nb2[e['b']].append((e['a'], e['len']))
    for n in nb2:
        if n in nb: tied.add(n)
    # the survey rounds off the edge where a street ends and its deck begins, by up to two metres: the street goes on as it came
    ends = 0
    for n in tied:
        if X[n][1] < -6950: continue
        up = {}
        for k in {o[3] for o in nb[n]}:
            i = own[k] if E[k]['a'] == n else own[k][::-1]; used = {k}
            while len(i) < 9 and i[-1] < len(P):      # a stub of a few metres up to the crossing: look on, to the street beyond
                u = X[i[-1]] - X[i[0]]; u /= max(np.hypot(*u), .1); go = [(q, own[q] if E[q]['a'] == i[-1] else own[q][::-1]) for q in {o[3] for o in nb[i[-1]]} - used]; go = [(float((X[w[1]] - X[w[0]]) @ u / max(np.hypot(*(X[w[1]] - X[w[0]])), .1)), q, w) for q, w in go]
                if not go or max(go)[0] < .8: break
                _, q, w = max(go); used.add(q); i = [*i, *w[1:]]
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(X[i], axis=0).T))]
            if s[-1] < 16: continue
            q = np.interp([10, min(22, s[-1])], s, h0[i]); m = np.clip((q[0] - q[1]) / (min(22, s[-1]) - 10), -.2, .08); up[k] = i, s, q[0] + m * 10, q[0]
        if not up: continue
        lift = min(min(v[2] for v in up.values()) - h0[n], 2.4)
        if lift < .3: continue
        ends += 1
        for i, s, _, q in up.values():
            j = s < 10; h[np.array(i)[j]] = np.maximum(h0[np.array(i)[j]], h0[n] + lift + (q - h0[n] - lift) * s[j] / 10)
    G = h[:len(P)].copy(); h1 = h.copy(); print('graded: ends of decks lifted', ends)
    top = spread({n: float(G[n]) for n in tied}, lambda o: o[1] * .065); big = [k for k in D if not ('Golden Gate' in E[k]['name'] or 'Eisenhower' in E[k]['name'])]; poly = STRtree([LineString(E[k]['p']).buffer(max(E[k]['wl'], E[k]['wr']) + .5, cap_style='flat') for k in big]); most = {}
    who = np.concatenate([np.full(len(i), k) for k, i in own.items()]); at = np.concatenate([np.array(i) for i in own.values()])
    for q, j in zip(*poly.query(shapely.points(X[at]), 'intersects')):
        s, f = E[who[q]], E[big[j]]
        if {s['a'], s['b']} & {f['a'], f['b']} or s['c'] in (0, 13) and s['layer'] >= f['layer']: continue
        t = LineString(f['p']).project(shapely.Point(X[at[q]])); most[at[q]] = min(most.get(at[q], 1e9), min(top.get(f['a'], 1e9) + t * .065, top.get(f['b'], 1e9) + (f['len'] - t) * .065) - 5.4)
    nb2 = nb; near = spread({q: 0. for q in most}, lambda o: o[1] if True else 0); dirty = sorted(q for q, d in near.items() if d <= 9 and q not in tied); ix = {q: i for i, q in enumerate(dirty)}; r, c, v, b = [], [], [], np.zeros(len(dirty))
    for q in dirty:
        for o, d, _, _ in nb[q]:
            w = 1 / d; r.append(ix[q]); c.append(ix[q]); v.append(w)
            if o in ix: r.append(ix[q]); c.append(ix[o]); v.append(-w)
            else: b[ix[q]] += w * h1[o]
    line = sla.spsolve(sp.csr_matrix((v, (r, c)), (len(dirty),) * 2) + sp.identity(len(dirty)) * 1e-9, b); h[dirty] = np.minimum(h1[dirty], line + .15); low = {q: max(y, h[q] - 5.) for q, y in most.items() if y < h[q]}; cut = spread(low, lambda o: o[1] * (.11 if E[o[3]]['c'] not in (0, 13) else .5)); print('graded: under decks', len(most), 'dug for headroom', len(low))
    for q, y in cut.items(): h[q] = min(h[q], y)
    lo = spread({q: float(h[q]) for q in nb}, lambda o: o[1] * o[2]); hi = spread({q: -float(h[q]) for q in nb}, lambda o: o[1] * o[2]); y = np.array([(lo[q] - hi[q]) / 2 if q in nb else h[q] for q in range(len(X))]); y = np.maximum(y, np.minimum(h0, 1.6)); diff = np.where(X[:, 1] < -6950, 0, y - h0);      # not in Marin
    print('graded: points', len(X), 'moved more than 20 cm', int((np.abs(diff) > .2).sum()), 'most', round(float(diff.min()), 1), round(float(diff.max()), 1))
    # into the grid
    ls = [LineString(E[k]['p']) for k in plain]; tree = STRtree(ls); hot = X[np.abs(diff) > .03]; gx = np.unique(np.concatenate([np.floor((hot - (I0 * T, J0 * T)) / CELL).astype(int) + (a, b) for a in range(-7, 9) for b in range(-7, 9)]), axis=0); gx = gx[(gx >= 0).all(1) & (gx[:, 0] < H.shape[1]) & (gx[:, 1] < H.shape[0])]; pt = gx * CELL + (I0 * T, J0 * T); a, b = tree.query(shapely.points(pt), 'dwithin', 28.); L = np.array(ls, object); pp = shapely.points(pt[a]); d = shapely.distance(pp, L[b]); s = shapely.line_locate_point(L[b], pp); wide = np.array([max(E[k]['wl'], E[k]['wr']) + 1.5 for k in plain])[b]; f = np.clip(1 - (d - wide) / 10, 0, 1); f = f * f * (3 - 2 * f); val = np.zeros(len(a)); order = np.argsort(b, kind='stable'); 
    for m in np.split(order, np.flatnonzero(np.diff(b[order])) + 1): k = plain[b[m[0]]]; i = own[k]; val[m] = np.interp(s[m], np.linspace(0, E[k]['len'], len(i)), diff[i])
    g = f / (d + 1) ** 2; W = np.bincount(a, g, len(pt)); V = np.bincount(a, g * val, len(pt)); F = np.zeros(len(pt)); np.maximum.at(F, a, f); out = H.copy(); out[gx[:, 1], gx[:, 0]] += np.where(W > 0, V / np.maximum(W, 1e-12) * F, 0).astype(np.float32); print('graded: height nodes changed', int((np.abs(out - H) > .05).sum()))
    # where a deck begins the street is level from kerb to kerb, as the deck is: no step on either side of the middle
    for n in tied:
        if X[n][1] < -6950: continue
        pl = [k for k in {o[3] for o in nb[n]}]; dk = [k for k in D if n in (E[k]['a'], E[k]['b'])]; wd = min(max(max(E[k]['wl'], E[k]['wr']) for k in pl + dk), 11) + .6; out_of = lambda e: (lambda q: (q[min(1, len(q) - 1)] - q[0]) / max(np.hypot(*(q[1] - q[0])), .1))(e['p'] if e['a'] == n else e['p'][::-1])
        u0 = -out_of(E[dk[0]]); k = max(pl, key=lambda k: out_of(E[k]) @ u0); u = out_of(E[k]); i = own[k] if E[k]['a'] == n else own[k][::-1]; m = min(3, len(i) - 1); slope = float(np.clip((y[i[m]] - y[n]) / max(E[k]['len'] / (len(i) - 1) * m, 1), -.2, .2)); c = (X[n] - (I0 * T, J0 * T)) / CELL; r = int((wd + 9) / CELL) + 1; i0, j0 = np.floor(c).astype(int); a0, b0 = max(i0 - r, 0), max(j0 - r, 0); sub = out[b0:j0 + r + 2, a0:i0 + r + 2]
        gx2, gz2 = np.meshgrid(np.arange(a0, a0 + sub.shape[1]) * CELL + I0 * T - X[n][0], np.arange(b0, b0 + sub.shape[0]) * CELL + J0 * T - X[n][1]); s = gx2 * u[0] + gz2 * u[1]; want = float(y[n]) + slope * np.clip(s, 0, 20) - np.where(s < -2, .12, 0); f = np.clip(1 - (np.hypot(gx2, gz2) - wd) / 8, 0, 1) * np.where(s > -5.7, 1., np.clip((3.8 - np.abs(want - sub)) / 1.2, 0, 1)); hot = f > 0; pt = np.stack([gx2[hot] + X[n][0], gz2[hot] + X[n][1]], 1); a, b = tree.query(shapely.points(pt), 'dwithin', 14.)
        far = np.array([n not in (E[plain[j]]['a'], E[plain[j]]['b']) for j in b], bool); a, b = a[far], b[far]; m = np.ones(len(pt)); np.minimum.at(m, a, np.clip((shapely.distance(shapely.points(pt[a]), L[b]) - np.array([max(E[plain[j]]['wl'], E[plain[j]]['wr']) for j in b]) - np.where((want - sub)[hot][a] > 1.2, 4, 0)) / 3, 0, 1)); f[hot] *= m      # leave other streets alone
        sub += (f * f * (3 - 2 * f) * (want - sub)).astype(out.dtype)
    # and the land stays below a deck: the survey's bank is smoother than the real wall and would stick up through the road
    low = 0
    for k in D:
        e = E[k]
        if 'Golden Gate' in e['name'] or 'Eisenhower' in e['name'] or e['p'][:, 1].min() < -6950 or not {e['a'], e['b']} & tied: continue
        l = LineString(e['p']); w = max(e['wl'], e['wr']) + 1.2; q = (e['p'] - (I0 * T, J0 * T)) / CELL; a0, b0 = np.maximum(np.floor(q.min(0) - w / CELL).astype(int), 0); a1, b1 = np.ceil(q.max(0) + w / CELL).astype(int) + 1; sub = out[b0:b1, a0:a1]
        if not sub.size: continue
        gx2, gz2 = np.meshgrid(np.arange(a0, a0 + sub.shape[1]) * CELL + I0 * T, np.arange(b0, b0 + sub.shape[0]) * CELL + J0 * T); pt = shapely.points(gx2, gz2); s = shapely.line_locate_point(l, pt); on = (shapely.distance(l, pt) < w) & (s > .5) & (s < e['len'] - .5); ya, yb = float(y[e['a']]), float(y[e['b']]); ta, tb = e['a'] in tied, e['b'] in tied
        line = ya + (yb - ya) * s / e['len'] if ta and tb else ya - .07 * s if ta else yb - .07 * (e['len'] - s); end = np.where(ta, s, 99.) if not tb else np.minimum(np.where(ta, s, 99.), e['len'] - s); most = line - .04 - np.clip((end - 1) * .08, 0, .35); hit = on & (sub > most) & (sub < line + 4) & (end < 15)
        for n in tied - {e['a'], e['b']}:      # the end of another deck stays as it is
            if a0 * CELL + I0 * T - 8 < X[n][0] < a1 * CELL + I0 * T + 8 and b0 * CELL + J0 * T - 8 < X[n][1] < b1 * CELL + J0 * T + 8: hit &= np.hypot(gx2 - X[n][0], gz2 - X[n][1]) > 8
        low += int(hit.sum()); sub[hit] = most[hit]
    print('graded: level ends of decks', len(tied), 'land taken from under decks', low); return out
dem = lambda: stage('dem', raised)
fardem = lambda: stage('fardem', far_heights)
def H_at(H, x, z):
    return ndimage.map_coordinates(H, [(np.asarray(z) - J0 * T) / CELL, (np.asarray(x) - I0 * T) / CELL], order=1, mode='nearest')
if __name__ == '__main__': osm(); H = dem(); print(H.shape, H.min(), H.max()); s, n, F = fardem(); print(F.shape, F.max())
