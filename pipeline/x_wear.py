"""Wear of the streets: where car windows were broken, how stained the pavement is, how much litter lies about.
Reads public/world (tiles, graph); writes public/wear/wear.bin. Same input, same output; run again after s6:  .venv/bin/python pipeline/x_wear.py
wear.bin: grids `stain` and `litter` (one byte per 16 m, 255 = the worst block) and the glass, sorted by tile (g_run: i, j, first, how many).
A single spot, can or stain is not in here: src/features/wear/work.worker.ts makes them up from these grids, the same every time."""
import hashlib
import numpy as np
from scipy import ndimage
from common import *
WO = os.path.join(ROOT, 'public', 'wear'); STEP = 16.; W, D = int((I1 - I0) * T / STEP), int((J1 - J0) * T / STEP); X0, Z0 = I0 * T, J0 * T
hsh = lambda *a: np.frombuffer(hashlib.blake2b(','.join(str(int(round(v))) for v in a).encode(), digest_size=32).digest(), np.uint32) / 2**32      # eight numbers in 0..1 for a place
def box(w, e, s, n): (x0, x1), (z1, z0) = project(np.array([w, e]), np.array([s, n])); return x0, x1, z0, z1
# --- how much, by neighbourhood: stains, litter
HOOD = {'Tenderloin': (.62, .55), 'Civic Center': (.45, .34), 'Downtown / Union Square': (.34, .16), 'Chinatown': (.42, .26), 'North Beach': (.26, .13), 'Financial District': (.22, .08), 'South of Market': (.32, .2), 'Mission': (.24, .16), 'Lower Nob Hill': (.34, .22), 'Polk Gulch': (.3, .18), 'Nob Hill': (.14, .06), 'Hayes Valley': (.16, .08), 'Fishermans Wharf': (.24, .14),
    'Haight Ashbury': (.18, .1), 'Lower Haight': (.18, .1), 'Castro': (.18, .08), 'Western Addition': (.14, .1), 'Japantown': (.16, .07), 'Showplace Square': (.12, .1), 'South Beach': (.14, .06), 'Rincon Hill': (.12, .05), 'Mission Bay': (.05, .03), 'Mission Dolores': (.13, .08), 'Mint Hill': (.16, .1), 'Cathedral Hill': (.16, .1), 'Produce Market': (.08, .08)}
QUIET, GREEN = (.03, .03), ('Golden Gate Park', 'Presidio National Park', 'McLaren Park', 'Lincoln Park / Ft. Miley', 'Aquatic Park / Ft. Mason', 'Candlestick Point SRA')
# --- and by street: names, the stretch of them (west, east, south, north), stains, litter, metres from the middle of the street
TL = (-122.4192, -122.4075, 37.7795, 37.7864)
STREETS = [(('Hyde Street', 'Turk Street', 'Golden Gate Avenue', 'Eddy Street', 'Ellis Street', 'Jones Street', 'Leavenworth Street'), TL, 1., 1., 14), (('Taylor Street', 'Mason Street', "O'Farrell Street", 'Larkin Street'), TL, .8, .66, 14),
    (('6th Street',), (-122.4110, -122.4020, 37.7745, 37.7830), 1., 1., 15), (('Stevenson Street', 'Jessie Street', 'Minna Street', 'Natoma Street'), (-122.4108, -122.4050, 37.7785, 37.7822), .95, .95, 10), (('Willow Street', 'Olive Street'), (-122.4230, -122.4150, 37.7815, 37.7850), .9, .9, 10), (('Larkin Street', 'McAllister Street', 'Fulton Street', 'Hyde Street'), (-122.4195, -122.4110, 37.7775, 37.7815), .85, .75, 15),
    (('Market Street',), (-122.4205, -122.4075, 37.7745, 37.7842), .8, .5, 18), (('Market Street',), (-122.4300, -122.3930, 37.7680, 37.7950), .5, .24, 18), (('Mission Street',), (-122.4215, -122.4140, 37.7475, 37.7705), .62, .5, 16), (('Mission Street',), (-122.4230, -122.3930, 37.7705, 37.7930), .42, .3, 15), (('24th Street',), (-122.4225, -122.4060, 37.7515, 37.7535), .4, .28, 14),
    (('Division Street', '13th Street'), (-122.4190, -122.4030, 37.7680, 37.7710), .5, .66, 13), (('Folsom Street',), (-122.4160, -122.4100, 37.7660, 37.7730), .34, .34, 13), (('Haight Street',), (-122.4540, -122.4290, 37.7690, 37.7730), .4, .22, 13), (('Grant Avenue', 'Stockton Street'), (-122.4095, -122.4045, 37.7905, 37.7985), .55, .34, 12), (('Broadway', 'Columbus Avenue'), (-122.4120, -122.4030, 37.7970, 37.8010), .4, .2, 14)]
SPOTS = [(-122.4197, 37.7650, 85, .85, .8), (-122.4184, 37.7522, 60, .7, .5), (-122.4141, 37.7797, 95, .8, .5), (-122.4075, 37.7844, 60, .7, .3)]      # 16th and Mission, 24th and Mission, UN Plaza, Powell and Market
# --- glass: tourist places with cars at the kerb: name, west-east-south-north middle, metres around, how many
GLASS = [('Alamo Square', -122.4346, 37.7764, 270, 28), ('Lombard and Hyde', -122.4190, 37.8021, 260, 24), ("Fisherman's Wharf", -122.4160, 37.8068, 420, 34), ('North Beach', -122.4095, 37.8003, 300, 24), ('Coit Tower', -122.4060, 37.8023, 230, 18), ('Palace of Fine Arts', -122.4478, 37.8027, 330, 28), ('Twin Peaks', -122.4477, 37.7530, 420, 10), ('Lands End and Sutro', -122.5095, 37.7793, 480, 22),
    ('Museums in the park', -122.4680, 37.7712, 620, 22), ('Japantown', -122.4300, 37.7852, 270, 20), ('Mission Dolores', -122.4265, 37.7630, 380, 26), ('SoMa', -122.4040, 37.7790, 850, 44), ('Haight', -122.4465, 37.7700, 380, 10), ('Chinatown', -122.4066, 37.7946, 260, 8), ('Golden Gate Bridge', -122.4752, 37.8065, 500, 6), ('Ocean Beach', -122.5085, 37.7640, 700, 8), ('Civic Center', -122.4195, 37.7785, 330, 10), ('Mission', -122.4190, 37.7600, 600, 12), ('Bernal Hill', -122.4150, 37.7440, 350, 4)]
def tiles():
    for i, j in sorted(map(tuple, json.load(open(os.path.join(OUT, 'index.json')))['tiles'])): yield i, j, unpack(os.path.join(OUT, 'tiles', f'{i}_{j}.bin'))
def edges():
    m, a = unpack(os.path.join(OUT, 'graph.bin')); P = a['e_pts'].reshape(-1, 2) / 10; o = 0
    for k, n in enumerate(a['e_n'].astype(int)): yield m['names'][a['e_name'][k]], P[o:o + n]; o += n
def grids(shops):
    m, a = unpack(os.path.join(OUT, 'graph.bin')); hw, hd, hs, hx, hz = m['hood']; H = a['hood'].reshape(hd, hw); cx, cz = X0 + (np.arange(W) + .5) * STEP, Z0 + (np.arange(D) + .5) * STEP
    h = H[np.clip(((cz - hz) / hs).astype(int), 0, hd - 1)][:, np.clip(((cx - hx) / hs).astype(int), 0, hw - 1)]; tab = np.array([(0, 0)] + [HOOD.get(n, (0, .012) if n in GREEN else QUIET) for n in m['hoods'][1:]]); G = tab[h].transpose(2, 0, 1); G = np.stack([ndimage.gaussian_filter(g, 1.6) for g in G])      # neighbourhoods run into each other
    busy = np.zeros((D, W)); np.add.at(busy, (((shops[:, 1] - Z0) / STEP).astype(int), ((shops[:, 0] - X0) / STEP).astype(int)), 1); busy = np.minimum(1, ndimage.gaussian_filter(busy, 1.3) * 3.2); G[0] = np.maximum(G[0], G[0] * .7 + busy * .17); G[1] = np.maximum(G[1], G[1] * .8 + busy * .07)
    E = list(edges()); X, Z = np.meshgrid(cx, cz)
    for names, b, st, li, far in STREETS:
        x0, x1, z0, z1 = box(*b); m = np.ones((D, W), bool); n = 0
        for name, p in E:
            if name not in names: continue
            for (ax, az), (bx, bz) in zip(p[:-1], p[1:]):
                for t in np.arange(0, 1, 4 / max(np.hypot(bx - ax, bz - az), 4)):
                    x, z = ax + (bx - ax) * t, az + (bz - az) * t
                    if x0 <= x <= x1 and z0 <= z <= z1: m[int((z - Z0) / STEP), int((x - X0) / STEP)] = False; n += 1
        assert n, names; d = ndimage.distance_transform_edt(m) * STEP; k = np.clip(1 - (d - far) / 14, 0, 1); G[0] = np.maximum(G[0], k * st); G[1] = np.maximum(G[1], k * li)
    for lon, lat, r, st, li in SPOTS: x, z = project(lon, lat); k = np.clip(1.4 - np.hypot(X - x, Z - z) / r, 0, 1); G[0] = np.maximum(G[0], k * st); G[1] = np.maximum(G[1], k * li)
    return (np.round(np.clip(G, 0, 1) * 63) * 4).astype(np.uint8)
BESIDE, GAP, STREET = 0, 1, 2; NONE = 65535
def glass():
    """Places beside parked cars: on the kerb's side of one, in the gap next to one (it has driven off), or on the side of the street."""
    C = []; at = {(i, j): t for i, j, (_, t) in tiles() if 'c_seed' in t}
    for name, lon, lat, r, want in GLASS:
        x0, z0 = project(lon, lat); found = []
        for (i, j), a in at.items():
            if max(i * T - x0, x0 - (i + 1) * T) > r or max(j * T - z0, z0 - (j + 1) * T) > r: continue
            c = a['c_pos'].reshape(-1, 2) / 50 + (i * T, j * T); yaw = a['c_yaw'] / 65536 * 2 * np.pi; kp = a['kp'].reshape(-1, 2) / 50 + (i * T, j * T); o = 0; S = []
            for n in a['ks'].astype(int): S.append(np.concatenate([kp[o:o + n - 1], kp[o + 1:o + n]], 1)); o += n
            if not S: continue
            S = np.concatenate(S); d = S[:, 2:] - S[:, :2]; l = np.hypot(*d.T); S, d, l = S[l > .3], d[l > .3], l[l > .3]; d = d / l[:, None]
            for k, (p, y) in enumerate(zip(c, yaw)):
                q = p - S[:, :2]; u = np.clip((q * d).sum(1), 0, l); foot = S[:, :2] + d * u[:, None]; e = np.hypot(*(p - foot).T); b = int(e.argmin())
                if not .6 < e[b] < 1.7 or np.hypot(*(p - (x0, z0))) > r: continue
                t = d[b]; f = np.array([np.sin(y), np.cos(y)])                                            # the road lies on the side of (-dz, dx)
                if abs(f @ t) < .94: continue
                h = hsh(p[0] * 50, p[1] * 50); s = (c - p) @ t; near = np.abs((c - p) @ (-t[1], t[0])) < 1.2; ahead = min([v for v, m in zip(s, near) if m and v > .5], default=40); behind = min([-v for v, m in zip(s, near) if m and v < -.5], default=40); n = np.array([-t[1], t[0]])
                room = [w for w, g in ((1, ahead), (-1, behind)) if 8.4 < g < 26 and u[b] + w * 4 > 1 and u[b] + w * 4 < l[b] - 1]; kind = GAP if room and h[1] < .8 else BESIDE if h[2] < .55 else STREET
                if kind == GAP: w = room[int(h[3] * len(room))]; g = foot[b] + t * w * (3.5 + h[4] * 1.1) + n * (.12 + h[5] * .5)
                elif kind == BESIDE: g = p + f * ((.35 if h[3] < .6 else -.55) + h[4] * .2); g = g - n * ((g - foot[b]) @ n) + n * (h[5] * .4 - .22)
                else: g = p + f * ((.35 if h[3] < .6 else -.55) + h[4] * .2) + n * (1.12 + h[5] * .25)
                if not (i * T + 2 < g[0] < i * T + T - 2 and j * T + 2 < g[1] < j * T + T - 2): continue
                found.append((h[0] * (.35 + np.hypot(*(p - (x0, z0))) / r), g[0], g[1], np.arctan2(t[0], t[1]), kind, NONE if kind == GAP else k, h[6], h[7]))
        found.sort(); mine = []
        for f in found:
            if len(mine) >= want: break
            if all(np.hypot(f[1] - q[1], f[2] - q[2]) > 19 for q in mine) and all(np.hypot(f[1] - q[1], f[2] - q[2]) > 19 for q in C): mine.append(f)
        print(f'{name:22s} {len(mine):3d} of {want:3d}  (from {len(found)} cars)'); C += mine
    C.sort(key=lambda f: (int(f[1] // T), int(f[2] // T), f[1], f[2])); return C
def main():
    shops = np.array([(i * T + a['b_pts'][o * 2] / 50, j * T + a['b_pts'][o * 2 + 1] / 50) for i, j, (_, a) in tiles() if 'b_trade' in a for o, t in zip(starts(a), a['b_trade']) if t > 0])
    st, li = grids(shops); C = glass(); run = []
    for n, f in enumerate(C):
        k = (int(f[1] // T), int(f[2] // T))
        if run and run[-4:-2] == [*k]: run[-1] += 1
        else: run += [*k, n, 1]
    q = np.array([(f[1], f[2]) for f in C]); n = pack(os.path.join(WO, 'wear.bin'), dict(grid=[W, D, STEP, X0, Z0], places=len(C)), dict(stain=st.ravel(), litter=li.ravel(), g_run=np.array(run, np.int32), g_pos=np.round(q * 100).astype(np.int32).ravel(), g_yaw=np.array([f[3] % (2 * np.pi) / (2 * np.pi) * 65536 for f in C]).astype(np.int64).astype(np.uint16), g_kind=np.array([f[4] for f in C], np.uint8), g_car=np.array([f[5] for f in C], np.uint16), g_size=np.array([f[6] * 255 for f in C]).astype(np.uint8), g_seed=np.array([f[7] * 255 for f in C]).astype(np.uint8)))
    kinds = np.bincount([f[4] for f in C], minlength=3); print(len(C), 'places with glass: beside a car, in a gap, on the street', kinds, '| wear.bin', n, 'bytes | km2 stained over .5:', round((st > 127).sum() * STEP**2 / 1e6, 2), ' litter over .5:', round((li > 127).sum() * STEP**2 / 1e6, 2))
def papers():
    """The skins of the litter, drawn here: 4 x 2 pictures of 256 dots (white paper, brown paper, cardboard, cup | crushed cup, can, leaf, printed sheet). No words, no signs of a maker."""
    from PIL import Image, ImageDraw, ImageFilter
    R = np.random.default_rng(7); S = 256; out = np.zeros((2 * S, 4 * S, 3), np.float32); V, U = np.mgrid[0:S, 0:S] / S
    def lumps(f, g=None, n=4):
        a = np.zeros((S, S)); g = g or f
        for o in range(n): k = Image.fromarray(R.random((g * 2**o + 1, f * 2**o + 1)).astype(np.float32)).resize((S, S), Image.BICUBIC); a += np.asarray(k) * .55**o
        return (a - a.min()) / (a.max() - a.min())
    def creases(n, w=1.2):
        """Folds: each has a light and a dark side."""
        a = np.zeros((S, S))
        for _ in range(n): t = R.random() * np.pi; d = (U - R.random()) * np.cos(t) + (V - R.random()) * np.sin(t); a += np.exp(-(d * S / w / 2)**2) * np.sign(d) * R.uniform(.3, 1) + np.exp(-np.abs(d) * 14) * np.sign(d) * .25
        return a
    def put(c, r, rgb): out[r * S:r * S + S, c * S:c * S + S] = np.clip(rgb, 0, 1)
    def tone(v, *c): return v[..., None] * np.array(c)
    grain = lambda k: (R.random((S, S)) - .5) * k
    dirt = lambda k: 1 - k * np.clip(lumps(4) * 1.7 - .75, 0, 1)
    put(0, 0, tone((.86 + creases(16) * .055 + grain(.03)) * dirt(.3), 1, .985, .95))
    put(1, 0, tone((.86 + creases(13) * .07 + grain(.05) + (lumps(40, 3) - .5) * .07) * dirt(.22), .80, .665, .50))
    # cardboard: faint flutes, a strip of clear tape, corners gone soft
    card = (.88 + np.sin(U * S * .9) * .018 + grain(.05) + (lumps(3, 60) - .5) * .06) * dirt(.34); tape = (np.abs(V - .5) < .045); card = card * np.where(tape, .9, 1) + np.where(np.abs(np.abs(V - .5) - .045) < .004, -.05, 0); put(2, 0, tone(card, .76, .625, .47))
    # cups: u goes round, v from the foot to the rim; brown sleeve on one, a plain band on the other. The last rows are the lid / the foot
    def cup(body, band, lo, hi, rim):
        k = (.92 + grain(.02) + (lumps(5) - .5) * .05) * dirt(.22); c = tone(k, *body); b = (V > lo) & (V < hi); c[b] = tone(k + np.sin(U * S * .55) * .03, *band)[b]; e = np.abs(V - lo) < .008; c[e] *= .75; e = np.abs(V - hi) < .008; c[e] *= .75; c[V > .93] = np.array(rim); return c
    put(3, 0, cup((.93, .92, .89), (.55, .39, .25), .26, .74, (.86, .85, .82))); put(0, 1, cup((.9, .89, .86), (.33, .43, .44), .58, .82, (.8, .78, .74)))
    can = (.66 + (lumps(30, 2) - .5) * .12 + grain(.03)) * dirt(.3); c = tone(can, 1, 1, 1.02); b = (V > .1) & (V < .9); c[b] = tone(can * 1.25, .42, .5, .52)[b]; b = np.abs(V - .5 - .1 * np.sin(U * 2 * np.pi)) < .1; c[b] = tone(can * 1.35, .8, .79, .74)[b]; c[V > .95] = (.62, .62, .63); put(1, 1, c)
    im = Image.new('RGB', (S * 4, S * 4), (140, 112, 74)); d = ImageDraw.Draw(im); M = S * 2
    for side in (-1, 1):
        for k in range(9): x = 60 + k * 100; d.line([(x, M), (x + 150, M + side * 330)], fill=(172, 146, 104), width=7)
    d.line([(0, M), (S * 4, M)], fill=(182, 156, 112), width=14); leaf = np.asarray(im.filter(ImageFilter.GaussianBlur(3)).resize((S, S), Image.LANCZOS)) / 255.; put(2, 1, leaf * (.72 + lumps(6)[..., None] * .5 + grain(.08)[..., None]))
    # a printed sheet: grey columns too small to read, one empty picture
    im = Image.new('L', (S * 4, S * 4), 226); d = ImageDraw.Draw(im); d.rectangle([90, 90, 640, 150], fill=96); d.rectangle([90, 200, 500, 520], fill=150)
    for col, top in ((90, 560), (380, 560), (540, 200), (700, 90)):
        y = top
        while y < 940: d.line([(col, y), (col + (250 if col > 640 else 130 if col == 540 else 260) * (R.uniform(.4, 1) if R.random() < .2 else 1), y)], fill=158, width=9); y += 21
    page = np.asarray(im.filter(ImageFilter.GaussianBlur(2)).resize((S, S), Image.LANCZOS)) / 255.; put(3, 1, tone((page * .95 + creases(7) * .05 + grain(.03)) * dirt(.25), 1, .985, .93))
    f = os.path.join(WO, 'papers.webp'); Image.fromarray((out * 255).astype(np.uint8)).save(f, quality=80, method=6); print('papers.webp', os.path.getsize(f), 'bytes')
def starts(a): return np.concatenate([[0], np.cumsum([int(v) for v in np.add.reduceat(a['b_ring'].astype(int), np.concatenate([[0], np.cumsum(a['b_rings'].astype(int))[:-1]]))])[:-1]]).astype(int)
if __name__ == '__main__': main(); papers()
