"""Paint on the city's walls. Three steps, all without hands on them:
  zones  where shops are closed and how many (src/features/shops/zones.json), from the street graph
  art    draws the tags, throw-ups, stickers, murals (public/tags/*.webp): pipeline/x_tags.py art
  place  asks the builders of houses, blocks and shops what their walls look like (src/features/tags/bake/walls.mjs) and finds room on them: public/tags/tags.bin
Run again after the city or the shops have changed:  .venv/bin/python pipeline/x_tags.py [zones] [place] [art]   (without a word: zones and place; `again` = place without asking for the walls anew)"""
import sys, subprocess, collections
from common import *
FEAT = os.path.join(ROOT, 'src', 'features'); PUB = os.path.join(ROOT, 'public', 'tags'); os.makedirs(PUB, exist_ok=True)

class Streets:
    def __init__(s):
        m, a = unpack(os.path.join(OUT, 'graph.bin')); s.meta = m; pts = a['e_pts'] / 10; n = a['e_n'].astype(int); o = 0; s.e = []
        for k in range(len(n)): s.e.append(dict(name=m['names'][a['e_name'][k]], cls=m['classes'][a['e_cls'][k]], p=pts[o:o + n[k] * 2].reshape(-1, 2), wl=a['e_wl'][k] / 10, wr=a['e_wr'][k] / 10, walk=a['e_sw'][k] / 10, bridge=bool(a['e_flag'][k] & 2), tunnel=bool(a['e_flag'][k] & 4), y=a['e_y'][k * 2:k * 2 + 2] / 100)); o += n[k] * 2
        s.by = collections.defaultdict(list); [s.by[e['name']].append(e) for e in s.e]; s.hood = a['hood']; s.hm = m['hood']; s.hn = m['hoods']
    def pts(s, n): return np.vstack([e['p'] for e in s.by[n]])
    def cross(s, a, b):
        """Where two streets meet."""
        A, B = s.pts(a), s.pts(b); d = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1]); i, j = np.unravel_index(d.argmin(), d.shape); return (A[i] + B[j]) / 2
    def stretch(s, n, a=None, b=None, pad=12.):
        """Pieces x0 z0 x1 z1 of a street between two others."""
        out = []; lo = hi = None
        if a: P, Q = s.cross(n, a), s.cross(n, b); D = Q - P; L = np.hypot(*D); D = D / L; lo, hi = -pad, L + pad
        for e in s.by[n]:
            p = e['p']
            for q in range(len(p) - 1):
                u, v = p[q], p[q + 1]
                if a:
                    t0, t1 = (u - P) @ D, (v - P) @ D; w = abs((u - P) @ np.array([-D[1], D[0]]))
                    if w > 90 or max(t0, t1) < lo or min(t0, t1) > hi: continue
                    f = lambda t: min(1, max(0, (t - t0) / (t1 - t0))) if abs(t1 - t0) > 1e-6 else 0
                    c, d = sorted((f(lo), f(hi))) if abs(t1 - t0) > 1e-6 else (0, 1); u, v = u + (v - u) * c, u + (v - u) * d
                if np.hypot(*(v - u)) > .5: out.append((u, v))
        return out
    def hoodat(s, x, z): w, d, c, x0, z0 = s.hm; i, j = int((x - x0) // c), int((z - z0) // c); return s.hn[s.hood[j * w + i]] if 0 <= i < w and 0 <= j < d else ''

# ---------------------------------------------------------------- closed shops
# name of the zone: share of fronts closed by day, share that lets the shutter down at night, code of the names (shops/names.ts; '' = as the place has it)
ZONES = {'tenderloin': (.33, .62, 'L'), 'sixth': (.35, .62, 'L'), 'midmarket': (.42, .6, 'L'), 'soma': (.2, .5, ''), 'mission': (.15, .5, ''), 'sixteenth': (.14, .45, ''), 'haight': (.0, .3, ''), 'centre': (.0, .34, '')}
STREETS = [('sixth', '6th Street', 'Market Street', 'Harrison Street', 24), ('midmarket', 'Market Street', '5th Street', 'Van Ness Avenue', 34), ('soma', 'Mission Street', '4th Street', '11th Street', 26), ('soma', 'Howard Street', '5th Street', '10th Street', 26), ('soma', 'Folsom Street', '5th Street', '11th Street', 24),
    ('mission', 'Mission Street', '14th Street', 'Cesar Chavez Street', 26), ('mission', 'Mission Street', '13th Street', '14th Street', 26), ('sixteenth', '16th Street', 'Valencia Street', 'South Van Ness Avenue', 22), ('mission', '24th Street', 'Mission Street', 'Potrero Avenue', 20), ('haight', 'Haight Street', 'Masonic Avenue', 'Stanyan Street', 22)]
AREAS = [('tenderloin', [('Geary Street', 'Mason Street'), ('Market Street', 'Mason Street'), ('Market Street', '6th Street'), ('Market Street', 'Golden Gate Avenue'), ('McAllister Street', 'Larkin Street'), ('Golden Gate Avenue', 'Larkin Street'), ('Geary Street', 'Larkin Street')], 20),
    ('centre', [('Bush Street', 'Kearny Street'), ('Market Street', 'Kearny Street'), ('Market Street', 'Mason Street'), ('Bush Street', 'Mason Street')], 10), ('centre', [('Broadway', 'Kearny Street'), ('Bush Street', 'Kearny Street'), ('Bush Street', 'Powell Street'), ('Broadway', 'Powell Street')], 6)]
def zones(S):
    from shapely.geometry import MultiLineString, Polygon; from shapely.ops import linemerge
    out = dict(kinds=[[k, *v] for k, v in ZONES.items()], lines=[], areas=[]); names = list(ZONES)
    for z, n, a, b, r in STREETS:       # nearly straight: a few long pieces will do
        g = linemerge(MultiLineString([(tuple(p.round(2)), tuple(q.round(2))) for p, q in S.stretch(n, a, b)])); g = [q.simplify(3) for q in getattr(g, 'geoms', [g])]
        for l in g: c = list(l.coords); out['lines'] += [[names.index(z), r, *(round(v, 1) for v in (*p, *q))] for p, q in zip(c, c[1:])]
    for z, c, pad in AREAS: g = Polygon([S.cross(a, b) for a, b in c]).buffer(pad, join_style=2); out['areas'].append([names.index(z), [round(float(v), 1) for p in g.exterior.coords[:-1] for v in p]])
    f = os.path.join(FEAT, 'shops', 'zones.json'); json.dump(out, open(f, 'w'), separators=(',', ':')); print('zones', len(out['lines']), 'pieces of street,', len(out['areas']), 'areas,', os.path.getsize(f), 'bytes')

# ---------------------------------------------------------------- where paint may go
# zone: streets (from, to), how far from the middle of the street a wall may stand
WALLS = {
    'clarion': dict(reach=16, extra=[(1408, 781, 1592, 781)]),
    'balmy': dict(reach=16, streets=[('Balmy Street', None, None)]),
    'alley': dict(reach=16, streets=[(n, None, None) for n in ('Osage Alley', 'Lilac Street', 'Cypress Street', 'Lucky Street', 'Wiese Street', 'Hoff Street', 'Sycamore Street', 'Horace Street', 'Virgil Street')]),
    'mission': dict(reach=30, streets=[('Mission Street', '14th Street', 'Cesar Chavez Street'), ('24th Street', 'Mission Street', 'Potrero Avenue'), ('16th Street', 'Valencia Street', 'South Van Ness Avenue'), ('Mission Street', '13th Street', '14th Street')]),
    'soma': dict(reach=20, box=(2050, -1330, 3080, -120), streets=[(n, None, None) for n in ('Stevenson Street', 'Jessie Street', 'Minna Street', 'Natoma Street', 'Tehama Street', 'Clementina Street', 'Moss Street', 'Russ Street', 'Langton Street', 'Rausch Street', 'Harriet Street', 'Shipley Street', 'Clara Street', 'Ringold Street', 'Dore Street', 'Sumner Street', 'Kissling Street', 'Lafayette Street', 'Grace Street', 'Washburn Street')]),
    'southofmarket': dict(reach=32, streets=[('6th Street', 'Market Street', 'Bryant Street'), ('Mission Street', '5th Street', '11th Street'), ('Howard Street', '5th Street', '11th Street'), ('Folsom Street', '5th Street', '11th Street')]),
    'tenderloin': dict(reach=30, area=0),
    'haight': dict(reach=24, streets=[('Haight Street', 'Central Avenue', 'Stanyan Street'), ('Haight Street', 'Webster Street', 'Pierce Street')]),
    'freeway': dict(reach=42, streets=[('13th Street', 'Mission Street', 'Bryant Street'), ('Division Street', None, None), ('Alameda Street', None, None), ('Treat Avenue', '16th Street', '20th Street'), ('Indiana Street', '22nd Street', 'Cesar Chavez Street'), ('Toland Street', None, None), ('Barneveld Avenue', None, None), ('Bayshore Boulevard', None, None)])}
TMP = os.path.join(ROOT, 'shots', 'tags', 'walls')
def reach(S):
    """Streets near which walls are looked at; the baker does the rest."""
    from shapely.geometry import LineString, MultiLineString, Polygon; from shapely.ops import linemerge
    Z = json.load(open(os.path.join(FEAT, 'shops', 'zones.json'))); out = []; miss = []
    for zone, o in WALLS.items():
        segs = [((a, b), (c, d)) for a, b, c, d in o.get('extra', [])]
        for n, a, b in o.get('streets', []):
            if n not in S.by: miss.append(n); continue
            segs += [(tuple(p.round(1)), tuple(q.round(1))) for p, q in S.stretch(n, a, b, 4)]
        if 'area' in o:
            P = Polygon(np.array(Z['areas'][o['area']][1]).reshape(-1, 2)).buffer(6)
            for e in S.e:
                if e['tunnel'] or len(e['p']) < 2: continue
                g = LineString(e['p']).intersection(P); segs += [(tuple(np.round(p, 1)), tuple(np.round(q, 1))) for l in getattr(g, 'geoms', [g]) if l.geom_type == 'LineString' and not l.is_empty for p, q in zip(list(l.coords), list(l.coords)[1:])]
        if 'box' in o: x0, z0, x1, z1 = o['box']; segs = [s for s in segs if x0 < (s[0][0] + s[1][0]) / 2 < x1 and z0 < (s[0][1] + s[1][1]) / 2 < z1]
        g = linemerge(MultiLineString([s for s in segs if s[0] != s[1]])); n = 0
        for l in getattr(g, 'geoms', [g]): c = list(l.simplify(1.).coords); out += [[zone, o['reach'], *(round(float(v), 1) for v in (*p, *q))] for p, q in zip(c, c[1:])]; n += l.length
        print(f'  {zone}: {n:.0f} m of street')
    print('not in the graph:', miss); json.dump(dict(lines=out, open=['clarion', 'balmy', 'alley']), open(TMP + '_in.json', 'w'))
def bake(S): reach(S); subprocess.run(['node', os.path.join(FEAT, 'tags', 'bake', 'walls.mjs'), TMP + '_in.json', TMP], check=True)

# ---------------------------------------------------------------- the pictures
NT, NB, NR, NS, NM = 72, 26, 9, 16, 12       # tags, throw-ups, rolled patches, stickers, murals
def art(S):
    """public/tags/paint.webp: how much paint (grey); tone.webp: its upper part again: 0 shine, .5 fill, 1 outline; murals.webp: one under the other. src/features/tags/atlas.json: where what is."""
    sys.path.insert(0, os.path.join(FEAT, 'tags', 'bake')); import art as D; from PIL import Image; from scipy import ndimage as nd
    items = [('blob', *D.blob(i, 480, 240)) for i in range(NB)] + [('roll', *D.roll(i)) for i in range(NR)] + [('sticker', *D.sticker(i)) for i in range(NS)] + [('tag', D.tag(i, 272, 136), None) for i in range(NT)]
    W, pad, H = 2048, 5, 4096; cov, ton = np.zeros((H, W), np.float32), np.full((H, W), .5, np.float32); out = [None] * len(items); x = y = row = 0; half = None; crop = []
    for k, (n, c, t) in enumerate(items): m = c > .06; ys, xs = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]; b = (max(0, xs[0] - 2), max(0, ys[0] - 2), xs[-1] + 3, ys[-1] + 3) if n != 'roll' else (0, 0, c.shape[1], c.shape[0]); crop.append((n, c[b[1]:b[3], b[0]:b[2]], None if t is None else t[b[1]:b[3], b[0]:b[2]]))
    order = sorted(range(len(items)), key=lambda k: (crop[k][0] == 'tag', -crop[k][1].shape[0]))
    for k in order:
        n, c, t = crop[k]; h, w = c.shape
        if half is None and n == 'tag': y += row; x = row = 0; half = y
        if x + w + pad * 2 > W: y += row; x = row = 0
        cov[y + pad:y + pad + h, x + pad:x + pad + w] = c
        if t is not None: i = nd.distance_transform_edt(np.pad(c, pad) < .05, return_distances=False, return_indices=True); ton[y:y + h + pad * 2, x:x + w + pad * 2] = np.pad(t, pad)[tuple(i)]
        out[k] = [int(x + pad), int(y + pad), int(w), int(h)]; x += w + pad * 2; row = max(row, h + pad * 2)
    H = -(-(y + row) // 64) * 64; half = -(-half // 64) * 64; print('atlas', W, H, 'tone', half); q = lambda a: Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8))
    def webp(im, name, *o): p = os.path.join(ROOT, 'shots', 'tags', name + '.png'); im.save(p); f = os.path.join(PUB, name + '.webp'); subprocess.run(['/opt/homebrew/bin/cwebp', '-quiet', '-m', '6', *o, p, '-o', f], check=True); print(' ', name, os.path.getsize(f) // 1024, 'KB')
    webp(q(cov[:H]), 'paint', '-q', '46', '-sharp_yuv'); webp(q(ton[:half]), 'tone', '-q', '38'); M = np.vstack([D.mural(i) for i in range(NM)]); webp(Image.fromarray(M), 'murals', '-q', '46', '-sharp_yuv')
    json.dump(dict(size=[W, H], tone=half, murals=[D.MW, D.MH, NM], n=dict(blob=NB, roll=NR, sticker=NS, tag=NT), at=out), open(os.path.join(FEAT, 'tags', 'atlas.json'), 'w'), separators=(',', ':'))

# ---------------------------------------------------------------- what goes where
# how often, per 10 m of paintable wall: patches, tags, throw-ups, stickers; homes: are garages and side walls of homes painted too; murals: at most so many
WANT = {'clarion': (.5, 3.2, .9, .5, True, 24), 'balmy': (.35, 1.5, .3, .3, True, 10), 'alley': (1.1, 2.4, .55, .2, True, 8), 'mission': (.8, 1.5, .3, .15, False, 5), 'soma': (1.1, 1.9, .5, .12, True, 2), 'southofmarket': (.8, 1.1, .22, .1, False, 0), 'tenderloin': (1.2, 2.2, .42, .2, False, 4), 'haight': (1.2, 5.5, 1., 1.2, False, 2), 'freeway': (.7, .8, .5, 0, False, 0)}
LIKE = {1: 1., 2: .75, 3: .5, 4: .9, 5: 2.2, 6: 2.4, 7: 2.0, 8: 2.4, 9: .4}      # what a hand looks for first: steel and boards
INKS = [0x161618, 0x161618, 0x161618, 0x23232a, 0xe9e9e4, 0xe9e9e4, 0xc4202a, 0x1f4fae, 0x6a2a8a, 0x1d7a46, 0xd9d4c8, 0xe8762a, 0x2a9ac8, 0xd84a90]
PAIRS = [(0xc9ccd0, 0x16161a), (0xc9ccd0, 0x16161a), (0xf1efe8, 0x16161a), (0x8cc6e6, 0x17337a), (0xf08ab4, 0x6a1040), (0xf4d23c, 0xb0201c), (0x8fd0a0, 0x125038), (0x2a2a30, 0xe8e6de), (0xf0913a, 0x3a1a5a), (0xb79adb, 0x2a1a5e), (0xe9dfc0, 0x7a2a1a), (0x55b8b0, 0x0f2f3a)]
LABELS = [(0xd8342c, 0x1a1a1e), (0x2f6fc0, 0x1a1a1e), (0xf2c43a, 0x1a1a1e), (0x3f9a5a, 0x101418), (0xe87aa8, 0x2a1020), (0xe9e4d6, 0x1a1a1e)]
def rnd(i, k=0):
    m = 0xffffffff; h = ((i + 1) * 374761393 & m) ^ ((k + 7) * 668265263 & m); h = ((h ^ h >> 13) * 1274126177) & m; return ((h ^ h >> 16) & m) / 4294967296
class Room:
    """One wall: tells whether a rectangle lies flat on one surface."""
    def __init__(s, w, C, D):
        s.w = w; W, N = w['W'], w['N']; s.c = C[w['at']:w['at'] + W * N].reshape(N, W); s.d = D[w['at']:w['at'] + W * N].reshape(N, W); s.reg = []; s.got = []; s.gr = np.array(w['ground'], np.float32)
        for k, q in enumerate(w['s'], 1):
            m = s.c == k; n = int(m.sum())
            if n < 40: continue
            for v, z in zip(*np.unique(s.d[m] // 25, return_counts=True)):      # the same paint on several planes: each for itself
                if z < 40: continue
                a = m & (np.abs(s.d - (v * 25 + 12)) <= 20); z = int(a.sum()); I = np.pad(a.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0))); s.reg.append(dict(q=q, k=q[0], m=a, I=I, n=z, any=a.any(0)))
    def flat(s, r, u, y, w, h, mar=.09):
        """Lower left corner u, y (metres on the wall), with a margin; returns how far out the surface is, or None."""
        a, b, c, e = int(np.floor((u - mar) * 10 + .02)), int(np.ceil((u + w + mar) * 10 - .02)), int(np.floor((y - mar) * 10 + .02)), int(np.ceil((y + h + mar) * 10 - .02))
        if a < 0 or c < 0 or b > s.w['W'] or (u + w + mar) > s.w['L'] or e > s.w['N']: return None
        I = r['I']
        if I[e, b] - I[c, b] - I[e, a] + I[c, a] != (b - a) * (e - c): return None
        d = s.d[c:e, a:b]; lo, hi = int(d.min()), int(d.max()); return hi / 1000 if hi - lo <= 12 else None
    def clear(s, u, y, w, h, over, by=.12):
        for (a, b, c, e, k) in s.got:
            if k in over and k != 'mural': continue
            x = min(u + w, a + c) - max(u, a); z = min(y + h, b + e) - max(y, b)
            if x > 0 and z > 0 and (k == 'mural' or x * z > by * min(w * h, c * e)): return False
        return True
class Ground:
    """Height of the pavement, from the tiles."""
    def __init__(s): s.t = {}
    def tile(s, i, j):
        if (i, j) not in s.t: f = os.path.join(OUT, 'tiles', f'{i}_{j}.bin'); s.t[i, j] = unpack(f)[1] if os.path.exists(f) else None
        return s.t[i, j]
    def __call__(s, x, z):
        i, j = int(x // 256), int(z // 256); t = s.tile(i, j)
        if 'H' not in t: h = t['h'].reshape(67, 67).astype(np.int64); q = h.copy(); q[:, 0] = np.cumsum(h[:, 0]); t['H'] = q.cumsum(1) / 100
        H = t['H']; u, v = (x - i * 256) / 4 + 1, (z - j * 256) / 4 + 1; c, r = int(u), int(v); fu, fv = u - c, v - r; return (H[r, c] * (1 - fu) + H[r, c + 1] * fu) * (1 - fv) + (H[r + 1, c] * (1 - fu) + H[r + 1, c + 1] * fu) * fv + .14
    def houses(s, x0, z0, x1, z1):
        """Outlines: polygon, faces."""
        for i in range(int(x0 // 256) - 1, int(x1 // 256) + 2):
            for j in range(int(z0 // 256) - 1, int(z1 // 256) + 2):
                a = s.tile(i, j)
                if a is None or 'b_h' not in a: continue
                p = r = 0
                for b in range(len(a['b_h'])):
                    for q in range(a['b_rings'][b]):
                        c = int(a['b_ring'][r]); r += 1
                        if q == 0 and a['b_kind'][b] != 10:
                            P = a['b_pts'][p * 2:(p + c) * 2].reshape(-1, 2) / 50 + (i * 256, j * 256)
                            if P[:, 0].max() > x0 and P[:, 0].min() < x1 and P[:, 1].max() > z0 and P[:, 1].min() < z1: yield P, a['b_face'][p:p + c]
                        p += c
YARDS = {'clarion': [((1410., 785.2), (1584., 772.2))], 'balmy': ['Balmy Street'], 'alley': ['Osage Alley', 'Lilac Street', 'Cypress Street', 'Lucky Street']}
def fences(S, G):
    """Board fences where a yard lies open to one of the Mission's alleys: from the corner of one house to the corner of the next, so that there is no way round. Real ones stand there, and carry half of the paint."""
    out = []; from shapely.geometry import LineString; from shapely.strtree import STRtree
    for zone, ways in YARDS.items():
        for way in ways:
            segs = [way] if isinstance(way, tuple) else [(tuple(a), tuple(b)) for a, b in S.stretch(way)]; P = np.array([segs[0][0], segs[-1][1]]) if isinstance(way, tuple) else S.pts(way); a = P[0]; b = P[np.hypot(*(P - a).T).argmax()]; a = P[np.hypot(*(P - b).T).argmax()]; L = np.hypot(*(b - a)); t = (b - a) / L
            hs = list(G.houses(*(np.minimum(a, b) - 30), *(np.maximum(a, b) + 30))); E = []; F = []
            for q, f in hs: E += [LineString([q[k], q[(k + 1) % len(q)]]) for k in range(len(q))]; F += list(f)
            T = STRtree(E); st = .2; n = int(L / st) + 1
            for side in (1, -1):
                m = np.array([-t[1], t[0]]) * side; D = np.full(n, 40.); K = np.zeros(n, int)
                for k in range(n):
                    o = a + t * k * st; ray = LineString([o + m * .5, o + m * 40])
                    for e in T.query(ray):
                        c = E[e].intersection(ray)
                        if not c.is_empty: d = float(np.hypot(*(np.array(c.centroid.coords[0]) - o)));
                        if not c.is_empty and d < D[k]: D[k] = d; K[k] = F[e]
                base = np.percentile(D[D < 9], 40) if (D < 9).sum() > 20 else None
                if base is None: continue
                front = D < base + 2.6; k = 0
                while k < n:
                    if front[k]: k += 1; continue
                    e = k
                    while e < n and not front[e]: e += 1
                    wide = (e - k) * st
                    if k > 0 and e < n and 1.4 < wide < 34 and not (D[k:e][K[k:e] == 1] < base + 6).any():
                        s0, s1 = k * st - st * .5 - .1, e * st - st * .5 + .1; d0, d1 = D[k - 1] + .12, D[e] + .12; p, q = a + t * s0 + m * d0, a + t * s1 + m * d1; out.append(dict(zone=zone, p=p, q=q, m=m, deep=float(min(D[k:e].max(), 30)) - base, way=way if isinstance(way, str) else 'Clarion'))
                    k = e
    return out
def place(S):
    walls = json.load(open(TMP + '.json')); raw = np.fromfile(TMP + '.bin', np.uint8); n = len(raw) // 3; C, D = raw[:n], raw[n:].view(np.int16); at = json.load(open(os.path.join(FEAT, 'tags', 'atlas.json'))); A = at['at']; g = np.random.default_rng(4127); out = []; cnt = collections.Counter(); left = {k: v[5] for k, v in WANT.items()}; shown = []; near = {}
    B0, R0, S0, T0 = 0, NB, NB + NR, NB + NR + NS; asp = [q[2] / q[3] for q in A]; code = {5: 1, 6: 2, 7: 2}
    def put(room, r, d, u, y, w, h, pic, c1, c2, kind, crop=(0, 0, 1, 1), flags=0, tilt=0.):
        W = room.w; x, z = W['x'] + W['tx'] * (u + w / 2) + W['nx'] * d, W['z'] + W['tz'] * (u + w / 2) + W['nz'] * d; q = r['q']; night = q[0] == 7; out.append(dict(x=x, y=W['lo'] + y + h / 2, z=z, nx=W['nx'], nz=W['nz'], w=w, h=h, pic=pic, c1=c1, c2=c2, kind=kind, crop=crop, slat=code.get(q[0], 0), phase=q[4] / 127 if night else 0, H=q[5] if night else 0, flags=flags, tilt=tilt, zone=W['zone'], wall=W, u=u, v=y, d=d, reg=r)); room.got.append((u, y, w, h, kind)); cnt[W['zone'], kind] += 1
    ground = Ground(); yards = fences(S, ground); rooms = []
    def hidden(w):      # behind one of the fences
        if w['zone'] not in YARDS: return False
        c = np.array([w['x'] + w['tx'] * w['L'] / 2 + w['nx'] * .3, w['z'] + w['tz'] * w['L'] / 2 + w['nz'] * .3])
        for f in yards:
            D = f['q'] - f['p']; l = np.hypot(*D); a = (c - f['p']) @ D / l; b = (c - f['p']) @ f['m']
            if -.35 < a < l + .35 and .15 < b < f['deep'] + 1: return True
        return False
    for w in walls:
        home = w['kind'] in (0, 1, 3) and not w['trade']; want = WANT[w['zone']]
        if hidden(w): continue
        if (w['named'] and not w['trade'] and w['zone'] != 'clarion') or (home and (not want[4])): continue
        rooms.append(Room(w, C, D)); rooms[-1].home = home
        if w['named'] and w['zone'] != 'clarion': rooms[-1].reg = [r for r in rooms[-1].reg if r['k'] in (5, 6, 7, 8)]      # a house that is known by its name: only the shutters of its shops
    def cut(w, h, q):
        """Which part of the picture, now and then turned left to right, and how far its colours are turned, so that the same one is not met twice in a street."""
        n = sum(k == q for _, _, k in shown); f = w / h / 2; cw, ch = (f, 1) if f < 1 else (1, 1 / f); cx = (1 - cw) * g.choice([.5, .5, 0, 1]) if cw > .55 else (1 - cw) * .5; cy = (1 - ch) * (1 if n % 2 == 0 else .4); c = (cx, cy, cx + cw, cy + ch); return (c if n % 2 == 0 else (c[2], c[1], c[0], c[3])), 128 + (0 if n == 0 else int([26, -24, 0, 40, -38, 14][(n - 1) % 6]))
    # the big pictures first; the alleys of the Mission get most of them
    def murals(room):
        w = room.w; z = w['zone']; best = []
        for r in room.reg:
            if r['k'] not in (1, 2, 3, 4) or r['n'] < 600: continue
            if z in ('soma', 'tenderloin', 'mission', 'haight', 'southofmarket') and (w['face'] == 1 or w['L'] < 7 or r['k'] == 3): continue
            u = .15; cols = np.nonzero(r['any'])[0]; u = max(u, cols[0] / 10 + .1); end = min(w['L'], cols[-1] / 10 + .1)
            while u < end - 2.6:
                got = None
                for h in ((4.4, 4.0, 3.6, 3.2, 2.8, 2.4, 2.05) if z not in ('soma', 'tenderloin') else (4.8, 4.4, 4.)):
                    for W in (8.4, 7.4, 6.4, 5.4, 4.6, 3.8, 3.2, 2.6):
                        if W / h > 2.7 or W / h < 1.02 or u + W > end: continue
                        a, b = int(u * 10), min(int((u + W) * 10), len(room.gr) - 1); y = float(room.gr[a:b + 1].max()) + (.12 if r['k'] != 4 else .1)
                        for up in (0, .2, .45, .8):
                            d = room.flat(r, u, y + up, W, h, .05)
                            if d is not None: got = (W, h, y + up, d); break
                        if got: break
                    if got: break
                if got and room.clear(u, got[2], got[0], got[1], (), .0): best.append((r, u, *got)); u += got[0] + g.uniform(.12, .5)
                else: u += .3
        return best
    cand = []
    for room in rooms:
        if left[room.w['zone']]: cand += [(room, *m) for m in murals(room)]
    g.shuffle(cand); cand.sort(key=lambda m: -min(m[3] * m[4], 22) * (1.0 if m[1]['k'] != 4 else .75) * (1.25 if m[0].w['dist'] < 9 else 1))
    for room, r, u, w, h, y, d in cand:
        z = room.w['zone']; x, zz = room.w['x'] + room.w['tx'] * u, room.w['z'] + room.w['tz'] * u
        if not left[z] or (z not in ('clarion', 'balmy') and any(np.hypot(x - a, zz - b) < 45 for a, b, _ in shown)): continue
        if z in ('alley', 'mission') and not (1100 < x < 2500 and 300 < zz < 2500): continue
        p = [sum(np.exp(-np.hypot(x - a, zz - b) / 60) for a, b, k in shown if k == q) * 10 + sum(k == q for _, _, k in shown) + g.random() * .5 for q in range(NM)]; q = int(np.argmin(p)); crop, turn = cut(w, h, q); put(room, r, d, u, y, w, h, q, turn, 0, 'mural', crop); shown.append((x, zz, q)); left[z] -= 1
    # the fences: panels of about five metres, most of them carrying a picture, the others what everybody leaves there
    panels = []; new = lambda x, z: int(np.argmin([sum(np.exp(-np.hypot(x - a, z - b) / 60) for a, b, k in shown if k == q) * 10 + sum(k == q for _, _, k in shown) * .3 + g.random() * .5 for q in range(NM)]))
    for f in yards:
        N = -f['m']; T = np.array([N[1], -N[0]]); p, q = (f['p'], f['q']) if (f['q'] - f['p']) @ T > 0 else (f['q'], f['p']); D = q - p; l = np.hypot(*D); D = D / l; N = np.array([-D[1], D[0]]); N = N if N @ f['m'] < 0 else -N; m = max(1, round(l / 5.2)); share = {'clarion': .85, 'balmy': .75, 'alley': .2}[f['zone']]; wood = int(g.integers(0, 6))
        for k in range(m):
            a, b = p + D * l * k / m, p + D * l * (k + 1) / m; W = l / m; G = [float(ground(*(a + D * W * v + N * .3))) for v in (0, .25, .5, .75, 1)]; y0, y1 = max(G) + .05, max(G) + g.choice([2.0, 2.1, 2.25]); panels.append((*a, *b, min(G) - .25, y1, wood if g.random() < .8 else int(g.integers(0, 6)))); got = []
            def lay(u, y, w, h, pic, c1, c2, kind, crop=(0, 0, 1, 1), flags=0): c = a + D * (u + w / 2); out.append(dict(x=c[0], y=y + h / 2, z=c[1], nx=N[0], nz=N[1], w=w, h=h, pic=pic, c1=c1, c2=c2, kind=kind, crop=crop, slat=3, phase=0, H=0, flags=flags, tilt=0., zone=f['zone'], wall=None)); got.append((u, y, w, h)); cnt[f['zone'], kind] += 1; assert u >= -1e-6 and u + w <= W + 1e-6 and y > max(G) and y + h < y1 + .001, (u, w, W, y, h, y1)
            B = .14; free = lambda u, y, w, h: all(min(u + w, A + c) - max(u, A) <= 0 or min(y + h, e + d) - max(y, e) <= 0 for A, e, c, d in got)
            if W > 2.4 and g.random() < share: w, h = np.floor(W / B) * B, y1 - y0 - .07; q = new(*a); crop, turn = cut(w, h, q); lay(0, y0, w, h, q, turn, 0, 'mural', crop); shown.append((*a, q)); continue
            if W > 2.2 and g.random() < .5: q = B0 + int(g.integers(0, NB)); w = min(g.uniform(1.8, 3.2), W - .3); w = min(w, 1.5 * asp[q]); u = np.floor(g.uniform(.1, W - w) / B) * B; lay(u, y0 + g.uniform(.1, max(.12, y1 - y0 - w / asp[q] - .15)), w, w / asp[q], q, *PAIRS[int(g.integers(0, len(PAIRS)))], 'blob')
            for _ in range(int(g.poisson(W * .5))):
                q = T0 + int(g.integers(0, NT)); h = g.uniform(.3, .75); w = h * asp[q]
                if w > W - .3 or w > 2.2: continue
                u = np.floor(g.uniform(.05, W - w) / B) * B; y = y0 + g.uniform(.3, max(.31, y1 - y0 - h - .1))
                if free(u, y, w, h): ink = INKS[int(g.integers(0, len(INKS)))]; lay(u, y, w, h, q, ink, ink, 'tag')
    # then everything small, wall by wall; some walls are full, most have a little, many nothing
    seq = int(g.integers(0, 99))
    for room in rooms:
        w = room.w; z = w['zone']; want = WANT[z]; reg = [r for r in room.reg if not (room.home and r['k'] in (1, 2, 3, 9) and w['face'] == 1 and z != 'clarion')]
        if not reg: continue
        steel = any(r['k'] in (4, 5, 6, 7, 8) for r in reg); heat = g.lognormal(-.55, 1.05) * (1.5 if steel else 1) * (.5 if room.home else 1) * (1.25 if w['face'] != 1 else 1)
        idle = g.random() < .22 or heat < .22; bare = [] if room.home else [r for r in reg if r['k'] in (5, 6, 7, 8) and r['n'] > 300]
        if idle and not bare: continue
        heat = min(heat, 3.6); own = [int(k) for k in g.integers(0, NT, 5)]; wt = np.array([r['n'] ** .8 * LIKE[r['k']] for r in reg]); wt /= wt.sum(); area = sum(r['n'] * min(1, LIKE[r['k']]) for r in reg) / 100; run = min(w['L'], area / 2.2)
        def spot(ww, hh, over, lo=.35, hi=1.9, kinds=None, by=.1, tries=36, only=None):
            for _ in range(tries):
                r = only or reg[int(g.choice(len(reg), p=wt))]
                if kinds and r['k'] not in kinds: continue
                c = np.nonzero(r['any'])[0]; u = g.uniform(c[0] / 10, max(c[0] / 10 + .01, c[-1] / 10 + .1 - ww)); y = float(room.gr[min(len(room.gr) - 1, int((u + ww / 2) * 10))]) + g.uniform(lo, max(lo + .01, hi)); d = room.flat(r, u, y, ww, hh)
                if d is not None and room.clear(u, y, ww, hh, over, by): return r, d, u, y
        def blob(only=None, hi=.95):
            q = B0 + int(g.integers(0, NB)); ww = g.uniform(1.5, 3.2); h = ww / asp[q]; p = spot(ww, h, ('patch',), .22, hi, (1, 2, 4, 5, 6, 7, 8), .02, only=only)
            if p: r, d, u, y = p; c = PAIRS[int(g.integers(0, len(PAIRS)))]; put(room, r, d, u, y, ww, h, q, *c, 'blob')
        def tag(only=None):
            q = T0 + (own[int(g.integers(0, 5))] if g.random() < .6 else int(g.integers(0, NT))); h = g.choice([g.uniform(.3, .55), g.uniform(.5, .95), g.uniform(.8, 1.25)], p=[.42, .43, .15]); ww = h * asp[q]
            if ww > 2.6: h *= 2.6 / ww; ww = 2.6
            p = spot(ww, h, ('patch', 'blob') if g.random() < .16 else ('patch',), .55, 1.75 - h * .5, None, .06, only=only)
            if p:
                r, d, u, y = p; L = np.dot(r['q'][1:4], (.3, .59, .11)); over = [o for o in room.got if o[4] == 'patch' and o[0] < u + ww / 2 < o[0] + o[2]]; ink = INKS[int(g.integers(0, len(INKS)))]; li = (ink >> 16) * .3 + (ink >> 8 & 255) * .59 + (ink & 255) * .11
                if abs(li - L) < 62: ink = 0x161618 if L > 95 else 0xe9e9e4
                put(room, r, d, u, y, ww, h, q, ink, ink, 'tag', tilt=float(g.normal(0, .045)) if r['k'] not in (5, 6, 7) else float(g.normal(0, .02)))
        for r in bare:      # a shutter or a board in these streets seldom stays clean for long
            for _ in range(max(1, round(r['n'] / 900))):
                if g.random() > {'tenderloin': .82, 'southofmarket': .82, 'soma': .7, 'mission': .55, 'haight': .4}.get(z, .6) * (.4 if r['k'] == 8 else 1): continue
                if g.random() < .45: blob(r, 1.2)
                for _ in range(int(g.integers(1, 4))): tag(r)
        if idle: continue
        N = lambda k: g.poisson(want[k] * heat * run / 10)
        for _ in range(min(N(0), 9)):       # patches near the colour of the wall, never quite it
            h = g.uniform(.6, 1.5); ww = h * g.uniform(1.1, 2.3); p = spot(ww, h, ('patch',), .25, 1.3, (1, 2, 3, 4, 5, 6, 8), .6)
            if p: r, d, u, y = p; c = np.array(r['q'][1:4], float); L = c.mean(); t = g.integers(0, 4); m = c * g.uniform(.78, .93) if t == 0 else np.clip(c * g.uniform(1.05, 1.2) + 5, 0, 246) if t == 1 else c * .55 + np.array([150, 148, 140]) * .45 if t == 2 else c * .8 + L * .2 + np.array([9, 3, -9]); m = m.clip(12, 246).astype(int); put(room, r, d, u, y, ww, h, R0 + int(g.integers(0, NR)), int(m[0]) << 16 | int(m[1]) << 8 | int(m[2]), 0, 'patch', flags=int(g.integers(0, 2)))
        for _ in range(min(N(2), 5)): blob()
        for _ in range(min(N(1), 14)): tag()
        for _ in range(min(N(3), 5)):
            h = g.uniform(.08, .16); q = S0 + int(g.integers(0, NS)); p = spot(h * asp[q], h, ('patch', 'tag', 'blob'), .9, 1.8, (1, 4, 5, 6, 8, 9), .0)
            if p: r, d, u, y = p; put(room, r, d, u, y, h * asp[q], h, q, *LABELS[int(g.integers(0, len(LABELS)))], 'sticker', tilt=float(g.normal(0, .16)))
    props(S, out, cnt, g, A, asp, S0, T0); check(out); write(out, cnt, panels)
def props(S, out, cnt, g, A, asp, S0, T0):
    """Grey cabinets and poles near the same streets."""
    m, a = unpack(os.path.join(ROOT, 'public', 'furniture', 'city.bin')); L = json.load(open(TMP + '_in.json'))['lines']; seg = np.array([l[2:] for l in L], float); zn = [l[0] for l in L]; run = a['run'].reshape(-1, 10)
    base = {(int(r[0]), int(r[1])): (int(r[2]), int(r[3])) for r in run}; T = 256
    def zone(x, z): d = seg[:, 2:] - seg[:, :2]; t = (((x - seg[:, 0]) * d[:, 0] + (z - seg[:, 1]) * d[:, 1]) / np.maximum((d ** 2).sum(1), 1e-6)).clip(0, 1); q = np.hypot(seg[:, 0] + d[:, 0] * t - x, seg[:, 1] + d[:, 1] * t - z); k = int(q.argmin()); return zn[k] if q[k] < 15 else None
    keys = {(i, j) for l in seg for i in range(int(min(l[0], l[2]) // T), int(max(l[0], l[2]) // T) + 1) for j in range(int(min(l[1], l[3]) // T), int(max(l[1], l[3]) // T) + 1)}
    for i, j in sorted(keys):
        f = os.path.join(OUT, 'tiles', f'{i}_{j}.bin')
        if not os.path.exists(f): continue
        _, t = unpack(f)
        if 'p_kind' not in t: continue
        h = t['h'].reshape(67, 67).astype(np.int64); q = h.copy(); q[:, 0] = np.cumsum(h[:, 0]); H = q.cumsum(1) / 100
        def height(x, z): u, v = min(max((x - i * T) / 4 + 1, 0), 65.999), min(max((z - j * T) / 4 + 1, 0), 65.999); c, r = int(u), int(v); fu, fv = u - c, v - r; return (H[r, c] * (1 - fu) + H[r, c + 1] * fu) * (1 - fv) + (H[r + 1, c] * (1 - fu) + H[r + 1, c + 1] * fu) * fv
        b0 = base.get((i, j)); known = b0 is not None and b0[1] == len(t['p_kind'])
        for k, kd in enumerate(t['p_kind']):
            if kd not in (0, 2, 11): continue
            x, z = i * T + t['p_pos'][k * 2] / 50, j * T + t['p_pos'][k * 2 + 1] / 50; zz = zone(x, z); yaw = t['p_yaw'][k] / 65536 * 2 * np.pi; y = height(x, z) + .14; idn = i * 7919 + j * 104729 + k
            if zz is None: continue
            def add(px, pz, py, a, w, h, pic, c1, c2, kind, tilt=0.): out.append(dict(x=px, y=py, z=pz, nx=np.sin(a), nz=np.cos(a), w=w, h=h, pic=pic, c1=c1, c2=c2, kind=kind, crop=(0, 0, 1, 1), slat=0, phase=0, H=0, flags=0, tilt=tilt, zone=zz, wall=None)); cnt[zz, kind + ' on props'] += 1
            if kd == 11:
                for s, half, wide in ((0, .3, 1.24), (np.pi, .3, 1.24), (np.pi / 2, .62, .6), (-np.pi / 2, .62, .6)):
                    if (s == 0 and rnd(idn, 1) < .72) or g.random() < .35: continue      # most fronts carry a painting already
                    q = T0 + int(g.integers(0, NT)); w = min(wide * .78, g.uniform(.5, .95)); hh = w / asp[q]; 
                    if hh > .8: w *= .8 / hh; hh = .8
                    n = (np.sin(yaw + s), np.cos(yaw + s)); add(x + n[0] * (half + .012), z + n[1] * (half + .012), y + g.uniform(.75, 1.05), yaw + s, w, hh, q, *(2 * [INKS[int(g.integers(0, len(INKS)))]]), 'tag', float(g.normal(0, .06)))
                continue
            r = .063 if kd == 0 else .099
            if not known: continue
            if kd == 0 and a['v_arm'][b0[0] + k]: r = .114
            if kd == 2 and a['v_style'][b0[0] + k] != 0: continue
            for _ in range(int(g.poisson({'haight': 2.2, 'clarion': 2, 'mission': 1.1, 'tenderloin': .8, 'freeway': .15}.get(zz, .5)))): q = S0 + int(g.integers(0, NS)); hh = g.uniform(.07, .095) if r < .1 else g.uniform(.09, .13); w = hh * asp[q]; w, hh = (w, hh) if w < r * 1.3 else (r * 1.3, r * 1.3 / asp[q]); s = g.uniform(0, 2 * np.pi); add(x + np.sin(s) * (r + .003), z + np.cos(s) * (r + .003), y + g.uniform(1.05, 1.95), s, w, hh, q, *LABELS[int(g.integers(0, len(LABELS)))], 'sticker', float(g.normal(0, .1)))
def check(out):
    """Once more, without the shortcuts of the search: every point of every piece against the pictures of the walls."""
    bad = collections.Counter(); n = 0; low = 9.; high = 0.
    for o in out:
        W = o['wall']
        if not W: continue
        n += 1; c, d = o['reg']['m'], None; u = np.linspace(o['u'] - .03, o['u'] + o['w'] + .03, 25); y = np.linspace(o['v'] - .03, o['v'] + o['h'] + .03, 15)
        if u[0] < 0 or u[-1] > W['L']: bad['over a corner'] += 1; continue
        if y[-1] * 10 >= W['N'] or y[0] < 0: bad['above the wall'] += 1; continue
        m = c[(y * 10).astype(int)[:, None], np.minimum((u * 10).astype(int), W['W'] - 1)[None]]
        if not m.all(): bad['on a window, a door or another surface'] += 1
        q = o['v'] - W['ground'][min(len(W['ground']) - 1, int((o['u'] + o['w'] / 2) * 10))]; low = min(low, q); high = max(high, q + o['h'])
    print('checked', n, 'pieces on walls, wrong:', dict(bad) or 0, f'lowest {low:.2f} m, highest {high:.2f} m above the pavement')
def write(out, cnt, panels):
    rank = {'mural': 0, 'patch': 1, 'blob': 2, 'tag': 3, 'sticker': 4}; out.sort(key=lambda o: rank[o['kind']]); f = lambda k, t=np.float32, m=1.: np.array([o[k] * m for o in out], t)
    a = dict(pos=np.array([(o['x'], o['y'], o['z']) for o in out], np.float32).ravel(), yaw=np.round(np.arctan2(f('nx', float), f('nz', float)) / np.pi * 32767).astype(np.int16), size=np.array([(o['w'] * 1000, o['h'] * 1000) for o in out]).round().astype(np.uint16).ravel(), pic=np.array([o['pic'] + (128 if o['kind'] == 'mural' else 0) for o in out], np.uint8), c1=np.array([o['c1'] for o in out], np.uint32), c2=np.array([o['c2'] for o in out], np.uint32),
        slat=np.array([o['slat'] | (4 if o['flags'] else 0) | (64 if o['wall'] and o['reg']['k'] in (2, 3) else 0) | {'mural': 1, 'patch': 2, 'blob': 3, 'tag': 4, 'sticker': 5}[o['kind']] << 3 for o in out], np.uint8), phase=np.round(f('phase') * 127).astype(np.uint8), roll=np.round(f('H') * 1000).astype(np.uint16), tilt=np.round(f('tilt') * 1000).astype(np.int16), crop=np.round(np.array([o['crop'] for o in out]) * 255).astype(np.uint8).ravel())
    P = np.array(panels, np.float32); a['fence'] = P[:, :6].ravel(); a['wood'] = P[:, 6].astype(np.uint8); print(len(P), 'panels of fence,', round(float(np.hypot(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]).sum())), 'm'); n = pack(os.path.join(PUB, 'tags.bin'), dict(n=len(out)), a); zs = sorted({z for z, _ in cnt}); ks = sorted({k for _, k in cnt})
    print(f'{len(out)} pieces, {n // 1024} KB;', 'zone'.ljust(14), *[k.rjust(16) for k in ks]); [print(' ' * 24, z.ljust(14), *[str(cnt[z, k]).rjust(16) for k in ks]) for z in zs]; print(' ' * 24, 'all'.ljust(14), *[str(sum(cnt[z, k] for z in zs)).rjust(16) for k in ks])
    json.dump([dict(x=round(o['x'], 1), y=round(o['y'], 1), z=round(o['z'], 1), nx=round(float(o['nx']), 3), nz=round(float(o['nz']), 3), kind=o['kind'], zone=o['zone'], pic=o['pic'], w=round(o['w'], 2), slat=o['slat'], night=o['phase'] > 0) for o in out], open(os.path.join(ROOT, 'shots', 'tags', 'placed.json'), 'w'), default=float)

if __name__ == '__main__':
    todo = sys.argv[1:] or ['zones', 'place']; S = Streets()
    if 'zones' in todo: zones(S)
    if 'walls' in todo or 'place' in todo: bake(S)
    if 'art' in todo: art(S)
    if 'place' in todo or 'again' in todo: place(S)
