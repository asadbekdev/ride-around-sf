"""Wear of the streets: where car windows were broken, how stained the pavement is, how much litter lies about.
Reads public/world (tiles, graph); writes public/wear/wear.bin. Same input, same output; run again after s6:  .venv/bin/python pipeline/x_wear.py
wear.bin: grids `stain`, `litter`, `road` (how old the asphalt is) and `kerb` (how readily things are left at the kerb), one byte per 16 m, 255 = the worst block, and the glass, sorted by tile (g_run: i, j, first, how many).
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
QUIET, KEPT, GREEN = (.05, .06), ('Pacific Heights', 'Presidio Heights', 'Seacliff', 'St. Francis Wood', 'Balboa Terrace', 'Forest Hill', 'Presidio Terrace', 'Monterey Heights', 'Cow Hollow', 'Marina'), ('Golden Gate Park', 'Presidio National Park', 'McLaren Park', 'Lincoln Park / Ft. Miley', 'Aquatic Park / Ft. Mason', 'Candlestick Point SRA')
# --- and by street: names, the stretch of them (west, east, south, north), stains, litter, metres from the middle of the street
TL = (-122.4192, -122.4075, 37.7795, 37.7864)
STREETS = [(('Hyde Street', 'Turk Street', 'Golden Gate Avenue', 'Eddy Street', 'Ellis Street', 'Jones Street', 'Leavenworth Street'), TL, 1., 1., 14), (('Taylor Street', 'Mason Street', "O'Farrell Street", 'Larkin Street'), TL, .8, .66, 14),
    (('6th Street',), (-122.4110, -122.4020, 37.7745, 37.7830), 1., 1., 15), (('Stevenson Street', 'Jessie Street', 'Minna Street', 'Natoma Street'), (-122.4108, -122.4050, 37.7785, 37.7822), .95, .95, 10), (('Willow Street', 'Olive Street'), (-122.4230, -122.4150, 37.7815, 37.7850), .9, .9, 10), (('Larkin Street', 'McAllister Street', 'Fulton Street', 'Hyde Street'), (-122.4195, -122.4110, 37.7775, 37.7815), .85, .75, 15),
    (('Market Street',), (-122.4205, -122.4075, 37.7745, 37.7842), .8, .5, 18), (('Market Street',), (-122.4300, -122.3930, 37.7680, 37.7950), .5, .24, 18), (('Mission Street',), (-122.4215, -122.4140, 37.7475, 37.7705), .62, .5, 16), (('Mission Street',), (-122.4230, -122.3930, 37.7705, 37.7930), .42, .3, 15), (('24th Street',), (-122.4225, -122.4060, 37.7515, 37.7535), .4, .28, 14),
    (('Division Street', '13th Street'), (-122.4190, -122.4030, 37.7680, 37.7710), .5, .66, 13), (('Folsom Street',), (-122.4160, -122.4100, 37.7660, 37.7730), .34, .34, 13), (('Haight Street',), (-122.4540, -122.4290, 37.7690, 37.7730), .4, .22, 13), (('Grant Avenue', 'Stockton Street'), (-122.4095, -122.4045, 37.7905, 37.7985), .55, .34, 12), (('Broadway', 'Columbus Avenue'), (-122.4120, -122.4030, 37.7970, 37.8010), .4, .2, 14)]
# --- the road, and what people leave at the kerb: neighbourhood -> age of the asphalt, things at the kerb. Not named: (.45, .16)
ROAD = {'Mission': (.8, .8), 'South of Market': (.85, .75), 'Tenderloin': (.8, 0), 'Civic Center': (.7, .1), 'Downtown / Union Square': (.6, .15), 'Chinatown': (.75, .7), 'North Beach': (.6, .4), 'Financial District': (.55, .1), 'Lower Nob Hill': (.7, .35), 'Polk Gulch': (.65, .45), 'Nob Hill': (.5, .2), 'Hayes Valley': (.55, .35), 'Haight Ashbury': (.65, .7), 'Lower Haight': (.65, .7), 'Castro': (.5, .3), 'Western Addition': (.6, .4), 'Showplace Square': (.8, .5), 'Potrero Hill': (.55, .3), 'Dogpatch': (.8, .4), 'Central Waterfront': (.9, .4), 'Bayview': (.8, .5), 'Hunters Point': (.7, .3), 'Produce Market': (.95, .5), 'Apparel City': (.95, .5), 'Silver Terrace': (.65, .4), 'Portola': (.6, .4), 'Excelsior': (.6, .45), 'Outer Mission': (.6, .4), 'Visitacion Valley': (.65, .35), 'Bernal Heights': (.6, .45), 'Oceanview': (.6, .35), 'Inner Richmond': (.5, .4), 'Outer Richmond': (.5, .35), 'Outer Sunset': (.5, .35), 'Inner Sunset': (.5, .4), 'Parkside': (.45, .25), 'Mission Bay': (.2, .05), 'Rincon Hill': (.4, .08), 'South Beach': (.4, .12), 'Fishermans Wharf': (.6, .15),
    'Pacific Heights': (.25, .03), 'Presidio Heights': (.22, .02), 'Seacliff': (.18, 0), 'St. Francis Wood': (.18, 0), 'Balboa Terrace': (.22, .02), 'Forest Hill': (.25, .02), 'Marina': (.35, .1), 'Cow Hollow': (.3, .08), 'Presidio Terrace': (.15, 0), 'Monterey Heights': (.22, 0), 'Lake Street': (.3, .1), 'Presidio National Park': (.35, 0), 'Golden Gate Park': (.45, 0), 'Lincoln Park / Ft. Miley': (.45, 0), 'McLaren Park': (.6, 0), 'Yerba Buena Island': (.4, 0), 'Treasure Island': (.6, .1)}
HOMES = [(*TL, 40), (-122.4112, -122.4015, 37.7740, 37.7832, 0)]      # people live on the pavement here (features/camps): nothing of ours is left at the kerb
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
    h = H[np.clip(((cz - hz) / hs).astype(int), 0, hd - 1)][:, np.clip(((cx - hx) / hs).astype(int), 0, hw - 1)]; tab = np.array([(0, 0)] + [HOOD.get(n, (0, .008) if n in GREEN else (.02, .014) if n in KEPT else QUIET) for n in m['hoods'][1:]]); G = tab[h].transpose(2, 0, 1); G = np.stack([ndimage.gaussian_filter(g, 1.6) for g in G])      # neighbourhoods run into each other
    busy = np.zeros((D, W)); np.add.at(busy, (((shops[:, 1] - Z0) / STEP).astype(int), ((shops[:, 0] - X0) / STEP).astype(int)), 1); busy = np.minimum(1, ndimage.gaussian_filter(busy, 1.3) * 3.2); G[0] = np.maximum(G[0], G[0] * .7 + busy * .17); G[1] = np.maximum(G[1], G[1] * .8 + busy * .07)
    K = np.array([(.45, .16)] + [ROAD.get(n, (.45, .16)) for n in m['hoods'][1:]])[h].transpose(2, 0, 1); E = list(edges()); X, Z = np.meshgrid(cx, cz)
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
    K = np.stack([ndimage.gaussian_filter(g, 1.2) for g in K]); K[1] = np.minimum(1, K[1] * (1 + busy * .5))
    for w, e, s, n, more in HOMES: x0, x1, z0, z1 = box(w, e, s, n); K[1][(X > x0 - more) & (X < x1 + more) & (Z > z0 - more) & (Z < z1 + more)] = 0
    G = np.clip(G, 0, 1) ** .5      # the middle is lifted: where it is worst nothing changes
    return (np.round(np.clip(np.concatenate([G, K]), 0, 1) * 63) * 4).astype(np.uint8)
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
    st, li, ro, ke = grids(shops); C = glass(); run = []
    for n, f in enumerate(C):
        k = (int(f[1] // T), int(f[2] // T))
        if run and run[-4:-2] == [*k]: run[-1] += 1
        else: run += [*k, n, 1]
    q = np.array([(f[1], f[2]) for f in C]); n = pack(os.path.join(WO, 'wear.bin'), dict(grid=[W, D, STEP, X0, Z0], places=len(C)), dict(stain=st.ravel(), litter=li.ravel(), road=ro.ravel(), kerb=ke.ravel(), g_run=np.array(run, np.int32), g_pos=np.round(q * 100).astype(np.int32).ravel(), g_yaw=np.array([f[3] % (2 * np.pi) / (2 * np.pi) * 65536 for f in C]).astype(np.int64).astype(np.uint16), g_kind=np.array([f[4] for f in C], np.uint8), g_car=np.array([f[5] for f in C], np.uint16), g_size=np.array([f[6] * 255 for f in C]).astype(np.uint8), g_seed=np.array([f[7] * 255 for f in C]).astype(np.uint8)))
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
def things():
    """The skins of what stands at the kerb and of the posters: 4 x 4 pictures of 256 dots. Row 0: plastic (pale, takes a colour), cloth, wood, cardboard. Row 1: cardboard with a word, backs of books, bin bag, milk crate. Rows 2 and 3: eight posters, only shapes and grey lines."""
    from PIL import Image, ImageDraw, ImageFilter
    R = np.random.default_rng(11); S = 256; out = np.zeros((4 * S, 4 * S, 3), np.float32); V, U = np.mgrid[0:S, 0:S] / S
    def lumps(f, g=None, n=4):
        a = np.zeros((S, S)); g = g or f
        for o in range(n): k = Image.fromarray(R.random((g * 2**o + 1, f * 2**o + 1)).astype(np.float32)).resize((S, S), Image.BICUBIC); a += np.asarray(k) * .55**o
        return (a - a.min()) / (a.max() - a.min())
    def put(c, r, rgb): out[r * S:r * S + S, c * S:c * S + S] = np.clip(rgb, 0, 1)
    tone = lambda v, *c: v[..., None] * np.array(c); grain = lambda k: (R.random((S, S)) - .5) * k; dirt = lambda k: 1 - k * np.clip(lumps(4) * 1.7 - .7, 0, 1)
    def scratches(n):
        im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
        for _ in range(n): x, y, a, l = R.random() * S, R.random() * S, R.normal(0, .5), R.random() * 60 + 8; d.line([x, y, x + np.cos(a) * l, y + np.sin(a) * l], fill=int(R.uniform(60, 200)), width=1)
        return np.asarray(im) / 255.
    put(0, 0, tone((.86 + grain(.03)) * dirt(.35) * (1 - .3 * np.clip(V - .6, 0, 1) * lumps(9) * 2) + scratches(60) * .18, 1, .99, .97))
    weave = (np.sin(U * S * 1.6) * np.sin(V * S * 1.6)) * .04; put(1, 0, tone((.84 + weave + grain(.05)) * dirt(.4), 1, .97, .92))
    put(2, 0, tone((.72 + (lumps(3, 60) - .5) * .4 + grain(.04)) * dirt(.3), .8, .6, .42))
    card = (.86 + np.sin(U * S * .9) * .02 + grain(.05) + (lumps(3, 60) - .5) * .06) * dirt(.34); tape = np.abs(V - .5) < .04; put(3, 0, tone(card * np.where(tape, .88, 1), .74, .60, .44))
    im = Image.new('L', (S * 4, S * 4), 0); d = ImageDraw.Draw(im)        # FREE, by hand with a thick pen
    for x, L in ((90, [[(0, 0), (6, 400)], [(0, 6), (165, -12)], [(4, 190), (130, 176)]]), (310, [[(0, 0), (8, 400)], [(0, 4), (120, 14), (152, 80), (110, 168), (8, 196)], [(60, 190), (170, 404)]]), (545, [[(6, 0), (0, 404)], [(4, 4), (160, -8)], [(2, 200), (128, 190)], [(0, 402), (168, 390)]]), (775, [[(0, 4), (4, 398)], [(0, 6), (158, 2)], [(4, 196), (134, 204)], [(4, 396), (170, 402)]])):
        for l in L:
            q = [(x + a, 300 + b) for a, b in l]
            for (x0, y0), (x1, y1) in zip(q[:-1], q[1:]):
                for t in np.linspace(0, 1, 60): r = 21 + 3 * np.sin(t * 5); cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=235)
    ink = np.asarray(im.filter(ImageFilter.GaussianBlur(3)).resize((S, S), Image.LANCZOS)) / 255.; put(0, 1, tone(card, .74, .60, .44) * (1 - ink[..., None] * .92))
    b = np.zeros((S, S, 3)); y = 0
    while y < S:
        h = int(R.integers(12, 30)); c = np.array([(.5, .16, .12), (.16, .25, .4), (.75, .7, .6), (.2, .33, .22), (.68, .5, .2), (.12, .12, .13), (.55, .5, .52)][R.integers(7)]) * R.uniform(.8, 1.15); b[y:y + h] = c; b[y:y + 2] *= .3; a = int(R.integers(20, 90)); b[y + h // 3:y + h // 3 + max(2, h // 5), a:a + int(R.integers(60, 130))] = (.8, .77, .68); y += h
    put(1, 1, b * (.9 + grain(.06))[..., None]); f = lumps(5, 3, 2); gx = np.gradient(f)[1] * S / 7; put(2, 1, tone(np.clip(.17 + np.clip(gx, -.4, 1) * .22 + np.clip(gx - .5, 0, 1) * .5, .06, .6), 1, 1.02, 1.06))
    g = np.where((np.abs((U * 6) % 1 - .5) < .32) & (np.abs((V * 5) % 1 - .5) < .3) & (V > .16) & (V < .92), .16, .82); put(3, 1, tone(g * (.95 + grain(.05)) * dirt(.25), 1, 1, 1))
    PAL = [((.93, .82, .36), (.12, .12, .13), (.8, .25, .18)), ((.9, .88, .82), (.13, .13, .14), (.13, .13, .14)), ((.86, .4, .32), (.95, .92, .84), (.12, .15, .3)), ((.35, .62, .58), (.95, .93, .86), (.9, .7, .25)), ((.92, .9, .86), (.65, .16, .15), (.14, .14, .15)), ((.2, .24, .4), (.93, .78, .5), (.85, .4, .35)), ((.95, .72, .78), (.13, .13, .14), (.25, .4, .35)), ((.62, .76, .4), (.12, .16, .13), (.95, .93, .85))]
    for k, (paper, a, c) in enumerate(PAL):
        im = Image.new('RGB', (S * 2, S * 2), tuple(int(v * 255) for v in paper)); d = ImageDraw.Draw(im); q = lambda v: tuple(int(x * 255) for x in v); M = S * 2
        if k % 4 == 0: [d.pieslice([90, 60, 420, 390], n * 45, n * 45 + 22, fill=q(a)) for n in range(8)]; d.ellipse([190, 160, 320, 290], fill=q(c))
        elif k % 4 == 1: [d.rectangle([40, 40 + n * 62, 470 - (n * 97) % 190, 78 + n * 62], fill=q(a if n % 3 else c)) for n in range(5)]
        elif k % 4 == 2: d.polygon([(60, 400), (250, 60), (450, 400)], fill=q(a)); d.ellipse([200, 190, 310, 300], fill=q(c))
        else: [d.ellipse([70 + n * 26, 40 + n * 26, 440 - n * 26, 410 - n * 26], fill=q((a, c, paper)[n % 3])) for n in range(7)]
        for n in range(3): d.rectangle([50, 420 + n * 26, 300 + (k * 71 + n * 53) % 150, 431 + n * 26], fill=q(a))
        page = np.asarray(im.filter(ImageFilter.GaussianBlur(1)).resize((S, S), Image.LANCZOS)) / 255.; wet = lumps(5, 9); fold = (lumps(9, 4) - .5) * .16; e = np.minimum(np.minimum(U, 1 - U), np.minimum(V, 1 - V)); torn = (e + (lumps(20) - .5) * .05 < .02)
        page = page * (.86 + fold + grain(.04))[..., None]; page = page * (1 - .16 * wet[..., None]) + .1 * wet[..., None] * np.array((.9, .86, .74)); page[torn] = (.8, .78, .72); put(k % 4, 2 + k // 4, page)
    f = os.path.join(WO, 'things.webp'); Image.fromarray((out * 255).astype(np.uint8)).save(f, quality=78, method=6); print('things.webp', os.path.getsize(f), 'bytes')
if __name__ == '__main__': main(); papers(); things()
