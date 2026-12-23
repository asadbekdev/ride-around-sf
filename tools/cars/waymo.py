"""The driverless taxi of San Francisco as it is: a white Jaguar I-PACE with Waymo's sensors of the fifth generation. own.robo() asks for it.
The car itself comes from "Jaguar I-pace Concept" by David_Holiday (CC BY 4.0, raw/models/3ea10699...glb): its loose pieces are sorted into our materials, the right rear door is cut free, everything is thinned (thin.mjs), wheels, grilles and badges are replaced, and sensors, lettering, jambs and screens are built here after the photos in raw/ref/waymo.
Axes: x left, y up, z forward, metres. To look at the parts alone: Blender -b --python tools/cars/waymo.py -- out.npz, then shots/waymo/work/view.py."""
import bpy, bmesh, json, math, os, struct, subprocess, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); R = os.path.join(H, '..', '..')
import own, marks; from own import cushion, curve, lathe, mesh, tube, NAMES
K = NAMES.index; SRC = f'{R}/raw/models/3ea106994ec9442eb4b72906026fa215.glb'
AX, REAR, RW, WX = 1.503, -1.491, .385, .803      # axles, radius of a tyre, middle of a wheel
DOOR, STEER, SPIN, SHOW, SOMEONE = 'door', 'steer', 'spin', 'show', 'chance'; HINGE = (-.905, -.172); WHEEL = (.375, 1.07, .585); TILT = .29      # hinge (x, z); hub and lean of the steering wheel, also in paint.ts
# the right rear door seen from the side (z, y): the shut line, front edge from below, then the roof, then back down round the wheel arch
FRONT = [(-.168, .296), (-.168, .56), (-.163, .77), (-.168, .93), (-.192, 1.01), (-.230, 1.09), (-.245, 1.14), (-.345, 1.497)]
OUT = [*FRONT, (-.55, 1.492), (-.782, 1.476), (-.964, 1.446), (-1.176, 1.373), (-1.335, 1.30), (-1.357, 1.269), (-1.362, 1.185), (-1.232, .791), (-1.167, .733), (-1.104, .647), (-1.071, .577), (-1.048, .496), (-1.04, .296)]
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def load():
    """The source, turned and scaled into our axes: material -> (corners, directions)."""
    bpy.ops.import_scene.gltf(filepath=SRC); bpy.context.view_layer.update(); out = {}; s = 4.682 / (7.697816 + 6.6994944); f = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles); lt, vi = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32); m.loop_triangles.foreach_get('loops', lt); m.loop_triangles.foreach_get('vertices', vi); co, no = np.empty(len(m.vertices) * 3, np.float32), np.empty(len(m.loops) * 3, np.float32); m.vertices.foreach_get('co', co); m.corner_normals.foreach_get('vector', no); M = np.array(o.matrix_world)
        out[m.materials[0].name] = (f(co.reshape(-1, 3)[vi] @ M[:3, :3].T + M[:3, 3]).reshape(-1, 3, 3) * s * [.988, 1, 1] + [0, .759, .162], unit(f(no.reshape(-1, 3)[lt] @ np.linalg.inv(M[:3, :3]))).reshape(-1, 3, 3))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    return out
def islands(P, tol=5000):
    _, inv = np.unique(np.round(P.reshape(-1, 3) * tol).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1, 3); l = np.arange(inv.max() + 1)
    while True:
        m = l[inv].min(1); new = l.copy(); [np.minimum.at(new, inv[:, k], m) for k in range(3)]; new = new[new]
        if (new == l).all(): return l[inv[:, 0]]
        l = new
def split(P, N, ax, c):
    """Cuts triangles by the line ax . p = c; returns what lies below and what lies above it."""
    d = P @ np.array(ax, float) - c; lo, hi = (d <= 1e-7).all(1), (d >= -1e-7).all(1); hi &= ~lo; A, B = [(P[lo], N[lo])], [(P[hi], N[hi])]; a, b = [], []
    for p, n, e in zip(P[~lo & ~hi], N[~lo & ~hi], d[~lo & ~hi]):
        for sg, out in ((-1, a), (1, b)):
            q = []
            for k in range(3):
                i, j = k, (k + 1) % 3
                if e[i] * sg >= 0: q.append((p[i], n[i]))
                if e[i] * e[j] < 0: t = e[i] / (e[i] - e[j]); q.append((p[i] + (p[j] - p[i]) * t, n[i] + (n[j] - n[i]) * t))
            for k in range(1, len(q) - 1): out.append((np.array([q[0][0], q[k][0], q[k + 1][0]]), unit(np.array([q[0][1], q[k][1], q[k + 1][1]]))))
    for l, o in ((A, a), (B, b)):
        if o: l.append((np.array([x[0] for x in o]), np.array([x[1] for x in o])))
    return tuple(tuple(np.concatenate([x[k] for x in l]) for k in (0, 1)) for l in (A, B))
def cut_out(P, N, front, back):
    """Cuts triangles along an outline given by its front and its back edge, both from below (z, y); returns inside, outside."""
    fr, bk = np.array(front, float), np.array(back, float); I, O = [], []; ys = sorted({*np.round(fr[:, 1], 5), *np.round(bk[:, 1], 5)}); ys = [y for i, y in enumerate(ys) if i == 0 or y - ys[i - 1] > .004]; low, rest = split(P, N, (0, 1, 0), ys[0]); O.append(low)
    for y0, y1 in zip(ys, ys[1:]):
        slab, rest = split(*rest, (0, 1, 0), y1)
        for e, sg in ((bk, 1), (fr, -1)):
            z0, z1 = np.interp([y0 + 1e-6, y1 - 1e-6], e[:, 1], e[:, 0]); ax = np.array([0, -(z1 - z0), y1 - y0]) * sg; off, slab = split(*slab, ax, ax @ [0, y0, z0]); O.append(off)      # (keeps what lies in front of the back edge and behind the front edge)
        I.append(slab)
    O.append(rest); return tuple(tuple(np.concatenate([x[k] for x in l]) for k in (0, 1)) for l in (I, O))
def thin(groups):
    """[(P, N, dict(err=metres, ...))] -> the same, thinned by meshoptimizer."""
    h = json.dumps([dict(n=len(P), **o) for P, N, o in groups]).encode(); h += b' ' * (-len(h) % 4); a, b = f'{R}/raw/cars/_thin.in', f'{R}/raw/cars/_thin.out'
    with open(a, 'wb') as f: f.write(struct.pack('<I', len(h)) + h); [f.write(P.astype('<f4').tobytes() + N.astype('<f4').tobytes()) for P, N, _ in groups]
    subprocess.run(['node', f'{H}/thin.mjs', a, b], check=True); d = open(b, 'rb').read(); l = struct.unpack('<I', d[:4])[0]; o = 4 + l; out = []
    for n in json.loads(d[4:o]): P = np.frombuffer(d, '<f4', n * 9, o).reshape(-1, 3, 3).astype(float); N = np.frombuffer(d, '<f4', n * 9, o + n * 36).reshape(-1, 3, 3).astype(float); o += n * 72; out.append((P, N))
    os.remove(a); os.remove(b); return out
class Look:
    """A surface to feel for: where a ray meets it and which way it looks there."""
    def __init__(s, P, N): s.P, s.N = P, N; s.b = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist())
    def ray(s, o, d, far=9):
        h = s.b.ray_cast(Vector(o), Vector(d), far)
        if h[0] is None: return None
        p = np.array(h[0]); A, B, C = s.P[h[2]]; n = np.cross(B - A, C - A); q = n @ n or 1; u, v = np.cross(C - B, p - B) @ n / q, np.cross(A - C, p - C) @ n / q; m = unit(s.N[h[2]][0] * u + s.N[h[2]][1] * v + s.N[h[2]][2] * (1 - u - v)); return p, m if m @ np.array(d) < 0 else -m
    VIEW = {'right': lambda a, b: ((-9, b, a), (1, 0, 0)), 'left': lambda a, b: ((9, b, a), (-1, 0, 0)), 'front': lambda a, b: ((a, b, 9), (0, 0, -1)), 'rear': lambda a, b: ((a, b, -9), (0, 0, 1)), 'top': lambda a, b: ((a, 9, b), (0, -1, 0))}
    def at(s, view, a, b): r = s.ray(*s.VIEW[view](a, b)); assert r is not None, (view, a, b); return r
def quads(G, D, mat, toward=None, uv=None):
    """A net of corners G[i][j] with directions D (None: from the net itself) as triangles; toward: a direction or a function of the middle that says where they look."""
    G = np.array(G, float); D = None if D is None else np.array(D, float); P, N, U = [], [], []
    if D is None:
        du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
        if np.allclose(G[0], G[-1]): du[0] = du[-1] = G[1] - G[-2]
        if np.allclose(G[:, 0], G[:, -1]): dv[:, 0] = dv[:, -1] = G[:, 1] - G[:, -2]
        D = unit(np.cross(du, dv))
    for i in range(G.shape[0] - 1):
        for j in range(G.shape[1] - 1):
            for t in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                p, n = np.array([G[c] for c in t]), np.array([D[c] for c in t]); u = None if uv is None else np.array([uv[c] for c in t]); g = np.cross(p[1] - p[0], p[2] - p[0])
                if np.linalg.norm(g) < 1e-10: continue
                w = (toward(p.mean(0)) if callable(toward) else toward) if toward is not None else n.mean(0)
                if g @ np.array(w) < 0: p, n = p[::-1], n[::-1]; u = None if u is None else u[::-1]; g = -g
                n = np.where((n @ g)[:, None] < 0, -n, n); P.append(p); N.append(n); U.append(u)
    return np.array(P), np.array(N), np.full(len(P), K(mat)), None if uv is None else np.array(U)
def cell(name, nx, ny, mirror=False, part=(0, 0, 1, 1)):
    """Places in the picture for a net of nx by ny fields, row 0 at the top."""
    x, y, w, h = marks.CELLS[name]; a, b = np.meshgrid(np.linspace(part[0], part[2], nx + 1), np.linspace(part[1], part[3], ny + 1)); a = 1 - a if mirror else a; e = .5; return np.stack([(x + e + a * (w - 2 * e)) / 4096, (y + e + b * (h - 2 * e)) / 2048], 2)
def patch(on, view, box, name, mat, nx=4, ny=2, off=.0014, mirror=False, part=(0, 0, 1, 1)):
    """A picture laid on a surface. box: left, top, right, bottom as somebody standing on that side sees it."""
    G, D = [], []
    for b in np.linspace(box[1], box[3], ny + 1): r = [on.at(view, a, b) for a in np.linspace(box[0], box[2], nx + 1)]; G.append([p + n * off for p, n in r]); D.append([n for _, n in r])
    return quads(G, D, mat, uv=cell(name, nx, ny, mirror, part))
def flat(c, u, v, mat, name=None, mirror=False, part=(0, 0, 1, 1)):
    """A plate round c, u to its right and v upwards as one reads it."""
    c, u, v = (np.array(q, float) for q in (c, u, v)); G = [[c - u + v, c + u + v], [c - u - v, c + u - v]]; n = unit(np.cross(u, v)); return quads(G, [[n, n], [n, n]], mat, uv=None if name is None else cell(name, 1, 1, mirror, part))
def outline(ps, holes, put, mat):
    """Flat letters: outline and holes in the plane, put(x, y) -> place, direction."""
    v = [[Vector((x, y, 0)) for x, y in q] for q in [ps, *holes]]; all_ = [p for q in [ps, *holes] for p in q]; W = [put(*p) for p in all_]; P, N = [], []
    for t in tessellate_polygon(v):
        p, n = np.array([W[k][0] for k in t]), np.array([W[k][1] for k in t]); g = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(g) < 1e-12: continue
        if g @ n.mean(0) < 0: p, n = p[::-1], n[::-1]
        P.append(p); N.append(n)
    return np.array(P), np.array(N), np.full(len(P), K(mat)), None
def word(on, view, x0, x1, y, mat, off): s = x1 - x0; return [outline([(a, b) for a, b in o], hs, lambda a, b: (lambda r: (r[0] + r[1] * off, r[1]))(on.at(view, x0 + a * s, y + (marks.TALL / 2 - b) * abs(s))), mat) for o, hs in WORD]
WORD = [(o if len(o) < 20 else o[::2], [h if len(h) < 20 else h[::2] for h in hs]) for o, hs in marks.WAYMO]
def mirror(q): F = np.array([-1, 1, 1]); return (q[0] * F)[:, ::-1], (q[1] * F)[:, ::-1], q[2], None if len(q) < 4 or q[3] is None else q[3][:, ::-1]
def inset(ring, d):
    """An outline drawn in by d (a number or one for each corner)."""
    p = np.array(ring, float); a, b = np.roll(p, 1, 0), np.roll(p, -1, 0); area = (p[:, 0] * b[:, 1] - p[:, 1] * b[:, 0]).sum(); e, f = unit(p - a), unit(b - p); r = lambda v: np.stack([-v[:, 1], v[:, 0]], 1) * np.sign(area); n = unit(r(e) + r(f)); c = np.clip((n * r(e)).sum(1), .5, 1); return p + n * (np.asarray(d) / c)[..., None]
def dense(ring, step=.05):
    out = []
    for a, b in zip(ring, [*ring[1:], ring[0]]): a, b = np.array(a, float), np.array(b, float); n = max(1, round(np.linalg.norm(b - a) / step)); out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out)
def road_wheel(at, sg):
    """Tyre and the black wheel with fifteen thin spokes, outside towards sg * x."""
    r, o, q = RW, .125, .248; T = lathe([(q * .97, -o * .9, 'tyre'), (r * .95, -o, 'tyre'), (r, -o * .72, 'tyre'), (r, o * .72, 'tyre'), (r * .955, o * .98, 'tyre'), (q * 1.2, o * 1.0, 'tyre'), (q, o * .88, 'wwheel'), (q * .955, o * .82, 'wwheel'), (q * .93, -o * .5, 'gap')], (0, 0, 0), 'x', 30); parts = [T, lathe([(0, o * .02, 'gap'), (q * .94, o * .02, 'gap')], (0, 0, 0), 'x', 12), lathe([(.036, o * .66, 'wwheel'), (.062, o * .58, 'wwheel'), (.07, o * .2, 'wwheel')], (0, 0, 0), 'x', 10)]; P, N = [], []
    for k in range(15):
        a = 2 * math.pi * k / 15; c, s = math.cos(a), math.sin(a); turn = lambda v: np.array([v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c]); e = [np.array(v, float) for v in ((o * .62, .05, -.0075), (o * .62, .05, .0075), (o * .84, q * .97, .0125), (o * .84, q * .97, -.0125))]; b = [v * [1, 1, .55] - [.035, 0, 0] for v in e]
        for f, n in ((e, (1, -.1, 0)), ([e[1], b[1], b[2], e[2]], (.25, 0, 1)), ([e[0], b[0], b[3], e[3]], (.25, 0, -1))):
            f, n = [turn(v) for v in f], turn(unit(np.array(n, float)))
            for t in ((0, 1, 2), (0, 2, 3)): p = np.array([f[j] for j in t]); P.append(p if np.cross(p[1] - p[0], p[2] - p[0]) @ n > 0 else p[::-1]); N.append(np.tile(n, (3, 1)))
    parts.append((np.array(P), np.array(N), np.full(len(P), K('wwheel')))); P, N, M = own.join(*parts); P, N = (P, N) if sg > 0 else ((P * [-1, 1, 1])[:, ::-1], (N * [-1, 1, 1])[:, ::-1]); cap = flat((sg * (o * .665), 0, 0), (0, 0, -.036 * sg), (0, .036, 0), 'wpic', 'w_cap'); uv = np.full((len(P), 3, 2), np.nan)
    return np.concatenate([P, cap[0]]) + at, np.concatenate([N, cap[1]]), np.concatenate([M, cap[2]]), np.concatenate([uv, cap[3]])
def ribbon(on, view, pts, w, mat, off=.0024, closed=False):
    """A line w wide on a surface, seen from the side."""
    p = np.array(pts, float); a, b = (np.roll(p, 1, 0), np.roll(p, -1, 0)) if closed else (np.concatenate([p[:1], p[:-1]]), np.concatenate([p[1:], p[-1:]])); t = unit(b - a); n = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2; rows = [[on.at(view, *(q + s * m)) for q, m in zip(p, n)] for s in (1, -1)]; rows = [r + r[:1] for r in rows] if closed else rows; return quads([[q + m * off for q, m in r] for r in rows], [[m for _, m in r] for r in rows], mat)
def rounded(x0, y0, x1, y1, r, n=3): return [(cx + r * math.cos(a), cy + r * math.sin(a)) for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 1), (x0 + r, y0 + r, 2), (x1 - r, y0 + r, 3)) for a in np.linspace(a0, a0 + 1, n) * math.pi / 2]
def turned(q, angle, at):
    """Turns a part about the y axis and puts it at a place."""
    c, s = math.cos(angle), math.sin(angle); T = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); return (q[0] @ T.T + at, q[1] @ T.T, *q[2:])
def honeycomb(P, half, y0, y1, back, part=(0, 0, 1, 1)):
    """A grille: its own outline filled with a net that follows its front, honeycomb drawn on it, one half the mirror image of the other."""
    from mathutils.geometry import convex_hull_2d; v = P.reshape(-1, 3); h = [v[k, :2] for k in convex_hull_2d([Vector(p) for p in v[:, :2]])]; h = [p for k, p in enumerate(h) if k == 0 or np.linalg.norm(p - h[k - 1]) > .012]; f = lambda x, y: np.stack([np.ones_like(x), x ** 2, x ** 4, y, y ** 2, x ** 2 * y], -1); front = np.array([v[(abs(v[:, 0] - a) < .02) & (abs(v[:, 1] - b) < .02)][:, 2].max(initial=-9) for a in np.linspace(-half, half, 25) for b in np.linspace(y0, y1, 9)]); g = np.array([(a, b) for a in np.linspace(-half, half, 25) for b in np.linspace(y0, y1, 9)]); ok = front > 0; k = np.linalg.lstsq(f(g[ok, 0], g[ok, 1]), front[ok], rcond=None)[0]; z = lambda x, y: float(f(np.array(x), np.array(y)) @ k) - back
    pts = [*h, *[(a, b) for a in np.linspace(-half, half, 11)[1:-1] for b in np.linspace(y0, y1, 5)[1:-1]], (0, y0 + .01), (0, y1 - .01)]; V, _, F = delaunay_2d_cdt([Vector(p) for p in pts], [], [list(range(len(h)))], 1, 1e-5)[:3]; V = [np.array((p[0], p[1], z(p[0], p[1]))) for p in V]; x, y, w, hh = marks.CELLS['w_grille']; Pt, U = [], []
    for t in F:
        t = list(t)
        for j in range(1, len(t) - 1): p = np.array([V[t[0]], V[t[j]], V[t[j + 1]]]); p = p if np.cross(p[1] - p[0], p[2] - p[0])[2] > 0 else p[::-1]; Pt.append(p); U.append([((x + .5 + min(abs(q[0]) / half, 1) * (w - 1) * part[2]) / 4096, (y + .5 + np.clip((y1 - q[1]) / (y1 - y0), 0, 1) * (hh - 1) * part[3]) / 2048) for q in p])
    P = np.array(Pt); return P, np.repeat(unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))[:, None], 3, 1), np.full(len(P), K('wpic')), np.array(U)
def sort(S):
    """Every loose piece of the source into a heap: (material, error in metres, moving part, inside) -> triangles. Also the outline of the hole for the door in the lining."""
    g = {}; seen = lambda q, *k: g.setdefault(k, []).append(q) if len(q[0]) else None; low = inset(OUT, [.036 if y < 1.1 else .046 if z > -.36 else .030 for z, y in OUT]); low[:, 1] = np.maximum(low[:, 1], .40); fr, bk = low[:8], np.array([low[7], *low[8:]])[::-1]; bk = bk[np.argsort(bk[:, 1], kind='stable')]
    def cut(q, a, b): return cut_out(*q, a, b)
    def each(n):
        P, N = S[n]; l = islands(P)
        for i in np.unique(l): q = l == i; v = P[q].reshape(-1, 3); yield (P[q], N[q]), v.min(0), v.max(0), int(q.sum())
    leaf = lambda lo, hi: DOOR if hi[0] < -.5 and lo[2] > -1.4 and hi[2] < -.16 else 0; at = lambda lo, hi, *b: all(b[k * 2] <= lo[k] and hi[k] <= b[k * 2 + 1] for k in range(3)); big = 9
    fair = [q for q, lo, hi, n in each('Body') if at(lo, hi, .7, 1, .4, 1.1, .85, 2.2)]      # the left front wing serves both sides: the right one has a hole for a badge
    for q, lo, hi, n in each('Body'):
        if hi[0] < -.7 and lo[2] > .85 and hi[2] < 2.2 and lo[1] > .4 and hi[1] < 1.1: continue
        if hi[1] < .52 and (hi[2] < -1.8 or lo[2] > 1.8 and n < 1000): seen(q, 'wtrim', .002, 0, 0); continue      # slits beside the lower intake, corners of the bumper behind: black on the cars here
        if hi[0] < -.5 and lo[2] < -1.2 and hi[2] > .9 and hi[1] < 1.3: a, b = cut(q, FRONT, [(-3, .2), (-3, 1.6)]); seen(a, 'paint', .0025, DOOR, 0); seen(b, 'paint', .0025, 0, 0)
        else: seen(q, 'paint', .0025, leaf(lo, hi), 0)
    for P, N in fair: seen((P, N), 'paint', .0025, 0, 0); seen(((P * [-1, 1, 1])[:, ::-1], (N * [-1, 1, 1])[:, ::-1]), 'paint', .0025, 0, 0)
    for q, lo, hi, n in each('Body_noir'):
        m = leaf(lo, hi); c = (lo + hi) / 2
        if hi[1] < .6 and hi[2] < 1.1 and lo[2] > -1.1 and hi[1] > .4: seen(q, 'paint', .0025, m, 0)      # lower doors: white as on the cars here
        elif lo[1] > .4 and hi[1] < .7 and c[2] > 2 and abs(c[0]) > .7: seen(q, 'wtrim', .0018, 0, 0)
        elif lo[1] > 1.0: seen(q, 'wtrim' if n == 224 else 'wblack', .0025, m, 0)
        elif hi[1] < .53 and lo[2] < -1.7: c = q[0].mean(1); k = (c[:, 1] < .375) & (np.abs(c[:, 0]) < .60) & (c[:, 2] < -2.12); seen((q[0][k], q[1][k]), 'wsilver', .002, 0, 0); seen((q[0][~k], q[1][~k]), 'wtrim', .003, 0, 0)
        else: seen(q, 'wtrim', .003, m, 0)
    for q, lo, hi, n in each('Body_blue'): seen(q, 'gap', .003, leaf(lo, hi), 0)
    for q, lo, hi, n in each('Chrome'):
        if 1900 < n < 2400 and lo[0] < -.4: seen(q, 'wblack', .002, 0, 0)
    for q, lo, hi, n in each('Plastique_noir'):
        if 'plate' and lo[2] < -2.25 and abs(lo[0]) < .3: continue
        if n > 7000 or (n in (480, 320, 164, 3034)): continue
        seen(q, 'wtrim', .004, 0, 0)
    for q, lo, hi, n in each('Partie_noir'):
        if lo[1] > 1.0 and hi[0] - lo[0] < .4: a, b = cut(q, FRONT, [(-3, .2), (-3, 1.6)]) if hi[0] < 0 else (None, q); a and seen(a, 'gap', .002, DOOR, 0); seen(b, 'gap', .002, 0, 0)
    seen(S['Miroir'], 'chrome', .003, 0, 0); seen(S['Clignotant'], 'wamber', .003, 0, 0); [seen((P[k], N[k]), m, e, 0, 0) for (P, N), e in ((S['Feux_LED_red'], .002), (S['Feux_rouge'], .005)) for up in [P[..., 1].mean(1) > .6] for k, m in ((up, 'wlamp'), (~up, 'wtrim'))]; seen(S['Feux_rouge_LED'], 'wtail', .0006, 0, 0)
    for q, lo, hi, n in each('Phare'): seen(q, 'whead', .001, 0, 0) if lo[1] > .6 else None
    seen(S['Phare_LED'], 'whead', .0008, 0, 0); seen(S['Phare_chrome'], 'wbed', .0025, 0, 0); a, b = split(*S['Phare_plastique_gris'], (0, 0, 1), 2.02); seen(a, 'wamber', .0008, 0, 0); seen(b, 'wbed', .0012, 0, 0); seen(S['Phare_vitre'], 'wclear', .003, 0, 0)
    for q, lo, hi, n in each('Phare_plastique'): seen(q, 'wblack', .002, 0, 0) if lo[2] > 1.6 else None
    for q, lo, hi, n in each('Vitre'): seen(q, 'wdark' if hi[2] < -.2 else 'wglass', .0015, leaf(lo, hi), 0)
    P, N = S['Vitre_toit']; seen((P[:, ::-1] - N[:, ::-1] * .004, -N[:, ::-1]), 'wshade', .003, 0, 1); seen(S['Vitre_noir'], 'wblack', .0025, 0, 0); seen(S['Vitre_toit'], 'wroof', .003, 0, 0); seen(S['Dessous'], 'gap', .004, 0, 0)
    # inside
    def lining(q, mat, err=.0025):
        for part, m in zip(cut(q, fr, bk), (DOOR, 0)):
            for (P, N), mt in zip(split(*part, (0, 1, 0), 1.15 if q[0][..., 1].min() < 1 else 0), (mat, 'wroofing')):
                r = (P.mean(1)[:, 0] < -.5) & bool(m); seen((P[~r], N[~r]), mt, err, 0, 1); seen((P[r], N[r]), mt, err, DOOR, 1) if mt == mat else None      # (of posts and rail nothing goes with the door)
    for q, lo, hi, n in each('Interieur'):
        if hi[0] < -.5 and lo[2] > -1 and hi[2] < -.3: seen(q, 'wpanel', .002, DOOR, 1)
        elif n > 3000 or lo[1] > 1.0: lining(q, 'wpanel')
        else: seen(q, 'wpanel', .0025, 0, 1)
    for q, lo, hi, n in each('Interieur_noir'):
        if at(lo, hi, .15, .6, .85, 1.3, .5, .65): seen(q, 'wseat', .003, STEER, 1)
        elif hi[0] < -.5 and hi[2] < -.2: seen(q, 'wseat', .002, DOOR, 1)
        else: seen(q, 'wseat', .002, 0, 1)
    seen(S['Interieur_sol'], 'wfloor', .003, 0, 1); seen(S['Siege'], 'wseat', .005, 0, 1)
    for q, lo, hi, n in each('Metal_alu'): seen(q, 'wstrip', .002, 0, 1) if lo[2] > 0 and hi[0] - lo[0] > .3 else None
    return g, low
def build():
    S = load(); heap, inner = sort(S); keys = list(heap); parts = []; add = lambda q, move=0, ins=0: parts.append((q if len(q) == 4 else (*q, None), move, ins)); base = []
    for k, (P, N) in zip(keys, thin([(*[np.concatenate([q[j] for q in heap[k]]) for j in (0, 1)], dict(err=k[1], wn=.05 if k[0] == 'paint' or 'glass' in k[0] else .01 if k[0] in ('wlamp', 'wbed', 'gap') else .02)) for k in keys])): base.append((k, P, N)); add((P, N, np.full(len(P), K(k[0]))), k[2], k[3])
    print('  thinned:', ', '.join(f'{k[0]}{"/" + k[2] if k[2] else ""}{"/in" if k[3] else ""} {k[1]}: {sum(len(q[0]) for q in heap[k])}>{len(P)}' for k, P, N in base)); of = lambda f: Look(*[np.concatenate([b[j] for b in base if f(*b[0])]) for j in (1, 2)])
    skin, room, body = of(lambda m, e, v, i: not i and m != 'gap'), of(lambda m, e, v, i: i and v != STEER), of(lambda m, e, v, i: not i and v != DOOR)
    # --- the hole of the right rear door: jamb and flange on the body, edge and frame on the leaf. All rings have the same corners
    steps = [max(1, round(math.dist(a, b) / .06)) for a, b in zip(OUT, [*OUT[1:], OUT[0]])]; dense = lambda r: np.array([np.array(a) + (np.array(b) - a) * k / n for a, b, n in zip(r, [*r[1:], r[0]], steps) for k in range(n)]); po, pi = dense(np.array(OUT)), dense(inner); pd, pe = inset(po, .004), inset(pi, .004)
    def x_of(look, ring, way): r = [look.ray((-9, y, z), (1, 0, 0), 8.9) if way else look.ray((-.35, y, z), (-1, 0, 0)) for z, y in ring]; return np.array([np.nan if q is None else -q[0][0] for q in r])
    fill = lambda x: np.interp(np.arange(len(x)), np.flatnonzero(~np.isnan(x)), x[~np.isnan(x)]); near_ = fill(np.fmin(x_of(skin, inset(po, .010), 1), x_of(skin, inset(po, -.010), 1))) - .004; xi = fill(x_of(skin, pi, 1)); lx = x_of(room, pi, 0); lx = np.where(np.isnan(lx) | (lx < .5), xi - .09, lx); up_ = pi[:, 1] > 1.10; bo = inset(pi, -.028); lo_ = np.minimum(fill(x_of(room, bo, 0)), xi - .02); lo_ = np.where(up_, np.median([np.roll(lo_, k) for k in (-1, 0, 1)], 0), lo_); lo_ = np.where((pi[:, 0] > -.40) & (pi[:, 1] > 1.42), np.minimum(lo_, .574), lo_); lx = np.where(up_, lo_ + .002, lx); F = np.clip(xi - .046, lx + .012, xi - .014); Fo = np.minimum(near_ - .02, F + .012); at3 = lambda ring, x: np.stack([-x, ring[:, 1], ring[:, 0]], 1); mid = lambda p: np.array([0, .86 - p[1], -.70 - p[2]]) if p[1] < 1.12 else np.array([0, 1.28 - p[1], -.80 - p[2]]); away = lambda p: -mid(p)
    if os.environ.get('RINGS'): print(np.round(np.column_stack([pi, bo, near_, xi, lx, lo_, F, Fo]), 3).tolist())
    def band(A, B, mat, toward, only=None): n = len(A); add_ = [quads([[A[k], A[(k + 1) % n]], [B[k], B[(k + 1) % n]]], None, mat, toward) for k in range(n) if only is None or only[k]]; add_ = [q for q in add_ if len(q[0])]; return tuple(np.concatenate([q[j] for q in add_]) for j in range(3))
    out_, in_ = np.array([-1., 0, 0]), np.array([1., 0, 0]); high = (pi[:, 1] + np.roll(pi[:, 1], -1)) / 2 > 1.115
    add(band(at3(po, near_), at3(po, Fo - .008), 'paint', mid), 0, 1); add(band(at3(po, Fo - .008), at3(pi, F - .008), 'gap', out_), 0, 1); add(band(at3(pi, F - .008), at3(pi, lx), 'wpanel', mid, ~high), 0, 1); add(band(at3(pi, F - .008), at3(pi, lx), 'wroofing', mid, high), 0, 1); add(band(at3(pi, lx), at3(bo, lo_ + .004), 'wroofing', in_, high), 0, 1)
    glass = fill(x_of(skin, pe, 1)) - .003; add(band(at3(pd, near_), at3(pd, Fo), 'paint', away), DOOR, 1); add(band(at3(pd, Fo), at3(pe, F), 'wseat', in_), DOOR, 1); add(band(at3(pe, F), at3(pe, glass), 'gap', mid, high), DOOR, 1); add(band(at3(pe, F), at3(pe, lx), 'wpanel', away, ~high), DOOR, 1)
    lower = [p for p in inset(inner, .004) if p[1] < 1.07]; lower = [*[p for p in lower if p[0] > -.5], (-.268, 1.080), (-1.306, 1.149), *[p for p in lower if p[0] <= -.5]]; V, _, T = delaunay_2d_cdt([Vector(p) for p in [*lower, *[(z, y) for z in np.arange(-1.15, -.25, .17) for y in np.arange(.5, 1.05, .14) if y > .85 or z > -.95]]], [], [list(range(len(lower)))], 1, 1e-5)[:3]; V = np.array([[-min(-skin.at('right', *v)[0][0] - .050, 9), v[1], v[0]] for v in V]); q = [np.array([V[t[0]], V[t[j]], V[t[j + 1]]]) for t in T for j in range(1, len(t) - 1)]; q = np.array([p if np.cross(p[1] - p[0], p[2] - p[0])[0] > 0 else p[::-1] for p in q]); add((q, np.repeat(unit(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]))[:, None], 3, 1), np.full(len(q), K('wpanel'))), DOOR, 1)      # behind its card, which ends at the seat
    for sg, mv in ((-1, DOOR), (1, 0)):      # sill of the rear windows, from the card up to where the glass comes out of the door
        card, pane = of(lambda m, e, v, i: i and v == mv and m == 'wpanel'), of(lambda m, e, v, i: m == 'wdark' and v == mv); net = []
        for z in np.linspace(-.275, -1.316, 14):
            yg = np.interp(z, [-1.34, -1.28, -1.2, -1.1, -1.0, -.9, -.8, -.7, -.6, -.5, -.4, -.28], [1.212, 1.206, 1.197, 1.187, 1.182, 1.173, 1.164, 1.157, 1.151, 1.146, 1.132, 1.13]); g = pane.ray((sg * .5, yg, z), (sg, 0, 0)); xg = abs(g[0][0]) if g else .80
            c = next((r[0] for r in (card.ray((sg * .62, y, z), (sg, 0, 0), .16) for y in np.arange(1.165, 1.06, -.002)) if r), None)
            if c is not None: net.append([c - [0, .003, 0], [sg * (xg - .024), max(yg - .004, c[1]), z], [sg * (xg - .002), yg + .003, z]])
        G = np.array(net); add(quads(G[:, :2], None, 'wpanel', np.array([-.3 * sg, 1., 0]))[:3], mv, 1); add(quads(G[:, 1:], None, 'wseat', np.array([-.3 * sg, 1., 0]))[:3], mv, 1)
    plug = lambda ring, x, d: tuple(np.array(v) for v in zip(*[(p if np.cross(p[1] - p[0], p[2] - p[0]) @ d > 0 else p[::-1], np.tile(d, (3, 1)), K('gap')) for p in (np.array([(-x, ring[k][1], ring[k][0]) for k in t]) for t in tessellate_polygon([[Vector((z, y, 0)) for z, y in ring]]))]))
    add(plug(inner, .60, out_), 0, 3); add(plug(inset(inner, .01), .74, in_), DOOR, 3)      # black, for the middle model alone
    # --- wheels
    for sg, z in ((1, AX), (-1, AX), (1, REAR), (-1, REAR)): add(road_wheel(np.array([sg * WX, RW, z]), sg), 'wheel')
    # --- grilles
    P = S['Grille_calandre'][0]; add(honeycomb(P, .42, .55, .81, .004)); P = np.concatenate([S['Plastique_noir'][0][q] for q in [islands(S['Plastique_noir'][0])] for q in [q == i for i in np.unique(q) if (q == i).sum() > 7000]]); add(honeycomb(P, .50, .33, .48, .004, (0, 0, 1, .55)))
    # --- lettering and what is drawn on the skin
    sides = (('right', -1, DOOR), ('left', 1, 0))
    for view, sg, mv in sides:
        for z, y, m in ((-1.005, .95, mv), (.056, .89, 0)): add(ribbon(skin, view, rounded(z - .11, y - .0215, z + .11, y + .0215, .012, 2), .0042, 'wseam', closed=True), m)
        a, b = (-1.05, -.64) if sg < 0 else (-.64, -1.05); [add(q, mv) for q in word(skin, view, a, b, .67, 'wletter', .0012)]; [add(q, mv, 3) for q in word(skin, view, a, b, .67, 'wletter', .010)]
        add(ribbon(skin, view, [(-1.049 - .026 * t, 1.152 + .264 * t) for t in np.linspace(0, 1, 6)], .020, 'wblack', .0018), mv)      # bar in the rear window
        a, b = (.765, .892) if sg < 0 else (.892, .765); add(patch(skin, view, (a, 1.121, b, 1.066), 'w_sticker', 'wpic', 2, 1, .002))
    add(ribbon(skin, 'left', rounded(1.055, .835, 1.315, .990, .05, 4), .0042, 'wseam', closed=True))      # flap over the socket
    m = (.012, .06, .988, .94); add(patch(skin, 'rear', (.605, .935, .335, .8675), 'w_ride', 'wword', 5, 2, part=m)); add(patch(skin, 'rear', (-.355, .925, -.575, .8906), 'w_jaguar', 'wword', 4, 1, part=(.02, .08, .98, .92))); add(patch(skin, 'front', (-.095, .872, .095, .846), 'w_jaguar', 'wword', 4, 2, part=(.02, .08, .98, .92))); add(patch(skin, 'rear', (.085, 1.262, -.085, 1.238), 'w_light', 'wpic', 2, 1, .002))
    # --- behind, below: the silver plate under the bumper, red reflectors
    x, y, z = np.array([(-.68, .335, -2.120), (-.57, .366, -2.222), (-.44, .394, -2.300), (0, .400, -2.328), (.44, .394, -2.300), (.57, .366, -2.222), (.68, .335, -2.120)]).T; w = np.array([.1, .6, 1, 1, 1, .6, .1]); e = lambda dy, dz: np.stack([x, y + dy * w, z + dz], 1); add(quads([e(.010, .03), e(0, 0), e(-.030, .004)], None, 'wsilver', np.array([0, -.1, -1.]))[:3]); add(quads([e(-.030, .004), e(-.100, .07), e(-.120, .20)], None, 'wstrip', np.array([0, -.6, -1.]))[:3])
    for sg in (1, -1): q = [(sg * a, min(r[0][2] for r in (skin.ray((sg * a, y, -9), (0, 0, 1)) for y in (.40, .43, .46, .49)) if r) - .004) for a in (.52, .62, .72)]; add(quads([[(x, y, z) for x, z in q] for y in (.467, .437)], None, 'wlamp', np.array([0, 0, -1.]))[:3])
    sensors(skin, add); cabin(room, add)
    hubs = dict(wheel=[[sg * WX, RW, z, RW] for z in (AX, REAR) for sg in (1, -1)]); hubs[DOOR] = [HINGE[0], 0, HINGE[1], 0, 9]; hubs[STEER] = [*WHEEL, 0, 10]; hubs[SPIN] = [0, 0, DOME[2], 0, 3]; hubs[SHOW] = [0, DOME[1], DOME[2], 0, 11]; hubs[SOMEONE] = [.42, .6, -.9, 0, 5]
    O = own.finish([(q[:3], m, i) for q, m, i in parts], hubs); O['uv'] = np.concatenate([np.full((len(q[0]), 3, 2), np.nan) if q[3] is None else q[3] for q, _, _ in parts]); O['eyes'] = [(x, y, z) for x in (-.42, -.34, -.26) for y in (1.16, 1.26) for z in (-1.0, -.82)] + [(.36, 1.2, -.9), (0, 1.25, -.6)]
    count = {}; [count.__setitem__((m or 'still', i), count.get((m or 'still', i), 0) + len(q[0])) for q, m, i in parts]; print('  triangles', count); return O
DOME = (0, 1.668, -.04)
def sensors(skin, add):
    both = lambda q, *k: (add(q, *k), add(mirror(q), *k)); box = lambda lo, hi, mat, bev=.02, seg=2: cushion(lo, hi, mat, bev, seg); up, xx, zz = np.eye(3)[1], np.eye(3)[0], np.eye(3)[2]
    # --- the plate on the roof: white lid, black glass round the front that runs out into a thin line, white tray below
    half = [(0, .487), (.25, .478), (.43, .447), (.52, .382), (.55, .27), (.540, .04), (.508, -.25), (.465, -.50), (.400, -.66), (.27, -.735), (0, -.75)]; ring = np.array(curve([*half, *[(-x, z) for x, z in half[-2:0:-1]]], 2, True)); low = lambda z: np.interp(z, [-.74, -.1, .48], [1.590, 1.575, 1.500]); top = lambda z: np.interp(z, [-.74, 0, .48], [1.642, 1.655, 1.640]); s = np.clip((ring[:, 1] + .02) / .36, 0, 1); s = s * s * (3 - 2 * s)
    lv = lambda d, y: np.stack([(q := inset(ring, d))[:, 0], y, q[:, 1]], 1); y0, y1 = low(ring[:, 1]), top(ring[:, 1]); a, b = np.where(True, (y1 - .030) * (1 - s) + (y0 + .012) * s, 0), y1 - .018; L = [lv(.10, y0), lv(.014, y0 + .004), lv(.001, a), lv(0, a), lv(0, b), lv(.001, b), lv(.010, y1 - .004), lv(.045, y1 + .001), lv(.17, y1 + .008)]; close = lambda r: np.concatenate([r, r[:1]]); out = lambda p: np.array([p[0], (p[1] - 1.58) * 3, p[2] + .12]); net = []
    for i, m in ((0, 'white'), (1, 'white'), (3, 'wblack'), (5, 'paint'), (6, 'paint'), (7, 'paint')): q = quads([close(L[i]), close(L[i + 1])], None, m, out if i else -up); net.append(q)
    P, N = np.concatenate([q[0] for q in net]), np.concatenate([q[1] for q in net]); M = np.concatenate([q[2] for q in net]); key = np.round(P.reshape(-1, 3) * 5000).astype(int); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); n = N.reshape(-1, 3)      # rounds the edges: corners at one place share a direction where the faces do not turn too far
    acc = np.zeros_like(n)
    for k in np.argsort(inv): pass
    order = np.argsort(inv)
    for grp in np.split(order, np.flatnonzero(np.diff(inv[order])) + 1): acc[grp] = unit((n[grp] @ n[grp].T > .5) @ n[grp])
    add((P, acc.reshape(-1, 3, 3), M)); c = L[8]; mid = np.array([0, 1.666, -.10]); f = [(np.array([c[k], c[(k + 1) % len(c)], mid]), np.tile(up, (3, 1))) for k in range(len(c))]; f = [(p if np.cross(p[1] - p[0], p[2] - p[0])[1] > 0 else p[::-1], n_) for p, n_ in f]; add((np.array([p for p, _ in f]), np.array([n_ for _, n_ in f]), np.full(len(f), K('paint'))))
    c = L[0]; mid = np.array([0, 1.585, -.12]); f = [np.array([c[k], c[(k + 1) % len(c)], mid]) for k in range(len(c))]; f = [p if np.cross(p[1] - p[0], p[2] - p[0])[1] < 0 else p[::-1] for p in f]; add((np.array(f), np.tile(-up, (len(f), 3, 1)), np.full(len(f), K('gap'))))
    plate = Look(P, acc.reshape(-1, 3, 3)); h = lambda v, x0, x1, y0, y1, n, nx=3, off=.0015: add(patch(plate, v, (x0, y1, x1, y0), n, 'wpic', nx, 1, off))
    for sg in (1, -1): h('front', *sorted((sg * .275, sg * .475)), 1.522, 1.612, 'w_radar', 4)
    for x in (-.17, 0, .17): h('front', x - .036, x + .036, 1.530, 1.602, 'w_eye', 1)
    for v, sg in (('left', 1), ('right', -1)): h(v, *((.392, .262) if sg > 0 else (.262, .392)), 1.530, 1.606, 'w_radar', 3); h(v, *((.225, .125) if sg > 0 else (.125, .225)), 1.612, 1.626, 'w_light', 2)
    # --- the dome in two storeys: white foot, blue ring, cameras behind black glass, drum on top
    x, y, z = DOME; n = 32; add(lathe([(.322, -.012, 'paint'), (.304, .010, 'paint'), (.297, .016, 'wring'), (.292, .044, 'wring'), (.286, .046, 'wblack'), (.258, .160, 'wblack'), (.256, .162, 'paint'), (.250, .176, 'paint'), (.236, .181, 'wblack'), (.150, .190, 'wblack')], DOME, 'y', n))
    for k in range(8):      # windows of its cameras, all round
        t = 2 * math.pi * (k + .5) / 8; d = np.array([math.sin(t), 0, math.cos(t)]); r = np.array([math.cos(t), 0, -math.sin(t)]); u = unit(np.array([0, .114, 0]) - d * .028); add(flat(DOME + d * .2755 + up * .102, r * .056, u * .040, 'wpic', 'w_radar')); add(flat(DOME + d * .2775 + up * .098, r * .026, u * .026, 'wpic', 'w_eye'))
    b, r0, r1, hh = np.array(DOME) + up * .190, .1375, .120, .150; e = .62      # the drum: black, a grey window in front, a white back, so that one sees it turn
    add(lathe([(r0, 0, 'wblack'), (r1, hh - .012, 'wblack'), (r1 - .010, hh, 'wblack'), (0, hh + .002, 'wblack')], b, 'y', 20, arc=(-math.pi * 1.5 + e, math.pi * .5 - e)), SPIN); add(lathe([(r0 + .001, .002, 'white'), (r1 + .001, hh - .010, 'white'), (r1 - .008, hh + .001, 'white'), (.06, hh + .003, 'white')], b, 'y', 4, arc=(-math.pi * .5 - .42, -math.pi * .5 + .42)), SPIN); c, s_ = math.cos(e), math.sin(e)
    w = lambda r: (r * s_, r * c); p = [[(w(r)[0] * k, h_, w(r)[1]) for k in (1, -1)] for r, h_ in ((r0, 0), (r1, hh - .012), (r1 - .010, hh), (0, hh + .002))]; add(quads(np.array(p) + b, None, 'wblack', lambda q: np.array([0, .3, 1.]))[:3], SPIN); add(flat(b + [0, .069, (r0 + r1) / 2 * c + .003], (.062, 0, 0), (0, .050, -.0058), 'wpic', 'w_radar'), SPIN)
    G = np.array([[(r * math.sin(t), h_, r * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 29)] for h_, r in ((.140, .1435), (.014, .1475))]); D = unit(G * [1, 0, 1]); u = np.concatenate([cell('w_sf', 7, 1)[:, :7 + (k == 3)] for k in range(4)], 1)      # what the dome shows its rider: four times the letters round the drum
    for k in range(4): add(quads(G[:, k * 7:k * 7 + 8] + b, D[:, k * 7:k * 7 + 8], 'wscreen', uv=cell('w_sf', 7, 1)), SHOW)
    add(lathe([(.1475, .014, 'wring'), (.150, .006, 'wring'), (.142, .0, 'wring')], b, 'y', 20), SHOW); add(lathe([(.1435, .140, 'wring'), (.128, .156, 'wring'), (0, .160, 'wring')], b, 'y', 20), SHOW)
    # --- feet, bars and the loop behind
    for z in (.17, -.71):
        yy = min(skin.at('top', .575, z)[0][1], skin.at('top', .64, z)[0][1]); q = box((.545, yy - .012, z - .048), (.655, 1.585 if z < 0 else 1.570, z + .048), 'wtrim', .02); v = q[0].reshape(-1, 3); k = v[:, 1] < yy + .012; v[k, 1] = [skin.at('top', x, c)[0][1] - .003 for x, _, c in v[k]]; both((v.reshape(-1, 3, 3), *q[1:])); both(box((.38, 1.548, z - .035), (.60, 1.585, z + .035), 'wtrim', .01, 1))
    p = [(x, max(1.545, skin.at('top', x, z)[0][1] + .035), z) for x, z in curve([(.60, -.74), (.592, -.90), (.50, -1.035), (.28, -1.11), (0, -1.13)], 3)]; both(tube(p, .021, 'wtrim', 6))
    # --- pods on the front wings: black glass box with radar and camera, a short white lidar behind it
    X = 1.004; q = own.join(box((.76, .848, 1.46), (.988, 1.074, 1.893), 'paint', .040), box((.82, .872, 1.525), (X, 1.056, 1.912), 'wblack', .038), box((.80, .850, 1.365), (.992, 1.034, 1.535), 'paint', .026), box((.80, 1.0, 1.392), (.905, 1.138, 1.494), 'paint', .014, 1)); t = lathe([(.044, 0, 'white'), (.052, .064, 'white'), (.0535, .066, 'wring'), (.0545, .076, 'wring'), (.064, .078, 'paint'), (.064, .104, 'paint'), (.052, .118, 'paint'), (0, .121, 'paint')], (.930, 1.026, 1.443), 'y', 14)
    both(q); both(t)
    for sg, v in ((1, 'left'), (-1, 'right')):
        side = lambda z, y, hw, hh_, n_, x_=X + .0012: add(flat((sg * x_, y, z), (0, 0, -sg * hw), (0, hh_, 0), 'wpic', n_)); side(1.640, .955, .083, .062, 'w_radar'); side(1.812, .915, .030, .030, 'w_eye'); side(1.812, 1.022, .040, .0056, 'w_light'); side(1.440, .925, .034, .026, 'w_eye', .9912); add(flat((sg * .912, .950, 1.9092), (sg * sg * .032, 0, 0), (0, .032, 0), 'wpic', 'w_eye'))
    # --- pods on the rear corners
    ang = math.radians(136); q = own.join(box((-.150, -.100, -.17), (.150, .100, .055), 'paint', .035), box((-.153, -.088, -.10), (.153, .088, .070), 'wblack', .030)); m = own.NAMES.index('wpic')
    c = np.array([.868, .872, -2.005]); both(turned((*q, None), ang, c)); eye = turned(flat((.060, 0, .0712), (.066, 0, 0), (0, .060, 0), 'wpic', 'w_radar'), ang, c); lens = turned(flat((-.085, -.012, .0712), (.030, 0, 0), (0, .030, 0), 'wpic', 'w_eye'), ang, c); both(eye); both(lens)
    # --- on the tailgate and in the grille
    zz_ = skin.at('rear', 0, .92)[0][2]; add(box((-.075, .985, zz_ - .105), (.075, 1.062, zz_ + .10), 'paint', .022)); add(box((-.062, .990, zz_ - .112), (.062, 1.046, zz_ - .02), 'wblack', .016)); add(flat((0, 1.018, zz_ - .1132), (-.022, 0, 0), (0, .022, 0), 'wpic', 'w_eye')); add(lathe([(0, .806, 'white'), (.040, .806, 'white'), (.047, .905, 'white'), (.049, .907, 'wring'), (.050, .918, 'wring'), (.058, .920, 'paint'), (.058, .985, 'paint')], (0, 0, zz_ - .050), 'y', 14)); add(box((-.036, .815, zz_ - .04), (.036, .985, zz_ + .06), 'paint', .01, 1))
    zf = skin.at('front', 0, .84)[0][2]; g = 2.285; add(box((-.052, .655, g - .05), (.052, .795, g + .085), 'wblack', .022)); add(box((-.030, .565, g - .06), (.030, .67, g + .045), 'wblack', .014)); add(lathe([(.0535, 0, 'wring'), (.0535, .008, 'wring')], (0, .742, g + .035), 'y', 12, arc=(.15, math.pi - .15))); add(flat((0, .700, g + .0862), (.026, 0, 0), (0, .026, 0), 'wpic', 'w_eye'))
def cabin(room, add):
    """What the source lacks inside: screens, a mirror, the dark of the glass roof seen from below, somebody on the back left now and then."""
    # the big screen in the middle of the dashboard, looking back; the one for the riders on the console; the cluster behind the wheel
    back = lambda c, w, h, lean, n, mat='wscreen': flat(c, (-w, 0, 0), (0, h * math.cos(lean), h * math.sin(lean)), mat, n); plate = lambda c, w, h, lean, t=.012, mat='wblack': cushion((c[0] - w, c[1] - h, c[2] + .001), (c[0] + w, c[1] + h, c[2] + t), mat, .004, 1, lean)
    c = (-.015, .955, .618); add(cushion((c[0] - .150, c[1] - .084, c[2] + .002), (c[0] + .150, c[1] + .084, c[2] + .05), 'wblack', .010, 1, .12), 0, 1); add(back((c[0], c[1], c[2] - .003), .138, .074, .12, 'w_map'), 0, 1)
    c = (0, .80, -.165); add(cushion((c[0] - .100, c[1] - .066, c[2] + .002), (c[0] + .100, c[1] + .066, c[2] + .020), 'wblack', .008, 1, .30), 0, 1); add(back((c[0], c[1], c[2] - .001), .092, .058, .30, 'w_rear'), 0, 1); add(cushion((-.05, .50, -.150), (.05, .78, -.06), 'wtrim', .012, 1), 0, 1)
    add(back((.375, 1.112, .676), .118, .040, .20, 'w_dash'), 0, 1)
    add(cushion((-.115, 1.345, .455), (.115, 1.405, .478), 'wblack', .010), 0, 1); add(flat((0, 1.375, .4535), (-.104, 0, 0), (0, .023, 0), 'chrome'), 0, 1); add(cushion((-.018, 1.39, .46), (.018, 1.47, .52), 'wtrim', .006, 1), 0, 1)
    q = own.sitter(0, 0, 0); f = .86; add((q[0] * [f, f, f] + [.42, .60, -.80], q[1], q[2]), SOMEONE, 1)
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); O = build(); P, N, M = O['soup']; a = sys.argv[sys.argv.index('--') + 1:]; out = {}
    for m in np.unique(M):
        for t, q in (('', (O['wheel'] <= 4) & (O['inside'] != 3)), ('.' + 'move', (O['wheel'] > 4) & (O['inside'] != 3)), ('.mid', O['inside'] == 3)):
            q = q & (M == m)
            if q.any(): out[f'{NAMES[m]}{t}|P'], out[f'{NAMES[m]}{t}|N'] = P[q].astype(np.float32), N[q].astype(np.float32)
    np.savez(a[0], **out)
