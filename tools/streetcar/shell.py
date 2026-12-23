"""A car body as one smooth surface S(u, v): u runs once round the car (metres at window height, from the left rear corner forward, round the nose, back along the right side, round the tail), v is the height up to the eaves and beyond that the way up the roof.
Windows, doors and wheel openings are cut in the flat (u, v) plane and bent with the surface, so glass, rubber and trim always fit. Runs inside Blender (its triangulation); shapes and packing come from tools/cablecar/kit.py."""
import math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cablecar'))
from kit import Kit, pack, unit
pi = math.pi
def curve(points):
    """Smooth line through (x, y) points that never swings beyond them."""
    x, y = np.array(points, float).T; h, d = np.diff(x), np.diff(y) / np.diff(x); m = np.r_[d[0], [0 if a * b <= 0 else 3 * (h0 + h1) / ((2 * h1 + h0) / a + (h1 + 2 * h0) / b) for a, b, h0, h1 in zip(d, d[1:], h, h[1:])], d[-1]]
    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1]); k = np.clip(np.searchsorted(x, q, 'right') - 1, 0, len(h) - 1); t = (q - x[k]) / h[k]
        return (1 + 2 * t) * (1 - t) ** 2 * y[k] + t * (1 - t) ** 2 * h[k] * m[k] + t * t * (3 - 2 * t) * y[k + 1] + t * t * (t - 1) * h[k] * m[k + 1]
    return f
def nose(w, d, a, b, n=160):
    """Quarter of a rounded end: from the side (w, 0) to the middle (0, d)."""
    x = w * np.cos(np.linspace(0, pi / 2, n)) ** (2 / a); return np.c_[x, d * np.maximum(0, 1 - (x / w) ** a) ** (1 / b)]
def rounded(corners, r, n=5):
    """Polygon with its inner corners rounded; the first and last point stay."""
    p = np.array(corners, float); out = [p[0]]
    for a, b, c, q in zip(p, p[1:], p[2:], r):
        u, v = unit(a - b), unit(c - b); out += [(1 - t) ** 2 * (b + u * q) + 2 * t * (1 - t) * b + t * t * (b + v * q) for t in np.linspace(0, 1, n)]
    return np.array(out + [p[-1]])
class Shell(Kit):
    """plan_f, plan_r: half of the nose and of the tail seen from above, from the side to the middle, as (x, metres beyond zf0 / zr0). wide, front, rear: half width and both ends as functions of the height. eave, high: where the roof begins and how far it rises; fall: how far the roof draws back at the ends."""
    def __init__(s, d, plan_f, plan_r, zf0, zr0, wide, front, rear, eave, high, fall, y0, crown=.8, top=75., seam=.15):
        super().__init__(d); s.part = 0; s.zf0, s.zr0, s.wide, s.front, s.rear, s.eave, s.high, s.fall, s.y0, s.crown, s.top = zf0, zr0, wide, front, rear, eave, high, fall, y0, crown, math.radians(top)
        f, r = np.asarray(plan_f), np.asarray(plan_r); s.w0 = f[0][0]; s.df, s.dr = f[-1][1], r[-1][1]; z0 = zr0 + seam
        left = np.c_[f[:, 0], zf0 + f[:, 1]]; right = np.c_[-f[::-1, 0], zf0 + f[::-1, 1]]; back = np.c_[-r[:, 0], zr0 - r[:, 1]]; back2 = np.c_[r[::-1, 0], zr0 - r[::-1, 1]]
        p = np.vstack([[[s.w0, z0]], left, right, back, back2, [[s.w0, z0]]]); k = np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-6]; p = p[k]; s.L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s.p = p; s.U = s.L[-1]
        s.uf = s._u(p, 0, True); s.ur = s._u(p, 0, False); s.R = 1.0 # one unit of v above the eaves is the whole roof
    def _u(s, p, x, front): # where the line crosses x = 0 at the nose / the tail
        i = [k for k in range(len(p) - 1) if (p[k][0] - x) * (p[k + 1][0] - x) <= 0 and p[k][0] != p[k + 1][0] and (p[k][1] > 0) == front][0]; t = (x - p[i][0]) / (p[i + 1][0] - p[i][0]); return s.L[i] + t * (s.L[i + 1] - s.L[i])
    def at_x(s, x, front=True): return s._u(s.p, x, front)
    def at_z(s, z, left=True):
        p = s.p; r = [(k, (z - p[k][1]) / (p[k + 1][1] - p[k][1])) for k in range(len(p) - 1) if (p[k][1] - z) * (p[k + 1][1] - z) <= 0 and p[k][1] != p[k + 1][1] and (p[k][0] > 0) == left]; k, t = r[0]; return s.L[k] + t * (s.L[k + 1] - s.L[k])
    # ---- the surface
    def raw(s, u, v):
        u = np.asarray(u, float) % s.U; v = np.asarray(v, float); X, Z = np.interp(u, s.L, s.p[:, 0]), np.interp(u, s.L, s.p[:, 1]); y = np.minimum(v, s.eave); t = np.clip(v - s.eave, 0, 1) * s.top; c = np.cos(t); w = s.wide(y) * c ** s.crown
        zf, zr = s.front(y) - s.fall[0] * (1 - c), s.rear(y) + s.fall[1] * (1 - c); z = np.where(Z > s.zf0, s.zf0 + (Z - s.zf0) * (zf - s.zf0) / s.df, np.where(Z < s.zr0, s.zr0 + (Z - s.zr0) * (s.zr0 - zr) / s.dr, Z)); return np.stack([X * w / s.w0, y + s.high * np.sin(t), z], -1)
    def normal(s, u, v):
        v = np.asarray(v, float); e = .012; below = np.where(v > s.eave, .004, e); a = s.raw(np.asarray(u) + e, v) - s.raw(np.asarray(u) - e, v); b = s.raw(u, v + np.where(v >= s.eave, .004, e)) / 1 - s.raw(u, v - below); n = np.cross(b, a); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    def S(s, u, v, out=0.): return s.raw(u, v) + s.normal(u, v) * np.asarray(out, float)[..., None]
    # ---- things on it
    def add(s, P, N, U, mat, tone=None, base=0): super().add(P, N, U if mat == 11 else np.zeros_like(U), mat, tone, base or s.part) # only the sign (11) has a picture
    def pane(s, a, b, c, d, r=.05, m=None, inset=0.):
        """Rounded oblong a..b (u), c..d (height) as points against the clock."""
        m = (4, 2, 1)[s.d] if m is None else m; a, b, c, d = a + inset, b - inset, c + inset, d - inset; r = min(max(r - inset, .004), (b - a) / 2 - .001, (d - c) / 2 - .001); out = []
        for x, y, q in ((b - r, c + r, 270), (b - r, d - r, 0), (a + r, d - r, 90), (a + r, c + r, 180)): out += [(x + r * math.cos(math.radians(q + 90 * i / m)), y + r * math.sin(math.radians(q + 90 * i / m))) for i in range(m + 1)] if m > 1 else [(x + (r if q in (270, 0) else -r), y + (r if q in (0, 90) else -r))]
        return out
    def skin(s, outline, holes, cols, rows, mat, out=0., back=False, tone=.5, flat=False, uv=None):
        """The piece of the surface inside `outline`, without `holes`, cut along cols and rows so that it can bend. out: metres off the surface; back: seen from inside; flat: a flat pane, lit as one."""
        verts, edges, faces = [], [], []
        def loop(l): i = len(verts); verts.extend(Vector((float(x), float(y))) for x, y in l); faces.append(list(range(i, i + len(l))))
        o = np.array(outline); a, b, c, d = o[:, 0].min(), o[:, 0].max(), o[:, 1].min(), o[:, 1].max(); loop(outline); [loop(h) for h in holes]
        for x in cols:
            if a + .004 < x < b - .004: edges.append((len(verts), len(verts) + 1)); verts.extend([Vector((float(x), float(c))), Vector((float(x), float(d)))])
        for y in rows:
            if c + .004 < y < d - .004: edges.append((len(verts), len(verts) + 1)); verts.extend([Vector((float(a), float(y))), Vector((float(b), float(y)))])
        P2, _, F, _, _, of = delaunay_2d_cdt(verts, edges, faces, 0, 1e-5); q = np.array([tuple(p) for p in P2]); T = [f if (q[f[1]][0] - q[f[0]][0]) * (q[f[2]][1] - q[f[0]][1]) - (q[f[2]][0] - q[f[0]][0]) * (q[f[1]][1] - q[f[0]][1]) > 0 else f[::-1] for f, k in zip(F, of) if len(f) == 3 and list(k) == [0]]
        if not T: return
        T = np.array(T); P, N = s.S(q[:, 0], q[:, 1], out), s.normal(q[:, 0], q[:, 1])
        if flat: N = np.broadcast_to(unit(N.mean(0)), N.shape)
        U = np.array([uv(*p) for p in q]) if uv else np.zeros((len(q), 2)); T = T if back else T[:, ::-1]; s.add(P[T], (-N if back else N)[T], U[T], mat, tone)
    def strip(s, A, B, oa, ob, mat, tone=.5, close=True):
        """Band between two outlines with equally many points, the first oa off the surface, the second ob; faces the way of a frame that goes inwards from A to B."""
        A, B = np.array(A, float), np.array(B, float)
        if close: A, B = np.vstack([A, A[:1]]), np.vstack([B, B[:1]])
        P, Q = s.S(A[:, 0], A[:, 1], np.broadcast_to(oa, len(A))), s.S(B[:, 0], B[:, 1], np.broadcast_to(ob, len(B))); q = np.stack([P[:-1], P[1:], Q[1:], Q[:-1]], 1)[:, ::-1]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) + np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        s.quads(q, np.repeat(n[:, None], 4, 1), np.zeros((len(q), 4, 2)), mat, tone)
    def sweep(s, u0, u1, n, prof, mat, tone=.5, ends=False):
        """A moulding along the body: prof = [(metres off the surface, height) ...] from the top down. n = 0: bent exactly where the skin is."""
        u = np.linspace(u0, u1, max(1, n) + 1) if n else np.array([u0] + [b for b in s.B if u0 + .01 < b < u1 - .01] + [u1]); G = np.array([s.S(np.full(len(prof), q), np.array([p[1] for p in prof]), np.array([p[0] for p in prof])) for q in u]); s.sheet(G, mat, tone)
        if ends:
            for k, g in ((0, G[0]), (1, G[-1])): c = g.mean(0); f = [[c, a, b] if k else [c, b, a] for a, b in zip(g, g[1:])]; f = [t for t in f if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-8]; s.add(f, np.repeat(np.array([[unit(np.cross(t[1] - t[0], t[2] - t[0]))] for t in f]), 3, 1), np.zeros((len(f), 3, 2)), mat, tone) if f else None
    def bends(s, step, long=1.6):
        """Where the skin has to be cut to go round the ends: every `step` metres there (0: at the corners of the plan), every `long` along the sides."""
        a, b, c, d = s.at_z(s.zf0), s.at_z(s.zf0, False), s.at_z(s.zr0, False), s.at_z(s.zr0); n = lambda x, y, q: list(np.linspace(x, y, max(1, round(abs(y - x) / q)) + 1)); e = lambda x, y: [q for q in s.L if x <= q <= y] if not step else n(x, y, step); w = sorted({round(float(x), 4) for x in n(0, a, long) + e(a, b) + n(b, c, long) + e(c, s.U)}); return [x for i, x in enumerate(w) if not i or x - w[i - 1] > .004]
