"""Textures of the ground (run once): scans from ambientCG in raw/ground -> flat, tone-free layers; own drawings: brick, planks, wear, symbols.
Layer k: public/ground/l<k>.webp (1024 colour, every channel's mean = .3 linear) and n<k>.webp (grey, 3 x 512: normal x | normal z | height)."""
import os, subprocess, math, sys
import numpy as np, shapely
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from shapely.geometry import LineString, Point, Polygon, box
from shapely import affinity
from shapely.ops import unary_union
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = os.path.join(ROOT, 'raw', 'ground'); OUT = os.path.join(ROOT, 'public', 'ground'); os.makedirs(OUT, exist_ok=True)
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4); srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055)
def webp(a, name, q):
    p = os.path.join(SRC, '_' + name + '.png'); Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).save(p); o = os.path.join(OUT, name + '.webp')
    subprocess.run(['/opt/homebrew/bin/cwebp', '-quiet', '-q', str(q), '-m', '6', '-sharp_yuv', p, '-o', o], check=True); os.remove(p); print(name, os.path.getsize(o) // 1024, 'KB')
load = lambda n, m: np.asarray(Image.open(os.path.join(SRC, f'{n}_{m}.jpg')).convert('RGB' if m != 'Displacement' else 'L')).astype(np.float32) / 255
blur = lambda a, s: nd.gaussian_filter(a, (s, s, 0) if a.ndim == 3 else s, mode='wrap')
def layer(k, col, nx, nz, h, q=74, flat=.8, nq=70, sharp=0.):
    c = lin(col); low = blur(c, 90); c = c / (low ** flat * low.mean((0, 1)) ** (1 - flat)); c = c / c.mean((0, 1)) * .3
    if sharp: c = np.maximum(c + (c - blur(c, 1.2)) * sharp, 0)
    webp(srgb(np.clip(c, 0, 1)) * 255, f'l{k}', q)
    small = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((512, 512), Image.LANCZOS)); h = h - blur(h, 60); h = np.clip(h / (h.std() * 5 + 1e-6) + .5, 0, 1); webp(np.concatenate([small(nx), small(nz), small(h)], 1) * 255, f'n{k}', nq)
def scan(k, n, q=74, **kw):
    c, m, h = load(n, 'Color'), load(n, 'NormalGL'), load(n, 'Displacement')
    if c.shape[0] == 512: c, m, h = (np.concatenate([a, a], 0) for a in (c, m, h))
    layer(k, c, m[..., 0], 1 - m[..., 1], h, q, **kw)      # normal: x to the right, z down the picture
def bumps(h, s):  # height in pixels -> the two normal channels
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s; dz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s; l = np.sqrt(dx * dx + dz * dz + 1); return .5 - dx / l / 2, .5 - dz / l / 2
def bricks():
    """Herringbone of 20 x 10 cm pavers, period 1.6 m."""
    N = 1024; u = 64; rng = np.random.default_rng(4); idm = np.zeros((N, N), int); H = np.zeros((N, N), np.float32); yy, xx = np.mgrid[0:u * 2, 0:u * 2]
    for i in range(-2, 18):
        for j in range(-18, 18):
            for o in (0, 1):   # 90 degree herringbone: pairs along the diagonal
                x, y = (i + j * 2 + 0) , (i - j * 2)
                a = (x, y, 2, 1) if o == 0 else (x + 0, y + 1, 1, 2)
                w, d = a[2] * u, a[3] * u; X, Y = a[0] * u, a[1] * u; key = (a[0] % 16) * 40 + (a[1] % 16) * 2 + o + 1; gx, gy = np.meshgrid(np.arange(w), np.arange(d)); e = np.minimum(np.minimum(gx, w - 1 - gx), np.minimum(gy, d - 1 - gy)).astype(np.float32)
                idm[(gy + Y) % N, (gx + X) % N] = key; H[(gy + Y) % N, (gx + X) % N] = e
    r = rng.random((2000, 4)); wob = blur(rng.standard_normal((N, N)).astype(np.float32), 3) * 14; f = np.clip((H + wob * .5 - 2.2) / 3.5, 0, 1); body = np.stack([r[idm, 0]] * 3, -1)
    a, b, dk = np.array([.36, .125, .085]), np.array([.27, .085, .06]), np.array([.2, .095, .08]); c = a + (b - a) * body; c = np.where(r[idm, 1][..., None] > .82, dk + .03 * body, c); g = load('Asphalt031', 'Color')[..., 0]; g = g / g.mean(); c = c * (.55 + .45 * g[..., None]) * (1 + .25 * (blur(rng.standard_normal((N, N)).astype(np.float32), 9) * 16)[..., None])
    mortar = np.array([.2, .185, .165]) * (.6 + .4 * g[..., None]); c = mortar + (c - mortar) * f[..., None]; h = f * 1.0 + g * .12 + r[idm, 2] * .25; nx, nz = bumps(blur(h.astype(np.float32), .9), 1.6); layer(6, srgb(np.clip(c, 0, 1)), nx, nz, h.astype(np.float32), 76, flat=.0)
def planks():
    """Weathered deck boards, 14 cm wide with gaps; boards run along x. Period 1.96 m."""
    N = 1024; src = load('Planks023A', 'Color'); rng = np.random.default_rng(2); out = np.zeros((N, N, 3), np.float32); h = np.zeros((N, N), np.float32); n = 14; e = np.round(np.linspace(0, N, n + 1)).astype(int); g = src.mean(-1); g = g / blur(g, 20)
    for k in range(n):
        a, b = e[k], e[k + 1]; w = b - a; o = rng.integers(N); s = rng.integers(N - w); strip = np.roll(g[s:s + w], o, 1); end = rng.integers(N); tone = rng.uniform(.8, 1.15); warm = rng.uniform(-.03, .03)
        d = np.minimum(np.arange(w), w - 1 - np.arange(w))[:, None].astype(np.float32); x = np.abs((np.arange(N) - end + N // 2) % N - N // 2)[None, :].astype(np.float32); f = np.clip((np.minimum(d, x + 1) - 2.6) / 3, 0, 1); body = strip ** 1.7 * tone
        for nail in (-22, 22, N // 2 - 22, N // 2 + 22):
            for ny in (int(w * .25), int(w * .75)): xx = (end + nail) % N; yy = np.hypot(np.arange(w)[:, None] - ny, np.minimum(np.abs(np.arange(N) - xx), N - np.abs(np.arange(N) - xx))[None, :]); body = body * (1 - .55 * np.clip(3.4 - yy, 0, 1)) * (1 - .12 * np.exp(-(yy / 9) ** 2))
        col = np.array([.30 + warm, .275, .24 - warm]) * body[..., None]; out[a:b] = np.array([.02, .018, .016]) + (col - np.array([.02, .018, .016])) * f[..., None]; h[a:b] = f + strip * .3 + rng.uniform(0, .15)
    nx, nz = bumps(blur(h, .8), 1.5); layer(8, srgb(np.clip(out, 0, 1)), nx, nz, h, 74, flat=0.)
def wear():
    """Four grey pictures side by side, 18 x 18 m each, x along the street: tarred cracks | cuts and patches (grey = none) | spots | crazing."""
    N, S = 1024, 3; rng = np.random.default_rng(9); M = 18; px = N * S / M
    def draw(f, bg=0): im = Image.new('L', (N * S, N * S), bg); d = ImageDraw.Draw(im); f(d); return np.asarray(im.resize((N, N), Image.BOX)).astype(np.float32)
    def lines(d):
        def worm(x, y, a, n, w, step=.16, turn=.55):
            pts = [(x, y)]; aim = a
            for _ in range(n): a = aim + rng.normal(0, turn) + (a - aim) * .35; x += math.cos(a) * step; y += math.sin(a) * step; pts.append((x, y))
            for ox in (-M, 0, M):
                for oy in (-M, 0, M): d.line([((p + ox) * px, (q + oy) * px) for p, q in pts], fill=255, width=max(1, int(w * px)), joint='curve')
        for _ in range(4): worm(rng.uniform(0, M), rng.uniform(0, M), rng.choice([0, math.pi]) + rng.normal(0, .06), rng.integers(20, 75), rng.uniform(.022, .042))
        for _ in range(5): worm(rng.uniform(0, M), rng.uniform(0, M), math.pi / 2 + rng.normal(0, .12), rng.integers(8, 34), rng.uniform(.022, .038))
        for _ in range(4): worm(rng.uniform(0, M), rng.uniform(0, M), rng.uniform(0, 6.28), rng.integers(4, 14), rng.uniform(.02, .034), turn=.8)
    def cuts(d):
        def rect(x, y, w, h, v):
            for ox in (-M, 0, M):
                for oy in (-M, 0, M): d.rectangle([(x + ox) * px, (y + oy) * px, (x + w + ox) * px, (y + h + oy) * px], fill=v)
        for _ in range(3): rect(rng.uniform(0, M), rng.uniform(0, M), rng.uniform(6, 13), rng.uniform(.6, 1.1), int(rng.choice([70, 84, 165])))
        for _ in range(3): rect(rng.uniform(0, M), rng.uniform(0, M), rng.uniform(.6, .9), rng.uniform(3, 6), int(rng.choice([72, 90, 160])))
        for _ in range(7): rect(rng.uniform(0, M), rng.uniform(0, M), rng.uniform(.9, 2.6), rng.uniform(.8, 1.8), int(rng.choice([62, 80, 95, 160, 170])))
    def spots(d):
        for _ in range(300):
            x, y, r = rng.uniform(0, M), rng.uniform(0, M), rng.exponential(.05) + .015; v = int(rng.uniform(60, 255))
            if r > .12: continue
            for ox in (-M, 0, M):
                for oy in (-M, 0, M): d.ellipse([(x + ox - r * rng.uniform(.7, 1.2)) * px, (y + oy - r) * px, (x + ox + r) * px, (y + oy + r * rng.uniform(.7, 1.2)) * px], fill=v)
    big = np.zeros((N, N), np.float32); yy, xx = np.mgrid[0:N, 0:N]
    for _ in range(16):
        cx, cy, r = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(7, 26); dx = np.minimum(np.abs(xx - cx), N - np.abs(xx - cx)); dy = np.minimum(np.abs(yy - cy), N - np.abs(yy - cy)); big = np.maximum(big, rng.uniform(.35, .9) * np.exp(-((dx * dx + dy * dy) / r ** 2)))
    n = blur(rng.standard_normal((N, N)).astype(np.float32), 5); n /= n.std(); big *= np.clip(.8 + .4 * n, 0, 1.4)
    p = rng.uniform(0, N, (6800, 2)); from_ = np.concatenate([p + (a, b) for a in (-N, 0, N) for b in (-N, 0, N)]); from scipy.spatial import cKDTree; m = np.all((from_ > -40) & (from_ < N + 40), 1); q = np.stack([xx.ravel(), yy.ravel()], 1) + np.stack([blur(rng.standard_normal((N, N)).astype(np.float32), 3).ravel() * 20, blur(rng.standard_normal((N, N)).astype(np.float32), 3).ravel() * 20], 1); dd, _ = cKDTree(from_[m]).query(q, k=2); craze = np.clip(1.1 - (dd[:, 1] - dd[:, 0]) * .8, 0, 1).reshape(N, N); z = blur(rng.standard_normal((N, N)).astype(np.float32), 40); z /= z.std(); craze *= np.clip((z - .55) * 1.4, 0, 1)
    g = draw(cuts, 128); edge = np.hypot(nd.sobel(g, 0, mode='wrap'), nd.sobel(g, 1, mode='wrap')); g = blur(g, .6) - np.clip(edge, 0, 60) * .5
    webp(np.concatenate([np.concatenate([blur(draw(lines), .5), g], 1), np.concatenate([np.maximum(draw(spots) * .8, big * 255), craze * 255], 1)], 0), 'wear', 72)

# --- symbols: 8 x 4 cells of 256 px, one grey channel; paint = coverage, iron = height (0 outside)
W = .92
GL = {'S': [[(4, 5), (3.4, 6), (.6, 6), (0, 5.2), (0, 4), (.6, 3.3), (3.4, 2.7), (4, 2), (4, .8), (3.4, 0), (.6, 0), (0, 1)]], 'T': [[(-.2, 6), (4.2, 6)], [(2, 6), (2, -.4)]], 'O': [[(.7, 0), (0, .8), (0, 5.2), (.7, 6), (3.3, 6), (4, 5.2), (4, .8), (3.3, 0), (.7, 0), (0, .8)]], 'P': [[(0, -.4), (0, 6), (3.3, 6), (4, 5.3), (4, 3.6), (3.3, 2.9), (0, 2.9)]], 'N': [[(0, -.4), (0, 6.4)], [(0, 6), (4, 0)], [(4, -.4), (4, 6.4)]], 'L': [[(0, 6.4), (0, 0), (4.2, 0)]], 'Y': [[(0, 6.4), (2, 3), (4, 6.4)], [(2, 3), (2, -.4)]],
      'B': [[(0, 0), (0, 6), (3.2, 6), (3.8, 5.4), (3.8, 3.8), (3.2, 3.2), (0, 3.2)], [(3.2, 3.2), (4, 2.5), (4, .7), (3.3, 0), (-.4, 0)]], 'U': [[(0, 6.4), (0, .8), (.7, 0), (3.3, 0), (4, .8), (4, 6.4)]], 'A': [[(0, -.4), (0, 4.6), (1.2, 6), (2.8, 6), (4, 4.6), (4, -.4)], [(0, 2.4), (4, 2.4)]], 'X': [[(0, -.4), (4, 6.4)], [(4, -.4), (0, 6.4)]], 'I': [[(2, -.4), (2, 6.4)]], 'W': [[(-.3, 6.4), (.7, 0), (2, 4.4), (3.3, 0), (4.3, 6.4)]], 'C': [[(4, 4.9), (3.4, 6), (.7, 6), (0, 5.2), (0, .8), (.7, 0), (3.4, 0), (4, 1.1)]], 'H': [[(0, -.4), (0, 6.4)], [(4, -.4), (4, 6.4)], [(0, 3.1), (4, 3.1)]], 'G': [[(4, 4.9), (3.4, 6), (.7, 6), (0, 5.2), (0, .8), (.7, 0), (3.4, 0), (4, .8), (4, 2.9), (2.2, 2.9)]], 'K': [[(0, -.4), (0, 6.4)], [(4, 6.4), (.2, 2.8)], [(1.4, 3.9), (4.1, -.4)]], 'E': [[(4, 6), (0, 6), (0, 0), (4.1, 0)], [(0, 3.1), (3.2, 3.1)]], 'R': [[(0, -.4), (0, 6), (3.3, 6), (4, 5.3), (4, 3.7), (3.3, 3), (0, 3)], [(2.2, 3), (4.1, -.4)]]}
def word(s):
    g = []; x = 0
    for ch in s: w = 4 if ch != 'I' else 2; g += [affinity.translate(LineString(l).buffer(W / 2, cap_style='flat', join_style='mitre', mitre_limit=2), x - (1 if ch == 'I' else 0)) for l in GL[ch]]; x += w + 1.75
    return unary_union(g)
def arrow(kind):
    """One lane arrow, 8 units tall."""
    st = [LineString([(0, 0), (0, 6)]).buffer(.28, cap_style='flat'), Polygon([(-1.05, 5.7), (1.05, 5.7), (0, 8.6)])]; turn = lambda s: [LineString([(0, 0), (0, 3.6), (s * .35, 4.5), (s * 1.1, 4.9), (s * 1.7, 4.95)]).buffer(.28, cap_style='flat', join_style='round'), Polygon([(s * 1.55, 3.9), (s * 1.55, 6.0), (s * 3.1, 4.95)])]
    return unary_union({'s': st, 'l': turn(-1), 'r': turn(1), 'sl': st + turn(-1), 'sr': st + turn(1), 'lr': turn(-1) + turn(1)}[kind])
def bike():
    ring = lambda x, y, r, w=.16: Point(x, y).buffer(r + w / 2, 24).difference(Point(x, y).buffer(r - w / 2, 24)); L = lambda *p, w=.17: LineString(p).buffer(w / 2, join_style='round')
    f = [ring(-1.25, 0, .82), ring(1.25, 0, .82), L((-1.25, 0), (-.55, 1.35), (.75, 1.35), (0, 0), (-1.25, 0)), L((-.7, 1.62), (-.55, 1.35), (0, 0)), L((-1.0, 1.68), (-.42, 1.68), w=.2), L((1.25, 0), (.68, 1.75), (1.15, 1.86))]
    rider = [L((-.62, 2.0), (.05, 3.25), w=.62), L((.02, 3.2), (.72, 2.5), (1.08, 2.0), w=.27), L((-.6, 2.02), (.42, 1.55), (.05, .3), (.4, .22), w=.32), Point(.52, 3.95).buffer(.42), Polygon([(-.02, 4.02), (.98, 3.98), (1.12, 4.06), (.86, 4.5), (.36, 4.55), (.05, 4.35)])]
    return unary_union(f + rider)
chev = lambda y: Polygon([(-1.55, y - 1.0), (0, y), (1.55, y - 1.0), (1.55, y - .42), (0, y + .62), (-1.55, y - .42)])
def symbols():
    C, S = 256, 4; sheet = np.zeros((1024, 2048), np.float32); yy, xx = np.mgrid[0:C * S, 0:C * S]; X = (xx + .5) / (C * S) * 2 - 1; Z = 1 - (yy + .5) / (C * S) * 2; R = np.hypot(X, Z)
    def paint(k, g, pad=.055):      # fills the cell; the prim says how big it is on the road
        x0, y0, x1, y1 = g.bounds; f = lambda c: ((c[:, 0] - x0) / (x1 - x0) * (1 - 2 * pad) + pad) * C * S; h = lambda c: (1 - ((c[:, 1] - y0) / (y1 - y0) * (1 - 2 * pad) + pad)) * C * S; im = Image.new('L', (C * S, C * S)); d = ImageDraw.Draw(im)
        for p in getattr(g, 'geoms', [g]):
            for ring, v in [(p.exterior, 255)] + [(r, 0) for r in p.interiors]: c = np.asarray(ring.coords); d.polygon(list(zip(f(c), h(c))), fill=v)
        put(k, np.asarray(im).astype(np.float32) / 255); print(k, 'aspect', round((x1 - x0) / (y1 - y0), 2))
    def put(k, a): a = nd.gaussian_filter(a.astype(np.float32), S * .8); sheet[k // 8 * C:(k // 8 + 1) * C, k % 8 * C:(k % 8 + 1) * C] = a.reshape(C, S, C, S).mean((1, 3))
    paint(0, bike()); paint(1, unary_union([affinity.translate(bike(), 0, 0), chev(6.3), chev(7.8)]))
    for k, a in enumerate(('s', 'l', 'r', 'sl', 'sr', 'lr')): paint(2 + k, arrow(a))
    for k, w in enumerate(('STOP', 'ONLY', 'BUS', 'TAXI', 'SLOW', 'SCHOOL', 'XING', 'KEEP')): paint(8 + k, word(w))
    st = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1); disc = st(.93, .915, R)
    def iron(k, m, h): put(k, m * (.22 + .78 * np.clip(h, 0, 1)))
    ang = np.arctan2(Z, X); rim = np.maximum(st(.80, .815, R) * st(.885, .87, R), 0); cell = lambda p, s: np.abs(((p * s) % 1) - .5) * 2
    iron(16, disc, np.maximum(rim, st(.45, .6, np.minimum(cell(X, 7), 1)) * st(.45, .6, cell(Z, 7)) * st(.78, .765, R)) * (1 - st(.1, .08, np.hypot(X - .5, Z)) ) )                       # studded lid
    iron(17, disc, np.maximum(rim, np.maximum(st(.3, .2, np.abs(np.sin(ang * 8))) * st(.25, .27, R), st(.05, .04, np.abs((R * 5) % 1 - .5) / 2)) * st(.78, .765, R)))      # spokes and rings
    sq = np.maximum(np.abs(X), np.abs(Z)); full = st(.96, .945, sq)
    iron(18, full, np.maximum(st(.84, .86, sq), np.maximum(st(.32, .42, cell(X, 5.5)), st(.86, .9, cell(Z, 1.5)))))                             # storm grate: bars and dark holes
    iron(19, full, .72 - .4 * st(.80, .82, sq) * st(.88, .86, sq) - .5 * st(.13, .11, np.hypot(X - .55, Z)) + .1 * np.sin(X * 60))               # meter lid
    dia = np.maximum(st(.25, .1, np.hypot((((X + Z) * 6) % 1 - .5) * 1.0, (((X - Z) * 6) % 1 - .5) * 3.2)), st(.25, .1, np.hypot((((X + Z) * 6 + .5) % 1 - .5) * 3.2, (((X - Z) * 6 + .5) % 1 - .5) * 1.0))); iron(20, full, np.maximum(.35 + .65 * dia, 0) * (1 - st(.5, .52, cell(X, .5) * 0 + np.abs(X) * 0)))   # chequer plate
    iron(21, disc, np.maximum(rim, .35 + .65 * st(.5, .4, np.abs(Z) * 2) * st(.6, .5, np.abs(X))))                                                 # valve cover
    paint(22, unary_union([LineString([(-3, -.6), (-1, .2), (1, -.1), (3.2, .5)]).buffer(.16), LineString([(2.3, 1.1), (3.2, .5), (2.5, -.4)]).buffer(.16), LineString([(-1.6, 1), (-1.9, 2.1)]).buffer(.14), LineString([(-1.2, 1.0), (-.6, 1.9), (-1.3, 2.1)]).buffer(.14)]), .1)  # a sprayed utility arrow
    paint(23, unary_union([box(-.5, -.075, .5, .075), box(-.075, -.6, .075, 0)]))                                                                # corner of two parking stalls
    webp(sheet * 255, 'marks', 82)
if __name__ == '__main__':
    only = sys.argv[1:] or ['scans', 'bricks', 'planks', 'wear', 'symbols']
    if 'scans' in only: scan(0, 'Asphalt031', 66, nq=60); scan(1, 'Concrete034', 80, nq=70); scan(2, 'Grass004', 62, nq=50); scan(3, 'Ground023', 66, nq=60); scan(4, 'Ground054', 60, nq=62); scan(5, 'Ground079S', 64, nq=60); scan(7, 'PavingStones070', 70, flat=.6)
    for n in ('bricks', 'planks', 'wear', 'symbols'):
        if n in only: globals()[n]()
    print('all', sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) / 1e6, 'MB')
