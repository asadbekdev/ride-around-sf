"""Fruit stands, food carts, folding tables, racks of clothes and doors with music: where they stand. Reads public/world (graph, tiles) and, through tools/market/fronts.mjs, the shop fronts that
features/shops draws there; writes public/market/market.json. Run again after a world rebuild or after the shops change:  .venv/bin/python pipeline/x_market.py"""
import collections, re, subprocess, sys, tempfile, zlib
import numpy as np
from common import *
FO = os.path.join(ROOT, 'public', 'market'); os.makedirs(FO, exist_ok=True)
hsh = lambda *s: zlib.crc32('/'.join(map(str, s)).encode()) / 2**32
# streets: name, west, east, south, north, and what they are like
STREETS = [('Mission Street', -122.4215, -122.4170, 37.7480, 37.7683, 'M'), ('24th Street', -122.4190, -122.4062, 37.7500, 37.7545, 'M'), ('Stockton Street', -122.4100, -122.4060, 37.7925, 37.7990, 'C'), ('Jefferson Street', -122.4205, -122.4125, 37.8060, 37.8095, 'W')]

def read_streets():
    m, a = unpack(os.path.join(OUT, 'graph.bin')); P = a['e_pts'].reshape(-1, 2) / 10; o = 0; E = []
    for k in range(m['counts'][1]):
        n = int(a['e_n'][k]); p = P[o:o + n]; o += n; f = int(a['e_flag'][k]); E.append(dict(id=k, name=m['names'][a['e_name'][k]], p=p, wl=a['e_wl'][k] / 10, wr=a['e_wr'][k] / 10, sw=a['e_sw'][k] / 10, sa=a['e_sa'][k] / 10, sb=a['e_sb'][k] / 10, c=int(a['e_cls'][k]), bridge=bool(f & 2), tunnel=bool(f & 4)))
    return E
def of(E, s):
    r = []
    for e in E:
        if e['name'] != s[0] or e['tunnel']: continue
        x, y = unproject(*e['p'].mean(0))
        if s[1] < x < s[2] and s[3] < y < s[4]: r.append(e)
    return r
def fronts(tiles):
    with tempfile.NamedTemporaryFile(suffix='.json') as f:
        subprocess.run(['node', os.path.join(ROOT, 'tools', 'market', 'fronts.mjs'), f.name, *[f'{i}_{j}' for i, j in sorted(tiles)]], check=True, cwd=ROOT); return json.load(open(f.name))
def near(e, x, z):
    """Distance from a street's line, metres along it, side (+1 right)."""
    p = e['p']; d = np.diff(p, axis=0); L = np.hypot(*d.T); L = np.where(L > 0, L, 1); v = np.array([x, z]) - p[:-1]; t = np.clip((v * d).sum(1) / L**2, 0, 1); q = p[:-1] + d * t[:, None]; r = np.hypot(x - q[:, 0], z - q[:, 1]); k = int(r.argmin()); return float(r[k]), float(np.r_[0, np.cumsum(L)][k] + t[k] * L[k]), 1 if (d[k][0] * v[k][1] - d[k][1] * v[k][0]) > 0 else -1

def music(F):
    """12 to 16 doors, no two within 105 m of each other, bars and kitchens first."""
    like = {'bar': ('norteno', 'bolero', 'salsa', 'norteno'), 'restaurant': ('cumbia', 'salsa', 'bolero', 'norteno'), 'general': ('cumbia', 'cumbia', 'salsa'), 'beauty': ('oldies', 'bolero', 'cumbia'), 'clothes': ('cumbia', 'salsa'), 'bakery': ('bolero', 'oldies'), 'laundry': ('oldies',), 'grocery': ('norteno', 'cumbia')}
    q = [f for f in F if f['like'] == 'M' and f['kind'] == 'shop' and f['trade'] in like and f['doors'] and not f['shut'] and not f['closed']]; q.sort(key=lambda f: ({'bar': 0, 'restaurant': .15, 'general': .2, 'beauty': .3}.get(f['trade'], .4) + (0 if 'M' in f['style'] else .5) + hsh('music', f['id'], f['u0']), f['id'])); out = []
    for f in q:
        d = f['doors'][0]; u = (d[0] + d[1]) / 2; x, z = f['x'] + f['tx'] * u + f['nx'] * .3, f['z'] + f['tz'] * u + f['nz'] * .3
        if len(out) < 16 and all(np.hypot(x - o['x'], z - o['z']) > 105 for o in out):
            l = like[f['trade']]; n = collections.Counter(o['style'] for o in out); near_ = {o['style'] for o in out if np.hypot(x - o['x'], z - o['z']) < 260}; s = min(l, key=lambda s: (s in near_, n[s], l.index(s))); out.append(dict(x=round(float(x), 2), z=round(float(z), 2), style=s, trade=f['trade'], name=f['name'], lat=float(unproject(x, z)[1])))
    return out

# --- where things stand. An item is [kind, x, z, yaw, width, seed, opens, closes, flags]: its front looks to (sin yaw, cos yaw); at a wall x, z lies on the wall, at the kerb and in the open it is the middle.
FREE = 1.3
class Room:
    """What already stands on the pavements: discs."""
    def __init__(s): s.c, s.cell = [], collections.defaultdict(list)
    def add(s, x, z, r, why): s.cell[int(x // 8), int(z // 8)].append(len(s.c)); s.c.append((x, z, r, why))
    def near(s, x, z, r): return [s.c[k] for i in range(int((x - r) // 8), int((x + r) // 8) + 1) for j in range(int((z - r) // 8), int((z + r) // 8) + 1) for k in s.cell.get((i, j), ())]
    def clear(s, x, z, yaw, hw, hd, gap=.12, skip=()):
        """Is a rectangle (half width, half depth) empty, with a margin?"""
        a, b = np.sin(yaw), np.cos(yaw)
        for cx, cz, r, why in s.near(x, z, hw + hd + 4):
            if why in skip: continue
            u, v = (cx - x) * b - (cz - z) * a, (cx - x) * a + (cz - z) * b
            if np.hypot(max(abs(u) - hw, 0), max(abs(v) - hd, 0)) < r + gap: return False
        return True
PROP = {0: .35, 1: .3, 2: .2, 3: 1.1, 4: .8, 5: .4, 6: .4, 7: 3.4, 8: .12, 9: .3, 10: .6, 11: .6, 12: .12, 13: .4, 14: .6}       # by kind of prop: hydrants and bus stops keep room round them
def standing(tiles):
    room = Room(); m, q = unpack(os.path.join(ROOT, 'public', 'furniture', 'city.bin')); run = {(int(r[0]), int(r[1])): r for r in q['run'].reshape(-1, 10)}
    for i, j in sorted(tiles):
        f = os.path.join(OUT, 'tiles', f'{i}_{j}.bin')
        if not os.path.exists(f): continue
        _, t = unpack(f); o = np.array((i * T, j * T))
        if 'p_pos' in t: [room.add(*(p / 50 + o), PROP.get(int(k), .4), 'stop' if k == 7 else 'prop') for p, k in zip(t['p_pos'].reshape(-1, 2), t['p_kind']) if k != 9]
        if 't_pos' in t: [room.add(*(p / 50 + o), .28 + z * .011, 'tree') for p, z in zip(t['t_pos'].reshape(-1, 2), t['t_size'])]
        r = run.get((i, j))
        if r is not None: [room.add(q['q_x'][k] / 50 + o[0], q['q_z'][k] / 50 + o[1], .7 if q['q_k'][k] == 4 else .16, 'pole') for k in range(int(r[6]), int(r[6] + r[7]))]
    f = os.path.join(ROOT, 'public', 'camps', 'camps.bin')
    if os.path.exists(f):
        try:
            m, c = unpack(f)
            for i, j, o, n, *_ in c['run'].reshape(-1, 6): [room.add(i * T + float(c['o_x'][k]) / 250, j * T + float(c['o_z'][k]) / 250, max(m['size'][c['o_kind'][k]]) / 2, 'camp') for k in range(int(o), int(o + n))]
        except (KeyError, ValueError) as e: print('camps.bin looks different now, tents are not avoided:', repr(e))
    return room
def ground(boxes):
    """Kind of ground (core/tile.ts) on grids."""
    with tempfile.TemporaryDirectory() as d:
        json.dump(boxes, open(os.path.join(d, 'i.json'), 'w')); subprocess.run(['node', os.path.join(ROOT, 'tools', 'market', 'ground.mjs'), os.path.join(d, 'i.json'), os.path.join(d, 'o.json')], check=True, cwd=ROOT); return [np.frombuffer(o.encode(), np.uint8).reshape(b[3], b[2]) - 97 for o, b in zip(json.load(open(os.path.join(d, 'o.json'))), boxes)]
yaw = lambda x, z: round(float(np.arctan2(x, z)), 3)
NOTFRUIT = re.compile(r'meat|carnicer|seafood|fish|cheddar|rind|brine|smoked|salumeria|alimentari|milk|dry goods|larder|liquor|two doors', re.I)
def gaps(f, a=.12, door=.22):
    """Stretches of a front without a door, metres along it."""
    c = f['u0'] + a; out = []
    for d in sorted(f['doors']) + [[f['u1'] - a + door, 1e9]]:
        if d[0] - door - c > .6: out.append((c, min(d[0] - door, f['u1'] - a)))
        c = max(c, d[1] + door)
    return out
def walls(F, room):
    """Things at the walls of shops: fruit in front of grocers, clothes, suitcases, machines that take coins."""
    out = []; at = lambda f, u, d=0.: (f['x'] + f['tx'] * u + f['nx'] * d, f['z'] + f['tz'] * u + f['nz'] * d)
    def put(f, kind, a, b, deep, o, c, flags=0, turn=0., d=0., skip=(), corner=5.5):
        u, w = (a + b) / 2, b - a; x, z = at(f, u, deep / 2); y = yaw(f['nx'], f['nz']); wide = f['d'] - f['w']         # wide: from the wall to the kerb
        if wide < deep + FREE + .06 or not room.clear(x, z, y, w / 2, deep / 2, skip=skip): return False
        x2, z2 = at(f, u, deep + FREE / 2)
        if not room.clear(x2, z2, y, w / 2 + .2, FREE / 2, 0, skip=skip): return False
        for e in f['edge']['p'][[0, -1]]:       # corners stay open
            if np.hypot(*(np.array(at(f, u)) - e)) < f['w'] + corner: return False
        px, pz = at(f, u, d); out.append([kind, round(px, 2), round(pz, 2), round(y + turn, 3), round(w, 2), int(hsh(f['id'], kind, round(u, 1)) * 65535), o, c, flags]); [room.add(*at(f, v, deep / 2), deep / 2, 'market') for v in np.arange(a + deep / 2, b, deep * .8)]; f['busy'].append((a - .3, b + .3)); return True
    for f in sorted(F, key=lambda f: (f['id'], f['u0'])):
        if f['kind'] != 'shop' or f['shut'] or f['closed'] or not f['doors']: continue
        f['busy'] = []; h = lambda k: hsh(f['id'], f['u0'], k); G = gaps(f); M, C = f['like'] == 'M', f['like'] == 'C'; zh = 2 if C else 0; late = 1 if h('late') < .3 else 0
        if f['trade'] == 'grocery' and not NOTFRUIT.search(f['name']) and f['like'] != 'W' or C and f['trade'] == 'general' and f['native'] and h('green') < .7:
            for a, b in G:
                n = min(int((b - a) / .5), 10)
                if n < 2: continue
                m = (a + b) / 2; q = (8 - (h('o') < .4) * .5, 19 + late); own = zh | (0 if f['awning'] in (1, 2) else 1)
                # where the pavement is narrow two steps instead of three, and shorter beside a tree or a pole; only the deep one hides the shop's own crates
                any(put(f, 'stand', c - k * .25, c + k * .25, deep, *q, own | fl, skip=() if fl else ('crate',), corner=far) for k in range(n, min(n, 4) - 1, -1) for deep, fl, far in ((1.24, 0, 5.5), (.85, 4, 3.4)) for c in (m, a + k * .25, b - k * .25))
        elif (f['trade'] == 'clothes' or f['room'] == 'goods' and h('what') < .55) and (M or C and h('few') < .5):
            for a, b in G:
                n = min(int((b - a - .1) / 1.62), 3 if f['trade'] == 'clothes' else 2)
                for k in range(n): m = (a + b) / 2 + (k - (n - 1) / 2) * 1.62; bag = f['room'] == 'goods' and (h('bag') < .6 or k == 1); put(f, 'bags' if bag else 'rack', m - .78, m + .78, .78, 10, 19, zh, d=.42)
        elif f['trade'] == 'flowers' or f['trade'] == 'florist':
            for a, b in G: put(f, 'flowers', a, min(b, a + 2.4), .9, 9, 19, zh, d=0)
        if (M or C) and f['trade'] in ('laundry', 'general', 'restaurant', 'bakery', 'grocery', 'clothes') and h('coin') < .13:
            d = f['doors'][0]; car = h('car') < .45; w = 1.3 if car else .84
            for a, b in ((d[1] + .15, d[1] + .15 + w), (d[0] - .15 - w, d[0] - .15)):
                if a > f['u0'] and b < f['u1'] and all(b < p or a > q for p, q in f['busy']) and put(f, 'ride' if car else 'gum', a, b, .86 if car else .4, 8, 21, zh, turn=np.pi / 2 if car else 0, d=.46 if car else .2): break
    return out
#        what         half width, half depth (with who serves and who buys: from .1 to 2.1 m off the kerb), hours
CARTS = {'fruit': (.95, 10, 19.5), 'dogs': (.8, 17, 26), 'tamales': (.8, 6.5, 13), 'elote': (.78, 12, 21.5), 'ice': (1.25, 11, 19), 'flowers': (.9, 9, 19), 'goods': (1.0, 9.5, 19.5)}
def kerb(E, F, room, want, name, seed):
    """Carts at the kerb, their front to the houses. want: kinds in order, none of them closer than `gap` to another."""
    S = []; side_of = collections.defaultdict(list)
    for f in F: side_of[f['edge']['id'], f['side']].append(f)
    for e in E:
        p = e['p']; d = np.diff(p, axis=0); L = np.hypot(*d.T); cum = np.r_[0, np.cumsum(L)]
        for side in (1, -1):
            for t in np.arange(15, cum[-1] - 15, .5):
                k = min(int(np.searchsorted(cum, t, 'right')) - 1, len(d) - 1); dx, dz = d[k] / L[k]; nx, nz = (-dz * side, dx * side); w = e['wr'] if side > 0 else e['wl']; c = p[k] + d[k] / L[k] * (t - cum[k]); fs = [f for f in side_of[e['id'], side] if abs((f['at']) - t) < (f['u1'] - f['u0']) / 2 + 2]; deep = min([f['d'] - f['w'] for f in fs], default=e['sw']); S.append((hsh(name, seed, e['id'], side, float(t)), c[0], c[1], nx, nz, w, deep))
    S.sort(); out = []; did = []
    for kind, gap in want:
        hw, a, b = CARTS[kind]
        for h, cx, cz, nx, nz, w, deep in S:
            x, z = cx + nx * (w + 1.07), cz + nz * (w + 1.07)
            if any(np.hypot(x - u, z - v) < gap for u, v in did) or deep < 3.35: continue
            y = yaw(nx, nz); X, Z = cx + nx * (w + 1.0), cz + nz * (w + 1.0)
            if not room.clear(X, Z, y, hw + .1, .9, .05): continue
            q = 2.0 + FREE / 2        # the free strip behind those who buy
            if not room.clear(cx + nx * (w + q), cz + nz * (w + q), y, hw + .5, FREE / 2, 0): continue
            did.append((x, z)); room.add(x, z, .9, 'market'); out.append([kind, round(float(x), 2), round(float(z), 2), round(y + (np.pi / 2 if kind == 'ice' else 0), 3), 1.5, int(h * 1e6) % 65536, a, b, 0]); break
        else: print('no room for', kind, 'on', name)
    return out
OPEN = (1, 8)       # pavement, square; the paths over a square stay free
def square(room, x, z, r, axis, want, tag, also=()):
    """Things in the open: the free place next to a point, clear of everything by the free strip."""
    from scipy import ndimage
    s = .5; n = int(2 * r / s); g = ground([[x - r, z - r, n, n, s]])[0]; ok = np.isin(g, OPEN + tuple(also)); X, Z = x - r + (np.arange(n) + .5) * s, z - r + (np.arange(n) + .5) * s; XX, ZZ = np.meshgrid(X, Z)
    for i in range(int((x - r) // T), int((x + r) // T) + 1):
        for j in range(int((z - r) // T), int((z + r) // T) + 1):
            f = os.path.join(OUT, 'tiles', f'{i}_{j}.bin')
            if not os.path.exists(f): continue
            _, t = unpack(f); P = t['b_pts'].reshape(-1, 2) / 50 + (i * T, j * T); o = q = 0
            for b in range(len(t['b_h'])):
                for k in range(int(t['b_rings'][b])):
                    m = int(t['b_ring'][q]); q += 1; w = P[o:o + m]; o += m
                    if k or w[:, 0].max() < x - r or w[:, 0].min() > x + r or w[:, 1].max() < z - r or w[:, 1].min() > z + r: continue
                    a, b_ = w, np.roll(w, -1, 0); hit = np.zeros(ok.shape, bool)
                    for (ax, az), (bx, bz) in zip(a, b_): hit ^= ((az > ZZ) != (bz > ZZ)) & (XX < ax + (bx - ax) * (ZZ - az) / np.where(bz == az, 1e-9, bz - az))
                    ok &= ~hit
    for cx, cz, cr, _ in room.near(x, z, r): ok &= np.hypot(XX - cx, ZZ - cz) > cr
    D = ndimage.distance_transform_edt(np.pad(ok, 1))[1:-1, 1:-1] * s; out = []
    for kind, half, w, a, b, flags in want:       # half: how far its outermost corner lies from its middle
        c = np.argwhere(D > half + FREE * .8); best = None
        for r_, c_ in c:
            px, pz = X[c_], Z[r_]; v = np.hypot(px - x, pz - z) + hsh(tag, kind, r_, c_) * 1.5
            if best is None or v < best[0]: best = (v, px, pz)
        if best is None: print('no room for', kind, 'at', tag); continue
        _, px, pz = best; turn = min(((abs(np.angle(np.exp(1j * (np.arctan2(x - px, z - pz) - (axis + k * np.pi / 2))))), axis + k * np.pi / 2) for k in range(4)))[1]; out.append([kind, round(float(px), 2), round(float(pz), 2), round(float(np.angle(np.exp(1j * turn))), 3), w, int(hsh(tag, len(out)) * 65535), a, b, flags]); D = np.minimum(D, np.maximum(np.hypot(XX - px, ZZ - pz) - half * .8, 0)); room.add(px, pz, half * .8, 'market')
    return out
def tents(room, x, z, r, axis, n, tag):
    """A market: two rows of tents that look at each other over a lane of 4.6 m."""
    s = .5; m = int(2 * r / s); g = ground([[x - r, z - r, m, m, s]])[0]; best = None; look = lambda px, pz: g[min(max(int((pz - z + r) / s), 0), m - 1), min(max(int((px - x + r) / s), 0), m - 1)] == 8
    ca, sa = np.cos(axis), np.sin(axis)
    for o in range(-40, 41, 2):
        for q in range(-24, 25, 2):
            got = []
            for k in range(n // 2):
                for side in (-1, 1):
                    u, v = o * .5 + (k - (n / 2 - 1) / 2) * 3.35, q * .5 + side * 3.85; px, pz = x + u * ca + v * sa, z - u * sa + v * ca
                    if all(look(px + a * ca + b * sa, pz - a * sa + b * ca) for a in (-1.9, 0, 1.9) for b in (-1.9, 0, 1.9)) and room.clear(px, pz, axis, 1.55, 1.55, .3): got.append((px, pz, axis + (np.pi if side > 0 else 0)))
            v = len(got) * 10 - np.hypot(o, q) * .1
            if best is None or v > best[0]: best = (v, got)
    out = [['tent', round(float(a), 2), round(float(b), 2), round(float(np.angle(np.exp(1j * c))), 3), 3.0, int(hsh(tag, k) * 65535), 7, 17.5, k] for k, (a, b, c) in enumerate(best[1])]; [room.add(i[1], i[2], 1.9, 'market') for i in out]; return out

if __name__ == '__main__':
    E = read_streets(); S = [(s, e) for s in STREETS for e in of(E, s)]; tiles = set(); PLACES = [(1555, 572), (1600, 522), (1660, 1998), (1710, 1945), (2110, -1100), (955, 1140)]
    for s, e in S:
        for x, z in e['p']: tiles |= {(int((x + a) // T), int((z + b) // T)) for a in (-22, 22) for b in (-22, 22)}
    room = standing(tiles | {(int((x + a) // T), int((z + b) // T)) for x, z in PLACES for a in (-60, 60) for b in (-60, 60)}); F = []
    for f in fronts(tiles):
        m = (f['u0'] + f['u1']) / 2; x, z = f['x'] + f['tx'] * m, f['z'] + f['tz'] * m; best = min(((*near(e, x, z), s, e) for s, e in S), key=lambda v: v[0]); d, t, side, s, e = best; w = e['wr'] if side > 0 else e['wl']
        q = e['p'][-1] - e['p'][0]; q = q / (np.hypot(*q) or 1)
        if d > w + e['sw'] + 7 or abs(q[0] * f['nx'] + q[1] * f['nz']) > .5: continue
        f.update(edge=e, street=s[0], like=s[5], at=t, side=side, d=d, w=w); F.append(f); [room.add(*q_, 'crate' if q_[2] == .42 and f['trade'] == 'grocery' else 'shop') for q_ in f['solids']]
    print('fronts on the streets', len(F), collections.Counter((f['street'], f['trade']) for f in F if f['kind'] == 'shop').most_common(12))
    M = music(F); I = walls(F, room); on = lambda n: ([e for s, e in S if s[0] == n], [f for f in F if f['street'] == n]); st = lambda e: float(np.arctan2(*(e['p'][-1] - e['p'][0]))); mission, east = st(on('Mission Street')[0][0]), st(on('24th Street')[0][0])
    I += kerb(*on('Mission Street'), room, [('fruit', 60), ('elote', 60), ('dogs', 60), ('tamales', 60), ('fruit', 60), ('goods', 50), ('elote', 60), ('dogs', 60), ('fruit', 60), ('flowers', 50), ('tamales', 60), ('ice', 50), ('goods', 50), ('dogs', 60), ('fruit', 60), ('elote', 50), ('goods', 40), ('dogs', 45), ('tamales', 45), ('fruit', 45)], 'Mission Street', 1)
    I += kerb(*on('24th Street'), room, [('fruit', 60), ('ice', 60), ('elote', 60), ('flowers', 50), ('tamales', 60), ('goods', 50), ('fruit', 50), ('dogs', 60)], '24th Street', 1)
    I += kerb(*on('Jefferson Street'), room, [('dogs', 60), ('fruit', 60), ('goods', 50), ('ice', 50), ('goods', 50)], 'Jefferson Street', 1); I += kerb(*on('Stockton Street'), room, [('goods', 40), ('goods', 40)], 'Stockton Street', 1)
    day = lambda k: ('goods', 1.05, 1.83, 9.5, 19.5, k)
    for tag, (x, z), want in (('16th west', PLACES[0], [('dogs', .8, 1.5, 16, 26, 0)] + [day(k) for k in range(4)] + [('flowers', .8, 1.5, 8, 19, 0)]), ('16th east', PLACES[1], [('tamales', .8, 1.5, 6, 13, 0)] + [day(k) for k in range(4, 6)]), ('24th west', PLACES[2], [('fruit', .95, 1.5, 9.5, 20, 0)] + [day(k) for k in range(6, 10)] + [('elote', .8, 1.5, 12, 22, 0)]), ('24th east', PLACES[3], [('tamales', .8, 1.5, 6, 13, 0), ('flowers', .8, 1.5, 8, 19, 0)] + [day(k) for k in range(10, 12)])): I += square(room, x, z, 24, mission, want, tag)
    I += tents(room, *PLACES[4], 46, float(np.arctan2(7, 40)), 10, 'UN Plaza'); I += square(room, *PLACES[5], 40, .1, [('ice', .9, 1.5, 10.5, 19.5, 0)], 'Dolores Park')
    KIND = ['stand', 'rack', 'bags', 'gum', 'ride', 'flowers', 'fruit', 'dogs', 'tamales', 'elote', 'ice', 'goods', 'tent']; by = collections.defaultdict(list)
    for i in I: by[f'{int(i[1] // T)}_{int(i[2] // T)}'].append([KIND.index(i[0]), *i[1:]])
    json.dump(dict(kinds=KIND, music=[{k: m[k] for k in ('x', 'z', 'style')} for m in M], tiles={k: sorted(by[k], key=lambda v: (v[1], v[2])) for k in sorted(by)}), open(os.path.join(FO, 'market.json'), 'w'), separators=(',', ':')); json.dump([{k: m[k] for k in ('x', 'z', 'style')} for m in M], open(os.path.join(ROOT, 'src', 'features', 'market', 'music.json'), 'w'), separators=(',', ':'))
    print('music', len(M), collections.Counter(m['style'] for m in M)); print('things', len(I), collections.Counter(i[0] for i in I)); print({k: len(v) for k, v in sorted(by.items())})
    for n, x0, x1, z0, z1 in (('Mission', 1500, 1800, 200, 2500), ('24th', 1800, 2900, 1800, 2100), ('Stockton', 2400, 2800, -3300, -2500), ('Wharf', 1500, 2300, -4400, -4000), ('UN Plaza', 2000, 2250, -1250, -950)): print(n, collections.Counter(i[0] for i in I if x0 < i[1] < x1 and z0 < i[2] < z1))
