"""The Zoox as it drives in San Francisco: a box with two equal ends, wheel covers like those of a motorcycle, two leaves for a door on each side. own.zoox() asks for it.
Nothing is taken from a model or a photo: the shell is the formula of zoox_spec.py, everything on it stands where the photos in raw/ref/zoox put it (measured with shots/two/zoox/work/meas.py, trace.py).
One quarter of the skin is meshed flat, in a chart (u round the car, v up its side), with the outlines of windows, doors and arches as fixed edges, then bent into shape; the quarters are mirror images, but for the handle of the door and the words, which follow a half turn.
So the car is built as the half with the front end and the left side, and its copy turned by 180 degrees, which gets red lamps and the door that opens.
Axes: x left, y up, z forward, metres. To look at it alone: Blender -b --python tools/cars/zoox.py -- out.npz, then shots/waymo/work/view.py."""
import json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import own, zoox_spec as Z; from own import cushion, curve, lathe, tube, NAMES
from waymo import inset, outline, quads, rounded, unit
from zoox_spec import TOP, X, bow, end, side
K = NAMES.index; WX, WY, WZ, RW = .808, .386, 1.394, .386      # middle of a wheel, radius of a tyre
AHEAD, BACK, SOMEONE = 'ahead', 'back', 'chance'; EYE = (-.40, 1.50, -.74)
L = lambda *p: np.array(p, float)
# ------------------------------------------------------------------ the chart
Y0, Y1 = .145, 1.80      # sill; above Y1 the roof is meshed from the top
_A = np.linspace(0, math.pi / 2, 1441); _Y = np.linspace(.10, Y1, 1200)
def _rim(a, y):
    """A point of the shell at height y in direction a (0 = side, pi / 2 = end)."""
    p, q = bow(y); c, s = np.cos(a), np.sin(a); lo, hi = np.zeros(np.broadcast(a, y).shape), np.full(np.broadcast(a, y).shape, 1.6)
    for _ in range(46): m = (lo + hi) / 2; out = (m * c) ** p + (m * s) ** q > 1; hi = np.where(out, m, hi); lo = np.where(out, lo, m)
    return np.stack([lo * c * X(y), np.broadcast_to(y, lo.shape), lo * s * Z.Z(y)], -1)
_cum = lambda P: np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
_U = _cum(_rim(_A, np.full(len(_A), 1.2))); _V = _cum(np.stack([X(_Y), _Y], 1)); UE = _U[-1]; v_of = lambda y: np.interp(y, _Y, _V); VT, VB = v_of(Y1), v_of(Y0)
def put(uv): uv = np.asarray(uv, float); return _rim(np.interp(uv[..., 0], _U, _A), np.interp(uv[..., 1], _V, _Y))
def chart(p): p = np.asarray(p, float); y = p[..., 1]; return np.stack([np.interp(np.arctan2(np.abs(p[..., 2]) / Z.Z(y), np.abs(p[..., 0]) / X(y)), _A, _U), v_of(y)], -1)
def F(p): x, y, z = np.abs(p[..., 0]), p[..., 1], np.abs(p[..., 2]); a, b = bow(y); return (x / X(y)) ** a + (z / Z.Z(y)) ** b
def normal(p):
    """The way the shell looks at a point of it (below the roof)."""
    p = np.asarray(p, float); e = 1e-4; g = np.stack([F(p + d) - F(p - d) for d in np.eye(3) * e], -1); return unit(g)
def roof(x, z):
    """Height of the shell over a place."""
    x, z = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.abs(np.asarray(z, float))); lo, hi = np.full(x.shape, 1.2), np.full(x.shape, TOP - 1e-9)
    for _ in range(44): m = (lo + hi) / 2; in_ = F(np.stack([x, m, z], -1)) < 1; lo = np.where(in_, m, lo); hi = np.where(in_, hi, m)
    return lo
def up_there(x, z): e = 2e-3; return unit(np.stack([-(roof(x + e, z) - roof(x - e, z)) / (2 * e), np.ones(np.shape(x)), -(roof(x, z + e) - roof(x, z - e)) / (2 * e)], -1))
S = lambda z, y: L(side(z, y), y, z); E = lambda x, y: L(x, y, end(x, y))      # points of the shell as seen from the side and from in front
def inside(poly, q):
    """Which points lie in an outline."""
    a, b = poly, np.roll(poly, -1, 0); x, y = q[:, :1], q[:, 1:]; c = (a[None, :, 1] > y) != (b[None, :, 1] > y); t = a[None, :, 0] + (y - a[None, :, 1]) / np.where(c, b[None, :, 1] - a[None, :, 1], 1) * (b - a)[None, :, 0]; return ((c & (x < t)).sum(1) % 2) == 1
def fine(ring, tol, closed=True):
    """Puts points into an outline until its edges lie on the shell."""
    out = []; n = len(ring)
    def cut(a, b, d=0):
        m = (a + b) / 2; A, B, M = put(np.stack([a, b, m])); return [*cut(a, m, d + 1), m, *cut(m, b, d + 1)] if d < 6 and np.linalg.norm(M - (A + B) / 2) > tol else []
    for k in range(n if closed else n - 1): a, b = ring[k], ring[(k + 1) % n]; out += [a, *cut(a, b)]
    return np.array(out if closed else [*out, ring[-1]])
def rows(f, hi, tol, lo=0.):
    """Steps along a curve so that no chord leaves it by more than tol."""
    out = [lo]
    while out[-1] < hi - 1e-9:
        a = out[-1]; b = hi
        while b - a > .02:
            A, B = f(a), f(b); t = np.linspace(0, 1, 9)[1:-1, None]; P = np.stack([f(a + (b - a) * u) for u in t[:, 0]])
            if np.linalg.norm(P - (A + (B - A) * t), axis=1).max() < tol: break
            b = a + (b - a) * .92
        out.append(b)
    if len(out) > 2 and out[-1] - out[-2] < .4 * (out[-2] - out[-3]): out[-2] = (out[-3] + out[-1]) / 2
    return np.array(out)
def net(zones, tol, longest=.24, others=()):
    """The quarter as triangles. zones: (outline in the chart, tag), the first that holds a triangle names it; a tag of None leaves a hole. Returns places in the chart, triangles, tags, and the row of points along the upper edge."""
    us = rows(lambda u: put(L(u, v_of(1.0))), UE, tol); vs = rows(lambda v: put(L(0, v)) + put(L(UE, v)), VT, tol, VB); split = lambda r: np.unique(np.concatenate([np.linspace(a, b, max(1, math.ceil((b - a) / longest)) + 1) for a, b in zip(r, r[1:])]).round(6)); us, vs = split(us), split(vs)
    P, G = [], []
    def loop(r, closed=True): k = len(P); P.extend(r); n = len(r); G.extend((k + i, k + (i + 1) % n) for i in range(n if closed else n - 1))
    for r, _ in zones: loop(r)
    for r in others: loop(r, False)
    seg = np.array([(P[a], P[b]) for a, b in G]); box_ = [*[(u, VB) for u in us], *[(UE, v) for v in vs[1:]], *[(u, VT) for u in us[::-1][1:]], *[(0, v) for v in vs[::-1][1:-1]]]; loop([L(*p) for p in box_]); W = L(1, 1)
    for i, u in enumerate(us[1:-1], 1):
        for j, v in enumerate(vs[1:-1], 1):
            q = L(u, v); a, d = seg[:, 0], seg[:, 1] - seg[:, 0]; t = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1); near = np.linalg.norm(q - a - d * t[:, None], axis=1).min(); least = .36 * min(us[i + 1] - us[i], us[i] - us[i - 1], vs[j + 1] - vs[j], vs[j] - vs[j - 1], .12)
            if near > least: P.append(q)
    V, _, T = delaunay_2d_cdt([Vector(p) for p in P], G, [], 0, 2e-5)[:3]; V = np.array([p[:] for p in V]); T = np.array([t for t in T]); q = V[T]; c = q.mean(1); d, e = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; a = np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]) / np.maximum(np.linalg.norm(q - np.roll(q, 1, 1), axis=2).max(1), 1e-9); ok = (a > 3e-5) & (c[:, 0] > 0) & (c[:, 0] < UE) & (c[:, 1] > VB) & (c[:, 1] < VT); T, c = T[ok], c[ok]; tag = np.full(len(T), 'paint', object); free = np.ones(len(T), bool)
    for r, n in zones: q = free & inside(r, c); tag[q] = n; free &= ~q
    top = np.unique(V[V[:, 1] > VT - 1e-6][:, 0]); keep = np.array([t is not None for t in tag]); return V, T[keep], tag[keep], top
def soup(V, T, off=0.):
    """Chart to space; off < 0: a skin inside that looks inwards."""
    P = put(V); N = normal(P); P = P + N * off; P, N = P[T], N[T]; g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); w = (g * N.sum(1)).sum(1) < 0; P[w], N[w] = P[w][:, ::-1], N[w][:, ::-1]; return (P, N) if off >= 0 else (P[:, ::-1], -N[:, ::-1])
def lid(top, tol, off=0., hole=None):
    """The roof above Y1, from the row of points at its edge."""
    e = put(np.stack([top, np.full(len(top), VT)], 1)); ring = [*[(p[0], p[2]) for p in e]]; f = lambda a: L(a, roof(a, 0), 0); xs = rows(f, ring[0][0], tol); g = lambda a: L(0, roof(0, a), a); zs = rows(g, ring[-1][1], tol); P = [*ring, *[(0, z) for z in zs[::-1][1:]], *[(x, 0) for x in xs[1:-1]]]; n = len(P); R = np.array(ring)
    for x in xs[1:-1]:
        for z in zs[1:-1]:
            if np.linalg.norm(R - [x, z], axis=1).min() > .07 and F(L(x, Y1, z)) < .97: P.append((x, z))
    V, _, T = delaunay_2d_cdt([Vector(p) for p in P], [], [list(range(n))], 1, 1e-6)[:3]; V = np.array([p[:] for p in V]); T = np.array([t for t in T]); k = len(ring); y = roof(V[:, 0], V[:, 1]); Q = np.stack([V[:, 0], y, V[:, 1]], 1); D = up_there(V[:, 0], V[:, 1]); on = F(np.stack([V[:, 0], np.full(len(V), Y1), V[:, 1]], 1)) > .999; D[on] = normal(np.where(on[:, None], np.stack([V[:, 0], np.full(len(V), Y1), V[:, 1]], 1), 1.)[on]); D[(np.abs(V) < 1e-6).all(1)] = (0, 1, 0)
    Q = Q + D * off; P, N = Q[T], D[T]; w = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 1] < 0; P[w], N[w] = P[w][:, ::-1], N[w][:, ::-1]; return (P, N) if off >= 0 else (P[:, ::-1], -N[:, ::-1])
# ------------------------------------------------------------------ outlines, as measured (z, y from the side; x, y from in front)
arc_ = lambda pts, n=2: [tuple(p) for p in curve(pts, n)]
SIDE = [(0, 1.777), (.20, 1.774), (.40, 1.768), (.555, 1.763), *arc_([(.700, 1.756), (.780, 1.743), (.840, 1.716), (.890, 1.672), (.925, 1.610), (.944, 1.525), (.951, 1.400)]), (.951, 1.250), *arc_([(.947, 1.090), (.933, .970), (.900, .888), (.846, .840), (.770, .820)]), *arc_([(.665, .811), (.605, .802), (.563, .770), (.540, .715), (.531, .630)]), (.530, .470), *arc_([(.529, .440), (.516, .377), (.485, .325), (.432, .290), (.370, .283)]), (0, .283)]
GAP = .552      # the pane ends and the door begins
def cross(poly, z):
    """The part of an outline with less z."""
    out = []
    for a, b in zip(poly, [*poly[1:], poly[0]]):
        if a[0] <= z: out.append(a)
        if (a[0] - z) * (b[0] - z) < 0: t = (z - a[0]) / (b[0] - a[0]); out.append((z, a[1] + (b[1] - a[1]) * t))
    return out
LEAF = cross(SIDE, GAP - .0015); WIDE = cross(SIDE, GAP + .0015)
_low = [(.464, 1.240), (.461, 1.000), (.452, .840), (.428, .690), (.417, .610), *arc_([(.413, .590), (.397, .559), (.366, .546)])]
WINDOW = [(.093, 1.688), (.280, 1.688), (.460, 1.686), *_low, (.093, .546)]
NOTCH = [(.093, 1.688), (.280, 1.688), (.460, 1.686), *_low, (.093, .546), (.093, 1.082), *arc_([(.093, 1.082), (.119, 1.128), (.131, 1.190), (.133, 1.260), (.131, 1.350), (.119, 1.410), (.093, 1.456)])[1:]]
PANE = [(.627, 1.674), *arc_([(.735, 1.671), (.790, 1.652), (.822, 1.612), (.836, 1.530), (.843, 1.400)]), (.845, 1.240), (.841, 1.060), (.627, 1.060)]
ARCH = [(.905, .145), (.915, .284), (.930, .46), (.969, .617), (1.032, .751), (1.135, .831), (1.232, .875), (1.328, .8935)]
FRONT = [(0, 1.777), (.13, 1.7755), (.24, 1.770), *arc_([(.335, 1.761), (.450, 1.741), (.527, 1.711), (.592, 1.664), (.637, 1.612), (.667, 1.555)]), (.697, 1.470), (.724, 1.360), (.746, 1.160), (.763, .962), (.773, .900), (.775, .870), (0, .870)]
CLEAR = [(0, 1.752), (.13, 1.750), (.24, 1.744), *arc_([(.328, 1.735), (.430, 1.716), (.500, 1.688), (.556, 1.646), (.597, 1.598), (.624, 1.548)]), (.645, 1.480), (.660, 1.408), (.40, 1.410), (0, 1.410)]
flat_ = lambda f, r: np.array([chart(f(*p)) for p in r])
def shift(q, sx=1, sz=1, d=(0, 0, 0)):
    """A mirror image or a copy turned by 180 degrees; d: moved first."""
    P, N = (q[0] + L(*d)) * [sx, 1, sz], q[1] * [sx, 1, sz]; u = q[3] if len(q) > 3 else None
    if sx * sz < 0: P, N = P[:, ::-1], N[:, ::-1]; u = None if u is None else u[:, ::-1]
    return (P, N, q[2], u)
full = lambda P, N, m: (P, N, np.full(len(P), K(m)), None)
def glue(l):
    l = [q if len(q) == 4 else (*q, None) for q in l if len(q[0])]; return tuple(np.concatenate([q[k] for q in l]) for k in range(3)) + (np.concatenate([np.full((len(q[0]), 3, 2), np.nan) if q[3] is None else q[3] for q in l]),)
def cell(name, nx=1, ny=1, part=(0, 0, 1, 1)): x, y, w, h = Z.CELLS[name]; a, b = np.meshgrid(np.linspace(part[0], part[2], nx + 1), np.linspace(part[1], part[3], ny + 1)); e = .5; return np.stack([(x + e + a * (w - 2 * e)) / 4096, (y + e + b * (h - 2 * e)) / 2048], 2)
def flat(c, u, v, mat, name=None):
    """A plate round c, u to its right and v upwards as one reads it."""
    c, u, v = L(*c), L(*u), L(*v); n = unit(np.cross(u, v)); return quads([[c - u + v, c + u + v], [c - u - v, c + u - v]], [[n, n], [n, n]], mat, uv=None if name is None else cell(name))
def band(A, B, mat, look):
    """A strip between two rows of points; look(middle) says where it faces."""
    return quads([A, B], None, mat, look)
def ribbon(f, pts, w, mat, off=.0016, tol=.0015, closed=False):
    """A line on the shell, w wide; f = S or E, pts as seen that way."""
    q = flat_(f, pts); q = fine(q, tol, closed); q = np.concatenate([q, q[:1]]) if closed else q; sg = np.sign(np.mean([f(*p) for p in pts], 0).round(4)); sg[sg == 0] = 1; P = put(q) * sg; N = normal(P); a, b = np.concatenate([P[-2:-1] if closed else P[:1], P[:-1]]), np.concatenate([P[1:], P[1:2] if closed else P[-1:]]); s = unit(np.cross(N, b - a)) * w / 2; return quads([P + s + N * off, P - s + N * off], [N, N], mat)
def patch(f, x0, x1, y0, y1, mat, name=None, nx=2, ny=1, off=.002):
    """A field of the shell with a picture: from x0 (left as one reads it) to x1, y1 above."""
    P = np.array([[f(a, b) for a in np.linspace(x0, x1, nx + 1)] for b in np.linspace(y1, y0, ny + 1)]); N = normal(P); return quads(P + N * off, N, mat, uv=None if name is None else cell(name, nx, ny))
def plate_on(f, ring, mat, off=.002, holes=()):
    """A flat shape on the shell."""
    return outline(ring, holes, lambda a, b: (lambda p: (p + normal(p) * off, normal(p)))(f(a, b)), mat)
def words(f, x0, x1, y1, mat='zword', off=.005):
    """ZO over OX: the four letters of the logo in two rows, read from x0 to x1, y1 = upper edge."""
    W = json.load(open(f'{H}/letters.json'))['zoox']; s = x1 - x0; o = []; t = W['tall']; wide = .47; k = 1 / wide      # (two letters are as wide as the word)
    for i, r in enumerate(W['letters']):
        rs = [np.array(q, float) for q in r]; c = (rs[0][:, 0].min(), rs[0][:, 0].max()); w = c[1] - c[0]; g = lambda q: np.stack([(q[:, 0] - c[0]) * k * 1.0 + (0 if i % 2 == 0 else 1 - w * k), q[:, 1] * k + (0 if i < 2 else 1 - t * k)], 1); h = [g(q) for q in rs]; h = [h[0]] + [q if len(q) < 18 else q[::2] for q in h[1:]] if len(h[0]) < 18 else [h[0][::2] if i in (1, 2) else h[0]] + [q if len(q) < 18 else q[::2] for q in h[1:]]
        o.append(plate_on(f, [(x0 + a * s, y1 - b * abs(s)) for a, b in h[0]], mat, off, [[(x0 + a * s, y1 - b * abs(s)) for a, b in q] for q in h[1:]]))
    return glue(o)
def both(q): return glue([q, shift(q, -1, 1)])
# ------------------------------------------------------------------ the shell with its glass, one quarter
T1, T2 = .0011, .005      # how far a chord may leave the skin, outside and inside
DEEP = .045      # thickness of a leaf
def draw_in(r, d):
    """inset, but what lies on the middle lines of the car stays there."""
    q = inset(r, d); q[r[:, 0] < 1e-5, 0] = 0; q[r[:, 0] > UE - 1e-5, 0] = UE; return q
def dense(r):
    """Points along the long upright edges of an outline: straight on the car they are not quite straight in the chart."""
    o = []
    for a, b in zip(r, [*r[1:], r[0]]): n = math.ceil(abs(b[1] - a[1]) / .16) if min(a[0], b[0]) > .3 and abs(b[1] - a[1]) > .2 else 1; o += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return o
def quarter(pod):
    """The quarter x > 0, z > 0: outer skin sorted into body, leaf, their panes; the lining; edges of the windows. pod: the leaf that carries the handle."""
    s, e = lambda r: flat_(S, dense(r) if r is not ARCH else r), lambda r: flat_(E, r); g = lambda p: fine(p, T1); leaf = s(LEAF); shut = leaf.copy(); shut[leaf[:, 0] < 1e-6, 0] = .0016; body = {}
    hole = np.concatenate([s(ARCH), e([(.774, .8935), (.6, .8935), (0, .8935)]), [L(UE, VB - .01)], [L(s([(.905, .146)])[0][0], VB - .01)]]); win, pane, clear, wide = s(NOTCH if pod else WINDOW), s(PANE), e(CLEAR), s(WIDE); o = {}
    V, T, tag, top = net([(g(hole), None), (g(win), 'leaf glass'), (g(shut), 'leaf'), (L([-1, v_of(.284)], [.0016, v_of(.284)], [.0016, v_of(1.7755)], [-1, v_of(1.7755)]), 'seal'), (g(wide), 'gap'), (g(pane), 'pane'), (g(s(SIDE)), 'rim'), (g(clear), 'window'), (g(e(FRONT)), 'end')], T1)
    for t in np.unique(tag): o[t] = soup(V, T[tag == t])
    o['lid'] = lid(top, T1)
    # lining: the same with fewer points, a little inside; windows a little smaller
    c = lambda r, d: fine(draw_in(r, d), T2); few = lambda r: np.array([p for i, p in enumerate(r) if i % 2 == 0 or i == len(r) - 1]); jamb = draw_in(leaf, -.006); low = L([-.1, v_of(.26)], [UE + .1, v_of(.26)], [UE + .1, VB - .1], [-.1, VB - .1])
    V, T, tag, top = net([(low, None), (fine(draw_in(hole, -.02), T2), None), (fine(jamb, T2), None), (c(pane, .004), None), (c(clear, .004), None), (fine(draw_in(s(SIDE), -.03), T2), 'dark'), (fine(draw_in(e(FRONT), .004), T2), 'end')], T2, .4)
    o['in'] = {t: soup(V, T[tag == t], -DEEP) for t in np.unique(tag)}; o['in lid'] = lid(top, T2, -DEEP)
    V, T, tag, _ = net([(c(win, .004), None), (fine(leaf, T2), 'leaf'), (L([-1, -1], [9, -1], [9, 9], [-1, 9]), None)], T2, .4); o['leaf in'] = soup(V, T, -DEEP)
    # edges: from the pane inwards round every window, round the leaf, round the hole it leaves
    def edge(ring, d0, d1, mat, tol=T2, out=False, only=lambda u: True):
        r = fine(ring, tol); r = np.concatenate([r, r[:1]]); r1 = np.concatenate([q := fine(ring, tol), q[:1]]); P = put(r); N = normal(P); m = put(r.mean(0)); A, B = P + N * d0, P + N * d1; look = (lambda p: (p - m) * (1 if out else -1)); on = [k for k in range(len(P) - 1) if not (abs(r[k][0]) < 1e-6 and abs(r[k + 1][0]) < 1e-6) and not (r[k][0] > UE - 1e-6 and r[k + 1][0] > UE - 1e-6) and only(max(r[k][0], r[k + 1][0]))]
        return glue([band(A[k:k + 2], B[k:k + 2], mat, look) for k in on])
    o['edges'] = glue([edge(pane, -.003, -DEEP, 'zdark'), edge(clear, -.003, -DEEP, 'zdark')]); o['leaf edges'] = glue([edge(win, -.003, -DEEP, 'zdark'), edge(shut, 0, -DEEP - .004, 'gap', .0025, True, lambda u: u > .002), edge(shut, 0, -DEEP + .005, 'gap', .0025, True, lambda u: u < .002)]); a_, b_ = draw_in(leaf, -.026), draw_in(leaf, .024); k = [i for i in range(len(leaf)) if not (leaf[i][0] < 1e-6 and leaf[(i + 1) % len(leaf)][0] < 1e-6)]; seal = []
    for i in k:
        j = (i + 1) % len(leaf); m = max(1, int(np.ceil(np.linalg.norm(leaf[j] - leaf[i]) / .22))); t = np.linspace(0, 1, m + 1)[:, None]; A, B = put(a_[i] + (a_[j] - a_[i]) * t), put(b_[i] + (b_[j] - b_[i]) * t); q = quads([A - normal(A) * (DEEP + .002), put(leaf[i] + (leaf[j] - leaf[i]) * t) - normal(put(leaf[i] + (leaf[j] - leaf[i]) * t)) * (DEEP + .012), B - normal(B) * (DEEP + .012)], None, 'zdark', lambda p: -normal(p)); seal.append(q)
    o['jamb'] = glue([edge(leaf, -.0005, -DEEP - .012, 'gap', .0025), *seal]); return o
def turn(q): return shift(q, -1, -1)
# ------------------------------------------------------------------ what stands on it
def wheel():
    """Tyre, black rim with four spokes and a silver paddle on each; outside towards +x, about its own middle."""
    r, o, q = RW, .082, .290; n = 28; parts = [lathe([(q * .985, -o * .92, 'tyre'), (r * .955, -o, 'tyre'), (r - .002, -o * .72, 'tyre'), (r - .002, o * .72, 'tyre'), (r * .955, o, 'tyre'), (q * 1.03, o * .97, 'tyre'), (q, o * .84, 'zrim'), (q * .94, o * .74, 'zrim'), (q * .925, -o * .7, 'gap')], (0, 0, 0), 'x', n), lathe([(q * .93, -.030, 'gap'), (0, -.030, 'gap')], (0, 0, 0), 'x', 14), lathe([(0, -.034, 'gap'), (q * .93, -.034, 'gap')], (0, 0, 0), 'x', 14), lathe([(.212, -.012, 'zdisc'), (.120, -.012, 'zdisc')], (0, 0, 0), 'x', 20)]
    at = lambda a, x, u, v: L(x, u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a))
    for k in range(4):
        a = math.radians(19 + 90 * k); f = lambda x, u, v: at(a, x, u, v); fan = lambda ring, x, m, dome=0.: [band([f(x + dome, .194 if dome else .05, 0)] * len(ring), [f(x, *p) for p in ring], m, lambda p: L(1, 0, 0))]
        arm = [(.02, .066), (.085, .054), (.13, .034), (.20, .030), (.285, .040)]; ring = [*arm, *[(u, -v) for u, v in arm[::-1]]]; xs = lambda u: .034 + .022 * min(1, u / .12)
        T = [[f(xs(u), u, -v), f(xs(u) + .004, u, 0), f(xs(u), u, v)] for u, v in arm]; parts.append(quads(T, None, 'zrim', L(1, 0, 0))[:3]); [parts.append(quads([[f(xs(u), u, s * v) for u, v in arm], [f(-.012, u, s * v * .8) for u, v in arm]], None, 'zrim', lambda p, s=s: f(0, 0, s))[:3]) for s in (1, -1)]
        w, l = .0615, .1015; cap = [(l - w + w * math.cos(t), w * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 8)]; ring = [*cap, *[(-u, -v) for u, v in cap]]; ring = [(.194 + u, v) for u, v in ring]; c0 = f(.0725, .194, 0); lv = lambda d, x: [f(x, .194 + (u - .194) * (1 - d / l), v * (1 - d / w)) for u, v in ring]
        A, B, C = lv(.005, .0705), lv(0, .066), lv(.002, .052); cl = lambda r: [*r, r[0]]; P = [[c0, A[i], A[(i + 1) % len(A)]] for i in range(len(A))]; P = [np.array(p) if np.cross(L(*p[1]) - p[0], L(*p[2]) - p[0])[0] > 0 else np.array(p)[::-1] for p in P]; parts.append((np.array(P), np.tile(L(1, 0, 0), (len(P), 3, 1)), np.full(len(P), K('zsilver')))); mid = f(.05, .194, 0); parts.append(quads([cl(A), cl(C)], None, 'zsilver', lambda p: (p - mid) * [.3, 1, 1])[:3])
    parts.append(lathe([(.056, .069, 'wblack'), (.030, .076, 'wblack'), (0, .078, 'wblack')], (0, 0, 0), 'x', 18)); parts.append(lathe([(.082, .030, 'wblack'), (.079, .044, 'wblack')], (0, 0, 0), 'x', 18)); T = np.linspace(0, 2 * math.pi, 19); x0, y0, w, _ = Z.CELLS['z_hub']; R = lambda r, x: [L(x, r * math.cos(t), r * math.sin(t)) for t in T]; D = lambda a: [unit(L(a, math.cos(t), math.sin(t))) for t in T]; uv = lambda r: [((x0 + w / 2 + r / .079 * w * .47 * math.sin(t)) / 4096, (y0 + w / 2 - r / .079 * w * .47 * math.cos(t)) / 2048) for t in T]
    parts.append(quads([R(.056, .069), R(.079, .056)], [D(2.4), D(1.2)], 'zpic', L(1, 0, 0), np.array([uv(.056), uv(.079)]))); parts.append(quads([R(.079, .056), R(.079, .044)], [D(.2), D(0)], 'wblack', lambda p: p * [0, 1, 1])); return glue(parts)
def cover():
    """The cover over the front left wheel: half round in section, from a tip low in front over the top to behind the wheel. It stands still."""
    xc, hw, m = .787, .121, 6; a = np.radians([-23, -22.2, -19.5, -14, -4, 11, 27, 43, 59, 75, 91, 107, 123, 139, 155, 171, 185, 193, 197]); n = len(a) - 1; lo, hi = [], []; G, B = [], []
    for k, t in enumerate(a):
        f = min(1, (math.degrees(t) + 23.5) / 11, (197.5 - math.degrees(t)) / 10); f = max(0, 1 - (1 - f) ** 2.4) ** .5; crown = np.interp(math.degrees(t), [-22, 20, 90, 200], [.419, .421, .426, .424]); lip = .392; w = hw * (1.03 if t < .3 else 1) * f; row, r2 = [], []
        for j in range(m + 1): s = math.pi * j / m; c = math.cos(s); x = xc + w * math.copysign(abs(c) ** .86, c); low = .376 if c > .5 else lip; r = low + (crown - low) * math.sin(s) ** .72 * (.35 + .65 * f); row.append(L(x, WY + r * math.sin(t), WZ + r * math.cos(t))); r2.append(L(xc + w * .97 * math.copysign(abs(c) ** .86, c), WY + (r - .008) * math.sin(t), WZ + (r - .008) * math.cos(t)))
        G.append(row); k % 2 or B.append([r2[0], r2[m // 2], r2[m // 2 + 1], r2[m]])
    mid = L(xc, WY, WZ); out = lambda p: (p - mid) * [.3, 1, 1]; return glue([quads(G, None, 'zcover', out), quads(B, None, 'gap', lambda p: mid - p)])
def sensors():
    """The pod on the front left corner: drum, cluster of cameras, a second drum that hangs under it; and the hump on the roof. Returns body and drum."""
    c = L(.775, 1.648, 1.400); ring = [(-.100, -.118), (-.050, -.156), (.000, -.169), (.050, -.158), (.088, -.125), (.109, -.075), (.114, -.015), (.105, .045), (.080, .087), (.040, .108), (-.010, .112), (-.060, .102), (-.102, .072), (-.128, .025), (-.138, -.030), (-.128, -.080)]; R = np.array(ring); body = []
    lv = lambda d, y: [L(p[0], y, p[1]) + [c[0], 0, c[2]] for p in inset(R, d)]; Y = [(.045, 1.603), (.009, 1.612), (0, 1.648), (.009, 1.683), (.045, 1.692)]; cl = lambda r: [*r, r[0]]; body.append(quads([cl(lv(*q)) for q in Y], None, 'wblack', lambda p: (p - c) * [1, 5, 1]))
    for d, y, s in ((.045, 1.692, 1), (.045, 1.603, -1)): r = lv(d, y); m = np.mean(r, 0); body.append(band([m] * (len(r) + 1), cl(r), 'wblack', lambda p, s=s: L(0, s, 0)))
    for deg in (16, 74, 130):      # cameras: ahead, outwards, back, inwards
        t = math.radians(deg); d = L(math.sin(t), 0, math.cos(t)); u = L(math.cos(t), 0, -math.sin(t)); h = max((L(p[0], 0, p[1]) @ d for p in ring)); e = c + d * (h + .0035); body.append(flat(e, u * .044, L(0, .0335, 0), 'zpic', 'z_eye')); q = cushion((-.048, -.037, -.03), (.048, .037, .0), 'wblack', .014, 1); T = np.stack([u, L(0, 1, 0), d]); body.append((q[0] @ T + e - d * .0015, q[1] @ T, q[2]))
    d = [c + L(.0, .0, .0), L(.640, 1.655, 1.330)]; body.append(tube([c + L(-.05, 0, -.02), L(.640, 1.650, 1.335)], .036, 'wblack', 8)); p = E(.655, 1.60); body.append((lambda q: (q[0], q[1], q[2]))(cushion((.600, 1.560, 1.290), (.690, 1.690, 1.372), 'wblack', .03, 1)))
    # the one below leans: its lower end points inwards and to the middle of the car
    ax = unit(L(-.50, -1, -.30)); u = unit(np.cross(ax, L(0, 0, 1))); v = np.cross(ax, u); q = lathe([(0, .152, 'zcap'), (.034, .150, 'zcap'), (.045, .140, 'zcap'), (.045, .122, 'zcap'), (.043, .121, 'zlidar'), (.043, .080, 'zlidar'), (.045, .079, 'zcap'), (.047, .0, 'zcap')], (0, 0, 0), 'y', 10); M = np.stack([u, ax, -v]); M = M if np.linalg.det(M) > 0 else np.stack([u, ax, v]); body.append((q[0] @ M + c + L(.012, -.030, -.006), q[1] @ M, q[2])); body.append(cushion((c[0] + .045, 1.555, c[2] - .012), (c[0] + .075, 1.612, c[2] + .012), 'zcap', .006, 1))
    x, z = .772, 1.408; body.append(lathe([(.063, 1.688, 'zcap'), (.0605, 1.716, 'zcap'), (.0585, 1.717, 'zcap'), (.0585, 1.738, 'zcap'), (.0565, 1.740, 'zcap')], (x, 0, z), 'y', 14)); drum = glue([lathe([(.0555, 1.740, 'zlidar'), (.0555, 1.793, 'zlidar')], (x, 0, z), 'y', 14), lathe([(.0585, 1.793, 'zcap'), (.0585, 1.838, 'zcap'), (.055, 1.848, 'zcap'), (.044, 1.854, 'zcap'), (0, 1.857, 'zcap')], (x, 0, z), 'y', 14), flat((x, 1.7665, z + .0560), (.012, 0, 0), (0, .026, 0), 'zband')])
    zc = .747; hump = []; rr = lambda hx, hz, r: rounded(-hx, -hz, hx, hz, r, 4); H = [(.076, .154, .044, None), (.073, .150, .044, .014), (.064, .138, .038, 1.914), (.053, .125, .032, 1.941), (.036, .107, .024, 1.952)]; G = []
    for hx, hz, r, y in H: G.append([L(a, (roof(a, zc + b) + (y or -.004)) if y is None or y < 1 else y, zc + b) for a, b in rr(hx, hz, r)])
    m = L(0, 1.90, zc); hump.append(quads([cl(r) for r in G[:2]], None, 'zcap', lambda p: (p - m) * [1, 0, 1] + [0, .02, 0])); hump.append(quads([cl(r) for r in G[1:]], None, 'wblack', lambda p: p - m)); hump.append(band([L(0, 1.954, zc)] * (len(G[-1]) + 1), cl(G[-1]), 'wblack', lambda p: L(0, 1, 0)))
    for s in (1, -1): e = unit(L(0, .42, s)); hump.append(flat(L(s * .012, 1.920, zc + s * .1385), (s * .032, 0, 0), np.cross(e, L(s, 0, 0)) * .026, 'zpic', 'z_eye'))
    return glue(body), drum, glue(hump), (x, z)
def bumper(rear):
    """The dark block under the front window with lamps, slot and plate."""
    o = []; ys = [(.150, 1.655), (.158, 1.700), (.185, 1.748), (.240, 1.772), (.394, 1.788), (.477, 1.785), (.648, 1.757), (.750, 1.737), (.848, 1.718), (.864, 1.710), (.872, 1.692)]; zy = lambda y: np.interp(y, [a for a, _ in ys], [b for _, b in ys]); f = lambda x, y: L(x, y, zy(y) - .16 * x * x); HX = .487
    def nrm(x, y): e = .004; a, b = f(x + e, y) - f(x - e, y), f(x, min(y + e, .871)) - f(x, max(y - e, .151)); return unit(np.cross(a, b))
    # face with the hole of the slot
    slot = rounded(-.343, .650, .343, .846, .048, 4); xs = np.linspace(-HX, HX, 9); pts = [*[(x, ys[0][0]) for x in xs], *[(HX, y) for y, _ in ys[1:]], *[(x, ys[-1][0]) for x in xs[::-1][1:]], *[(-HX, y) for y, _ in ys[::-1][1:-1]]]; n = len(pts); P = [*pts, *slot]; G = [(k, (k + 1) % n) for k in range(n)] + [(n + k, n + (k + 1) % len(slot)) for k in range(len(slot))]; P += [(x, y) for x in xs[1:-1] for y, _ in ys[1:-1] if not (abs(x) < .37 and .62 < y < .87)] + [(x, y) for x in (-.36, 0, .36) for y in (.625,)]
    V, _, T = delaunay_2d_cdt([Vector(p) for p in P], G, [], 0, 1e-5)[:3]; V = np.array([p[:] for p in V]); T = np.array([t for t in T if len(t) == 3]); c = V[T].mean(1); T = T[~inside(np.array(slot), c)]; Q = np.array([f(*p) for p in V]); D = np.array([nrm(*p) for p in V]); p, d = Q[T], D[T]; w = (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * d.sum(1)).sum(1) < 0; p[w], d[w] = p[w][:, ::-1], d[w][:, ::-1]; o.append(full(p, d, 'zbump'))
    s = [*slot, slot[0]]; o.append(band([f(*p) for p in s], [L(p[0], p[1], 1.635) for p in s], 'zbump', lambda p: L(0, .748, 1.6) - p)); o.append(quads([[L(-.345, .85, 1.640), L(.345, .85, 1.640)], [L(-.345, .646, 1.640), L(.345, .646, 1.640)]], None, 'zpic', L(0, 0, 1), cell('z_grille'))); inner = inset(np.array(slot), .004); lip = [*inner, inner[0]]; o.append(band([f(*p) + [0, 0, .0012] for p in s], [f(*p) + [0, 0, -.004] for p in lip], 'zcap', L(0, 0, 1)))
    o.append(cushion((-.285, .702, 1.655), (.285, .766, 1.732), 'zbump', .022, 2)); o.append(both(cushion((.280, .714, 1.650), (.345, .748, 1.690), 'zcover', .008, 1))); o.append(flat((-.118, .736, 1.7335), (.0475, 0, 0), (0, .0197, 0), 'zpic', 'z_num')); o.append(cushion((-.026, .757, 1.700), (.026, .772, 1.748), 'zcover', .005, 1)); o.append(lathe([(.011, 1.7325, 'zcap'), (.009, 1.739, 'zcap'), (0, 1.739, 'wblack')], (0, .728, 0), 'z', 10))
    # sides: they turn away from the face, glossy black, and run back past the wheel
    pl = [(HX, None), (.500, -.022), (.545, -.150), (.560, -.300), (.560, -.82)]; row = lambda y: [f(HX, y) if d is None else L(x, y, max(zy(y) - .038 + d, 1.10)) for x, d in pl]; yy = [q[0] for q in ys]; A = quads([row(y) for y in yy], None, 'wblack', L(1, 0, .4)); o.append(both(A)); u = lambda k: row(yy[k]); o.append(both(band([p * [0, 1, 1] for p in u(-1)], u(-1), 'zbump', L(0, 1, 0)))); o.append(both(band([p * [0, 1, 1] for p in u(0)], u(0), 'gap', L(0, -1, 0))))
    hi = lambda y: [L(0, y, 1.655), L(.44, y, 1.625), L(.53, y, 1.545), L(.553, y, 1.40), L(.553, y, .90)]; o.append(both(band(hi(.868), hi(.8905), 'gap', L(.6, 0, 1)))); a, b = row(.62)[1], row(.62)[2]; t = unit(b - a); up = L(0, 1, 0); g = np.cross(up, t); g = g if g[0] > 0 else -g; right = np.cross(up, g); m = (row(.505)[1] * .42 + row(.505)[2] * .58); m = L(m[0], .505, m[2]) + g * .003; o.append(flat(m, right * .066, up * .066 * 132 / 180 * 1.35, 'zpic', 'z_permit'))
    # lamps: glass cubes with round corners that sit astride of the edge
    ang = math.radians(15); c = L(.486, .750, 1.660); M = np.stack([L(math.cos(ang), 0, -math.sin(ang)), L(0, 1, 0), L(math.sin(ang), 0, math.cos(ang))]); go = lambda q: (q[0] @ M + c, q[1] @ M, *q[2:]); ring_ = lambda h, r, z, k=4: [L(x, y, z) for x, y in rounded(-h * .93, -h, h * .93, h, r, k)]; cl = lambda r: [*r, r[0]]; lamp = []
    out = lambda p: p * [1, 1, 0]; lamp.append(quads([cl(ring_(.094, .036, -.06)), cl(ring_(.096, .037, .030)), cl(ring_(.092, .035, .052))], None, 'zlampred' if rear else 'zlamp', out)); lamp.append(band(cl(ring_(.092, .035, .052)), cl(ring_(.085, .032, .058)), 'zlampred' if rear else 'zlamp', L(0, 0, 1)))
    lit = ('zred', 'zbarred', 'zred') if rear else ('whead', 'zbar', 'whead'); R = [ring_(.085, .032, .058), ring_(.077, .029, .0605), ring_(.066, .025, .0605), ring_(.056, .021, .0565)]
    for k, m_ in enumerate(lit): lamp.append(band(cl(R[k]), cl(R[k + 1]), m_, L(0, 0, 1)))
    lamp.append(band(cl(R[3]), cl(ring_(.051, .019, .0525)), 'zside' if rear else 'zturn', lambda p: L(0, 0, 1))); lamp.append(flat((0, 0, .0525), (.0485, 0, 0), (0, .052, 0), 'zpic', 'z_lens')); o.append(both(go(glue(lamp))))
    # small lamps low down, plate with its hood
    for sg in (1, -1):
        x, y = sg * .424, .394; ring = lambda h, k, r, d: [f(x + a, y + b) + nrm(x, y) * d for a, b in rounded(-h, -k, h, k, r, 2)]; a, b, c_, e = ring(.036, .058, .016, -.001), ring(.032, .054, .014, .0045), ring(.024, .046, .010, .0035), ring(.022, .044, .009, -.0005); q = cl; o += [band(q(a), q(b), 'zcover', lambda p: (p - f(x, y)) + [0, 0, .02]), band(q(b), q(c_), 'zcover', L(0, 0, 1)), band(q(c_), q(e), 'gap', lambda p: f(x, y) - p)]; m = np.mean(e, 0); o.append(band([m] * (len(e) + 1), q(e), 'gap', L(0, 0, 1))); n_ = nrm(x, y); o.append(flat(f(x, y) + n_ * .0028, (.0105, 0, 0), np.cross(n_, L(1, 0, 0)) * .030, 'zred' if rear else 'whead'))
    zp = f(0, .472)[2]; fr = lambda h, k, r, z: [L(a, .472 + b, z - .16 * a * a * .3) for a, b in rounded(-h, -k, h, k, r, 2)]; o += [band(cl(fr(.166, .090, .012, zp - .012)), cl(fr(.164, .088, .011, zp + .014)), 'zcover', lambda p: (p - L(0, .472, zp)) * [1, 1, 0]), band(cl(fr(.164, .088, .011, zp + .014)), cl(fr(.1545, .0785, .004, zp + .014)), 'zcover', L(0, 0, 1)), band(cl(fr(.1545, .0785, .004, zp + .014)), cl(fr(.1545, .0785, .004, zp + .002)), 'gap', lambda p: L(0, .472, zp) - p), flat((0, .472, zp + .003), (.156, 0, 0), (0, .080, 0), 'gap')]
    o.append(cushion((-.166, .5525, zp - .03), (.166, .592, zp + .0245), 'zcover', .013, 2)); return glue(o)
def strip():
    """The black strip under the window: it stands out like an eyelid, dark ovals on it; and the lid under it, by itself."""
    s = [(.969, .001), (.960, .012), (.930, .017), (.899, .027), (.890, .024)]; xs = [-.772, -.765, -.745, -.71, -.66, -.60, -.50, -.34, -.17, 0]; xs = [*xs, *[-x for x in xs[::-1][1:]]]; G, D = [], []
    for y, d in s:
        r, q = [], []
        for x in xs: p = E(x * (1 + (.93 - y) * .10), max(y, .895)); n = normal(p); n = unit(n * [1, 0, 1]); r.append(L(p[0], y, p[2]) + n * d); q.append(n)
        G.append(r); D.append(q)
    a = np.array(xs) - xs[0]; a = _cum(np.array(G[2])); a = a / a[-1]; x0, y0, w, h = Z.CELLS['z_strip']; uv = lambda v: [((x0 + .5 + t * (w - 1)) / 4096, (y0 + .5 + v * (h - 1)) / 2048) for t in a]; o = [quads(G[:2], None, 'zstrip', lambda p: p * [1, 0, 1] + [0, 1, 0]), quads(G[1:4], None, 'zpic', lambda p: p * [1, 0, 1], np.array([uv(0), uv(.5), uv(1)])), quads(G[3:], None, 'zstrip', lambda p: p * [1, 0, 1])]
    low = G[-1]; back = [L(p[0] * .99, .8895, 1.02) for p in low]; under = band(low, back, 'gap', L(0, -1, 0))
    for i in (0, -1): r = [g[i] for g in G]; m = r[0] * 0 + np.mean(r, 0) - D[0][i] * .03; o.append(band([m] * len(r), r, 'zstrip', lambda p, i=i: L(-1 if i == 0 else 1, 0, -.6)))
    return glue(o), under
def houses():
    """Black walls of the wheel house of the front left wheel: from the lip of the arch inwards, and the wall across."""
    r = fine(np.concatenate([flat_(S, ARCH), flat_(E, [(.774, .8935)])]), .004, False); P = put(r); N = normal(P); lipped = P - N * .012; inn = P * [0, 1, 1] + [.56, 0, 0]; c = L(.7, .386, 1.394); o = [band(P, lipped, 'paint', lambda p: c - p), band(lipped, inn, 'gap', lambda p: c - p)]; o.append(quads([[L(.56, .16, .90), L(.56, .16, 1.60)], [L(.56, .89, .90), L(.56, .89, 1.60)]], None, 'gap', L(1, 0, 0))); return glue(o)
def cabin():
    """Half of the inside (z > 0: the bench in front, which looks back): seat, wing with a screen, console, shelf, lamps. The other half is its copy turned round."""
    o = []; al, a2 = 'zaloe', 'zaloe2'
    prof = curve([(.415, .600), (.392, .680), (.400, .745), (.450, .772), (.600, .762), (.760, .742), (.838, .752), (.880, .815), (.922, .960), (.965, 1.130), (.998, 1.270), (1.030, 1.318), (1.075, 1.312)], 1); pr = np.array(prof); c = L(.86, .60)
    def seat(x0, x1):
        G = []
        for x, d in ((x0, .030), (x0 + .012, .009), (x0 + .035, 0), (x1 - .035, 0), (x1 - .012, .009), (x1, .030)):
            t = np.gradient(pr, axis=0); n = unit(np.stack([-t[:, 1], t[:, 0]], 1)); n = n * np.sign((n * (pr - c)).sum(1).mean()); q = pr - n * d; G.append([L(x, y, z) for z, y in q])
        return quads(G, None, al, lambda p: L(0, p[1] - c[1], p[2] - c[0]) + L(.25 * np.sign(p[0] - (x0 + x1) / 2) * (abs(p[0] - (x0 + x1) / 2) > (x1 - x0) / 2 - .02), 0, 0))
    for x0, x1 in ((.150, .672), (-.672, -.150)): o.append(seat(x0, x1)); m = (x0 + x1) / 2; o.append(cushion((m - .135, 1.165, .925), (m + .135, 1.352, 1.005), al, .030, 2, .22)); o.append(cushion((m - .20, .60, .43), (m + .20, .64, .9), a2, 0))
    # wings beside the seats: pale green inside, black towards the door
    w = [(.372, .400), (.362, .60), (.360, 1.10), *arc_([(.360, 1.140), (.372, 1.215), (.420, 1.268), (.500, 1.285)]), (.80, 1.305), (1.10, 1.325), (1.12, .965), (1.05, .950), (.930, .860), (.885, .700), (.87, .400)]
    for sg in (1, -1):
        A, B = [L(sg * .735, y, z) for z, y in w], [L(sg * .682, y, z) for z, y in w]; e = lambda x, d: [L(sg * x, y, z) for z, y in inset(np.array(w), d)]; cl = lambda r: [*r, r[0]]; o.append(quads([cl(e(.735, .012)), cl(e(.722, 0))], None, 'wblack', lambda p: p - L(sg * .71, .85, .75))); o.append(quads([cl(e(.722, 0)), cl(e(.696, 0)), cl(e(.684, .014))], None, a2, lambda p: p - L(sg * .71, .85, .75)))
        for x, m, s in ((.735, 'wblack', 1), (.684, al, -1)): r = e(x, .012 if s > 0 else .014); q = outline([(p[2], p[1]) for p in r], [], lambda a, b, x=x, s=s: (L(sg * x, b, a), L(sg * s, 0, 0)), m); o.append(q)
    # screens: on the wings, turned a little to whoever sits there
    for sg in (1, -1): n = unit(L(-sg, .12, .42)); u = unit(np.cross(L(0, 1, 0), n)); v = np.cross(n, u); m = L(sg * .668, 1.105, .485); q = cushion((-.080, -.097, -.016), (.080, .097, -.001), 'wblack', .010, 1); T = np.stack([u, v, n]); o.append((q[0] @ T + m, q[1] @ T, q[2])); o.append(flat(m + n * .0005, u * .070, v * .0855, 'zscreen', 'z_screen'))
    # console between the seats: cup holders, a place to charge the phone
    o.append(cushion((-.135, .36, .470), (.135, .800, 1.05), 'zshelf', .022, 2)); o.append(cushion((-.140, .78, .98), (.140, 1.200, 1.06), a2, .03, 1, .2)); o.append(flat((0, .8022, .815), (-.075, 0, 0), (0, 0, .055), 'zpic', 'z_pad'))
    for x in (.062, -.062): o.append(lathe([(.040, .802, 'wsilver'), (.034, .803, 'zdark'), (.032, .74, 'zdark'), (0, .74, 'zdark')], (x, 0, .600), 'y', 12))
    o.append(cushion((-.68, .36, .480), (.68, .62, .88), 'zdark', .02, 1)); o.append(flat((0, .372, .4785), (-.60, 0, 0), (0, .004, 0), 'zstrips'))
    o += [quads([[L(x, 1.315, 1.062) for x in q], [L(x, .90, 1.050) for x in q], [L(x, .36, 1.050) for x in q]], None, a2, L(0, 0, -1)) for q in ((-.30, 0, .30), (-.72, -.56), (.56, .72))]; xs = np.linspace(-.80, .80, 13); y = 1.318; back = [E(x * .97, y) - [0, 0, .030] for x in xs]; o.append(band([L(x, y, 1.05) for x in xs], back, 'zshelf', L(0, 1, 0))); lip = [[E(x * .84, h) - normal(E(x * .84, h)) * .050 for x in xs] for h in (1.300, 1.352)]; o.append(band(*lip, 'zdark', L(0, 0, -1))); o.append(band([p + [0, .003, -.050] for p in back], [p + [0, .003, -.036] for p in back], 'zstrips', L(0, 1, 0)))
    return glue(o)
def middle():
    """What lies between the two halves inside: floor, sills, the dark ceiling with its stars, light strips along it."""
    o = [quads([[L(-.80, .36, z), L(-.45, .36, z), L(.45, .36, z), L(.80, .36, z)] for z in (-.89, -.45, 0, .45, .89)], None, 'zfloor', L(0, 1, 0))]
    for sg in (1, -1): o.append(quads([[L(sg * .800, .3605, z) for z in (-.56, .56)], [L(sg * .800, .262, z) for z in (-.56, .56)]], None, 'zdark', L(sg, 0, 0))); o.append(quads([[L(sg * .8035, .345, z) for z in (-.50, .50)], [L(sg * .8035, .335, z) for z in (-.50, .50)]], None, 'zstrips', L(sg, 0, 0))); o.append(quads([[L(sg * .74, .3615, z) for z in (-.50, .50)], [L(sg * .797, .3615, z) for z in (-.50, .50)]], None, 'wsilver', L(0, 1, 0))); o.append(quads([[L(sg * .800, .263, z) for z in (-.56, .56)], [L(sg * .834, .263, z) for z in (-.56, .56)]], None, 'gap', L(0, 1, 0)))
    c = lambda x, z, d: L(x, float(roof(x, z)), z) - up_there(x, z) * d; xs, zs = np.linspace(-.34, .34, 7), np.linspace(.70, -.70, 11); G = [[c(x, z, DEEP + .011) for x in xs] for z in zs]; o.append(quads(G, None, 'zscreen', L(0, -1, 0), cell('z_sky', 6, 10)))
    for sg in (1, -1): o.append(quads([[c(sg * x, z, DEEP + .012) for z in np.linspace(-.72, .72, 11)] for x in (.352, .364)], None, 'zstrips', L(0, -1, 0)))
    return glue(o)
def limb(path, r, mat, n=8, ends=True):
    """A soft body round a line: at each point its half width across the car and along it."""
    p = [L(*q) for q in path]; G = []; T = np.linspace(0, 2 * math.pi, n + 1)
    for i, q in enumerate(p): d = unit(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]); u = L(1, 0, 0) - d * d[0]; u = unit(u) if np.linalg.norm(u) > .3 else unit(np.cross(d, L(0, 1, 0))); v = np.cross(d, u); G.append([q + u * r[i][0] * math.cos(t) + v * r[i][1] * math.sin(t) for t in T])
    C = np.array(p); near = lambda c: c - C[np.linalg.norm(C - c, axis=1).argmin()]; o = [quads([a, b], None, mat, (lambda m: lambda c: c - m)((x + y) / 2)) for a, b, x, y in zip(G, G[1:], p, p[1:])]
    return glue(o + ([band([q] * len(g), g, mat, lambda c, d=d: d) for q, g, d in ((p[0], G[0], p[0] - p[1]), (p[-1], G[-1], p[-1] - p[-2]))] if ends else []))
def someone():
    """A passenger on the left of the bench in front, who looks back, a telephone in the hands."""
    o = [limb([(0, .77, .80), (0, .93, .835), (0, 1.10, .872), (0, 1.215, .885), (0, 1.275, .882)], [(.165, .125), (.158, .118), (.188, .112), (.172, .090), (.066, .060)], 'seat', 8), limb([(0, 1.25, .882), (0, 1.37, .868)], [(.052, .054), (.048, .052)], 'skin', 6, False)]
    o.append(limb([(0, 1.342, .842), (0, 1.362, .846), (0, 1.405, .856), (0, 1.455, .864), (0, 1.505, .866), (0, 1.545, .868), (0, 1.570, .870)], [(.028, .030), (.046, .052), (.063, .078), (.071, .090), (.070, .090), (.054, .070), (.018, .024)], 'skin', 8)); o.append(limb([(0, 1.395, .902), (0, 1.440, .894), (0, 1.490, .880), (0, 1.535, .872), (0, 1.572, .872), (0, 1.592, .874)], [(.056, .050), (.074, .070), (.079, .088), (.075, .090), (.052, .064), (.014, .018)], 'dark', 8)); o.append(cushion((-.011, 1.425, .748), (.011, 1.462, .780), 'skin', .006, 1))
    for s in (1, -1):
        o.append(flat((s * .029, 1.470, .7790), (-.0125, 0, 0), (0, .0050, 0), 'gap')); o.append(limb([(s * .165, 1.225, .885), (s * .212, 1.12, .868), (s * .232, .985, .800), (s * .165, .945, .690), (s * .062, .948, .600)], [(.046, .052), (.050, .054), (.044, .046), (.040, .040), (.030, .030)], 'seat', 6)); o.append(limb([(s * .068, .948, .606), (s * .035, .960, .575)], [(.026, .026), (.024, .022)], 'skin', 6))
        o.append(limb([(s * .080, .815, .810), (s * .100, .828, .600), (s * .105, .812, .440), (s * .105, .770, .392)], [(.082, .072), (.076, .066), (.062, .060), (.058, .050)], 'person', 7)); o.append(limb([(s * .105, .80, .418), (s * .108, .62, .385), (s * .110, .43, .375)], [(.058, .056), (.054, .056), (.042, .044)], 'person', 6)); o.append(cushion((s * .110 - .046, .362, .235), (s * .110 + .046, .445, .430), 'white', .025, 1))
    n = unit(L(0, .72, .69)); u = L(1, 0, 0); v = np.cross(n, u); q = cushion((-.037, -.076, -.004), (.037, .076, .004), 'gap', .003, 1); T = np.stack([u, v, n]); o.append((q[0] @ T + L(0, .990, .565), q[1] @ T, q[2])); return shift(glue(o), 1, 1, (.41, 0, .02))
# ------------------------------------------------------------------ all together
def marks(rear):
    """What is drawn on the skin of the front half: seams, vents, markers, words, the handle. The left side whole, the front end."""
    o, leaf = [], []; line = lambda *a, **k: o.append(ribbon(*a, **k))
    for sz in (1, -1):
        for sx in ((1, -1) if sz > 0 else ()): m = lambda q: shift(q, sx, sz); o += [m(ribbon(S, [(.948, 1.593), (1.10, 1.592), (1.22, 1.591)], .0045, 'gap', .002, .0006)), m(ribbon(S, [(.905, .874), (1.030, .752)], .0045, 'gap', .002, .0006)), m(plate_on(S, rounded(1.017, 1.4045, 1.071, 1.4235, .0085, 3), 'gap', .0018)), m(plate_on(S, rounded(1.022, 1.4085, 1.066, 1.4195, .005, 2), 'zcap', .0032)), m(plate_on(S, rounded(1.238, 1.1605, 1.334, 1.1895, .0135, 3), 'gap', .0018)), m(plate_on(S, rounded(1.247, 1.1665, 1.325, 1.1835, .0080, 3), 'zside' if rear else 'zamber', .0036))]
    for sx in (1, -1):
        z = np.linspace(1.352, 0, 12); P = np.stack([np.full(12, .385), roof(.385, z), z], 1); N = up_there(P[:, 0], z); s = L(.0022, 0, 0); s = unit(np.cross(N, L(0, 0, 1))) * .0022; o.append(shift(quads([P + s + N * .0015, P - s + N * .0015], [N, N], 'gap'), sx, 1))
        q = ribbon(E, [(0, 1.361), (.40, 1.361), (.724, 1.361)], .0060, 'gap', .005); o.append(shift(q, sx, 1)); o.append(shift(plate_on(E, rounded(.684, 1.1705, .714, 1.1815, .005, 2), 'ledgreen', .005), sx, 1))
        x = np.linspace(0, .614, 9); P = np.array([[E(a, y) for a in x] for y in (1.619, 1.576)]); N = normal(P); o += [shift(quads(P + N * .005, N, 'gap'), sx, 1), shift(quads(P - N * .006, -N, 'gap'), sx, 1)]
    line(E, rounded(-.331, .985, -.205, 1.170, .034, 4), .0035, 'zline', .005, closed=True); o.append(plate_on(E, rounded(.287, 1.034, .347, 1.055, .009, 3), 'zcap', .005)); o.append(plate_on(E, rounded(.292, 1.039, .342, 1.050, .004, 2), 'gap', .0065))
    # left side: word and lamp behind the pane at the back, amber lamp in front
    sb = lambda z, y: S(z, y)
    for z0, z1, m in ((.676, .795, 'zside' if rear else 'zamber'), (-.795, -.676, 'zamber' if rear else 'zside')): o.append(plate_on(sb, rounded(z0, .963, z1, 1.027, .012, 3), m, .005)); [o.append(ribbon(sb, [(z0 + (z1 - z0) * t, .966), (z0 + (z1 - z0) * t, 1.024)], .0022, 'zlampred', .0060)) for t in (.25, .5, .75)]
    return glue(o)
def shine(rear, up=0.):
    """What one knows it by from afar: the word and the bar of light. up: further out, for the middle model, whose glass is coarser."""
    o = [words(E, -.514, -.436, 1.108, off=.005 + up), words(S, -.669, -.767, 1.164, off=.005 + up)]
    for y0, y1, m in ((1.598, 1.609, 'zbarred' if rear else 'zbar'), (1.587, 1.598, 'zred' if rear else 'zbar')): x = np.linspace(0, .614, 9); P = np.array([[E(a, y) for a in x] for y in (y1, y0)]); N = normal(P); q = quads(P + N * (.009 + up), N, m); o += [q, shift(q, -1, 1)]
    return glue(o)
def handle(sz):
    """On a leaf of the left side: the thin line round its foot; behind the middle also the black pod with handle and keypad."""
    f = lambda z, y: S(z, y); o = [ribbon(f, [(sz * a, b) for a, b in [(.418, .519), (.418, .464), *arc_([(.418, .455), (.408, .420), (.378, .400)]), (.096, .399), (.096, .519)]], .0055, 'zline', .005)]
    if sz < 0:
        o.append(ribbon(f, [(-a, b) for a, b in arc_([(.003, 1.446), (.045, 1.436), (.078, 1.402), (.094, 1.350), (.095, 1.260), (.093, 1.165), (.080, 1.117), (.047, 1.085), (.003, 1.073)])], .0055, 'gap', .005)); disc = lambda z, y, r: [(z + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)[:-1]]
        o.append(plate_on(f, disc(-.047, 1.372, .0145), 'zword', .005)); o.append(patch(f, -.024, -.070, 1.300, 1.346, 'zpic', 'z_key', 1, 1, .005)); o.append(plate_on(f, rounded(-.073, 1.185, -.022, 1.281, .013, 3), 'gap', .005)); o.append(plate_on(f, rounded(-.0675, 1.191, -.0275, 1.275, .009, 3), 'zlamp', .0068)); [o.append(plate_on(f, rounded(z - .0065, 1.1655, z + .0065, 1.1725, .003, 2), 'gap', .005)) for z in (-.031, -.064)]
    return glue(o)
def build():
    parts = []; add = lambda q, move=0, ins=0: parts.append((q if len(q) == 4 else (*q, None), move, ins)); A, B = quarter(False), quarter(True); of = lambda q, m: full(*q, m); rest = {'paint': 'paint', 'gap': 'gap', 'rim': 'zblack', 'pane': 'zpane', 'window': 'zwin', 'end': 'zblack', 'lid': 'paint'}
    lined = {'dark': 'zdark', 'end': 'zdark', 'paint': 'zwall'}; H_ = []; hump = None
    for q, sz in ((A, 1), (B, -1)):      # the left side: the quarter in front, the one behind with the handle
        for t, m in rest.items(): H_.append((shift(of(q[t], m), 1, sz), 0, 0))
        for t, m in lined.items(): H_.append((shift(of(q['in'][t], m), 1, sz), 0, 1))
        H_.append((shift(of(q['in lid'], 'zwall'), 1, sz), 0, 1)); H_.append((shift(q['edges'], 1, sz), 0, 1)); H_.append((shift(q['jamb'], 1, sz), 0, 1))
        l = 'fore' if sz > 0 else 'aft'; H_.append((shift(of(q['seal'], 'gap'), 1, sz), l, 0)); H_.append((glue([shift(of(q['leaf'], 'zblack'), 1, sz), shift(of(q['leaf glass'], 'zpane'), 1, sz), handle(sz)]), l, 0)); H_.append((glue([shift(of(q['leaf in'], 'zdark'), 1, sz), shift(q['leaf edges'], 1, sz)]), l, 1))
        # 4: always kept, but not in the middle model; 3: there alone, a hair in front, for what is hidden goes
        for sx in (1,): H_ += [(shift(houses(), 1, sz, d), 0, i) for i, d in ((4, (0, 0, 0)), (3, (.003, -.003, 0)))]; H_.append((shift(cover(), 1, sz), 0, 0))
    body, drum, hump, (dx, dz) = sensors(); H_.append((body, 0, 0)); H_.append((shift(body, -1, 1), 0, 0)); H_.append((hump, 0, 0)); H_.append((drum, 'd+', 0)); H_.append((shift(drum, -1, 1), 'd-', 0)); lids, under = strip(); H_ += [(lids, 0, 0), (under, 0, 4), (shift(under, d=(0, -.003, 0)), 0, 3)]; H_.append((cabin(), 0, 1))
    names = {}
    for k in (0, 1):      # 0: front and left side, 1: rear and right side, whose leaves move: seen from the middle of the car the one in front is the turned copy of the one behind
        go = turn if k else (lambda q: q)
        for q, m, i in [*H_, (bumper(k), 0, 0), (marks(k), 0, 0), (shine(k), 0, 4), (shine(k, .016), 0, 3)]:
            if m in ('fore', 'aft'): m = 0 if not k else BACK if m == 'fore' else AHEAD
            elif m: m = f'{m}{k}'
            add(go(q), m, i)
    add(middle(), 0, 1); add(cushion((-.79, .150, -.90), (.79, .20, .90), 'gap', 0)); add(cushion((-.55, .150, -1.62), (.55, .17, 1.62), 'gap', 0))
    # black, for the middle model alone: what shows where the door was
    ring = [(z, y) for z, y in cross(SIDE, GAP)]; ring = [*ring, *[(-z, y) for z, y in ring[::-1] if z > 1e-6]]; add(outline(ring[::2], [], lambda a, b: (S(a, b) * [-1, 1, 1] + [.09, 0, 0], L(-1, 0, 0)), 'gap'), 0, 3)
    w = wheel()
    for sg, z in ((1, WZ), (-1, WZ), (1, -WZ), (-1, -WZ)): add(shift(w, sg, 1, (0, 0, 0))[:0] or (lambda q: (q[0] + L(sg * WX, WY, z), *q[1:]))(shift(w, sg, 1)), 'wheel', 4)      # (kept whole: they turn under their covers)
    add(someone(), SOMEONE, 1)
    hubs = dict(wheel=[[sg * WX, WY, z, RW] for z in (WZ, -WZ) for sg in (1, -1)]); hubs[AHEAD] = [-.86, 0, .28, 0, 13]; hubs[BACK] = [-.86, 0, -.28, 0, 14]
    for k, s in ((0, 1), (1, -1)):
        for n, sx in (('d+', 1), ('d-', -1)): hubs[f'{n}{k}'] = [s * sx * dx, 0, s * dz, 0, 3 if (sx * s) > 0 else 4]
    hubs[SOMEONE] = [.41, .6, .8, 0, 5]; ex, ey, ez = EYE
    O = own.finish([(q[:3], m, i) for q, m, i in parts], hubs); O['uv'] = np.concatenate([np.full((len(q[0]), 3, 2), np.nan) if q[3] is None else q[3] for q, _, _ in parts]); O['eyes'] = [(ex + a, ey + b, ez + c) for a in (-.08, 0, .10) for b in (-.10, 0, .05) for c in (-.05, .10)] + [(-ex, ey, ez), (ex, ey, -ez), (-ex, ey, -ez), (0, 1.35, 0), (-.55, 1.3, 0), (-.5, .8, 0)]
    count = {}; [count.__setitem__((m or 'still', i), count.get((m or 'still', i), 0) + len(q[0])) for q, m, i in parts]; print('  triangles', sum(count.values()), count); mats = {}; [mats.__setitem__(NAMES[a], mats.get(NAMES[a], 0) + int(b)) for q, _, _ in parts for a, b in zip(*np.unique(q[2], return_counts=True))]; print('  by colour', dict(sorted(mats.items(), key=lambda t: -t[1]))); return O
if __name__ == '__main__':
    O = build(); P, N, M = O['soup']; a = sys.argv[sys.argv.index('--') + 1:]; np.savez(a[0], P=P.astype(np.float32), N=N.astype(np.float32), M=M, uv=O['uv'].astype(np.float32), wheel=O['wheel'], inside=O['inside'], names=np.array(NAMES))
