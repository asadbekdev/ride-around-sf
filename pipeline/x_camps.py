"""Where people live outside: tents, lean-tos, beds, carts and what belongs to them along the walls of the Tenderloin, 6th Street, Civic Center and a few single places, and spots
for people (features/life). Reads public/world (tiles, graph), public/furniture/city.bin and, through tools/camps/walls.mjs, what the builders of houses, shops, blocks and ground put
into walls and kerbs; writes public/camps/camps.bin. Same answer every time. Run again after x_furniture and x_ground:  .venv/bin/python pipeline/x_camps.py [map.png]"""
import collections, hashlib, subprocess, sys
import numpy as np, shapely
from PIL import Image, ImageDraw
from shapely import STRtree
from common import *
ROAD, WALK, YARD, GRASS, PATH, SAND, WOOD, PITCH, PLAZA, SERVICE, WATER = range(11)
S = 8                                        # pixels a metre on the working map
STRIP, GAP = 1.36, .07                       # metres kept free in front of everything; air between a wall and what stands there
# street, how many shelters (tents and lean-tos) it gets, how many seats at walls and doorways to lie in, then the box south, north, west, east
TL = (37.7806, 37.7859, -122.4196, -122.4096)
STREETS = [('Hyde Street', 15, 26, 9, *TL), ('Turk Street', 14, 30, 10, *TL), ('Golden Gate Avenue', 14, 26, 9, *TL), ('Eddy Street', 9, 26, 8, *TL), ('Ellis Street', 8, 22, 7, *TL), ('Jones Street', 9, 22, 8, *TL), ('Leavenworth Street', 9, 24, 8, *TL), ('Larkin Street', 5, 14, 5, 37.7790, *TL[1:]),
    ('Willow Street', 9, 8, 4, 37.78, 37.79, -122.4235, -122.4170), ('Olive Street', 5, 6, 3, 37.78, 37.79, -122.4235, -122.4170), ('6th Street', 9, 30, 10, 37.7770, 37.7822, -122.4105, -122.4030), ('Stevenson Street', 5, 8, 3, 37.7780, 37.7835, -122.4125, -122.4070), ('Jessie Street', 4, 6, 3, 37.7780, 37.7835, -122.4125, -122.4070),
    ('Minna Street', 4, 6, 3, 37.7780, 37.7820, -122.4105, -122.4060), ('Natoma Street', 4, 6, 3, 37.7775, 37.7815, -122.4105, -122.4060), ('UN Plaza', 6, 14, 3, 37.7788, 37.7806, -122.4172, -122.4120), ('McAllister Street', 3, 12, 3, 37.7798, 37.7812, -122.4185, -122.4115),
    ('Division Street', 5, 2, 1, 37.7685, 37.7702, -122.4125, -122.4020), ('13th Street', 4, 3, 1, 37.7690, 37.7705, -122.4200, -122.4110), ('Folsom Street', 1, 2, 1, 37.7690, 37.7790, -122.4160, -122.4030), ('16th Street', 2, 8, 2, 37.7645, 37.7656, -122.4225, -122.4160), ('Mission Street', 1, 6, 2, 37.7636, 37.7664, -122.4202, -122.4184)]   # UN Plaza with the stretch of Fulton Street beside it, which has no road
ALLEYS = {'Willow Street', 'Olive Street', 'Stevenson Street', 'Jessie Street', 'Minna Street', 'Natoma Street'}
CORNERS = ['Hyde Street', 'Turk Street', 'Golden Gate Avenue', 'Eddy Street', 'Ellis Street', 'Jones Street', 'Leavenworth Street', 'Larkin Street', '6th Street', 'McAllister Street', 'Market Street', '16th Street', 'Mission Street']
# what can stand there: name, metres along the wall, metres out from it, shelter or not. The order is that of the models (tools/camps/make.py)
KINDS = [('dome', 2.14, 2.14, 1), ('fly', 2.3, 2.0, 1), ('pup', 2.14, 1.5, 1), ('low', 2.2, 1.12, 1), ('tall', 2.36, 2.2, 1), ('draped', 2.5, 2.3, 1), ('lean', 2.5, 1.75, 1), ('leanlow', 2.0, 1.25, 1),
    ('cart', 1.0, .64, 0), ('cartfull', 1.12, .8, 0), ('bed', 1.96, .78, 0), ('heap', 1.0, .72, 0), ('card', 1.0, .24, 0), ('cases', .86, .5, 0), ('crates', .42, .4, 0), ('stool', .36, .36, 0), ('chair', .62, .62, 0), ('bike', 1.74, .56, 0), ('bags', 1.02, .66, 0), ('bucket', .56, .36, 0), ('plant', .36, .36, 0), ('flag', .3, .3, 0), ('mat', 1.9, .86, 0)]
K = {k[0]: n for n, k in enumerate(KINDS)}
rnd = lambda *a: int.from_bytes(hashlib.blake2b(repr(a).encode(), digest_size=6).digest(), 'big') / 2**48   # not crc32: neighbouring keys would move together
def pick(l, r): return l[min(len(l) - 1, int(r * len(l)))]
# ------------------------------------------------------------------ reading
def graph():
    m, a = unpack(os.path.join(OUT, 'graph.bin')); a = {k: v.astype(np.int64) for k, v in a.items()}; o, E = 0, []
    for k, n in enumerate(a['e_n']):
        p = a['e_pts'][o:o+2*n].reshape(-1, 2) / 10; o += 2 * n; f = int(a['e_flag'][k]); E.append(dict(id=k, name=m['names'][a['e_name'][k]], cls=m['classes'][a['e_cls'][k]], p=p, a=int(a['e_ab'][2*k]), b=int(a['e_ab'][2*k+1]), sa=a['e_sa'][k] / 10, sb=a['e_sb'][k] / 10, wl=a['e_wl'][k] / 10, wr=a['e_wr'][k] / 10, walk=a['e_sw'][k] / 10, up=bool(f & 6), ride=not f & 128))
    return E, a['n_pos'].reshape(-1, 2) / 10
class Town:
    """All tiles that matter as one picture of what is underfoot, one of what is in the way."""
    def __init__(s, boxes):
        s.tiles = sorted({(i, j) for x0, z0, x1, z1 in boxes for i in range(int(x0 // T), int(x1 // T) + 1) for j in range(int(z0 // T), int(z1 // T) + 1) if os.path.exists(f'{OUT}/tiles/{i}_{j}.bin')}); I, J = zip(*s.tiles); s.i0, s.j0 = min(I), min(J); W, H = (max(I) - s.i0 + 1) * 256 * S, (max(J) - s.j0 + 1) * 256 * S; s.ox, s.oz = s.i0 * T, s.j0 * T; im = Image.new('L', (W, H), WATER); d = ImageDraw.Draw(im); s.data = {}
        s.bad = Image.new('L', (W, H), 0); bd = ImageDraw.Draw(s.bad); s.house = Image.new('L', (W, H), 0); hd = ImageDraw.Draw(s.house); s.fronts, s.stops, s.hydrants = [], [], []
        px = lambda q: [((x - s.ox) * S, (z - s.oz) * S) for x, z in q]; dot = lambda x, z, r: bd.ellipse([(x - s.ox - r) * S, (z - s.oz - r) * S, (x - s.ox + r) * S, (z - s.oz + r) * S], 1)
        for i, j in s.tiles:
            m, a = unpack(f'{OUT}/tiles/{i}_{j}.bin'); h = a['h'].reshape(67, 67).astype(np.int64); h = h.copy(); h[1:, 0] = h[0, 0] + np.cumsum(h[1:, 0]); s.data[i, j] = np.cumsum(h, 1) / 100; X, Z = (i - s.i0) * 256 * S, (j - s.j0) * 256 * S; c = a['cell'].reshape(64, 64)
            for r, q in zip(*np.nonzero(c != 255)): d.rectangle([X + q * 4 * S, Z + r * 4 * S, X + (q + 1) * 4 * S - 1, Z + (r + 1) * 4 * S - 1], int(c[r, q]))
            gp, gi = a['gp'].reshape(-1, 2) * (256 * S / 65535), a['gi']
            for cls, o, n in sorted(m['groups'], key=lambda g: g[0] == ROAD):
                for k in range(o, o + n, 3): d.polygon([(X + gp[v, 0], Z + gp[v, 1]) for v in gi[k:k+3]], int(cls))
            if 'b_h' in a:
                P = a['b_pts'].reshape(-1, 2) / 50 + [i * T, j * T]; o = r = 0
                for b in range(len(a['b_h'])):
                    for g in range(int(a['b_rings'][b])):
                        n = int(a['b_ring'][r]); r += 1; q, f = P[o:o+n], a['b_face'][o:o+n]; o += n
                        if a['b_min'][b] > 125 or a['b_kind'][b] == 10: continue
                        hd.polygon(px(q), 0 if g else 1)
                        if not g and a['b_min'][b] <= 50: s.fronts += fronts(q, f, int(a['b_id'][b]))
            for x, z, t in zip(a['t_pos'][::2], a['t_pos'][1::2], a['t_size']): dot(i * T + x / 50, j * T + z / 50, .16 + t * .011)
            for x, z, k in zip(a['p_pos'][::2], a['p_pos'][1::2], a['p_kind']):
                x, z = i * T + x / 50, j * T + z / 50; dot(x, z, [.12, .06, .12, .2, .7, .35, .35, .6, .08, .3, .45, .4, .06, .25, .4][k])
                if k == 7: s.stops.append((x, z))
                if k == 3: s.hydrants.append((x, z))
        c = unpack(os.path.join(ROOT, 'public', 'furniture', 'city.bin'))[1]; have = set(s.tiles)
        for q in c['run'].reshape(-1, 10):
            if (int(q[0]), int(q[1])) in have: [dot(q[0] * T + c['q_x'][k] / 50, q[1] * T + c['q_z'][k] / 50, .55 if c['q_k'][k] == 4 else .16) for k in range(q[6], q[6] + q[7])]
        s.cls = np.asarray(im); s.wall = np.asarray(s.house).astype(bool)
        r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'camps', 'walls.mjs'), *(f'{i}_{j}' for i, j in s.tiles)], capture_output=True, text=True, cwd=ROOT); s.open = []; got = {}
        try: got = json.loads(r.stdout)
        except ValueError: raise SystemExit('camps: tools/camps/walls.mjs does not answer, camps.bin stays as it was\n' + r.stderr[-1500:])
        if r.stderr.strip(): print(r.stderr[-1500:])
        for t in got.values():
            s.open += [(np.array(o[:2]), np.array(o[2:4]), o[4]) for o in t['open']]; [dot(x, z, q + .1) for x, z, q in t['round']]
            for x0, z0, x1, z1, w in t['stairs']: l = np.hypot(x1 - x0, z1 - z0) or 1; nx, nz = -(z1 - z0) / l * w, (x1 - x0) / l * w; bd.polygon(px([(x0, z0), (x1, z1), (x1 + nx, z1 + nz), (x0 + nx, z0 + nz)]), 1)
            for x, z, nx, nz, hw, dp, fl in t['ramps']: e, g = hw + fl, dp + .35; bd.polygon(px([(x - nz * e - nx * .3, z + nx * e - nz * .3), (x + nz * e - nx * .3, z - nx * e - nz * .3), (x + nz * e + nx * g, z - nx * e + nz * g), (x - nz * e + nx * g, z + nx * e + nz * g)]), 1)
        s.no = np.asarray(s.bad).astype(bool) | s.wall | np.isin(s.cls, (ROAD, WATER, SERVICE, GRASS, SAND, WOOD, PITCH)); s.used = np.zeros_like(s.no)
    def at(s, x, z): return np.clip(((np.asarray(z) - s.oz) * S).astype(int), 0, s.cls.shape[0] - 1), np.clip(((np.asarray(x) - s.ox) * S).astype(int), 0, s.cls.shape[1] - 1)
    def height(s, x, z):
        i, j = int(x // T), int(z // T); h = s.data[i, j]; u, v = np.clip([(x - i * T) / CELL + 1, (z - j * T) / CELL + 1], 0, 65.999); c, r = int(u), int(v); f, g = u - c, v - r; return (h[r, c] * (1 - f) + h[r, c+1] * f) * (1 - g) + (h[r+1, c] * (1 - f) + h[r+1, c+1] * f) * g
def fronts(q, face, id):
    """Straight stretches of a house's outside: start, way along, way out, length. Small bays and piers count as part of the wall behind the furthest of them."""
    A = shapely.Polygon(q); out = []
    if A.area < 12 or not A.is_valid: return out
    c = np.asarray(A.simplify(.5).exterior.coords)[:-1]; ccw = A.exterior.is_ccw
    for k in range(len(c)):
        a, b = c[k], c[(k + 1) % len(c)]; l = np.hypot(*(b - a))
        if l < 2: continue
        u = (b - a) / l; n = np.array([u[1], -u[0]]) if ccw else np.array([-u[1], u[0]]); w, t = (q - a) @ n, (q - a) @ u; on = (np.abs(w) < .55) & (t > -.05) & (t < l + .05); hi = max(0, w[on].max()) if on.any() else 0; m = shapely.Point(a + u * l / 2); near = min(range(len(q)), key=lambda e: shapely.LineString([q[e], q[(e + 1) % len(q)]]).distance(m))
        if face[near] != 2: out.append((a + n * hi, u, n, l, id))
    return out
# ------------------------------------------------------------------ choosing
class Front:
    """One stretch of wall, looked at every 12.5 cm: how far out it is free, what is in it."""
    def __init__(s, w, town, f):
        s.w = w; s.o, s.u, s.n, s.L, s.id = f; s.t = np.arange(.06, s.L, 1 / S); P = s.o + s.t[:, None] * s.u; d = np.arange(.12, 9, 1 / S); r, c = town.at(P[:, None, 0] + d[None] * s.n[0], P[:, None, 1] + d[None] * s.n[1]); no = town.no[r, c]; s.clear = np.where(no.any(1), d[no.argmax(1)], 9) - .06; k = town.cls[r, c]; s.road = np.where((k == ROAD).any(1), d[(k == ROAD).argmax(1)], 99); s.yard = (k == YARD).cumprod(1).sum(1) / S; s.what = np.zeros(len(s.t), int); s.key = (round(float(s.o[0])), round(float(s.o[1])))
        for a, b, q in w:
            m = (a + b) / 2 - s.o
            if not -2 < m @ s.n < 2 or abs((b - a) @ s.n) > .55 * (np.hypot(*(b - a)) + .01): continue   # also those of bays and of the house next door that stands a little further out
            x, y = sorted(((a - s.o) @ s.u, (b - s.o) @ s.u)); g = {1: .55, 2: .35, 3: .15, 4: -.05, 5: -.05, 6: 0}[q]; on = (s.t > x - g) & (s.t < y + g); s.what[on] = np.where((s.what[on] == 0) | (s.what[on] > 3), q, s.what[on])
    def span(s, a, b): return slice(max(0, int((a - .06) * S)), int(np.ceil((b - .06) * S)) + 1)
def main():
    E, N = graph(); geo = [shapely.LineString(e['p']) for e in E]; box = []
    for n, *_, la0, la1, lo0, lo1 in STREETS: x0, z0 = project(lo0, la1); x1, z1 = project(lo1, la0); box.append((float(x0), float(z0), float(x1), float(z1)))
    town = Town(box); road = [k for k, e in enumerate(E) if not e['up'] and e['cls'] not in ('motorway', 'motorway_link', 'cycleway', 'path')]; tree = STRtree([geo[k] for k in road]); names = [s[0] for s in STREETS]; print(len(town.tiles), 'tiles', len(town.fronts), 'walls', len(town.open), 'openings', f'{time.time()-T0:.0f}s')
    ot = STRtree([shapely.Point((a + b) / 2) for a, b, _ in town.open]); stops, hyd = np.array(town.stops).reshape(-1, 2), np.array(town.hydrants).reshape(-1, 2); by = collections.defaultdict(list)
    many = collections.Counter(); [many.update((E[k]['a'], E[k]['b'])) for k in road]; cross = np.array([N[n] for n, c in many.items() if c > 2])
    for f in town.fronts:
        o, u, n, L, id = f; m = o + u * L / 2 + n * 1.5; st = None
        for s, b in zip(STREETS, box):
            if s[0] == 'UN Plaza' and b[0] < m[0] < b[2] and b[1] < m[1] < b[3] and (town.cls[town.at(*(m + n * np.array([[0], [2], [4]])).T)] == PLAZA).sum() > 1: st = names.index('UN Plaza')
        if st is None:
            e = E[road[tree.nearest(shapely.Point(m))]]
            if e['name'] not in names: continue
            st = names.index(e['name']); b = box[st]; g = shapely.LineString(e['p']); q = g.interpolate(g.project(shapely.Point(m)))
            if not (b[0] < m[0] < b[2] and b[1] < m[1] < b[3]) or g.distance(shapely.Point(m)) > max(e['wl'], e['wr']) + e['walk'] + 5 or np.array([q.x - m[0], q.y - m[1]]) @ n < 0: continue
        F = Front([town.open[k] for k in ot.query(shapely.LineString([o, o + u * L]), 'dwithin', 5)], town, f); F.street = st; P = F.o + F.t[:, None] * F.u
        d = np.min(np.hypot(P[:, None, 0] - cross[None, :, 0], P[:, None, 1] - cross[None, :, 1]), 1); F.corner = d < (9 if names[st] in ALLEYS else 13)
        near = np.zeros(len(F.t), bool)
        for q, r in ((stops, 5.), (hyd, 1.6)):
            if len(q): v = q - F.o; a, b = v @ F.u, v @ F.n; near |= ((np.abs(F.t[:, None] - a[None]) < r) & (b[None] > -1) & (b[None] < 9)).any(1)
        F.near = near; H = np.array([town.height(*p) for p in P[::8]]); F.steep = np.abs(np.gradient(H)).max() if len(H) > 1 else 0; by[st].append(F)
    out, pl, side = [], [], collections.Counter()
    for st, (name, want, seats, doors, *_) in enumerate(STREETS): fill(town, name, by[st], want, seats, doors, out, pl)
    corners(town, E, N, box, names, pl, ot); save(town, out, pl)
    if len(sys.argv) > 1: draw(town, out, pl, sys.argv[1])
def recipe(name, key, alley):
    """What stands in one group, along the wall."""
    n = pick([2, 3, 3, 4, 4, 5], rnd(key, 1)); l = []
    small = ['bags', 'cases', 'crates', 'bucket', 'stool', 'chair', 'heap', 'card', 'plant', 'bags', 'cart', 'bike', 'mat', 'bed']; r = lambda k: rnd(key, k)
    if r(2) < .8: l.append(pick(['cart', 'cartfull', 'cart', 'bike', 'bags'], r(3)))
    for k in range(n):
        l.append(pick(['dome', 'dome', 'fly', 'fly', 'pup', 'pup', 'low', 'tall', 'draped', 'draped', 'lean', 'lean', 'leanlow'], r(10 + k)))
        for q in range(pick([0, 1, 1, 2, 2, 3], r(30 + k))): l.append(pick([s for s in small if s not in l[-6:]], r(50 + k * 4 + q)))
        if r(70 + k) < .66: l.append('seat')
    if r(4) < .4: l.append(pick([s for s in ('cartfull', 'cart', 'bags', 'bed', 'mat') if s not in l[-6:]], r(5)))
    if r(6) < .13: l.append('flag')
    return l
SHALLOW = {'dome': ('pup', 'low'), 'fly': ('pup', 'leanlow'), 'tall': ('pup', 'low'), 'draped': ('pup', 'leanlow'), 'lean': ('leanlow', 'low'), 'pup': ('low', 'leanlow'), 'low': ('leanlow',), 'leanlow': ('low',)}
def lay(town, F, a, end, key, name, most):
    """Puts one group on a wall from `a` on; gives back what fits: things, seats, shelters."""
    x, things, seat, n = a, [], [], 0
    for k, w in enumerate(recipe(name, key, name in ALLEYS)):
        if w == 'seat':
            v = F.span(x, x + .95)
            if x + .95 < end and F.clear[v].min() >= 1.1 + STRIP: seat.append((x + .47, .3)); x += .95
            continue
        for w, far in [(w, 0)] + ([(w, .5), (w, 1.), (w, 1.6)] + [(q, d) for q in SHALLOW[w] for d in (0, .5, 1.)] if w in SHALLOW else []):   # a tent rather moves on a little than becomes a small one
            q = KINDS[K[w]]
            if q[3] and n >= most: continue
            v = F.span(x + far, x + far + q[1])
            if x + far + q[1] <= end and F.clear[v].min() >= GAP + q[2] + STRIP and not np.isin(F.what[v], (1, 2, 3)).any():
                x += far; gap = GAP + (rnd(key, k, 7) * min(.3, F.clear[v].min() - STRIP - GAP - q[2]) if w not in ('lean', 'leanlow', 'card') else 0); things.append((K[w], x + q[1] / 2, gap + q[2] / 2, rnd(key, k, 8), q)); x += q[1] + (.06 + .3 * rnd(key, k, 9)); n += q[3]; break
    return things, seat, n, x
def fill(town, name, Fs, want, seats, doors, out, pl):
    alley = name in ALLEYS; got = bare = 0; taken = []; far = lambda p, r, l: all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > r * r for q in l)
    # --- groups: every free stretch in the order of its own number
    C = []
    for F in Fs:
        ok = (F.clear >= (.8 if alley else 1.12) + GAP + STRIP) & ~np.isin(F.what, (1, 2, 3)) & ~F.corner & ~F.near & (F.yard < 2.6) & (F.road < 16 if name != 'UN Plaza' else True); e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]))
        for a, b in zip(e[::2], e[1::2]):
            a, b = F.t[a], F.t[b - 1]
            if b - a < 2.6 or F.steep > .11: continue
            soft = np.isin(F.what[F.span(a, b)], (4, 5)).mean(); C.append((rnd(name, *F.key, round(a, 1)) + .35 * soft - .02 * min(b - a, 15), F, a, b))
    C.sort(key=lambda c: c[0])
    for gap, least in ((26, 3), (22, 2), (14, 2), (9, 2), (12, 1), (6, 1)):   # first where a group fits, single ones only at the end
        for r, F, a, b in C:
            if got >= want: break
            p = F.o + F.u * (a + b) / 2
            if (r, a) in [t[2] for t in taken] or not far(p, gap, [t[:2] for t in taken]): continue
            key = (name, *F.key, round(float(a), 1)); room = b - a; x = a + .15 + (rnd(key, 'x') * max(0, room - 12) if room > 12 else 0); things, seat, n, end = lay(town, F, x, b - .1, key, name, min(5, want - got + (1 if want - got == 1 else 0)))
            if n < least and (least > 1 or n or not alley or len(things) < 2 or bare > 2): continue
            bare += not n; got += n; taken.append((*p, (r, a)))
            for k, u, d, s, q in things: c = F.o + F.u * u + F.n * d; out.append((k, *c, float(np.arctan2(*F.n)) + (rnd(s, 'turn') - .5) * (0 if KINDS[k][0] in ('lean', 'leanlow', 'card', 'bike') else .07 if q[3] else .3), s, len(taken), name)); mark(town, F, u - q[1] / 2, u + q[1] / 2, d + q[2] / 2)
            for u, d in seat: pl.append((0, *(F.o + F.u * u + F.n * d), float(np.arctan2(*F.n)))); mark(town, F, u - .45, u + .45, 1.05)
        if got >= want: break
    # --- seats at walls, one to three side by side; doorways to lie in, where shutters are down or the wall steps back
    spots = []
    for F in Fs:
        for k in range(4, len(F.t) - 4, 6): spots.append((rnd(name, *F.key, k, 's'), F, F.t[k]))
    spots.sort(key=lambda s: s[0]); n = 0; mine = []
    for r, F, u in spots:
        if n >= doors: break
        v = F.span(u - 1, u + 1); w = F.what[v]
        if u < 1.05 or u > F.L - 1.05 or not np.isin(w, (0, 4, 6)).all() or F.clear[v].min() < .72 + STRIP or F.corner[v].any() or F.near[v].any() or F.yard[v].max() > 2.6: continue
        if not np.isin(w, (4, 6)).any() and not niche(town, F, u) and r < .8: continue
        p = F.o + F.u * u + F.n * .36
        if not far(p, 14, mine) or busy(town, F, u - 1.05, u + 1.05, .75): continue
        pl.append((2, *p, float(np.arctan2(*F.n)))); mark(town, F, u - 1, u + 1, .75); mine.append(p); n += 1
    n = 0; mine = []
    for r, F, u in spots:
        if n >= seats: break
        for k in range(pick([1, 1, 1, 2, 2, 3], rnd(r, 'n'))):
            q = u + k * (1.05 + .25 * rnd(r, k)); v = F.span(q - .5, q + .5)
            if q < .5 or q > F.L - .5 or np.isin(F.what[v], (1, 2, 3)).any() or F.clear[v].min() < 1.08 + STRIP or F.corner[v].any() or F.near[v].any() or F.yard[v].max() > 2.6: break
            p = F.o + F.u * q + F.n * .3
            if k == 0 and not far(p, 6 + 9 * rnd(r, 'f'), mine) or busy(town, F, q - .45, q + .45, 1.05): break
            pl.append((1, *p, float(np.arctan2(*F.n)))); mark(town, F, q - .48, q + .48, 1.05); mine.append(p); n += 1
    print(f'{name:20s} walls {len(Fs):4d} stretches {len(C):4d} shelters {got:3d} of {want}, seats {n}, doorways {sum(1 for p in pl if p[0] == 2)}')
def niche(town, F, u): r, c = town.at(*(F.o + F.u * u - F.n * .35)); return not town.wall[r, c]
def rect(F, a, b, d): g, h = np.meshgrid(np.arange(a, b, .1), np.arange(.05, d, .1)); return F.o[0] + F.u[0] * g + F.n[0] * h, F.o[1] + F.u[1] * g + F.n[1] * h
def mark(town, F, a, b, d): town.used[town.at(*rect(F, a, b, d))] = True
def busy(town, F, a, b, d): return town.used[town.at(*rect(F, a, b, d))].any()
def corners(town, E, N, box, names, pl, ot):
    at = collections.defaultdict(set); [at[n].add(e['name']) for e in E if e['ride'] and not e['up'] for n in (e['a'], e['b'])]; n = 0; done = []
    for k in sorted(at):
        l = at[k] & set(CORNERS); x, z = N[k]
        if len(l) < 2 or not any(b[0] - 5 < x < b[2] + 5 and b[1] - 5 < z < b[3] + 5 and s in l for s, b in zip(names, box)) or any(np.hypot(x - q[0], z - q[1]) < 25 for q in done) or rnd('c', round(x), round(z)) < .12: continue
        done.append((x, z)); left = pick([2, 3, 3, 4, 5], rnd('n', round(x), round(z))); mine = []
        g = np.arange(-22, 22.1, .5); X, Z = np.meshgrid(x + g, z + g); X, Z = X.ravel(), Z.ravel(); r, c = town.at(X, Z); ok = np.isin(town.cls[r, c], (WALK, PLAZA)) & ~town.no[r, c] & ~town.used[r, c] & (np.hypot(X - x, Z - z) > 7); o = np.flatnonzero(ok); o = o[np.argsort([rnd('q', round(X[q], 1), round(Z[q], 1)) + .12 * np.hypot(X[q] - x, Z[q] - z) for q in o])]
        for q in o:
            if left <= 0: break
            p = np.array([X[q], Z[q]]); a = np.arange(0, 6.28, .4); y, w = town.at(p[0] + np.outer([.3, .5], np.cos(a)).ravel(), p[1] + np.outer([.3, .5], np.sin(a)).ravel())
            if town.no[y, w].any() or town.used[y, w].any() or mine and min(np.hypot(*(p - m)) for m in mine) < 1. : continue
            if any(shapely.LineString(town.open[e][:2]).distance(shapely.Point(p)) < 1 for e in ot.query(shapely.Point(p), 'dwithin', 6)): continue
            d = np.arange(.4, 3.2, .15); y, w = town.at(p[0] + d[:, None] * np.cos(a), p[1] + d[:, None] * np.sin(a)); h = town.wall[y, w]
            if not h.any(): continue
            t = np.where(h.any(0), h.argmax(0), 99); m = a[t == t.min()].mean() if np.ptp(a[t == t.min()]) < 3 else a[t.argmin()]; pl.append((3, *p, float(np.arctan2(-np.cos(m), -np.sin(m))))); mine.append(p); left -= 1; n += 1
    print('corners', len(done), 'places', n)
# ------------------------------------------------------------------ writing
def save(town, out, pl):
    """Sorted by tile. run: tile i j, first thing, number of things, first place, number of places. Positions in 1/250 m from the tile's corner."""
    t = lambda o: (int(o[1] // T), int(o[2] // T)); out.sort(key=lambda o: (t(o), o[1], o[2])); pl.sort(key=lambda p: (t(p), p[1], p[2])); keys = sorted({t(o) for o in out + pl}); run, a, b = [], 0, 0
    for k in keys: n, m = sum(t(o) == k for o in out), sum(t(p) == k for p in pl); run += [*k, a, n, b, m]; a += n; b += m
    q = lambda l, c, d: np.array([round((o[c] - t(o)[d] * T) * 250) for o in l], np.uint16); y = lambda l: np.array([round(o[3] / (2 * np.pi) * 65536) % 65536 for o in l], np.uint16)
    n = pack(os.path.join(ROOT, 'public', 'camps', 'camps.bin'), dict(kinds=[k[0] for k in KINDS], size=[k[1:3] for k in KINDS]), dict(run=np.array(run, np.int32), o_kind=np.array([o[0] for o in out], np.uint8), o_x=q(out, 1, 0), o_z=q(out, 2, 1), o_yaw=y(out), o_seed=np.array([int(o[4] * 65535) for o in out], np.uint16), p_kind=np.array([p[0] for p in pl], np.uint8), p_x=q(pl, 1, 0), p_z=q(pl, 2, 1), p_yaw=y(pl)))
    c = collections.Counter(KINDS[o[0]][0] for o in out); print(dict(c)); print('shelters', sum(KINDS[o[0]][3] for o in out), 'things', len(out), 'places', dict(sorted(collections.Counter(p[0] for p in pl).items())), len(pl), 'bytes', n, f'{time.time()-T0:.0f}s')
def draw(town, out, pl, path):
    c = np.array([(70, 70, 76), (176, 172, 164), (120, 140, 110), (96, 140, 84), (190, 180, 150), (220, 210, 170), (70, 110, 70), (90, 150, 110), (200, 188, 170), (110, 108, 104), (120, 150, 190)], np.uint8)[town.cls]; c[town.wall] = (52, 44, 40); c[np.asarray(town.bad).astype(bool) & ~town.wall] = (210, 90, 200); im = Image.fromarray(c); d = ImageDraw.Draw(im); P = lambda x, z: ((x - town.ox) * S, (z - town.oz) * S)
    for a, b, w in town.open: d.line([P(*a), P(*b)], [(0, 0, 0), (255, 40, 40), (255, 150, 0), (255, 230, 60), (60, 200, 255), (120, 120, 255), (0, 230, 180)][w], 3)
    for k, x, z, y, *_ in out: w, h = KINDS[k][1] / 2, KINDS[k][2] / 2; u, n = np.array([np.cos(y), -np.sin(y)]), np.array([np.sin(y), np.cos(y)]); p = np.array([x, z]); d.polygon([P(*(p + u * a * w + n * b * h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (40, 90, 220) if KINDS[k][3] else (40, 170, 220), (255, 255, 255))
    for k, x, z, y in pl: a, b = P(x, z); d.ellipse([a - 3, b - 3, a + 3, b + 3], [(0, 255, 0), (255, 255, 0), (255, 0, 0), (255, 255, 255)][k]); d.line([(a, b), (a + 8 * np.sin(y), b + 8 * np.cos(y))], (0, 0, 0), 1)
    im.save(path); np.save(path + '.npy', np.array([town.ox, town.oz]))
T0 = time.time()
if __name__ == '__main__': main()
