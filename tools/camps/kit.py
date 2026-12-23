"""Bricks for tools/camps/make.py: sheets, tubes, turned and rounded shapes, bags, and cloth that Blender lets fall. y up, metres, wall behind at -z, street at +z."""
import bpy, math, numpy as np
from mathutils import Vector
FABRIC, NET, TARP, CARD, WOOL, QUILT, METAL, HARD, RUBBER, FILM, WOOD, LEAF, PLAIN, WIRE, SPOKE, LATTICE = range(16)
FIX, A, B, C = range(4)                      # colour: its own, or the first, second, third colour of the copy
PAL = dict(white='e9e6df', dark='232427', grey='6f7174', pale='c9c4b8', card='b0875a', card2='9c7448', black='17181a', steel='999c9f', rust='7a4b30', red='a63a31', blue='2f5e9c', green='3f7d4c', olive='5d6142', orange='c9642a', yellow='cfa83a', teal='2f7f86', brown='6a4a33', skyb='86aecb', bottle='4f8f5f', clear='c6d6d6', amber='7d4d1e', leaf='4f7d3a', leaf2='78994a', soil='3b2c20', clay='a9603e', wood='9a7850', rope='c9b98f', wine='6b2b3a', navy='27324f', sand='c2a878', pink='c58a8f')
NAMES = list(PAL)
def noise(p, seed=0):
    """Smooth noise -1..1 at points (n,3)."""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); o = 0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); q = i + d; h = (q[..., 0] * 374761393 + q[..., 1] * 668265263 + q[..., 2] * 2147483647 + seed * 1274126177) & 0xffffffff; h = ((h ^ h >> 13) * 1274126177) & 0xffffffff; h = (h ^ h >> 16) & 0xffff; o = o + h / 32767.5 * np.prod(np.where(d, f, 1 - f), -1)
    return o - 1
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def turn(P, yaw=0, tilt=0, roll=0, at=(0, 0, 0)):
    """Rolls about z, tilts about x, turns about y, then moves."""
    P = np.asarray(P, float); c, s = math.cos(roll), math.sin(roll); P = P @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); c, s = math.cos(tilt), math.sin(tilt); P = P @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]]); c, s = math.cos(yaw), math.sin(yaw); return P @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + np.asarray(at, float)
def quads(a, b, wrap=False, off=0):
    f = []
    for i in range(a - (not wrap)):
        for j in range(b - 1): p, q = i * b + j, ((i + 1) % a) * b + j; f += [(p, q, q + 1), (p, q + 1, p + 1)]
    return np.array(f) + off
class Mesh:
    def __init__(s): s.parts = []
    def add(s, P, F, kind, slot=FIX, col='white', uv=None, sway=0., crease=50, both=False):
        P, F = np.asarray(P, float).reshape(-1, 3), np.asarray(F, int).reshape(-1, 3); n = len(P); uv = np.zeros((n, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2); s.parts.append((P, F, kind, slot, NAMES.index(col), uv, np.broadcast_to(sway, n).astype(float), crease)); return s
    def put(s, o, scale=1, **k):
        """Another mesh, turned and moved."""
        for P, F, *r in o.parts: s.parts.append((turn(P * scale, **k), F, *r))
        return s
    def solid(s): return [(p[0], p[1]) for p in s.parts]
    def done(s):
        """One list of vertices with normals; edges sharper than `crease` stay sharp."""
        out = [[] for _ in range(8)]; tri, base = [], 0
        for part, (P, F, kind, slot, col, uv, sway, crease) in enumerate(s.parts):
            e1, e2 = P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]; fn = np.cross(e1, e2); ok = np.linalg.norm(fn, axis=1) > 1e-9; F, fn = F[ok], fn[ok]; un = unit(fn); weld = {}; w = np.array([weld.setdefault(tuple(q), len(weld)) for q in np.round(P, 4).tolist()]); at = [[] for _ in range(len(weld))]
            for f, t in enumerate(F):
                for v in t: at[w[v]].append(f)
            lim, new, ids = math.cos(math.radians(crease)), {}, []
            for f, t in enumerate(F):
                r = []
                for v in t: l = at[w[v]]; g = np.array(l); k = un[g] @ un[f] >= lim; m = fn[g[k]].sum(0); m = m / (np.linalg.norm(m) or 1); key = (int(v), *np.round(m * 24).astype(int)); r.append(new.setdefault(key, len(new))); ids.append((new[key], v, m)) if new[key] == len(ids) else None
                tri.append([base + q for q in r])
            v = np.array([i[1] for i in ids]); out[0].append(P[v]); out[1].append(np.array([i[2] for i in ids])); out[2].append(uv[v]); out[3].append(np.full(len(v), kind)); out[4].append(np.full(len(v), slot)); out[5].append(np.full(len(v), col)); out[6].append(sway[v]); out[7].append(np.full(len(v), part)); base += len(v)
        return [np.concatenate(o) for o in out] + [np.array(tri)]
# ------------------------------------------------------------------ shapes
def arc(Q, axis): d = np.linalg.norm(np.diff(Q, axis=axis), axis=-1); d = np.concatenate([np.zeros_like(np.take(d, [0], axis)), d], axis); return np.cumsum(d, axis)
def sheet(m, Q, kind, slot=FIX, col='white', sway=0., wrap=False, flip=False, crease=70):
    """A grid of points (a, b, 3) as cloth."""
    Q = np.asarray(Q, float); a, b = Q.shape[:2]; f = quads(a, b, wrap); f = f[:, ::-1] if flip else f; u = arc(Q, 0).mean(1, keepdims=True) + np.zeros((a, b)); v = arc(Q, 1).mean(0, keepdims=True) + np.zeros((a, b)); m.add(Q.reshape(-1, 3), f, kind, slot, col, np.stack([u, v], -1), np.asarray(sway).reshape(-1) if np.ndim(sway) else sway, crease); return Q
def tube(m, path, r, kind=METAL, slot=FIX, col='steel', n=6, sway=0., caps=True):
    path = np.asarray(path, float); k = len(path); r = np.broadcast_to(r, k); t = unit(np.gradient(path, axis=0)); u = unit(np.cross(t[0], [0, 1, 0] if abs(t[0][1]) < .9 else [1, 0, 0])); a = np.arange(n) / n * 2 * math.pi; P = []
    for q in range(k): u = unit(u - t[q] * (u @ t[q])); w = np.cross(t[q], u); P.append(path[q] + r[q] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    P = np.array(P).transpose(1, 0, 2); f = quads(n, k, True); P = P.reshape(-1, 3); uv = np.stack([np.repeat(a / 6.283 * 6.283 * r.mean(), k), np.tile(arc(path, 0), n)], -1); f = list(map(tuple, f))
    if caps: f += [(0, (q + 1) * k, q * k) for q in range(1, n - 1)] + [(k - 1, q * k + k - 1, (q + 1) * k + k - 1) for q in range(1, n - 1)]
    m.add(P, np.array(f)[:, ::-1], kind, slot, col, uv, sway, 60)
def curve(pts, n=12):
    """Smooth line through points (Catmull-Rom)."""
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for t in np.linspace(0, len(p) - 3 - 1e-9, n): i = int(t); f = t - i; a, b, c, d = p[i:i+4]; o.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(o)
def lathe(m, prof, kind, slot=FIX, col='white', n=14, at=(0, 0, 0), crease=40, **k):
    prof = np.asarray(prof, float); a = np.arange(n + 1) / n * 2 * math.pi; P = np.stack([np.outer(np.sin(a), prof[:, 0]), np.tile(prof[:, 1], (n + 1, 1)), np.outer(np.cos(a), prof[:, 0])], -1); uv = np.stack([np.repeat(a * prof[:, 0].max(), len(prof)), np.tile(arc(prof, 0), n + 1)], -1); m.add(turn(P.reshape(-1, 3), at=at, **k), quads(n + 1, len(prof)), kind, slot, col, uv, 0., crease)
def rbox(m, size, r, kind, slot=FIX, col='white', seg=1, bulge=0., at=(0, 0, 0), lump=0., seed=0, crease=60, **k):
    """A box with round edges, its sides blown up a little; at = middle of its underside."""
    h = np.asarray(size, float) / 2
    if r <= .012 and not bulge and not lump:   # small ones: plain edges
        P = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h + [0, h[1], 0]; q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; return m.add(turn(P, at=at, **k), [t for a, b, c, d in q for t in ((a, b, c), (a, c, d))], kind, slot, col, P[:, [0, 1]] + P[:, [2, 2]] + 1.5, 0., 30)
    r = min(r, h.min() * .999); mid = 5 if bulge or lump else 2
    def line(e): c = np.linspace(-(e - r), e - r, mid); g = np.linspace(0, 1, seg + 2)[1:]; return np.concatenate([-(e - r) - r * g[::-1], c, (e - r) + r * g])
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; X, Y = np.meshgrid(line(h[u]), line(h[v]), indexing='ij')
        for sg in (-1, 1):
            q = np.zeros((*X.shape, 3)); q[..., u], q[..., v], q[..., ax] = X, Y, sg * h[ax]; i = np.clip(q, -(h - r), h - r); p = i + r * unit(q - i + 1e-12)
            if bulge: p[..., ax] += sg * bulge * np.clip(1 - (X / h[u]) ** 2, 0, 1) * np.clip(1 - (Y / h[v]) ** 2, 0, 1)
            if lump: p += unit(p) * (noise(p.reshape(-1, 3) * 5 + seed * 7.1, seed).reshape(X.shape) * lump)[..., None]
            p[..., 1] = np.maximum(p[..., 1], -h[1]) + h[1]; f = quads(*X.shape); m.add(turn(p.reshape(-1, 3), at=at, **k), f if sg > 0 else f[:, ::-1], kind, slot, col, np.stack([X, Y], -1).reshape(-1, 2) + 1.5, 0., crease)
def bag(m, r=.26, h=.42, kind=FILM, slot=FIX, col='black', seed=0, neck=True, n=(16, 11), at=(0, 0, 0), **k):
    """A filled bag: heavy below, gathered and tied on top."""
    a = np.arange(n[0] + 1) / n[0] * 2 * math.pi; t = np.linspace(0, 1, n[1]); T, G = np.meshgrid(t, a); G0 = G % (2 * math.pi); d = np.stack([np.sin(G0), T * 2.2, np.cos(G0)], -1)
    rad = r * np.interp(T, [0, .06, .3, .62, .84, .9, 1], [.0, .8, 1.04, .84, .36, .15, .24 if neck else .05]); y = h * np.interp(T, [0, .06, .3, .62, .84, .9, 1], [0, .0, .28, .66, .88, .93, 1.02]); w = (noise(d * 1.5 + seed * 3.7, seed) * .32 + noise(d * np.array([3.6, 1.8, 3.6]) + seed, seed + 5) * .2 - np.abs(noise(d * np.array([5.5, 1.3, 5.5]) + seed, seed + 9)) * .22 * np.clip(T * 1.6, .3, 1) + .06); rad *= 1 + w; lean = noise(np.array([[seed * 1.3, .5, .5]]), 3)[0] * .12
    P = np.stack([np.sin(G) * rad + lean * T ** 2 * h, y + (T > .1) * (T < .85) * w * .1 * h, np.cos(G) * rad], -1); m.add(turn(P.reshape(-1, 3), at=at, **k), quads(*T.shape), kind, slot, col, np.stack([G * r, T * h * 1.4], -1).reshape(-1, 2), .15 * (T > .88).reshape(-1), 75)
# ------------------------------------------------------------------ cloth
def flip(P): P = np.asarray(P, float); return np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)
def fall(Q, solids=(), pins=(), frames=70, stiff=12., bend=.6, mass=.35, grow=0., selfc=False, ground=True, thick=.012, damp=6., push=None):
    """Lets a sheet (a, b, 3) fall on things, held at the points `pins` (a, b). Gives back the same grid."""
    sc = bpy.context.scene; made = []; a, b = Q.shape[:2]
    def obj(name, V, F): me = bpy.data.meshes.new(name); me.from_pydata(flip(V).tolist(), [], [list(map(int, f)) for f in F]); me.update(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); made.append(o); return o
    stuff = list(solids) + ([(np.array([[-4, 0, -4], [4, 0, -4], [4, 0, 4], [-4, 0, 4]], float), np.array([[0, 2, 1], [0, 3, 2]]))] if ground else [])
    for V, F in stuff: o = obj('solid', V, F); o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = thick; o.collision.cloth_friction = 25
    o = obj('cloth', Q.reshape(-1, 3), [(i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1, i * b + j + 1) for i in range(a - 1) for j in range(b - 1)]); md = o.modifiers.new('cloth', 'CLOTH'); s = md.settings; s.quality = 8; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .4; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = damp; s.air_damping = 2; s.shrink_min = -grow; md.collision_settings.distance_min = thick; md.collision_settings.use_self_collision = selfc; md.collision_settings.self_distance_min = thick; md.collision_settings.collision_quality = 4
    if len(pins): g = o.vertex_groups.new(name='pin'); g.add([int(i * b + j) for i, j in pins], 1., 'REPLACE'); s.vertex_group_mass = 'pin'
    md.point_cache.frame_start = 1; md.point_cache.frame_end = frames; sc.frame_start = 1; sc.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); V = np.array([v.co for v in e.data.vertices]); 
    for x in made: bpy.data.objects.remove(x, do_unlink=True)
    P = np.stack([V[:, 0], V[:, 2], -V[:, 1]], -1).reshape(a, b, 3); P[..., 1] = np.maximum(P[..., 1], .004); return P
def grid(x0, x1, z0, z1, y, a, b): X, Z = np.meshgrid(np.linspace(x0, x1, a), np.linspace(z0, z1, b), indexing='ij'); return np.stack([X, np.full_like(X, y), Z], -1)
