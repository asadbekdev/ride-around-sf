"""A small frame builder's workshop: tubes, turned parts, rings, blocks and skins as triangles with normals, a material number and the moving part they belong to. Runs inside Blender (for its ray casts); used by make.py."""
import gzip, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
V = lambda *a: np.array(a, np.float64)
def unit(v): return v / max(1e-12, np.linalg.norm(v))
def bez(p, n):
    """Points on a Bezier curve through control points p."""
    p = np.asarray(p, np.float64); t = np.linspace(0, 1, n + 1)[:, None]; m = len(p) - 1; return sum(math.comb(m, k) * (1 - t) ** (m - k) * t ** k * p[k] for k in range(m + 1))
def bend(p, r, n):
    """A line with its corners rounded: r metres before and after each."""
    p = [np.asarray(q, np.float64) for q in p]; out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]): q = min(r, np.linalg.norm(b - a) * .49, np.linalg.norm(c - b) * .49); out += list(bez([b + unit(a - b) * q, b, b + unit(c - b) * q], n))
    return np.array(out + [p[-1]])
class Kit:
    """d: 0 seen from close by, 1 from across the street, 2 from the end of the block."""
    def __init__(s, d): s.d = d; s.T = []; s.part = 0
    def n(s, *a): return a[min(s.d, len(a) - 1)]
    def add(s, P, N, mat): P, N = np.asarray(P, np.float64).reshape(-1, 3, 3), np.asarray(N, np.float64).reshape(-1, 3, 3); s.T.append((P, N, np.full(len(P), mat), np.full(len(P), s.part)))
    def quads(s, Q, N, mat): i = [0, 1, 2, 0, 2, 3]; s.add(np.asarray(Q)[:, i], np.asarray(N)[:, i], mat)
    def grid(s, G, N, mat, back=False):
        """A skin over points G[i][j]; seen from the side its normals point to."""
        G, N = np.asarray(G, np.float64), np.asarray(N, np.float64); q = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, 3); Q, M = q(G), q(N); c = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]) + np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 0]); f = (c * M.sum(1)).sum(1) < 0; Q[f], M[f] = Q[f][:, ::-1], M[f][:, ::-1]; s.quads(Q, M, mat)
        if back: s.quads(Q[:, ::-1], -M[:, ::-1], mat)
    def tube(s, path, r, mat, k=10, cap=True, flat=None):
        """r: radius, or some of them, evenly along the way (as many as points: one for each). flat: (up, share): squeezed to that share of its width across `up`."""
        P = np.asarray(path, np.float64); n = len(P); R = np.asarray(r, np.float64)
        if R.ndim and len(R) != n: l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; R = np.interp(l / l[-1], np.linspace(0, 1, len(R)), R)
        R = np.broadcast_to(R, (n,)); T = np.gradient(P, axis=0) if n > 2 else np.repeat([P[1] - P[0]], 2, 0); T = np.array([unit(t) for t in T]); k = max(3, round(k * (1, .55, .34)[s.d])); a = V(1, 0, 0) if flat is None else V(*flat[0])
        if abs(np.dot(a, T[0])) > .9: a = V(0, 1, 0)
        x = unit(np.cross(a, T[0])); G, N = [], []
        for i in range(n):
            x = unit(x - T[i] * np.dot(x, T[i])); y = np.cross(T[i], x); q = np.linspace(0, 2 * math.pi, k + 1) + math.pi / k; w = 1 if flat is None else flat[1]; G.append([P[i] + (x * math.cos(e) * w + y * math.sin(e)) * R[i] for e in q]); N.append([unit(x * math.cos(e) / w + y * math.sin(e)) for e in q])
        s.grid(G, N, mat)
        if cap and s.d < 2:
            for i, g in ((0, -1), (n - 1, 1)): s.add([[P[i], G[i][j], G[i][j + 1]] if g > 0 else [P[i], G[i][j + 1], G[i][j]] for j in range(k)], np.broadcast_to(T[i] * g, (k, 3, 3)), mat)
    def ring(s, c, R, prof, mat, k, a0=0, a1=360, back=False):
        """Turned about the x axis through c: prof = (radius from R, x) along its skin; running along +x it looks away from the axle, along -x towards it. a: degrees, 0 = up, 90 = forward."""
        p = np.asarray(prof, np.float64); d = np.diff(p, axis=0); fn = np.stack([d[:, 1], -d[:, 0]], 1); fn = np.array([unit(f) for f in fn]); shut = np.allclose(p[0], p[-1]); a = np.radians(np.linspace(a0, a1, k + 1)); c = V(*c)
        for i in range(len(d)):
            ns = []
            for j, o in ((i, i - 1), (i + 1, i + 1)): g = fn[o % len(d)] if 0 <= o < len(d) or shut else fn[i]; ns.append(unit(fn[i] + g) if np.dot(fn[i], g) > .45 else fn[i])
            f = lambda q, e: c + V(q[1], (R + q[0]) * math.cos(e), (R + q[0]) * math.sin(e)); g = lambda m, e: V(m[1], m[0] * math.cos(e), m[0] * math.sin(e))
            s.grid([[f(p[i], e), f(p[i + 1], e)] for e in a], [[g(ns[0], e), g(ns[1], e)] for e in a], mat, back)
    def turned(s, a, b, prof, mat, k=12):
        """A turned part between a and b: prof = (share of the way, radius)."""
        a, b = V(*a), V(*b); t = unit(b - a); L = np.linalg.norm(b - a); x = unit(np.cross(V(0, 1, 0) if abs(t[1]) < .9 else V(0, 0, 1), t)); y = np.cross(t, x); k = max(4, round(k * (1, .6, .4)[s.d])); q = np.linspace(0, 2 * math.pi, k + 1); prof = [(u * L, r) for u, r in prof]
        for (u, r), (v, w) in zip(prof, prof[1:]): m = unit(V(v - u, w - r)); nn = lambda e: (x * math.cos(e) + y * math.sin(e)) * m[0] - t * m[1]; s.grid([[a + t * u + (x * math.cos(e) + y * math.sin(e)) * r, a + t * v + (x * math.cos(e) + y * math.sin(e)) * w] for e in q], [[nn(e), nn(e)] for e in q], mat)
    def box(s, c, size, mat, bev=0., rx=0., ry=0., rz=0., taper=(1, 1)):
        """A block round c with broken edges, turned by rx, ry, rz (degrees). taper: size of the +z end as a share (x, y)."""
        h = V(*size) / 2; bev = min(bev, h.min() * .9) if s.d == 0 else 0; cx, sx, cy, sy, cz, sz = (f(math.radians(a)) for a in (rx, ry, rz) for f in (math.cos, math.sin)); M = V([cy, 0, sy], [0, 1, 0], [-sy, 0, cy]) @ V([1, 0, 0], [0, cx, -sx], [0, sx, cx]) @ V([cz, -sz, 0], [sz, cz, 0], [0, 0, 1]); Q, N = [], []
        def pt(e, i):    # corner e (three signs) moved in along all axes but i
            p = np.array([e[j] * (h[j] - (0 if j == i else bev)) for j in range(3)]); f = (p[2] / h[2] + 1) / 2; p[0] *= 1 + (taper[0] - 1) * f; p[1] *= 1 + (taper[1] - 1) * f; return p
        for i in range(3):
            j, k = [q for q in range(3) if q != i]
            for g in (1, -1):
                n = np.zeros(3); n[i] = g; q = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): e = [0, 0, 0]; e[i], e[j], e[k] = g, a, b; q.append(pt(e, i))
                Q.append(q); N.append([n] * 4)
        if bev:
            for i in range(3):      # edges along axis i, then the corners
                j, k = [q for q in range(3) if q != i]
                for a in (1, -1):
                    for b in (1, -1): e = lambda z: [z if q == i else a if q == j else b for q in range(3)]; nj, nk = np.zeros(3), np.zeros(3); nj[j], nk[k] = a, b; Q.append([pt(e(-1), j), pt(e(1), j), pt(e(1), k), pt(e(-1), k)]); N.append([nj, nj, nk, nk])
            for a in (1, -1):
                for b in (1, -1):
                    for g in (1, -1): e = (a, b, g); q = [pt(e, i) for i in range(3)]; n = [np.eye(3)[i] * e[i] for i in range(3)]; Q.append([q[0], q[1], q[2], q[2]]); N.append([n[0], n[1], n[2], n[2]])
        Q, N = np.array(Q), np.array(N); f = (np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]) * N.sum(1)).sum(1) < 0; Q[f], N[f] = Q[f][:, ::-1], N[f][:, ::-1]; s.quads(Q @ M.T + V(*c), N @ M.T, mat)
    def finish(s, rays=40, reach=.22):
        """Joins equal corners and works out how much light each one gets past the rest of the machine."""
        P, N, mat, part = (np.concatenate([t[i] for t in s.T]) for i in range(4)); ok = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-10; P, N, mat, part = P[ok].reshape(-1, 3), N[ok].reshape(-1, 3), np.repeat(mat[ok], 3), np.repeat(part[ok], 3)
        key = np.round(np.concatenate([P * 20000, N * 60, mat[:, None], part[:, None]], 1)).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); o = np.argsort(first); rank = np.empty(len(o), int); rank[o] = np.arange(len(o)); first = first[o]; idx = rank[inv]; P, N, mat, part = P[first], N[first], mat[first], part[first]
        ao = np.ones(len(P)); tree = BVHTree.FromPolygons([Vector(p) for p in P], idx.reshape(-1, 3).tolist()); g = math.pi * (3 - math.sqrt(5)); D0 = np.array([(math.sqrt((i + .5) / rays) * math.cos(i * g), math.sqrt((i + .5) / rays) * math.sin(i * g), math.sqrt(1 - (i + .5) / rays)) for i in range(rays)])
        for i, (p, n) in enumerate(zip(P, N)): x = unit(np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))); y = np.cross(n, x); w = Vector(p + n * .003); hit = sum(1 - (q / reach) ** .8 for q in (tree.ray_cast(w, Vector(e), reach)[3] for e in D0 @ np.stack([x, y, n])) if q is not None); ao[i] = max(.18, 1 - hit / rays * 1.15)
        return dict(P=P, N=N, mat=mat, part=part, ao=ao, idx=idx)
def pack(path, meta, arrays):
    toc, blobs, off = {}, [], 0
    for k, a in arrays.items(): b = np.ascontiguousarray(a).tobytes(); toc[k] = [a.dtype.name, off, int(a.size)]; b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b)
    head = json.dumps({'meta': meta, 'arrays': toc}, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4); data = gzip.compress(len(head).to_bytes(4, 'little') + head + b''.join(blobs), 9, mtime=0); open(path, 'wb').write(data); return len(data)
