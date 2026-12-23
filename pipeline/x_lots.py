"""Car parks: painted bays and the cars that stand in them, on every open car park of the street map, along its real aisles.
Reads raw/stage/osm.pkl and public/world/tiles; writes the cars into the tiles (behind those at the kerb, so that nothing there changes; `lot` in the tile's head says how many) and
the bays into public/ground/marks.bin (lines of half width 2.55 m, broken every 2.6 m). Can be run again at any time, and must be after x_ground.py, x_parks.py or a rebuild of the city:
  .venv/bin/python -W ignore pipeline/x_lots.py [--try x,z]      (--try writes nothing and draws the car park at x,z to raw/lots.png)"""
import collections, pickle, sys, zlib
import numpy as np, shapely
from PIL import Image, ImageDraw
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from common import *
import x_ground as G
from x_sites import City, Window, S
SERVICE, YARD = 9, 2; WIDE, DEEP, AISLE, HALF = 2.6, 5.1, 6.2, 2550      # a bay, the way between two rows; half the length of the lines in mm: how our own records are known again
hsh = lambda *s: zlib.crc32('/'.join(map(str, s)).encode()) / 2**32
NOT = [(1068, -1615, 62)]      # places a model of our own covers: x, z, radius

def lots():
    _, ways, areas = pickle.load(open(os.path.join(STAGE, 'osm.pkl'), 'rb')); P = [(i, g, t) for i, g, t in areas if t.get('amenity') == 'parking' and t.get('parking') in (None, 'surface') and g.area > 90 and t.get('access') != 'no' and t.get('capacity') != '0']
    L = [(LineString(p), t.get('service') == 'parking_aisle') for _, _, p, t in ways if t.get('highway') == 'service' and t.get('tunnel', 'no') == 'no' and t.get('bridge', 'no') == 'no' and len(p) > 1]; return P, L

class Lot:
    def __init__(s, id, g, city, lanes, aisles):
        x0, z0, x1, z1 = g.bounds; x0 -= 4; z0 -= 4; x1 += 4; z1 += 4; s.id, s.g, s.w = id, g, Window(city, x0, z0, x1, z1); H, W = s.w.cls.shape; s.lanes, s.aisles = lanes, aisles
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); px = lambda c: [((a - x0) * S, (b - z0) * S) for a, b in c]; d.polygon(px(g.exterior.coords), 1); [d.polygon(px(r.coords), 0) for r in g.interiors]; s.inside = np.asarray(im) > 0
        s.free = s.inside & np.isin(s.w.cls, (SERVICE, YARD)) & (s.w.wall == 0) & ~s.w.things; ln = Image.new('L', (W, H), 0); d = ImageDraw.Draw(ln)      # the lanes themselves stay clear
        for l in lanes + aisles: d.line(px(l.coords), 1, int(2.5 * 2 * S)); [d.ellipse([a - 2.5 * S, b - 2.5 * S, a + 2.5 * S, b + 2.5 * S], 1) for a, b in px(l.coords)]
        s.lane = np.asarray(ln) > 0; s.used = np.zeros_like(s.free); s.rows = []
    def grid(s, x, z, ux, uz, a0, a1, b0, b1, step=.3): A, B = np.meshgrid(np.arange(a0, a1 + .01, step), np.arange(b0, b1 + .01, step)); return s.w.at(x + A * ux - B * uz, z + A * uz + B * ux)
    def row(s, x, z, ux, uz, n, keep=True, way=1):
        """Up to n bays from (x, z) along u, lying to the right hand (way 1) or left hand (-1) of the line; the way in is on the line itself. Gives how many fit; keeps them if asked."""
        ok = []
        for k in range(n):
            a = k * WIDE; r = s.grid(x, z, ux, uz, a + .12, a + WIDE - .12, *sorted((way * .1, way * DEEP))); good = s.free[r].mean() > .985 and not s.used[r].any() and not s.lane[r].any()
            if good: f = s.grid(x, z, ux, uz, a + .3, a + WIDE - .3, *sorted((-way * .3, -way * 4.6)), .5); good = s.free[f].mean() > .8 and s.w.wall[f].max() == 0 and not s.used[f].any()
            ok.append(good)
        c = 0; k = 0
        while k < n:
            if not ok[k]: k += 1; continue
            e = k
            while e < n and ok[e]: e += 1
            if e - k > 1:
                c += e - k
                if keep: s.rows.append((x + ux * k * WIDE, z + uz * k * WIDE, ux, uz, e - k, way)); s.used[s.grid(x, z, ux, uz, k * WIDE + .05, e * WIDE - .05, *sorted((way * .05, way * DEEP)), .1)] = True
            k = e
        return c
    def along(s):
        """Bays on both sides of every aisle the map shows, then of the lanes that lead there."""
        for l in sorted(s.aisles, key=lambda q: -q.length) + sorted((q for q in s.lanes if q.length > 14), key=lambda q: -q.length):
            p = np.asarray(l.simplify(.4).coords)
            for a, b in zip(p[:-1], p[1:]):
                n = np.hypot(*(b - a))
                if n < 5: continue
                u = (b - a) / n; r = np.array([-u[1], u[0]])
                for way in (1, -1):
                    m = int(n / WIDE)
                    if m < 2: continue
                    best = max(np.arange(0, n - m * WIDE + .01, .65), key=lambda o: s.row(*(a + u * o + r * way * AISLE / 2), *u, m, False, way)); s.row(*(a + u * best + r * way * AISLE / 2), *u, m, True, way)
    def fill(s):
        """No aisles on the map: rows two by two with a way between them, along or across the longest side, wherever most bays fit."""
        p = np.asarray(s.g.exterior.coords); e = np.diff(p, axis=0); l = np.hypot(*e.T); u0 = e[l.argmax()] / l.max(); best = (0, None); c = np.asarray(s.g.exterior.coords); mod = AISLE + 2 * DEEP + .1
        for u in (u0, np.array([-u0[1], u0[0]])):
            r = np.array([-u[1], u[0]]); a, b = c @ u, c @ r; n = int((a.max() - a.min()) / WIDE)
            if n < 2 or n > 400: continue
            for off in np.arange(0, mod, .7):
                for sh in (0, WIDE / 2):
                    q = []; t = 0; v = b.min() + off - mod
                    while v < b.max():
                        for way, o in ((-1, DEEP), (1, DEEP + AISLE)):
                            y = v + o
                            if b.min() - 1 < y < b.max() + 1: q.append((*(u * (a.min() + sh + .2) + r * y), *u, n, True, way)); t += s.row(*q[-1][:5], False, way)
                        v += mod
                    if t > best[0]: best = (t, q)
        for q in best[1] or []: s.row(*q)
    def plan(s):
        s.along()
        if sum(q[4] for q in s.rows) * 34 < s.g.area < 24000: s.fill()
        return s

def cars(lot):
    """Who stands in the bays: x, z, way it looks. Full or half empty by the lot."""
    full = .4 + .45 * hsh(lot.id, 'full'); out = []
    for q, (x, z, ux, uz, n, way) in enumerate(lot.rows):
        for k in range(n):
            if hsh(lot.id, q, k, 'in') > full: continue
            h = lambda w: hsh(lot.id, q, k, w) - .5; a, b = (k + .5) * WIDE + h('a') * .24, way * (DEEP / 2 + .12 + h('b') * .3); nx, nz = -uz * way, ux * way; yaw = np.arctan2(nx, nz) + (np.pi if h('back') > .3 else 0) + h('yaw') * .035; out.append((x + a * ux - b * uz, z + a * uz + b * ux, yaw, int(hsh(lot.id, q, k, 's') * 256)))
    return out

def write(L):
    """Cars into the tiles, bays into the marks."""
    by = collections.defaultdict(list); [by[int(c[0] // T), int(c[1] // T)].append(c) for l in L for c in l.cars]; d = os.path.join(OUT, 'tiles'); n = 0
    for f in sorted(os.listdir(d)):
        i, j = map(int, f[:-4].split('_')); m, a = unpack(os.path.join(d, f)); old = m.pop('lot', 0); new = by.get((i, j), [])
        if not old and not new: continue
        a = dict(a); own = len(a['c_seed']) - old if 'c_seed' in a else 0; c = np.array(new, float).reshape(-1, 4); one = lambda k, w, v: np.concatenate([a[k][:own * w] if k in a else np.zeros(0, v.dtype), v]).astype(v.dtype)
        pos = np.round((c[:, :2] - [i * T, j * T]) * 50).clip(0, 12799).astype(np.uint16).ravel(); got = dict(c_pos=one('c_pos', 2, pos), c_yaw=one('c_yaw', 1, np.round(c[:, 2] % (2 * np.pi) / (2 * np.pi) * 65536).astype(np.int64).__mod__(65536).astype(np.uint16)), c_seed=one('c_seed', 1, c[:, 3].astype(np.uint8)))
        if len(new): m['lot'] = len(new)
        if len(got['c_seed']): a.update(got)
        else: [a.pop(k, None) for k in got]
        pack(os.path.join(d, f), m, a); n += len(new)
    run, w0, w1, w2, w3 = G.read_marks(); _, A = unpack(os.path.join(ROOT, 'public', 'ground', 'marks.bin')); W = np.stack([w0, w1, w2, w3], 1).astype(np.uint32); tiles = {(int(r[0]), int(r[1])): W[r[2]:r[2] + r[3]] for r in run}; G.REC.clear()
    for l in L:
        for x, z, ux, uz, k, way in l.rows: a = np.array([x - uz * way * DEEP / 2 - ux * .05, z + ux * way * DEEP / 2 - uz * .05]); b = a + np.array([ux, uz]) * (k * WIDE + .1); G.put(G.LINE, G.WHITE, HALF / 1000, *a, *b, G.dash(0, .1, WIDE), 33)
    mine = lambda w: (w[:, 2] & 255 == G.LINE) & (w[:, 2] >> 16 == HALF); new = cut(tiles); rec, R = [], []; at = 0
    for r in run: t = tiles[int(r[0]), int(r[1])]; t = np.concatenate([t[~mine(t)], new.get((int(r[0]), int(r[1])), np.zeros((0, 4), np.uint32))]); R += [r[0], r[1], at, len(t), r[4]]; at += len(t); rec.append(t)
    mb = G.save(np.concatenate(rec), R, A['var']); print('bays', sum(q[4] for l in L for q in l.rows), 'cars', n, 'rows', len(G.REC), 'records', at, 'marks MB', round(mb / 1e6, 2))
def cut(tiles): return {k: np.array([q[1:] for q in r], np.uint32).reshape(-1, 4) for k, r in G.spread(tiles).items() if r}

def picture(l, f):
    c = np.array([[60, 60, 64], [190, 188, 180], [150, 130, 110], [90, 140, 70], [200, 180, 140], [230, 220, 170], [40, 90, 40], [170, 90, 70], [210, 205, 195], [110, 110, 116], [60, 110, 170]], np.uint8); im = Image.fromarray(np.where((l.w.wall > 0)[..., None], np.uint8(230), c[l.w.cls.clip(0, 10)])); d = ImageDraw.Draw(im); X = lambda x, z: ((x - l.w.x0) * S, (z - l.w.z0) * S)
    for x, z, ux, uz, n, way in l.rows:
        for k in range(n + 1): a = X(x + ux * k * WIDE, z + uz * k * WIDE); b = X(x + ux * k * WIDE - uz * way * DEEP, z + uz * k * WIDE + ux * way * DEEP); d.line([a, b], (255, 255, 255), 2)
    for x, z, yaw, _ in l.cars: s, q = np.sin(yaw), np.cos(yaw); d.polygon([X(x + s * f + q * g, z + q * f - s * g) for f, g in ((2.2, .9), (2.2, -.9), (-2.2, -.9), (-2.2, .9))], (220, 60, 50))
    for q in l.aisles: d.line([X(*p) for p in q.coords], (255, 220, 0), 2)
    for q in l.lanes: d.line([X(*p) for p in q.coords], (0, 220, 255), 2)
    im.save(f); print(f, im.size)

def main():
    city = City(); P, W = lots(); tree = STRtree([l for l, _ in W]); one = next((tuple(map(float, sys.argv[k + 1].split(','))) for k, a in enumerate(sys.argv) if a == '--try'), None); L = []; shut = []
    for f, get in (('sites/sites.json', lambda q: [shapely.make_valid(Polygon(np.array(s['lot'], float).reshape(-1, 2))) for s in q['big']]), ('fuel/fuel.json', lambda q: [Point(s['x'], s['z']).buffer(24) for s in q])):
        try: shut += get(json.load(open(os.path.join(ROOT, 'public', f))))
        except (OSError, KeyError, ValueError, TypeError) as e: print('without', f, repr(e)[:80])
    shut += [Point(x, z).buffer(r) for x, z, r in NOT]; st = STRtree(shut)
    for i, g, t in sorted(P, key=lambda q: -q[1].area):
        if one and not g.contains(Point(one)): continue
        for k in st.query(g, 'intersects'): g = g.difference(shut[k])
        if g.geom_type != 'Polygon': g = max(getattr(g, 'geoms', [Polygon()]), key=lambda q: q.area, default=Polygon())
        if g.area < 90 or max(np.ptp(np.asarray(g.exterior.coords), axis=0)) > 900: continue
        k = tree.query(g.buffer(3), 'intersects'); cutl = lambda a: [q for n in k if W[n][1] == a for q in getattr(W[n][0].intersection(g.buffer(3)), 'geoms', [W[n][0].intersection(g.buffer(3))]) if q.geom_type == 'LineString' and q.length > .5]
        l = Lot(i, g, city, cutl(False), cutl(True)).plan(); l.cars = cars(l)
        if l.rows: L.append(l)
        if one: picture(l, os.path.join(RAW, 'lots.png'))
    print('car parks', len(L), 'of', len(P))
    if not one: write(L)
if __name__ == '__main__': main()
