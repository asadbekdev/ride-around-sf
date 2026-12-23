"""/Applications/Blender.app/Contents/MacOS/Blender -b --python tools/cars/make.py -- [ids]   source models -> raw/cars/<id>.bin + .json: turned to face +z (y up), real size, sorted into parts, unseen triangles thrown away, soft shadow per corner."""
import bpy, os, sys, re, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from spec import *
R = os.path.join(H, '..', '..'); OUT = os.path.join(R, 'raw', 'cars'); info = json.load(open(f'{OUT}/cells.json')); PART = {k: i for i, k in enumerate('plain paint glass head tail blink back plate lens led sign room window glow'.split())}
FAR = os.environ.get('FAR')      # FAR=1: only the skins for far off, in seconds
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; cells = {}
def cell(n):
    if n not in cells: cells[n] = dict(np.load(f'{OUT}/cell_{n}.npz'))
    return cells[n]
def look(a, uv): s = a.shape[0]; q = (np.mod(uv, 1) * s).astype(int) % s; return a[q[..., 1], q[..., 0]]
def grab(o):
    m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles); lt = np.empty(n * 3, np.int32); m.loop_triangles.foreach_get('loops', lt); vi = np.empty(n * 3, np.int32); m.loop_triangles.foreach_get('vertices', vi); mi = np.empty(n, np.int32); m.loop_triangles.foreach_get('material_index', mi)
    co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', co); no = np.empty(len(m.loops) * 3, np.float32); m.corner_normals.foreach_get('vector', no); uv = np.zeros(len(m.loops) * 2, np.float32)
    if m.uv_layers.active: m.uv_layers.active.uv.foreach_get('vector', uv)
    M = np.array(o.matrix_world); N = np.linalg.inv(M[:3, :3]).T; P = co.reshape(-1, 3)[vi] @ M[:3, :3].T + M[:3, 3]; no = no.reshape(-1, 3)[lt] @ N.T; ln = np.linalg.norm(no, axis=1, keepdims=True); fn = np.repeat(np.cross(P[1::3] - P[::3], P[2::3] - P[::3]), 3, 0); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); no = np.where(np.isfinite(ln) & (ln > 1e-6), no / np.maximum(ln, 1e-9), fn); uv = uv.reshape(-1, 2)[lt].copy(); uv[:, 1] = 1 - uv[:, 1]
    P, no, uv = P.reshape(-1, 3, 3), no.reshape(-1, 3, 3), uv.reshape(-1, 3, 2)
    if np.linalg.det(M[:3, :3]) < 0: P, no, uv = P[:, ::-1], no[:, ::-1], uv[:, ::-1]
    return P, no, uv, [m.materials[k].name if m.materials else '' for k in mi]
class Tris:
    """Triangles with everything a corner or a face knows."""
    KEYS = 'P N U part rough metal wheel inside'.split()
    def __init__(s, **k): s.__dict__.update(k)
    def __len__(s): return len(s.P)
    def take(s, q): return Tris(**{k: getattr(s, k)[q].copy() for k in s.KEYS})
    @staticmethod
    def join(l): return Tris(**{k: np.concatenate([getattr(t, k) for t in l]) for k in Tris.KEYS})
def swatch(c): return np.array(info['_sw'][c if isinstance(c, str) else str(tuple(c))], np.float32)
def box(lo, hi, part='plain', sw=(.17, .165, .16), rough=.85, bev=.03):
    """A cushion: a box with its edges cut off."""
    import bmesh; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, 'co', Vector([(lo[k] + hi[k]) / 2 + v.co[k] * (hi[k] - lo[k]) for k in range(3)])) for v in bm.verts]; bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=1, affect='EDGES'); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update()
    P = np.array([[l.vert.co[:] for l in f.loops] for f in bm.faces], np.float32); c = (np.array(lo) + hi) / 2; N = P - c; N = N / (np.array(hi) - lo) ; N = np.sign(N) * np.abs(N) ** 3; N /= np.linalg.norm(N, axis=2, keepdims=True); n = len(P); return Tris(P=P, N=N.astype(np.float32), U=np.tile(swatch(sw), (n, 3, 1)), part=np.full(n, PART[part]), rough=np.full(n, rough), metal=np.zeros(n), wheel=np.zeros(n, int), inside=np.ones(n, int))
def islands(P):
    """Which triangles hang together (corners at the same place)."""
    _, inv = np.unique(np.round(P.reshape(-1, 3) * 2000).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1, 3); par = np.arange(inv.max() + 1)
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in inv: ra, rb, rc = f(a), f(b), f(c); par[rb] = ra; par[f(rc)] = ra
    return np.array([f(a) for a in inv[:, 0]])
rng = np.random.default_rng(4); G = (1 + 5 ** .5) / 2
def views(n=72): k = np.arange(n) + .5; y = .02 + .85 * (k / n) ** 1.7; a = 2 * math.pi * k / G; r = np.sqrt(1 - y * y); return np.stack([r * np.cos(a), y, r * np.sin(a)], 1)
small = np.frombuffer(open(f'{OUT}/small.rgba', 'rb').read(), np.uint8).reshape(512, 1024, 4)
def loft(T, hubs, spec, fine):
    """The car from far off: a skin of a few hundred (fine) or about sixty triangles stretched over it, coloured by what lies underneath."""
    keep = T.take((T.part != PART['lens']) & (T.part != PART['plate']) & (T.inside != 3) & (T.P[..., 1].max(1) < spec.get('top', 99))); V = keep.P.reshape(-1, 3); bvh = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist()); W = spec['size'][1]; z0, z1 = V[:, 2].min(), V[:, 2].max(); ht = V[:, 1].max(); out = dict(P=[], N=[], C=[], M=[])
    def cast(o, d): h = bvh.ray_cast(Vector(o), Vector(d), 40); return None if h[0] is None else (np.array(h[0]), h[2])
    def skin(i):
        c = small[tuple((np.clip(keep.U[i].mean(0)[::-1], 0, .999) * [512, 1024]).astype(int))].astype(float); p = int(keep.part[i])
        if c[3] > 190: c[:] = [215, 215, 215, 255]; p = PART['paint']
        elif p in (PART['glass'], PART['window']): c[:] = [12, 14, 15, 0]
        else: c[3] = 0
        return c, p, float(keep.rough[i]), float(keep.metal[i])
    down = lambda x, z: (cast((x, 9, z), (0, -1, 0)) or ((x, .3, z), -1))[0][1]; side = lambda y, z, end: max([h[0][0] for h in (cast((9, y, z + e), (-1, 0, 0)) for e in ((0,) if end else (-.05, 0, .05))) if h] or [None])
    g = keep.P[np.isin(keep.part, (PART['glass'], PART['window'])) & (np.abs(keep.N[:, 0, 0]) > .6)]; belt = float(np.percentile(g[..., 1], 4)) if len(g) else ht * .6; zs = np.linspace(z0 + .06, z1 - .06, 90); top = np.array([down(0, z) for z in zs]); top = np.maximum(top, .4)
    pick = {0, 89}      # the points where the outline bends most
    while len(pick) < (11 if fine else 6):
        q = sorted(pick); e = np.abs(top - np.interp(zs, zs[q], top[q])); e[q] = 0; k = int(e.argmax()); 
        if e[k] < .015: k = max(((b - a, (a + b) // 2) for a, b in zip(q, q[1:])))[1]
        pick.add(k)
    if fine:
        q = sorted(pick)
        for a, b in zip(q, q[1:]):
            if zs[b] - zs[a] > 1.1: pick.add((a + b) // 2)
    q = sorted(pick); rows = []; sill = max(.24, min(h[1] for h in hubs) * .8); box = spec.get('box'); cage = spec.get('cage')
    for k in (() if box or cage else q):
        z, ty = zs[k], top[k]; xs = np.linspace(W * .5, W * .12, 24); hs = np.array([down(x, z) for x in xs]); i = int(np.argmax(hs >= ty - (.13 if fine else .2))); ex, ey = xs[i] * .985, max(hs[i], .45); by = min(belt, ey - .02); end_ = k in (q[0], q[-1]); bx = side(by - .03, z, end_) or ex; lx = side(max(sill + .12, by * .6), z, end_) or bx; least = W * .46 if z0 + .7 < z < z1 - .7 else 0; bx, lx = max(bx, least), max(lx, least); rows.append([(lx * .97, sill, z), (max(bx, ex), by, z), (ex, ey, z), (0, max(ty, ey) if ty > ey - .3 else ty, z)])
    def face(p, d, by=None, fix=None):
        p = np.array(p, float); c = p.mean(0); n = np.cross(p[1] - p[0], p[2] - p[0]) + (np.cross(p[2] - p[0], p[3] - p[0]) if len(p) == 4 else 0); n /= np.linalg.norm(n) or 1; 
        if fix: col, part, r, m = fix
        else:      # five looks at what lies underneath, the most common kind wins
            got = [skin(h[1]) for h in (cast(np.array(o) - np.array(d) * 4, d) for o in ([by if by is not None else c, by if by is not None else c] + [q * .55 + c * .45 for q in p])) if h]; mid = got[0] if got else None; kind = (mid[1] if mid[1] in (3, 4, 5, 6) else max(set(g_[1] for g_ in got), key=[g_[1] for g_ in got].count)) if got else 0; got = [g_ for g_ in got if g_[1] == kind] or [(np.array([60, 60, 60, 0.]), 0, .7, 0)]; col, part, r, m = mid[0] if mid and mid[1] == kind else np.median([g_[0] for g_ in got], 0), got[0][1], float(np.mean([g_[2] for g_ in got])), float(np.mean([g_[3] for g_ in got]))
        
        for t in ((0, 1, 2), (0, 2, 3))[:len(p) - 2]:
            for j in t: out['P'].append(p[j]); out['N'].append(n); out['C'].append(col); out['M'].append([part, r * 255, m * 255, (150 + 105 * min(1, p[j][1] / .9)) if part not in (2, 12) else 255])
    dark = (np.array([24, 24, 25, 0.]), 0, .9, 0.)
    if box:      # a bus: cross-sections given by hand (height, half width), its ends found by looking at them
        lv, H = box[0 if fine else 1], box[2]; sill = lv[0][0]; white = (np.array([215, 215, 215, 255.]), PART['paint'], .3, 0.); lamp = {'tail': (107, 5, 8), 'head': (242, 247, 255), 'blink': (204, 92, 20)}; roof = lv[-1][0] + .035
        def tip(sg):
            r = []
            for y, _ in lv: h = [cast((u, min(y, lv[-1][0] - .05), sg * 20), (0, 0, -sg)) for u in (.12, .3, .5)]; h = [abs(v[0][2]) for v in h if v]; r.append(min(H if not r else r[-1] + .08, max(max(h) if h else 0, H - 1.1)))
            return r
        E = {1: tip(1), -1: tip(-1)}; rows = [[(x * k, y, sg * (E[sg][i] - d)) for i, (y, x) in enumerate(lv)] for sg, k, d in (((-1, .8, 0), (-1, .955, .2), (-1, 1, .6), (1, 1, .75), (1, .95, .32), (1, .8, 0)) if fine else ((-1, .92, 0), (1, .9, 0)))]
        for a, b in zip(rows, rows[1:]):
            for sg in (1, -1):
                o = sg; A, B_ = [np.array(p) * [sg, 1, 1] for p in a], [np.array(p) * [sg, 1, 1] for p in b]
                for j in range(len(lv) - 1): face([A[j], A[j + 1], B_[j + 1], B_[j]][::o], (-sg, 0, 0), fix=white if j >= len(lv) - 2 else None)
                face([A[-1], [0, roof, a[-1][2]], [0, roof, b[-1][2]], B_[-1]][::o], (0, -1, 0), fix=white)
        for row, sg in ((rows[0], -1), (rows[-1], 1)):
            for j in range(len(lv) - 1): (x, y, z), (x1, y1, z1_) = row[j], row[j + 1]; face([(-x, y, z), (x, y, z), (x1, y1, z1_), (-x1, y1, z1_)][::sg], (0, 0, -sg))
            x, y, z = row[-1]; face([(-x, y, z), (x, y, z), (0, roof, z)][::sg], (0, 0, -sg), fix=white)
            for name in (('tail', 'blink') if sg < 0 else ('head', 'blink')) if fine else ():
                L = keep.P[(keep.part == PART[name]) & (keep.N[:, 0, 2] * sg > .5) & (keep.P[..., 1].mean(1) < 2.2)]
                if len(L):
                    y0, y1 = L[..., 1].min(), L[..., 1].max(); X = np.abs(L[..., 0]); w = min(max(X.max() - X.min(), .12), .34); x1 = min(X.max(), rows[0][1][0] + .03); zz = lambda y: float(np.interp(y, [p[1] for p in row], [p[2] for p in row])) + sg * .02
                    for m in (1, -1): p = [(m * (x1 - w), y0, zz(y0)), (m * x1, y0, zz(y0)), (m * x1, y1, zz(y1)), (m * (x1 - w), y1, zz(y1))]; face(p[::sg * m], (0, 0, -sg), fix=(np.array([*lamp[name], 0.]), PART[name], .2, 0.))
    white, black = (np.array([215, 215, 215, 255.]), PART['paint'], .3, 0.), (np.array([12, 14, 15, 0.]), PART['glass'], .06, 0.); tone = dict(tail=(107, 5, 8), head=(242, 247, 255), blink=(204, 92, 20), plain=(20, 20, 21))
    if cage: vols = cage[0 if fine else 1]; vols = vols if isinstance(vols, list) else [vols]; sill = vols[0][0][0][0][1]
    for rows_, panes, lamps in vols if cage else ():      # sections by hand, back to front: points (half width, height, z) from the sill to the middle of the roof; which fields between them are glass (-1: the back, last: the front); lamps
        def put(p, sg, d, glass):
            p = [np.array(v, float) for v in p]; p = [v for k, v in enumerate(p) if np.abs(v - p[k - 1]).max() > 1e-6]
            if len(p) > 2 and np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) > 1e-6: face(p[::sg], d, fix=black if glass else white)
        for i, (a, b) in enumerate(zip(rows_, rows_[1:])):
            for sg in (1, -1):
                for j in range(len(a) - 1): put([(v[0] * sg, v[1], v[2]) for v in (a[j], a[j + 1], b[j + 1], b[j])], sg, (-sg, 0, 0), (i, j) in panes)
        for row, sg, i in ((rows_[0], -1, -1), (rows_[-1], 1, len(rows_) - 1)):
            for j in range(len(row) - 1): (x, y, z), (x1, y1, z1_) = row[j], row[j + 1]; put([(-x, y, z), (x, y, z), (x1, y1, z1_), (-x1, y1, z1_)], sg, (0, 0, -sg), (i, j) in panes)
        for name, p in lamps:
            for m in (1, -1): q = [np.array(v) * [m, 1, 1] for v in p]; q = q if np.cross(q[1] - q[0], q[2] - q[0])[2] * q[0][2] > 0 else q[::-1]; face(q, (0, 0, 1), fix=(np.array([*tone[name], 0.]), PART[name], .2, 0.))
    for a, b in () if box or cage else zip(rows, rows[1:]):
        for sg in (1, -1):
            A, B_ = [np.array(p) * [sg, 1, 1] for p in a], [np.array(p) * [sg, 1, 1] for p in b]; o = 1 if sg > 0 else -1; low = (A[0] + B_[0] + A[1] + B_[1]) / 4; low[1] = belt - .1 if low[1] < belt else low[1]
            face([A[0], A[1], B_[1], B_[0]][::o], (-sg, 0, 0), low)
            (A[2][1] - A[1][1] > .06 or B_[2][1] - B_[1][1] > .06) and face([A[1], A[2], B_[2], B_[1]][::o], (-sg, 0, 0)); face([A[2], A[3], B_[3], B_[2]][::o], (0, -1, 0))
    for end, sg in () if box or cage else ((rows[0], -1), (rows[-1], 1)):
        z = (z0 if sg < 0 else z1); e = [np.array(p) for p in end]; L = keep.P[(keep.part == (PART['tail'] if sg < 0 else PART['head'])) & (keep.P[..., 2].mean(1) * sg > 0)]; ly = np.percentile(L[..., 1], (10, 90)) if len(L) else (.6, .75); lx = float(np.percentile(np.abs(L[..., 0]), 15)) if len(L) else W * .3; lx = min(max(lx, W * .12), W * .4); ty = e[3][1]
        if spec['id'] in ('minivan', 'van', 'suv', 'bus', 'truck', 'cuv', 'hatch', 'fit') and sg < 0: ly = (max(ly[0], .7), min(ly[1], belt))
        ys = [sill, ty]; [ys.append(float(v)) for v in ((e[1][1], e[2][1], *ly) if fine else (e[1][1],)) if min(abs(v - u) for u in ys) > .05 and sill < v < ty]; ys.sort(); xs = [-W * .46, -lx, lx, W * .46] if fine else [-W * .46, W * .46]
        def rim(y): return float(np.interp(y, [e[0][1], e[1][1], e[2][1], ty], [e[0][0], e[1][0], e[2][0], e[2][0] * .6 if ty > e[2][1] + .02 else e[2][0]]))
        def at(x, y):
            if abs(x) > W * .45: return (math.copysign(rim(y), x), y, e[0][2] + sg * .02)
            x = max(min(x, rim(y) * .9), -rim(y) * .9); h = cast((x * .97, min(y, ty - .02), sg * 20), (0, 0, -sg)); zz = h[0][2] if h and abs(h[0][2] - z) < .5 else e[0][2]; return (x, y, zz)
        for i in range(len(ys) - 1):
            if ys[i + 1] - ys[i] < .02: continue
            for j in range(len(xs) - 1): p = [at(xs[j], ys[i]), at(xs[j + 1], ys[i]), at(xs[j + 1], ys[i + 1]), at(xs[j], ys[i + 1])]; face(p if sg > 0 else p[::-1], (0, 0, -sg))
    a, b = z0 + .25, z1 - .25; w = W * .42; yb = .16
    if cage: a, b, w = a + .25, b - .25, W * .36      # (does not look out at the corners)
    if 'under' in spec: w, yb, sill, a, b = spec['under']; sill -= .1
    if fine or 'under' in spec:
        for p in ([(w, yb, a), (w, sill + .1, a), (w, sill + .1, b), (w, yb, b)], [(-w, yb, a), (-w, sill + .1, a), (-w, sill + .1, b), (-w, yb, b)][::-1], [(-w, yb, b), (w, yb, b), (w, sill + .1, b), (-w, sill + .1, b)], [(-w, yb, a), (w, yb, a), (w, sill + .1, a), (-w, sill + .1, a)][::-1]): face(p, (0, 0, 1), fix=dark)
    for h in hubs:
        sg = 1 if h[0] > 0 else -1; n = 8 if fine else 5; X = sg * ((max(v[1] for v in box[0]) if box else max(W * .5 * .985, abs(h[0]))) + .006)
        for R_, cc, dx in ((h[3], (np.array([34, 34, 35, 0.]), 0, .9, 0.), 0), (h[3] * .62, (np.array([*spec.get('rim', (128, 129, 130)), 0.]), 0, .4, .5), .006))[:2 if fine else 1]:
            pts = [(X + sg * dx, h[1] + math.cos((k + .5) / n * 2 * math.pi) * R_, h[2] + math.sin((k + .5) / n * 2 * math.pi) * R_) for k in range(n)]
            for k in range(1, n - 1): t = [pts[0], pts[k], pts[k + 1]]; face(t if sg > 0 else t[::-1], (0, 0, 1), fix=cc)
        if fine and 'arch' in spec:      # black lip of the wheel arch
            pts = [(X - sg * .004, h[1] + math.sin(k / 5 * math.pi) * h[3] * 1.16, h[2] + math.cos(k / 5 * math.pi) * h[3] * 1.16) for k in range(6)]
            for k in range(1, 5): t = [pts[0], pts[k], pts[k + 1]]; face(t if np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0]))[0] * sg > 0 else t[::-1], (0, 0, 1), fix=(np.array([*spec['arch'], 0.]), 0, .7, 0.))
    for lo, hi, c in spec.get('extra', []):      # what stands on the roof
        for ax in range(3):
            for sd in (0, 1):
                if ax == 1 and not sd: continue
                u, v = [(1, 2), (2, 0), (0, 1)][ax]; q = [[0, 0, 0] for _ in range(4)]
                for w, (a, b) in zip(q, ((0, 0), (1, 0), (1, 1), (0, 1))): w[ax] = (lo, hi)[sd][ax]; w[u] = (lo, hi)[a][u]; w[v] = (lo, hi)[b][v]
                face(q if sd else q[::-1], (0, 0, 1), fix=(np.array([*c, 0.]), 0, .45, 0.))
    for rings, coats, lid in spec['stand'][0 if fine else 1] if 'stand' in spec else ():      # the same with any outline: rings of corners from below upwards
        coat = lambda c: (np.array([*c[0], 0.]), c[1], c[2], 0.); n = len(rings[0]); mid = np.mean(rings[0], 0)
        turn = lambda q, d: q if np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])) @ d > 0 else q[::-1]
        for lo, hi, c in zip(rings, rings[1:], coats):
            for k in range(n): q = [lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]]; m = np.mean(q, 0); face(turn(q, (m - mid) * [1, 0, 1]), (0, 0, 1), fix=coat(c if isinstance(c[1], int) else c[0] if m[2] > .1 else c[1]))      # (two coats: in front, elsewhere)
        for k in range(1, n - 1): face(turn([rings[-1][0], rings[-1][k], rings[-1][k + 1]], np.array([0, 1, 0])), (0, 0, 1), fix=coat(lid))
    P, N, C, M = (np.array(out[k], np.float64) for k in 'PNCM')
    # round off the painted skin: corners at the same place share a direction if the faces do not turn too sharply
    key = np.round(P * 500).astype(int); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); order = np.argsort(inv); N2 = N.copy()
    for grp in np.split(order, np.flatnonzero(np.diff(inv[order])) + 1): D = N[grp] @ N[grp].T > .45; v = D @ N[grp]; N2[grp] = v / np.linalg.norm(v, axis=1, keepdims=True)
    K = np.column_stack([key, np.round(N2 * 40), C, M]).astype(np.int64); _, first, ix = np.unique(K, axis=0, return_index=True, return_inverse=True); return P[first], N2[first], C[first], M[first], ix.ravel().astype(np.uint32)
for spec in CARS:
    if only and spec['id'] not in only: continue
    moving = []; fixed = lambda T: T.wheel <= 4 + 2 * bool(spec.get('axles', 2) > 2)
    eyes = ()
    if spec.get('own'):      # one of ours: already in its place, sorted and turned the right way
        import own; bpy.ops.wm.read_factory_settings(use_empty=True); O = getattr(own, spec['own'])(); P, N, M = O['soup']; mt = [MAT[k] for k in own.NAMES]; k = len(P); T = Tris(P=P.astype(np.float64), N=N, U=np.array([swatch(m[1]) for m in mt])[M][:, None].repeat(3, 1).astype(np.float32), part=np.array([PART[m[0]] for m in mt])[M], rough=np.array([float(m[2]) for m in mt])[M], metal=np.array([float(m[3]) for m in mt])[M], wheel=O['wheel'].copy(), inside=O['inside'].copy()); eyes = O.get('eyes', ()); old = []; g = T.part == PART['sign']; px, py, pw, ph = info['_plate']
        for a in np.flatnonzero(g)[::2]:      # two triangles each; the shader writes a number on them, read from outside
            q = T.P[a:a + 2]; n = T.N[a, 0]; r = q[..., 0] * np.sign(n[2]) if abs(n[2]) > .7 else q[..., 2] * -np.sign(n[0]); y = q[..., 1]; T.U[a:a + 2] = np.stack([px + pw * (r - r.min()) / np.ptp(r), py + ph * (y.max() - y) / np.ptp(y)], 2)
        if 'uv' in O: g = ~np.isnan(O['uv'][:, 0, 0]); T.U[g] = O['uv'][g]      # pieces with a picture on them
        if spec.get('saloon'): g = (T.inside == 1) & (T.part == 0); T.part[g] = PART['room']; T.rough[g] = np.where(spec['saloon'] < 1, 1., T.rough[g])      # shines at night when the lamps are on; roughness 1: only faintly
        hubs = [h for h in O['hubs'] if len(h) < 5]; moving = O['hubs'][len(hubs):]
        area = np.linalg.norm(np.cross(T.P[:, 1] - T.P[:, 0], T.P[:, 2] - T.P[:, 0]), axis=1); T = T.take(area > 1e-8); print(f"  {spec['id']}: {k} triangles of our own, {len(moving)} moving parts")
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); f = [p for p in os.listdir(f'{R}/raw/models') if p.startswith(spec['uid']) and p.endswith('.glb')][0]; bpy.ops.import_scene.gltf(filepath=f'{R}/raw/models/{f}'); bpy.context.view_layer.update(); me = [o for o in bpy.data.objects if o.type == 'MESH']
        if spec.get('pick'):
            body = [o for o in me if o.name.startswith(spec['pick'] + '_')]; big = max(body, key=lambda o: len(o.data.polygons)); M = np.array(big.matrix_world); d = big.dimensions; ax = int(np.argmax(d)); fwd = M[:3, ax] / np.linalg.norm(M[:3, ax]); mid = np.mean([np.array(o.matrix_world @ Vector(q)) for o in body for q in o.bound_box], 0)
            if spec['wheel']:
                side = np.cross([0, 0, 1], fwd); L = d[ax]
                for o in me:
                    if o.name.startswith(spec['wheel']): c = np.mean([np.array(o.matrix_world @ Vector(q)) for q in o.bound_box], 0) - mid; (abs(c @ fwd) < L * .5 and abs(c @ side) < L * .24) and body.append(o)
            me = body
        else: fwd = np.array(dict(zip(('-x', '+x', '-y', '+y'), ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0))))[spec['front']], float)
        B = np.stack([np.cross([0, 0, 1], fwd), [0, 0, 1], fwd]); parts = []; old = []
        for o in me:
            P, N, U, names = grab(o); names = np.array(names); P = P @ B.T; N = N @ B.T
            for mt in sorted(set(names)):
                q = names == mt; key = f'{o.name}|{re.sub(r"[.]0+[0-9]$", "", mt) if not mt.startswith("Material") else mt}'; r = next((r for k, r in spec['rules'] if re.search(k, key)), None)
                if r is None: print('  no rule for', key); continue
                if r['part'] is None: continue
                p, n, u = P[q], N[q], U[q]; k = len(p)
                if r['part'] == 'oldplate': old.append(p); continue
                part = np.full(k, PART.get(r['part'], 0)); rough = np.full(k, r.get('rough', .3), float); metal = np.full(k, r.get('metal', 0), float)
                pt = np.concatenate([u, u.mean(1, keepdims=True), (u[:, :1] + u[:, 1:2]) / 2, (u[:, 1:2] + u[:, 2:]) / 2], 1)
                if 'cell' in r:
                    c = cell(r['cell']); col = look(c['rgb'], pt).astype(float).mean(1); mr = look(c['mr'], pt).astype(float).mean(1) if c['mr'].size else None
                    if mr is not None and 'rough' not in r: rough, metal = np.clip(mr[:, 1] / 255, .08, .95), np.where(mr[:, 2] > 90, np.clip(mr[:, 2] / 255, 0, .95), 0)
                    if r['part'] == 'body':
                        pm = look(c['paint'], pt).mean(1); fin = pm > .4
                        if r['cell'] in ('taxi', 'bus'): fin = (rough < .3) & (metal < .2) & (col.max(1) > 55)
                        part = np.where(fin, PART['paint'], 0); rough = np.where(fin, .3, np.maximum(rough, .16)); metal = np.where(fin, 0, metal)
                        if r['cell'] == 'hatch': cu = pt.mean(1); lamp = ((cu[:, 0] > .02) & (cu[:, 0] < .1) & (cu[:, 1] > .73) & (cu[:, 1] < .86)) | ((cu[:, 0] > .18) & (cu[:, 0] < .33) & (cu[:, 1] > .93)); part = np.where(lamp, 99, part); rough = np.where(lamp, .15, rough); metal = np.where(lamp, .1, metal)
                    if r['part'] == 'lamp': part[:] = 99
                    if (part == 99).any(): red = (col[:, 0] > 1.9 * col[:, 1]) & (col[:, 0] > 1.9 * col[:, 2]); org = (col[:, 0] > 1.7 * col[:, 2]) & (col[:, 0] > 1.12 * col[:, 1]) & ~(col[:, 1] < .38 * col[:, 0]); white = np.full(k, -2); part = np.where(part == 99, np.where(org, PART['blink'], np.where(red, PART['tail'], white)), part)
                    u = u - np.floor(u.min(1, keepdims=True) + 1e-4); over = (u.max(1) > 1.01).any(1)
                    if over.any(): print(f'  {key}: {over.sum()} of {k} triangles repeat the picture'); u = np.where(over[:, None, None], (u - u.min(1, keepdims=True)) / np.maximum(np.ptp(u, 1)[:, None], 1), u)
                    x, y, w, h = info[r['cell']]; u = np.clip(u, .002, .998) * [w, h] + [x, y]
                else: u = np.tile(swatch(r.get('sw', (.9, .9, .9))), (k, 3, 1))
                is_w = bool(spec['wheel'] and re.search(spec['wheel'], key)); parts.append(Tris(P=p.astype(np.float64), N=n, U=u.astype(np.float32), part=part, rough=rough, metal=metal, wheel=np.full(k, 9 if is_w else 0), inside=np.full(k, r.get('inside', 0))))
        T = Tris.join(parts); area = np.linalg.norm(np.cross(T.P[:, 1] - T.P[:, 0], T.P[:, 2] - T.P[:, 0]), axis=1); T = T.take(area > 1e-12 * np.ptp(T.P.reshape(-1, 3), 0).max() ** 2)
        # which end is the front: red lamps go to the back
        lo, hi = T.P.reshape(-1, 3).min(0), T.P.reshape(-1, 3).max(0); T.P -= (lo + hi) / 2 * [1, 0, 1] + [0, lo[1], 0]; old = [p - ((lo + hi) / 2 * [1, 0, 1] + [0, lo[1], 0]) for p in old]; tz = T.P[T.part == PART['tail']][..., 2].mean()
        if (tz > 0) != bool(spec.get('turn')): T.P *= [-1, 1, -1]; T.N *= [-1, 1, -1]; old = [p * [-1, 1, -1] for p in old]; print('  turned round')
        T.part = np.where(T.part == -2, np.where(T.P[..., 2].mean(1) > 0, PART['head'], PART['back']), T.part)
        # wheels
        if not spec['wheel']:
            isl = islands(T.P); L0 = np.ptp(T.P[..., 2])
            for i in np.unique(isl):
                q = isl == i; p = T.P[q].reshape(-1, 3); d = np.ptp(p, 0); 
                if abs(d[1] - d[2]) < .06 * d[1] and (.08 if spec['id'] == 'bus' else .1) < d[1] / L0 < .19 and d[0] < d[1] * .8 and p[:, 1].min() < .02 * L0: T.wheel[q] = 9
            w = T.P[T.wheel == 9].reshape(-1, 3); c4 = [w[(w[:, 0] > 0) == a][:, :] for a in (True, False)]
            for a in (1, -1):
                for b in (1, -1):
                    q = w[(w[:, 0] * a > 0) & (w[:, 2] * b > 0)]; c = (q.min(0) + q.max(0)) / 2; rad = np.ptp(q[:, 1]) / 2; C = T.P.mean(1); far = np.linalg.norm(T.P[..., 1:] - c[1:], axis=2).max(1); T.wheel[(far < rad * .97) & (np.abs(C[:, 0] - c[0]) < rad * .55)] = 9
        s = spec['size'][0] / np.ptp(T.P[..., 2]); T.P *= s; old = [p * s for p in old]; W = T.wheel == 9; C = T.P.mean(1); hubs = []
        door = (~W) & (C[:, 1] > .5) & (C[:, 1] < .8); wx = 2 * np.percentile(np.abs(T.P[door][..., 0]), 99.); sx = spec['size'][1] / wx; T.P[..., 0] *= sx; body_h = T.P[~W][..., 1].max(); print(f"  {spec['id']}: scale {s:.4g}, width x {sx:.3f}, height {body_h:.2f} (wanted {spec['size'][2]})")
        for k, (a, b) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):      # front left (x > 0), front right, rear left, rear right
            q = W & (C[:, 0] * a > 0) & (C[:, 2] * b > 0); T.wheel[q] = k + 1; p = T.P[q].reshape(-1, 3); hubs.append([*((p.min(0) + p.max(0)) / 2), np.ptp(p[:, 1]) / 2])
        if spec['id'] in ('wagon', 'sedan', 'hatch'):      # front wheels are modelled turned: put copies of the rear ones there
            keep = [T.take(~np.isin(T.wheel, (1, 2)))]
            for k in (1, 2):
                q = T.take(T.wheel == k + 2); q.P += np.array([0, 0, hubs[k - 1][2] - hubs[k + 1][2]]); q.wheel[:] = k; keep.append(q); hubs[k - 1] = [hubs[k + 1][0], hubs[k + 1][1], hubs[k - 1][2], hubs[k + 1][3]]
            T = Tris.join(keep)
        ylow = min(h[1] - h[3] for h in hubs); T.P[..., 1] -= ylow; old = [(p - [0, ylow, 0]) * [sx, 1, 1] for p in old]
        for h in hubs: h[1] -= ylow
        if spec.get('sy'):
            q = T.wheel == 0; T.P[q, :, 1] *= spec['sy']; old = [p * [1, spec['sy'], 1] for p in old]
        if spec.get('seats'):
            x = spec['size'][1] * .2; F = hubs[0][2]; q = []
            for sx_ in (x, -x): q += [box((sx_ - .25, .42, F - 1.62), (sx_ + .25, .58, F - 1.08)), box((sx_ - .24, .55, F - 1.78), (sx_ + .24, 1.06, F - 1.6)), box((sx_ - .13, 1.1, F - 1.76), (sx_ + .13, 1.27, F - 1.66))]
            q += [box((-.62, .42, F - 2.5), (.62, .6, F - 1.95)), box((-.62, .56, F - 2.68), (.62, 1.02, F - 2.48)), box((-.7, .7, F - .78), (.7, .9, F - .4)), box((x - .19, .86, F - .92), (x + .19, 1.12, F - .87))]; T = Tris.join([T] + q)
    within = lambda b: (T.wheel == 0) & (T.P[..., 0] > b[0]).all(1) & (T.P[..., 0] < b[1]).all(1) & (T.P[..., 1] > b[2]).all(1) & (T.P[..., 1] < b[3]).all(1) & (T.P[..., 2] > b[4]).all(1) & (T.P[..., 2] < b[5]).all(1)
    for b in spec.get('drop', []): q = within(b) & (T.part == 0); print(f'  {q.sum()} triangles of an emblem gone'); T = T.take(~q)
    if 'lit' in spec: C = T.P.mean(1); q = (T.part == PART['head']) & ~spec['lit'](np.abs(C[:, 0]), C[:, 1], C[:, 2]); T.part[q] = PART['paint']; print(f'  {q.sum()} triangles are no lamps after all')
    for b in spec.get('dark', []): q = within(b) & (T.part == 0); T.U[q] = swatch(PLASTIC['sw']); T.rough[q], T.metal[q] = PLASTIC['rough'], 0; print(f'  {q.sum()} triangles darkened')
    for x0, x1, y0, y1, sg in spec.get('flat', []):      # a patch spanned by its own rim
        V = T.P.reshape(-1, 3); bvh = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist()); m = 9; X, Y = np.linspace(x0, x1, m), np.linspace(y0, y1, m); z = lambda x, y: bvh.ray_cast(Vector((x, y, sg * 9)), Vector((0, 0, -sg)))[0].z; w, e = np.array([z(x0, y) for y in Y]), np.array([z(x1, y) for y in Y]); d, u = np.array([z(x, y0) for x in X]), np.array([z(x, y1) for x in X]); mz = np.median(np.concatenate([w, e, d, u])); w, e, d, u = [np.where(np.abs(q - mz) > .12, mz, q) for q in (w, e, d, u)]; s_, t_ = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, m)); J, I = np.meshgrid(range(m), range(m))
        Z = (1 - s_) * w[I] + s_ * e[I] + (1 - t_) * d[J] + t_ * u[J] - ((1 - s_) * (1 - t_) * w[0] + s_ * (1 - t_) * e[0] + (1 - s_) * t_ * w[-1] + s_ * t_ * e[-1]); G3 = np.stack([X[J], Y[I], Z + sg * .0006], 2); du, dv = np.gradient(G3, axis=1), np.gradient(G3, axis=0); Nn = np.cross(du, dv) * sg; Nn /= np.linalg.norm(Nn, axis=2, keepdims=True); t = [(i, j) for i in range(m - 1) for j in range(m - 1)]; qd = [[(i, j), (i, j + 1), (i + 1, j + 1)][::sg] for i, j in t] + [[(i, j), (i + 1, j + 1), (i + 1, j)][::sg] for i, j in t]
        zl, zh = Z.min() - .035, Z.max() + .02; zl, zh = (zl, zh) if sg > 0 else (Z.min() - .02, Z.max() + .035); gone = within((x0, x1, y0, y1, zl, zh)); n = len(qd); T = Tris.join([T.take(~gone), Tris(P=np.array([[G3[c] for c in f] for f in qd]), N=np.array([[Nn[c] for c in f] for f in qd]), U=np.tile(swatch('paint'), (n, 3, 1)).astype(np.float32), part=np.full(n, PART['paint']), rough=np.full(n, .3), metal=np.zeros(n), wheel=np.zeros(n, int), inside=np.zeros(n, int))]); print(f'  {gone.sum()} triangles under a smooth patch, z', Z.min().round(3), Z.max().round(3))
    if spec.get('tub'):
        q = T.take((T.wheel == 0) & (T.part != PART['lens'])); V = q.P.reshape(-1, 3); bvh = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist()); gy = T.P[(T.part == PART['glass']) & (np.abs(T.N[:, 0, 0]) > .6)][..., 1]; belt = float(np.percentile(gy, 4)) - .03; z0, z1 = V[:, 2].min() + .17, V[:, 2].max() - .09; R_ = hubs[0][3] + .07; rows = []; ray = lambda o, d: bvh.ray_cast(Vector(o), Vector(d))[0]
        for z in sorted([*np.linspace(z0, z1, 12), *[h[2] + s_ * (R_ + e) for h in (hubs[0], hubs[2]) for s_ in (-1, 1) for e in (0, .012)]]):
            near = min(abs(z - hubs[0][2]), abs(z - hubs[2][2])) < R_ + .006; at = lambda y: min(abs((ray((sg * 9, y, z), (-sg, 0, 0)) or Vector((.8 * sg, 0, 0))).x) for sg in (1, -1)); w = min(at(.45), at(.6)) - .05; t = min(belt, *[(ray((x, 9, z), (0, -1, 0)) or Vector((0, .6, 0))).y - .05 for x in (0, w * .6)]); m_ = min(.74, t - .06); rows.append((z, (min(.64, w) if near else w - (.12 if z < hubs[2][2] - R_ or z > hubs[0][2] + R_ else 0), .4 if z < hubs[2][2] - R_ or z > hubs[0][2] + R_ else .2), (min(.64, at(m_) - .05) if near else at(m_) - .05, m_), (min(at(t - .01) - .05, w), t)))
        at_ = lambda z, y: min(abs((ray((sg * 9, y, z), (-sg, 0, 0)) or Vector((.6 * sg, 0, 0))).x) for sg in (1, -1)); P = []; quad = lambda a, b, c, d: P.extend([[a, b, c], [a, c, d]])
        for (za, *A_), (zb, *Bb) in zip(rows, rows[1:]):
            for sg in (1, -1):
                for k in (0, 1): f = [(sg * A_[k][0], A_[k][1], za), (sg * A_[k + 1][0], A_[k + 1][1], za), (sg * Bb[k + 1][0], Bb[k + 1][1], zb), (sg * Bb[k][0], Bb[k][1], zb)]; quad(*f[::sg])
            (wa, ta), (wb, tb) = A_[2], Bb[2]; quad((wa, ta, za), (-wa, ta, za), (-wb, tb, zb), (wb, tb, zb))
        for (z, *A_), sg in ((rows[0], -1), (rows[-1], 1)):
            for k in (0, 1): (w, y), (w2, y2) = A_[k], A_[k + 1]; f = [(-w, y, z), (w, y, z), (w2, y2, z), (-w2, y2, z)]; quad(*f[::sg])
        low = len(P); up = [(z, y - .05) for z, y in ((r_[0], (ray((0, 9, r_[0]), (0, -1, 0)) or Vector((0, 0, 0))).y) for r_ in rows) if y > belt + .12]      # black behind the windows, for the middle model only
        up = [(z, max(at_(z, belt + .02) - .05, .3), max(at_(z, y - .06) - .06, .25), y) for z, y in up]
        for (za, a0, a1, ya), (zb, b0, b1, yb) in zip(up, up[1:]):
            for sg in (1, -1): f = [(sg * a0, belt - .02, za), (sg * a1, ya, za), (sg * b1, yb, zb), (sg * b0, belt - .02, zb)]; quad(*f[::sg])
            quad((a1, ya, za), (-a1, ya, za), (-b1, yb, zb), (b1, yb, zb))
        for (z, w, w2, y), sg in ((up[0], -1), (up[-1], 1)): f = [(-w, belt - .02, z), (w, belt - .02, z), (w2, y, z), (-w2, y, z)]; quad(*f[::sg])
        P = np.array(P, float); g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); g /= np.linalg.norm(g, axis=1, keepdims=True); n = len(P); T = Tris.join([T, Tris(P=P, N=np.repeat(g[:, None], 3, 1), U=np.tile(swatch((.17, .165, .16)), (n, 3, 1)).astype(np.float32), part=np.zeros(n, int), rough=np.full(n, .9), metal=np.zeros(n), wheel=np.zeros(n, int), inside=np.where(np.arange(n) < low, 4, 3))]); print(f'  a tub of {n} triangles, side faces look', g[0].round(1), 'top', g[8].round(1), 'belt', round(belt, 2))
    if spec['id'] == 'pickup': C = T.P.mean(1); q = (T.part == 0) & (T.N[..., 2].mean(1) < -.7) & (C[:, 2] < T.P[..., 2].min() + .3) & (C[:, 1] > .72) & (C[:, 1] < 1.25) & (T.wheel == 0); T.part[q] = PART['paint']; T.U[q] = swatch('paint'); T.rough[q] = .3; T.metal[q] = 0; print(f'  {q.sum()} triangles of the tailgate painted')
    # glass looks outwards
    gl = np.flatnonzero(T.part == PART['glass']) if not spec.get('own') else np.zeros(0, int); g = np.cross(T.P[gl, 1] - T.P[gl, 0], T.P[gl, 2] - T.P[gl, 0]); inn = gl[(g * (T.P[gl].mean(1) - [0, .75, 0]) * [1, 1, .35]).sum(1) < 0]; T.P[inn] = T.P[inn, ::-1]; T.N[inn] = T.N[inn, ::-1]; T.U[inn] = T.U[inn, ::-1]; g = np.cross(T.P[gl, 1] - T.P[gl, 0], T.P[gl, 2] - T.P[gl, 0]); T.N[gl] *= np.where((T.N[gl] * g[:, None]).sum(2, keepdims=True) < 0, -1, 1); print(f'  {len(inn)} of {len(gl)} panes turned outwards')
    # what nobody can see goes
    opaque = ~np.isin(T.part, (PART['glass'], PART['window'], PART['lens'])) & (T.inside != 3) & fixed(T); V = T.P.reshape(-1, 3); solid = np.flatnonzero(opaque); bvh = BVHTree.FromPolygons(V.tolist(), (solid[:, None] * 3 + [0, 1, 2]).tolist()); dirs = views(); g = np.cross(T.P[:, 1] - T.P[:, 0], T.P[:, 2] - T.P[:, 0]); wide = np.linalg.norm(g, axis=1) > 5e-5; g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12); front, back = np.zeros(len(T), bool), np.zeros(len(T), bool); c = T.P.mean(1); vd = [Vector(d) for d in dirs]; dots = g @ dirs.T
    for i in range(len(T)):
        if FAR or not opaque[i] or T.inside[i] == 4: front[i] = True; continue      # (glass, lenses and the black cabin always stay)
        pts = [c[i], T.P[i, 0] * .8 + c[i] * .2, T.P[i, 1] * .8 + c[i] * .2, T.P[i, 2] * .8 + c[i] * .2]
        for side, arr in ((1, front), (-1, back)):
            for j in np.flatnonzero(dots[i] * side > .05):
                if any(bvh.ray_cast(Vector(p + g[i] * side * .0015), vd[j], 30)[0] is None for p in pts[: 4 if len(T) < 6e4 or wide[i] else 1]): arr[i] = True; break
        if len(eyes) and not front[i]:      # or from where a rider sits
            for e in eyes:
                for p in pts:
                    d = np.array(e) - p; side = np.sign(g[i] @ d); l = np.linalg.norm(d)
                    if bvh.ray_cast(Vector(p + g[i] * side * .0015), Vector(d / l), l - .01)[0] is None: (front if side > 0 else back)[i] = True; break
                if front[i]: break
    flip = T.take(back & ~front | (back & front & (T.wheel == 0) & (spec['id'] != 'electric' and not spec.get('own')))); flip.P = flip.P[:, ::-1].copy(); flip.N = -flip.N[:, ::-1]; flip.U = flip.U[:, ::-1].copy(); was = len(T); 
    T = Tris.join([T.take(front), flip]); print(f'  {was} triangles, {len(T)} seen, {len(flip)} turned over')
    # and what is hidden once the glass is shut (for the simpler model): inside = 2
    V = T.P.reshape(-1, 3); solid = np.flatnonzero((T.part != PART['lens']) & (T.inside != 3) & fixed(T)); shut = BVHTree.FromPolygons(V.tolist(), (solid[:, None] * 3 + [0, 1, 2]).tolist()); g = np.cross(T.P[:, 1] - T.P[:, 0], T.P[:, 2] - T.P[:, 0]); ar = np.linalg.norm(g, axis=1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12); dots = g @ dirs.T; c = T.P.mean(1)
    still = fixed(T)
    for i in range(0 if FAR else len(T)):
        if T.inside[i] == 0 and T.part[i] not in (PART['glass'], PART['window']) and still[i] and not any(shut.ray_cast(Vector(p + g[i] * .0015), vd[j], 30)[0] is None for j in np.flatnonzero(dots[i] > .05) for p in ((c[i], *(T.P[i] * .8 + c[i] * .2)) if ar[i] > 5e-5 else (c[i],))): T.inside[i] = 2
    # number plates
    V = T.P.reshape(-1, 3); solid = np.flatnonzero(~np.isin(T.part, (PART['glass'], PART['window'], PART['lens'])) & (T.inside != 3) & fixed(T)); bvh = BVHTree.FromPolygons(V.tolist(), (solid[:, None] * 3 + [0, 1, 2]).tolist()); pw, ph = .1525, .0762; x, y, w, h = info['_plate']; pl = []
    for end, side in ((0, -1), (1, 1)):
        yy = spec['plate'][end]; o = [p for p in old if (p[..., 2].mean() > 0) == (side > 0)]
        if o: yy = float(np.concatenate(o)[..., 1].mean())
        if yy is None: continue
        zs = [[(bvh.ray_cast(Vector((dx, yy + dy, side * 9)), Vector((0, 0, -side)))[0] or Vector((0, 0, 0))).z * side for dx in (-.15, -.08, 0, .08, .15)] for dy in (-ph, 0, ph)]; a, b = max(zs[0]), max(zs[2]); m = max(zs[1]); e = max(0, m - (a + b) / 2)
        if o: a = b = max(a, b, max((p[..., 2] * side).max() for p in o)); e = 0
        if abs(a - b) > .12: a = b = max(a, b); e = max(0, m - a)
        a, b = (a + e + .008) * side, (b + e + .008) * side; q = np.array([[-pw * side, yy - ph, a], [pw * side, yy - ph, a], [pw * side, yy + ph, b], [-pw * side, yy + ph, b]]); uv = np.array([[x, y + h], [x + w, y + h], [x + w, y], [x, y]]); t = [[0, 1, 2], [0, 2, 3]]; P = q[t]; n = np.cross(P[0, 1] - P[0, 0], P[0, 2] - P[0, 0]); n /= np.linalg.norm(n); pl.append(Tris(P=P, N=np.tile(n, (2, 3, 1)), U=uv[t].astype(np.float32), part=np.full(2, PART['plate']), rough=np.full(2, .5 if spec.get('trade') else .45), metal=np.zeros(2), wheel=np.zeros(2, int), inside=np.zeros(2, int))); print('  plate', end, [round(float(v), 2) for v in (yy, a, b)], 'normal', n.round(2))
    T = Tris.join([T] + pl)
    if FAR:
        far = []
        for fine in (True, False):
            P, N, C, M, ix = loft(T, hubs, spec, fine); far.append([len(P), len(ix)]); open(f"{OUT}/{spec['id']}_far{2 if fine else 3}.bin", 'wb').write(b''.join(a.tobytes() for a in (P.astype('<f4'), N.astype('<f4'), np.clip(C, 0, 255).astype(np.uint8), np.clip(M, 0, 255).astype(np.uint8), ix)))
        j = json.load(open(f"{OUT}/{spec['id']}.json")); j['far'] = far; json.dump(j, open(f"{OUT}/{spec['id']}.json", 'w')); print('FAR', spec['id'], far); continue
    # corners that are the same become one; then how much sky each sees
    V = T.P.reshape(-1, 3); N = T.N.reshape(-1, 3); U = T.U.reshape(-1, 2); rep = lambda a: np.repeat(a, 3); K = np.column_stack([np.round(V * 4000), np.round(N * 60), np.round(U * 16384), rep(T.part), rep(T.wheel), np.round(rep(T.rough) * 20), np.round(rep(T.metal) * 20)]).astype(np.int64); _, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); order = np.argsort(first); back_ = np.empty(len(first), int); back_[order] = np.arange(len(first)); idx = back_[inv].astype(np.uint32); s_ = first[order]; V, N, U = V[s_], N[s_], U[s_]; pa, wh, ro, mt, ins = (rep(a)[s_] for a in (T.part, T.wheel, T.rough, T.metal, T.inside))
    nr = 40; k = np.arange(nr) + .5; r = np.sqrt(k / nr); a = 2 * math.pi * k / G; hemi = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - k / nr)], 1); ao = np.ones(len(V)); Lz, Lx = spec['size'][0] / 2, spec['size'][1] / 2
    for i in range(len(V)):
        n = N[i] if N[i] @ N[i] > .1 else np.array([0, 1., 0]); t = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]); t /= np.linalg.norm(t); b = np.cross(n, t); D = hemi @ np.stack([t, b, n]); o = Vector(V[i] + n * .004); light = 0
        for d in D:
            hit = bvh.ray_cast(o, Vector(d), 1.6)
            if hit[0] is not None: light += .55 * min(1, hit[3] / 1.6) ** 1.5; continue
            if d[1] < -.02: tt = o.y / -d[1]; gx, gz = o.x + d[0] * tt, o.z + d[2] * tt; e = max(abs(gx) - Lx, abs(gz) - Lz); light += .06 if e < 0 else min(.75, .06 + e * .9)
            else: light += 1
        ao[i] = light / nr
    ao = np.clip(ao * 1.12, .03, 1) * np.where(ins == 1, .8, 1); mat = np.column_stack([pa + wh * 16, np.round(ro * 255), np.round(mt * 255), np.round(ao * 255)]).astype(np.uint8)
    with open(f"{OUT}/{spec['id']}.bin", 'wb') as fh: [fh.write(a.tobytes()) for a in (V.astype('<f4'), N.astype('<f4'), U.astype('<f4'), mat, ins.astype(np.uint8), np.zeros((-len(V)) % 4, np.uint8), idx.astype('<u4'))]
    far = []
    for fine in (True, False):
        P, N, C, M, ix = loft(T, hubs, spec, fine); far.append([len(P), len(ix)]); open(f"{OUT}/{spec['id']}_far{2 if fine else 3}.bin", 'wb').write(b''.join(a.tobytes() for a in (P.astype('<f4'), N.astype('<f4'), np.clip(C, 0, 255).astype(np.uint8), np.clip(M, 0, 255).astype(np.uint8), ix)))
    print('  far', [f[1] // 3 for f in far], 'triangles')
    json.dump(dict(far=far, id=spec['id'], verts=len(V), index=len(idx), hubs=[[round(float(v), 4) for v in h] for h in [*hubs, *moving]], size=[round(float(np.ptp(V[:, 2])), 3), spec['size'][1], round(float(V[:, 1].max()), 3)], over=round(float(np.abs(V[:, 0]).max() * 2), 3), z=[round(float(V[:, 2].min()), 3), round(float(V[:, 2].max()), 3)]), open(f"{OUT}/{spec['id']}.json", 'w')); print('CAR', spec['id'], len(V), 'corners', len(idx) // 3, 'triangles; parts', {k: int((pa == i).sum()) for k, i in PART.items()}, 'hubs', np.round(hubs, 2).tolist())
