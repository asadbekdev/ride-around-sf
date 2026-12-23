"""A small joiner's workshop: boards, turned parts, bent tubes, sheets and fretwork as triangles with normals, texture places and material numbers. Runs inside Blender (for its triangulation and ray casts); used by car.py."""
import gzip, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
V = lambda *a: np.array(a, np.float64)
def unit(v): return v / max(1e-12, np.linalg.norm(v))
class Kit:
    def __init__(s, detail): s.d = detail; s.parts = []; s.m = [np.eye(4)]; s.k = 0
    # ---- where things go
    def push(s, x=0, y=0, z=0, rx=0, ry=0, rz=0, sx=1, sy=1, sz=1):
        cx, sxx, cy, syy, cz, szz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz); R = np.array([[cy, 0, syy], [0, 1, 0], [-syy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sxx], [0, sxx, cx]]) @ np.array([[cz, -szz, 0], [szz, cz, 0], [0, 0, 1]]); M = np.eye(4); M[:3, :3] = R * [sx, sy, sz]; M[:3, 3] = (x, y, z); s.m.append(s.m[-1] @ M); return s
    def __enter__(s): return s
    def __exit__(s, *a): s.m.pop()
    def add(s, P, N, U, mat, tone=None, base=0):
        """P, N (n,3,3), U (n,3,2): triangles, seen from where they run against the clock."""
        P, N, U = (np.asarray(a, np.float64) for a in (P, N, U)); M = s.m[-1]; L = M[:3, :3]; P = P @ L.T + M[:3, 3]; N = N @ np.linalg.inv(L); N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        if np.linalg.det(L) < 0: P, N, U = P[:, ::-1], N[:, ::-1], U[:, ::-1]
        s.k += 1; h = (math.sin(s.k * 12.9898) * 43758.5453) % 1; s.parts.append((P, N, U, mat, h if tone is None else tone, base))
    def quads(s, Q, N, U, mat, tone=None, base=0): Q, N, U = (np.asarray(a, np.float64) for a in (Q, N, U)); i = [0, 1, 2, 0, 2, 3]; s.add(Q[:, i].reshape(-1, 3, 3), N[:, i].reshape(-1, 3, 3), U[:, i].reshape(-1, 3, 2), mat, tone, base)
    # ---- parts
    def box(s, a, b, mat, bevel=0., skip='', grain=None, tone=None, base=0, seg=1):
        """Board from corner a to corner b. Its edges are broken by `bevel` and shaded round. skip: sides nobody sees, such as '-y'."""
        a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float); size = b - a; g = int(np.argmax(size)) if grain is None else 'xyz'.index(grain); bevel = 0 if s.d > 0 and bevel < .012 or s.d > 1 else min(bevel, size.min() * .45); off = (s.k * .371) % 7, (s.k * .713) % 5; Q, N, U = [], [], []
        def uv(p, n): ax = [i for i in range(3) if i != n]; ax = [g, next(i for i in ax if i != g)] if g in ax else ax; return [p[ax[0]] + off[0], p[ax[1]] + off[1] + n * .37]
        def put(ps, ns, n, sign):
            if np.dot(np.cross(ps[1] - ps[0], ps[2] - ps[0]) + np.cross(ps[2] - ps[0], ps[3] - ps[0]), sum(ns)) < 0: ps, ns = ps[::-1], ns[::-1]
            Q.append(ps); N.append(ns); U.append([uv(p, n) for p in ps])
        L = int(np.argmax(size)); cut = np.linspace(0, 1, seg + 1); gone = lambda n, q: ('+' if q > 0 else '-') + 'xyz'[n] in skip
        for n in range(3):
            for q in (1, -1):
                if gone(n, q): continue
                u, v = [i for i in range(3) if i != n]; nn = np.zeros(3); nn[n] = q
                if v == L: u, v = v, u
                for k in range(seg if u == L else 1):
                    lo, hi = (a[u] + bevel, b[u] - bevel); u0, u1 = (lo + (hi - lo) * cut[k], lo + (hi - lo) * cut[k + 1]) if u == L else (lo, hi); ps = []
                    for pu, pv in ((u0, a[v] + bevel), (u1, a[v] + bevel), (u1, b[v] - bevel), (u0, b[v] - bevel)): p = np.zeros(3); p[n] = b[n] if q > 0 else a[n]; p[u] = pu; p[v] = pv; ps.append(p)
                    put(ps, [nn] * 4, n, q)
        if bevel:
            for u in range(3):
                n, m = [i for i in range(3) if i != u]
                for qn in (1, -1):
                    for qm in (1, -1):
                        if gone(n, qn) or gone(m, qm): continue
                        n1, n2 = np.zeros(3), np.zeros(3); n1[n] = qn; n2[m] = qm; ps, ns = [], []
                        for (nv, dn, dm, end) in ((n1, 0, bevel, 0), (n1, 0, bevel, 1), (n2, bevel, 0, 1), (n2, bevel, 0, 0)): p = np.zeros(3); p[n] = (b[n] - dn) if qn > 0 else (a[n] + dn); p[m] = (b[m] - dm) if qm > 0 else (a[m] + dm); p[u] = b[u] - bevel if end else a[u] + bevel; ps.append(p); ns.append(nv)
                        put(ps, ns, n, qn)
        if Q: s.quads(Q, N, U, mat, tone, base)
    def bar(s, p, q, w, h, mat, up=(0, 1, 0), bevel=0., tone=None, base=0, seg=1, skip=''):
        """Board between two points: w wide, h high."""
        p, q = V(*p), V(*q); z = unit(q - p); x = np.cross(V(*up), z); x = unit(x) if np.linalg.norm(x) > 1e-6 else V(1, 0, 0); y = np.cross(z, x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, p; s.m.append(s.m[-1] @ M); s.box((-w / 2, -h / 2, 0), (w / 2, h / 2, np.linalg.norm(q - p)), mat, bevel, grain='z', tone=tone, base=base, seg=seg, skip=skip); s.m.pop()
    def sheet(s, G, mat, tone=None, base=0, flip=False, both=0., uv=None):
        """Smooth skin over a grid of points G[i][j]. both: draws the back as well, that far behind."""
        G = np.asarray(G, np.float64); du, dv = np.gradient(G, axis=0) if G.shape[0] > 1 else G * 0, np.gradient(G, axis=1) if G.shape[1] > 1 else G * 0; N = np.cross(du, dv); l = np.linalg.norm(N, axis=2, keepdims=True); N = N / np.maximum(l, 1e-12)
        if flip: N = -N
        if uv is None: a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))]); b = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).mean(0))]); uv = np.stack(np.meshgrid(a, b, indexing='ij'), 2) + (s.k * .37) % 5
        else: uv = np.asarray(uv, np.float64)
        q = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, A.shape[2])
        Q, NN, U = q(G), q(N), q(uv)
        if flip: Q, NN, U = Q[:, ::-1], NN[:, ::-1], U[:, ::-1]
        s.quads(Q, NN, U, mat, tone, base)
        if both: s.quads((Q - NN * both)[:, ::-1], -NN[:, ::-1], U[:, ::-1], mat, tone, base)
    def tube(s, path, r, sides, mat, cap=True, tone=None, base=0):
        P = np.asarray(path, np.float64); n = len(P); R = np.broadcast_to(np.asarray(r, np.float64), (n,)); T = np.gradient(P, axis=0) if n > 2 else np.repeat([P[1] - P[0]], 2, 0); T = np.array([unit(t) for t in T]); a = V(0, 1, 0) if abs(T[0][1]) < .9 else V(1, 0, 0); x = unit(np.cross(a, T[0])); G, L = [], 0; UV = []
        if s.d: sides = max(3, sides // 2)
        for i in range(n):
            x = unit(x - T[i] * np.dot(x, T[i])); y = np.cross(T[i], x); L += np.linalg.norm(P[i] - P[i - 1]) if i else 0; c = [k / sides * 2 * math.pi for k in range(sides + 1)]; G.append([P[i] + (x * math.cos(q) + y * math.sin(q)) * R[i] for q in c]); UV.append([[L, q * R[i]] for q in c])
        G = np.array(G); N = G - P[:, None]; N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); UV = np.array(UV); q = lambda A: np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 4, A.shape[2]); s.quads(q(G), q(N), q(UV), mat, tone, base)
        if cap:
            for i, sg in ((0, -1), (n - 1, 1)):
                f = [[P[i], G[i][k], G[i][k + 1]] if sg > 0 else [P[i], G[i][k + 1], G[i][k]] for k in range(sides)]; s.add(f, np.broadcast_to(T[i] * sg, (sides, 3, 3)), np.zeros((sides, 3, 2)), mat, tone, base)
    def lathe(s, prof, sides, mat, tone=None, base=0, a0=0, a1=360):
        """Turned part around y: prof = [(radius, y) ...] from below upwards."""
        if s.d: sides = max(5, sides // 2)
        p = np.asarray(prof, np.float64); d = np.diff(p, axis=0); fn = np.stack([d[:, 1], -d[:, 0]], 1); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9); ang = np.radians(np.linspace(a0, a1, sides + 1)); Q, N, U = [], [], []
        for i in range(len(d)):
            n0 = unit(fn[i] + fn[i - 1]) if i and np.dot(fn[i], fn[i - 1]) > .72 else fn[i]; n1 = unit(fn[i] + fn[i + 1]) if i + 1 < len(d) and np.dot(fn[i], fn[i + 1]) > .72 else fn[i]
            for k in range(sides):
                c, e = ang[k], ang[k + 1]; f = lambda r, a, y: (r * math.sin(a), y, r * math.cos(a)); Q.append([f(p[i][0], c, p[i][1]), f(p[i][0], e, p[i][1]), f(p[i + 1][0], e, p[i + 1][1]), f(p[i + 1][0], c, p[i + 1][1])]); N.append([f(n0[0], c, n0[1]), f(n0[0], e, n0[1]), f(n1[0], e, n1[1]), f(n1[0], c, n1[1])]); U.append([[c, p[i][1]], [e, p[i][1]], [e, p[i + 1][1]], [c, p[i + 1][1]]])
        s.quads(Q, N, U, mat, tone, base)
    def plate(s, outline, holes, thick, mat, front=True, back=True, rim=True, tone=None, base=0, uv=None):
        """Fretwork: a flat shape with holes in the x-y plane, its face towards +z at z = 0, `thick` deep."""
        area = lambda p: sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))); L = [list(outline) if area(outline) > 0 else list(outline)[::-1]] + [list(h) if area(h) < 0 else list(h)[::-1] for h in holes]; flat = [q for l in L for q in l]; T = []; off = (s.k * .37) % 5
        for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in l] for l in L]):
            a, b, c = (flat[i] for i in t); w = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(w) > 1e-10: T.append((a, b, c) if w > 0 else (a, c, b))
        put = lambda z, rev: s.add([[(p[0], p[1], z) for p in (t[::-1] if rev else t)] for t in T], np.broadcast_to((0, 0, -1. if rev else 1.), (len(T), 3, 3)), [[uv(p) if uv else (p[1] + off, p[0]) for p in (t[::-1] if rev else t)] for t in T], mat, tone, base)
        if front: put(0, False)
        if back: put(-thick, True)
        if rim and thick:
            Q, N, U = [], [], []
            for l in L:
                n = len(l); e = [unit(V(l[(i + 1) % n][1] - l[i][1], l[i][0] - l[(i + 1) % n][0])) for i in range(n)]; run = 0
                for i in range(n): p, q = l[i], l[(i + 1) % n]; n0 = unit(e[i] + e[i - 1]) if np.dot(e[i], e[i - 1]) > .8 else e[i]; j = (i + 1) % n; n1 = unit(e[i] + e[j]) if np.dot(e[i], e[j]) > .8 else e[i]; w = math.dist(p, q); Q.append([(*p, 0), (*p, -thick), (*q, -thick), (*q, 0)]); N.append([(*n0, 0), (*n0, 0), (*n1, 0), (*n1, 0)]); U.append([(run, 0), (run, thick), (run + w, thick), (run + w, 0)]); run += w
            s.quads(Q, N, U, mat, tone, base)
    def sign(s, c, w, h, r, mat, base=0, tone=.5, bend=None, flip=False):
        """Lettered panel w x h around c, facing +z; r = its place in the picture."""
        n = 1 if bend is None or s.d > 1 else 8; G, UV = [], []
        for i in range(n + 1): f = i / n; x = c[0] - w / 2 + w * f; z = c[2] + (bend(x) if bend else 0); G.append([(x, c[1] - h / 2, z), (x, c[1] + h / 2, z)]); u = r[0] + r[2] * (1 - f if flip else f); UV.append([(u, r[1] + r[3]), (u, r[1])])
        s.sheet(G, mat, tone, base, uv=UV)
    # ---- the finished thing
    def finish(s, soft, rays=56, reach=1.5, floor=True, plain=()):
        """Joins equal corners, works out how much sky each corner sees, puts the materials in `soft` (glass) last."""
        P, N, U = (np.concatenate([p[i] for p in s.parts]).reshape(-1, (3, 3, 2)[i]) for i in range(3)); c = np.concatenate([np.full(len(p[0]) * 3, i) for i, p in enumerate(s.parts)]); mat = np.array([p[3] for p in s.parts])[c]; tone = np.array([p[4] for p in s.parts])[c]; base = np.array([p[5] for p in s.parts])[c]
        t = P.reshape(-1, 3, 3); ok = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-9; k = np.repeat(ok, 3); P, N, U, mat, tone, base = (a[k] for a in (P, N, U, mat, tone, base))
        order = np.argsort(np.isin(mat[::3], soft), kind='stable'); order = (order[:, None] * 3 + np.arange(3)).ravel(); P, N, U, mat, tone, base = (a[order] for a in (P, N, U, mat, tone, base)); hard = int((~np.isin(mat, soft)).sum())
        key = np.round(np.concatenate([P * 5000, N * 100, U * 3000, mat[:, None], tone[:, None] * 200, base[:, None]], 1)).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); rank = np.empty(len(first), int); o = np.argsort(first); rank[o] = np.arange(len(first)); first = first[o]; idx = rank[inv]; P, N, U, mat, tone, base = (a[first] for a in (P, N, U, mat, tone, base))
        solid = idx[:hard].reshape(-1, 3); verts = [Vector(p) for p in P]; tree = BVHTree.FromPolygons(verts, solid.tolist()); g = math.pi * (3 - math.sqrt(5)); dirs = np.array([(math.sqrt((i + .5) / rays) * math.cos(i * g), math.sqrt((i + .5) / rays) * math.sin(i * g), math.sqrt(1 - (i + .5) / rays)) for i in range(rays)]); ao = np.ones(len(P)); memo = {}
        for i, (p, n) in enumerate(zip(P, N)):
            kk = (*np.round(p * 500).astype(int), *np.round(n * 8).astype(int))
            if kk in memo: ao[i] = memo[kk]; continue
            x = unit(np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))); y = np.cross(n, x); D = dirs @ np.stack([x, y, n]); o = Vector(p + n * .006); hit = 0.
            for d in D:
                q = tree.ray_cast(o, Vector(d), reach)[3]
                if q is None and floor and d[1] < -1e-3 and p[1] / -d[1] < reach: q = max(0., p[1] / -d[1])
                if q is not None: hit += 1 - (q / reach) ** .8 * .7
            ao[i] = memo[kk] = 1 - hit / rays
        ao[np.isin(mat, plain)] = .72 # little panes: only their corners were asked, and those sit in the frame
        return dict(P=P, N=N, U=U, mat=mat, tone=tone, base=base, ao=ao, idx=idx, hard=hard)
def pack(path, meta, arrays):
    toc, blobs, off = {}, [], 0
    for k, a in arrays.items(): b = np.ascontiguousarray(a).tobytes(); toc[k] = [a.dtype.name, off, int(a.size)]; b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b)
    head = json.dumps({'meta': meta, 'arrays': toc}, separators=(',', ':')).encode(); head += b' ' * (-(len(head)) % 4); data = gzip.compress(len(head).to_bytes(4, 'little') + head + b''.join(blobs), 9, mtime=0); open(path, 'wb').write(data); return len(data)
