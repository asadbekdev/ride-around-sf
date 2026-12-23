"""The distance: pictures of the ground near and far, hills, shore distance, waves, tree clumps and towns outside the tiles -> public/far.
.venv/bin/python pipeline/x_far.py [heights map bay shore waves things]   (no words: all). Raw downloads and caches live in raw/far."""
import sys, re, struct, zlib, io, subprocess, concurrent.futures as cf
import numpy as np, shapely, requests
from PIL import Image, ImageDraw
from scipy import ndimage
from common import *
import s1_read as R
from x_spots import now
FAR = os.path.join(RAW, 'far'); PUB = os.path.join(ROOT, 'public', 'far'); os.makedirs(PUB, exist_ok=True)
# three nested squares around the origin: half size and spacing of the heights
LAYERS = [(8192., 16.), (16384., 32.), (65536., 128.)]; HN = 1024
rgb = lambda h: np.array([h >> 16 & 255, h >> 8 & 255, h & 255], np.float32) / 255
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
L = lambda h: lin(rgb(h))
def cached(name, make):
    p = os.path.join(FAR, name + '.npz')
    if os.path.exists(p): return dict(np.load(p))
    t = time.time(); v = make(); np.savez(p, **v); print(f'[{name}] {time.time()-t:.0f}s', flush=True); return v
def noise(n, cell, seed, octaves=3):
    """n x n picture of soft noise, features about `cell` pixels wide, mean 0, spread about 1."""
    g = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); a = 1.
    for k in range(octaves):
        c = max(cell / 2 ** k, 1.); m = int(n / c) + 4; w = g.standard_normal((m, m)).astype(np.float32); z = ndimage.zoom(w, (n / c + 1) / m * (m / (n / c + 1)) * c, order=1) if c > 1 else w; o += a * z[:n, :n]; a *= .55
    return o / o.std()
# ---------------------------------------------------------------- terrain
def dem_tiles(z, box):
    n = 2 ** z; X = lambda lon: int((lon + 180) / 360 * n); Y = lambda lat: int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n); x0, x1, y0, y1 = X(box[0]), X(box[2]), Y(box[3]), Y(box[1])
    d = os.path.join(FAR, 'dem', str(z)); os.makedirs(d, exist_ok=True); s = requests.Session(); s.headers['User-Agent'] = 'city-build/0.1'; m = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
    def one(j):
        p = os.path.join(d, f'{j[0]}_{j[1]}.png')
        if not os.path.exists(p):
            r = s.get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{j[0]}/{j[1]}.png', timeout=60); r.raise_for_status(); open(p, 'wb').write(r.content)
        im = np.asarray(Image.open(p).convert('RGB')).astype(np.float32); m[(j[1]-y0)*256:(j[1]-y0+1)*256, (j[0]-x0)*256:(j[0]-x0+1)*256] = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(one, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]))
    return m, x0, y0
def box_of(half): a, b = unproject(-half - 300, half + 300), unproject(half + 300, -half - 300); return float(a[0]), float(a[1]), float(b[0]), float(b[1])
def grid(half, s): ax = -half + np.arange(int(2 * half / s)) * s; return np.meshgrid(ax, ax)          # node centres: node 0 lies ON the edge
def raw_heights():
    out = {}
    for k, ((half, s), z) in enumerate(zip(LAYERS, (13, 13, 11))):
        m, x0, y0 = dem_tiles(z, box_of(half)); gx, gz = grid(half, s); h = R.sample(m, x0, y0, z, gx, gz)
        if k: h = ndimage.gaussian_filter(h, .5)
        out[f'h{k}'] = h.astype(np.float32)
    H = R.dem(); gx, gz = grid(*LAYERS[0]); inside = (gx >= I0*T) & (gx <= I1*T) & (gz >= J0*T) & (gz <= J1*T); f = np.clip(np.minimum.reduce([gx - I0*T, I1*T - gx, gz - J0*T, J1*T - gz]) / 200, 0, 1)      # soft seam where the fine grid ends
    out['h0'] = np.where(inside, R.H_at(H, gx, gz) * f + out['h0'] * (1 - f), out['h0']).astype(np.float32); return out
# ---------------------------------------------------------------- land cover, ESA WorldCover 2021 (10 m)
def worldcover(x, z):
    """Class at each place: 10 trees 20 shrub 30 grass 40 crop 50 built 60 bare 80 water 90 wetland, 0 open sea."""
    p = os.path.join(FAR, 'worldcover.tif')
    if not os.path.exists(p): open(p, 'wb').write(requests.get('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N36W123_Map.tif', headers={'User-Agent': 'city-build/0.1'}).content)
    f = open(p, 'rb'); f.seek(1296); 
    f.seek(4); off = struct.unpack('<I', f.read(4))[0]; f.seek(off); tag = {}
    for _ in range(struct.unpack('<H', f.read(2))[0]): t, ty, c, v = struct.unpack('<HHII', f.read(12)); tag[t] = (ty, c, v)
    rd = lambda t: (f.seek(tag[t][2]), np.frombuffer(f.read(4 * tag[t][1]), '<u4'))[1]; to, tn = rd(324), rd(325); W = 36000; across = (W + 1023) // 1024
    lon, lat = unproject(x, z); u = np.clip(((lon + 123) * 12000).astype(np.int64), 0, W - 1); v = np.clip(((39 - lat) * 12000).astype(np.int64), 0, W - 1); out = np.zeros(u.shape, np.uint8); key = (v >> 10) * across + (u >> 10)
    for k in np.unique(key): f.seek(int(to[k])); t = np.frombuffer(zlib.decompress(f.read(int(tn[k]))), np.uint8).reshape(1024, 1024); s = key == k; out[s] = t[v[s] & 1023, u[s] & 1023]
    return out
def cover_layers():
    o = {}
    for k, (half, s) in enumerate(((8192., 8.), (16384., 8.), (65536., 32.))): n = int(2 * half / s); ax = -half + (np.arange(n) + .5) * s; gx, gz = np.meshgrid(ax, ax); o[f'c{k}'] = worldcover(gx, gz)
    return o
def sea_of(k):
    """Salt water in cover picture k: wide and low, as against lakes and pools."""
    c = cached('cover', cover_layers)[f'c{k}']; half, s = ((8192., 8.), (16384., 8.), (65536., 32.))[k]; h = cached('heights', raw_heights)[f'h{k}']; q = c.shape[0] / HN; i = (np.arange(c.shape[0]) + .5) / q; low = ndimage.map_coordinates(ndimage.minimum_filter(h, 3), np.meshgrid(i, i, indexing='ij'), order=1, mode='nearest') < 3
    w = ((c == 80) | (c == 0)) & low; ax = -half + (np.arange(c.shape[0]) + .5) * s; lab, n = ndimage.label(w); size = np.bincount(lab.ravel()); size[0] = 0; w = (size * s * s > 1.5e5)[lab]; w = ndimage.binary_closing(w, iterations=5 if k < 2 else 2) | w; return w | (np.meshgrid(ax, ax)[0] < -48800)                       # bridges are not land
def tile_raster(f):
    """What a finished tile really draws, 2 m pixels: share of land, share of inland water (the sea shows wherever there is neither, and over ground that lies below it, as some piers do)."""
    i, j = map(int, os.path.basename(f)[:-4].split('_')); m, A = unpack(f); im = Image.new('L', (512, 512)); d = ImageDraw.Draw(im); q = 512 / 65535; P = (A['gp'].astype(np.float32) * q - .5).reshape(-1, 2); h = np.cumsum(np.cumsum(A['h'].reshape(67, 67)[:, :1].astype(np.int64), 0), 1); h = np.cumsum(np.concatenate([h, A['h'].reshape(67, 67)[:, 1:]], 1), 1)[1:65, 1:65] / 100
    for c, s, n in m['groups']:
        if c != 10: [d.polygon(t, fill=1) for t in P[A['gi'][s:s + n]].reshape(-1, 6).tolist()]
    a = np.asarray(im).copy(); lake = Image.new('L', (512, 512)); d = ImageDraw.Draw(lake)
    for c, s, n in m['groups']:
        if c == 10: [d.polygon(t, fill=1) for t in P[A['gi'][s:s + n]].reshape(-1, 6).tolist()]
    big = lambda v: np.kron(v.reshape(64, 64), np.ones((8, 8), np.uint8)); cell = A['cell']; a |= big(((cell != 255) & (cell != 10)).astype(np.uint8)); w = (np.asarray(lake) | big((cell == 10).astype(np.uint8))) & big((h > 3).astype(np.uint8)) & (a == 0); a &= big((h > .45).astype(np.uint8)); mean = lambda v: v.reshape(128, 4, 128, 4).mean((1, 3)); return i, j, mean(a | w) > .5, mean(w) > .5
def tile_cover():
    def make():
        import glob, multiprocessing as mp; land, lake = np.zeros((2, 8192, 8192), bool)
        with mp.get_context('fork').Pool(5) as pool:
            for i, j, a, w in pool.imap_unordered(tile_raster, glob.glob(os.path.join(OUT, 'tiles', '*.bin')), 16): r, c = j * 128 + 4096, i * 128 + 4096; y, x = slice(max(r, 0), min(r + 128, 8192)), slice(max(c, 0), min(c + 128, 8192)); u = (slice(y.start - r, y.stop - r), slice(x.start - c, x.stop - c)); land[y, x], lake[y, x] = a[u], w[u]
        return dict(land=np.packbits(land), lake=np.packbits(lake))
    return {k: np.unpackbits(v).reshape(8192, 8192).astype(bool) for k, v in cached('tiles', make).items()}
def city_land():
    """Land of the inner square, 2 m pixels: exactly what the tiles draw where there are tiles, land cover beyond."""
    a = tile_cover()['land'].copy(); c = ~sea_of(1)[1024:3072, 1024:3072]; c = np.kron(c, np.ones((4, 4), bool)); ax = -8192 + (np.arange(8192) + .5) * 2; m = np.outer((ax > J0*T + 4) & (ax < J1*T - 4), (ax > I0*T + 4) & (ax < I1*T - 4)); a[~m] = c[~m]; return a
def signed(land, s):
    """Metres to the shore: positive in the water."""
    return ((ndimage.distance_transform_edt(~land) - ndimage.distance_transform_edt(land)) * s).astype(np.float32)
def sdf_layers():
    def make():
        o = {}; d = signed(city_land(), 2.); o['fine'] = d.reshape(2048, 4, 2048, 4).mean((1, 3)); o['d0'] = d.reshape(1024, 8, 1024, 8).mean((1, 3))
        # layer values belong to node positions (pixel corners), so sample there
        for k, (half, s) in enumerate(LAYERS):
            e = d if k == 0 else signed(~sea_of(k), 8. if k == 1 else 32.); q = 2 * half / e.shape[0]; i = np.arange(HN) * s / q - .5; gy, gx = np.meshgrid(i, i, indexing='ij'); o[f'd{k}'] = ndimage.map_coordinates(ndimage.gaussian_filter(e, s / q * .3) if k else e, [gy, gx], order=1, mode='nearest').astype(np.float32)
        return o
    return cached('sdf', make)
def heights():
    h = cached('heights', raw_heights); d = sdf_layers(); out = {}
    for k, (half, s) in enumerate(LAYERS):
        a, w = h[f'h{k}'], d[f'd{k}'] > 0; i = ndimage.distance_transform_edt(w, return_distances=False, return_indices=True); a = np.where(w, a[i[0], i[1]], a); a = np.maximum(a, SEA + (.5 if k < 2 else 2)); a = np.where(d[f'd{k}'] > 12 * s, -4, a); out[f'h{k}'] = a.astype(np.float32)
    out['h0'] = now(*grid(*LAYERS[0]), out['h0'])      # single places where the tiles know better (x_spots.py)
    # each square ends exactly on the next one's surface
    for k in (0, 1):
        half, s = LAYERS[k]; H2, s2 = LAYERS[k + 1]; gx, gz = grid(half, s); b = ndimage.map_coordinates(out[f'h{k+1}'], [(gz + H2) / s2, (gx + H2) / s2], order=1); e = np.minimum.reduce([gx + half, half - s - gx, gz + half, half - s - gz]) / s; f = np.clip(e / 10, 0, 1); out[f'h{k}'] = (out[f'h{k}'] * f + b * (1 - f)).astype(np.float32)
    return out, d
def write_heights():
    h, d = heights(); A = {}; q = (5, 4, 2)
    for k in range(3):
        v = np.round(h[f'h{k}'] * q[k]).astype(np.int32)
        if k: m = slice(HN // 4 + 14, 3 * HN // 4 - 14) if k == 1 else slice(3 * HN // 8 + 14, 5 * HN // 8 - 14); v[m, m] = 0                       # nobody sees what the finer square covers
        A[f'h{k}'] = np.diff(v, axis=1, prepend=0).astype(np.int16).ravel(); A[f'd{k}'] = np.diff(np.clip(np.round(d[f'd{k}'] / (8 << k)), -60, 60).astype(np.int16), axis=1, prepend=0).astype(np.int8).ravel()
    print('hills.bin', pack(os.path.join(PUB, 'hills.bin'), dict(layers=LAYERS, n=HN, q=q, dq=[8, 16, 32]), A) / 1e6)
def webp(path, a, *args):
    p = os.path.join(FAR, os.path.basename(path) + '.png'); Image.fromarray(a).save(p, compress_level=1); subprocess.run(['cwebp', '-quiet', '-mt', '-m', '6', *map(str, args), p, '-o', path], check=True); print(os.path.basename(path), a.shape, os.path.getsize(path) / 1e6, 'MB')
# ---------------------------------------------------------------- pictures of the ground
# linear; straight from the ground feature, so that the ground keeps its colour where the tiles begin
STUFF = [np.array([float(v) for v in m.split(',')], np.float32) for m in re.findall(r"^  \[\d+, [^\[\]]*\[([^\]]*)\]\],", open(os.path.join(ROOT, 'src/features/ground/shader.ts')).read(), re.M)]; assert len(STUFF) >= 19
ROADC, WALKC, GRASSC, DRYC, PATHC, SANDC, SERVC, PAVED, SHRUBC = [STUFF[k] for k in (0, 1, 5, 6, 10, 9, 13, 17, 8)]; WOODC, LAKEC = L(0x3b4a2a), L(0x2f4a50)
PITCHES = np.stack([STUFF[k] for k in (13, 12, 16, 14, 5, 9, 15, 13)]); PLAZAS = np.stack([STUFF[k] for k in (17, 11, 3, 13)])
BUILT, TREE, SHRUB, BARE, MARSH = [L(h) for h in (0x8d8a80, 0x34432a, 0x6a6a45, 0xa39474, 0x6e6d49)]
GREEN_PARKS = ('Golden Gate Park', 'Lake Merced Park', 'Panhandle', 'Alamo Square', 'Dolores Park', 'Crissy Field', 'Fort Mason', 'Botanical', 'Golf', 'Marina Green', 'Moscone', 'Sunset Reservoir', 'Balboa Park', 'Crocker Amazon', 'Duboce', 'Lafayette', 'Alta Plaza', 'Jefferson Square', 'Washington Square')
class Paint:
    """Polygons into a square picture of the inner city, s metres a pixel."""
    def __init__(o, s): o.s, o.n = s, int(16384 / s)
    def mask(o, geoms):
        im = Image.new('L', (o.n, o.n)); d = ImageDraw.Draw(im); pt = lambda r: ((np.asarray(r.coords)[:, :2] + 8192) / o.s - .5).ravel().tolist(); g = [p for a in geoms for p in getattr(a, 'geoms', [a]) if p.geom_type == 'Polygon' and p.area > 1]
        for p in sorted(g, key=lambda p: -p.area):
            if len(p.exterior.coords) > 3: d.polygon(pt(p.exterior), fill=1); [d.polygon(pt(h), fill=0) for h in p.interiors]
        return np.asarray(im).astype(bool)
    def dots(o, xz, r, v):
        """Round soft spots: how much of each pixel they cover."""
        a = np.zeros((o.n, o.n), np.float32); u = (xz + 8192) / o.s - .5; k = int(np.ceil(r.max() / o.s)) + 1; i0 = np.round(u).astype(int)
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1): i = i0 + (dx, dy); d = np.hypot(*(i - u).T) * o.s; ok = (i >= 0).all(1) & (i < o.n).all(1); np.maximum.at(a, (i[ok, 1], i[ok, 0]), np.clip((r[ok] - d[ok]) / o.s + .5, 0, 1) * v)
        return a
half2 = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, *a.shape[2:]).mean((1, 3), dtype=np.float32)
def scrubby(c, x, z):
    """Land cover takes the knee-high brush of the headlands and of San Bruno Mountain for woods: leave trees only in the hollows it is surest of."""
    c = c.copy(); r = noise(4096, 40, 77, 3)[(np.clip((z + 65536) / 32, 0, 4095)).astype(int), np.clip((x + 65536) / 32, 0, 4095).astype(int)]; e = r * 500; brush = (x > -19500) & (x < -2600) & (z > -14800 + e + (x + 9000) * .35) & (z < -5000) & ~((x > -5600 + e) & (z < -8300 + e)) | (x > -1800) & (x < 5200) & (z > 6900) & (z < 11800); core = ndimage.uniform_filter((c == 10).astype(np.float32), 9 if c.shape[0] == 4096 and x[0, 1] - x[0, 0] < 5 else 5)
    m = brush & (c == 10) & ((core < .97) | (r < 1.7)); c[m] = 20; return c
def hollow(h, s):
    """Hollows + , ridges -, about -1..1."""
    c = ndimage.gaussian_filter(h, 2.2) - ndimage.gaussian_filter(h, .7); g = np.hypot(*np.gradient(ndimage.gaussian_filter(h, 2), s)); return np.clip(c / (.09 * s), -1.5, 1.5) * np.clip(g * 6, 0, 1)
def wear():
    """What the ground feature says about each 4 m of park, plaza and pitch (see pipeline/x_ground.py), on the 4096 grid of the near map."""
    o = np.zeros((4096, 4096), np.uint8); p = os.path.join(ROOT, 'public', 'ground', 'marks.bin')
    if os.path.exists(p):
        _, a = unpack(p); var = a['var'].reshape(-1, 4096)
        for i, j, _, _, k in a['run'].reshape(-1, 5).tolist():
            if k >= 0: z, x = j * 64 + 2048, i * 64 + 2048; o[z:z + 64, x:x + 64] = var[k].reshape(64, 64)
    return o
def write_map():
    import s2_streets as S; C = R.stage('covers', None); areas = R.osm()[2]; X = R.stage('things', None); P = Paint(2.); P4 = Paint(4.); land = city_land(); n = 4096; h = heights()[0]['h0']; wc = np.kron(cached('cover', cover_layers)['c0'], np.ones((2, 2), np.uint8))
    up = lambda a: ndimage.zoom(a, 4, order=1)[:n, :n]; gy, gx = np.gradient(ndimage.gaussian_filter(h, 1.), 16.); slope = up(np.hypot(gx, gy)); H = up(h); n1, n2, n3 = noise(n, 24, 1, 4), noise(n, 5, 2, 2), noise(n, 90, 3, 4)
    wc = scrubby(wc, *np.meshgrid(-8192 + (np.arange(n) + .5) * 4, -8192 + (np.arange(n) + .5) * 4))
    # what grows where nobody waters: gold on slopes and in the wild parks
    green = P4.mask([g for _, g, t in areas if t.get('leisure') in ('golf_course', 'garden', 'pitch') or t.get('landuse') == 'cemetery' or any(k in t.get('name', '') for k in GREEN_PARKS)]); wild = P4.mask([g for _, g, t in areas if t.get('natural') in ('scrub', 'heath', 'grassland') or t.get('leisure') == 'nature_reserve' or t.get('name') in ('Presidio of San Francisco', 'Lands End', 'Fort Funston', 'Bernal Heights Park', 'John McLaren Park', 'Glen Canyon Park')])
    dry = np.clip((slope - .1) * 5 + n3 * .22 + wild * .7 - green * 1.1, 0, 1)[..., None]; v = lambda a, k: a * (1 + k)[..., None]
    canopy = ndimage.gaussian_filter((wc == 10).astype(np.float32), 1.6)[..., None] * .8; grass = v(GRASSC * (1 - dry) + (DRYC * (1 - np.clip(n1 * .35 + .3, 0, .8))[..., None] + SHRUB * np.clip(n1 * .35 + .3, 0, .8)[..., None]) * dry, n2 * .08 + n1 * .06); grass = grass * (1 - canopy) + v(np.broadcast_to(WOODC * 1.1, (n, n, 3)), n2 * .15 + n1 * .1) * canopy; hol = up(hollow(h, 16.)); bk = np.clip(.42 + hol * .55 + n1 * .24 + n2 * .1 + n3 * .06, 0, 1)[..., None]; brush = v(DRYC * (1 - bk) + (SHRUB * .55 + TREE * .45) * bk, n2 * .1); yard = v(PAVED, n1 * .1); g = np.clip(n2 * .55 + n1 * .5 + .62, 0, 1)[..., None]; yard = yard * (1 - g) + v((GRASSC * .5 + SHRUBC * .5)[None, None], n3 * .12) * g; we = wear(); park = (we >> 6)[..., None]; grass = np.where(park == 1, v((DRYC * .9 + GRASSC * .1)[None, None], n2 * .08 + n1 * .1), np.where(park == 2, v(SHRUBC[None, None], n2 * .15 + n1 * .1), grass))
    # outside the city's parcels the land cover speaks
    t = lambda k: ndimage.gaussian_filter((wc == k).astype(np.float32), 1.3)[..., None]; w = {k: t(k) for k in (10, 20, 30, 50, 60, 90)}; tot = sum(w.values()) + 1e-3; wildc = (TREE * w[10] + brush * w[20] + (DRYC * .85 + GRASSC * .15) * (1 - bk * .45) * w[30] + (SHRUB * bk * .45) * w[30] + (v(np.broadcast_to(BUILT * .85, (n, n, 3)), n1 * .1) * (1 - np.clip(n2 * .3 + n1 * .3 + .25, 0, 1))[..., None] + L(0x46552f) * np.clip(n2 * .3 + n1 * .3 + .25, 0, 1)[..., None]) * w[50] + BARE * w[60] + MARSH * w[90]) / tot; wildc = v(wildc, n2 * .07 + n1 * .08)
    top = np.where((tot[..., 0] > .5)[..., None], wildc, v(np.broadcast_to(WALKC, (n, n, 3)), n1 * .04)); par = P4.mask(C['yard']); near = ndimage.binary_dilation(par, iterations=14); built = (wc == 50) | (tot[..., 0] < .5); paved = near & ndimage.binary_opening(ndimage.binary_dilation(built, iterations=2), iterations=2); a4 = np.where(paved[..., None], v(np.broadcast_to(WALKC, (n, n, 3)), n1 * .05), top); a4 = np.where(par[..., None], np.where((we >> 7)[..., None] == 1, v(PAVED, n1 * .08), yard), a4)
    a = np.repeat(np.repeat(a4.astype(np.float32), 2, 0), 2, 1); del a4, wildc, top; r2 = lambda q: np.repeat(np.repeat(q, 2, 0), 2, 1)
    for k, col in (('grass', grass), ('wood', v(np.broadcast_to(WOODC, (n, n, 3)), n2 * .16 + n1 * .1)), ('scrub', brush), ('plaza', PLAZAS[we >> 1 & 3]), ('service', SERVC), ('sand', v(np.broadcast_to(SANDC, (n, n, 3)), n1 * .04)), ('pitch', PITCHES[we >> 3 & 7]), ('walk', WALKC), ('path', PATHC), ('water', LAKEC), ('road', ROADC)):
        m = P.mask([C[k]] if k == 'road' else [g for _, g, t in areas if t.get('natural') in ('scrub', 'heath', 'grassland')] if k == 'scrub' else C[k]); a[m] = r2(col)[m] if np.ndim(col) == 3 else col; print('  ', k, m.mean().round(4), flush=True)
    a[a.sum(2) < .01] = WALKC; a = half2(a)
    # trees and parked cars as spots; the ground between tall houses lies in shade
    TP, TK, TS, TH, TW = standing(); on = (TH > 0) | ~on_brush(TP); TP, TK, TS, TW = TP[on], TK[on], TS[on], TW[on]; rad = np.where(TW > 0, np.clip(TW * 1.1, 1.4, 9), np.clip(.7 + .19 * TS, 1.4, 6.5)).astype(np.float32); palm = np.isin(TK, (4, 5, 10)); m = P4.dots(TP[~palm], rad[~palm], .85)[..., None]; a = a * (1 - m) + v(np.broadcast_to(L(0x3d4c2b), (n, n, 3)), n2 * .15) * m
    cars = X['cars']; u = ((cars[:, :2] + 8192) / 4).astype(int); ok = ((u >= 0) & (u < n)).all(1); col = np.array([L(q) for q in (0xc9c9c7, 0x8a8d90, 0x2a2b2e, 0x4b4f55, 0x3d4a5c, 0x7a2b26)])[cars[ok, 3].astype(int) % 6]; a[u[ok, 1], u[ok, 0]] = a[u[ok, 1], u[ok, 0]] * .55 + col * .45
    B = R.stage('buildings', None); im = Image.new('F', (n, n)); d = ImageDraw.Draw(im)
    for b in B:
        if b['g'].geom_type == 'Polygon' and b['kind'] != 10 and not b['gone']: d.polygon((((np.asarray(b['g'].exterior.coords) + 8192) / 4 - .5)).ravel().tolist(), fill=float(b['h']))
    bh = np.asarray(im); shade = 1 / (1 + .028 * ndimage.gaussian_filter(bh, 3) + .012 * ndimage.gaussian_filter(bh, 9)); a *= np.clip(shade * 1.12, .35, 1)[..., None]
    # wet sand at the sea's edge
    e = signed(land, 2.).reshape(n, 2, n, 2).mean((1, 3)); wet = np.clip(1 + e / 16, 0, 1) * np.clip(1.2 - (H - SEA) / 4, 0, 1); s4 = half2(P.mask(C['sand']).astype(np.float32)); a *= (1 - .42 * wet * np.clip(ndimage.maximum_filter(s4, 5), 0, 1))[..., None]; a *= (1 - .3 * np.clip(1 + e / 7, 0, 1) * (1 - np.clip(ndimage.maximum_filter(s4, 5), 0, 1)))[..., None]
    i = ndimage.distance_transform_edt(e > 1, return_distances=False, return_indices=True); a = np.where((e > 1)[..., None], a[i[0], i[1]], a); a[e > 40] = L(0x4a5344)          # land colours run out under the water's edge
    webp(os.path.join(PUB, 'city.webp'), np.round(srgb(np.clip(a, 0, 1)) * 255).astype(np.uint8), '-q', 70, '-sharp_yuv')
def write_bay():
    """Two squares of 2048 pixels: 16 m and 64 m a pixel, one above the other."""
    out = []; c = cached('cover', cover_layers); h = heights()[0]
    for k in (1, 2):
        half, s = LAYERS[k]; e = -half + (np.arange(4096) + .5) * half / 2048; q = scrubby(c[f'c{k}'], *np.meshgrid(e, e)); n = 2048; f = lambda cl: half2(np.isin(q, cl).astype(np.float32))[..., None]; w = {k2: f([k2]) for k2 in (10, 20, 30, 40, 50, 60, 90)}; tot = sum(w.values()); hh = ndimage.zoom(h[f'h{k}'], 2, order=1)[:n, :n]; gy, gx = np.gradient(ndimage.gaussian_filter(hh, 1), s); n1, n2, n3 = noise(n, 14, 5 + k, 4), noise(n, 3, 8 + k, 2), noise(n, 60, 11 + k, 3); v = lambda a, k: a * (1 + k)[..., None]
        hol = hollow(hh, s); wetter = np.clip(.35 - gy * 1.1 + hol * .5 + n3 * .12 + n1 * .14, 0, 1)[..., None]                       # slopes that look north keep their brush and their green
        gold = DRYC * (1 - wetter) + (GRASSC * .2 + SHRUB * .55 + TREE * .25) * wetter; town = v(np.broadcast_to(BUILT, (n, n, 3)), n2 * .16 + n1 * .05); tr = np.clip(.3 + n1 * .14 + n2 * .1, 0, .7)[..., None]; town = town * (1 - tr) + TREE * tr
        a = (TREE * w[10] + (SHRUB * .35 + gold * .65) * w[20] + gold * w[30] + (GRASSC * .5 + DRYC * .5) * w[40] + town * w[50] + BARE * w[60] + MARSH * w[90]) / np.maximum(tot, 1e-3); a = v(a, n2 * .07 + n1 * .07)
        lake = f([80, 0]); sea = half2(sea_of(k).astype(np.float32))[..., None]; a = np.where(tot > .02, a, LAKEC); a = a * (1 - np.clip(lake - sea, 0, 1)) + LAKEC * np.clip(lake - sea, 0, 1); i = ndimage.distance_transform_edt(sea[..., 0] > .3, return_distances=False, return_indices=True); a = np.where(sea > .3, a[i[0], i[1]], a); d = signed(sea[..., 0] < .5, s); a *= (1 - .25 * np.clip(1 + d / (2.5 * s), 0, 1))[..., None] ; a[d > 6 * s] = L(0x4a5344)
        out.append(a)
    webp(os.path.join(PUB, 'bay.webp'), np.round(srgb(np.clip(np.concatenate(out), 0, 1)) * 255).astype(np.uint8), '-q', 72, '-sharp_yuv')
def write_shore():
    """Metres to the shore for the inner square, 8 m a pixel. r: near, half metres, 128 = the shore; g: far out, 4 m steps; b: metres to an ocean beach / 2, 255 = none; a: 255 land, less = lake."""
    d = sdf_layers()['fine']; C = R.stage('covers', None); ax = -8192 + (np.arange(2048) + .5) * 8; gx, gz = np.meshgrid(ax, ax)
    sand = half2(half2(Paint(2.).mask(C['sand']).astype(np.float32))) > .4; lab, n = ndimage.label(sand, np.ones((3, 3))); size = np.bincount(lab.ravel(), minlength=n + 1); size[0] = 0; print('patches of sand', n, 'beaches', int((size > 300).sum()), sorted(size.tolist())[-8:]); near = ndimage.distance_transform_edt(~(size > 300)[lab]) * 8;      # surf only on real beaches (2 hectares), no rings round every rock
    ocean = np.clip((-5600 - gx) / 500, 0, 1); ocean = np.where(gz < -1000, np.clip((-5300 - gx) / 900, 0, 1) * np.clip((gz + 5200) / 2500, 0, 1), ocean); main = signed(ndimage.binary_opening(d < 0, iterations=6), 8.); beach = np.where((ocean > 0) & (d > -60), np.maximum(near, main), 999.); q = np.minimum(beach, 520.); g1, g2 = ndimage.gaussian_filter(q, 1.5), ndimage.gaussian_filter(q, 6); f = np.clip((g1 - 40) / 120, 0, 1); beach = g1 * (1 - f) + g2 * f
    a = np.stack([np.clip(np.round(128 + d * 2), 0, 255), np.clip(np.round(d / 32) * 8, 0, 255), np.clip(np.round(beach / 2), 0, 255), 255 - np.round(tile_cover()['lake'].reshape(2048, 4, 2048, 4).mean((1, 3)) * 4) * 32], -1).astype(np.uint8); webp(os.path.join(PUB, 'shore.webp'), a, '-lossless', '-z', 9, '-exact')
def write_waves():
    """One tileable square of wind waves. r, g: slope east and south, .5 = flat, 4 standard deviations a side; b: height; the shader uses it at three sizes."""
    n = 256; g = np.random.default_rng(3); f = np.fft.fftfreq(n, 1 / n); kx, ky = np.meshgrid(f, f); k = np.hypot(kx, ky); k[0, 0] = 1; c = kx / k
    S = np.exp(-(3.2 / k) ** 2) / k ** 4 * (.12 + .88 * c ** 2) * np.exp(-(k / 90) ** 2); S[0, 0] = 0; F = (g.standard_normal((n, n)) + 1j * g.standard_normal((n, n))) * np.sqrt(S)
    h, sx, sy = (np.fft.ifft2(q).real for q in (F, F * 1j * kx, F * 1j * ky)); d = np.sqrt((sx ** 2 + sy ** 2).mean() / 2); e = lambda a, m: np.clip(np.round(127.5 + a / m * 127.5), 0, 255); print('  slopes', sx.std() / d, sy.std() / d, 'clipped', (abs(sx) > 4 * d).mean())
    webp(os.path.join(PUB, 'waves.webp'), np.stack([e(sx, 4 * d), e(sy, 4 * d), e(h, 3.5 * h.std())], -1).astype(np.uint8), '-lossless', '-z', 9)
# ---------------------------------------------------------------- trees and towns
def towns():
    """Houses of the map outside the city's tiles (Marin, the Peninsula), and stand-ins for the towns across the bay."""
    def make():
        import osmium; out = []
        class Hd(osmium.SimpleHandler):
            def way(s, w):
                if 'building' not in w.tags: return
                try: p = np.array([(n.lon, n.lat) for n in w.nodes if n.location.valid()])
                except Exception: return
                if len(p) < 4: return
                x, z = project(p[:, 0], p[:, 1]); cx, cz = x.mean(), z.mean()
                if max(abs(cx), abs(cz)) > 16300 or (I0*T <= cx < I1*T and J0*T <= cz < J1*T): return
                g = shapely.Polygon(np.stack([x, z], 1)); a = g.area
                if a < 100 or not g.is_valid or cz > 13500 or a < 190 and w.id % 5 < 2: return
                r = shapely.minimum_rotated_rectangle(g); c = np.asarray(r.exterior.coords)[:4]; e1, e2 = c[1] - c[0], c[2] - c[1]; f = np.sqrt(min(1, a / max(r.area, 1))); h = 0.
                try: h = float(w.tags.get('height', '0').split()[0].rstrip('m'))
                except Exception: pass
                try: h = h or 3.3 * float(w.tags.get('building:levels', '0'))
                except Exception: pass
                out.append((c.mean(0)[0], c.mean(0)[1], np.hypot(*e1) * f, np.hypot(*e2) * f, h or (6.5 if a < 260 else 8.), np.arctan2(e1[1], e1[0]), 7 if a > 700 else 1 + (len(out) % 5 == 0), 0))
        Hd().apply_file(os.path.join(RAW, 'sf.osm.pbf'), locations=True); print('  towns from the map', len(out)); g = np.random.default_rng(5); c = cached('cover', cover_layers)['c1']; d = sdf_layers()['d1']
        # Oakland, Berkeley, Alameda: where land cover sees buildings, thinning out up the hills
        n = 60000; x, z = g.uniform(7800, 16300, n), g.uniform(-16300, 12000, n); i, j = ((z + 16384) / 8).astype(int), ((x + 16384) / 8).astype(int); ok = (c[i, j] == 50) & (d[((z + 16384) / 32).astype(int), ((x + 16384) / 32).astype(int)] < -40); x, z = x[ok][:15000], z[ok][:15000]; shore = -d[((z + 16384) / 32).astype(int), ((x + 16384) / 32).astype(int)]; q = g.random(len(x)); u = g.random(len(x))
        big = q < np.where(shore < 1200, .3, .05); mid = (q > .5) & (q < .66); w = np.where(big, 40 + 60 * u, np.where(mid, 22 + 16 * u, 15 + 9 * u)); dd = np.where(big, 25 + 45 * g.random(len(x)), np.where(mid, 14 + 12 * u, 11)); h = np.where(big, 8 + 5 * u, np.where(mid, 8 + 9 * u ** 3, 6.5)); yaw = np.where(z < -7500, -.12, -.5) + g.integers(0, 2, len(x)) * np.pi / 2
        out += list(zip(x, z, w, dd, h, yaw, np.where(big, 7, np.where(mid, 6, 1)), np.zeros(len(x))))
        for (la, lo, r, m, lo_h, hi_h) in ((37.8055, -122.2700, 420, 60, 28, 122), (37.8100, -122.2640, 260, 16, 40, 119), (37.8395, -122.2965, 330, 14, 25, 90), (37.8700, -122.2690, 260, 14, 18, 56)):
            cx, cz = project(lo, la); a, b = g.normal(0, r * .6, m), g.normal(0, r * .6, m); hh = lo_h + (hi_h - lo_h) * g.random(m) ** 2.2; out += [(cx + p, cz + s, 24 + 22 * g.random(), 22 + 20 * g.random(), k, -.5, 4 if g.random() < .3 else 5, 0) for p, s, k in zip(a, b, hh)]
        cx, cz = project(-122.2578, 37.8721); out.append((cx, cz, 10, 10, 94, 0, 4, 0))
        for lo, la, k in ((-122.3270, 37.8045, 6), (-122.3215, 37.7985, 9), (-122.3085, 37.7960, 7)):
            for q in range(k): cx, cz = project(lo + q * .00115, la - q * .00035); out.append((cx, cz, 9, 26, 72, -.35, 3, 1))   # the port's cranes
        return dict(t=np.array(out, np.float32))
    return cached('towns', make)['t']
def tones(ids):
    """Wall and roof colour of each far box out of a small palette, and its share of glass (0..15). From pipeline/x_far_tones.mjs, which asks the features `houses` and `blocks`."""
    from scipy.cluster.vq import kmeans2
    a = np.fromfile(os.path.join(FAR, 'tones.bin'), np.uint8).reshape(-1, 8); a = np.concatenate([a, np.zeros((max(0, max(ids) + 1 - len(a)), 8), np.uint8)])[ids]; out = []
    for c, bit, k in ((0, 1, 250), (4, 2, 60)):
        v = a[:, c:c + 3].astype(np.float32); ok = (a[:, 7] & bit) > 0; u = np.unique((v[ok] // 6).astype(np.int32), axis=0, return_counts=True); start = u[0][np.argsort(-u[1])[:k]] * 6. + 3; pal, i = kmeans2(v[ok], start, 12, minit='matrix', missing='warn'); idx = np.full(len(a), 255, np.uint8); idx[ok] = i; print('  palette', len(pal), 'error', np.abs(pal[i] - v[ok]).mean().round(2), 'without colour', (~ok).sum()); out += [idx, np.round(pal).astype(int).clip(0, 255).tolist()]
    return out[0], out[2], np.round(a[:, 3] / 255 * 15).astype(np.uint8), out[1], out[3]
def lent(far, wall, roof, glass):
    """Boxes that got no colour of their own because a building stands over the same ground (the map knows some towers twice, and upper parts within lower ones): a part that sticks out takes the looks of the building it stands in; one that is hidden in it gets wall 254, which src/features/far/boxes.ts leaves out. Else the two shine through each other."""
    from scipy.spatial import cKDTree
    x, z, w, d, top, yaw = far['x'] / 4, far['z'] / 4, far['w'] / 10, far['d'] / 10, (far['y'] + far['h'].astype(np.float64)) / 10, far['yaw'] / 255 * np.pi; ok = np.flatnonzero(wall < 254); tree = cKDTree(np.c_[x[ok], z[ok]]); hid = same = 0
    for i in np.flatnonzero(wall == 255):
        l = ok[tree.query_ball_point((x[i], z[i]), 60)]; c, s, dx, dz = np.cos(yaw[l]), np.sin(yaw[l]), x[i] - x[l], z[i] - z[l]; l = l[(abs(dx * c + dz * s) < w[l] / 2 + .5) & (abs(dz * c - dx * s) < d[l] / 2 + .5)]
        if not len(l): continue
        j = l[np.argmax(top[l])]
        if top[i] <= top[j] + .6 and w[i] * d[i] <= w[j] * d[j] * 1.1: wall[i] = 254; hid += 1
        else: wall[i], roof[i], glass[i] = wall[j], roof[j], glass[j]; same += 1
    print('  without colour: left out', hid, 'dressed like the building they stand in', same)
def on_brush(p):
    """Trees that the city's data plants in the brush of the dry hills: the trees feature leaves them out (src/features/trees/place.ts), so nothing stands there from afar either."""
    G = R.stage('ground', None); we = wear(); i, j = np.floor(p / T).astype(int).T; c, r = np.floor((p / T - np.stack([i, j], 1)) * 64).astype(int).clip(0, 63).T; wood = np.array([(i_, j_) in G and G[i_, j_][0]['cell'][r_ * 64 + c_] == 6 for i_, j_, r_, c_ in zip(i, j, r, c)]); u = np.floor((p + 8192) / 4).astype(int).clip(0, 4095); m = wood & (we[u[:, 1], u[:, 0]] >> 6 & 1 == 1); print('  trees left out on dry hills', m.sum()); return m
def standing():
    """The trees of the tiles as they stand, after x_parks.py: place, kind, trunk (inches), height and radius of the crown as the survey saw them (0 = not measured)."""
    l = []
    for i, j in json.load(open(os.path.join(OUT, 'index.json')))['tiles']:
        _, a = unpack(f'{OUT}/tiles/{i}_{j}.bin'); n = len(a.get('t_kind', ()))
        if n: z = np.zeros(n); l.append(np.c_[a['t_pos'].reshape(-1, 2) / 50 + (i * T, j * T), a['t_kind'], a['t_size'], a.get('t_high', z) / 10, a.get('t_wide', z) / 10])
    y = os.path.join(ROOT, 'public', 'yards', 'yards.bin')
    if os.path.exists(y):      # the trees of the back gardens (x_yards.py); the small ones nobody sees from a kilometre away
        _, a = unpack(y); q = a['run'].reshape(-1, 9); o = np.repeat(q[:, :2] * T, q[:, 7], 0); h, w = a['t_high'] / 10, a['t_wide'] / 10; k = (h > 5) & (w > 1.8); l.append(np.c_[a['t_at'].reshape(-1, 2) / 50 + o, a['t_kind'], a['t_size'], h, w][k]); print('  garden trees', k.sum(), 'of', len(k))
    l = np.concatenate(l); l[l[:, 2] == 12, 2] = 0       # a clipped plane is a plane from afar
    return l[:, :2], l[:, 2].astype(int), l[:, 3], l[:, 4].astype(np.float32), l[:, 5].astype(np.float32)
def write_things():
    B = R.stage('buildings', None); H = R.dem(); at = {}
    for k, b in enumerate(B):
        if b['gone']: continue
        c = b['g'].centroid; at.setdefault((int(np.floor(c.x / T)), int(np.floor(c.y / T))), []).append(k)
    ids = [k for t in sorted(at) for k in at[t] if B[k]['kind'] not in (9, 10) and B[k]['g'].area >= 30]; _, far = unpack(os.path.join(OUT, 'far.bin')); assert len(ids) == len(far['x']), (len(ids), len(far['x']))
    # crowns: one for all the trees of a square of 256 / 24 m; nobody counts them from a kilometre away
    TP, TK, TS, TH, TW = standing(); keep = ~np.isin(TK, (10,)); keep &= (TH > 0) | ~on_brush(TP); p, k, s, th, tw = TP[keep], TK[keep], TS[keep].astype(np.float32), TH[keep], TW[keep]; c = T / 24; q = np.floor(p / c).astype(np.int64); key = q[:, 0] * 100000 + q[:, 1]; o = np.lexsort((np.where(th > 0, th, s * .3), key)); key, p, k, s, th, tw = key[o], p[o], k[o], s[o], th[o], tw[o]; u, first, n = np.unique(key, return_index=True, return_counts=True); last = first + n - 1
    GA, GB, GC, RA, RB = np.array(((4.2, .42, 16, .6, .23), (3.5, .30, 12.5, .6, .19), (3.1, .26, 7, .8, .2), (3.9, .47, 16, .4, .16), (3.6, .95, 24, 1.6, .08), (5, .27, 15, 2.4, .065), (7, 1, 36, 2, .24), (4.6, .36, 17, 1, .27), (4.6, .62, 23, 1.2, .22), (3.1, .2, 8, .7, .12), (2.5, .24, 6.5, .2, .15), (5, .92, 33, 1, .15)), np.float32).T; r = np.where(th > 0, np.clip(tw * 1.1, 1.2, 9), np.minimum(RA[k] + RB[k] * s, 9) * .95); area = np.add.reduceat(r ** 2, first); rad = np.clip(np.sqrt(area) * .95, r[last], 7.2); mx = np.add.reduceat(p[:, 0] * r ** 2, first) / area; mz = np.add.reduceat(p[:, 1] * r ** 2, first) / area; hh = np.clip(np.where(th[last] > 0, th[last], np.minimum(GA[k[last]] + GB[k[last]] * s[last], GC[k[last]])), 3, 42); ok = rad > 1.5
    f = [mx[ok], mz[ok], rad[ok], hh[ok], k[last][ok]]; g = np.random.default_rng(9); pick = g.random(len(f[0])) < np.clip((f[2] - 1.1) / 2.4, .25, 1); f = [v[pick] for v in f]; print('  crowns', ok.sum(), '->', len(f[0]))
    # woods that the tree list does not know: the far side of the Gate, Angel Island, San Bruno Mountain
    wc = cached('cover', cover_layers)['c1']; ax = -16384 + (np.arange(4096) + .5) * 8; gx, gz = np.meshgrid(ax, ax); w2 = scrubby(wc, gx, gz) == 10; near = np.zeros((4096, 4096), bool); near[np.clip(((TP[:, 1] + 16384) / 8).astype(int), 0, 4095), np.clip(((TP[:, 0] + 16384) / 8).astype(int), 0, 4095)] = True; near = ndimage.binary_dilation(near, iterations=6); inn = (gx > I0*T) & (gx < I1*T) & (gz > J0*T) & (gz < J1*T)
    m = w2 & ~near & (np.hypot(gx + 1500, gz + 6000) < 8200) & (inn | (gz < J0*T)) & (gx < 6000) & (np.random.default_rng(2).random(gx.shape) < .2); e = g.uniform(-4, 4, (2, m.sum())); print('  woods', m.sum(), 'inside the tiles', (m & inn).sum())
    wx, wz = gx[m] + e[0], gz[m] + e[1]; hit = shapely.STRtree(shapely.points(wx, wz)).query(np.array([b['g'] for b in B if not b['gone']]), predicate='dwithin', distance=4.)[1]; free = np.ones(len(wx), bool); free[hit] = False; print('  on roofs', (~free).sum())       # land cover takes green roofs for woods
    f = [np.concatenate(v) for v in zip(f, [v[free] for v in (wx, wz, g.uniform(5, 8.5, len(wx)), g.uniform(7, 15, len(wx)), np.where(g.random(len(wx)) < .4, 6, 1) + np.where(inn[m], 16, 0))])]        # +16: a wood inside the tiles that the tiles do not know
    hs = heights()[0]; y = np.where((abs(f[0]) < 8100) & (abs(f[1]) < 8100), ndimage.map_coordinates(hs['h0'], [(f[1] + 8192) / 16, (f[0] + 8192) / 16], order=1, mode='nearest'), ndimage.map_coordinates(hs['h1'], [(f[1] + 16384) / 32, (f[0] + 16384) / 32], order=1, mode='nearest'))
    o = np.lexsort((f[0], np.floor(f[1] / 40), np.floor(f[0] / 2048), np.floor(f[1] / 2048))); f = [v[o] for v in f]; y = y[o]; t = towns(); ty = np.where((abs(t[:, 0]) < 8100) & (abs(t[:, 1]) < 8100), ndimage.map_coordinates(hs['h0'], [(t[:, 1] + 8192) / 16, (t[:, 0] + 8192) / 16], order=1, mode='nearest'), ndimage.map_coordinates(hs['h1'], [(t[:, 1] + 16384) / 32, (t[:, 0] + 16384) / 32], order=1, mode='nearest')); o = np.lexsort((np.floor(t[:, 0] / 512), np.floor(t[:, 1] / 512))); t, ty = t[o], ty[o]; i16 = lambda v, q: np.clip(np.round(np.asarray(v) * q), -32767, 32767).astype(np.int16); dif = lambda v, q: np.diff(i16(v, q).astype(np.int32), prepend=0).astype(np.int16)       # differences pack better
    wall, roof, glass, wp, rp = tones(ids); lent(far, wall, roof, glass); print('things.bin', pack(os.path.join(PUB, 'things.bin'), dict(walls=wp, roofs=rp), dict(wall=wall, roof=roof, glass=glass, cx=dif(f[0], 1), cz=dif(f[1], 1), cy=dif(y, 2), cr=(np.round(f[2] * 5) * 5).astype(np.uint8), ch=(np.round(f[3] * 1.5) * 4).astype(np.uint8), ck=f[4].astype(np.uint8),
        tx=i16(t[:, 0], 2), tz=i16(t[:, 1], 2), ty=i16(ty, 4), tw=i16(t[:, 2], 10), td=i16(t[:, 3], 10), th=i16(t[:, 4], 10), tyaw=np.round((t[:, 5] % np.pi) / np.pi * 255).astype(np.uint8), tk=t[:, 6].astype(np.uint8), ts=t[:, 7].astype(np.uint8))) / 1e6, 'MB', len(t), 'far houses')
if __name__ == '__main__':
    import x_far as me                                                       # so that caches made as a module and as a script are the same
    which = sys.argv[1:] or ['heights', 'map', 'bay', 'shore', 'waves', 'things']
    for w in which: t = time.time(); getattr(me, 'write_' + w)(); print(w, f'{time.time()-t:.0f}s', flush=True)
