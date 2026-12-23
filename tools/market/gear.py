"""Everything of the market that is not fruit: crates, buckets of flowers, food carts, folding tables with goods, racks, tents. Own shapes, each in a fine and a coarse version, with baked shade.
  Blender -b --python tools/market/gear.py -- <work folder>      writes <work>/gear.npz: <part>_<f|c>_{p,n,ao,c,m,uv,cell,t}. Metres, y up, the front looks to +z (as in the game).
Kinds of surface (m): 0 matt, 1 painted or plastic, 2 metal, 3 fruit, 4 cloth the sun shines through (stripes: r = how much of the colour, g = shade), 5 glass, 6 lamp, 7 leaves (cut out by alpha), 8 food that glistens"""
import sys, os, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
W = sys.argv[sys.argv.index('--') + 1]
CELLS = ['plain', 'wood', 'card', 'steel', 'turf', 'weave', 'stripe', 'picado', 'leaf', 'marigold', 'rose', 'sunflower', 'daisy', 'plant', 'onions', 'bacon', 'cup', 'cases', 'sock', 'print1', 'print2', 'print3', 'print4', 'jean', 'pops', 'gum', 'shades', 'husk', 'straw', 'ribs', 'plaid', 'crate', 'sElotes', 'sTamales', 'sFruta', 'sDogs', 'sHelados', 'sFlores']
MATT, PAINT, METAL, FRUIT, CLOTH, GLASS, LAMP, LEAF, FOOD = range(9); pi = math.pi; rng = np.random.default_rng(5)
col = lambda h: ((h >> 16) / 255, (h >> 8 & 255) / 255, (h & 255) / 255) if isinstance(h, int) else tuple(h)
class K:
    def __init__(s): s.P, s.N, s.C, s.M, s.U, s.L, s.T = [], [], [], [], [], [], []
    def v(s, p, n, c, m, uv, cell): s.P.append(p); s.N.append(n); s.C.append(c); s.M.append(m); s.U.append(uv); s.L.append(CELLS.index(cell)); return len(s.P) - 1
    def quad(s, a, b, c, d, co=0xffffff, m=0, cell='plain', uv=(0, 0, 1, 1), two=False):
        """Corners run anticlockwise seen from the front; uv: left, bottom, right, top (v goes up)."""
        a, b, c, d = map(np.array, (a, b, c, d)); n = np.cross(b - a, d - a); n = n / (np.linalg.norm(n) or 1); co = col(co); u0, v0, u1, v1 = uv; q = [s.v(tuple(p), tuple(n), co, m, t, cell) for p, t in ((a, (u0, v0)), (b, (u1, v0)), (c, (u1, v1)), (d, (u0, v1)))]; s.T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        if two: s.quad(b, a, d, c, co, m, cell, (u1, v0, u0, v1))
    def box(s, x0, y0, z0, x1, y1, z1, co=0xffffff, m=0, cell='plain', k=1., no='', rot=None, at=(0, 0, 0), along='x'):
        """k: how many metres of the picture; no: sides left out (l r b t d u = left right back front down up); rot: (x, y, z) angles round `at`."""
        R = euler(rot) if rot else None; o = np.array(at); f = lambda x, y, z: tuple(R @ (np.array((x, y, z)) - o) + o) if rot else (x, y, z); r = rng.random(2)
        def uv(w, h):
            w, h = min(w / k, 1), min(h / k, 1); a, b = r[0] * (1 - w), r[1] * (1 - h); return (a, b, a + w, b + h)
        X, Y, Z = x1 - x0, y1 - y0, z1 - z0
        if 't' not in no: s.quad(f(x0, y0, z1), f(x1, y0, z1), f(x1, y1, z1), f(x0, y1, z1), co, m, cell, uv(X, Y))
        if 'b' not in no: s.quad(f(x1, y0, z0), f(x0, y0, z0), f(x0, y1, z0), f(x1, y1, z0), co, m, cell, uv(X, Y))
        if 'l' not in no: s.quad(f(x0, y0, z0), f(x0, y0, z1), f(x0, y1, z1), f(x0, y1, z0), co, m, cell, uv(Z, Y))
        if 'r' not in no: s.quad(f(x1, y0, z1), f(x1, y0, z0), f(x1, y1, z0), f(x1, y1, z1), co, m, cell, uv(Z, Y))
        if 'u' not in no: s.quad(f(x0, y1, z1), f(x1, y1, z1), f(x1, y1, z0), f(x0, y1, z0), co, m, cell, uv(X, Z))
        if 'd' not in no: s.quad(f(x0, y0, z0), f(x1, y0, z0), f(x1, y0, z1), f(x0, y0, z1), co, m, cell, uv(X, Z))
    def loft(s, rings, co=0xffffff, m=0, cell='plain', uv=(0, 0, 1, 1), closed=True, caps='', smooth=True, flip=False, cols=None):
        """Skins a row of rings (each n points); caps: a = first, b = last."""
        R = np.array(rings, float); n, w = R.shape[:2]; nn = w + (1 if closed else 0); G = np.zeros((n, nn, 3)); A = R[:, np.arange(nn) % w]
        for i in range(n):
            for j in range(nn):
                du = A[i, (j + 1) % w if closed else min(j + 1, nn - 1)] - A[i, (j - 1) % w if closed else max(j - 1, 0)]; dv = A[min(i + 1, n - 1), j] - A[max(i - 1, 0), j]; q = np.cross(du, dv)
                if np.linalg.norm(q) < 1e-10: c0 = R[i].mean(0); q = A[i, j] - c0; q = q if np.linalg.norm(q) > 1e-9 else (R[i] - R[n - 1 - i]).mean(0)
                G[i, j] = q / (np.linalg.norm(q) or 1) * (-1 if flip else 1)
        co = col(co); o = len(s.P); u0, v0, u1, v1 = uv
        for i in range(n):
            for j in range(nn): s.v(tuple(A[i, j]), tuple(G[i, j]), col(cols[i]) if cols else co, m, (u0 + (u1 - u0) * j / (nn - 1), v0 + (v1 - v0) * i / (n - 1)), cell)
        for i in range(n - 1):
            for j in range(nn - 1):
                a, b, c, d = o + i * nn + j, o + i * nn + j + 1, o + (i + 1) * nn + j + 1, o + (i + 1) * nn + j; t = [(a, b, c), (a, c, d)]; s.T += [q[::-1] for q in t] if flip else t
        for c in caps:
            r = R[0] if c == 'a' else R[-1]; mid = r.mean(0); q = np.cross(r[1] - r[0], r[2] - r[0]); q = q / (np.linalg.norm(q) or 1) * (-1 if c == 'a' else 1) * (-1 if flip else 1); cc = col(cols[0 if c == 'a' else -1]) if cols else co; a = r - mid; ax = a[0] / (np.linalg.norm(a[0]) or 1); ay = np.cross(q, ax); rad = np.linalg.norm(a, axis=1).max() or 1; f = lambda p: (.5 + .48 * float((p - mid) @ ax) / rad, .5 + .48 * float((p - mid) @ ay) / rad); o = s.v(tuple(mid), tuple(q), cc, m, (.5, .5), cell); ids = [s.v(tuple(p), tuple(q), cc, m, f(p), cell) for p in r]
            for j in range(w): a, b = ids[j], ids[(j + 1) % w]; s.T.append((o, b, a) if (c == 'a') != flip else (o, a, b))
    def lathe(s, prof, n=10, at=(0, 0, 0), axis='y', caps='', **k):
        """Turned shape; prof: (radius, height) from below."""
        a = -np.arange(n) / n * 2 * pi; ring = lambda r, h: [(r * math.cos(t), h, r * math.sin(t)) for t in a]; f = {'y': lambda p: p, 'x': lambda p: (p[1], p[0], -p[2]), 'z': lambda p: (p[0], -p[2], p[1])}[axis]; s.loft([[tuple(np.array(f(p)) + at) for p in ring(r, h)] for r, h in prof], caps=caps, **k)
    def cyl(s, a, b, r, n=6, r2=None, caps='', **k):
        a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); e = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)); e /= np.linalg.norm(e); f = np.cross(d, e); t = np.arange(n) / n * 2 * pi; ring = lambda c, q: [tuple(c + (e * math.cos(x) + f * math.sin(x)) * q) for x in t]; s.loft([ring(a, r), ring(b, r if r2 is None else r2)], caps=caps, **k)
    def tube(s, pts, r, n=5, **k): [s.cyl(a, b, r, n, **k) for a, b in zip(pts, pts[1:])]
    def ball(s, c, r, n=8, m_=5, sq=(1, 1, 1), half=False, **k): t = np.linspace(-pi / 2 * (0 if half else 1), pi / 2, m_); s.loft([[(c[0] + r * sq[0] * math.cos(q) * math.cos(-a), c[1] + r * sq[1] * math.sin(q), c[2] + r * sq[2] * math.cos(q) * math.sin(-a)) for a in np.arange(n) / n * 2 * pi] for q in t], **k)
    def add(s, o, at=(0, 0, 0), rot=(0, 0, 0), k=1., tint=None):
        R = euler(rot); n = len(s.P); s.P += [tuple(R @ (np.array(p) * k) + at) for p in o.P]; s.N += [tuple(R @ np.array(p)) for p in o.N]; s.C += [tuple(np.array(c) * col(tint)) if tint is not None else c for c in o.C]; s.M += o.M; s.U += o.U; s.L += o.L; s.T += [(a + n, b + n, c + n) for a, b, c in o.T]
def euler(r): (a, b, c) = r; X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Y @ X @ Z
PARTS = {}
def part(f): PARTS[f.__name__] = f; return f
CW, CD, RIM = .47, .39, .13; SS, ALU, DARK, WHITE = 0xc9ccd0, 0xb8bcc0, 0x24262a, 0xf4f3ee

# --- what the fruit lies in: inside CW x CD, rim RIM high
@part
def wood(k, f):
    c = 0xffffff; a, b, t = CW / 2, CD / 2, .008
    if not f: k.box(-a - t, 0, -b - t, a + t, RIM, b + t, c, 0, 'wood', no='ud'); return
    for y in (.004, .072):
        for s in (-1, 1): k.box(-a - t, y, s * (b + t) - t / 2, a + t, y + .054, s * (b + t) + t / 2, c, 0, 'wood')
    for s in (-1, 1): k.box(s * (a + t * .5) - t, 0, -b - t, s * (a + t * .5) + t, RIM + .008, b + t, c, 0, 'wood', no='d')
    k.box(-a, .0, -b, a, .006, b, 0x8a7a66, 0, 'wood', no='dlrbt')
@part
def carton(k, f):
    a, b, t = CW / 2, CD / 2, .005; k.box(-a - t, 0, -b - t, a + t, RIM + .012, b + t, 0xffffff, 0, 'card', no='ud')
    if f:
        for s in (-1, 1): k.quad(*[(-s * a, RIM + .012, s * b), (-s * a, 0, s * b), (s * a, 0, s * b), (s * a, RIM + .012, s * b)][::1], 0xcfc4b4, 0, 'card'); k.quad((s * a, RIM + .012, -s * -b), (s * a, 0, -s * -b), (s * a, 0, -s * b), (s * a, RIM + .012, -s * b), 0xcfc4b4, 0, 'card')
        k.box(-a - t, RIM + .008, b, a + t, RIM + .012, b + t * 2, 0xe8dcc8, 0, 'card')
@part
def plastic(k, f):
    a, b, t = CW / 2, CD / 2, .007; k.box(-a - t, 0, -b - t, a + t, RIM, b + t, 0xffffff, 1, 'crate', k=.48, no='ud')
    if f: [k.box(-a - t * 2, RIM - .012, s * (b + t) - .008, a + t * 2, RIM + .006, s * (b + t) + .008, 0xffffff, 1) for s in (-1, 1)]; [k.box(s * (a + t) - .008, RIM - .012, -b, s * (a + t) + .008, RIM + .006, b, 0xffffff, 1) for s in (-1, 1)]
@part
def foam(k, f):
    a, b, t = CW / 2, CD / 2, .018; k.box(-a - t, 0, -b - t, a + t, RIM, b + t, 0xf6f7f5, 0, 'plain', no='ud')
    if f: [k.box(-a - t, RIM - .02, s * (b + t / 2) - t / 2, a + t, RIM + .004, s * (b + t / 2) + t / 2, 0xfafbf9, 0) for s in (-1, 1)]; [k.box(s * (a + t / 2) - t / 2, RIM - .02, -b, s * (a + t / 2) + t / 2, RIM + .004, b, 0xfafbf9, 0) for s in (-1, 1)]

# --- flowers: a bucket with a bunch in it
def bunch(k, f, cell, tints, n, r, h, spread, leaf=0x5f8a3a, dome=.55, size=1.):
    k.lathe([(.115, 0), (.145, .30), (.152, .30), (.152, .315)] if f else [(.115, 0), (.15, .31)], 12 if f else 7, co=0xffffff, m=1); R = np.random.default_rng(n)
    if f: k.lathe([(.138, .30), (.0, .28)], 10, co=0x20301c, m=0)
    m = n if f else max(5, n // 3); kk = 1 if f else 1.75
    for i in range(m):
        q = math.sqrt((i + .5) / m); a = i * 2.39996 + R.random() * .3; x, z = q * spread * math.cos(a), q * spread * math.sin(a); y = h - q * q * h * .3 + R.uniform(-.03, .03); t = np.array((x * 1.15, spread * 1.15, z * 1.15)); t = t / np.linalg.norm(t); e = np.cross(t, (0, 0, 1)); e = e / np.linalg.norm(e); g = np.cross(e, t); rr = r * kk * R.uniform(.85, 1.12); w = 8 if f else 5; c = tints[i % len(tints)]; s = [np.array((x, y, z)) + (e * math.cos(b) + g * math.sin(b)) * rr for b in np.arange(w) / w * 2 * pi]
        o = k.v(tuple(np.array((x, y, z)) + t * rr * dome), tuple(t), col(c), 0, (.5, .5), cell); ids = []
        for b, p in zip(np.arange(w) / w * 2 * pi, s): nn = (p - np.array((x, y, z))) / rr * .75 + t * .55; ids.append(k.v(tuple(p), tuple(nn / np.linalg.norm(nn)), tuple(np.array(col(c)) * .82), 7 if cell in ('sunflower', 'daisy') else 0, (.5 + .49 * math.cos(b), .5 + .49 * math.sin(b)), cell))
        k.M[o] = 7 if cell in ('sunflower', 'daisy') else 0
        for j in range(w): k.T.append((o, ids[(j + 1) % w], ids[j]) if np.dot(np.cross(np.array(k.P[ids[(j + 1) % w]]) - k.P[o], np.array(k.P[ids[j]]) - k.P[o]), t) > 0 else (o, ids[j], ids[(j + 1) % w]))
        if f and dome > .4: k.lathe([(.0, 0), (rr * .9, rr * .3)], 5, at=(x - t[0] * rr * .3, y - rr * .35, z - t[2] * rr * .3), co=leaf, m=0)
    for i in range(9 if f else 4): a = i / (9 if f else 4) * 2 * pi; c, s = math.cos(a), math.sin(a); w = spread * .75; b = spread * .55; k.quad((c * b - s * w, .24, s * b + c * w), (c * b + s * w, .24, s * b - c * w), (c * spread * 1.05 + s * w, h * .97, s * spread * 1.05 - c * w), (c * spread * 1.05 - s * w, h * .97, s * spread * 1.05 + c * w), leaf, 7, 'leaf', two=True)
@part
def marigolds(k, f): bunch(k, f, 'marigold', (0xffa21a, 0xff8a10, 0xffb52e, 0xf47808), 30, .042, .60, .19)
@part
def roses(k, f): bunch(k, f, 'rose', (0xd6203a, 0xe23048, 0xc01830, 0xf08098, 0xf8e8e0), 24, .031, .66, .16)
@part
def sunflowers(k, f): bunch(k, f, 'sunflower', (0xffffff,), 11, .078, .70, .19, dome=.18)
@part
def daisies(k, f): bunch(k, f, 'daisy', (0xffffff, 0xf6c8e8, 0xfff0a0, 0xe8a0d8, 0xffffff), 34, .034, .58, .18, dome=.2)

# --- umbrellas: eight panels, every second one in the second colour (vertex colour r = 1 or 0 picks it when a stand is put together)
def shade(k, f, R, h, dip, val, pole=.018):
    n = 8; T_ = [(1, 1, 1), (.02, .02, .02)]
    for i in range(n):
        a, b = i / n * 2 * pi + pi / 8, (i + 1) / n * 2 * pi + pi / 8; pt = lambda r, y, t: (r * R * math.cos(t), y, r * R * math.sin(t)); c = T_[i % 2]; rows = [(0.02, h), (.55, h - dip * .42), (1, h - dip)] if f else [(0.02, h), (1, h - dip)]
        for (r0, y0), (r1, y1) in zip(rows, rows[1:]):
            m0, m1 = (y0 - (.02 * r0 if f else 0)), (y1 - (.02 * r1 if f else 0)); k.quad(pt(r1, y1, b), pt(r1, y1, a), pt(r0, y0, a), pt(r0, y0, b), c, 4, 'weave', two=True)
        k.quad(pt(1.0, h - dip - val, b), pt(1.0, h - dip - val, a), pt(1, h - dip, a), pt(1, h - dip, b), tuple(np.array(c) * .9), 4, 'weave', two=True)
        if f: k.cyl(pt(.05, h - .05, a), pt(.98, h - dip - .015, a), .005, 3, co=0xd0d2d4, m=2)
    k.cyl((0, .1, 0), (0, h, 0), pole, 6 if f else 4, co=0xd8dade, m=2); k.ball((0, h + .015, 0), .03, 6, 4, co=0xd8dade, m=1)
@part
def umbrella(k, f): shade(k, f, 1.12, 2.42, .34, .13)
@part
def parasol(k, f): shade(k, f, .82, 2.18, .26, .1)

# --- wheels and such
def bike(k, f, at, r=.32):
    n = 18 if f else 10; a = np.arange(n) / n * 2 * pi; x, y, z = at
    for q, w, c, m in ((r, .018, 0x1c1c1e, 0), (r - .03, .012, 0xd0d3d6, 2)) if f else ((r, .02, 0x1c1c1e, 0),):
        ring = lambda R, Z: [(x + R * math.cos(-t), y + R * math.sin(-t), z + Z) for t in a]; k.loft([ring(q - w, 0), ring(q, -w), ring(q + w * .6, 0), ring(q, w), ring(q - w, 0)], co=c, m=m)
    if f: [k.cyl((x, y, z + .02 * (-1) ** i), (x + (r - .04) * math.cos(t), y + (r - .04) * math.sin(t), z), .0022, 3, co=0xc8ccd0, m=2) for i, t in enumerate(np.arange(14) / 14 * 2 * pi)]
    k.cyl((x, y, z - .035), (x, y, z + .035), .02, 6, caps='ab', co=0x9a9ea2, m=2)
def caster(k, at, r=.06, w=.035): x, y, z = at; k.cyl((x, r, z - w / 2), (x, r, z + w / 2), r, 10, caps='ab', co=0x2a2a2c, m=0); k.box(x - .015, r, z - w, x + .015, y, z + w, 0x9a9ea2, 2, no='ud')
def bottle(k, at, r, h, c, cap=0xf0f0ea, n=8): k.lathe([(r * .92, 0), (r, h * .08), (r, h * .62), (r * .45, h * .8), (r * .3, h * .84)], n, at=at, co=c, m=1); k.lathe([(r * .34, h * .82), (r * .3, h * .9), (r * .1, h)], 6, at=at, co=cap, m=1, caps='b')
def jar(k, at, r, h, c, lid): k.lathe([(r, 0), (r, h * .86)], 9, at=at, co=c, m=1); k.lathe([(r * .95, h * .84), (r * .95, h)], 9, at=at, co=lid, m=1, caps='b')
def rbox(k, x0, y0, z0, x1, y1, z1, r, co=0xffffff, m=1, cell='plain', uv=(0, 0, 1, 1), n=2):
    """Box with rounded upright edges and slightly rounded top."""
    q = []; cx, cz, X, Z = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    def ring(inset, y):
        o = []
        for sx, sz, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 3 * pi / 2)): o += [(cx + sx * (X - r) + (r - inset) * math.cos(a0 + pi / 2 * t / n), y, cz + sz * (Z - r) + (r - inset) * math.sin(a0 + pi / 2 * t / n)) for t in range(n + 1)]
        return o[::-1]
    k.loft([ring(r * .4, y0), ring(0, y0 + r * .4), ring(0, y1 - r * .5), ring(r * .5, y1)], co=co, m=m, cell=cell, uv=uv, caps='b')
def counter(k, f, X, Z, y0, y1, tint=SS):
    """The steel body of a cart with a worktop."""
    k.box(-X, y0, -Z, X, y1 - .03, Z, tint, 2, 'steel'); k.box(-X - .03, y1 - .03, -Z - .03, X + .03, y1, Z + .03, 0xdadde0, 2, 'steel')
    if f:
        for x in (-X * .5, X * .5): k.box(x - X * .46, y0 + .05, Z + .001, x + X * .46, y1 - .08, Z + .008, tint, 2, 'steel', no='b'); k.box(x - X * .46, y0 + .05, -Z - .008, x + X * .46, y1 - .08, -Z - .001, tint, 2, 'steel', no='t'); k.box(x - .05, y1 - .14, -Z - .03, x + .05, y1 - .12, -Z - .02, 0x9a9ea2, 2)
def cup(k, f, at, seed, h=.13):
    R = np.random.default_rng(seed); q = [(0xf5a51c, 0xf8bc3a), (0xe5383a, 0xf0605a), (0xf2dd72, 0xf6e898), (0xbfe08a, 0x8fc65a), (0xf58a3c, 0xf5a51c)][seed % 5]; x, y, z = at; u = (seed % 4) * .25
    if not f: k.box(x - .04, y, z - .04, x + .04, y + h * 1.25, z + .04, q[0], 8, no='db'); return
    k.lathe([(.033, 0), (.045, h)], 7, at=at, co=0xffffff, m=1, cell='cup', uv=(u, 0, u + .25, 1))
    for i in range(5): a = i * 1.3 + seed; r = .022; w = .0115; k.box(x + r * math.cos(a) - w, y + h * .5, z + r * math.sin(a) - w, x + r * math.cos(a) + w, y + h * R.uniform(1.2, 1.55), z + r * math.sin(a) + w, q[i % 2], 8, no='d', rot=(math.sin(a) * .22, a, -math.cos(a) * .22), at=(x, y + h * .5, z))
def sign(k, cell, x, y, z, w=.52, h=.17, lean=0.): k.box(x - w / 2 - .01, y - .01, z - .012, x + w / 2 + .01, y + h + .01, z - .002, 0xf0ece0, 1, rot=(lean, 0, 0), at=(x, y, z)); R = euler((lean, 0, 0)); g = lambda a, b: tuple(R @ np.array((a - x, b - y, 0)) + (x, y, z)); k.quad(g(x - w / 2, y), g(x + w / 2, y), g(x + w / 2, y + h), g(x - w / 2, y + h), 0xffffff, 1, cell)
def pane(k, a, b, c, d): k.quad(a, b, c, d, 0xffffff, 5, 'plain', two=True)
def lantern(k, x, y, z): k.box(x - .035, y, z - .035, x + .035, y + .12, z + .035, 0xfff0d0, 6); k.box(x - .045, y + .12, z - .045, x + .045, y + .14, z + .045, 0x303236, 1)

@part
def fruitcart(k, f):
    counter(k, f, .70, .34, .36, .88); [bike(k, f, (-.22, .33, s * .40)) for s in (-1, 1)]; [k.cyl((.6, 0, s * .28), (.6, .4, s * .28), .016, 5, co=ALU, m=2) for s in (-1, 1)]; k.tube([(.72, .78, -.26), (.92, .84, -.26), (.92, .84, .26), (.72, .78, .26)], .014, 6 if f else 4, co=0x2c2e32, m=1); k.box(-.72, .40, -.3, -.70, .80, .3, 0xd8402c, 1)
    x0, x1, z0, z1, y0, y1 = -.68, .34, -.04, .33, .88, 1.32
    for x in (x0, x1):
        for z in (z0, z1): k.box(x - .009, y0, z - .009, x + .009, y1, z + .009, 0xd2d5d8, 2, no='ud')
    for y in (y1,): [k.box(x0, y - .012, z - .01, x1, y + .008, z + .01, 0xd2d5d8, 2) for z in (z0, z1)]; [k.box(x - .01, y - .012, z0, x + .01, y + .008, z1, 0xd2d5d8, 2) for x in (x0, x1)]
    k.box(x0, 1.085, z0 + .02, x1, 1.093, z0 + .2, 0xe8ecee, 2, no='b'); k.quad((x0, .885, z1), (x1, .885, z1), (x1, .895, z0), (x0, .895, z0), 0xeef4f6, 1, 'plain'); i = 0
    for z, y, n in ((.265, .892, 9), (.165, .892, 9), (.09, 1.095, 9)):
        for j in range(n): cup(k, f, (x0 + .07 + (x1 - x0 - .14) * j / (n - 1), y, z), i * 7 + j // 2, .12); i += 1
    if f: pane(k, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)); pane(k, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)); pane(k, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)); pane(k, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0))
    k.box(.38, .88, -.28, .66, .90, .02, 0xf2f0e8, 1); half(k, f, (.52, .90, -.12), .13); k.ball((.50, .955, .2), .062, 7, 5, sq=(1.35, .9, 1), co=0xe88a28, m=8); k.ball((.61, .945, .13), .055, 7, 5, sq=(1.3, .9, 1), co=0xd8b030, m=8)
    if f: bottle(k, (.60, .88, .27), .026, .2, 0xb8261c); bottle(k, (.53, .88, .29), .026, .2, 0xd86a1c, 0x2a7a34); jar(k, (-.55, .88, -.22), .05, .16, 0xf2dd72, 0xe04030); [k.lathe([(.034, 0), (.046, .13), (.046, .28)], 8, at=(-.36 + i * .1, .88, -.25), co=0xf2f6f6, m=1, caps='b') for i in range(2)]
    sign(k, 'sFruta', 0, .50, .352, .7, .22)
def half(k, f, at, r):
    """Half a watermelon, the red side up and to the front."""
    n = 14 if f else 8; x, y, z = at; R = euler((.5, 0, 0)); g = lambda p: tuple(R @ np.array(p) + (x, y + r * .8, z)); a = -np.arange(n) / n * 2 * pi; ring = lambda q, h: [g((q * r * 1.15 * math.cos(t), h * r, q * r * math.sin(t))) for t in a]; k.loft([ring(.1, -.98), ring(.72, -.68), ring(1, 0)], co=0x3c6a2a, m=1); k.loft([ring(1, 0), ring(.95, .015)], co=0xe4ecc0, m=8); k.loft([ring(.95, .015), ring(.86, .02), ring(.001, .03)], m=8, cols=[0xf0e8d0, 0xec4038, 0xe22a30])
@part
def dogcart(k, f):
    X, Z = .58, .29; [k.cyl((x, .08, z), (x, .92, z), .014, 5 if f else 4, co=ALU, m=2) for x in (-X, X) for z in (-Z, Z)]; [caster(k, (x, .12, z)) for x in (-X, X) for z in (-Z, Z)]; k.box(-X, .30, -Z, X, .32, Z, SS, 2, 'steel'); k.box(-X - .02, .70, -Z - .02, X + .02, .90, Z + .02, SS, 2, 'steel'); k.tube([(X, .82, -.22), (X + .16, .86, -.22), (X + .16, .86, .22), (X, .82, .22)], .012, 5, co=0x2c2e32, m=1)
    k.lathe([(.10, 0), (.14, .05), (.14, .26), (.09, .33), (.05, .34)], 12 if f else 7, at=(-.30, .32, 0), co=0xe6e8e6, m=1, caps='b'); k.box(.05, .32, -.2, .48, .56, .2, 0xc8783a, 0, 'card')
    x0, x1 = -.50, .22; k.quad((x0, .905, Z), (x1, .905, Z), (x1, .905, -Z), (x0, .905, -Z), 0x34302c, 2, 'steel'); [k.box(a, .90, b, c, .935, d, 0x9a9ca0, 2) for a, b, c, d in ((x0, Z, x1, Z + .012), (x0, -Z - .012, x1, -Z), (x0 - .012, -Z, x0, Z), (x1, -Z, x1 + .012, Z))]
    for i in range(7 if f else 7):
        x = x0 + .07 + i * .058; z = .13 + (i % 3) * .012; n = 7 if f else 4; pr = [(.002, -.085), (.014, -.08), (.019, -.05), (.019, .05), (.014, .08), (.002, .085)] if f else [(.012, -.08), (.019, 0), (.012, .08)]; k.lathe(pr, n, at=(x, .922, z), axis='z', co=0xffffff, m=8, cell='bacon')
    for cx, cz, rx, rz, u in ((-.29, -.10, .19, .13, 0), (.08, .02, .11, .2, .5)):
        g = 7 if f else 4; R = np.random.default_rng(3); H = lambda a, b: max(0, 1 - (a * a + b * b)) ** .6 * .035 * (1 + .25 * math.sin(a * 9 + b * 7)); k.loft([[(cx + a * rx, .906 + H(a, b), cz - b * rz) for a in np.linspace(-1, 1, g)] for b in np.linspace(-1, 1, g)], closed=False, m=8, cell='onions', uv=(u, 0, u + .5, 1))
    if f:
        for i in range(5): k.lathe([(.002, -.04), (.012, -.03), (.013, .015), (.004, .045)], 6, at=(.16 - i * .012, .93, -.18 + i * .09), axis='x', co=0x4a7a2c, m=8)
        for i in range(8): x, y = .33 + (i % 3) * .075, .925 + i // 3 * .055; k.ball((x, y, -.12), .04, 7, 5, sq=(.85, .75, 2.0), co=0xd99a50, m=0)
        bottle(k, (.32, .90, .2), .028, .21, 0xc8201c, 0xc8201c); bottle(k, (.40, .90, .21), .028, .21, 0xf0b81c, 0xf0b81c); bottle(k, (.48, .90, .2), .028, .2, 0xf4f0e2, 0x3a6ab0); k.box(.44, .90, -.02, .55, .97, .09, 0xf8f8f6, 0, 'plain')
    else: k.box(.27, .90, -.26, .53, 1.0, -.02, 0xd99a50, 0); k.box(.30, .90, .17, .50, 1.05, .23, 0xc8401c, 1)
    k.quad((-X, .905, -Z), (X, .905, -Z), (X, 1.16, -Z - .02), (-X, 1.16, -Z - .02), SS, 2, 'steel', two=True) if False else None; sign(k, 'sDogs', 0, .715, Z + .036, .7, .17)
@part
def tamalcart(k, f):
    k.box(-.52, .20, -.29, .52, .235, .29, 0x3a3c40, 1); [caster(k, (x, .20, z), .075) for x in (-.42, .42) for z in (-.23, .23)]; k.tube([(.53, .22, -.24), (.60, .95, -.24), (.60, .95, .24), (.53, .22, .24)], .014, 6 if f else 4, co=0xc02c20, m=1); n = 16 if f else 8
    k.lathe([(.205, .235), (.21, .25), (.21, .70), (.218, .705), (.218, .72)], n, at=(-.26, 0, 0), co=0xd4d6d8, m=2, cell='steel'); k.lathe([(.218, .72), (.19, .75), (.06, .785), (.0, .79)], n, at=(-.26, 0, 0), co=0xdee0e2, m=2, cell='steel'); k.lathe([(.018, .785), (.026, .81), (.0, .82)], 7, at=(-.26, 0, 0), co=0x222224, m=1)
    if f: [k.tube([(-.26 + s * .21, .60, -.05), (-.26 + s * .255, .60, -.05), (-.26 + s * .255, .60, .05), (-.26 + s * .21, .60, .05)], .008, 5, co=0xb0b2b4, m=2) for s in (-1, 1)]
    rbox(k, .02, .235, -.2, .50, .58, .2, .035, 0x2468a8, 1); rbox(k, .005, .575, -.215, .515, .66, .215, .035, 0xf4f4f0, 1); k.tube([(.05, .50, .205), (.05, .56, .235), (.47, .56, .235), (.47, .50, .205)], .01, 4, co=0xf0f0ea, m=1)
    k.lathe([(.13, .66), (.17, .69), (.175, .69)], 12 if f else 7, at=(.26, 0, .02), co=0xf4f4f0, m=1); k.lathe([(.17, .69), (.0, .668)], 10, at=(.26, 0, .02), co=0xe8e6de, m=1)
    for i in range(6 if f else 4): a = i * .5 - 1.1; x, z = .26 + (i % 3 - 1) * .062, .02 + (i // 3 - .5) * .1; k.lathe([(.006, -.085), (.022, -.06), (.026, 0), (.022, .06), (.006, .085)], 6, at=(x, .705 + (i % 2) * .012, z), axis='z', co=0xffffff, m=0, cell='husk')
    sign(k, 'sTamales', .02, .27, .305, .62, .2)
@part
def elotecart(k, f):
    counter(k, f, .52, .30, .34, .88, 0xd8dadc); k.box(-.53, .42, .302, .53, .80, .312, 0x2f8a4c, 1); [bike(k, f, (-.12, .27, s * .35), .26) for s in (-1, 1)]; [k.cyl((.44, 0, s * .24), (.44, .38, s * .24), .014, 5, co=ALU, m=2) for s in (-1, 1)]; k.tube([(.54, .76, -.24), (.74, .84, -.24), (.74, .84, .24), (.54, .76, .24)], .014, 5, co=0x2c2e32, m=1); n = 16 if f else 8
    k.lathe([(.17, .88), (.175, .89), (.175, 1.13), (.182, 1.135)], n, at=(-.28, 0, 0), co=0xd4d6d8, m=2, cell='steel'); k.lathe([(.172, 1.10), (.0, 1.10)], 10, at=(-.28, 0, 0), co=0xd8b850, m=8)
    for i in range(8 if f else 5): a = i * 2.4; q = .10 * math.sqrt((i + .5) / 8); tip = np.array((-.28 + q * 1.5 * math.cos(a), 1.22 + .02 * (i % 3), q * 1.5 * math.sin(a))); base = np.array((-.28 + q * math.cos(a), 1.02, q * math.sin(a))); d = tip - base; k.loft([[tuple(base + d * t + np.array((r * math.cos(-b), 0, r * math.sin(-b)))) for b in np.arange(7) / 7 * 2 * pi] for t, r in ((0, .025), (.7, .025), (.95, .016), (1, .003))], co=0xf6c840, m=8)
    k.box(.0, .88, .02, .44, .905, .26, 0xf2f0ea, 1)
    for i in range(5 if f else 3):      # finished ones on the tray: cream, cheese, chilli
        x = .05 + i * (.085 if f else .15); k.lathe([(.003, -.09), (.02, -.075), (.027, -.02), (.026, .05), (.012, .08)], 8 if f else 5, at=(x, .932, .13), axis='z', m=8, cols=[0xf4ead0, 0xf6e6b8, 0xf0c868, 0xf3e2b0, 0xe88a40]); k.cyl((x, .932, .2), (x, .925, .30), .005, 4, co=0xd8b888, m=0)
    if f: jar(k, (.06, .88, -.14), .05, .15, 0xf6f2e4, 0x2a62b0); jar(k, (.19, .88, -.15), .045, .13, 0xc8301c, 0xf0f0ea); k.lathe([(.05, 0), (.085, .06)], 10, at=(.34, .88, -.12), co=0xf0f0ea, m=1); k.lathe([(.08, .05), (.05, .075), (.0, .085)], 9, at=(.34, .88, -.12), co=0xf8f2dc, m=0)
    sign(k, 'sElotes', 0, .50, .316, .7, .23)
@part
def icecart(k, f):
    """The long way is z; whoever pushes stands at z = -1.05."""
    rbox(k, -.29, .30, -.50, .29, .88, .50, .05, 0xf8f7f2, 1); rbox(k, -.305, .87, -.515, .305, .915, .515, .05, 0xe9eef2, 1); [k.lathe([(.11, 0), (.115, .012), (.03, .03), (.02, .055), (.0, .06)], 12 if f else 7, at=(0, .915, z), co=0xd6d9dc, m=2) for z in (-.24, .24)]
    for s in (-1, 1): a, b, c, d = (s * .2925, .37, s * .42), (s * .2925, .37, -s * .42), (s * .2925, .80, -s * .42), (s * .2925, .80, s * .42); k.quad(a, b, c, d, 0xffffff, 1, 'pops')
    k.box(-.291, .315, -.45, .291, .35, .45, 0xe0457a, 1, no='ud'); k.box(-.291, .825, -.45, .291, .86, .45, 0x38a8d0, 1, no='ud'); k.quad((-.24, .37, .5015), (.24, .37, .5015), (.24, .80, .5015), (-.24, .80, .5015), 0xffffff, 1, 'pops', (0, 0, .5, 1))
    for s in (-1, 1):
        n = 16 if f else 9; k.cyl((s * .31, .2, .22), (s * .37, .2, .22), .2, n, caps='ab', co=0x1e1e20, m=0); k.cyl((s * .368, .2, .22), (s * .375, .2, .22), .13, n, caps='ab', co=0xf0f0ec, m=1)
    k.cyl((-.02, .1, -.42), (.02, .1, -.42), .1, 10, caps='ab', co=0x1e1e20, m=0); k.box(-.03, .1, -.44, .03, .31, -.40, 0x9a9ea2, 2); k.tube([(-.24, .80, -.50), (-.24, .98, -.60), (.24, .98, -.60), (.24, .80, -.50)], .013, 6 if f else 4, co=0xd0d3d6, m=2); k.tube([(-.26, .915, .46), (-.26, 1.16, .46), (.26, 1.16, .46), (.26, .915, .46)], .009, 5 if f else 3, co=0xd0d3d6, m=2)
    for i in range(5): k.lathe([(.028, -.05), (.024, -.03), (.012, -.008), (.0, 0)], 8 if f else 5, at=(-.17 + i * .085, 1.155, .46), co=0xd8b040, m=2)
    sign(k, 'sHelados', 0, 1.175, .47, .44, .13)

# --- folding table with goods; each goods part covers .6 m of it
@part
def table(k, f):
    k.box(-.915, .715, -.38, .915, .74, .38, 0xf0efe9, 1)
    for x in (-.72, .72): k.tube([(x, .72, -.3), (x, .02, -.33), (x, .02, .33), (x, .72, .3)], .013, 5 if f else 3, co=0x5a5e64, m=2)
@part
def cloth(k, f):
    """The table's cloth, over the front and the ends."""
    n = 28 if f else 8; X, Z, y = .93, .395, .743; k.quad((-X, y, Z), (X, y, Z), (X, y, -Z), (-X, y, -Z), 0xffffff, 0, 'weave'); w = lambda t: .016 * math.sin(t * 23) + .010 * math.sin(t * 41 + 1); path = [(-X, -Z), (-X, Z), (X, Z), (X, -Z)]; pts = []
    for (ax, az), (bx, bz) in zip(path, path[1:]):
        l = math.hypot(bx - ax, bz - az); m = max(2, int(n * l / 2)); nx, nz = (az - bz) / -l, (ax - bx) / l; pts += [(ax + (bx - ax) * i / m, az + (bz - az) * i / m, -(bz - az) / l, (bx - ax) / l) for i in range(m + (1 if bz < az else 0))]
    row = lambda h, k_: [(x + ox * k_ * (.5 + w(i * .7) * 20) * .03, h, z + oz * k_ * (.5 + w(i * .7) * 20) * .03) for i, (x, z, ox, oz) in enumerate(pts)]; k.loft([row(.12, 1), row(.45, .6), row(y, 0)], closed=False, co=0xffffff, m=0, cell='weave')
def cap(k, f, at, c, yaw, brim=None):
    q = K(); n = 10 if f else 6; q.ball((0, .035, 0), .092, n, 4 if f else 3, sq=(1, .95, 1.12), half=True, co=c, m=0, cell='weave'); q.lathe([(.092, 0), (.092, .04)], n, co=c, m=0, cell='weave'); a = np.linspace(-1.05, 1.05, 6 if f else 3); q.loft([[(.09 * math.sin(t), .012, .095 * math.cos(t) + .008) for t in a], [(.088 * math.sin(t) * 1.02, .004 - .012 * abs(math.sin(t)), .1 + .075 * math.cos(t * .9)) for t in a]], closed=False, co=brim or c, m=0, flip=False); q.loft([[(.09 * math.sin(t), .010, .095 * math.cos(t) + .008) for t in a], [(.088 * math.sin(t) * 1.02, .002 - .012 * abs(math.sin(t)), .1 + .075 * math.cos(t * .9)) for t in a]], closed=False, co=brim or c, m=0, flip=True); q.ball((0, .125, 0), .008, 5, 3, co=c, m=0) if f else None; k.add(q, at, (0, yaw, 0))
def straw(k, f, at, band, r=.17): n = 14 if f else 7; k.lathe([(r, .012), (r * .75, .0), (r * .52, .008), (r * .50, .075), (r * .42, .098), (r * .2, .092), (.0, .096)], n, at=at, co=0xffffff, m=0, cell='straw'); k.lathe([(r * .525, .012), (r * .515, .04)], n, at=at, co=band, m=0)
@part
def hats(k, f):
    c = [0x1c2a4a, 0xb02428, 0x20221f, 0xe8e4da, 0x3c6a48, 0xc89a3c, 0x4a78a8, 0x6a2c50, 0x8a8f94]; i = 0
    for z, h in ((.20, 0), (.0, .055), (-.20, .11)):
        if h: k.box(-.28, .743, z - .10, .28, .743 + h, z + .10, 0xd8d2c4, 0, 'card', no='d')
        for x in (-.19, 0, .19):
            if z < -.1 and x < .1: straw(k, f, (x * .95, .745 + h, z), c[i % 9], .14)
            else: cap(k, f, (x, .745 + h, z), c[i % 9], .12 * math.sin(i * 5), c[(i * 4 + 2) % 9] if i % 3 == 0 else None)
            i += 1
@part
def cases(k, f):
    R = euler((-.55, 0, 0)); g = lambda x, y: tuple(R @ np.array((x, y, 0)) + (0, .75, .30)); k.quad(g(-.29, 0), g(.29, 0), g(.29, .62), g(-.29, .62), 0x26282c, 0, 'plain', two=True); rows, cols_ = 4, 6
    for r in range(rows):
        for c in range(cols_):
            i = (r * 5 + c * 3) % 8; u, v = (i % 4) / 4, (i // 4) / 2; x, y = -.245 + c * .098, .03 + r * .148; o = [np.array(g(a, b)) + R @ np.array((0, 0, .012)) for a, b in ((x - .036, y), (x + .036, y), (x + .036, y + .128), (x - .036, y + .128))]; k.quad(*map(tuple, o), 0xffffff, 1, 'cases', (u + .005, v + .01, u + .245, v + .49))
            if f: a = [np.array(g(a, b)) for a, b in ((x - .036, y), (x + .036, y), (x + .036, y + .128), (x - .036, y + .128))]; [k.quad(tuple(a[j]), tuple(a[(j + 1) % 4]), tuple(o[(j + 1) % 4]), tuple(o[j]), 0x888888, 1, 'plain') for j in range(4)]
def bear(k, f, at, c, c2, s=1., yaw=0.):
    q = K(); n, m = (8, 6) if f else (5, 4); B = lambda p, r, sq=(1, 1, 1), co=c: q.ball(p, r, n, m, sq=sq, co=co, m=0, cell='weave'); B((0, .08, 0), .072, (1, 1.12, .95)); B((0, .195, .01), .058); B((0, .18, .055), .026, (1.1, .85, .9), c2); [B((s_ * .047, .24, 0), .022) for s_ in (-1, 1)]; [B((s_ * .05, .03, .075), .03, (.9, .9, 1.4)) for s_ in (-1, 1)]; [B((s_ * .075, .12, .03), .024, (.9, 1.6, .9)) for s_ in (-1, 1)]
    if f: [q.ball((s_ * .022, .208, .06), .007, 5, 3, co=0x101010, m=1) for s_ in (-1, 1)]; q.ball((0, .19, .08), .009, 5, 3, co=0x201410, m=1)
    k.add(q, at, (0, yaw, 0), s)
@part
def toys(k, f):
    bear(k, f, (-.2, .745, -.16), 0xb07a48, 0xe8d0a8, 1.25, .2); bear(k, f, (.02, .745, -.2), 0xf0a8c0, 0xfff0f0, 1.1, -.1); bear(k, f, (.21, .745, -.14), 0x80b8e0, 0xf4f8ff, 1.2, -.3)
    for x, z, r, c in ((-.23, .12, .055, 0xe03a30), (-.1, .17, .05, 0xf5c020), (-.13, .04, .048, 0x2f8fd8)): k.ball((x, .743 + r, z), r, 9 if f else 6, 6 if f else 4, co=c, m=1)
    for i, c in enumerate((0xd82c28, 0x2a62c0, 0xf0b020, 0x38a050, 0xf07a20, 0x8a48b0)):
        x, z = .03 + (i % 3) * .095, .06 + i // 3 * .13; k.box(x - .024, .755, z - .05, x + .024, .775, z + .05, c, 1); k.box(x - .02, .775, z - .025, x + .02, .795, z + .022, 0x30343c, 1, no='d')
        if f: [k.cyl((x + s * .02, .757, z + t), (x + s * .028, .757, z + t), .012, 7, caps='ab', co=0x18181a, m=0) for s in (-1, 1) for t in (-.03, .03)]
@part
def socks(k, f):
    tint = [0xffffff, 0xf0d8d8, 0xd8e4f4, 0xf6ecc8, 0xd8f0dc, 0xe8d8f0]
    for i in range(18 if f else 9):
        c, r = i % 6, i // 6; x, z = (-.235 + c * .094, .22 - r * .19) if f else (-.2 + (i % 3) * .2, .2 - i // 3 * .19); w = .042 if f else .09; h = .035 + .03 * ((i * 7) % 3 == 0); u = (i * 3 % 4) / 4; o = len(k.P); rbox(k, x - w, .745, z - .085, x + w, .745 + h, z + .085, .018, tint[(i * 5) % 6], 0, 'sock', (u, 0, u + .24, 1), 1)
        for j in range(o, len(k.P)): p = k.P[j]; k.U[j] = (u + .01 + .23 * (p[0] - x + w) / (2 * w), .02 + .96 * (p[2] - z + .085) / .17)
@part
def plants(k, f):
    R = np.random.default_rng(4); pots = [0xb8603a, 0xc87848, 0xe8e2d4, 0x4a7a8a, 0xb8603a, 0xd8a040, 0xa8502c]
    for i in range(9):
        x, z = -.2 + (i % 3) * .2 + R.uniform(-.015, .015), .22 - i // 3 * .21; r = R.uniform(.05, .066); h = r * 1.7; k.lathe([(r * .72, 0), (r, h * .8), (r * 1.1, h * .8), (r * 1.1, h)] if f else [(r * .72, 0), (r * 1.05, h)], 9 if f else 6, at=(x, .743, z), co=pots[i % 7], m=0); k.lathe([(r, h * .92), (0, h * .92)], 6, at=(x, .743, z), co=0x3a2a1c, m=0); y = .743 + h * .9; q = i % 3
        if q == 1:      # a cactus
            k.lathe([(r * .5, 0), (r * .72, r * .9), (r * .66, r * 2.2), (r * .3, r * 3.0), (0, r * 3.15)], 9 if f else 6, at=(x, y, z), co=0x5a8a4a, m=0, cell='ribs'); k.ball((x, y + r * 3.15, z), r * .28, 6, 4, co=0xe84a80, m=0)
        elif q == 2:    # a rosette
            for a in np.arange(12 if f else 6) * 2.4: t = .3 + (a % 5) / 5 * .5; c, s = math.cos(a), math.sin(a); l = r * 1.5; k.quad((x - s * .012, y, z + c * .012), (x + s * .012, y, z - c * .012), (x + c * l * t + s * .02, y + l * (1.1 - t), z + s * l * t - c * .02), (x + c * l * t - s * .02, y + l * (1.1 - t), z + s * l * t + c * .02), 0x86b08a, 0, 'plain', two=True)
        else: [k.quad((x - math.cos(a) * .10, y - .01, z - math.sin(a) * .10), (x + math.cos(a) * .10, y - .01, z + math.sin(a) * .10), (x + math.cos(a) * .11, y + .20, z + math.sin(a) * .11), (x - math.cos(a) * .11, y + .20, z - math.sin(a) * .11), 0x6aa048, 7, 'plant', two=True) for a in ((.2, 1.25, 2.3) if f else (.4, 1.97))]
@part
def glasses(k, f):
    R = euler((-.28, 0, 0)); g = lambda x, y, d=0: tuple(R @ np.array((x, y, d)) + (0, .75, .14)); k.quad(g(-.28, 0), g(.28, 0), g(.28, .72), g(-.28, .72), 0xffffff, 1, 'shades'); k.quad(g(.28, 0, -.03), g(-.28, 0, -.03), g(-.28, .72, -.03), g(.28, .72, -.03), 0xf0f0ec, 1)
    if f:
        for r in range(6):
            for c in range(3): x, y = -.185 + c * .185, .075 + r * .118; [k.quad(g(x + s * .034 - .027, y - .018, .02), g(x + s * .034 + .027, y - .018, .02), g(x + s * .034 + .03, y + .02, .024), g(x + s * .034 - .03, y + .02, .024), 0x18191c, 1) for s in (-1, 1)]

# --- shops with clothes and bags
PAL = [[0xd23a34, 0x24407a, 0xf0eee6, 0x2a2c30, 0xe8a838, 0x4a8a5a, 0xc86a9a, 0x7a9ac8, 0x8a2c3c, 0xf2d0c0], [0x20242c, 0xf4f2ec, 0x7a3c8a, 0x3aa0a0, 0xe06a30, 0x4a5a34, 0xf0c8d8, 0x3458a0, 0xc8b48a, 0xb02040]]
def rail(k, f, which):
    L = 1.5; [k.cyl((x, .06, 0), (x, 1.58, 0), .014, 6 if f else 4, co=0xc8cbce, m=2) for x in (-L / 2, L / 2)]; k.cyl((-L / 2 - .04, 1.58, 0), (L / 2 + .04, 1.58, 0), .014, 6 if f else 4, co=0xc8cbce, m=2); [k.cyl((x, .06, -.27), (x, .06, .27), .014, 5 if f else 4, co=0xc8cbce, m=2) for x in (-L / 2, L / 2)]; k.cyl((-L / 2, .22, 0), (L / 2, .22, 0), .011, 5 if f else 3, co=0xc8cbce, m=2); [caster(k, (x, .07, z), .03, .02) for x in (-L / 2, L / 2) for z in (-.26, .26)] if f else None
    n = 24 if f else 14; R = np.random.default_rng(which + 1); P = PAL[which]; cells = ['weave', 'print1', 'weave', 'print2', 'jean', 'print3', 'weave', 'print4']
    for i in range(n):
        x = -L / 2 + .06 + (L - .12) * i / (n - 1); t = (L / n) * R.uniform(.30, .46); w = R.uniform(.19, .235); hem = R.uniform(.72, .95) if R.random() < .75 else .48; c = P[R.integers(10)]; ce = cells[R.integers(8)]; c = 0xffffff if ce.startswith('print') and R.random() < .5 else 0xb8c8e0 if ce == 'jean' else c; sw = R.uniform(-.012, .012)
        prof = [(0, 1.535, .3), (w * .5, 1.52, .55), (w, 1.44, .8), (w * 1.06, 1.18, 1), (w * 1.0, 1.0, 1), (w * 1.06, hem, 1.15)]; ring = [(z, y, q) for z, y, q in prof] + [(-z, y, q) for z, y, q in prof[::-1][:-1]]
        for s in (-1, 1): # the two broad faces, bulging
            a = [(x + s * t * q + sw * (1.5 - y), y, z) for z, y, q in ring]; mid = [(x + s * t * 1.25 + sw * (1.5 - y), y, z * .45) for z, y, q in ring]; k.loft([a, mid] if s > 0 else [a, mid], closed=False, co=c, m=0, cell=ce, flip=s < 0)
        a = [(x - t * q + sw * (1.5 - y), y, z) for z, y, q in ring]; b = [(x + t * q + sw * (1.5 - y), y, z) for z, y, q in ring]; k.loft([a, b], closed=False, co=c, m=0, cell=ce, uv=(0, 0, 1, .3))
        if f: k.tube([(x, 1.53, 0), (x, 1.60, 0)], .003, 3, co=0xb0b2b4, m=2)
@part
def rack1(k, f): rail(k, f, 0)
@part
def rack2(k, f): rail(k, f, 1)
@part
def cases_row(k, f):
    """Suitcases in a row, large at the back. 1.5 m."""
    c = [0xd0303c, 0x2c4a8c, 0x26282c, 0xe88aa8, 0x3a9a90, 0xf0b63a, 0x8a94a0, 0x7a3c78]; i = 0
    for z, h, w, n in ((-.22, .72, .47, 3), (.03, .60, .40, 3), (.25, .48, .33, 3)):
        for j in range(n):
            x = (j - 1) * .5 + (.06 if h < .7 else 0); y = .05; o = len(k.P); rbox(k, x - w / 2, y, z - .10, x + w / 2, y + h - .05, z + .10, .035, c[i % 8], 1, 'ribs', (0, 0, 2.0 if False else 1, .2), 2 if f else 1); i += 3
            for q in range(o, len(k.P)): p = k.P[q]; k.U[q] = ((p[0] - x + w / 2) / w, .5)
            [k.cyl((x + s * w * .38 - .012, .025, z), (x + s * w * .38 + .012, .025, z), .025, 7, caps='ab', co=0x18181a, m=0) for s in (-1, 1)]
            if f: k.tube([(x - .08, y + h - .05, z - .06), (x - .08, y + h + (.22 if h > .7 else .02), z - .06), (x + .08, y + h + (.22 if h > .7 else .02), z - .06), (x + .08, y + h - .05, z - .06)], .007, 4, co=0x9aa0a4, m=2); k.box(x - .05, y + h - .055, z - .012, x + .05, y + h - .035, z + .012, 0x202224, 1)
@part
def gumballs(k, f):
    k.box(-.38, .02, -.13, .38, .05, .13, 0x2a2c30, 1); [k.cyl((x, .05, 0), (x, .62, 0), .02, 6, co=0x2a2c30, m=1) for x in (-.25, 0, .25)]
    for x, c in ((-.25, 0xc8202c), (0, 0xc8202c), (.25, 0xc8202c)):
        k.box(x - .10, .62, -.1, x + .10, .80, .1, c, 1); k.box(x - .10, 1.10, -.1, x + .10, 1.14, .1, c, 1); k.box(x - .092, .80, -.092, x + .092, 1.10, .092, 0xffffff, 1, 'gum', k=.2, no='ud'); k.lathe([(.032, 0), (.03, .02)], 10 if f else 6, at=(x, .73, .1), axis='z', co=0xd6d9dc, m=2, caps='b'); k.box(x - .035, .64, .1, x + .035, .69, .125, 0xd6d9dc, 2); k.box(x - .02, 1.14, -.02, x + .02, 1.155, .02, 0xd6d9dc, 2) if f else None
@part
def ride(k, f):
    """A little car for children on a post; takes a coin."""
    rbox(k, -.40, .0, -.62, .40, .14, .62, .08, 0x2f6ab8, 1); k.lathe([(.12, .14), (.08, .3)], 8, co=0x2a2c30, m=1); rbox(k, -.27, .30, -.58, .27, .56, .58, .12, 0xe8382c, 1, n=3 if f else 1); rbox(k, -.25, .54, .20, .25, .62, .55, .1, 0xe8382c, 1); k.box(-.22, .561, -.32, .22, .565, .18, 0x33343a, 0); rbox(k, -.22, .54, -.50, .22, .86, -.34, .06, 0xf4c430, 1); k.quad((-.2, .60, .20), (.2, .60, .20), (.18, .82, .12), (-.18, .82, .12), 0xb8d8e8, 1, two=True)
    for s in (-1, 1): [k.cyl((s * .26, .36, z), (s * .33, .36, z), .13, 12 if f else 7, caps='ab', co=0x1c1c1e, m=0) for z in (-.36, .36)]; [k.cyl((s * .33, .36, z), (s * .335, .36, z), .075, 10 if f else 6, caps='ab', co=0xf4f4f0, m=1) for z in (-.36, .36)]; k.ball((s * .16, .50, .575), .055, 8, 5, co=0xfff4c8, m=1)
    k.box(.30, .14, -.60, .44, .78, -.42, 0xf4c430, 1); k.box(.33, .60, -.42, .41, .70, -.41, 0xd6d9dc, 2); k.lathe([(.11, 0), (.11, .02)], 10, at=(0, .68, .1), axis='z', co=0x202224, m=1, caps='b') if f else None

# --- market tent, 3 x 3 m
@part
def tent(k, f):
    r, h = 1.5, 2.15; [k.box(x - .018, 0, z - .018, x + .018, h, z + .018, 0xe4e6e8, 1, no='ud') for x in (-r, r) for z in (-r, r)]; top = (0, 2.95, 0); P = [(-r, h, r), (r, h, r), (r, h, -r), (-r, h, -r)]
    for a, b in zip(P, P[1:] + P[:1]):
        A, B, C = np.array(a), np.array(b), np.array(top); m = 5 if f else 2; rows = [[tuple(A + (B - A) * t + (C - A - (B - A) * t) * q - np.array((0, .10 * math.sin(pi * q) * (.6 + .4 * math.sin(pi * t)), 0))) for t in np.linspace(0, 1, m)] for q in np.linspace(0, .98, m)]; k.loft(rows, closed=False, co=0xffffff, m=4, cell='weave'); k.loft(rows, closed=False, co=0xffffff, m=4, cell='weave', flip=True); d = np.array((0, -.24, 0)); k.quad(tuple(A + d), tuple(B + d), tuple(B), tuple(A), 0xf0f0f0, 4, 'weave', two=True)
    if f: [k.box(-r, h - .03, z - .012, r, h - .005, z + .012, 0xd4d6d8, 2) for z in (-r, r)]; [k.box(x - .012, h - .03, -r, x + .012, h - .005, r, 0xd4d6d8, 2) for x in (-r, r)]
# --- small things
@part
def scale(k, f):
    """Hangs from y = 0: dial and pan."""
    k.cyl((0, 0, 0), (0, -.16, 0), .004, 3, co=0x8a8e92, m=2); k.cyl((0, -.27, -.035), (0, -.27, .035), .11, 16 if f else 8, caps='ab', co=0xf4f3ee, m=1); k.cyl((0, -.27, -.03), (0, -.27, .03), .118, 16 if f else 8, co=0xc0302a, m=1); k.box(-.004, -.27, .036, .004, -.19, .038, 0xc02020, 0)
    if f: [k.box(-.004 + .09 * math.sin(a), -.274 + .09 * math.cos(a), .036, .004 + .09 * math.sin(a), -.262 + .09 * math.cos(a), .037, 0x222222, 0, no='lrud') for a in np.arange(12) / 12 * 2 * pi]
    [k.cyl((0, -.38, 0), (.15 * math.cos(a), -.66, .15 * math.sin(a)), .003, 3, co=0x8a8e92, m=2) for a in (.5, 2.6, 4.7)]; k.lathe([(.05, -.73), (.13, -.71), (.165, -.66), (.17, -.66)], 14 if f else 7, co=0xd4d6d8, m=2); k.lathe([(.165, -.66), (.05, -.72), (0, -.725)], 12 if f else 6, co=0xc4c6c8, m=2)
@part
def lamp(k, f): lantern(k, 0, -.14, 0); k.cyl((0, 0, 0), (0, .1, 0), .004, 3, co=0x303236, m=1)
@part
def stool(k, f): k.lathe([(.17, .44), (.18, .45), (.18, .47), (.0, .475)], 10 if f else 6, co=0xd23a30, m=1); [k.cyl((.13 * math.cos(a), .45, .13 * math.sin(a)), (.19 * math.cos(a), 0, .19 * math.sin(a)), .016, 5 if f else 3, co=0xd23a30, m=1) for a in np.arange(4) / 4 * 2 * pi + .78]
@part
def bagroll(k, f): k.cyl((-.12, 0, 0), (.12, 0, 0), .05, 9 if f else 6, caps='ab', co=0xe8f2ec, m=1); k.quad((-.11, -.32, .055), (.11, -.32, .055), (.11, 0, .05), (-.11, 0, .05), 0xe4f0ea, 1, two=True)

def shadeof(k, hang):
    """Open sky seen from every corner, over a pavement."""
    P, N = np.array(k.P), np.array(k.N); g = 6; o = len(P); T = [t for t in k.T if k.M[t[0]] not in (5, 7)]; A = P.tolist() + ([] if hang else [(-g, 0, -g), (g, 0, -g), (g, 0, g), (-g, 0, g)]); T = T + ([] if hang else [(o, o + 2, o + 1), (o, o + 3, o + 2)]); bv = BVHTree.FromPolygons([Vector(p) for p in A], T); q = np.random.default_rng(1).normal(size=(56, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); ao = np.zeros(len(P)); key = {}
    for i in range(len(P)):
        h = (tuple(np.round(P[i], 4)), tuple(np.round(N[i], 1)))
        if h in key: ao[i] = key[h]; continue
        d = q + N[i] * 1.02; d /= np.linalg.norm(d, axis=1, keepdims=True); s = 0
        for e in d: r = bv.ray_cast(Vector(P[i] + N[i] * .003), Vector(e), 1.6); s += 1 if r[0] is None else .3 if abs(r[0].y) < 1e-4 and e[1] < 0 else min(.7, r[3] / 1.6)
        ao[i] = key[h] = s / len(d)
    return ao
if __name__ == '__main__':
    out, info = {}, {}
    for name, make in PARTS.items():
        for f in (1, 0):
            rng = np.random.default_rng(5); k = K(); make(k, f)
            if not k.P: continue
            ao = shadeof(k, name in ('scale', 'lamp', 'bagroll')); key = f"{name}_{'f' if f else 'c'}"; info[key] = (len(k.T), len(k.P)); out |= {key + '_p': np.array(k.P), key + '_n': np.array(k.N), key + '_ao': ao, key + '_c': np.array([col(c) for c in k.C]), key + '_m': np.array(k.M, np.uint8), key + '_uv': np.array(k.U, float), key + '_cell': np.array(k.L, np.uint8), key + '_t': np.array(k.T, int)}
    np.savez_compressed(os.path.join(W, 'gear.npz'), **out); json.dump(dict(cells=CELLS, parts=info), open(os.path.join(W, 'gear.json'), 'w')); print('GEAR', info)
