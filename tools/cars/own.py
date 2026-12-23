"""Bodies of our own, built from nothing: `robo` (driverless taxi: a plain white electric crossover with sensors) and `coach` (tech shuttle). make.py asks for them by spec['own'].
A cage of a few dozen points is rounded off by subdivision; panels, windows, lamps and gaps are cut into the skin along outlines drawn from the side, the front or above. Axes: x left, y up, z forward, metres.
To look at one alone: Blender -b --python tools/cars/own.py -- robo shots/fleet"""
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from spec import MAT
NAMES = list(MAT)
class Skin:
    """Half a car (x > 0): a smooth skin one can draw on."""
    def __init__(s, verts, quads, creases=(), levels=3, bend=None):
        me = bpy.data.meshes.new('cage'); me.from_pydata([tuple(v) for v in verts], [], [tuple(q) for q in quads]); o = bpy.data.objects.new('cage', me); bpy.context.scene.collection.objects.link(o); me.update()
        if creases:
            a = me.attributes.new('crease_edge', 'FLOAT', 'EDGE'); find = {tuple(sorted(e.vertices)): e.index for e in me.edges}
            for i, j, w in creases: a.data[find[tuple(sorted((i, j)))]].value = w
        m = o.modifiers.new('mirror', 'MIRROR'); m.use_axis = (True, False, False); m.use_clip = True; m.merge_threshold = 1e-4; m = o.modifiers.new('sub', 'SUBSURF'); m.levels = levels; bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); bm = s.bm = bmesh.new(); bm.from_mesh(ev); [setattr(f, 'material_index', 0) for f in bm.faces]
        if bend:
            for v in bm.verts: v.co = Vector(bend(*v.co))
        bm.normal_update(); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); bm.verts.index_update(); s.V = [v.co.copy() for v in bm.verts]; s.N = [v.normal.copy() for v in bm.verts]; s.F = [[v.index for v in f.verts] for f in bm.faces]; s.bvh = BVHTree.FromPolygons(s.V, s.F)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x < -1e-5], context='FACES'); bpy.data.objects.remove(o)
        s.box()
    def box(s): v = np.array([v.co[:] for v in s.bm.verts]); s.lo, s.hi = v.min(0), v.max(0)
    def normal(s, p):
        """The smooth skin's direction at a point."""
        q, _, i, _ = s.bvh.find_nearest(p); a, b, c = s.F[i]; A, B, C = s.V[a], s.V[b], s.V[c]; n = (B - A).cross(C - A); d = n.length_squared or 1; u = (C - B).cross(q - B).dot(n) / d; v = (A - C).cross(q - C).dot(n) / d; return (s.N[a] * u + s.N[b] * v + s.N[c] * (1 - u - v)).normalized()
    def at(s, view, a, b, far=9):
        """Point of the skin seen from the side (a = z, b = y), 'front' / 'rear' (a = x, b = y) or 'top' (a = x, b = z)."""
        o, d = {'side': ((far, b, a), (-1, 0, 0)), 'front': ((a, b, far), (0, 0, -1)), 'rear': ((a, b, -far), (0, 0, 1)), 'top': ((a, far, b), (0, -1, 0))}[view]; h = s.bvh.ray_cast(Vector(o), Vector(d)); return h[0]
    def cut(s, view, shape, mat=None, only=None, keep=None, least=.12):
        """Cuts a convex outline into the skin and gives what is inside it a material; returns the faces inside. only: names of materials it may touch."""
        shape = [np.array(p, float) for p in shape]; area = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(shape, shape[1:] + shape[:1])); shape = shape if area > 0 else shape[::-1]; ax = {'side': (2, 1), 'front': (0, 1), 'rear': (0, 1), 'top': (0, 2)}[view]; dr = {'side': (0, 1), 'front': (2, 1), 'rear': (2, -1), 'top': (1, 1)}[view]; lo, hi = np.min(shape, 0) - 1e-6, np.max(shape, 0) + 1e-6; ok = None if only is None else {NAMES.index(n) for n in only}
        def cand(f):
            if ok is not None and f.material_index not in ok: return False
            if f.normal[dr[0]] * dr[1] < least: return False
            u = [v.co[ax[0]] for v in f.verts]; w = [v.co[ax[1]] for v in f.verts]; return max(u) > lo[0] and min(u) < hi[0] and max(w) > lo[1] and min(w) < hi[1] and (keep is None or keep(f.calc_center_median()))
        faces = {f for f in s.bm.faces if cand(f)}
        for a, b in zip(shape, shape[1:] + shape[:1]):
            d = b - a; l = np.hypot(*d)
            if l < 1e-7 or not faces: continue
            n = np.zeros(3); n[ax[0]], n[ax[1]] = d[1] / l, -d[0] / l; co = np.zeros(3); co[ax[0]], co[ax[1]] = a; V = {v for f in faces for v in f.verts}; E = {e for f in faces for e in f.edges}; r = bmesh.ops.bisect_plane(s.bm, geom=[*faces, *E, *V], dist=2e-5, plane_co=Vector(co), plane_no=Vector(n)); faces |= {g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)} | {f for g in r['geom_cut'] if isinstance(g, bmesh.types.BMEdge) for f in g.link_faces if cand(f)}; pc, pn = Vector(co), Vector(n); faces = {f for f in faces if f.is_valid and (f.calc_center_median() - pc).dot(pn) < 0}
        if mat is not None: k = NAMES.index(mat); [setattr(f, 'material_index', k) for f in faces]
        return faces
    def line(s, view, pts, w=.006, mat='gap', only=('paint',), least=.12):
        """A gap between two panels."""
        p = [np.array(q, float) for q in pts]
        for a, b in zip(p, p[1:]): d = (b - a) / np.hypot(*(b - a)); n = np.array([-d[1], d[0]]) * w / 2; e = d * w * .35; s.cut(view, [a - n - e, b - n + e, b + n + e, a + n - e], mat, only, least=least)
    def drop(s, faces): bmesh.ops.delete(s.bm, geom=[f for f in faces if f.is_valid], context='FACES')
    def push(s, faces, by, skirt=None):
        """Moves faces along the skin's direction (inwards if by < 0) and closes the step round them."""
        faces = [f for f in faces if f.is_valid]; fs = set(faces); rim = [e for f in faces for e in f.edges if sum(g in fs for g in e.link_faces) == 1 and len(e.link_faces) > 1 and not all(abs(v.co.x) < 1e-4 for v in e.verts)]; k = NAMES.index(skirt) if skirt else None
        if skirt is None: vs = {v for f in faces for v in f.verts}; move = {v: s.normal(v.co) * by for v in vs}; [setattr(v, 'co', v.co + d) for v, d in move.items()]; return faces
        mats = {f: f.material_index for f in faces}; ed = [(e.verts[0].co.copy(), e.verts[1].co.copy(), next(f for f in e.link_faces if f in fs)) for e in rim]; new = {}; bm = s.bm
        def twin(v):
            if v not in new: new[v] = bm.verts.new(v.co + s.normal(v.co) * by)
            return new[v]
        out = []
        for f in faces: g = bm.faces.new([twin(v) for v in f.verts]); g.material_index = mats[f]; g.smooth = True; out.append(g)
        for e in rim:
            f = next(f for f in e.link_faces if f in fs); a, b = e.verts; l = [q for q in f.loops if q.edge == e][0]; a, b = l.vert, l.link_loop_next.vert
            try: g = bm.faces.new([a, b, new[b], new[a]] if by < 0 else [a, b, new[b], new[a]]); g.material_index = k
            except ValueError: pass
        bmesh.ops.delete(bm, geom=faces, context='FACES'); bm.normal_update(); return out
    def soup(s, smooth=True, mirror=True):
        """Triangles with corners' directions and materials: (P, N, material)."""
        bm = s.bm.copy(); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update(); P, N, M = [], [], []
        for f in bm.faces:
            q = [v.co.copy() for v in f.verts]; n = f.normal; r = []
            for v in q: m = s.normal(v); r.append(m if m.dot(n) > .82 else n)
            P.append([v[:] for v in q]); N.append([m[:] for m in r]); M.append(f.material_index)
        P, N, M = np.array(P), np.array(N), np.array(M); bm.free()
        return mirrored(P, N, M) if mirror else (P, N, M)
def mirrored(P, N, M): F = np.array([-1, 1, 1]); return np.concatenate([P, (P * F)[:, ::-1]]), np.concatenate([N, (N * F)[:, ::-1]]), np.concatenate([M, M])
def join(*l): return tuple(np.concatenate([a[k] for a in l]) for k in range(3))
def poly(pts, *close): return list(pts)
def curve(pts, n=8, closed=False):
    """A smooth line through points (Catmull-Rom)."""
    p = [np.array(q, float) for q in pts]; m = len(p); g = (lambda i: p[i % m]) if closed else (lambda i: p[min(max(i, 0), m - 1)]); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n): t = k / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out if closed else out + [p[-1]]
def mesh(bm, mat, smooth=.6):
    """bmesh -> soup; edges sharper than the limit stay sharp."""
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update(); P, N, M = [], [], []
    for f in bm.faces:
        n = f.normal
        if n.length < .5: continue
        P.append([v.co[:] for v in f.verts]); r = []
        for v in f.verts: q = Vector((0, 0, 0)); [q.__iadd__(g.normal * g.calc_area()) for g in v.link_faces if g.normal.dot(n) > smooth]; r.append((q.normalized() if q.length > 1e-9 else n)[:])
        N.append(r); M.append(NAMES.index(mat) if isinstance(mat, str) else mat(f))
    bm.free(); return np.array(P, float).reshape(-1, 3, 3), np.array(N, float).reshape(-1, 3, 3), np.array(M, int)
def cushion(lo, hi, mat, bev=.03, seg=1, turn=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); lo, hi = np.array(lo, float), np.array(hi, float)
    for v in bm.verts: v.co = Vector((lo + hi) / 2 + np.array(v.co[:]) * (hi - lo))
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, (hi - lo).min() * .45), segments=seg, affect='EDGES', profile=.6)
    P, N, M = mesh(bm, mat, .3 if seg > 1 else .55)
    if turn: c, a = (lo + hi) / 2, turn; R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); P, N = (P - c) @ R.T + c, N @ R.T
    return P, N, M
def lathe(prof, at, axis='y', n=16, mat='white', arc=(0, 2 * math.pi), squash=(1, 1)):
    """A turned part: prof = [(radius, along the axis, material of the ring that begins here)]."""
    at = np.array(at, float); P, N, M = [], [], []; full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
    def pt(r, h, a): c, s_ = r * math.cos(a) * squash[0], r * math.sin(a) * squash[1]; return at + {'y': (c, h, s_), 'x': (h, c, s_), 'z': (c, s_, h)}[axis]
    seg = [(np.array(p[:2], float), np.array(q[:2], float), p[2] if len(p) > 2 else mat) for p, q in zip(prof, prof[1:])]; nr = []
    for p, q, _ in seg: d = q - p; l = np.hypot(*d) or 1; nr.append(np.array([d[1], -d[0]]) / l)
    sign = 1 if axis != 'x' else -1
    if axis == 'z': sign = -1
    sm = lambda i, j: (lambda v: v / np.hypot(*v))(nr[i] + nr[j]) if 0 <= j < len(nr) and nr[i] @ nr[j] > .7 else nr[i]
    for i, (p, q, m) in enumerate(seg):
        if np.hypot(*(q - p)) < 1e-9: continue
        na, nb = sm(i, i - 1), sm(i, i + 1)
        for k in range(n):
            a, b = arc[0] + (arc[1] - arc[0]) * k / n, arc[0] + (arc[1] - arc[0]) * (k + 1) / n; D = lambda v, t: np.array({'y': (v[0] * math.cos(t), v[1], v[0] * math.sin(t)), 'x': (v[1], v[0] * math.cos(t), v[0] * math.sin(t)), 'z': (v[0] * math.cos(t), v[0] * math.sin(t), v[1])}[axis]); quad = [(pt(*p, a), D(na, a)), (pt(*q, a), D(nb, a)), (pt(*q, b), D(nb, b)), (pt(*p, b), D(na, b))]
            for t in ((0, 1, 2), (0, 2, 3)):
                if (p[0] < 1e-6 and t == (0, 2, 3)) or (q[0] < 1e-6 and t == (0, 1, 2)): continue
                c = [quad[j] for j in t]; g = np.cross(c[1][0] - c[0][0], c[2][0] - c[0][0]); mean = sum(x[1] for x in c); c = c if g @ mean > 0 else c[::-1]; P.append([x[0] for x in c]); N.append([x[1] for x in c]); M.append(NAMES.index(m))
    return np.array(P), np.array(N), np.array(M)
def tube(pts, r, mat, n=6):
    """A rod along a line."""
    p = [np.array(q, float) for q in pts]; P, N, M = [], [], []; fr = []
    for i, q in enumerate(p): d = p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); fr.append((q, u, np.cross(d, u)))
    c = lambda f, a: (f[0] + (f[1] * math.cos(a) + f[2] * math.sin(a)) * r, f[1] * math.cos(a) + f[2] * math.sin(a))
    for f, g in zip(fr, fr[1:]):
        for k in range(n):
            a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; q = [c(f, a), c(g, a), c(g, b), c(f, b)]
            for t in ((0, 1, 2), (0, 2, 3)): e = [q[j] for j in t]; e = e if np.cross(e[1][0] - e[0][0], e[2][0] - e[0][0]) @ e[0][1] > 0 else e[::-1]; P.append([x[0] for x in e]); N.append([x[1] for x in e]); M.append(NAMES.index(mat))
    return np.array(P), np.array(N), np.array(M)
# ------------------------------------------------------------------ the crossover
def shell(cols, front, rear):
    """Cage: cols = rings from front to back, each 9 points from the sill over the side to the middle of the roof; front, rear = 4 x 4 points between the corner and the middle of each end."""
    V, Q, id_ = [], [], {}
    def v(p):
        k = tuple(np.round(p, 5));
        if k not in id_: id_[k] = len(V); V.append(p)
        return id_[k]
    n = len(cols[0])
    for a, b in zip(cols, cols[1:]):
        for i in range(n - 1): Q.append([v(a[i]), v(b[i]), v(b[i + 1]), v(a[i + 1])])
    for ring, mid, sg in ((cols[0], front, 1), (cols[-1], rear, -1)):
        G = [[ring[i]] + list(mid[i]) for i in range(4)] + [[ring[4 + j] for j in range(5)]]
        for i in range(4):
            for j in range(4): q = [v(G[i][j]), v(G[i][j + 1]), v(G[i + 1][j + 1]), v(G[i + 1][j])]; Q.append(q[::-1] if sg > 0 else q)
    return V, Q
AX, REAR, RW = 1.49, -1.45, .365
def robo_skin():
    S = lambda z, x0=.89, x1=.93, x2=.925, x3=.935, y3=.80: [(x0, .2, z), (x1, .34, z), (x2, .55, z), (x3, y3, z)]
    C = [
        [(.60, .2, 2.12), (.70, .34, 2.13), (.75, .52, 2.11), (.76, .69, 2.06), (.735, .80, 2.01), (.66, .845, 2.04), (.45, .87, 2.12), (.22, .88, 2.17), (0, .885, 2.19)],
        [(.84, .2, 1.9), (.90, .34, 1.9), (.92, .53, 1.88), (.915, .73, 1.85), (.875, .87, 1.80), (.77, .925, 1.83), (.50, .945, 1.90), (.25, .955, 1.95), (0, .96, 1.97)],
        S(1.49, .90, .94, .95, .945, .79) + [(.905, .945, 1.49), (.81, .985, 1.49), (.52, 1.0, 1.49), (.26, 1.01, 1.5), (0, 1.015, 1.5)],
        S(1.08) + [(.91, .97, 1.08), (.83, 1.015, 1.08), (.57, 1.035, 1.13), (.28, 1.045, 1.19), (0, 1.05, 1.21)],
        S(.72) + [(.915, .99, .70), (.868, 1.035, .70), (.735, 1.065, .82), (.39, 1.08, 1.0), (0, 1.085, 1.06)],
        S(.35) + [(.918, 1.0, .33), (.865, 1.05, .36), (.695, 1.31, .41), (.365, 1.35, .56), (0, 1.36, .61)],
        S(-.05) + [(.918, 1.01, -.05), (.862, 1.06, -.05), (.635, 1.53, -.06), (.345, 1.605, .05), (0, 1.62, .10)],
        S(-.48) + [(.918, 1.015, -.48), (.862, 1.066, -.48), (.625, 1.575, -.45), (.335, 1.648, -.42), (0, 1.662, -.42)],
        S(-1.0) + [(.92, 1.02, -1.0), (.862, 1.075, -1.0), (.62, 1.565, -1.0), (.33, 1.638, -1.0), (0, 1.652, -1.0)],
        S(-1.45, .90, .94, .95, .945, .81) + [(.925, 1.03, -1.45), (.86, 1.09, -1.45), (.605, 1.52, -1.48), (.325, 1.592, -1.5), (0, 1.605, -1.5)],
        [(.88, .22, -1.82), (.92, .35, -1.83), (.925, .55, -1.83), (.92, .82, -1.82), (.892, 1.035, -1.82), (.83, 1.10, -1.82), (.58, 1.455, -1.86), (.32, 1.535, -1.92), (0, 1.55, -1.94)],
        [(.84, .25, -2.06), (.89, .37, -2.09), (.89, .56, -2.09), (.88, .82, -2.07), (.845, 1.02, -2.04), (.775, 1.075, -2.05), (.61, 1.10, -2.12), (.33, 1.12, -2.19), (0, 1.125, -2.21)],
        [(.64, .29, -2.21), (.72, .40, -2.27), (.745, .56, -2.27), (.745, .80, -2.23), (.73, .975, -2.19), (.65, 1.015, -2.20), (.46, 1.03, -2.24), (.24, 1.035, -2.27), (0, 1.035, -2.28)]]
    F = [[(.50, .2, 2.20), (.33, .2, 2.24), (.16, .2, 2.26), (0, .2, 2.27)], [(.55, .34, 2.27), (.37, .34, 2.32), (.18, .34, 2.345), (0, .34, 2.35)], [(.56, .52, 2.25), (.37, .52, 2.31), (.18, .52, 2.34), (0, .52, 2.345)], [(.55, .70, 2.18), (.37, .71, 2.25), (.18, .715, 2.28), (0, .72, 2.29)]]
    R = [[(.48, .30, -2.26), (.32, .30, -2.28), (.16, .30, -2.29), (0, .30, -2.29)], [(.52, .41, -2.33), (.34, .41, -2.355), (.17, .41, -2.365), (0, .41, -2.37)], [(.54, .57, -2.32), (.35, .57, -2.345), (.17, .57, -2.355), (0, .57, -2.36)], [(.54, .80, -2.27), (.35, .80, -2.295), (.17, .80, -2.305), (0, .80, -2.31)]]
    V, Q = shell(C, F, R); find = {tuple(np.round(p, 5)): i for i, p in enumerate(V)}; id_ = lambda c, r: find[tuple(np.round(C[c][r], 5))]; cr = []
    for c in range(1, 11): cr.append((id_(c, 4), id_(c + 1, 4), .35))            # shoulder
    for c in range(4, 6): cr.append((id_(c, 6), id_(c + 1, 6), .25))           # pillar beside the windscreen
    cr += [(id_(10, r), id_(10, r + 1), .55) for r in (6, 7)] + [(id_(4, r), id_(4, r + 1), .3) for r in (6, 7)]            # edge of the roof over the rear window; foot of the windscreen
    def bend(x, y, z):      # wheels bulge the side, the doors are drawn in above the sill
        s = 1 if x > 0 else -1; a = abs(x)
        if a > .6 and y < 1.05:
            f = 0
            for zz in (AX, REAR): r = math.hypot(z - zz, y - RW); f = max(f, .022 * math.exp(-((r - .43) / .12) ** 2) * (1 if r > .43 else 1))
            m = math.exp(-((z - .02) / .75) ** 4); f -= .02 * m * math.exp(-((y - .56) / .13) ** 2); a += f * min(1, (a - .6) / .25)
        return s * a, y, z
    return Skin(V, Q, cr, 3, bend)
def arc(z, y, r, a0, a1, n=20): return [(z + math.cos(a) * r, y + math.sin(a) * r) for a in np.linspace(a0, a1, n)]
def inward(soup, by, mat, box):
    """The lining behind a skin: a copy a little further in that looks the other way."""
    P, N, M = soup; c = P.mean(1); q = (c[:, 0] > box[0]) & (c[:, 0] < box[1]) & (c[:, 1] > box[2]) & (c[:, 1] < box[3]) & (c[:, 2] > box[4]) & (c[:, 2] < box[5]) & np.isin(M, [NAMES.index(k) for k in ('paint', 'gloss', 'plastic', 'gap')]); P, N = P[q] - N[q] * by, -N[q]; return P[:, ::-1], N[:, ::-1], np.full(q.sum(), NAMES.index(mat))
def road_wheel(at, r, wide, sg, spokes=5, n=26):
    """Tyre, rim and brake, outside towards sg * x."""
    x, y, z = at; o = wide / 2; q = r * .73; T = lathe([(q * .98, -o * .92, 'tyre'), (r * .93, -o, 'tyre'), (r, -o * .72, 'tyre'), (r, o * .72, 'tyre'), (r * .93, o, 'tyre'), (q * 1.02, o * .94, 'tyre'), (q, o * .9, 'rim'), (q * .94, o * .84, 'rim'), (q * .92, o * .3, 'rimdark'), (q * .9, -o * .7, 'rimdark')], (0, 0, 0), 'x', n)
    parts = [T, lathe([(0, o * .0, 'rimdark'), (q * .93, -o * .05, 'rimdark')], (0, 0, 0), 'x', 14), lathe([(0, o * .74, 'rim'), (.028, o * .74, 'rim'), (.034, o * .7, 'rimdark'), (.075, o * .66, 'rim'), (.085, o * .5, 'rim')], (0, 0, 0), 'x', 12)]
    for k in range(spokes):
        a = 2 * math.pi * k / spokes; c, s_ = math.cos(a), math.sin(a); P, N, M = [], [], []
        def bar(w0, w1, r0, r1, x0, x1, d, mat):      # a flat bar that widens outwards
            e = [(x0, r0, -w0), (x0, r0, w0), (x1, r1, w1), (x1, r1, -w1)]; b = [(px - d, py, pz * .8) for px, py, pz in e]; F = [e, [e[1], b[1], b[2], e[2]], [b[0], e[0], e[3], b[3]]]
            for f in F:
                f = np.array(f); n_ = np.cross(f[1] - f[0], f[2] - f[0]); n_ /= np.linalg.norm(n_); f = f if (n_[0] > .5 or n_ @ (f.mean(0) - np.array([0, (r0 + r1) / 2, 0])) > 0) else f[::-1]; n_ = np.cross(f[1] - f[0], f[2] - f[0]); n_ /= np.linalg.norm(n_)
                for t in ((0, 1, 2), (0, 2, 3)): P.append(f[list(t)]); N.append(np.tile(n_, (3, 1))); M.append(NAMES.index(mat))
        for off in (-.17, .17): bar(.013, .017, .05, q * .95, o * .68, o * .82, .03, 'rim')if off < 0 else None
        P, N, M = np.array(P), np.array(N), np.array(M); R0 = lambda t: np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
        for off in (-.17, .17): R = R0(a + off); parts.append((P @ R.T, N @ R.T, M))
    P, N, M = join(*parts)
    if sg < 0: P, N = (P * [-1, 1, 1])[:, ::-1], (N * [-1, 1, 1])[:, ::-1]
    return P + [x, y, z], N, M
def steering(at, tilt=.42, r=.18, mat='gap'):
    x, y, z = at; ring = [(x + math.cos(a) * r, y + math.sin(a) * r * math.cos(tilt), z + math.sin(a) * r * math.sin(tilt)) for a in np.linspace(0, 2 * math.pi, 15)]; return join(tube(ring, .014, mat, 5), tube([(x - r, y, z), (x + r, y, z)], .02, mat, 4), cushion((x - .06, y - .05, z - .03), (x + .06, y + .05, z + .02), mat, .02), tube([(x, y, z), (x, y - .14, z + .32)], .03, mat, 5))
def seat(x, z, y=.42, w=.5, mat='cloth'):
    return join(cushion((x - w / 2, y, z - .02), (x + w / 2, y + .17, z + .5), mat, .05), cushion((x - w / 2, y + .1, z - .16), (x + w / 2, y + .68, z + .0), mat, .05, 1, -.2), cushion((x - .13, y + .71, z - .25), (x + .13, y + .88, z - .15), mat, .035, 1, -.12))
def sitter(x, y, z, k=1.0):
    """Somebody who sits, as a dark shape behind the glass. y: seat."""
    return join(cushion((x - .2, y, z - .1), (x + .2, y + .55, z + .14), 'person', .09, 2, -.12), cushion((x - .09, y + .6, z - .1), (x + .09, y + .85, z + .1), 'skin', .07, 2), cushion((x - .1, y + .7, z - .14), (x + .1, y + .875, z + .05), 'person', .06, 1), cushion((x - .19, y + .02, z + .1), (x + .19, y + .18, z + .5), 'person', .06))
def drum(at, r, h, mat='sensor'):
    """What turns: a drum with a flat dark window on one side, a narrow one opposite and ribs, so that one sees it turn."""
    x, y, z = at; a = 1.0; w = r * math.cos(a) ; body = lathe([(r, 0, 'dark'), (r, h, 'dark')], at, 'y', 14, arc=(a, 2 * math.pi - a)); c, s_ = r * math.cos(a), r * math.sin(a); q = [np.array([x + c, y, z - s_]), np.array([x + c, y, z + s_]), np.array([x + c, y + h, z + s_]), np.array([x + c, y + h, z - s_])]; P = np.array([[q[0], q[2], q[1]], [q[0], q[3], q[2]]]); N = np.tile([1., 0, 0], (2, 3, 1)); g = np.cross(P[0][1] - P[0][0], P[0][2] - P[0][0]); P = P if g[0] > 0 else P[:, ::-1]
    parts = [body, (P, N, np.full(2, NAMES.index('lens')))]
    for b in (2.2, 3.14, 4.08): dx, dz = math.cos(b), math.sin(b); parts.append(cushion((x + dx * r - r * .1, y + h * .06, z + dz * r - r * .1), (x + dx * r + r * .1, y + h * .94, z + dz * r + r * .1), 'white' if b == 3.14 else 'steel', 0))
    return join(*parts)
def robo():
    s = robo_skin(); D, pi = 'side', math.pi; full = lambda n, *k: [(0, k[0]), *n, (0, k[1])]
    # --- side: cladding, arches, windows, doors
    s.cut(D, [(-2.5, .1), (2.5, .1), (2.5, .335), (-2.5, .335)], 'plastic')
    for z in (AX, REAR): s.cut(D, [(z - .475, .1), *arc(z, RW, .475, pi, 0, 26), (z + .475, .1)], 'plastic'); s.drop(s.cut(D, [(z - .42, .05), *arc(z, RW, .42, pi, 0, 26), (z + .42, .05)]))
    dlo = [(.70, 1.066), (-1.55, 1.118), (-1.70, 1.145), (-1.745, 1.19), (-1.62, 1.325), (-1.45, 1.418), (-1.2, 1.462), (-.8, 1.487), (-.4, 1.487), (-.12, 1.452), (.14, 1.368), (.42, 1.24)]
    s.cut(D, dlo, 'gloss', ('paint',)); g = lambda y0, y1, a, b: None
    ins = lambda pts, d: [tuple(np.array(p) + (np.mean(pts, 0) - p) / np.linalg.norm(np.mean(pts, 0) - p) * d) for p in pts]
    top = lambda z: float(np.interp(z, [-1.745, -1.62, -1.45, -1.2, -.8, -.4, -.12, .14, .42, .70], [1.19, 1.325, 1.418, 1.462, 1.487, 1.487, 1.452, 1.368, 1.24, 1.066])) - .022; low = lambda z: float(np.interp(z, [-1.7, .70], [1.12, 1.066])) + .018
    def pane(z0, z1, n=8): z = np.linspace(z0, z1, n); p = [(a, low(a)) for a in z] + [(a, top(a)) for a in z[::-1] if top(a) > low(a) + .004]; return p
    s.cut(D, pane(-.40, .10), 'glass', ('gloss',)); s.cut(D, pane(.16, .58), 'glass', ('gloss',)); s.cut(D, pane(-1.16, -.50), 'glass', ('gloss',)); s.cut(D, pane(-1.64, -1.225), 'glass', ('gloss',))
    s.cut(D, [(.10, low(.1)), (.16, low(.16)), (.16, top(.16)), (.10, top(.1))], 'gloss', ('gloss', 'glass'))
    g_ = lambda *p: s.line(D, curve(p, 5), .007); g_((.60, 1.06), (.655, .97), (.70, .80), (.705, .60), (.69, .40), (.68, .335)); g_((-.445, 1.09), (-.45, .7), (-.44, .335)); g_((-1.18, 1.105), (-1.185, .98), (-1.10, .86), (-1.0, .72), (-.955, .55), (-.95, .335))
    for z in (-.20, -.98): s.cut(D, [(z - .085, .915), (z - .075, .905), (z + .075, .905), (z + .085, .915), (z + .085, .938), (z + .075, .948), (z - .075, .948), (z - .085, .938)], 'gap', ('paint',)); s.cut(D, [(z - .08, .914), (z + .075, .914), (z + .075, .942), (z - .08, .942)], 'paint', ('gap',))
    s.line(D, [(1.02, .80), (1.02, .92), (.86, .92), (.86, .80), (1.02, .80)], .005) if 1 else None
    # --- ends
    F, R = 'front', 'rear'; s.cut(F, [(0, .1), (.95, .1), (.95, .30), (.62, .30), (0, .30)], 'plastic', ('paint',), least=.3); s.cut(R, [(0, .1), (.95, .1), (.95, .47), (0, .47)], 'plastic', ('paint',), least=.25)
    lamp = [(.455, .772), (.47, .745), (.62, .728), (.80, .735), (.875, .765), (.885, .80), (.84, .826), (.66, .822), (.50, .80)]; s.cut(F, lamp, 'sensor', ('paint',), least=.2)
    s.cut(F, [(.50, .776), (.52, .756), (.655, .752), (.655, .79), (.52, .788)], 'head', ('sensor',), least=.1); s.cut(F, [(.675, .751), (.79, .757), (.79, .793), (.675, .791)], 'head', ('sensor',), least=.1); s.cut(F, [(.805, .755), (.862, .772), (.868, .795), (.805, .80)], 'blink', ('sensor',), least=.05); s.cut(F, [(.49, .797), (.66, .813), (.84, .815), (.84, .808), (.66, .804), (.49, .79)][::1], 'head', ('sensor',), least=.05)
    s.push(s.cut(F, [(0, .345), (.40, .345), (.46, .37), (.43, .475), (.36, .50), (0, .505)], 'gap', ('paint',)), -.035, 'plastic'); s.push(s.cut(F, [(.60, .37), (.70, .39), (.72, .53), (.655, .545), (.60, .48)], 'gap', ('paint',), least=.1), -.03, 'plastic')
    s.line(F, [(0, .655), (.46, .652), (.60, .66), (.74, .69)], .006)      # bonnet's front edge
    s.cut(R, [(0, .915), (.60, .905), (.80, .885), (.90, .87), (.90, .95), (.60, .962), (0, .957)], 'sensor', ('paint',), least=.08); s.cut(R, [(0, .925), (.60, .917), (.80, .90), (.885, .89), (.885, .938), (.60, .95), (0, .945)], 'tail', ('sensor',), least=.05); s.cut(R, [(.59, .902), (.79, .888), (.79, .934), (.59, .949)], 'blink', ('sensor', 'tail'), least=.05); s.cut(R, [(.50, .52), (.68, .52), (.68, .55), (.50, .55)], 'back', ('paint',), least=.2)
    s.line(R, curve([(0, .60), (.50, .60), (.60, .63), (.655, .74), (.675, .87)], 5), .007); s.line(R, [(.675, .96), (.66, 1.05), (.64, 1.10)], .007)
    s.cut(R, [(0, 1.135), (.52, 1.125), (.60, 1.15), (.585, 1.24), (.50, 1.445), (.46, 1.47), (0, 1.50)], 'gloss', ('paint',), least=.2); s.cut(R, [(0, 1.165), (.50, 1.155), (.565, 1.175), (.55, 1.24), (.475, 1.425), (.44, 1.445), (0, 1.47)], 'glass', ('gloss',), least=.2)
    # --- from above: windscreen, bonnet, roof
    T = 'top'; ws = [(0, 1.055), (.30, 1.005), (.52, .915), (.665, .80), (.70, .73), (.655, .42), (.565, .10), (.53, .055), (.30, .10), (0, .125)]; s.cut(T, [(0, 1.13), (.36, 1.075), (.60, .965), (.74, .83), (.745, .77), (.70, .72), (0, .72)], 'plastic', ('paint',), least=.2); s.cut(T, ws, 'gloss', ('paint', 'plastic'), least=.2); s.cut(T, [(0, 1.02), (.29, .97), (.49, .885), (.63, .775), (.655, .70), (.615, .42), (.53, .14), (.50, .105), (.30, .135), (0, .165)], 'glass', ('gloss',), least=.2)
    s.line(T, curve([(.75, .80), (.815, 1.05), (.82, 1.40), (.775, 1.70), (.70, 1.88), (.62, 1.985)], 5), .007)
    body = s.soup(); parts = [(body, 0, 0)]; add = lambda q, w=0, i=0: parts.append((q, w, i)); both = lambda q: mirrored(*q)
    # --- lining, floor, wheel houses
    add(inward(body, .028, 'lining', (-1, 1, 1.0, 2, -2.1, .72)), 0, 1)
    for z in (AX, REAR): add(both(lathe([(.445, -.36, 'gap'), (.445, .0, 'gap')], (.885, RW, z), 'x', 16, arc=(-math.pi / 2 - .1, math.pi / 2 + .1))), 0, 0); add(both(lathe([(0, 0, 'gap'), (.445, 0, 'gap')], (.53, RW, z), 'x', 14, arc=(-math.pi / 2 - .1, math.pi / 2 + .1))))
    add(cushion((-.86, .17, REAR + .44), (.86, .24, AX - .44), 'gap', 0)); add(cushion((-.54, .2, AX - .5), (.54, .5, 2.0), 'gap', 0)); add(cushion((-.54, .22, -2.12), (.54, .5, REAR + .5), 'gap', 0))
    add(join(cushion((-.80, .30, -1.9), (.80, .34, .75), 'dark', 0), both(cushion((.80, .3, -1.9), (.83, 1.045, .72), 'dark', 0)), cushion((-.78, .34, -2.02), (.78, 1.05, -1.62), 'dark', .02)), 0, 1)      # floor, doors from inside, boot
    add(join(cushion((-.80, .72, .40), (.80, 1.03, .95), 'dark', .06), cushion((-.12, .98, .43), (.16, 1.17, .46), 'lens', .01), cushion((-.13, .35, -.3), (.13, .62, .6), 'dark', .03)), 0, 1); add(steering((.38, .97, .30)), 0, 1)
    add(join(seat(.38, -.38), seat(-.38, -.38), cushion((-.66, .40, -1.32), (.66, .58, -.82), 'cloth', .05), cushion((-.66, .5, -1.46), (.66, 1.08, -1.28), 'cloth', .05, 1, -.2), *[cushion((x - .12, 1.12, -1.52), (x + .12, 1.27, -1.43), 'cloth', .03) for x in (-.4, .4)]), 0, 1); add(sitter(-.38, .56, -1.2), 'chance', 1)
    # --- mirrors with camera pods
    m = join(cushion((.955, .985, .535), (1.115, 1.115, .665), 'paint', .045, 2), cushion((.97, 1.0, .532), (1.10, 1.10, .538), 'chrome', 0), cushion((.885, .985, .57), (.98, 1.01, .64), 'gloss', .008), cushion((1.0, .945, .56), (1.07, .99, .635), 'sensor', .015)); add(both(m))
    # --- wheels
    for sg, z in ((1, AX), (-1, AX), (1, REAR), (-1, REAR)): add(road_wheel((sg * .825, RW, z), RW, .235, sg), 'wheel')
    # --- sensors: a slim mount across the roof, the dome with its drum, one small drum on each front wing, cameras
    y, z = s.at(T, 0, -.32).y, -.32; ring = lambda r, h, m: (r, h, m); plan = (1, 1.32)
    add(lathe([(.36, -.035, 'white'), (.355, .012, 'sensor'), (.33, .06, 'white'), (.29, .078, 'white'), (0, .085, 'white')], (0, y, z), 'y', 24, squash=plan))
    for dz in (.27, -.30):      # two flat bars that follow the roof
        xs = np.linspace(-.565, .565, 13); top_ = [s.at(T, abs(x), z + dz).y + .012 + .02 * max(0, 1 - abs(x) / .4) for x in xs]
        bm = bmesh.new(); rows = [[bm.verts.new((x, yy + h, z + dz + d)) for h, d in ((-.03, -.045), (.008, -.045), (.018, 0), (.008, .045), (-.03, .045))] for x, yy in zip(xs, top_)]
        for a, b in zip(rows, rows[1:]): [bm.faces.new([a[k], a[k + 1], b[k + 1], b[k]]) for k in range(4)]
        bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); add(mesh(bm, 'sensor'))
    Y = y + .08; add(lathe([(.25, 0, 'white'), (.243, .035, 'sensor'), (.225, .05, 'sensor'), (.20, .052, 'sensor'), (0, .053, 'sensor')], (0, Y, z), 'y', 28)); add(drum((0, Y + .055, z), .195, .15), 'spin'); add(lathe([(.12, -.004, 'sensor'), (.208, 0, 'white'), (.212, .02, 'white'), (.196, .055, 'white'), (.145, .085, 'white'), (.065, .099, 'white'), (0, .101, 'white')], (0, Y + .209, z), 'y', 28))
    for a in (90, 60, 120, 0, 180, 270, 240, 300): t = math.radians(a); c = np.array([math.cos(t) * .345, y + .035, z + math.sin(t) * .345 * 1.32]); add(cushion(c - [.022, .016, .022], c + [.022, .016, .022], 'lens', .006))
    for a in (80, 90, 100, 262, 270, 278): t = math.radians(a); c = np.array([math.cos(t) * .2475, Y + .018, z + math.sin(t) * .2475]); add(cushion(c - [.007, .004, .007], c + [.007, .004, .007], 'led' if a in (80, 100, 270) else 'ledgreen', 0))
    q = s.at(D, 1.86, .80); fx = q.x; c = (fx + .035, .80, 1.86)
    for sg in (1, -1):
        p = join(cushion((fx - .05, .765, 1.80), (fx + .04, .795, 1.92), 'white', .012), lathe([(.05, -.012, 'white'), (.052, .008, 'white'), (0, .008, 'white')], c, 'y', 12), lathe([(.03, .078, 'white'), (.05, .08, 'white'), (.047, .097, 'white'), (.025, .105, 'white'), (0, .106, 'white')], c, 'y', 12)); d = drum((c[0], c[1] + .01, c[2]), .042, .068)
        if sg < 0: p = tuple([(p[0] * [-1, 1, 1])[:, ::-1], (p[1] * [-1, 1, 1])[:, ::-1], p[2]]); d = tuple([(d[0] * [-1, 1, 1])[:, ::-1], (d[1] * [-1, 1, 1])[:, ::-1], d[2]])
        add(p); add(d, 'spinleft' if sg > 0 else 'spinright')
    hubs = dict(wheel=[[.825, RW, AX, RW], [-.825, RW, AX, RW], [.825, RW, REAR, RW], [-.825, RW, REAR, RW]], spin=[0, Y, z, 0, 3], spinleft=[c[0], c[1], c[2], 0, 4], spinright=[-c[0], c[1], c[2], 0, 4], chance=[-.38, .6, -1.2, 0, 5])
    return finish(parts, hubs)
def finish(parts, hubs):
    """All parts in one: soup, which moving part each triangle belongs to (1.. = place in hubs), inside or not."""
    H, names, w, ins, nw = [list(h) for h in hubs['wheel']], {}, [], [], 0
    for k, h in hubs.items():
        if k != 'wheel': names[k] = len(H) + 1; H.append(list(h))
    for q, k, i in parts:
        if k == 'wheel': nw += 1; k_ = nw
        else: k_ = names[k] if k else 0
        w.append(np.full(len(q[0]), k_)); ins.append(np.full(len(q[0]), i))
    return dict(soup=join(*[q for q, _, _ in parts]), wheel=np.concatenate(w), inside=np.concatenate(ins), hubs=H)
# ------------------------------------------------------------------ the shuttle
CF, CD, CT, CR = 4.45, -2.85, -4.17, .51      # axles: front, driven, trailing; radius
def coach_skin():
    def ring(z, w=1, low=.30, up=0): return [(1.262 * w, low, z), (1.294 * w, low + .12, z), (1.298 * w, 1.0, z), (1.298 * w, 1.62, z), (1.29 * w, 2.62, z - up), (1.272 * w, 3.06, z - up * 1.4), (1.12 * w, 3.40, z - up * 1.8), (.60 * w, 3.485, z - up * 2), (0, 3.50, z - up * 2)]
    f = ring(5.90, .955, .32, .06); f[7] = (.58, 3.42, 5.86); f[8] = (0, 3.435, 5.90); f[6] = (1.02, 3.32, 5.80); C = [f, ring(5.45, .995, .31, .02), *[ring(z) for z in (4.4, 2.2, -.4, -3.0, -4.9)], ring(-5.95, .995, .31), None]
    r = ring(-6.24, .95, .36, -.0); r[4] = (1.215, 2.62, -6.22); r[5] = (1.19, 3.0, -6.18); r[6] = (1.03, 3.27, -6.14); r[7] = (.58, 3.37, -6.13); r[8] = (0, 3.385, -6.13); C[-1] = r
    F = [[(1.02, .32, 6.16), (.7, .32, 6.29), (.35, .32, 6.35), (0, .32, 6.36)], [(1.05, .46, 6.24), (.72, .46, 6.37), (.36, .46, 6.43), (0, .46, 6.44)], [(1.05, 1.0, 6.23), (.72, 1.0, 6.37), (.36, 1.0, 6.43), (0, 1.0, 6.44)], [(1.05, 1.66, 6.20), (.72, 1.66, 6.34), (.36, 1.66, 6.41), (0, 1.66, 6.42)]]
    B = [[(1.0, .38, -6.36), (.68, .38, -6.41), (.34, .38, -6.43), (0, .38, -6.43)], [(1.0, .52, -6.39), (.68, .52, -6.44), (.34, .52, -6.46), (0, .52, -6.46)], [(1.0, 1.0, -6.38), (.68, 1.0, -6.43), (.34, 1.0, -6.45), (0, 1.0, -6.45)], [(1.0, 1.62, -6.36), (.68, 1.62, -6.41), (.34, 1.62, -6.42), (0, 1.62, -6.43)]]
    V, Q = shell(C, F, B); return Skin(V, Q, (), 3)
def coach_half(door):
    """One side with half the front and the rear; door: the side towards the kerb. Returns the skin and the faces of the door."""
    s = coach_skin(); D, F, R, T, pi = 'side', 'front', 'rear', 'top', math.pi; leaf = None
    s.cut(D, [(-6.6, .2), (6.6, .2), (6.6, .47), (-6.6, .47)], 'plastic'); 
    for z in (CF, CD, CT): s.cut(D, [(z - .665, .2), *arc(z, CR + .02, .665, pi, 0, 24), (z + .665, .2)], 'plastic'); s.drop(s.cut(D, [(z - .615, .1), *arc(z, CR + .02, .615, pi, 0, 24), (z + .615, .1)]))
    # windows: one dark band from the driver to the rear, joints between the panes
    front = 4.86; s.cut(D, [(front, 1.70), (front, 2.93), (front - .05, 2.985), (-5.62, 2.985), (-5.70, 2.95), (-5.84, 1.92), (-5.80, 1.80), (-5.62, 1.70)], 'gloss', ('paint',)); s.cut(D, [(front - .04, 1.76), (front - .04, 2.94), (-5.64, 2.94), (-5.78, 1.92), (-5.62, 1.76)], 'tinted', ('gloss',))
    for z in np.linspace(front - 1.62, -4.35, 6): s.line(D, [(z, 1.7), (z, 2.985)], .03, 'gap', ('tinted', 'gloss'))
    # luggage doors, flaps, marker lamps
    for a, b in ((3.72, 2.42), (2.42, 1.12), (1.12, -.18), (-.18, -1.48), (-1.48, -2.10)): s.line(D, [(a, .47), (a, 1.50), (b, 1.50), (b, .47)], .012)
    for z in (3.07, 1.77, .47, -.83): s.cut(D, [(z - .09, .60), (z + .09, .60), (z + .09, .65), (z - .09, .65)], 'gap', ('paint',))
    s.line(D, [(-4.95, .47), (-4.95, 1.55), (-6.05, 1.55)], .012)
    for k in range(7): s.cut(D, [(-5.92, .93 + k * .075), (-5.12, .93 + k * .075), (-5.12, .965 + k * .075), (-5.92, .965 + k * .075)], 'gap', ('paint',))
    for z in (3.4, .8, -1.8, -5.45): s.cut(D, [(z - .055, .505), (z + .055, .505), (z + .055, .54), (z - .055, .54)], 'blink', ('paint',))
    s.line(D, [(5.02, 3.03), (-5.9, 3.03)], .010)
    if door:
        edge = [(5.05, .37), (5.88, .37), (5.88, 2.70), (5.83, 2.77), (5.10, 2.77), (5.05, 2.72)]; big = [(5.03, .30), (5.90, .30), (5.90, 2.72), (5.84, 2.79), (5.09, 2.79), (5.03, 2.73)]; s.cut(D, big, 'gap', ('paint', 'plastic'), least=.05); leaf = s.cut(D, edge, 'gloss', ('gap',), least=.05); s.cut(D, [(5.13, 1.12), (5.79, 1.12), (5.79, 2.62), (5.75, 2.66), (5.18, 2.66), (5.13, 2.62)], 'glass', ('gloss',), least=.05); s.cut(D, [(5.13, .50), (5.79, .50), (5.79, 1.02), (5.13, 1.02)], 'glass', ('gloss',), least=.05); lx = NAMES.index('gap'); leaf = [f for f in s.bm.faces if 5.05 <= f.calc_center_median().z <= 5.88 and .37 <= f.calc_center_median().y <= 2.77 and f.calc_center_median().x > 1 and f.material_index in (NAMES.index('gloss'), NAMES.index('glass'))]
    else: s.cut(D, [(4.98, 1.42), (5.74, 1.42), (5.86, 1.50), (5.80, 2.72), (5.74, 2.78), (5.03, 2.78), (4.98, 2.73)], 'gloss', ('paint',), least=.05); s.cut(D, [(5.03, 1.47), (5.72, 1.47), (5.81, 1.53), (5.75, 2.69), (5.70, 2.73), (5.08, 2.73), (5.03, 2.69)], 'glass', ('gloss',), least=.05); s.line(D, [(5.40, 1.42), (5.40, 2.78)], .025, 'gap', ('glass', 'gloss'))
    # front: windscreen in a black surround, lamps, bumper
    s.cut(F, [(0, .1), (1.3, .1), (1.3, .44), (0, .44)], 'plastic', ('paint',), least=.2); s.cut(F, [(0, 1.20), (.90, 1.20), (1.13, 1.30), (1.17, 1.5), (1.155, 2.70), (1.05, 3.05), (.75, 3.14), (0, 3.17)], 'gloss', ('paint',), least=.22); s.cut(F, [(.018, 1.33), (.86, 1.33), (1.06, 1.40), (1.105, 1.55), (1.09, 2.62), (1.0, 2.90), (.70, 2.99), (.018, 3.01)], 'glass', ('gloss',), least=.22)
    lamp = [(.66, .66), (.74, .60), (1.06, .62), (1.15, .68), (1.17, .90), (1.10, .97), (.86, .93), (.68, .80)]; s.cut(F, lamp, 'sensor', ('paint',), least=.1)
    for x, r in ((.80, .068), (.965, .068)): s.cut(F, [(x + math.cos(a) * r, .755 + math.sin(a) * r) for a in np.linspace(0, 2 * pi, 14)[:-1]], 'head', ('sensor',), least=.1)
    s.cut(F, [(1.06, .70), (1.135, .72), (1.145, .88), (1.07, .86)], 'blink', ('sensor',), least=.05); s.cut(F, [(0, .53), (.52, .53), (.58, .60), (.56, .70), (0, .70)], 'gap', ('paint',), least=.2); s.line(F, [(0, 1.08), (1.02, 1.08), (1.17, 1.14)], .010); s.line(F, [(0, .615), (.57, .615)], .018, 'steel', ('gap',))
    for x in (.42, .98): s.cut(F, [(x - .05, 3.21), (x + .05, 3.21), (x + .05, 3.235), (x - .05, 3.235)], 'blink', ('paint',), least=.1)
    # rear: dark window, engine door with slats, lamps
    s.cut(R, [(0, .1), (1.3, .1), (1.3, .50), (0, .50)], 'plastic', ('paint',), least=.2); s.cut(R, [(0, 2.02), (.94, 2.02), (1.02, 2.10), (.98, 2.86), (.90, 2.94), (0, 2.96)], 'gloss', ('paint',), least=.2); s.cut(R, [(0, 2.07), (.92, 2.07), (.97, 2.13), (.93, 2.83), (.87, 2.89), (0, 2.91)], 'tinted', ('gloss',), least=.2)
    s.line(R, [(0, .62), (.86, .62), (.86, 1.90), (0, 1.90)], .012)
    for k in range(6): s.cut(R, [(0, 1.27 + k * .085), (.74, 1.27 + k * .085), (.74, 1.31 + k * .085), (0, 1.31 + k * .085)], 'gap', ('paint',), least=.2)
    for k, m in enumerate(('blink', 'tail', 'tail', 'back')): c = 1.52 - k * .185; s.cut(R, [(1.03 + math.cos(a) * .078, c + math.sin(a) * .078) for a in np.linspace(0, 2 * pi, 13)[:-1]], m, ('paint',), least=.08)
    s.cut(R, [(.98, 3.02), (1.08, 3.0), (1.08, 3.05), (.98, 3.07)], 'tail', ('paint',), least=.05); s.cut(R, [(0, 3.05), (.22, 3.05), (.22, 3.08), (0, 3.08)], 'tail', ('paint',), least=.05)
    # roof hatches
    for z in (2.6, -2.2): s.line(T, [(0, z + .4), (.36, z + .4), (.36, z - .4), (0, z - .4)], .015, 'gap', ('paint',))
    return s, leaf
def big_wheel(at, r, sg, dual=False, n=28):
    """Tyre and a polished disc; the outer wheel of a pair lies deep."""
    x, y, z = at; o = .145; q = r * .56; d = -.11 if dual else .03; T = lathe([(q, -o, 'tyre'), (r * .95, -o, 'tyre'), (r, -o * .75, 'tyre'), (r, o * .75, 'tyre'), (r * .955, o, 'tyre'), (r * .72, o * 1.03, 'tyre'), (q * 1.01, o * .9, 'tyre'), (q, o * .8, 'rim'), (q * .93, o * .74, 'rim'), (q * .9, o + d - .08, 'rim'), (q * .62, o + d - .035, 'rim'), (r * .2, o + d - .03, 'rim'), (r * .19, o + d + .035, 'rim'), (r * .1, o + d + .05, 'rim'), (0, o + d + .05, 'rim')], (0, 0, 0), 'x', n); parts = [T]
    for k in range(10): a = 2 * math.pi * k / 10; c = np.array([o + d - .045, math.cos(a) * q * .755, math.sin(a) * q * .755]); parts.append(lathe([(0, .002, 'gap'), (.027, 0, 'gap')], c + [.014, 0, 0], 'x', 6))
    P, N, M = join(*parts)
    if sg < 0: P, N = (P * [-1, 1, 1])[:, ::-1], (N * [-1, 1, 1])[:, ::-1]
    return P + [x, y, z], N, M
def flip(q): return (q[0] * [-1, 1, 1])[:, ::-1], (q[1] * [-1, 1, 1])[:, ::-1], q[2]
def coach():
    parts = []; add = lambda q, w=0, i=0: parts.append((q, w, i)); both = lambda q: mirrored(*q); L, _ = coach_half(False); left = L.soup(mirror=False); S, leaf = coach_half(True); g = [f for f in leaf if f.is_valid]
    # the leaf of the door leaves the skin and becomes a part of its own, seen from both sides
    P = np.array([[v.co[:] for v in t] for f in g for t in ([f.verts[0], f.verts[k], f.verts[k + 1]] for k in range(1, len(f.verts) - 1))]); N = np.array([[S.normal(v.co)[:] for v in t] for f in g for t in ([f.verts[0], f.verts[k], f.verts[k + 1]] for k in range(1, len(f.verts) - 1))]); M = np.array([f.material_index for f in g for k in range(1, len(f.verts) - 1)]); S.drop(g); frame = M == NAMES.index('gloss'); door = flip((P, N, M)); back = (door[0][frame][:, ::-1] + [.035, 0, 0], -door[1][frame][:, ::-1], np.full(frame.sum(), NAMES.index('plastic'))); add(join(door, back, tube([(-1.21, .95, 5.72), (-1.21, 1.75, 5.72)], .015, 'steel', 5)), 'door')
    right = flip(S.soup(mirror=False)); body = join(left, right); add(body)
    # doorway: three steps up to the floor, walls, rails, a lamp over it
    F = 1.24
    for k in range(3): y = .40 + k * .28; a = -1.24 + k * .24; add(cushion((a, y - .06, 5.02), (-.42, y, 5.92), 'floor', 0), 0, 1); add(cushion((a, y - .28 if k else y - .1, 5.02), (a + .012, y - .004, 5.92), 'dark', 0), 0, 1); add(cushion((a - .004, y - .035, 5.03), (a + .03, y + .003, 5.91), 'yellow', 0), 0, 1)
    add(join(cushion((-1.25, .36, 4.98), (-.40, F + .9, 5.02), 'lining', 0), cushion((-1.22, .36, 5.92), (-.45, 1.3, 5.95), 'dark', 0), cushion((-.44, .36, 5.0), (-.40, F, 5.95), 'dark', 0)), 0, 1); add(cushion((-1.1, 2.80, 5.1), (-.7, 2.83, 5.8), 'room', 0), 0, 1); add(join(tube([(-1.17, .9, 5.08), (-1.0, 1.75, 5.08), (-.55, 2.1, 5.08)], .016, 'yellow', 5), tube([(-1.1, .85, 5.88), (-.8, 1.5, 5.88)], .016, 'yellow', 5)), 0, 1)
    # saloon: floor, ceiling with lamps, racks, seats, driver and a few people
    add(join(cushion((-1.22, F - .05, -5.9), (1.22, F, 5.0), 'floor', 0), cushion((-.40, F - .05, 5.0), (1.1, F - .02, 5.9), 'floor', 0), cushion((-.95, 3.21, -5.85), (.95, 3.24, 5.45), 'lining', 0), *[both(cushion((.94, 3.0, -5.85), (1.17, 3.215, 5.0), 'lining', 0))], *[both(cushion((1.235, F, a), (1.245, 1.80, b), 'lining', 0)) for a, b in ((-5.7, 4.9),)], cushion((-1.12, F, -5.98), (1.12, 3.15, -5.95), 'lining', 0)), 0, 1)
    add(both(join(cushion((.72, 2.80, -5.6), (1.18, 2.98, 4.7), 'lining', 0), cushion((.60, 2.86, -5.6), (.715, 2.90, 4.7), 'room', 0))), 0, 1); add(cushion((-.12, 3.19, -5.8), (.12, 3.215, 4.6), 'room', 0), 0, 1)
    for k in range(12):
        z = 4.05 - k * .82
        for sg in (1, -1): add(join(cushion((sg * .74 - .45, F + .38, z - .02), (sg * .74 + .45, F + .50, z + .42), 'cloth', 0), cushion((sg * .74 - .45, F + .42, z - .16), (sg * .74 + .45, F + 1.12, z - .04), 'cloth', .05, 1, -.16)), 0, 1)
    for k, x in ((0, -.95), (1, .52), (2, .95), (4, -.5), (5, .95), (7, -.95), (8, .5), (10, .95)): z = 4.05 - k * .82; add(join(cushion((x - .2, F + .5, z - .02), (x + .2, F + 1.02, z + .2), 'person', .07), cushion((x - .085, F + 1.06, z), (x + .085, F + 1.31, z + .19), 'skin' if k % 3 else 'person', .06)), 0, 1)
    add(join(cushion((-.60, F - .02, 5.76), (.96, F + .30, 6.10), 'dark', .06), seat(.72, 4.98, F - .06, .5, 'cloth'), sitter(.72, F + .1, 5.14)), 0, 1); add(steering((.72, F + .56, 5.66), .9, .22), 0, 1); add(cushion((.12, F, 4.86), (1.2, F + 1.0, 4.90), 'dark', 0), 0, 1)
    # number of the line, small, behind the windscreen on the kerb side
    X, Y, Z = -.72, 2.80, 0; w, h = .17, .085; zz = [L.at('front', abs(X) + d, Y + e).z - .03 for d, e in ((-w, -h), (w, -h), (w, h), (-w, h))]; q = np.array([[X + w, Y - h, zz[0]], [X - w, Y - h, zz[1]], [X - w, Y + h, zz[2]], [X + w, Y + h, zz[3]]]); add((np.array([[q[0], q[2], q[1]], [q[0], q[3], q[2]]]) if np.cross(q[2] - q[0], q[1] - q[0])[2] > 0 else np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]), np.tile([0, 0, 1.], (2, 3, 1)), np.full(2, NAMES.index('sign'))), 0, 1); add(cushion((X - w - .03, Y - h - .03, min(zz) - .09), (X + w + .03, Y + h + .03, min(zz) - .02), 'gap', 0), 0, 1)
    # underneath and wheel houses
    add(cushion((-1.2, .36, -2.1), (1.2, .42, 3.72), 'gap', 0)); add(cushion((-.72, .36, -6.2), (.72, .46, 6.0), 'gap', 0)); add(cushion((-1.2, .40, -6.2), (1.2, .46, -4.9), 'gap', 0)); add(cushion((-.38, .36, 4.98), (1.2, .42, 5.95), 'gap', 0))
    for z in (CF, CD, CT): add(both(lathe([(.64, -.55, 'gap'), (.64, 0, 'gap')], (1.27, CR + .02, z), 'x', 14, arc=(-math.pi / 2 - .1, math.pi / 2 + .1)))); add(both(lathe([(0, 0, 'gap'), (.64, 0, 'gap')], (.72, CR + .02, z), 'x', 14, arc=(-math.pi / 2 - .1, math.pi / 2 + .1))))
    # mirrors on arms from the roof's corners, wipers, cooling on the roof
    m = join(tube([(1.02, 3.24, 5.80), (1.13, 3.26, 6.28), (1.25, 3.12, 6.52), (1.30, 2.86, 6.56)], .032, 'plastic', 6), cushion((1.18, 2.30, 6.47), (1.44, 2.88, 6.62), 'plastic', .05, 2), cushion((1.205, 2.34, 6.463), (1.415, 2.84, 6.468), 'chrome', 0)); add(both(m))
    for x0, x1 in ((.12, .82), (-.90, -.20)): z = lambda x, y: L.at('front', max(abs(x), .001), y).z + .025; add(tube([(x0, 1.26, z(x0, 1.26)), ((x0 + x1) / 2, 1.34, z((x0 + x1) / 2, 1.34)), (x1, 1.40, z(x1, 1.40))], .012, 'gap', 4)); add(tube([(x0 - .1 + .3, 1.36, z(x0 + .2, 1.36)), (x1, 1.44, z(x1, 1.44))], .010, 'gap', 4))
    add(cushion((-.82, 3.44, -1.4), (.82, 3.60, .7), 'paint', .07, 2)); add(cushion((-.55, 3.595, -1.1), (.55, 3.605, .4), 'gap', 0))
    for sg in (1, -1):
        for z in (CF, CD, CT): pass
    order = [(1, CF), (-1, CF), (1, CD), (-1, CD), (1, CT), (-1, CT)]
    for sg, z in order: add(big_wheel((sg * 1.135, CR, z), CR, sg, z == CD), 'wheel')
    return finish(parts, dict(wheel=[[sg * 1.135, CR, z, CR] for sg, z in order], door=[-1.25, 1.5, 5.46, 0, 8]))
# ------------------------------------------------------------------ the city bus: low floor, two doors, a rack for bicycles in front
BF, BR, BW = 3.35, -3.267, .4756; BD = ((3.97, 4.96), (-2.34, -1.14))      # axles and wheels as the old body had them; doors (z from, to)
def bus_skin():
    def ring(z, w=1, low=.27): return [(1.25 * w, low, z), (1.278 * w, low + .10, z), (1.28 * w, .95, z), (1.28 * w, 1.5, z), (1.275 * w, 2.35, z), (1.262 * w, 2.72, z), (1.15 * w, 2.99, z), (.62 * w, 3.045, z), (0, 3.055, z)]
    f = ring(5.10, .965, .29); f[4] = (1.20, 2.35, 5.05); f[5] = (1.17, 2.72, 5.0); f[6] = (1.05, 2.955, 4.97); f[7] = (.58, 3.0, 5.02); f[8] = (0, 3.01, 5.04); r = ring(-5.24, .97, .32); C = [f, ring(4.72, .998), ring(3.6), ring(1.5), ring(-1.2), ring(-3.6), ring(-4.85, .999), r]
    F = [[(1.0, .29, 5.28), (.68, .29, 5.37), (.34, .29, 5.41), (0, .29, 5.42)], [(1.04, .40, 5.33), (.70, .40, 5.42), (.35, .40, 5.46), (0, .40, 5.47)], [(1.04, .95, 5.32), (.70, .95, 5.41), (.35, .95, 5.45), (0, .95, 5.46)], [(1.03, 1.5, 5.28), (.70, 1.5, 5.37), (.35, 1.5, 5.41), (0, 1.5, 5.42)]]
    B = [[(1.0, .34, -5.36), (.68, .34, -5.41), (.34, .34, -5.43), (0, .34, -5.43)], [(1.04, .46, -5.39), (.70, .46, -5.45), (.35, .46, -5.47), (0, .46, -5.47)], [(1.04, .95, -5.39), (.70, .95, -5.44), (.35, .95, -5.46), (0, .95, -5.46)], [(1.03, 1.5, -5.38), (.70, 1.5, -5.43), (.35, 1.5, -5.45), (0, 1.5, -5.45)]]
    V, Q = shell(C, F, B); return Skin(V, Q, (), 3)
def leaf_of(s, z0, z1, y0, y1):
    """Takes the leaf of a door out of the right half's skin: glass in a black frame, with a back to it."""
    s.cut('side', [(z0, y0), (z1, y0), (z1, y1), (z0, y1)], 'gloss', ('gap',), least=.05); s.cut('side', [(z0 + .05, y0 + .10), (z1 - .05, y0 + .10), (z1 - .05, y1 - .06), (z0 + .05, y1 - .06)], 'glass', ('gloss',), least=.05); in_ = lambda f, c: z0 < c.z < z1 and y0 < c.y < y1 and c.x > 1; g = [f for f in s.bm.faces if in_(f, f.calc_center_median())]
    T = [(t, f.material_index) for f in g for t in ([f.verts[0], f.verts[k], f.verts[k + 1]] for k in range(1, len(f.verts) - 1))]; P = np.array([[v.co[:] for v in t] for t, _ in T]); N = np.array([[s.normal(v.co)[:] for v in t] for t, _ in T]); M = np.array([m for _, m in T]); s.drop(g); q = flip((P, N, M)); fr = M == NAMES.index('gloss'); x = -float(P[..., 0].mean()) + .045
    return join(q, (q[0][fr][:, ::-1] + [.03, 0, 0], -q[1][fr][:, ::-1], np.full(fr.sum(), NAMES.index('plastic'))), tube([(x, y0 + .55, (z0 + z1) / 2), (x, y0 + 1.25, (z0 + z1) / 2)], .014, 'yellow', 5))
def bus_half(door):
    s = bus_skin(); D, F, R, T, pi = 'side', 'front', 'rear', 'top', math.pi; leaves = []
    s.cut(D, [(-5.6, .93), (5.6, .93), (5.6, 1.28), (-5.6, 1.28)], 'band'); s.cut(D, [(-5.6, .2), (5.6, .2), (5.6, .40), (-5.6, .40)], 'plastic', ('paint',))
    for z in (BF, BR): s.cut(D, [(z - .60, .2), *arc(z, BW + .02, .60, pi, 0, 22), (z + .60, .2)], 'plastic', ('paint', 'band')); s.drop(s.cut(D, [(z - .56, .1), *arc(z, BW + .02, .56, pi, 0, 22), (z + .56, .1)]))
    def windows(a, b, n):
        s.cut(D, [(a, 1.42), (b, 1.42), (b, 2.58), (a, 2.58)], 'gloss', ('paint',)); w = (b - a) / n
        for k in range(n): u, v = a + k * w + .035, a + (k + 1) * w - .035; s.cut(D, [(u, 1.47), (v, 1.47), (v, 2.53), (u, 2.53)], 'window', ('gloss',)); s.cut(D, [(u, 2.19), (v, 2.19), (v, 2.215), (u, 2.215)], 'gloss', ('window',))
    if door:
        windows(-.98, 3.82, 4); windows(-5.0, -2.50, 2)
        for z0, z1 in BD: s.cut(D, [(z0 - .03, .22), (z1 + .03, .22), (z1 + .03, 2.52), (z0 - .03, 2.52)], 'gap', ('paint', 'plastic', 'band', 'gloss'), least=.05); m = (z0 + z1) / 2; leaves += [(leaf_of(s, z0, m - .006, .34, 2.48), z0, 6), (leaf_of(s, m + .006, z1, .34, 2.48), z1, 7)]
        s.cut(D, [(2.62, 2.64), (3.62, 2.64), (3.62, 2.86), (2.62, 2.86)], 'gloss', ('paint',))
    else: windows(-5.0, 3.82, 7); s.cut(D, [(3.95, 1.36), (4.98, 1.36), (4.98, 2.58), (3.95, 2.58)], 'gloss', ('paint',), least=.05); s.cut(D, [(4.0, 1.41), (4.92, 1.41), (4.92, 2.53), (4.0, 2.53)], 'glass', ('gloss',), least=.05); s.line(D, [(4.45, 1.38), (4.45, 2.56)], .025, 'gap', ('glass', 'gloss'))
    for z in ((2.3, .9, -.5) if not door else (2.3, .9, -.5)): s.line(D, [(z, .40), (z, .93)], .010)
    s.line(D, [(-4.05, .40), (-4.05, 1.36), (-5.15, 1.36), (-5.15, .40)], .012, 'gap', ('paint', 'band'))
    for k in range(6): s.cut(D, [(-5.02, .52 + k * .06), (-4.2, .52 + k * .06), (-4.2, .55 + k * .06), (-5.02, .55 + k * .06)], 'gap', ('paint',))
    for z in (2.55, .3, -4.1): s.cut(D, [(z - .055, .43), (z + .055, .43), (z + .055, .465), (z - .055, .465)], 'blink', ('paint',))
    s.line(D, [(5.0, 2.66), (-5.2, 2.66)], .008) if not door else None
    # front: black mask with windscreen and the sign over it, lamps, bumper
    s.cut(F, [(0, .1), (1.3, .1), (1.3, .50), (0, .50)], 'plastic', ('paint',), least=.2); s.cut(F, [(0, .93), (1.3, .93), (1.3, 1.28), (0, 1.28)], 'band', ('paint',), least=.12); s.cut(F, [(0, 1.28), (1.04, 1.28), (1.12, 1.35), (1.12, 2.62), (1.04, 2.82), (0, 2.90)], 'gloss', ('paint',), least=.2); s.cut(F, [(.015, 1.34), (1.0, 1.34), (1.06, 1.40), (1.06, 2.36), (1.0, 2.42), (.015, 2.44)], 'glass', ('gloss',), least=.2)
    s.cut(F, [(.70, .62), (1.12, .62), (1.16, .68), (1.14, .84), (1.08, .88), (.74, .88), (.68, .82)], 'sensor', ('paint',), least=.08)
    for x in (.80, .965): s.cut(F, [(x + math.cos(a) * .068, .75 + math.sin(a) * .068) for a in np.linspace(0, 2 * pi, 14)[:-1]], 'head', ('sensor',), least=.08)
    s.cut(F, [(1.05, .66), (1.12, .68), (1.115, .83), (1.05, .84)], 'blink', ('sensor',), least=.03)
    for x in (.0, .32, .9): s.cut(F, [(max(0, x - .045), 2.935), (x + .045, 2.935), (x + .045, 2.955), (max(0, x - .045), 2.955)], 'blink', ('paint',), least=.05)
    # rear
    s.cut(R, [(0, .1), (1.3, .1), (1.3, .52), (0, .52)], 'plastic', ('paint',), least=.2); s.cut(R, [(0, .93), (1.3, .93), (1.3, 1.28), (0, 1.28)], 'band', ('paint',), least=.12); s.cut(R, [(0, 1.92), (.96, 1.92), (1.0, 1.97), (1.0, 2.62), (.95, 2.68), (0, 2.70)], 'gloss', ('paint',), least=.2); s.line(R, [(0, .58), (.88, .58), (.88, 1.82), (0, 1.82)], .012, 'gap', ('paint', 'band'))
    for k in range(5): s.cut(R, [(0, 1.38 + k * .08), (.78, 1.38 + k * .08), (.78, 1.42 + k * .08), (0, 1.42 + k * .08)], 'gap', ('paint',), least=.2)
    for k, m in enumerate(('blink', 'tail', 'tail', 'back')): c = 1.78 - k * .17 if k < 1 else 1.72 - k * .16; s.cut(R, [(1.05 + math.cos(a) * .068, c + math.sin(a) * .068) for a in np.linspace(0, 2 * pi, 13)[:-1]], m, ('paint', 'band'), least=.05)
    s.cut(R, [(0, 2.80), (.16, 2.80), (.16, 2.83), (0, 2.83)], 'tail', ('paint',), least=.05)
    return s, leaves
def number(x, y, z, w, h, axis=1, top=None):
    """Two lit figures; axis 1: read from the front, -1: from behind, 0: from the kerb."""
    t = z if top is None else top      # z (from the kerb: x) of its upper edge
    if axis: q = [[x - w * axis, y - h, z], [x + w * axis, y - h, z], [x + w * axis, y + h, t], [x - w * axis, y + h, t]]; n = [0, 0, float(axis)]
    else: q = [[z, y - h, x - w], [z, y - h, x + w], [t, y + h, x + w], [t, y + h, x - w]]; n = [-1., 0, 0]
    q = np.array(q); return np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]), np.tile(n, (2, 3, 1)).astype(float), np.full(2, NAMES.index('sign'))
def bus():
    parts = []; add = lambda q, w=0, i=0: parts.append((q, w, i)); both = lambda q: mirrored(*q); L, _ = bus_half(False); S, leaves = bus_half(True); add(join(L.soup(mirror=False), flip(S.soup(mirror=False)))); hubs = {}
    for k, (q, z, t) in enumerate(leaves): add(q, f'leaf{k}'); hubs[f'leaf{k}'] = [-1.24, 1.4, z, 0, t]
    # inside: low floor to behind the second door, then a step up; walls, ceiling, lamps
    A, H = .36, .78; add(join(cushion((-1.22, A - .05, -2.55), (1.2, A, 4.6), 'floor', 0), cushion((-1.15, A - .05, 4.6), (1.1, A, 5.02), 'floor', 0), cushion((-1.2, A, -4.95), (1.2, H, -2.55), 'floor', 0), cushion((-1.0, 2.84, -4.95), (1.0, 2.87, 4.75), 'lining', 0), cushion((-1.12, H, -5.0), (1.12, 2.78, -4.96), 'lining', 0), cushion((1.21, A, -4.9), (1.225, 1.44, 3.95), 'lining', 0), *[cushion((-1.225, A, a), (-1.21, 1.44, b), 'lining', 0) for a, b in ((-4.9, -2.42), (-1.06, 3.9))]), 0, 1)
    add(both(join(cushion((.74, 2.60, -4.9), (1.15, 2.83, 3.8), 'lining', .03), cushion((.50, 2.815, -4.9), (.71, 2.838, 4.0), 'room', 0))), 0, 1)
    for z in (BF, BR): add(both(cushion((.62, A, z - .62), (1.22, 1.12, z + .62), 'lining', .04)), 0, 1)
    for z0, z1 in BD: add(cushion((-1.23, .31, z0 + .02), (-1.17, A + .012, min(z1 - .02, 4.86)), 'yellow', 0), 0, 1); add(cushion((-1.02, 2.49, z0 + .1), (-.8, 2.52, z1 - .22), 'room', 0), 0, 1)
    # seats: along the wall in front, pairs further back; poles and rails
    pair = lambda x, z, y: join(cushion((x - .44, y + .36, z - .02), (x + .44, y + .46, z + .42), 'seat', 0), cushion((x - .44, y + .42, z - .10), (x + .44, y + .98, z - .02), 'seat', .03, 1, -.1), cushion((x - .3, y, z + .1), (x + .3, y + .36, z + .3), 'gap', 0))
    for z in (2.0, 1.15, .3, -.55, -1.4, -2.2): add(pair(.74, z, A), 0, 1)
    for z in (2.0, 1.15, .3, -.55): add(pair(-.74, z, A), 0, 1)
    for z in (-3.3, -4.1, -4.9): add(both(pair(.74, z, H)), 0, 1)
    for x, z in ((-.34, 3.75), (.34, 2.5), (-.34, 1.55), (.34, .7), (-.34, -.1), (-.62, -1.02), (-.62, -2.46), (.34, -1.8)): add(tube([(x, A, z), (x, 2.86, z)], .017, 'yellow', 5), 0, 1)
    add(both(tube([(.36, 2.05, -5.0), (.36, 2.05, 3.7)], .015, 'yellow', 4)), 0, 1)
    # driver behind a low wall, and passengers who sit and stand
    add(join(cushion((-.30, .62, 4.98), (.94, 1.18, 5.18), 'dark', .06), cushion((1.0, A, 4.0), (1.17, 1.3, 4.7), 'dark', 0), seat(.62, 4.18, .52, .5, 'cloth'), sitter(.62, .74, 4.34), cushion((.10, A, 3.94), (1.2, 1.55, 3.98), 'dark', 0)), 0, 1); add(steering((.62, 1.18, 4.82), .9, .22, 'gap'), 0, 1)
    def head(x, y, z, a='person', b='skin'): add(join(cushion((x - .21, y, z - .11), (x + .21, y + .56, z + .13), a, .07), cushion((x - .085, y + .6, z - .08), (x + .085, y + .84, z + .11), b, .06)), 0, 1)
    for x, z, y, a in ((.95, 2.12, A, 'person'), (.52, .42, A, 'coat'), (-.95, 1.28, A, 'seat'), (-.92, -.42, A, 'person'), (.95, -2.08, A, 'coat'), (-.52, -3.2, H, 'person'), (.92, -4.0, H, 'coat')): head(x, y + .46, z, a)
    for x, z, a in ((-.1, 2.85, 'coat'), (.12, -.95, 'person')): add(join(cushion((x - .15, A, z - .09), (x + .15, A + .86, z + .09), 'gap', .05), cushion((x - .21, A + .82, z - .12), (x + .21, A + 1.45, z + .12), a, .07), cushion((x - .085, A + 1.49, z - .09), (x + .085, A + 1.73, z + .1), 'skin', .06)), 0, 1)
    # signs, underside, wheels, mirrors, wipers, roof, rack
    zf = lambda y: L.at('front', .02, y).z + .012; add(number(0, 2.66, zf(2.55), .23, .11, 1, zf(2.77))); zr = lambda y: L.at('rear', .02, y).z - .01; add(number(0, 2.45, zr(2.35), .19, .10, -1, zr(2.55))); xs = lambda y: -L.at('side', 3.12, y).x - .008; add(number(3.12, 2.75, xs(2.665), .19, .085, 0, xs(2.835)))
    add(cushion((-1.2, .27, BR + .58), (1.2, .33, BF - .58), 'gap', 0)); add(cushion((-.70, .27, -5.2), (.70, .40, 5.1), 'gap', 0)); add(cushion((-1.2, .32, -5.2), (1.2, .40, BR - .58), 'gap', 0)); add(cushion((-1.15, .29, BF + .58), (1.15, .33, 5.05), 'gap', 0))
    for z in (BF, BR): add(both(lathe([(.585, -.55, 'gap'), (.585, 0, 'gap')], (1.25, BW + .02, z), 'x', 14, arc=(-math.pi / 2 - .1, math.pi / 2 + .1)))); add(both(lathe([(0, 0, 'gap'), (.585, 0, 'gap')], (.70, BW + .02, z), 'x', 14, arc=(-math.pi / 2 - .1, math.pi / 2 + .1))))
    order = [(1, BF), (-1, BF), (1, BR), (-1, BR)]; [add(big_wheel((sg * 1.105, BW, z), BW, sg, z == BR), 'wheel') for sg, z in order]
    add(both(join(tube([(1.10, 2.62, 5.12), (1.24, 2.60, 5.38), (1.33, 2.42, 5.44)], .022, 'plastic', 5), cushion((1.21, 1.98, 5.38), (1.42, 2.44, 5.48), 'plastic', .04), cushion((1.23, 2.01, 5.372), (1.40, 2.41, 5.378), 'chrome', 0))))
    for x0, x1 in ((.10, .72), (-.78, -.16)): zz = lambda x, y: L.at('front', max(abs(x), .001), y).z + .02; add(tube([(x0, 1.30, zz(x0, 1.30)), (x1, 1.43, zz(x1, 1.43))], .012, 'gap', 4))
    add(cushion((-.95, 3.0, -4.6), (.95, 3.25, 1.7), 'paint', .09, 2)); add(join(*[cushion((-.7, 3.245, z), (.7, 3.256, z + .5), 'gap', 0) for z in (-4.0, -2.9, .5)])); add(cushion((-.4, 3.03, 2.7), (.4, 3.11, 3.5), 'white', .04))
    z = 5.50; r = lambda *p: add(tube(p, .014, 'steel', 4)); r((-.78, .50, z - .02), (-.78, 1.06, z + .10), (.78, 1.06, z + .10), (.78, .50, z - .02)); r((-.70, .62, z + .04), (.70, .62, z + .04)); r((-.70, .84, z + .09), (.70, .84, z + .09))
    for x in (-.45, .45): r((x, .56, z), (x, 1.05, z + .12)); r((x - .14, .72, z + .10), (x, .90, z + .15), (x + .14, .72, z + .10))
    return finish(parts, dict(wheel=[[sg * 1.105, BW, z, BW] for sg, z in order], **hubs))
def show(soup, name, out, size=(1100, 640), views=((35, 12), (215, 14), (90, 4), (0, 6)), alone=True):
    P, N, M = soup; sc = bpy.context.scene; o = [q for q in bpy.data.objects]; [bpy.data.objects.remove(q) for q in o]; conv = lambda a: a.reshape(-1, 3)[:, [0, 2, 1]] * [-1, 1, 1]      # (x left, y up, z forward) -> Blender z up
    me = bpy.data.meshes.new(name); v = conv(P) * [1, -1, 1]; me.from_pydata(v.tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist()); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); used = sorted(set(M.tolist()))
    for k in used:
        part, sw, ro, mt = MAT[NAMES[k]]; m = bpy.data.materials.new(NAMES[k]); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = (.9, .9, .88) if sw == 'paint' else sw; b.inputs['Base Color'].default_value = (*[u ** 2.2 for u in c], 1); b.inputs['Roughness'].default_value = ro; b.inputs['Metallic'].default_value = mt
        if part == 'glass': b.inputs['Alpha'].default_value = .62
        if part == 'paint': b.inputs['Coat Weight'].default_value = 1
        if part in ('led', 'head', 'sign'): b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = .6
        me.materials.append(m)
    me.polygons.foreach_set('material_index', [used.index(k) for k in M.tolist()]); me.normals_split_custom_set((conv(N) * [1, -1, 1]).tolist()); me.update()
    g = bpy.data.objects.new('g', bpy.data.meshes.new('g')); g.data.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); sc.collection.objects.link(g); m = bpy.data.materials.new('road'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.08, .08, .08, 1); g.data.materials.append(m)
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.view_transform = 'AgX'; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0]); e = ramp.color_ramp.elements; e[0].position = .0; e[0].color = (.12, .12, .12, 1); e[1].position = .6; e[1].color = (.35, .5, .8, 1); q = e.new(.03); q.color = (.9, .92, .95, 1)
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 3; l.rotation_euler = (.9, .2, .7); sc.collection.objects.link(l); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60; L = np.ptp(P[..., 2]); c = Vector((0, 0, P[..., 1].max() * .5))
    for i, vw in enumerate(views):
        yaw, pit = vw[:2]; zoom = vw[2] if len(vw) > 2 else 1; tgt = Vector((-vw[3][0], -vw[3][2], vw[3][1])) if len(vw) > 3 else c; d = Vector((-math.sin(math.radians(yaw)) * math.cos(math.radians(pit)), -math.cos(math.radians(yaw)) * math.cos(math.radians(pit)), math.sin(math.radians(pit)))); cam.location = tgt + d * L * 2.0 / zoom; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = os.path.join(out, f'{name}_{i}.png'); bpy.ops.render.render(write_still=True)
    print('SHOWN', name, len(P), 'triangles', {NAMES[k]: int((M == k).sum()) for k in used}, 'box', P.reshape(-1, 3).min(0).round(3), P.reshape(-1, 3).max(0).round(3))
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == 'skin': s = robo_skin(); show(s.soup(), 'skin', os.path.abspath(a[1]))
    else: P = globals()[a[0]](); show(P['soup'], a[0], os.path.abspath(a[1]), **({'views': eval(a[2])} if len(a) > 2 else {}))
