"""What each spot of the city sounds like: public/sound/places.bin. Run: .venv/bin/python tools/sound/places.py
A 64 m grid of slow facts (how tall the walls, how green, how far the surf, the bay and the freeway, how many shops), plus the special floors
(planks, brick) on an 8 m grid and lists of single sources (churches, marinas, bars with music). Reads what the pipeline has already made; changes nothing there."""
import os, sys, json, glob, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import numpy as np, shapely
from scipy import ndimage as nd
from common import *
import s1_read
S = 64; W, H = int((I1 - I0) * T / S), int((J1 - J0) * T / S); X0, Z0 = I0 * T, J0 * T        # the grid
f = 4; w, h, s = W * f, H * f, S / f                                                       # worked out at 16 m, kept at 64 m
idx = json.load(open(os.path.join(OUT, 'index.json'))); CLS = idx['classes']; TR = idx['trades']; TREES = idx['trees']; origin = idx['origin'], idx['k']
gm, ga = unpack(os.path.join(OUT, 'graph.bin'))
bulk = np.zeros((h, w)); cover = np.zeros((h, w)); green = np.zeros((h, w)); sea = np.ones((h, w)); sand = np.zeros((h, w)); tall = np.zeros((h, w)); shops = np.zeros((h, w)); venues = []; area = 0
rng = np.random.default_rng(7)
for i, j in idx['tiles']:
    m, a = unpack(os.path.join(OUT, 'tiles', f'{i}_{j}.bin')); c0, r0 = int((i - I0) * T / s), int((j - J0) * T / s); n = int(T / s); q = 64 // n
    cell = a['cell'].reshape(64, 64); mean = lambda b: b.reshape(n, q, n, q).mean((1, 3)); put = (slice(r0, r0 + n), slice(c0, c0 + n))
    p, tri = a['gp'].reshape(-1, 2).astype(float) * T / 65535 / 4, a['gi'].reshape(-1, 3); mid = np.minimum(p[tri].mean(1).astype(int), 63) if len(tri) else np.zeros((0, 2), int); dry = np.zeros((64, 64), bool); dry[mid[:, 1], mid[:, 0]] = True; wet = (cell == 255) & ~dry      # water is what no piece of ground covers
    green[put] = mean(np.isin(cell, [3, 6]).astype(float)); sea[put] = mean((wet | (cell == 10)).astype(float)); sand[put] = mean((cell == 5).astype(float))
    if 't_kind' in a:
        p = a['t_pos'].reshape(-1, 2) / 50; k = np.isin(a['t_kind'], [TREES.index(v) for v in ('eucalyptus', 'cypress', 'pine', 'redwood')]); np.add.at(tall, (np.clip((p[k, 1] / s).astype(int) + r0, 0, h - 1), np.clip((p[k, 0] / s).astype(int) + c0, 0, w - 1)), 1)
    if 'b_h' in a:
        pts = a['b_pts'].reshape(-1, 2) / 50; o = r = 0
        for b in range(len(a['b_h'])):
            first = None
            for _ in range(a['b_rings'][b]):
                n_ = int(a['b_ring'][r]); r += 1
                if first is None: first = pts[o:o + n_]; face = a['b_face'][o:o + n_]
                o += n_
            x, z = first[:, 0], first[:, 1]; A = abs(np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1))) / 2; cx, cz = x.mean(), z.mean(); R, C = min(max(int(cz / s) + r0, 0), h - 1), min(max(int(cx / s) + c0, 0), w - 1); hb = a['b_h'][b] / 50
            cover[R, C] += A / s / s; bulk[R, C] += A / s / s * hb; t = TR[a['b_trade'][b]] if a['b_trade'][b] else ''
            if t: shops[R, C] += {'bar': 2, 'restaurant': 1.6, 'cafe': 1.4, 'grocery': 1.2}.get(t, .7)
            if t in ('bar', 'cafe') and (face == 1).any():      # the sound comes out of the front door
                L = np.hypot(*(np.roll(first, -1, 0) - first).T) * (face == 1); k = int(L.argmax()); d = (first[k] + first[(k + 1) % len(first)]) / 2; venues.append((i * T + d[0], j * T + d[1], t))
G = lambda a, sig: nd.gaussian_filter(a, sig / s, mode='constant')
cover_s = np.minimum(G(cover, 40), 1); wall = G(bulk, 40) / np.maximum(G(cover, 40), .08)       # mean height of the buildings around, in metres
XX, ZZ = np.meshgrid(X0 + (np.arange(w) + .5) * s, Z0 + (np.arange(h) + .5) * s)
hood = np.zeros((h, w), int); hw, hd, hs, hx, hz = gm['hood']; hx, hz = float(hx), float(hz); hc, hr = ((XX - hx) / hs).astype(int), ((ZZ - hz) / hs).astype(int); ok = (hc >= 0) & (hr >= 0) & (hc < hw) & (hr < hd); hood[ok] = ga['hood'].reshape(hd, hw)[hr[ok], hc[ok]]; NM = gm['hoods']; inh = lambda *n: np.isin(hood, [NM.index(q) for q in n if q in NM]).astype(float)
lab, _ = nd.label(sea > .5); big = np.bincount(lab.ravel())[1:].argmax() + 1; water = lab == big; land = ~water
# the open ocean beats on the west coast from Fort Funston up to the Golden Gate; inside the bridge the water only laps. Swell reaches Baker Beach too.
shore = water & nd.binary_dilation(land, iterations=1); gate = -3490    # x of the bridge
surf = shore & (XX < gate) & (ZZ > -4700); lap = shore & ~(surf & (XX < -4300))
dist = lambda m: nd.distance_transform_edt(~m) * s
dsurf, dbay = dist(surf), dist(lap)
way = np.zeros((h, w), bool); o = 0
for k in range(gm['counts'][1]):
    n = int(ga['e_n'][k]); p = ga['e_pts'][o:o + n * 2].reshape(-1, 2) / 10; o += n * 2; c = gm['classes'][ga['e_cls'][k]]
    if c.startswith('motorway') or c == 'trunk' and 'Presidio Parkway' in gm['names'][ga['e_name'][k]]:
        for q in range(n - 1): m = int(np.hypot(*(p[q + 1] - p[q])) / 8) + 1; l = p[q] + (p[q + 1] - p[q]) * np.linspace(0, 1, m + 1)[:, None]; C, R = ((l[:, 0] - X0) / s).astype(int), ((l[:, 1] - Z0) / s).astype(int); g = (C >= 0) & (R >= 0) & (C < w) & (R < h); way[R[g], C[g]] = True
dway = dist(way); life = G(shops, 45) / (1 / (2 * np.pi * (45 / s) ** 2)) ; life = np.clip(life / 14, 0, 1)
down = lambda a: a.reshape(H, f, W, f).mean((1, 3)); u8 = lambda a: np.clip(np.round(down(a)), 0, 255).astype(np.uint8)
ch = {'wall': u8(wall * 2), 'cover': u8(cover_s * 255), 'green': u8(np.clip(G(green, 45), 0, 1) * 255), 'tall': u8(np.clip(G(tall, 45) * 3, 0, 1) * 255), 'surf': u8(dsurf / 8), 'bay': u8(dbay / 5), 'way': u8(dway / 4), 'life': u8(life * 255),
    'chin': u8(np.clip(G(inh('Chinatown'), 60) * 1.3, 0, 1) * 255), 'miss': u8(np.clip(G(inh('Mission', 'Mission Dolores'), 80) * 1.2, 0, 1) * 255), 'sea': u8(G(water.astype(float), 24) * 255)}
# --- floors: 1 planks, 2 brick
N, WY, AR = s1_read.osm(); F = {}; Q = 8
def lay(g, v):
    x0, z0, x1, z1 = g.bounds
    for a in range(int(x0 // Q), int(x1 // Q) + 1):
        for b in range(int(z0 // Q), int(z1 // Q) + 1):
            if g.intersects(shapely.box(a * Q + 2, b * Q + 2, a * Q + 6, b * Q + 6)): F.setdefault((a, b), v)
PLANK = {'Pier 7', 'Pier 39', 'Pier 41', 'Hyde Street Pier', 'Pier 52', 'Pier 47', 'Pier 45', 'Black Point Pier', 'Pier 41 Gate 1', 'Pier 41 Gate 2', 'Pier 41 Gate 3', 'Pier 41 Gate 4'}
for _, g, t in AR:
    if t.get('man_made') == 'pier' and (t.get('surface') == 'wood' or t.get('name') in PLANK): lay(g, 1)
    elif t.get('highway') and t.get('surface') in ('brick', 'bricks', 'sett', 'cobblestone', 'unhewn_cobblestone'): lay(g, 2)
for _, _, p, t in WY:
    if t.get('surface') == 'wood' and t.get('highway') != 'steps': lay(shapely.LineString(p).buffer(2.5), 1)
    elif t.get('highway') and t.get('highway') != 'steps' and t.get('surface') in ('brick', 'bricks', 'sett', 'cobblestone', 'unhewn_cobblestone'): lay(shapely.LineString(p).buffer(3), 2)
# --- single sources
def at(la, lo): return round((lo - LON0) * KX), round(-(la - LAT0) * KZ)
want = {'Grace Cathedral': 0, 'Saints Peter and Paul Church': 1, 'Mission Dolores Basilica': 1, 'Cathedral of Saint Mary of the Assumption': 0, 'Saint Ignatius Roman Catholic Church': 0, "Saint Dominic's Roman Catholic Church": 1, 'Saint Anne of the Sunset Catholic Church': 2, 'Holy Name of Jesus Roman Catholic Church': 2, 'Saint Cecilia Roman Catholic Church': 2, 'Star of the Sea Roman Catholic Church': 2, "St. Paul's Roman Catholic Church": 1, 'Saint Agnes Roman Catholic Church': 2, 'Old Saint Mary\'s Cathedral': 2, 'Old St. Mary\'s Cathedral': 2}
church = [[round(g.centroid.x), round(g.centroid.y), want[t['name']]] for _, g, t in AR if t.get('name') in want and t.get('amenity') == 'place_of_worship']
marina = [[round(g.centroid.x), round(g.centroid.y), round(float(np.sqrt(g.area)))] for _, g, t in AR if t.get('leisure') == 'marina' and g.centroid.x < 5000 and g.centroid.y > -5000 and g.area > 3000]
# a bar or cafe in seven lets its music out, never two within 90 m. 0 slow jazz trio, 1 guitar, 2 fuzz
V = []; rng.shuffle(venues)
for x, z, t in venues:
    if len(V) >= 170 or any(np.hypot(x - v[0], z - v[1]) < 90 for v in V): continue
    n = NM[ga['hood'].reshape(hd, hw)[min(max(int((float(z) - hz) / hs), 0), hd - 1), min(max(int((float(x) - hx) / hs), 0), hw - 1)]]; r = rng.random()
    p = [.15, .65, .2] if n in ('Mission', 'Mission Dolores', 'Bernal Heights', 'Potrero Hill') else [.8, .2, 0] if n in ('Nob Hill', 'Telegraph Hill', 'Chinatown', 'Downtown / Union Square', 'Western Addition', 'Fillmore', 'Hayes Valley', 'Pacific Heights', 'Northern Waterfront') else [.2, .1, .7] if n in ('Haight Ashbury', 'Lower Haight', 'South of Market', 'Tenderloin', 'Dogpatch') else [.45, .35, .2]
    if t == 'cafe': p = [p[0] + p[2] * .6, p[1] + p[2] * .4, 0]
    V.append([round(float(x)), round(float(z)), int(np.searchsorted(np.cumsum(p), r)), int(t == 'bar')])
fk = np.array(list(F), np.int16); meta = {'grid': [W, H, S, X0, Z0], 'scale': {'wall': .5, 'surf': 8, 'bay': 5, 'way': 4}, 'floor': Q, 'church': church, 'marina': marina, 'venue': V, 'sealions': at(37.8110, -122.4109), 'ferry': at(37.79553, -122.39345), 'horn': [at(37.8142, -122.4777), at(37.8199, -122.4786)]}
size = pack(os.path.join(ROOT, 'public', 'sound', 'places.bin'), meta, {**ch, 'f_at': fk, 'f_is': np.array(list(F.values()), np.uint8)})
print(size // 1024, 'KB', W, H, 'floors', collections.Counter(F.values()), 'churches', len(church), 'marinas', len(marina), 'venues', len(V), collections.Counter(v[2] for v in V), meta['sealions'], meta['ferry'], meta['horn'])
if '--look' in sys.argv:
    from PIL import Image
    Image.fromarray(np.concatenate([np.concatenate([ch[k] for k in r], 1) for r in (('wall', 'cover', 'green', 'tall'), ('surf', 'bay', 'way', 'life'), ('chin', 'miss', 'sea', 'sea'))])).resize((W * 8, H * 6)).save(os.path.join(ROOT, 'shots', 'sound', 'places.png'))
