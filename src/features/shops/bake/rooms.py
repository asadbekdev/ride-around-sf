"""Draws the insides of the shops: for each kind of room a picture of the back wall, one of what stands in the middle and one of what stands in the window, all straight on (6 m wide).
   /Applications/Blender.app/Contents/MacOS/Blender -b --python src/features/shops/bake/rooms.py -- <out dir> [room ...]"""
import bpy, sys, math, random, os
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]; WANT = A[1:]; os.makedirs(OUT, exist_ok=True)
R = random.Random(1)
def lin(c): return tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c)
def hx(h): return ((h >> 16) / 255, (h >> 8 & 255) / 255, (h & 255) / 255)
parts = {}
def add(vs, fs, col, rough=.6, em=0., metal=0., smooth=False):
    k = (col if isinstance(col, tuple) else hx(col), round(rough, 2), round(em, 2), metal); p = parts.setdefault(k, [[], [], []]); o = len(p[0]); p[0].extend(vs); p[1].extend([tuple(i + o for i in f) for f in fs]); p[2].extend([smooth] * len(fs))
def box(cx, cy, cz, sx, sy, sz, col, rot=0, **k):
    c, s = math.cos(rot), math.sin(rot); v = []
    for X, Y, Z in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)): x, y = X * sx / 2, Y * sy / 2; v.append((cx + x * c - y * s, cy + x * s + y * c, cz + Z * sz / 2))
    add(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], col, **k)
def lathe(cx, cy, cz, prof, col, n=14, sx=1, sy=1, axis='z', **k):
    v = []; f = []
    for r, h in prof:
        for a in range(n): t = a / n * math.tau; p = (r * math.cos(t) * sx, r * math.sin(t) * sy, h); p = p if axis == 'z' else (p[2], p[1], p[0]) if axis == 'x' else (p[0], p[2], p[1]); v.append((cx + p[0], cy + p[1], cz + p[2]))
    for i in range(len(prof) - 1):
        for a in range(n): b = (a + 1) % n; f.append((i * n + a, i * n + b, (i + 1) * n + b, (i + 1) * n + a))
    f.append(tuple(range(n))[::-1]); f.append(tuple((len(prof) - 1) * n + a for a in range(n))); add(v, f, col, smooth=True, **k)
def cyl(cx, cy, cz, r, h, col, axis='z', n=16, **k): lathe(cx, cy, cz, [(r, 0), (r, h)], col, n=n, axis=axis, **k)
def ball(cx, cy, cz, rx, col, ry=None, rz=None, n=12, **k): ry = ry or rx; rz = rz or rx; lathe(cx, cy, cz, [(max(.001, math.sin(t / 8 * math.pi)) * rx, -math.cos(t / 8 * math.pi) * rz) for t in range(9)], col, n=n, sy=ry / rx, **k)
def rod(a, b, r, col, n=8, **k):
    a, b = np.array(a, float), np.array(b, float); d = b - a; l = np.linalg.norm(d); d /= l; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); v = [tuple(p + (u * math.cos(t / n * math.tau) + w * math.sin(t / n * math.tau)) * r) for p in (a, b) for t in range(n)]; add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], col, smooth=True, **k)
def ring(cx, cy, cz, r, t, col, n=28, m=8, axis='y', **k):
    v = []; f = []
    for i in range(n):
        a = i / n * math.tau
        for j in range(m): b = j / m * math.tau; q = r + t * math.cos(b); p = (q * math.cos(a), t * math.sin(b), q * math.sin(a)); v.append((cx + p[0], cy + p[1], cz + p[2]) if axis == 'y' else (cx + p[0], cy + p[2], cz + p[1]))
    for i in range(n):
        for j in range(m): f.append((i * m + j, i * m + (j + 1) % m, (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j))
    add(v, f, col, smooth=True, **k)
# ---- things
WOOD, DARK, STEEL, BRASS, CREAM, INK = 0x9a6a3c, 0x3c2a1e, 0x9da2a5, 0xb98d3f, 0xe9dfc8, 0x23262a
GOODS = [0xc8473a, 0xe0a030, 0x3f7f5a, 0x2f5f94, 0xe8dcc0, 0x8a4a6a, 0x6aa0a8, 0xd9703a, 0xf0e8d8, 0x4a4a50, 0xb8b04a, 0xe39aa0]
FRUIT = [0xe07a1e, 0xc4302b, 0xe8c234, 0x6f9a35, 0x7a3b57, 0xdf9a3b, 0x9dbb4a]
def pick(l): return R.choice(l)
def wall(col, wain=None, wh=1.0, d=.0): box(3, .3, 1.5, 6.4, .4, 3.2, col, rough=.85); wain is not None and box(3, .06, wh / 2, 6.4, .1, wh, wain, rough=.6)
def tiles(z0, z1, col, s=.15, grout=0xcfc8bb):
    box(3, .08, (z0 + z1) / 2, 6.4, .06, z1 - z0, grout); n = int((z1 - z0) / (s / 2))
    for j in range(n):
        for i in range(int(6 / s) + 2): q = .94 + R.random() * .12; c = hx(col); box((i + (j % 2) * .5) * s - s / 2, .045, z0 + (j + .5) * s / 2, s - .012, .03, s / 2 - .012, tuple(min(1, round(v * q, 2)) for v in c), rough=.25)
def bottle(x, y, z, h=.3, r=.038, col=None, n=10): lathe(x, y, z, [(r * .9, 0), (r, .02), (r, h * .55), (r * .35, h * .74), (r * .32, h * .97), (r * .4, h)], col if col is not None else pick([0x2f5a34, 0x6b3a18, 0xb8752a, 0xcfd8d2, 0x1e2a22, 0x8a1f1f, 0xc9a24a, 0x3a6a8a]), n=n, rough=.15); R.random() < .8 and lathe(x, y, z + h * .15, [(r * 1.03, 0), (r * 1.03, h * .28)], pick([0xf0e6d0, 0xd8c08a, 0x222222, 0xb04030]), n=n)
def shelf(x0, x1, z, y=-.12, d=.28, col=WOOD, t=.03): box((x0 + x1) / 2, y, z - t / 2, x1 - x0, d, t, col)
def pack(x0, x1, z, y=-.12, hmin=.1, hmax=.26, cols=GOODS, wmin=.06, wmax=.16):
    x = x0 + .01
    while x < x1 - wmin:
        w = min(R.uniform(wmin, wmax), x1 - x); h = R.uniform(hmin, hmax); c = pick(cols); t = R.random(); n = R.randint(1, 3)
        for _ in range(n):
            if x + w > x1: break
            if t < .6: box(x + w / 2, y, z + h / 2, w * .93, .14, h, c); R.random() < .7 and box(x + w / 2, y - .072, z + h * .55, w * .6, .004, h * .3, pick([0xf3ead6, 0xffffff, 0xe8c040, 0x222222]))
            elif t < .8: cyl(x + w / 2, y, z, w * .45, h * .8, c, n=12); cyl(x + w / 2, y, z + h * .2, w * .455, h * .35, pick([0xf3ead6, 0xe8d8a0]), n=12)
            else: lathe(x + w / 2, y, z, [(w * .42, 0), (w * .42, h * .7), (w * .3, h * .85), (w * .3, h)], c, n=12, rough=.2)
            x += w
def books(x0, x1, z, y=-.12, h=.24, lean=True):
    x = x0
    while x < x1 - .02:
        w = R.uniform(.018, .05); H = h * R.uniform(.7, 1.0); c = pick([0x7a2a24, 0x2c4a5e, 0xc9a86a, 0x3d5a3a, 0xe2d8c0, 0x8a6a4a, 0x22262c, 0xb86a3a, 0x5a4a6a, 0xa8b0a0, 0xd8b040, 0x9a3a4a]); box(x + w / 2, y, z + H / 2, w * .94, .17, H, c); R.random() < .6 and box(x + w / 2, y - .086, z + H * R.uniform(.5, .8), w * .7, .003, H * .1, 0xe6d29a); x += w
        if R.random() < .05: x += .06
def lamp(x, z=2.1, y=-1.5, col=0x2f3a36, r=.19, glow=6.): rod((x, y, z + .2), (x, y, 3.05), .008, INK); lathe(x, y, z, [(r, 0), (r * .92, .03), (r * .35, .16), (r * .2, .22)], col, n=20, rough=.4); ball(x, y, z + .02, .07, 0xffdfa8, em=glow)
def globe(x, z=2.2, y=-1.5, r=.14, col=0xffe6bd, glow=2.6): rod((x, y, z + r), (x, y, 3.05), .007, INK); ball(x, y, z, r, col, em=glow)
def chair(x, y, col=DARK, back=1, seat=None):
    for dx in (-.18, .18): rod((x + dx, y - .18, 0), (x + dx * .95, y - .16, .45), .016, col); rod((x + dx, y + .18, 0), (x + dx * .95, y + .2, .86 if back else .45), .016, col)
    box(x, y, .46, .42, .42, .035, seat or col); back and [box(x, y + .2, .62 + i * .1, .36, .02, .045, col) for i in range(3)]
def stool(x, y, h=.72, col=STEEL, seat=DARK): [rod((x + .16 * math.cos(a), y + .16 * math.sin(a), 0), (x + .08 * math.cos(a), y + .08 * math.sin(a), h), .013, col) for a in (0.6, 2.2, 3.7, 5.3)]; ring(x, y, h * .35, .14, .01, col, axis='z'); cyl(x, y, h, .17, .05, seat, n=20)
def table(x, y, w=.75, h=.74, top=WOOD, leg=INK, cloth=None):
    if cloth: lathe(x, y, h - .32, [(w * .6, 0), (w * .52, .3), (w * .5, .32)], cloth, n=20, rough=.9)
    else: cyl(x, y, h, w / 2, .035, top, n=28)
    cyl(x, y, 0, .035, h, leg); cyl(x, y, 0, .2, .03, leg, n=20)
def cup(x, y, z, col=0xf2ede2, s=1.): lathe(x, y, z, [(.025 * s, 0), (.04 * s, .03 * s), (.045 * s, .08 * s)], col, n=12, rough=.3)
def glass(x, y, z): lathe(x, y, z, [(.03, 0), (.005, .01), (.005, .08), (.035, .12), (.032, .18)], 0xdfe8e8, n=12, rough=.05)
def plant(x, y, z, s=.5, col=None, pot=0xb8683f, n=36, spread=.6):
    lathe(x, y, z, [(.09 * s * 1.6, 0), (.13 * s * 1.6, .2 * s)], pot, n=16)
    for _ in range(n):
        a = R.uniform(0, math.tau); e = R.uniform(.25, 1.35); l = R.uniform(.5, 1) * s; d = np.array((math.cos(a) * math.cos(e) * spread * 1.4, math.sin(a) * math.cos(e) * spread, math.sin(e))); p = np.array((x, y, z + .2 * s)); q = p + d * l; m = p + d * l * .55 + np.array((0, 0, .1 * s)); u = np.cross(d, (0, 0, 1)); u = u / (np.linalg.norm(u) + 1e-6) * .07 * s
        c = hx(col or pick([0x3d6b35, 0x4f7f3c, 0x2f5a32, 0x6a8f45])); add([tuple(p), tuple(m - u), tuple(q), tuple(m + u)], [(0, 1, 2, 3)], c, rough=.5)
def frame(x, z, w, h, pic, y=-.0, col=INK): box(x, y + .06, z, w, .05, h, col); box(x, y + .03, z, w - .06, .03, h - .06, pic, rough=.7)
def scribble(x, z, w, h, col=0xf0ebe0, y=.0, rows=None, big=True):
    rows = rows or int(h / .07); z0 = z + h / 2
    if big: box(x, y, z0 - .06, w * .5, .004, .05, col); z0 -= .1; rows -= 1
    for i in range(rows): q = z0 - .05 - i * (h - .16) / max(rows, 1); a = R.uniform(.35, .62) * w; box(x - w * .43 + a / 2, y, q, a, .004, .018, col); box(x + w * .38, y, q, w * .1, .004, .018, col)
def menu(x, z, w=.9, h=.7, col=0x24282a, ink=0xf0ebe0): box(x, .05, z, w, .05, h, WOOD); box(x, .03, z, w - .06, .05, h - .06, col); scribble(x, z, w - .12, h - .1, ink, y=.0)
def counter(x0, x1, y=-1.4, h=1.02, front=WOOD, top=0xd9d2c4, d=.6, lines=True):
    box((x0 + x1) / 2, y, h / 2, x1 - x0, d, h, front); box((x0 + x1) / 2, y, h + .02, x1 - x0 + .08, d + .08, .05, top, rough=.3); n = int((x1 - x0) / .3)
    if lines: [box(x0 + (i + .5) * (x1 - x0) / n, y - d / 2 - .006, h * .5, .012, .012, h * .86, tuple(v * .6 for v in hx(front))) for i in range(n)]
def case(x0, x1, y=-1.5, z=.95, h=.42, fill='pastry'):
    m = (x0 + x1) / 2; box(m, y, z + h, x1 - x0, .5, .025, STEEL, rough=.2); box(m, y, z + h * .5, x1 - x0, .4, .012, 0xe8efef); [box(q, y, z + h / 2, .02, .5, h, STEEL) for q in (x0, x1)]; box(m, y + .22, z + h / 2, x1 - x0, .01, h, 0xf6ead2, em=.5)
    for lv in (z + .01, z + h * .5 + .01):
        q = x0 + .08
        while q < x1 - .08: bake_item(q, y - .1, lv); q += R.uniform(.09, .15)
def bake_item(x, y, z, k=None):
    k = k or pick('croissant bun cake tart cookie loaf'.split()); c = pick([0xb8752e, 0xc98a3c, 0xa5622a, 0xd9a55a])
    if k == 'croissant': [ball(x + (i - 2) * .025, y, z + .025 + .01 * (2 - abs(i - 2)), .024 + .006 * (2 - abs(i - 2)), c) for i in range(5)]
    elif k == 'bun': ball(x, y, z + .03, .05, c, rz=.035)
    elif k == 'cake': cyl(x, y, z, .06, .08, pick([0xf2e6d0, 0x5a3420, 0xe8b0b0, 0xf0d890]), n=18); ball(x, y, z + .09, .014, 0xc0282a)
    elif k == 'tart': lathe(x, y, z, [(.035, 0), (.05, .03)], c); cyl(x, y, z + .025, .043, .01, pick([0xe0b030, 0xb02a30, 0x7a3050]))
    elif k == 'cookie': [cyl(x + R.uniform(-.01, .01), y, z + i * .014, .04, .012, c) for i in range(4)]
    else: ball(x, y, z + .045, .085, c, ry=.05, rz=.05); [box(x + (i - 1) * .04, y - .02, z + .092, .012, .05, .006, 0xe8c890) for i in range(3)]
def garment(x, y, z, w=.42, l=.8, col=None):
    c = hx(col) if isinstance(col, int) else col or hx(pick([0x2c4a6a, 0xc06a50, 0xe6dcc8, 0x6a7a52, 0x33302e, 0xa03a42, 0xd8a850, 0x8a9aa8, 0xc8b0c0])); v = []; f = []
    prof = [(w * .16, 0), (w * .5, -.07), (w * .46, -.3 * l), (w * .5, -l)]
    for hw, dz in prof: v += [(x - hw, y, z + dz), (x - hw * .4, y - .05, z + dz), (x + hw * .4, y - .05, z + dz), (x + hw, y, z + dz)]
    for i in range(3): f += [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for j in range(3)]
    add(v, f, c, rough=.9, smooth=True); ring(x, y, z + .05, .03, .004, STEEL, n=12, m=5)
def rail(x0, x1, z=1.75, y=-.25, stand=False, step=.075):
    rod((x0, y, z), (x1, y, z), .014, STEEL, metal=1.); stand and [rod((q, y, 0), (q, y, z), .016, STEEL, metal=1.) for q in (x0, x1)]; x = x0 + .06
    while x < x1: c = pick([0x2c4a6a, 0xc06a50, 0xe6dcc8, 0x6a7a52, 0x33302e, 0xa03a42, 0xd8a850, 0x8a9aa8]); l = R.uniform(.6, 1.05); box(x, y, z - .08 - l / 2, step * .75, .4, l, c, rough=.9, rot=R.uniform(-.25, .25)); x += step * R.uniform(.8, 1.4)
def dress(x, y, z0=0, col=None, kind=0):
    c = col or pick([0xa8323a, 0x2f4f6f, 0xe0d0b0, 0x4f6a48, 0xd8944a, 0x2b2b30, 0xb98ab0]); rod((x, y, z0), (x, y, z0 + .95), .015, INK); cyl(x, y, z0, .15, .02, INK); t = z0 + .95
    if kind == 0: lathe(x, y, t - .55, [(.36, 0), (.2, .42), (.15, .6), (.19, .82), (.2, .95), (.07, 1.05)], c, n=20, sy=.6, rough=.9)
    else: lathe(x, y, t, [(.17, 0), (.155, .12), (.19, .32), (.21, .45), (.07, .55)], c, n=20, sy=.6, rough=.9); lathe(x, y, t - .8, [(.15, 0), (.17, .82)], pick([0x2c3440, 0x5a4a3a, 0x3a4a5a]), n=20, sy=.6, rough=.9); [rod((x + s * .2, y, t + .42), (x + s * .26, y - .03, t + .02), .045, c, rough=.9) for s in (-1, 1)]
    lathe(x, y, t + (.5 if kind == 0 else .55), [(.045, 0), (.04, .08), (.05, .1), (.02, .13)], 0xd8c8a8, n=12)
def washer(x, y, z, s=.72, col=0xe4e6e4, drum=None):
    box(x, y, z + s * .55, s, .6, s * 1.08, col, rough=.3); ring(x, y - .31, z + s * .5, s * .29, .035, STEEL, metal=1., rough=.25); cyl(x, y - .31, z + s * .5, s * .27, .02, 0x1c2430, axis='y', n=28, rough=.08); box(x, y - .305, z + s * .98, s * .9, .02, s * .13, 0x3a4a5a); [cyl(x - s * .3 + i * .09, y - .32, z + s * .98, .02, .02, 0xf0f0f0, axis='y', n=10) for i in range(3)]; box(x + s * .3, y - .32, z + s * .98, .14, .01, .05, 0x7fe0a0, em=1.5)
    if drum: [ball(x + R.uniform(-.12, .12), y - .32, z + s * .5 + R.uniform(-.14, -.02), .07, c, ry=.02) for c in drum]
def flowers(x, y, z, s=.3, col=None, n=16, bucket=0x9aa3a5):
    lathe(x, y, z, [(.09, 0), (.13, .26)], bucket, n=16, metal=.6, rough=.4); c = col or pick([0xd8405a, 0xf0c030, 0xf4ece0, 0xe88ab0, 0x8a5ab0, 0xe8702a, 0xc02838])
    for _ in range(n):
        a = R.uniform(0, math.tau); r = R.uniform(0, s * .75); h = z + .3 + R.uniform(.12, s + .15); p = (x + math.cos(a) * r, y + math.sin(a) * r * .5 - .02, h); rod((x + math.cos(a) * .05, y, z + .2), p, .005, 0x4a7a3a, n=5); ball(p[0], p[1], p[2], R.uniform(.03, .055), c if R.random() < .85 else 0xf4ece0, n=8, rough=.8)
        if R.random() < .7: q = (p[0] + R.uniform(-.08, .08), p[1] - .02, h - R.uniform(.05, .15)); add([(q[0], q[1], q[2]), (q[0] + .04, q[1], q[2] + .03), (q[0] + .09, q[1], q[2] + .01), (q[0] + .04, q[1], q[2] - .02)], [(0, 1, 2, 3)], hx(pick([0x3d6b35, 0x5a8a45])))
def bike(x, y, z=0, s=1., col=0x2f6a5a):
    a, b = (x - .5 * s, z + .34 * s), (x + .52 * s, z + .34 * s); [ring(c[0], y, c[1], .32 * s, .017 * s, INK) or ring(c[0], y, c[1], .3 * s, .008 * s, STEEL) or [rod((c[0], y, c[1]), (c[0] + .3 * s * math.cos(t), y, c[1] + .3 * s * math.sin(t)), .002, STEEL, n=4) for t in np.linspace(0, math.tau, 16, endpoint=False)] for c in (a, b)]
    bb = (x - .08 * s, z + .3 * s); seat = (x - .2 * s, z + .82 * s); head = (x + .37 * s, z + .82 * s); P = lambda p: (p[0], y, p[1]); [rod(P(p), P(q), .016 * s, col, rough=.3) for p, q in ((a, bb), (a, seat), (bb, seat), (bb, head), (seat, head))]; rod(P(b), P((head[0] + .02, head[1] + .06)), .013 * s, col); rod(P(seat), P((seat[0] - .02 * s, seat[1] + .1 * s)), .012 * s, STEEL); box(seat[0] - .03 * s, y, seat[1] + .11 * s, .24 * s, .12, .04, 0x3a2a20); rod((head[0] + .03, y - .24 * s, head[1] + .12 * s), (head[0] + .03, y + .24 * s, head[1] + .12 * s), .013, STEEL); ring(bb[0], y - .03, bb[1], .09 * s, .008, STEEL)
def vase(x, y, z, h=.5, col=0xe6ecee, band=0x2f4f9a): r = h * .3; lathe(x, y, z, [(r * .55, 0), (r * .8, h * .15), (r, h * .5), (r * .8, h * .7), (r * .35, h * .82), (r * .35, h * .93), (r * .5, h)], col, n=22, rough=.15); [lathe(x, y, z + h * q, [(r * w, 0), (r * w, h * .035)], band, n=22, rough=.2) for q, w in ((.12, .8), (.42, 1.01), (.5, 1.02), (.9, .4))]
def lantern(x, z, y=-1.4, r=.2, col=0xc4281e): ball(x, y, z, r, col, rz=r * .85, n=18, em=.9); [cyl(x, y, z + q - .015, r * .5, .04, 0xd0a040, metal=.6) for q in (-r * .82, r * .82)]; rod((x, y, z + r), (x, y, 3.05), .006, 0x5a1a14); rod((x, y, z - r * .85), (x, y, z - r * 1.7), .02, 0xd8a838)
def picado(z, y, n=9, x0=0., x1=6.):
    w = (x1 - x0) / n
    for i in range(n):
        c = pick([0xe0397a, 0x1f9aa8, 0xf0b020, 0x7a3f9a, 0x4aa84a, 0xe8622a]); x = x0 + (i + .5) * w; box(x, y, z - .17, w * .9, .004, .3, c, em=.25); [box(x + a * w * .22, y - .003, z - .15 + b * .08, w * .09, .004, .04, 0xfaf2e0, em=.3) for a in (-1, 0, 1) for b in (-1, 0, 1)]
def person_free(): pass
# ---- rooms: back(), mid(), near()
def cafe(p):
    if p == 'back':
        wall(0xd9d3c2); tiles(.9, 1.65, 0xe9ebe4); box(3, -.15, .45, 6.4, .5, .9, 0x4f6358); box(3, -.17, .92, 6.4, .56, .05, 0xcbb89a); [menu(1.2 + i * 1.25, 2.38, 1.12, .8) for i in range(3)]; shelf(4.75, 5.95, 2.05); shelf(4.75, 5.95, 2.5); pack(4.8, 5.9, 2.05, cols=[0xc8a070, 0x3a2a20, 0xe8dcc8, 0x5f7a6a]); [cup(4.85 + i * .12, -.12, 2.5) or cup(4.85 + i * .12, -.12, 2.58) for i in range(9)]
        box(2.3, -.2, 1.17, .95, .45, .42, STEEL, rough=.2, metal=1.); box(2.3, -.2, 1.42, .99, .47, .06, 0xb03a2a); [cyl(2.0 + i * .3, -.44, 1.08, .035, .06, INK) for i in range(3)]; [cup(1.95 + i * .1, -.2, 1.46) for i in range(8)]; box(3.2, -.2, 1.1, .2, .25, .3, INK); lathe(3.2, -.2, 1.25, [(.07, 0), (.1, .18)], 0xb8894a); pack(3.6, 5.8, .95, hmax=.32, cols=[0xc8a070, 0xe8dcc8, 0x5f7a6a, 0x8a4a3a]); plant(.45, -.2, .95, .55)
    elif p == 'mid':
        counter(2.1, 5.3, front=0x7a5a3e); case(3.3, 5.1); box(2.5, -1.4, 1.15, .28, .22, .2, INK); [cup(2.85 + i * .1, -1.45, 1.06) for i in range(3)]; table(.7, -2., .7); chair(.25, -2.1); chair(1.2, -1.95); cup(.65, -2.1, .78); cup(.85, -2., .78); stool(2.4, -2.1); stool(2.9, -2.1); [lamp(x, 2.05, col=0x3f5a50) for x in (2.4, 3.5, 4.6)]; globe(.7, 2.15)
    else: box(3, 0, .0, 5.6, .35, .04, WOOD); plant(.5, 0, .04, .55); plant(5.4, 0, .04, .7, n=50); [cup(1.4 + i * .5, -.05, .04, s=1.3) for i in range(3)]; lathe(3.6, 0, .04, [(.1, 0), (.02, .03), (.02, .16), (.17, .18)], 0xf0ece2); [bake_item(3.5 + i * .1, -.02 + (i % 2) * .05, .23, 'croissant') for i in range(3)]; books(4.2, 4.7, .04, 0, .26); box(2.9, 0, .18, .3, .02, .3, 0x24282a); scribble(2.9, .18, .26, .26, y=-.02)
def restaurant(p):
    if p == 'back':
        wall(0xb5694a, 0x5a3a28, 1.05); [frame(x, 2., w, h, c) for x, w, h, c in ((.6, .7, .9, 0x6a8a8a), (1.45, .55, .55, 0xd8b070), (4.7, .8, .6, 0x44606a), (5.55, .5, .8, 0xc8b898))]
        box(3., .02, 1.75, 1.7, .1, 1.1, 0xf3e6c4, em=1.1); box(3., -.03, 1.16, 1.9, .3, .06, STEEL); box(3., -.02, 2.33, 1.9, .12, .06, DARK); [box(q, -.02, 1.75, .07, .12, 1.2, DARK) for q in (2.12, 3.88)]; [rod((2.5 + i * .25, -.04, 2.3), (2.5 + i * .25, -.04, 2.1), .005, INK) or cyl(2.5 + i * .25, -.06, 1.98, .09, .03, pick([0x3a3a3c, 0xb8703a]), axis='y') for i in range(5)]; [lathe(2.4 + i * .3, -.05, 1.19, [(.1, 0), (.12, .02)], 0xf2eee4) for i in range(4)]; [bottle(4.2 + i * .1, -.05, 1.07) for i in range(18)]; shelf(4.1, 6, 1.07); shelf(0, 1.9, 1.07); [bottle(.2 + i * .13, -.05, 1.07) for i in range(12)]
    elif p == 'mid':
        for x, y in ((.8, -1.6), (2.4, -2.1), (4., -1.7), (5.4, -2.2)): table(x, y, .85, cloth=0xefe8da); chair(x - .55, y); chair(x + .55, y); [glass(x + d, y - .1, .74) for d in (-.18, .2)]; lathe(x, y - .2, .74, [(.11, 0), (.12, .015)], 0xf6f2ea); ball(x, y, .82, .035, 0xffc070, em=3.)
        [lamp(x, 1.95, col=0x8a3a28, r=.22) for x in (.8, 2.4, 4., 5.4)]
    else: plant(.4, 0, 0, .9, n=60); plant(5.6, 0, 0, .9, n=60); box(3, 0, .5, .34, .03, .46, DARK); box(3, -.02, .5, .28, .02, .4, 0xf0e6d0); scribble(3, .5, .26, .36, 0x5a4a3a, y=-.035); rod((3, 0, 0), (3, 0, .3), .02, DARK); [bottle(1.3 + i * .16, 0, 0, .32) for i in range(5)]; [ball(4.4 + i * .1, 0, .05, .055, 0xe0b030) for i in range(5)]
def chinese(p):
    if p == 'back':
        wall(0xa62a22, 0x5a1a14, .95); box(3, .03, 2.35, 6.4, .1, .08, 0xd0a040, metal=.5); cyl(3, -.02, 1.75, .62, .05, 0xd8a838, axis='y', n=40, metal=.5, rough=.35); cyl(3, -.04, 1.75, .55, .05, 0x8a1a16, axis='y', n=40)
        for i in range(26): t = i / 26 * 5.2; r = .42 - i * .009; ball(3 + math.cos(t) * r, -.06, 1.75 + math.sin(t) * r * .9, .055 - i * .001, 0xe6b840, ry=.03, n=8, metal=.5)
        ball(3.0, -.07, 1.75, .07, 0xf0d060); [frame(x, 1.75, .5, 1.0, 0xe8dcc0, col=0xb08030) for x in (1.45, 4.55)]; [box(1.45 + (k * 3.1), -.0, 1.5 + i * .16, .16, .01, .1, INK) for k in (0, 1) for i in range(4)]; box(5.45, -.15, 1.1, .95, .4, .62, 0x5fb0c0, em=.9); [ball(5.1 + i * .22, -.37, 1.0 + (i % 3) * .14, .07, 0xe8702a, rz=.04, ry=.02) for i in range(4)]; box(5.45, -.15, .4, 1., .45, .8, DARK); box(.5, -.1, .55, .9, .4, 1.1, DARK); [ball(.3 + i * .2, -.15, 1.16, .06, 0xe88a20) for i in range(3)]; ball(.6, -.1, 1.35, .1, 0xe8c040, metal=.4)
    elif p == 'mid':
        for x, y in ((1.1, -1.8), (3.2, -2.1), (5.1, -1.7)): table(x, y, 1.25, cloth=0xf0e6d6); cyl(x, y, .76, .3, .03, 0xc8a060, n=28); [chair(x + d, y + e, 0x8a2a20, seat=0xb03a2a) for d, e in ((-.78, 0), (.78, 0), (-.3, .5), (.32, .5))]; lathe(x + .05, y, .79, [(.05, 0), (.08, .05), (.075, .1), (.03, .13)], 0xf2eee6); [cup(x + d, y - .35, .76, s=.9) for d in (-.35, 0, .33)]; [cyl(x - .12, y, .79 + i * .06, .1, .055, 0xc89a5a) for i in range(2)]
        [lantern(x, 2.3) for x in (.6, 2.1, 3.9, 5.4)]
    else:
        rod((.6, 0, 1.32), (4.2, 0, 1.32), .015, STEEL, metal=1.); box(2.4, .1, 1.45, 3.7, .2, .05, STEEL, metal=1.); box(2.4, .05, 1.41, 3.5, .06, .02, 0xffd9a0, em=4.)
        for i in range(8): x = .85 + i * .44; c = pick([0x8a3f18, 0x9a4a1c, 0x7a3212]); rod((x, 0, 1.31), (x, 0, 1.2), .007, STEEL); (lathe(x, 0, .62, [(.02, 0), (.09, .06), (.115, .18), (.085, .33), (.035, .45), (.03, .58)], c, n=14, sy=.8, rough=.25), [rod((x + s * .07, 0, .7), (x + s * .1, -.02, .56), .018, c, rough=.3) for s in (-1, 1)]) if i % 3 != 2 else [box(x + d * .1, 0, .92, .07, .05, .5, 0x9a2f1c, rough=.3) for d in (-.6, .6)]
        box(2.4, 0, .1, 3.8, .4, .2, STEEL, metal=.8, rough=.3); [ball(1.2 + i * .5, -.05, .24, .09, 0xc98a3c, rz=.05) for i in range(5)]; [cyl(4.7 + (i % 2) * .5, 0, .0 + (i // 2) * .15, .22, .14, 0xc8985a, n=22) for i in range(6)]; ball(5.6, 0, .18, .13, 0xe8c040, metal=.3); ball(5.6, 0, .36, .1, 0xe8c040, metal=.3)
def taqueria(p):
    if p == 'back':
        wall(0xe8b03a); tiles(0, 1.15, 0x1f7f8a, .22); [box(1. + i * 1.0, .04, 2.2, .92, .06, .72, 0x9a2a24) or scribble(1. + i * 1.0, 2.2, .84, .66, 0xf8ecc8, y=.0) for i in range(4)]; [lathe(5.0 + (i % 2) * .5, .04, 2.35 - (i // 2) * .45, [(.16, 0), (.16, .02)], pick([0xe0602a, 0x3a8a4a, 0xf0e8d8]), axis='y') for i in range(4)]; box(3, -.12, 1.2, 6.4, .5, .07, STEEL, metal=.8, rough=.3); [lathe(.4 + i * .3, -.2, 1.23, [(.08, 0), (.1, .09)], 0xf0ece0) or cyl(.4 + i * .3, -.2, 1.31, .09, .01, pick([0xb02a1e, 0x5a8a34, 0xe0d8c0, 0xd87a2a])) for i in range(9)]; [bottle(3.4 + i * .13, -.15, 1.23, .24, .035, pick([0xe8502a, 0x6ab04a, 0xf0a030, 0xd83a6a])) for i in range(16)]; picado(2.95, -.1)
    elif p == 'mid':
        counter(1.6, 4.4, front=0xc8452e, top=0xf0e8d8); case(1.8, 3.2, h=.34); box(3.9, -1.4, 1.14, .28, .22, .2, INK); [(table(x, y, .8, top=0x2f8f8a), chair(x - .5, y, 0xd88a20, seat=0xe8b030), chair(x + .5, y, 0xb83a5a, seat=0xd84a6a), bottle(x, y - .1, .78, .18, .03, 0xc02a1a)) for x, y in ((.7, -2.), (5.3, -2.))]; picado(2.75, -1.5, 11); [globe(x, 2.1, col=0xffdca0) for x in (1.5, 4.5)]
    else: [lathe(x, 0, 0, [(.13, 0), (.17, .1), (.17, .34), (.12, .42)], c, n=20, rough=.1) or lathe(x, 0, .42, [(.13, 0), (.13, .03)], 0xe8e0d0) for x, c in ((1., 0xa81f35), (1.45, 0xefe3cc), (1.9, 0xe8a03a), (2.35, 0x8ab04a))]; [bottle(3. + i * .12, 0, 0, .25, .034, pick([0xe8502a, 0x6ab04a, 0xf0a030, 0xd83a6a, 0x3a9ac0])) for i in range(9)]; plant(.35, 0, 0, .5, col=0x5a8a5a, n=16, spread=.9); [cyl(4.9 + d, 0, 0, .06, h, 0x4a7a44, n=12) for d, h in ((0, .7), (.14, .4), (-.13, .5))]; plant(5.6, 0, 0, .5, col=0x4a7a44, n=18, spread=1.)
def bar(p):
    if p == 'back':
        wall(0x3a2620, 0x24170f, 1.1); box(3, .0, 1.95, 4.4, .08, 1.5, 0x5a5048, rough=.2, metal=.6); [box(q, -.12, 1.6, .14, .3, 2.4, 0x4a2c1a) for q in (.75, 2.25, 3.75, 5.25)]; box(3, -.12, 2.78, 4.8, .36, .16, 0x4a2c1a)
        for z in (1.25, 1.68, 2.1): shelf(.8, 5.2, z, col=0x5a3820); box(3, .02, z + .02, 4.3, .02, .03, 0xffb45a, em=5.); [bottle(.92 + i * .105, -.1 + R.uniform(-.03, .03), z, R.uniform(.25, .33)) for i in range(41)]
        box(3, -.2, .55, 6.4, .5, 1.1, 0x2c1a10); [frame(x, 1.9, .5, .7, c) for x, c in ((.35, 0x8a7a50), (5.65, 0x6a3a34))]
    elif p == 'mid':
        counter(.5, 5.2, h=1.1, front=0x4a2c1a, top=0x7a4a28, d=.55); rod((.5, -1.75, .22), (5.2, -1.75, .22), .022, BRASS, metal=1.); [stool(.95 + i * .68, -2.05, .78, seat=0x8a2a22) for i in range(6)]; [rod((2.5 + i * .13, -1.4, 1.1), (2.5 + i * .13, -1.4, 1.45), .022, BRASS, metal=1.) or box(2.5 + i * .13, -1.42, 1.52, .045, .03, .16, pick(GOODS)) for i in range(5)]; box(2.76, -1.4, 1.3, .7, .06, .05, BRASS, metal=1.); [cyl(x, -1.45, 1.12, .035, .13, 0xd89a2a) for x in (1.2, 1.9, 3.9, 4.4)]; [globe(x, 2.1, r=.12, col=0xffb050, glow=2.2) for x in (1.1, 2.3, 3.5, 4.7)]
    else: [bottle(.6 + i * .16, 0, 0, .34, .042) for i in range(7)]; plant(5.3, 0, 0, .6); [cyl(3.2 + i * .13, 0, 0, .04, .1, 0xd8b070) for i in range(4)]; ball(4.3, 0, .16, .14, 0x3a3a3c)
def grocery(p):
    if p == 'back':
        wall(0xdfe0d6)
        for z in (.35, .78, 1.2, 1.62, 2.04): shelf(.05, 4.0, z, d=.36, col=0xd8d8d0); pack(.08, 3.97, z, hmax=.34); box(2, -.31, z - .03, 3.95, .01, .045, 0xf0c030)
        box(5.05, -.1, 1.15, 1.85, .4, 2.3, 0x2a3036); box(5.05, -.26, 1.2, 1.7, .1, 2., 0xd8ecf0, em=.8)
        for z in (.35, .75, 1.15, 1.55, 1.92): box(5.05, -.3, z - .015, 1.7, .12, .02, STEEL); [bottle(4.27 + i * .088, -.33, z, .25, .034, pick([0xc8402a, 0x3a9a5a, 0xe8a020, 0x2a5a9a, 0xe8e8e0, 0x5a2a1a])) for i in range(19)]
        [box(q, -.36, 1.18, .05, .04, 2.1, 0x3a4248) for q in (4.17, 5.05, 5.93)]; box(3, .03, 2.65, 5.2, .06, .34, 0x2f6a44); scribble(3, 2.65, 4., .28, 0xf6efdc, y=-.02, rows=2)
    elif p == 'mid':
        for x0, x1 in ((.4, 2.4), (3.4, 5.5)):
            box((x0 + x1) / 2, -1.6, .35, x1 - x0, .8, .7, 0x7a5a36); [box(x0 + (i + .5) * (x1 - x0) / 5, -1.8, .74, (x1 - x0) / 5 - .03, .5, .1, 0xa87a48) for i in range(5)]
            for i in range(5): c = FRUIT[(i + int(x0)) % 7]; cx = x0 + (i + .5) * (x1 - x0) / 5; [ball(cx + R.uniform(-.14, .14), -1.85 + R.uniform(-.15, .2), .82 + R.uniform(0, .1), .05, c, n=10) for _ in range(26)]
        counter(2.6, 3.3, y=-1.3, front=0x3f6a50); box(2.95, -1.3, 1.16, .28, .2, .2, INK); [lamp(x, 2.3, col=0x2f6a44) for x in (1.3, 2.9, 4.5)]
    else: [box(.7 + i * .85, 0, .12, .78, .4, .24, 0xa87a48) for i in range(4)]; [[ball(.7 + i * .85 + R.uniform(-.32, .32), R.uniform(-.14, .14), .27 + R.uniform(0, .1), .055, FRUIT[(i * 2) % 7], n=10) for _ in range(34)] for i in range(4)]; [cyl(4.4 + (i % 4) * .15 + (.075 if i > 3 and i < 7 else .15 if i == 7 or i == 8 else 0), 0, (0 if i < 4 else .19 if i < 7 else .38), .07, .185, 0xb83a2a, n=16) for i in range(9)]; [bottle(5.2 + i * .1, 0, 0, .3) for i in range(5)]
def clothes(p):
    if p == 'back':
        wall(0xe6e1d8); rail(.2, 2.6, 1.7); rail(3.9, 5.8, 1.7); shelf(.2, 2.6, 1.95, col=WOOD); [box(.45 + i * .34, -.12, 2. + j * .05, .28, .24, .045, pick([0x2c4a6a, 0xc06a50, 0xe6dcc8, 0x6a7a52, 0xd8a850])) for i in range(7) for j in range(R.randint(2, 5))]; box(3.25, -.02, 1.25, .75, .06, 2.1, WOOD); box(3.25, -.05, 1.25, .65, .03, 2.0, 0xc8d4d8, rough=.05, metal=.8); shelf(3.9, 5.8, 2.0); [box(4.05 + i * .28, -.1, 2.07, .11, .26, .1, pick([0x5a3a28, 0x222222, 0xb8804a, 0xe8e0d0])) for i in range(7)]; frame(1.4, 2.62, .9, .4, 0xc8b8a0)
    elif p == 'mid': box(2.2, -1.6, .72, 1.6, .7, .06, WOOD); [box(2.2 + s * .74, -1.6, .35, .06, .6, .7, WOOD) for s in (-1, 1)]; [box(1.65 + i * .37, -1.65, .78 + j * .05, .3, .3, .045, pick([0x2c4a6a, 0xc06a50, 0xe6dcc8, 0x6a7a52, 0xa03a42])) for i in range(4) for j in range(R.randint(2, 6))]; rail(3.7, 5.2, 1.4, -1.7, True); [globe(x, 2.35, r=.1) for x in (1., 2.5, 4., 5.5)]; plant(.5, -1.6, 0, .9, n=50)
    else: dress(.9, 0, 0, 0xa8323a, 0); dress(2.0, 0, 0, 0x2f4f6f, 1); dress(3.3, 0, 0, 0xd8c8a0, 0); dress(4.5, 0, 0, 0x4f6a48, 1); [box(5.3 + i * .13, -.05, .06, .1, .26, .1, pick([0x5a3a28, 0x222222, 0xb8804a])) for i in range(3)]
def beauty(p):
    if p == 'back':
        wall(0xcfd8d2); tiles(0, 1., 0x23262a, .2, 0x6a6a68)
        for x in (.9, 2.3, 3.7, 5.1): box(x, .02, 1.7, .86, .06, 1.2, BRASS); box(x, -.01, 1.7, .78, .04, 1.12, 0xaebfc4, rough=.05, metal=.7); [ball(x + s * .43, -.05, 1.25 + i * .22, .035, 0xffe6bd, em=4.) for s in (-1, 1) for i in range(5)]; shelf(x - .5, x + .5, 1.02, d=.4, col=0xe8e2d6); [bottle(x - .35 + i * .1, -.1, 1.02, R.uniform(.14, .22), .028, pick([0xf0e0d0, 0xd88aa0, 0x5a8a9a, 0x2a2a2a, 0xe8c870])) for i in range(7)]
    elif p == 'mid':
        for x in (.95, 2.3, 3.7, 5.05): y = -1.4; cyl(x, y, 0, .28, .04, STEEL, metal=1., rough=.2, n=24); cyl(x, y, 0, .06, .45, STEEL, metal=1., rough=.2); c = 0x8a2a24; box(x, y, .52, .56, .56, .14, c, rough=.35); box(x, y + .26, .92, .52, .12, .7, c, rough=.35); box(x, y + .28, 1.36, .28, .1, .18, c, rough=.35); [box(x + s * .32, y - .02, .72, .07, .5, .05, STEEL, metal=1.) for s in (-1, 1)]; box(x, y - .42, .2, .4, .2, .04, STEEL, metal=1.)
        [globe(x, 2.4, r=.11, col=0xfff0d8) for x in (1.6, 3., 4.4)]
    else: shelf(.6, 2.6, .5, y=0, col=0xe8e2d6); shelf(.6, 2.6, .02, y=0, col=0xe8e2d6); [bottle(.7 + i * .12, 0, z, R.uniform(.16, .26), .034, pick([0xf0e0d0, 0xd88aa0, 0x5a8a9a, 0x2a2a2a, 0xe8c870, 0xc8a0c8])) for i in range(16) for z in (.02, .5)]; plant(3.6, 0, 0, .7, n=46); plant(5.4, 0, 0, .9, n=50)
def laundry(p):
    if p == 'back': wall(0xc9dcd8); tiles(0, 1., 0xe8ebe6, .2); [washer(.5 + i * .82, -.32, .08, .74, drum=[pick(GOODS) for _ in range(5)] if i % 3 else None) for i in range(7)]; [(ring(.5 + i * .82, -.32, 1.45, .24, .03, STEEL, metal=1.), box(.5 + i * .82, -.15, 1.42, .78, .3, 1., 0xdfe2df, rough=.3), cyl(.5 + i * .82, -.315, 1.45, .23, .02, 0x3a2a22, axis='y', n=28, em=.0), [ball(.5 + i * .82 + R.uniform(-.1, .1), -.33, 1.36 + R.uniform(-.05, .05), .06, pick(GOODS), ry=.02) for _ in range(4)]) for i in range(7)]; box(3, .02, 2.42, 5.6, .06, .5, 0xe8c040); scribble(3, 2.42, 5., .42, 0x2a3a4a, y=-.02, rows=3)
    elif p == 'mid': box(2.8, -1.6, .85, 2.4, .8, .05, 0xf0ece0); [box(2.8 + s * 1.1, -1.6, .42, .06, .7, .84, STEEL) for s in (-1, 1)]; [box(2. + i * .35, -1.65, .9 + j * .05, .28, .3, .045, pick([0xffffff, 0x9ab8d0, 0xe8c8c0, 0x4a5a7a])) for i in range(5) for j in range(R.randint(1, 5))]; [rod((4.9 + s * .35, -1.8, .1), (4.9 + s * .35, -1.8, 1.7), .014, STEEL, metal=1.) for s in (-1, 1)]; rod((4.55, -1.8, 1.7), (5.25, -1.8, 1.7), .014, STEEL, metal=1.); lathe(4.9, -1.8, .25, [(.3, 0), (.38, .4)], 0x9ab0b8, n=20, sy=.7); [garment(4.7 + i * .2, -1.8, 1.62, .4, .6) for i in range(3)]; [(box(.45 + i * .5, -1.9, .44, .44, .42, .05, 0xe8742a), box(.45 + i * .5, -1.7, .7, .44, .05, .4, 0xe8742a)) for i in range(2)]; box(.7, -1.85, .2, .9, .05, .35, STEEL)
    else: [box(.8 + i * .28, 0, .15, .24, .12, .3, pick([0xe8742a, 0x2a6ab0, 0x3a9a5a, 0xf0c030])) for i in range(5)]; plant(5.4, 0, 0, .6); plant(3.4, 0, 0, .35)
def bakery(p):
    if p == 'back':
        wall(0xe2cfa8, 0x8a5a34, .95)
        for z in (1.1, 1.5, 1.9, 2.3): shelf(.3, 4., z, d=.4, col=0x8a5a34); x = .42; [bake_item(.42 + i * .19, -.15, z, pick(['loaf', 'bun', 'loaf'])) for i in range(19)]
        [rod((.5 + i * .09, -.2, 1.12), (.53 + i * .09, -.05, 1.7), .032, 0xb8752e) for i in range(6)]; menu(5.0, 2.1, 1.5, 1.1); shelf(4.2, 5.8, 1.1, d=.4, col=0x8a5a34); [cyl(4.4 + i * .32, -.12, 1.1, .11, .14, pick([0xf2e6d0, 0x5a3420, 0xe8b0b0]), n=22) for i in range(5)]
    elif p == 'mid': counter(.8, 5.2, front=0xd9c39a, top=0xf0e8d8); case(1., 4.2, h=.5); box(4.7, -1.4, 1.16, .28, .22, .2, INK); [lamp(x, 2.1, col=0xb8703a) for x in (1.4, 3., 4.6)]
    else:
        for x, h in ((.7, .05), (1.5, .28), (2.3, .1), (3.1, .32), (3.9, .08), (4.7, .26), (5.4, .08)): cyl(x, 0, 0, .025, h, 0xe8e2d6); cyl(x, 0, h, .28, .02, 0xf2ede2, n=26); [bake_item(x + d, -.05, h + .02, k) for d, k in zip((-.15, 0, .15), R.sample(['croissant', 'bun', 'tart', 'cookie', 'cake', 'loaf'], 3))]
        cyl(1.5, 0, .3, .17, .16, 0xf4ece0, n=26); cyl(1.5, 0, .46, .12, .12, 0xf0c8c8, n=26); ball(1.5, 0, .61, .03, 0xc0282a)
def office(p):
    if p == 'back': wall(0xdcdcd4); [box(1.5 + i * .16, -.02, 1.6, .07, .1, 2.2, 0xa87a4a) for i in range(20)]; box(3., -.09, 1.9, 1.7, .04, .5, 0x2a4a5a); box(3, -.12, 1.9, 1.2, .02, .1, 0xe8dcc0, em=.8); box(3, -.35, .55, 3.4, .5, 1.1, 0xe8e4da); box(3, -.35, 1.12, 3.6, .6, .05, 0x5a4a3a); frame(.7, 1.8, .8, .8, 0x6a94a0); frame(5.4, 1.8, .7, 1., 0xc8a878); [box(x, -.4, 1.3, .4, .04, .28, INK) or box(x, -.43, 1.3, .36, .01, .24, 0x9ac0d0, em=.7) for x in (2.2, 3.8)]
    elif p == 'mid':
        for x in (1.1, 4.8): box(x, -1.7, .74, 1.4, .7, .04, 0xd8c8a8); [box(x + s * .66, -1.7, .36, .04, .66, .72, 0xe8e4da) for s in (-1, 1)]; box(x, -1.6, 1.05, .55, .03, .34, INK); box(x, -1.62, .82, .06, .06, .16, INK); [chair(x + d, -2.2, 0x3a4a5a, seat=0x3a5a6a) for d in (-.35, .4)]; box(x - .45, -1.8, .78, .22, .3, .03, 0xf4f0e6)
        plant(2.9, -1.6, 0, 1.1, n=60, pot=0xe8e4da); [box(x, -1.5, 2.72, 1.3, .3, .04, 0xfff4e0, em=2.2) for x in (1.2, 3., 4.8)]
    else: [plant(x, 0, 0, .6, n=22, spread=.25, pot=0xe8e4da, col=0x4a7a4a) for x in (.4, .85, 5.2, 5.65)]; box(3, 0, .3, .5, .03, .6, 0xf0ece2); box(3, -.02, .36, .4, .01, .3, 0x4a8aa0)
def bookshop(p):
    if p == 'back':
        wall(0x7a5a3e)
        for z in [.12 + i * .33 for i in range(8)]: shelf(.05, 5.95, z, col=0x6a4526); books(.08, 5.92, z, h=.28)
        [box(x, -.13, 1.4, .05, .32, 2.8, 0x6a4526) for x in (.05, 1.5, 3., 4.5, 5.95)]; rod((3.9, -.5, 0), (4., -.2, 2.5), .02, 0xb8804a); rod((4.3, -.5, 0), (4.4, -.2, 2.5), .02, 0xb8804a); [rod((3.92 + i * .012, -.48 + i * .035, .3 + i * .3), (4.32 + i * .012, -.48 + i * .035, .3 + i * .3), .014, 0xb8804a) for i in range(8)]
    elif p == 'mid': [(box(x, -1.7, .7, 1.7, .8, .05, WOOD), [box(x + s * .78, -1.7, .35, .06, .06, .7, WOOD) for s in (-1, 1)], [box(x - .68 + i * .27, -1.75, .74 + j * .035, .2, .27, .032, pick([0x7a2a24, 0x2c4a5e, 0xc9a86a, 0x3d5a3a, 0xe2d8c0, 0xb86a3a, 0xd8b040])) for i in range(6) for j in range(R.randint(2, 9))]) for x in (1.5, 4.5)]; box(3., -1.8, .42, .8, .7, .2, 0x3f5f54); box(3., -1.5, .75, .8, .2, .6, 0x3f5f54); [box(3 + s * .42, -1.8, .55, .14, .7, .3, 0x3f5f54) for s in (-1, 1)]; [lamp(x, 2.1, col=0x2f5a3e) for x in (1.5, 3., 4.5)]
    else: [box(.5 + i * .36, .02 + (i % 2) * .05, .2 + (i % 2) * .02, .24, .03, .34, pick([0x7a2a24, 0x2c4a5e, 0xc9a86a, 0x3d5a3a, 0xe2d8c0, 0xb86a3a, 0xd8b040, 0x9a3a4a]), rot=0) or box(.5 + i * .36, -.0 + (i % 2) * .05, .26, .16, .01, .06, 0xf4ecd8) or box(.5 + i * .36, 0. + (i % 2) * .05, .12, .1, .01, .06, 0xf4ecd8) for i in range(15)]; [box(4.9, -.1, .02 + i * .035, .26, .2, .032, pick([0x7a2a24, 0x2c4a5e, 0xc9a86a])) for i in range(6)]; ball(5.0, -.1, .3, .08, 0xe89a4a, rz=.07); ball(5.09, -.12, .36, .05, 0xe89a4a)
def goods(p):
    if p == 'back':
        wall(0xcfc4a8)
        for z in (.3, .72, 1.14, 1.56, 1.98, 2.38): shelf(.05, 5.95, z, d=.36, col=0xa07a4c); x = .1; pack(.08, 5.9, z, hmax=.34, wmax=.22, cols=GOODS + [0xd8c8a0, 0x7a9a9a])
        [box(x, -.13, 1.4, .05, .36, 2.8, 0xa07a4c) for x in (.05, 2., 4., 5.95)]
    elif p == 'mid': [(box(x, -1.7, .4, 1.6, .7, .8, 0x8a6a44), pack(x - .75, x + .75, .8, y=-1.8, hmax=.3), pack(x - .75, x + .75, .8, y=-1.55, hmax=.45)) for x in (1.2, 4.7)]; counter(2.5, 3.5, y=-1.3, front=0x5f7a7a); box(3., -1.3, 1.16, .28, .2, .2, INK); [lamp(x, 2.2, col=pick([0xb8502a, 0x2f5a6a, 0xd8a030])) for x in (.9, 2.1, 3.3, 4.6, 5.4)]
    else: vase(.5, 0, 0, .45, 0x7aa8a0, 0xe8e0c8); lathe(1.1, 0, 0, [(.1, 0), (.03, .03), (.02, .3)], BRASS); lathe(1.1, 0, .3, [(.18, 0), (.1, .2)], 0xf0dcb0, em=1.4); cyl(1.75, 0, .22, .2, .06, 0xe8e0d0, axis='y', n=26); ring(1.75, 0, .22, .2, .02, BRASS); rod((1.75, -.04, .22), (1.75, -.04, .34), .008, INK); rod((1.75, -.04, .22), (1.84, -.04, .22), .008, INK); [box(2.3 + d, 0, h, .16, .16, .16, c) for d, h, c in ((0, .08, 0xc8473a), (.18, .08, 0x3f7f5a), (.09, .24, 0xe0a030))]; box(3.1, 0, .16, .44, .26, .3, 0x8a4a30); box(3.1, -.14, .18, .3, .01, .14, 0xc8a870); ball(3.8, 0, .16, .15, 0x6aa0c0); ring(3.8, 0, .16, .17, .008, BRASS); [cyl(4.4 + i * .2, 0, 0, .07, .2 - i * .03, GOODS[i]) for i in range(4)]; plant(5.5, 0, 0, .6)
def gallery(p):
    if p == 'back':
        wall(0xf0eee8); box(3, .05, .06, 6.4, .1, .12, 0xdad6cc)
        for x, w, h in ((.95, 1.2, 1.5), (3., 1.7, 1.3), (5.05, 1.2, 1.5)):
            box(x, .04, 1.55, w, .06, h, 0xf8f4ea); a = R.sample([0x1f4a5e, 0xd86a3a, 0xe8c060, 0x7a2a3a, 0x4a7a6a, 0xe8a8a0, 0x2a2a30], 5)
            for i in range(9): q = R.uniform(.15, .5); box(x + R.uniform(-.5, .5) * (w - q), .0 - i * .002, 1.55 + R.uniform(-.5, .5) * (h - q), q, .01, R.uniform(.08, q), a[i % 5]) if i % 3 else cyl(x + R.uniform(-.3, .3) * w, .0 - i * .002, 1.55 + R.uniform(-.25, .25) * h, q * .45, .01, a[i % 5], axis='y', n=30)
    elif p == 'mid': box(1.6, -1.7, .5, .4, .4, 1., 0xf4f2ec); ring(1.6, -1.7, 1.28, .2, .06, BRASS, metal=.8); box(4.2, -1.8, .42, 1.6, .45, .08, 0x8a6a44); [box(4.2 + s * .7, -1.8, .2, .06, .4, .4, INK) for s in (-1, 1)]; [rod((.0, -1.4, 2.8), (6., -1.4, 2.8), .015, INK)] + [cyl(x, -1.4, 2.62, .05, .16, INK) or ball(x, -1.4, 2.62, .045, 0xfff0d8, em=6.) for x in (.7, 1.6, 2.6, 3.5, 4.4, 5.3)]
    else: [rod((3 + s * .3, 0, 0), (3, .05, 1.3), .016, WOOD) for s in (-1, 1)]; box(3, -.04, .78, .8, .03, .62, 0xf6f0e2); [box(3 + R.uniform(-.2, .2), -.06 - i * .002, .78 + R.uniform(-.15, .15), .3, .01, .16, pick([0x1f4a5e, 0xd86a3a, 0xe8c060, 0x4a7a6a])) for i in range(4)]; plant(5.5, 0, 0, .8)
def pharmacy(p):
    if p == 'back':
        wall(0xe4ece6)
        for z in (.35, .72, 1.09, 1.46, 1.83): shelf(.1, 5.9, z, d=.3, col=0xf0f0ea); pack(.12, 5.88, z, hmin=.08, hmax=.26, wmin=.04, wmax=.1, cols=[0xf4f4f0, 0x8ac0d0, 0xd8e8e0, 0xe89a8a, 0xf0d890, 0x6aa88a, 0xffffff])
        box(3, .0, 2.45, 5.8, .08, .5, 0x2f7a5a); [box(.7, -.06, 2.45, a, .02, b, 0xd8ffe8, em=2.) for a, b in ((.34, .11), (.11, .34))]; scribble(3.4, 2.45, 3.6, .4, 0xf4f8f0, y=-.05, rows=2)
    elif p == 'mid': counter(1., 5., front=0xe8ece6, top=0x5a7a70); [box(x, -1.4, 1.16, .28, .2, .2, INK) for x in (2., 4.)]; box(3, -1.5, 1.12, .3, .2, .14, 0xf0d890); [box(x, -1.5, 2.72, 1.3, .3, .04, 0xf6fff4, em=2.2) for x in (1.2, 3., 4.8)]
    else: [lathe(x, 0, 0, [(.12, 0), (.17, .12), (.13, .3), (.05, .36), (.05, .44), (.08, .46)], c, n=22, rough=.05, em=.25) or ball(x, 0, .52, .06, c, em=.25) for x, c in ((.8, 0xb02a3a), (1.5, 0x2a7a9a), (2.2, 0x3a8a5a), (5.2, 0xd89a2a))]; lathe(3.6, 0, 0, [(.08, 0), (.05, .05), (.14, .22)], 0xe8e2d0, n=22); rod((3.6, 0, .15), (3.75, 0, .36), .022, 0xe8e2d0)
def hotel(p):
    if p == 'back':
        wall(0x4f5f56, 0x6a4526, 1.05); box(3, -.02, 1.9, 2.5, .12, 1.05, 0x6a4526); [box(1.9 + i * .245, -.09, 1.52 + j * .19, .2, .02, .15, 0x2a1a10) or (R.random() < .7 and box(1.9 + i * .245, -.11, 1.52 + j * .19, .03, .01, .09, 0xe0b850, metal=.6)) for i in range(10) for j in range(5)]; box(3, -.35, .56, 3., .5, 1.12, 0x7a4a28); box(3, -.35, 1.14, 3.2, .6, .05, 0x2a2420); lathe(2., -.35, 1.16, [(.07, 0), (.02, .03), (.02, .28)], BRASS); lathe(2., -.35, 1.42, [(.16, 0), (.09, .18)], 0xf6d8a0, em=1.8); ball(3.6, -.4, 1.19, .05, 0xe0b850, rz=.035, metal=1.); frame(.75, 1.9, .9, 1.1, 0x9aa88a, col=BRASS); frame(5.25, 1.9, .9, 1.1, 0x8a94a0, col=BRASS)
    elif p == 'mid': [(box(x, -1.8, .3, .85, .8, .28, c), box(x, -1.45, .65, .85, .18, .75, c), [box(x + s * .42, -1.8, .42, .16, .8, .5, c) for s in (-1, 1)]) for x, c in ((1.1, 0x8a3a30), (4.9, 0x2f5a5a))]; table(2.1, -1.9, .5, .5); plant(3.9, -1.7, 0, 1.3, n=60, spread=.8); lathe(.35, -1.6, 0, [(.13, 0), (.02, .03), (.02, 1.45)], BRASS); lathe(.35, -1.6, 1.42, [(.2, 0), (.12, .24)], 0xf6d8a0, em=1.8); [globe(x, 2.25, r=.17, col=0xffe2b0) for x in (2., 3., 4.)]
    else: plant(.4, 0, 0, 1.2, n=60, spread=.7); plant(5.6, 0, 0, 1.2, n=60, spread=.7)
def bikes(p):
    if p == 'back': wall(0xd8d4c8); [bike(1.1, -.15, 1.55, .9, 0xc8402a), bike(3., -.15, 1.55, .9, 0x2f6a8a), bike(4.9, -.15, 1.55, .9, 0xe0a030)]; box(3, .02, .9, 6., .05, .9, 0xb8945a); [rod((.4 + i * .21, -.05, 1.2), (.4 + i * .21, -.05, .85 + R.uniform(-.1, .1)), .012, pick([STEEL, 0xc03a2a, INK])) for i in range(26)]; box(3, -.3, .42, 6., .5, .06, WOOD)
    elif p == 'mid': rod((2.2, -1.5, 0), (2.2, -1.5, 1.2), .025, INK); bike(2.4, -1.6, .65, 1., 0x3f7a5a); bike(4.7, -1.8, 0, 1., 0x8a3a5a); [ring(.5 + i * .12, -1.5, .34, .32, .017, INK) for i in range(3)]; [lamp(x, 2.3, col=INK) for x in (1.2, 3., 4.8)]
    else: bike(1.4, 0, 0, 1., 0xd8592a); bike(3.7, 0, 0, 1., 0x2f5f8a); [lathe(5.2 + i * .3, 0, .0, [(.13, 0), (.14, .06), (.08, .14)], pick(GOODS), n=18) for i in range(2)]
def florist(p):
    if p == 'back':
        wall(0xc8d0bc); [shelf(.1, 5.9, z, y=-.2, d=.4, col=0x8a9a88) for z in (.45, 1.15, 1.85)]; [flowers(.35 + i * .4, -.22, z, .3) for z in (.45, 1.15, 1.85) for i in range(14)]
    elif p == 'mid': [box(x, -1.6, .3, 1.7, .7, .6, 0x9a7a50) for x in (1.2, 4.6)]; [flowers(x + d, -1.65, .6, .34) for x in (1.2, 4.6) for d in (-.65, -.32, 0, .32, .65)]; counter(2.4, 3.4, y=-1.3, front=0x5f7a66); [lathe(2.9, -1.35, 1.05, [(.05, 0), (.07, .25)], 0xc8d8d8), flowers(2.9, -1.35, 1.0, .25)]; [globe(x, 2.45, r=.1) for x in (1.2, 2.9, 4.6)]
    else: [flowers(.35 + i * .48, 0, 0, .4, n=22) for i in range(12)]
def herbs(p):
    if p == 'back':
        wall(0x6a2a1e); box(3, -.05, 1.0, 6., .2, 2., 0x7a4020)
        for j in range(8):
            for i in range(24): box(.15 + i * .248, -.16, .12 + j * .23, .22, .03, .2, pick([0x8a4a26, 0x94522a, 0x7f4422]), rough=.4); ball(.15 + i * .248, -.19, .12 + j * .23, .016, 0xd8a840, metal=.8, n=8)
        shelf(.05, 5.95, 2.05, d=.36, col=0x7a4020); [(lathe(.3 + i * .32, -.14, 2.05, [(.1, 0), (.11, .05), (.11, .24), (.08, .28)], pick([0xc8a070, 0x8a5a34, 0xd8c8a0, 0x9a4a2a, 0x6a7a4a]), n=16, rough=.1), cyl(.3 + i * .32, -.14, 2.33, .085, .04, 0xb02a20, n=16)) for i in range(18)]; box(3, .02, 2.75, 5., .08, .36, 0x8a1a16); [box(1.4 + i * .8, -.04, 2.75, .26, .02, .2, 0xe6b840, metal=.4) for i in range(5)]
    elif p == 'mid': counter(.7, 5.3, front=0x7a3a20, top=0xd8d0b8); case(.9, 3., h=.3); [vase(x, -1.4, 1.05, h, c, b) for x, h, c, b in ((3.5, .4, 0xe6ecee, 0x2f4f9a), (3.95, .55, 0x4f8a72, 0xd8c890), (4.5, .35, 0xb83028, 0xe0b040), (4.95, .5, 0xe6ecee, 0x2f4f9a))]; [lantern(x, 2.35) for x in (1.2, 3., 4.8)]
    else: vase(.5, 0, 0, .7); vase(1.2, 0, 0, .45, 0x4f8a72, 0xd8c890); (ball(2., 0, .16, .16, 0xe8b840, rz=.17, metal=.3), ball(2., -.02, .4, .13, 0xe8b840, metal=.3), [lathe(2. + s * .08, 0, .5, [(.04, 0), (.005, .07)], 0xe8b840) for s in (-1, 1)], rod((2.13, 0, .3), (2.17, 0, .52), .035, 0xe8b840), box(2., -.17, .16, .12, .02, .16, 0xc02a20)); [lathe(2.7 + i * .3, 0, 0, [(.1, 0), (.11, .05), (.11, .26), (.08, .3)], c, n=16) for i, c in enumerate((0xc8a070, 0x9a5a34, 0xd8c8a0))]; vase(3.9, 0, 0, .6, 0xb83028, 0xe0b040); [add([(4.9, 0, .1)] + [(4.9 + .45 * math.cos(a), .0, .1 + .45 * math.sin(a)) for a in np.linspace(.35, 2.8, 14)], [tuple(range(15))], hx(0xd8c060), rough=.8)]; vase(5.6, 0, 0, .5)
def gym(p):
    if p == 'back':
        wall(0x33373a); box(3, .06, 1.62, 5.6, .06, 1.5, 0x9fb0b4, rough=.12); [box(.2 + i * 1.12, .02, 1.62, .03, .05, 1.5, 0x5a6266) for i in range(6)]; box(3, .04, 2.72, 6.4, .06, .12, 0xd9822e); [box(1.1 + i * 1.9, -.5, 3.0, 1.3, .12, .05, 0xfff2dc, em=5.) for i in range(3)]
        for lv in (.35, .72): box(3, -.2, lv, 5.2, .34, .05, 0x24272a); [(cyl(.62 + i * .31, -.2 - .06, lv + .1, .075, .07, 0x16181a, axis='x', n=10), cyl(.76 + i * .31, -.2 - .06, lv + .1, .075, .07, 0x16181a, axis='x', n=10), rod((.62 + i * .31, -.26, lv + .1), (.82 + i * .31, -.26, lv + .1), .016, STEEL)) for i in range(16)]
    elif p == 'mid':
        for x in (.75, 1.85): box(x, -1.9, .12, .7, 1.5, .14, 0x26292c); box(x, -1.9, .2, .5, 1.4, .02, 0x3a3f44); [rod((x + d, -1.35, .15), (x + d, -1.25, 1.3), .03, 0x8a9094, metal=.6) for d in (-.34, .34)]; box(x, -1.32, 1.34, .74, .1, .26, 0x1a1c1e); box(x, -1.385, 1.36, .4, .01, .16, 0x5fb8c8, em=1.8); [rod((x + d, -1.35, 1.02), (x + d, -1.95, .98), .022, 0x33373a) for d in (-.34, .34)]
        [rod((x, y, 0), (x, y, 2.3), .035, 0xc4592a) for x in (3.1, 4.4) for y in (-1.5, -2.1)]; [rod((3.1, y, 2.28), (4.4, y, 2.28), .03, 0xc4592a) for y in (-1.5, -2.1)]; rod((2.75, -2.15, 1.25), (4.75, -2.15, 1.25), .018, STEEL, metal=1.); [cyl(x, -2.15, 1.25, r, .05, c, axis='x', n=22) for x, r, c in ((2.86, .22, 0x16181a), (2.93, .22, 0xb8322a), (4.56, .22, 0xb8322a), (4.63, .22, 0x16181a))]; box(3.75, -1.8, .42, .34, 1.1, .1, 0x23262a); [box(3.75, y, .2, .3, .06, .4, 0x55595c) for y in (-1.4, -2.2)]
        ring(5.4, -1.9, .42, .3, .03, 0x23262a); rod((5.4, -1.9, .42), (5.15, -1.9, 1.0), .03, 0xe8e2d4); box(5.1, -1.9, 1.04, .26, .16, .06, 0x23262a); rod((5.4, -1.9, .42), (5.65, -1.9, 1.15), .03, 0xe8e2d4); rod((5.65, -2.1, 1.17), (5.65, -1.7, 1.17), .02, 0x23262a); box(5.4, -1.9, .03, .9, .4, .05, 0x3a3f44)
    else: [(ball(.5 + i * .42, 0, .13, .125, c, rough=.35), ring(.5 + i * .42, 0, .28, .075, .016, c)) for i, c in enumerate((0x23262a, 0xb8322a, 0x2f5f7a, 0xd9a030))]; [ball(2.6 + i * .45, 0, .17, .17, c, rough=.8) for i, c in enumerate((0x3a3f44, 0xd9822e, 0x4a7a6a))]; [cyl(4.2 + i * .19, 0, 0, .08, .75, c, n=18) for i, c in enumerate((0x4a7a8a, 0x8a5a7a, 0xc8a050))]; plant(5.5, 0, 0, .95, n=60)
def phones(p):
    if p == 'back':
        wall(0xe6e1d6); box(3, .02, 1.45, 5.7, .08, 1.75, 0xc9a77a); [box(.62 + i * .95, -.02, 1.95, .72, .06, .42, c, em=1.2) for i, c in enumerate((0x6fb0c0, 0xe8a860, 0xe6dccb, 0xb87a9a, 0x7fae8a, 0xe8c878))]
        for lv in (.85, 1.3): shelf(.25, 5.75, lv, y=-.1, d=.22, col=0xf2eee4); [box(.42 + i * .27, -.12, lv + .085, .085, .012, .165, 0x1c1e22, rough=.2) or box(.42 + i * .27, -.128, lv + .085, .072, .002, .145, pick([0x7fc0d8, 0xe8a070, 0xd8d0e8, 0x9ad0a0, 0xf0d890]), em=1.1) for i in range(20)]
        box(3, -.1, .35, 5.6, .3, .7, 0xf0ece2); [box(.8 + i * 1.1, -.26, .35, .02, .01, .6, 0xc8c2b4) for i in range(5)]
    elif p == 'mid':
        for x in (1.5, 4.4):
            box(x, -1.8, .9, 2.1, .8, .07, 0xc49a68); [rod((x + a, -1.8 + b, 0), (x + a, -1.8 + b, .88), .03, 0xe8e2d6) for a in (-.95, .95) for b in (-.32, .32)]
            for i in range(6): X = x - .85 + i * .34; box(X, -1.95, 1.02, .08 if i % 2 else .2, .02, .16, 0x1c1e22, rough=.2); box(X, -1.963, 1.02, .068 if i % 2 else .185, .004, .14, pick([0x8fd0e0, 0xf0b080, 0xe0d8f0, 0xf0e0a0]), em=1.2)
        [stool(x, -2.3, .62, 0xc8c4bc, 0xb8854f) for x in (.9, 2.1, 3.9, 5.)]; [globe(x, 2.45, r=.13, glow=2.2) for x in (.9, 2.3, 3.7, 5.1)]
    else:
        for x, h in ((.7, .5), (1.5, .7), (2.3, .42), (4.4, .62), (5.2, .46)): box(x, 0, h / 2, .34, .3, h, 0xefeae0); box(x, -.02, h + .1, .1, .02, .2, 0x1c1e22, rough=.2); box(x, -.032, h + .1, .086, .004, .18, pick([0x7fc0d8, 0xe8a070, 0x9ad0a0, 0xf0d890]), em=1.2)
        ring(3.35, 0, .42, .12, .02, 0x2a2c30); [ball(3.35 + s * .12, 0, .36, .055, 0xc8703a, rz=.07) for s in (-1, 1)]; box(3.35, 0, .14, .3, .26, .28, 0xefeae0)
def super(p):
    if p == 'back':
        wall(0xd8cfba); box(3, .0, 2.62, 6.4, .1, .5, 0x5a7a46); [box(.7 + i * 1.15, -.06, 2.62, w, .01, .14, 0xf4ecd8) for i, w in enumerate((.8, .6, .85, .55, .7))]
        for lv in (.12, .52, .92, 1.32, 1.72, 2.1): shelf(0, 3.55, lv, y=-.14, d=.32, col=0xb8b4aa); pack(.03, 3.5, lv, y=-.18, hmin=.14, hmax=.3)
        for i in range(4): x = 3.95 + i * .56; box(x, -.1, 1.15, .53, .3, 2.2, 0x9aa4a6); box(x, -.26, 1.2, .45, .01, 1.9, 0xcfe4ea, em=1.1); [box(x + (k % 4 - 1.5) * .1, -.27, .5 + (k // 4) * .42, .08, .01, .28, pick(GOODS)) for k in range(16)]; rod((x + .2, -.3, .8), (x + .2, -.3, 1.6), .012, STEEL)
    elif p == 'mid':
        for x in (.8, 2.4): box(x, -1.9, .85, 1.05, .7, 1.7, 0xc8c2b4); [pack(x - .5, x + .5, z, y=-2.3, hmin=.16, hmax=.3) or shelf(x - .52, x + .52, z, y=-2.3, d=.24, col=0xb0aca2) for z in (.15, .52, .9, 1.28)]; box(x, -1.9, 1.86, 1.05, .1, .22, 0xc4592a)
        box(4.6, -1.7, .45, 1.9, .6, .9, 0x6f6a60); box(4.5, -1.75, .92, 1.6, .45, .04, 0x23262a); box(5.35, -1.7, 1.12, .3, .26, .3, 0x33373a); box(5.3, -1.85, 1.2, .2, .01, .14, 0x9fd8e0, em=1.4); rod((3.8, -1.7, .9), (3.8, -1.7, 2.0), .02, STEEL); box(3.8, -1.75, 2.05, .3, .06, .3, 0xf0d890, em=2.2); [box(4.1 + i * .22, -1.8, 1.0, .12, .12, .16, pick(GOODS)) for i in range(4)]
    else:
        for x in (.6, 1.6, 2.6, 4.2, 5.3): c = pick(FRUIT); box(x, 0, .16, .84, .3, .3, 0xa87844); [ball(x - .34 + (i % 7) * .113, -.02, .34 + (i // 7) * .085, .06, c, n=10) for i in range(21)]; box(x, -.17, .2, .3, .01, .14, 0xf4ecd0)
        [box(3.42 + (i % 2) * .16, 0, .1 + (i // 2) * .2, .15, .2, .19, pick(GOODS)) for i in range(8)]
def lobby(p):
    if p == 'back':
        wall(0xc4b08e); [box(.02 + i * 1.0, .085, 1.5, .02, .04, 3.2, 0x8f7e62) for i in range(7)]; [box(3, .085, z, 6.4, .04, .015, 0x8f7e62) for z in (1.05, 2.1)]
        for x in (.95, 2.05): box(x, .04, 1.12, .96, .1, 2.24, 0x6a4a2c, metal=.6, rough=.35); [box(x + d, -.02, 1.08, .4, .04, 2.1, 0xb08a54, metal=.8, rough=.3) for d in (-.21, .21)]; box(x, -.03, 2.32, .22, .03, .09, 0xffd9a0, em=3.)
        box(4.4, .02, 1.72, 1.9, .06, 1.15, 0x2f4a52); [box(3.75 + i * .33, -.02, 1.45 + (i * 37 % 5) * .13, .3, .03, .34 + (i * 23 % 4) * .12, c) for i, c in enumerate((0xd8923a, 0xb8482e, 0xe6d8b4, 0x5f8a80, 0xe0b45a))]; box(3, .0, 2.93, 6.4, .3, .05, 0xffe2b4, em=2.6)
    elif p == 'mid':
        box(4.4, -1.5, .54, 2.1, .6, 1.08, 0x4a3524); box(4.4, -1.56, 1.1, 2.24, .74, .06, 0xd8cdb6, rough=.25); box(4.4, -1.82, .5, 2.0, .02, .5, 0x7a5a38); box(4.9, -1.4, 1.26, .36, .03, .24, 0x23262a); flowers(3.75, -1.5, 1.1, .34); plant(.4, -1.7, 0, 1.5, n=80, pot=0x3a3a3a); plant(2.85, -1.3, 0, 1.3, n=70, pot=0x3a3a3a)
        for x in (1.1, 2.0): box(x, -2.1, .3, .66, .6, .28, 0x8a6a48); box(x, -1.85, .58, .66, .14, .44, 0x8a6a48); [box(x + d, -2.1, .45, .1, .6, .24, 0x7a5c3e) for d in (-.32, .32)]
        cyl(1.55, -2.3, 0, .2, .36, 0x33302c); [globe(x, 2.35, y=-1.7, r=.17, glow=2.4) for x in (1.0, 2.6, 4.2, 5.6)]
    else: [(box(x, 0, .2, .8, .3, .4, 0x55504a), [plant(x - .28 + i * .19, 0, .28, .6, n=20, spread=.35, pot=0x55504a) for i in range(4)]) for x in (.6, 5.4)]
def lunch(p):
    if p == 'back':
        wall(0xdcd4c0); tiles(.9, 1.75, 0xdfe6dc); box(3, -.15, .45, 6.4, .5, .9, 0x7a8a6a); box(3, -.17, .92, 6.4, .56, .05, 0xd8d0bc); [(box(.9 + i * 1.4, .0, 2.3, 1.28, .08, .74, 0x2a2c2a), scribble(.9 + i * 1.4, 2.3, 1.1, .6, y=-.05), box(1.24 + i * 1.4, -.05, 2.32, .34, .01, .3, c, em=.7)) for i, c in enumerate((0xc85a34, 0x7a9a44, 0xe0a840, 0xb8703a))]
        [cyl(.4 + i * .3, -.2, .95, .1, .22, c, n=18, rough=.2) for i, c in enumerate((0xe0a840, 0x7a9a44, 0xb83a44, 0xe8dcc0))]; box(2.4, -.2, 1.18, .7, .4, .46, STEEL, metal=1., rough=.3); [cyl(3.3 + i * .12, -.2, .95, .045, .3, 0xf4efe4, n=14) for i in range(5)]; [cyl(4.3, -.2, .95 + i * .05, .12, .04, 0xc8a060, n=20) for i in range(7)]; [cyl(4.65, -.2, .95 + i * .05, .12, .04, 0xf0e8d8, n=20) for i in range(5)]; plant(5.6, -.2, .95, .55)
    elif p == 'mid':
        counter(1.3, 5.2, front=0xb88a54, top=0xe6dfce); box(3.25, -1.45, 1.16, 3.7, .4, .06, STEEL, metal=1., rough=.3)
        for i in range(12): x = 1.6 + i * .3; box(x, -1.45, 1.18, .27, .36, .06, 0xd8d8d4); c = pick([0x7a9a3a, 0xc8402c, 0xe89a34, 0xf0e4c4, 0x8a3a5a, 0x4a7a3a, 0xe8c840, 0xe6835a]); [ball(x + R.uniform(-.09, .09), -1.5 + R.uniform(-.1, .1), 1.22, .045, c, n=8) for _ in range(9)]
        box(3.25, -1.72, 1.5, 3.8, .02, .02, STEEL); [rod((x, -1.7, 1.08), (x, -1.7, 1.5), .012, STEEL) for x in (1.4, 3.25, 5.1)]; box(5.0, -1.5, 1.2, .3, .24, .26, INK); [lamp(x, 2.0, col=0xc8703a, r=.17) for x in (1.8, 2.9, 4., 5.)]; stool(.5, -2.1, .72); stool(1.0, -2.2, .72)
    else:
        for i in range(5): x = .8 + i * .55; lathe(x, 0, .02, [(.07, 0), (.15, .1), (.155, .11)], pick([0xf0eadc, 0x3a4a4a, 0xc8703a]), n=20); [ball(x + R.uniform(-.1, .1), R.uniform(-.06, .06), .13, .045, pick([0x7a9a3a, 0xc8402c, 0xe89a34, 0xf0e4c4, 0xe6835a]), n=8) for _ in range(14)]
        plant(4.6, 0, .02, .55); plant(5.4, 0, .02, .7, n=50); box(3.75, 0, .26, .36, .03, .5, 0x2a2c2a); scribble(3.75, .27, .3, .42, y=-.022)
def clinic(p):
    if p == 'back':
        wall(0xdfe2d8); [box(3.3 + i * .085, .03, 1.5, .045, .05, 3.0, 0xc39a68) for i in range(32)]; cyl(4.65, -.0, 1.95, .34, .05, 0x5a948c, axis='y', n=40); [ball(4.65 + .17 * math.cos(a), -.05, 1.95 + .17 * math.sin(a), .11, 0xf2efe6, ry=.03, n=16) for a in (.5, 1.57, 2.64, 4.71)]; box(1.0, .03, 1.08, 1.0, .08, 2.16, 0xf0ece0); box(1.0, -.02, 1.08, .9, .04, 2.08, 0xb8c8be); box(1.0, -.05, 1.5, .5, .02, .9, 0xe8f0ea, em=.8); knob(1.36); frame(2.4, 1.75, .8, .6, 0x8ab0a4, col=0xc39a68); box(3, -.4, 3.0, 3.6, .3, .05, 0xfff4e0, em=3.)
    elif p == 'mid':
        box(4.5, -1.5, .54, 2.0, .6, 1.08, 0xf0ece2); box(4.5, -1.5, 1.1, 2.1, .72, .05, 0xc39a68); box(4.5, -1.82, .3, 2.0, .02, .5, 0x8fb4aa); box(4.9, -1.45, 1.27, .4, .03, .26, 0x33373a); plant(3.8, -1.5, 1.1, .4)
        for i in range(4): x = .6 + i * .66; box(x, -1.6, .44, .54, .5, .07, 0x5a948c); box(x, -1.36, .72, .54, .06, .46, 0x5a948c); [rod((x + d, -1.6, 0), (x + d, -1.6, .42), .018, STEEL) for d in (-.22, .22)]
    else: plant(.6, 0, 0, 1.1, n=70, pot=0xe8e2d4); plant(5.5, 0, 0, .8, n=50, pot=0xe8e2d4); box(3.1, 0, .5, .6, .04, .8, 0xc39a68); [box(2.93 + (i % 2) * .3, -.03, .3 + (i // 2) * .28, .2, .01, .24, pick([0x8ab0a4, 0xe8b070, 0xd8d0e0, 0xf0ece0])) for i in range(6)]
def cleaner(p):
    if p == 'back':
        wall(0xd4cab4); rail(.1, 5.9, z=2.72, y=-.3, step=.085); rail(.1, 5.9, z=1.55, y=-.3, step=.085); [box(.35 + i * .33, -.52, 2.1 - (i % 3) * .05, .3, .01, 1.0, 0xe4ecec, rough=.15) for i in range(0, 17, 2)]; [box(.3 + i * .31, -.53, 2.58, .07, .004, .1, pick([0xe8c840, 0xe07a8a, 0x8ac0d0])) for i in range(18)]
    elif p == 'mid':
        counter(1., 5., front=0x5a7a8a, top=0xe2dccc); box(4.4, -1.4, 1.2, .34, .3, .3, INK); box(4.4, -1.56, 1.24, .24, .01, .14, 0x9fd8c8, em=1.2); [box(1.6 + i * .06, -1.4, 1.08 + i * .045, .42, .32, .04, pick([0xf0ece2, 0xb8c8d8, 0xe0d0b8])) for i in range(6)]; rod((2.4, -1.4, 1.05), (2.4, -1.4, 1.75), .015, STEEL); rod((2.1, -1.4, 1.75), (2.9, -1.4, 1.75), .015, STEEL); [garment(2.25 + i * .24, -1.42, 1.7, .36, .62) for i in range(3)]; [lamp(x, 2.35, col=0xe8e2d4, r=.2) for x in (1.6, 3.2, 4.8)]
    else:
        dress(.8, 0, 0, 0x33343a, 1); dress(1.7, 0, 0, 0x7a3a3a, 0); box(3.1, 0, .16, .5, .2, .06, 0x2a2a2c); box(3.28, 0, .34, .1, .16, .34, 0x2a2a2c); box(3.08, 0, .5, .46, .14, .1, 0x2a2a2c); cyl(3.34, -.02, .44, .08, .03, STEEL, axis='x'); [cyl(4. + i * .16, 0, .0, .05, .16, pick([0xc8473a, 0xe0a030, 0x3f7f5a, 0x2f5f94, 0xe8dcc0]), n=14) for i in range(9)]; [cyl(4.08 + i * .16, 0, .17, .05, .16, pick([0x8a4a6a, 0xd9703a, 0x6aa0a8]), n=14) for i in range(7)]
def studio(p):
    if p == 'back':
        wall(0xd8c6a6); box(3, .05, 1.35, 5.7, .06, 2.2, 0xaebcba, rough=.1); [box(.15 + i * 1.14, .01, 1.35, .025, .05, 2.2, 0x8a7a60) for i in range(6)]; [rod((.2, -.14, z), (5.8, -.14, z), .024, 0xb8854f) for z in (.85, 1.08)]; [rod((x, .0, z), (x, -.14, z), .012, INK) for x in (.6, 2.2, 3.8, 5.4) for z in (.85, 1.08)]; box(3, -.3, 2.95, 5.6, .08, .05, 0xffe6bd, em=4.)
    elif p == 'mid': [box(x, -1.9, .02, .62, 1.6, .025, c) for x, c in ((.8, 0x6a8a8a), (1.9, 0xb87a5a), (3., 0x8a7a9a), (4.1, 0x7a9a6a))]; ball(5.2, -1.7, .33, .33, 0xc8885a, n=24, rough=.5); [globe(x, 2.45, r=.16) for x in (1.2, 3., 4.8)]; plant(5.7, -1.3, 0, 1.4, n=70)
    else: [cyl(.5 + (i % 5) * .17, 0, 0, .08, .62, pick([0x6a8a8a, 0xb87a5a, 0x8a7a9a, 0x7a9a6a, 0xd8b060]), n=18) for i in range(5)]; [box(1.8 + (i % 3) * .26, 0, .06 + (i // 3) * .11, .24, .14, .1, 0xc49a68) for i in range(6)]; plant(5.4, 0, 0, 1., n=60); plant(3.4, 0, 0, .5)
def sofas(p):
    if p == 'back':
        wall(0xa8957a); box(4.7, .02, 1.3, 2.2, .1, 2.2, 0x7a5a3c); [shelf(3.7, 5.7, z, y=-.1, d=.24, col=0x8a6a48) for z in (.4, .85, 1.3, 1.75, 2.2)]; books(3.75, 4.5, .85); books(4.9, 5.6, 1.3); [vase(x, -.1, z, h, c, b) for x, z, h, c, b in ((4.8, .85, .3, 0xe0d8c8, 0xc8a070), (4.0, 1.3, .32, 0x5a7a7a, 0x3a5a5a), (5.4, .4, .3, 0xb8683f, 0x8a4a2a), (4.4, 1.75, .28, 0xe0d8c8, 0xe0d8c8))]; plant(5.3, -.1, 1.75, .3); [frame(x, z, w, h, c) for x, z, w, h, c in ((1.0, 1.9, .9, .7, 0xd8a868), (2.1, 1.75, .7, 1.0, 0x5a7a80))]
    elif p == 'mid':
        c = 0xb8683f; box(1.9, -1.8, .3, 2.1, .85, .3, c); box(1.9, -1.45, .66, 2.1, .24, .55, c); [box(1.9 + d, -1.8, .46, .24, .85, .34, c) for d in (-1.05, 1.05)]; [box(1.9 + d, -1.85, .5, .9, .7, .14, 0xc67a4e) for d in (-.46, .46)]; [box(x, -1.62, .74, .4, .14, .38, q, rot=.2) for x, q in ((1.2, 0xe8dcc0), (2.6, 0x4a6a6a))]; box(4.7, -1.8, .3, .8, .75, .28, 0x4a6a6a); box(4.7, -1.5, .66, .8, .2, .6, 0x4a6a6a); [box(4.7 + d, -1.8, .45, .14, .75, .3, 0x3f5c5c) for d in (-.4, .4)]; cyl(3.35, -2.2, .34, .42, .04, 0x9a6a3c, n=28); [rod((3.35 + d, -2.2, 0), (3.35 + d * .6, -2.2, .34), .02, INK) for d in (-.3, .3)]; vase(3.3, -2.2, .38, .28)
        rod((.45, -1.6, 0), (.45, -1.6, 1.55), .016, INK); lathe(.45, -1.6, 1.5, [(.24, 0), (.15, .32)], 0xf4e0b4, n=20, em=2.2); [globe(x, 2.4, r=.2, glow=1.8) for x in (3.2, 5.2)]; box(2.4, -2.1, .01, 3.6, 1.5, .015, 0xd8c8a8)
    else: chair(.8, 0, 0x9a6a3c, seat=0xe0d4bc); cyl(1.6, 0, .5, .24, .03, 0x9a6a3c, n=24); rod((1.6, 0, 0), (1.6, 0, .5), .025, INK); lathe(1.6, 0, .53, [(.05, 0), (.09, .1), (.03, .22)], 0x5a7a7a, n=18); lathe(1.6, 0, .74, [(.17, 0), (.11, .2)], 0xf4e0b4, n=20, em=1.8); vase(4.5, 0, 0, .6, 0xb8683f, 0x8a4a2a); vase(5.0, 0, 0, .4, 0xe0d8c8, 0x8a7a60); plant(5.6, 0, 0, .8, n=50)
ROOMS = {f.__name__: f for f in (cafe, restaurant, chinese, taqueria, bar, grocery, clothes, beauty, laundry, bakery, office, bookshop, goods, gallery, pharmacy, hotel, bikes, florist, herbs, gym, phones, super, lobby, lunch, clinic, cleaner, studio, sofas)}
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 48; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    try: pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; s.cycles.device = 'GPU'
    except Exception as e: print('cpu', e)
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value = (1, .93, .82, 1); b.inputs[1].default_value = .32
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 6; o = bpy.data.objects.new('c', c); s.collection.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0); s.camera = o
    for x in (1.2, 3., 4.8): l = bpy.data.lights.new('l', 'AREA'); l.energy = 62; l.size = 1.1; l.color = (1, .86, .66); q = bpy.data.objects.new('l', l); q.location = (x, -1.5, 2.95); q.rotation_euler = (math.radians(-22), 0, 0); s.collection.objects.link(q); q.visible_camera = False
    l = bpy.data.lights.new('f', 'AREA'); l.energy = 40; l.size = 5; q = bpy.data.objects.new('f', l); q.location = (3, -6, 2.2); q.rotation_euler = (math.radians(80), 0, 0); s.collection.objects.link(q); q.visible_camera = False
    return s, o
def pane(x0, x1, z0, z1, col, w=.06, y=0., d=.05, **k): [box((x0 + x1) / 2, y, z, x1 - x0 - 2 * w, d, w, col, **k) for z in (z0 + w / 2, z1 - w / 2)]; [box(x, y, (z0 + z1) / 2, w, d, z1 - z0, col, **k) for x in (x0 + w / 2, x1 - w / 2)]
def knob(x, z=1.02, col=BRASS): box(x, -.045, z, .05, .01, .2, col, metal=.9, rough=.3); ball(x, -.09, z, .03, col, metal=.9, rough=.25)
def door(k, x):     # 1.05 m wide, 2.15 m high, glass left open
    a, b, m = x, x + 1.05, x + .525
    if k == 0: c = 0x2f5548; pane(a, b, 0, 2.15, c, .13); box(m, 0, .45, .8, .045, .64, c); pane(m - .34, m + .34, .3, .7, 0x26463b, .05, y=-.02); knob(b - .07); box(m, -.04, .17, .75, .01, .2, BRASS, metal=.9, rough=.3)
    if k == 1: c = 0xa8adaf; pane(a, b, 0, 2.15, c, .07, metal=.7, rough=.35); box(m, 0, .12, 1., .05, .2, c, metal=.7, rough=.35); box(m, -.05, 1.02, .95, .05, .07, c, metal=.7, rough=.3); box(m, -.01, 1.5, .24, .01, .16, 0xe8e2d0); box(m, -.02, 1.5, .18, .005, .02, 0xb03028)
    if k == 2: c = 0x6a3f24; box(m, .02, 1.075, 1.05, .04, 2.15, c, rough=.35); [pane(q - .2, q + .2, z0, z1, 0x57321b, .045, y=-.02) or box(q, -.01, (z0 + z1) / 2, .24, .03, z1 - z0 - .16, 0x7a4a2c, rough=.35) for q in (m - .24, m + .24) for z0, z1 in ((.15, .85), (1.05, 1.95))]; knob(a + .08); box(m, -.02, .95, .3, .02, .07, BRASS, metal=.9, rough=.3)
    if k == 3: c = 0x9a2a20; [pane(q - .26, q + .26, 0, 2.15, c, .09) or box(q, 0, .4, .36, .05, .6, c) or box(q, 0, .74, .5, .055, .1, c) or [box(q, 0, z, .4, .03, .03, c) for z in (1.2, 1.6)] or box(q, 0, 1.4, .03, .03, 1.3, c) for q in (m - .262, m + .262)]; [ring(m + s * .08, -.05, 1.05, .05, .012, 0xd8a840, metal=.8) for s in (-1, 1)]; [ball(m + s * .4, -.03, z, .025, 0xd8a840, metal=.8) for s in (-1, 1) for z in (.2, .3, .4, .5, .6)]
    if k == 4: c = 0x2a2422; n = 40; r = .19; zc = 1.52; box(m, .02, .62, 1.05, .05, 1.24, c); box(m, .02, 1.98, 1.05, .05, .34, c); [box(m + s * .375, .02, zc + .02, .3, .05, .62, c) for s in (-1, 1)]; ring(m, -.01, zc, .23, .045, BRASS, metal=.9, rough=.3); [box(m + s * .2, .025, zc + t * .24, .13, .04, .22, c) for s in (-1, 1) for t in (-1, 1)]; box(m, -.03, .14, .95, .01, .26, BRASS, metal=.9, rough=.35); rod((b - .12, -.07, .85), (b - .12, -.07, 1.3), .018, BRASS, metal=.9, rough=.3); [box(m, -.012, z, .85, .02, .03, 0x3a322e) for z in (.35, 1.1)]
    if k == 5: c = 0xe8e2d4; box(m, .06, 1.075, 1.05, .02, 2.15, 0x5a6a72); pane(m - .3, m + .3, 1.2, 1.95, 0x4a5a62, .05, y=.04); box(m, .05, 1.57, .5, .02, .66, 0x1c242a, rough=.1); pane(a, b, 0, 2.15, INK, .045, y=-.05); [rod((a + .05 + i * .095, -.05, .02), (a + .05 + i * .095, -.05, 2.12), .009, INK) for i in range(11)]; [rod((a, -.05, z), (b, -.05, z), .011, INK) for z in (.7, 1.45)]; [ring(a + .1 + i * .19, -.05, 1.07, .085, .009, INK, n=18, m=5) for i in range(5)]; box(b - .1, -.06, 1.05, .1, .03, .2, 0x8a8a86, metal=.7)
    if k == 6: c = 0x1f2224; pane(a, b, 0, 2.15, c, .05); box(m, 0, 1.45, .95, .04, .035, c); rod((b - .12, -.08, .6), (b - .12, -.08, 1.6), .024, 0xb8844a); [rod((b - .12, 0, z), (b - .12, -.08, z), .01, c) for z in (.7, 1.5)]
    if k == 7: c = 0x7d8585; box(m, .02, 1.075, 1.05, .04, 2.15, c, rough=.5); [box(m, -.005, .3 + i * .05, .6, .02, .022, 0x5a6262) for i in range(7)]; box(b - .1, -.03, 1.02, .08, .05, .16, STEEL, metal=.8); box(m, -.004, 1.65, .4, .004, .26, 0xd8c23a); box(m, -.008, 1.68, .3, .004, .05, INK); box(m, -.008, 1.6, .24, .004, .025, INK); box(m, .0, .12, .98, .01, .2, 0x5a6262)
def produce(i, x, z):    # half a metre of goods seen from above
    U = lambda a=.23: (x + R.uniform(-a, a), R.uniform(-.05, .05), z + R.uniform(-a, a))
    def pile(c, r, n, el=1., tip=None, jit=.1):
        for _ in range(n):
            p = U(.25); q = hx(c); f = R.uniform(1 - jit, 1 + jit * .5); q = tuple(min(1, v * f) for v in q)
            if el == 1.: ball(p[0], p[1], p[2], r, q, n=12, rough=.35)
            else: a = R.uniform(0, 3.14); d = np.array((math.cos(a), 0, math.sin(a))) * r * el; rod(tuple(np.array(p) - d), tuple(np.array(p) + d), r, q, n=10, rough=.4); [ball(*(np.array(p) + d * s), r, q if tip is None or s < 0 else hx(tip), n=10, rough=.4) for s in (-1, 1)]
            tip is not None and el == 1. and ball(p[0] + r * .2, p[1] - r * .93, p[2] + r * .2, r * .18, hx(tip), n=6)
    def greens(stem, leaf, n, l=.2, w=.05):
        for _ in range(n):
            p = np.array(U(.24)); a = R.uniform(-.6, .6) + (0 if R.random() < .5 else 3.14); d = np.array((math.sin(a), 0, math.cos(a))); s = np.array((d[2], 0, -d[0])); y = R.uniform(-.07, .02)
            for q in (-.6, 0, .6): e = d + s * q * .6; e /= np.linalg.norm(e); t = np.array((e[2], 0, -e[0])); b0 = p + (0, y, 0); rod(tuple(b0), tuple(b0 + e * l * .5), .014, hx(stem), n=6); m = b0 + e * l * .75 + (0, -.02, 0); c = tuple(min(1, v * R.uniform(.75, 1.15)) for v in hx(leaf)); add([tuple(b0 + e * l * .35), tuple(m - t * w), tuple(b0 + e * l * 1.15), tuple(m + t * w)], [(0, 1, 2, 3)], c, rough=.5)
    box(x, .2, z, .52, .1, .52, 0x4a3a28)
    [lambda: pile(0xe8821e, .045, 190, tip=0x5a7a2a), lambda: pile(0xb8261f, .045, 190, tip=0x4a3018, jit=.25), lambda: pile(0xecc830, .036, 260, 1.4), lambda: pile(0x8ab030, .036, 260), lambda: greens(0xeef0dc, 0x3f7a34, 90), lambda: greens(0xe6ecc4, 0xb8cc6a, 80, .2, .07), lambda: greens(0x9ab86a, 0x2f5f2c, 100, .16, .06), lambda: pile(0xd2301f, .04, 220, tip=0x3f7a2a), lambda: pile(0xe8a22a, .05, 130, 1.5, 0xb8401f), lambda: pile(0x4a2350, .042, 120, 2.6, 0x3f7a34), lambda: pile(0xe0701e, .022, 260, 5., 0x4f8a34), lambda: pile(0xf0d048, .026, 170, 3.6, 0x6a5a2a), lambda: pile(0xc88a4a, .045, 180, tip=0x8a5a2a), lambda: pile(0xb09068, .032, 230, 1.6, jit=.2), lambda: pile(0xf2ece0, .03, 300, 1.2), lambda: pile(0x9a3f7a, .05, 170, tip=0xe8c8a0)][i]()
SPECIAL = {'doors': (4.2, 4.3, 1024, 1048), 'produce': (2., 2., 1024, 1024)}
def flush(s):
    for k, (v, fc, sm) in parts.items():
        m = bpy.data.materials.new('m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*lin(k[0]), 1); b.inputs['Roughness'].default_value = k[1]; b.inputs['Metallic'].default_value = k[3]
        if k[2]: b.inputs['Emission Color'].default_value = (*lin(k[0]), 1); b.inputs['Emission Strength'].default_value = k[2]
        me = bpy.data.meshes.new('m'); me.from_pydata(v, [], fc); me.polygons.foreach_set('use_smooth', sm); me.materials.append(m); s.collection.objects.link(bpy.data.objects.new('o', me))
for name, (w, h, rx, ry) in SPECIAL.items():
    if WANT and name not in WANT: continue
    s, cam = setup(); parts.clear(); R.seed(name)
    for o in list(s.collection.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    l = bpy.data.lights.new('k', 'AREA'); l.energy = 260; l.size = 3; q = bpy.data.objects.new('k', l); q.location = (w / 2 - 2., -4, h + 2.2); q.rotation_euler = (math.radians(52), 0, math.radians(-24)); s.collection.objects.link(q); s.world.node_tree.nodes['Background'].inputs[1].default_value = .8; s.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    if name == 'doors': [door(i, (i % 4) * 1.05) for i in range(4)]; parts2 = dict(parts); parts.clear(); [door(i, (i % 4) * 1.05) for i in range(4, 8)]; up = {k: [[(v[0], v[1], v[2] + 2.15) for v in p[0]], p[1], p[2]] for k, p in parts.items()}; parts.clear(); parts.update(parts2); flush(s); parts.clear(); parts.update(up)
    else: [produce(i, .25 + (i % 4) * .5, .25 + (i // 4) * .5) for i in range(16)]
    flush(s); cam.data.ortho_scale = max(w, h); cam.location = (w / 2, -8, h / 2); s.render.resolution_x = rx; s.render.resolution_y = ry; s.render.filepath = os.path.join(OUT, f'{name}.png'); bpy.ops.render.render(write_still=True)
for name, f in ROOMS.items():
    if WANT and name not in WANT: continue
    for p in ('back', 'mid', 'near'):
        s, cam = setup(); parts.clear(); R.seed(name + p); f(p); flush(s)
        near = p == 'near'; cam.location = (3, -8, .75 if near else 1.5); s.render.resolution_x = 1024; s.render.resolution_y = 256 if near else 512; s.render.filepath = os.path.join(OUT, f'{name}_{p}.png'); bpy.ops.render.render(write_still=True)
