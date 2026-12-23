"""Builds what stands in the camps (own work, no outside models): shapes by formula, tarps and blankets by cloth simulation, shading in corners by rays.
   /Applications/Blender.app/Contents/MacOS/Blender -b --python tools/camps/make.py -- shots/camps/raw [only,these]     then: node tools/camps/pack.mjs shots/camps/raw
   Model space: x along the wall, y up, z away from the wall, middle of the footprint at 0; sizes as in KINDS of pipeline/x_camps.py."""
import sys, os, math, zlib; sys.path.insert(0, os.path.dirname(__file__))
from kit import *
from mathutils.bvhtree import BVHTree
pi = math.pi; S = np.linspace
# ------------------------------------------------------------------ tents
class Dome:
    """Two bent poles from corner to corner, cloth stretched between them. point(side, s, t): side 0 front (+z), 1 right, 2 back, 3 left; s 0..1 along it, t 0 ground .. 1 top."""
    def __init__(o, w, d, h, n=2.25, sag=.05, lean=(0, 0), bulge=0., seed=1): o.w, o.d, o.h, o.n, o.sag, o.lean, o.bulge, o.seed = w / 2, d / 2, h, n, sag, lean, bulge, seed
    def point(o, side, s, t, out=0., raw=False):
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float)); f = t * pi / 2; r = np.cos(f) ** (2 / o.n); y = o.h * np.sin(f) ** (2 / o.n) if o.n < 3 else o.h * np.sin(f) ** .8; cx, cz = [(-1, 1), (1, 1), (1, -1), (-1, -1)][side]; ex, ez = [(1, 1), (1, -1), (-1, -1), (-1, 1)][side]
        x, z = r * o.w * (cx + (ex - cx) * s), r * o.d * (cz + (ez - cz) * s); nx, nz = [(0, 1), (1, 0), (0, -1), (-1, 0)][side]; b = 4 * s * (1 - s); k = -o.sag * b * np.sin(np.clip(t, 0, 1) * pi) ** .8 * 2 + (o.bulge if side == 0 else 0) * b ** .8 * np.cos(f) ** 1.5
        q = np.stack([x, y, z], -1); w = (noise(q * np.array([2.7, 1.9, 2.7]) + o.seed, o.seed) * .034 + noise(q * np.array([7, 3.4, 7]) + o.seed, o.seed + 1) * .013 - .02 * np.abs(noise(q * np.array([4.3, 1.5, 4.3]) + o.seed, o.seed + 2)) * np.sin(np.clip(t, 0, 1) * pi)) * np.sin(np.clip(t, .02, 1) * pi) ** .3 * np.clip(b * 1.6, .1, 1); k = k + w + out; up = np.sin(f) * .85
        return np.stack([x + nx * k * (1 - up * .5) + o.lean[0] * (y / o.h) ** 1.5, y + k * up, z + nz * k * (1 - up * .5) + o.lean[1] * (y / o.h) ** 1.5], -1)
    def cloth(o, m, side, t0=0., t1=1., out=0., a=11, b=11, slot=A, kind=FABRIC, col='white', low=None, sway=.35):
        s, t = np.meshgrid(S(0, 1, a), S(0, 1, b), indexing='ij'); lo = t0 if low is None else t0 + low * (4 * s * (1 - s)) ** .8; T = lo + (t1 - lo) * t; sheet(m, o.point(side, s, T, out), kind, slot, col, sway * 4 * s * (1 - s) * np.sin(np.clip(T, .05, 1) * pi)); return o
    def pole(o, m, side, r=.0075, out=.009, col='dark', slot=FIX, t1=.98): tube(m, o.point(side, 0., S(0, t1, 12), out), r, HARD, slot, col, 5)
    def patch(o, m, side, c, size, out, kind, slot=FIX, col='white', power=2.6, rim=None, a=26, foot=-1.):
        """A window or a door: a rounded field on the cloth, cut straight at `foot` (-1: not at all), with a zip round it."""
        g = np.arange(a) / a * 2 * pi; x = np.sign(np.cos(g)) * np.abs(np.cos(g)) ** (2 / power); y = np.maximum(np.sign(np.sin(g)) * np.abs(np.sin(g)) ** (2 / power), foot); q = S(0, 1, 4)[1:]; s, t = c[0] + np.outer(x, q) * size[0], np.clip(c[1] + np.outer(y, q) * size[1], .015, .97); P = o.point(side, s, t, out); mid = o.point(side, np.array([c[0]]), np.array([c[1]]), out); V = np.vstack([P.reshape(-1, 3), mid]); f = quads(a, 3, True).tolist() + [((i + 1) % a * 3, i * 3, len(V) - 1) for i in range(a)]; m.add(V, f, kind, slot, col, np.stack([V[:, 0] + V[:, 2] + 3, V[:, 1]], -1), .15, 70)
        if rim: e = np.vstack([P[:, 2], P[:1, 2]]); tube(m, e, .0055, HARD, FIX, rim, 4, caps=False)
def dome(m, w=2.1, d=2.1, h=1.3, seed=1, lean=(.055, .02), cap=.5, door=0, low=.13, ajar=False, **k):
    k = {**dict(sag=.075), **k}
    D = Dome(w, d, h, seed=seed, lean=lean, **k)
    for q in range(4): D.cloth(m, q, .0, low, .004, 7, 3, B); D.cloth(m, q, low, 1, 0, 11, 11, A); D.pole(m, q)
    if ajar: D.patch(m, door, (.5, .1), (.27, .5), .012, NET, FIX, 'black', 2.2, 'dark', foot=-.06); e = D.point(door, S(.225, .27, 9), S(.1, .5, 9), .05); tube(m, e, .035 + .012 * np.sin(S(0, 9, 9)), FABRIC, A, 'white', 7, .3); D.patch(m, door, (.67, .1), (.1, .42), .022, FABRIC, A, power=2.2, foot=-.06)
    else: D.patch(m, door, (.5, .1), (.27, .52), .013, FABRIC, A, power=2.2, rim='dark', foot=-.06); D.patch(m, door, (.5, .33), (.18, .22), .024, NET, FIX, 'dark', 2.2, 'grey', foot=-.05)
    D.patch(m, (door + 2) % 4, (.5, .36), (.17, .16), .016, NET, FIX, 'dark', 2.2, 'grey', foot=-.05)
    if cap:
        for q in range(4): D.cloth(m, q, cap, 1, .035, 9, 7, B, low=.12, sway=.6); 
    return D
def fly(m, w=2.26, d=1.72, h=1.25, seed=4):
    """A dome under a whole outer tent, with a porch to the street."""
    D = Dome(w, d, h, seed=seed, sag=.06, bulge=.27, lean=(-.06, -.03)); D0 = np.array([0, 0, -.13]); n = Mesh()
    for q in range(4): D.cloth(n, q, .03, 1, 0, 14 if q == 0 else 11, 12, A if q in (0, 2) else B); tube(n, D.point(q, 0., S(.03, .98, 12), .006), .007, FABRIC, B, 'dark', 4)
    D.patch(n, 0, (.5, .36), (.012, .3), .012, HARD, FIX, 'dark', 6, a=10); D.patch(n, 0, (.24, .4), (.09, .1), .014, FILM, FIX, 'clear', 3.2, 'grey')
    for s in (.0, .5, 1.): e = D.point(0, s, .03); tube(n, [e, e + [0, -.03, .05]], .006, PLAIN, FIX, 'dark', 3)
    m.put(n, at=D0); return D
def low(m, seed=7):
    """One person's tent: a hoop at the head, a smaller one at the feet."""
    X = S(-1.06, 1.06, 17); hd = lambda x: np.interp(x, [-1.06, -.78, -.2, .35, .72, 1.06], [.03, .52, .6, .83, .92, .06]); hw = lambda x: np.interp(x, [-1.06, -.78, .72, 1.06], [.2, .37, .5, .3]); a = S(0, pi, 15); P = np.array([[[x, hd(x) * math.sin(q) ** .82, math.cos(q) * hw(x) * (1 + .06 * math.sin(2 * q) ** 2)] for q in a] for x in X]); sg = np.sin(a)[None] * np.clip(np.minimum(np.abs(X + .78), np.abs(X - .72)) * 1.4, 0, 1)[:, None]; P[..., 1] -= sg * .05; P += (noise(P * np.array([4, 5, 5]) + seed, seed) * .022)[..., None] * unit(P * np.array([.2, 1, 1])) * np.sin(a)[None, :, None]
    sheet(m, P[:, ::-1], FABRIC, A, sway=.4 * sg); sheet(m, (P[4:14] * np.array([1, 1.015, 1.03]))[:, 4:11][:, ::-1] + [0, .02, 0], FABRIC, B, sway=.5 * sg[4:14, 4:11])
    for x in (-.78, .72): i = np.array([[x, hd(x) * math.sin(q) ** .82 + .012, math.cos(q) * hw(x) * 1.02] for q in a]); tube(m, i, .01, HARD, FIX, 'dark', 5)
    g = np.array([[.94, hd(.94) * math.sin(q) ** .82 * .82 + .05, math.cos(q) * hw(.94) * .62] for q in S(.25, pi - .25, 12)]); tube(m, g + [.03, 0, 0], .007, HARD, FIX, 'grey', 4)
def tall(m, seed=11):
    """A family tent with steep walls and a ridge."""
    w, d, h = 1.14, 1.05, 1.62; D = Dome(2 * w, 2 * d, h, n=3.6, sag=.07, seed=seed, lean=(.08, -.03))
    for q in range(4): D.cloth(m, q, 0, .07, .004, 8, 3, B); D.cloth(m, q, .07, 1, 0, 12, 13, A); D.pole(m, q, .013)
    for q in (1, 3): D.patch(m, q, (.5, .34), (.25, .12), .016, NET, FIX, 'dark', 4, 'grey')
    D.patch(m, 0, (.5, .06), (.24, .5), .014, FABRIC, A, 'dark', 3, 'grey', foot=-.05); D.patch(m, 0, (.5, .3), (.17, .2), .026, NET, FIX, 'dark', 3, 'grey', foot=-.05)
    for q in range(4): D.cloth(m, q, .62, 1, .045, 11, 6, B, low=.05, sway=.6)
def brick(m, at, yaw=0, col='red'): rbox(m, (.2, .065, .095), .008, PLAIN, FIX, col, at=at, yaw=yaw)
def drop(m, Q, solids, slot=A, kind=TARP, sway=.5, col='white', **k):
    P = fall(Q, solids, **k); a, b = P.shape[:2]; i, j = np.meshgrid(np.abs(S(-1, 1, a)), np.abs(S(-1, 1, b)), indexing='ij'); sheet(m, P, kind, slot, col, sway * np.clip(np.maximum(i, j) * 2 - 1.1, 0, 1) * np.clip(P[..., 1] * 3, 0, 1)); return P
def draped(m):
    n = Mesh(); D = dome(n, 2.02, 1.84, 1.2, seed=21, cap=0, lean=(-.05, .02)); body = Mesh(); [D.cloth(body, q, 0, 1, .02, 9, 9) for q in range(4)]; m.put(n, at=(0, 0, -.1))
    Q = turn(grid(-1.32, 1.32, -1.2, .92, 1.32, 38, 31).reshape(-1, 3), yaw=.09).reshape(38, 31, 3); P = drop(m, Q, [(turn(p, at=(0, 0, -.1)), f) for p, f in body.solid()], C, frames=75, stiff=20, bend=1.4, mass=.25)
    for i, j in ((3, 30), (34, 30), (0, 14), (37, 12)): p = P[i, j]; brick(m, (np.clip(p[0], -1.1, 1.1), 0, np.clip(p[2], -.98, 1.02)), i) if p[1] < .3 else tube(m, [p, [p[0] * 1.02, .01, min(p[2] + .16, 1.08)]], .004, PLAIN, FIX, 'rope', 3, .4, False)
def lean(m, w=2.4, d=1.68, h=1.72, seed=31):
    """A tarp tied to the wall, held up by a pole, a blanket for a side."""
    b, f = -d / 2 - .05, d / 2 - .04; n = 34; Q = np.array([[[x, h + (.62 - h) * t ** 1.05 if t < .93 else .62 - (t - .93) / .07 * .5, b + (f - b) * min(t / .93, 1)] for t in S(0, 1, 27)] for x in S(-w / 2, w / 2, n)]); pins = [(i, 0) for i in (0, 1, 8, 9, 17, 18, 25, 26, n - 2, n - 1)] + [(0, 24), (0, 25), (n - 1, 24), (n - 1, 25), (12, 25)]
    P = fall(Q, pins=pins, frames=60, stiff=14, bend=1., mass=.3, grow=.05, ground=True); i, j = np.meshgrid(np.abs(S(-1, 1, n)), S(0, 1, 27), indexing='ij'); sheet(m, P, TARP, A, sway=.55 * np.sin(j * pi) ** .7 + .3 * (j > .95))
    for k in (0, 8, 17, 25, n - 1): p = P[k, 0]; tube(m, [p, p + [0, .09, -.04]], .005, PLAIN, FIX, 'rope', 4, 0, False)
    for k in (0, 12, n - 1): p = P[k, 25]; tube(m, [[p[0] * .99, 0, p[2] + .01], p + [0, .05, 0]], .014, WOOD, FIX, 'wood', 6); tube(m, [p, [p[0] * 1.0, .02, f + .03]], .004, PLAIN, FIX, 'rope', 3, .2, False)
    Z = S(b + .03, f - .06, 21); Y = S(0, 1, 15); top = np.interp(Z, P[-1, :25, 2], P[-1, :25, 1]) - .02; C0 = np.array([[[w / 2 - .02 + .015 * math.sin(i * 1.9), top[i] * (1 - y) + .02 * y, Z[i]] for y in Y] for i in range(21)]); R = fall(C0, pins=[(i, 0) for i in range(0, 21, 4)], frames=45, stiff=9, bend=.35, grow=.07, ground=True); sheet(m, R, WOOL, B, sway=.35 * np.tile(Y, (21, 1)), flip=True)
    bed(m, at=(-.12, 0, -.3), w=1.8, d=.7, seed=3); bags(m, 2, at=(.75, 0, .32), s=.8); rbox(m, (.36, .27, .32), .02, LATTICE, B, at=(-.92, 0, .45), yaw=.2)
def leanlow(m):
    """Low roof over a bed: tarp from the wall over a cart's height down to crates."""
    w, d, h = 1.92, 1.18, 1.16; b, f = -d / 2 - .05, d / 2 - .02; n = 30; Q = np.array([[[x, h - (h - .05) * t ** 1.5, b + (f - b) * t ** .8] for t in S(0, 1, 22)] for x in S(-w / 2, w / 2, n)]); pins = [(i, 0) for i in (0, 1, 9, 10, 19, 20, n - 2, n - 1)] + [(i, 21) for i in (0, 10, 20, n - 1)]
    box = Mesh(); rbox(box, (.4, .62, .35), .03, PLAIN, at=(.55, 0, -.1)); rbox(box, (.36, .5, .3), .03, PLAIN, at=(-.45, 0, .02)); P = fall(Q, box.solid(), pins, frames=65, stiff=11, bend=.7, mass=.35, grow=.06); j = np.tile(S(0, 1, 22), (n, 1)); sheet(m, P, TARP, A, sway=.4 * np.sin(j * pi)); T = P[4:18, 5:16] + [0, .02, .01]; sheet(m, T, WOOL, B, sway=.3 * np.sin(j[4:18, 5:16] * pi))
    for k in (0, 9, 19, n - 1): p = P[k, 0]; tube(m, [p, p + [0, .08, -.03]], .005, PLAIN, FIX, 'rope', 4, 0, False)
    for k in (0, 10, 20, n - 1): p = P[k, 21]; brick(m, (p[0] * .97, .01, min(p[2], f - .02)), k * .4, 'grey' if k % 3 else 'red')
    rbox(m, (.4, .3, .34), .02, LATTICE, FIX, 'green', at=(.55, 0, -.1)); m.put(quilt(.62, 1.5, 5), yaw=pi / 2, at=(-.15, .03, -.12))
# ------------------------------------------------------------------ beds and cloth
def card(m, w, d, at=(0, 0, 0), yaw=0, col='card', seed=0, tilt=0, roll=0):
    P = grid(-w / 2, w / 2, -d / 2, d / 2, 0, 9, 7); P[..., 1] = .012 + np.maximum(0, noise(P * 2.4 + seed * 3.3, seed)) * .025 + np.abs(P[..., 0] / w * 2) ** 6 * .015; e = P.copy(); e[..., 1] -= .008; f = quads(9, 7); m.add(turn(P.reshape(-1, 3), yaw, tilt, roll, at), f[:, ::-1], CARD, FIX, col, P[..., [0, 2]].reshape(-1, 2) + 1.5, 0, 40)
    r = [(i, 0) for i in range(9)] + [(8, j) for j in range(1, 7)] + [(i, 6) for i in range(7, -1, -1)] + [(0, j) for j in range(5, 0, -1)]; V = np.array([[P[q], e[q]] for q in r]); m.add(turn(V.reshape(-1, 3), yaw, tilt, roll, at), quads(len(r), 2, True), CARD, FIX, 'card2', V[..., [0, 2]].reshape(-1, 2) + 1.5, 0, 40)
def quilt(w=.68, l=1.85, seed=0):
    """An empty sleeping bag: sewn in ribs, opened at the head."""
    m = Mesh(); a, b = 58, 11; u, v = np.meshgrid(S(0, 1, a), S(-1, 1, b), indexing='ij'); half = w / 2 * np.interp(u, [0, .06, .3, .85, 1], [.55, .72, .88, 1, .94]); rib = np.abs(np.sin(u * pi * 19 + .35 * np.sin(v * 2 + u * 9))) ** .5; H = (.062 + .026 * rib) * (1 - np.abs(v) ** 3.2) + .012; q = np.stack([v * half, H, u * l - l / 2], -1); H = H + noise(q * np.array([5, 1, 3]) + seed, seed) * .05 * (1 - v ** 4); x = q[..., 0] + np.sin(u * 5 + seed) * .05; P = np.stack([x, np.maximum(H, .012), q[..., 2]], -1); sheet(m, P, QUILT, B, flip=True); k = P[51:, :]; f = k[:, ::-1].copy(); f[..., 1] += .03 + .05 * S(0, 1, 7)[:, None]; f[..., 2] -= np.linspace(0, .16, 7)[:, None]; sheet(m, f[:, 1:10], WOOL, C); return m
def pillow(m, at, yaw=0, col='pale', s=1.): rbox(m, (.5 * s, .1, .32 * s), .045, WOOL, FIX, col, 2, .035, at, .02, int(at[0] * 9 + 5), yaw=yaw)
def bed(m, at=(0, 0, 0), w=1.9, d=.74, seed=0):
    n = Mesh(); card(n, w * .98, d, (0, 0, 0), .02, seed=seed); card(n, w * .5, d * .9, (-.3, .014, .02), -.05, 'card2', seed + 1); n.put(quilt(d * .82, w * .86, seed), yaw=pi / 2, at=(.02, .035, .0)); pillow(n, (w * .5 - .2, .05, 0), pi / 2 + .1, s=min(1, d / .7)); m.put(n, at=at)
def blanket(m, solids, w, l, y, slot, at=(0, 0), yaw=0., kind=WOOL, seed=0, sway=.0, res=26, **k):
    a = max(6, int(res * w / max(w, l))); b = max(6, int(res * l / max(w, l))); Q = grid(-w / 2, w / 2, -l / 2, l / 2, 0, a, b); Q[..., 1] = y + noise(Q * 2 + seed, seed) * .05; Q = turn(Q.reshape(-1, 3), yaw, 0, 0, (at[0], 0, at[1])).reshape(a, b, 3); return drop(m, Q, solids, slot, kind, sway, **{**dict(frames=55, stiff=7, bend=.25, mass=.4, thick=.01, selfc=True), **k})
def under(m, b, slot):
    for P, F, kind, sl, col, *k in b.parts: m.parts.append((P * [.985, .99, .985], F, PLAIN, slot, col, *k))
def heap(m):
    b = Mesh(); rbox(b, (.55, .22, .4), .09, PLAIN, bulge=.05, at=(-.1, 0, 0)); rbox(b, (.4, .3, .34), .1, PLAIN, bulge=.05, at=(.22, .0, -.04), yaw=.4); under(m, b, C); blanket(m, b.solid(), .92, .74, .42, A, (-.02, 0), .2, seed=1); c = Mesh(); rbox(c, (.5, .34, .36), .12, PLAIN, at=(.03, 0, 0)); blanket(m, c.solid(), .62, .6, .5, B, (.06, .02), .9, seed=5, res=22); pillow(m, (-.24, .27, -.02), .5, 'pale', .7)
def matt(m): card(m, 1.82, .8, (0, 0, 0), .01, seed=4); card(m, .8, .74, (.42, .016, 0), .06, 'card2', 7); b = Mesh(); rbox(b, (.5, .06, .4), .03, PLAIN, at=(.55, .02, 0)); rbox(b, (.9, .03, .5), .015, PLAIN, at=(-.3, .02, 0)); blanket(m, b.solid(), 1.25, .68, .2, A, (-.18, 0), .06, seed=8, res=30); pillow(m, (.62, .035, .0), pi / 2 - .15); shoes(m, (-.76, .03, .2), .3)
def shoes(m, at, yaw):
    for q in (-.06, .06): n = Mesh(); rbox(n, (.09, .025, .27), .012, RUBBER, FIX, 'pale'); rbox(n, (.085, .075, .15), .035, PLAIN, FIX, 'dark', 2, .008, (0, .02, -.055)); rbox(n, (.08, .045, .13), .022, PLAIN, FIX, 'dark', 2, .008, (0, .02, .06)); m.put(n, yaw=q * 2, at=(q, 0, q * .4)) if False else m.put(n, yaw=yaw + q * 2, at=(at[0] + q * math.cos(yaw), at[1], at[2] - q * math.sin(yaw)))
def boards(m):
    for k, (w, h, x, y) in enumerate(((.98, .72, 0, .0), (.7, .92, -.12, .03), (.55, .6, .2, .06))): n = Mesh(); card(n, w, h, (0, 0, 0), seed=k + 2, col='card' if k != 1 else 'card2'); m.put(n, 1, tilt=pi / 2 - .13, roll=0, at=(x, h / 2 * .992, -.075 + y + (h / 2 - .36) * -.13 + .05))
# ------------------------------------------------------------------ carts, bags, bottles
def bottles(m, n, box, y, seed=0):
    g = np.random.default_rng(seed)
    for k in range(n): x, z = g.uniform(-1, 1) * box[0], g.uniform(-1, 1) * box[1]; s = g.uniform(.8, 1.1); lathe(m, np.array([[.0, 0], [.032, .005], [.034, .13], [.013, .2], [.013, .235], [0, .236]]) * s, HARD if k % 3 else PLAIN, FIX, ['bottle', 'clear', 'clear', 'amber', 'skyb'][k % 5], 7, (x, y + g.uniform(0, .05), z), 60, tilt=g.uniform(-1.2, 1.2), roll=g.uniform(-.8, .8))
def bags(m, n=4, at=(0, 0, 0), s=1.):
    L = [(.27, .5, 'black', FIX, -.26, -.08, FILM), (.23, .42, 'white', FIX, .16, .1, FILM), (.25, .46, 'white', B, .3, -.14, PLAIN), (.19, .34, 'skyb', FIX, -.03, .19, FILM)][:n]; q = Mesh()
    for k, (r, h, c, sl, x, z, kind) in enumerate(L): bag(q, r, h, kind, sl, c, k + 3, at=(x, 0, z), yaw=k * 1.3)
    m.put(q, s, at=at)
def wire(m, a, b, c, d):
    """A side of the basket: a mesh of wires (drawn with holes) between four corners."""
    a, b, c, d = map(np.array, (a, b, c, d)); m.add([a, b, c, d], [(0, 1, 2), (0, 2, 3)], WIRE, FIX, 'steel', [(0, 0), (np.linalg.norm(b - a), 0), (np.linalg.norm(b - a), np.linalg.norm(c - b)), (0, np.linalg.norm(d - a))], 0)
def basket(m):
    """The cart itself. Handle at -x."""
    T = [(-.4, .98, .27), (.43, .9, .21)]; U = [(-.33, .5, .21), (.37, .56, .17)]; P = lambda q, s: np.array([q[0], q[1], q[2] * s]); (a, b), (c, d) = T, U
    for s in (-1, 1): wire(m, P(c, s), P(d, s), P(b, s), P(a, s)); tube(m, [P(a, s), P(b, s)], .008, n=5); tube(m, [P(c, s), P(d, s)], .006, n=4); tube(m, curve([P((-.47, 1.0, .25), s), P((-.4, .95, .25), s), P((-.36, .5, .22), s), P((-.32, .2, .23), s), P((-.3, .14, .23), s), P((.38, .13, .17), s)], 14), .011, n=6); tube(m, curve([P((-.3, .4, .22), s), P((.2, .36, .19), s), P((.36, .3, .18), s), P((.38, .13, .17), s)], 8), .009, n=5)
    wire(m, P(d, -1), P(d, 1), P(b, 1), P(b, -1)); wire(m, P(c, 1), P(c, -1), P(a, -1), P(a, 1)); wire(m, P(c, -1), P(d, -1), P(d, 1), P(c, 1)); wire(m, (-.28, .16, -.2), (.34, .15, -.16), (.34, .15, .16), (-.28, .16, .2)); tube(m, [P(b, -1), P(b, 1)], .008, n=5); tube(m, [P(a, -1), P(a, 1)], .008, n=5); tube(m, [(-.47, 1.0, -.25), (-.47, 1.0, .25)], .017, HARD, B, 'red', 7)
    for x, z in ((-.28, .23), (.36, .17)):
        for s in (-1, 1): lathe(m, [(0, -.014), (.05, -.014), (.06, -.008), (.06, .008), (.05, .014), (0, .014)], RUBBER, FIX, 'dark', 10, (x, .061, z * s), 40, tilt=pi / 2, yaw=.4 * s); tube(m, [(x, .06, z * s), (x + .015, .14, z * s)], .013, METAL, FIX, 'grey', 4)
def cart(m):
    basket(m); bag(m, .22, .5, FILM, FIX, 'black', 11, at=(-.14, .56, -.02)); bag(m, .19, .42, FILM, FIX, 'white', 12, at=(.2, .58, .03), yaw=1); b = Mesh(); rbox(b, (.66, .22, .36), .08, PLAIN, at=(0, .72, 0)); under(m, b, C); blanket(m, b.solid(), .62, .72, 1.05, A, (.02, 0), .1, seed=3, res=22, ground=False, frames=45); bag(m, .15, .36, PLAIN, B, 'white', 14, at=(-.45, .56, .1)); chair_folded(m, (.02, .36, .27)); bottles(m, 7, (.22, .12), .19, 3)
def chair_folded(m, at): n = Mesh(); [tube(n, [(x, 0, .0), (x * .8, .8, .02)], .009, METAL, FIX, 'grey', 5) for x in (-.08, .02, .1)]; rbox(n, (.2, .5, .05), .022, PLAIN, C, at=(0, .24, .0)); m.put(n, roll=1.1, at=(at[0] + .33, at[1], at[2]))
def cartfull(m):
    basket(m); b = Mesh(); rbox(b, (.78, .42, .46), .14, PLAIN, bulge=.05, at=(-.02, .92, 0)); rbox(b, (.5, .3, .36), .13, PLAIN, at=(-.08, 1.18, .0)); rbox(b, (.3, .2, .3), .09, PLAIN, at=(.2, 1.16, .02)); under(m, b, C); rbox(m, (.7, .4, .36), .1, PLAIN, FIX, 'grey', at=(-.01, .56, 0)); P = blanket(m, b.solid(), 1.25, 1.04, 1.6, A, (0, 0), .05, TARP, 6, .35, 34, ground=False, frames=60, stiff=14, bend=.7)
    for x in (-.26, .16): a = S(0, 2 * pi, 19); tube(m, np.stack([x + .03 * np.sin(a * 2), 1.14 + .33 * np.sin(a) + (.02 if x > 0 else .05), .3 * np.cos(a)], -1), .006, PLAIN, FIX, 'rope', 4, caps=False)
    bag(m, .2, .48, FILM, FIX, 'black', 21, at=(.44, .42, .02)); bag(m, .16, .42, FILM, FIX, 'clear', 22, at=(-.1, .5, .3)); bag(m, .15, .36, PLAIN, B, 'white', 23, at=(-.47, .55, -.12)); bag(m, .14, .36, FILM, FIX, 'skyb', 24, at=(.22, .46, .27)); bottles(m, 9, (.24, .13), .19, 5); bag(m, .19, .4, PLAIN, C, 'white', 27, at=(.0, .53, 0))
def cases(m):
    def case(n, w, h, d, slot): rbox(n, (w, h, d), .035, PLAIN, slot, 'navy', 2, .012, (0, .04, 0)); [tube(n, [(x, h + .03, -d * .3), (x, h + .3, -d * .3)], .007, METAL, FIX, 'grey', 5) for x in (-w * .3, w * .3)]; tube(n, [(-w * .3 - .01, h + .3, -d * .3), (w * .3 + .01, h + .3, -d * .3)], .013, HARD, FIX, 'dark', 6); [lathe(n, [(0, -.012), (.03, -.012), (.03, .012), (0, .012)], RUBBER, FIX, 'dark', 8, (x, .03, z), roll=pi / 2) for x in (-w * .4, w * .4) for z in (-d * .3, d * .3)]; rbox(n, (w * .7, h * .42, .02), .01, PLAIN, slot, 'navy', 1, .012, (0, .1, d / 2)); tube(n, [(-w * .42, h * .97, d / 2 - .01), (w * .42, h * .97, d / 2 - .01)], .005, HARD, FIX, 'grey', 4)
    a = Mesh(); case(a, .42, .62, .24, A); m.put(a, yaw=.12, at=(-.16, 0, -.06)); b = Mesh(); case(b, .34, .48, .2, B); m.put(b, yaw=-.3, at=(.23, 0, .02)); d = Mesh(); rbox(d, (.44, .2, .22), .09, PLAIN, C, 'olive', 2, .02, lump=.02, seed=4); tube(d, curve([(-.1, .17, .1), (-.06, .3, .03), (.06, .3, .03), (.1, .17, .1)], 9), .009, PLAIN, FIX, 'dark', 4); m.put(d, yaw=.1, at=(-.16, .655, -.02)) if False else m.put(d, yaw=.15, at=(-.05, 0, .16))
def crate(m, at, yaw=0, slot=B, col='white', up=True):
    w, h, d, t = .33, .28, .33, .012; n = Mesh(); X, Z = w / 2, d / 2; W = lambda a, b, c, e, k: n.add([a, b, c, e], [(0, 1, 2), (0, 2, 3)], k, slot, col, [(0, 0), (w, 0), (w, h), (0, h)], 0)
    for q in (0, t):
        x, z = X - q, Z - q; W((-x, 0, z), (x, 0, z), (x, h, z), (-x, h, z), LATTICE); W((x, 0, -z), (-x, 0, -z), (-x, h, -z), (x, h, -z), LATTICE); W((x, 0, z), (x, 0, -z), (x, h, -z), (x, h, z), LATTICE); W((-x, 0, -z), (-x, 0, z), (-x, h, z), (-x, h, -z), LATTICE)
    W((-X, .01, Z), (-X, .01, -Z), (X, .01, -Z), (X, .01, Z), LATTICE)
    for y in (.014, h - .014): o = [(-X, Z), (X, Z), (X, -Z), (-X, -Z)]; [rbox(n, ((w + .012), .028, .016), .005, HARD, slot, col, at=(0, y - .014, s * Z)) for s in (-1, 1)]; [rbox(n, (.016, .028, d + .012), .005, HARD, slot, col, at=(s * X, y - .014, 0)) for s in (-1, 1)]
    for x in (-X, X): [rbox(n, (.024, h, .024), .005, HARD, slot, col, at=(x, 0, z)) for z in (-Z, Z)]
    m.put(n, yaw=yaw, at=at) if up else m.put(n, roll=pi, yaw=yaw, at=(at[0], at[1] + h, at[2]))
def crates(m): crate(m, (0, 0, 0), .05, B); crate(m, (.01, .285, -.005), -.12, FIX, 'blue'); rbox(m, (.25, .1, .2), .04, PLAIN, C, 'white', 2, .02, (0, .48, 0), lump=.02); bottles(m, 3, (.07, .07), .44, 8); bag(m, .1, .2, FILM, FIX, 'white', 41, at=(.05, .5, -.05))
def stool(m): crate(m, (0, 0, 0), .1, B, up=False); rbox(m, (.33, .05, .31), .024, WOOL, A, 'white', 2, .015, (0, .282, 0), lump=.012, yaw=.16)
def chair(m):
    w, d = .27, .25; F = [(-w, d), (w, d), (w, -d), (-w, -d)]
    for i in range(4): a, b = np.array(F[i]), np.array(F[(i + 1) % 4]); tube(m, [(a[0], .02, a[1]), (b[0] * .92, .41, b[1] * .92)], .008, METAL, FIX, 'dark', 5); tube(m, [(b[0], .02, b[1]), (a[0] * .92, .41, a[1] * .92)], .008, METAL, FIX, 'dark', 5); rbox(m, (.045, .025, .045), .01, HARD, FIX, 'dark', at=(a[0], 0, a[1]))
    for s in (-1, 1): tube(m, [(s * .25, .4, .23), (s * .27, .62, .25)], .009, METAL, FIX, 'dark', 5); tube(m, [(s * .25, .4, -.23), (s * .29, .92, -.29)], .009, METAL, FIX, 'dark', 5); sheet(m, np.array([[[s * .3, .625, .27 - t * .52], [s * .285, .612 - .02 * math.sin(t * pi), .27 - t * .52], [s * .22, .625, .27 - t * .52]] for t in S(0, 1, 6)]), PLAIN, A)
    seat = np.array([[[x * .27 * (1 - .06 * math.sin(t * pi)), np.interp(t, [0, .42, .52, 1], [.42, .37, .4, .92]) - (.075 * (1 - x * x) if t < .5 else .0), np.interp(t, [0, .42, .52, 1], [.25, -.12, -.2, -.29]) - (.05 * (1 - x * x) if t > .45 else 0)] for x in S(-1, 1, 9)] for t in S(0, 1, 17)]); sheet(m, seat, PLAIN, A, sway=.1); u = seat[1:8] - [0, .006, 0]; sheet(m, u, PLAIN, FIX, 'dark', flip=True)
def wheel(m, x, r=.335, z=0): a = S(0, 2 * pi, 29); tube(m, np.stack([x + r * np.cos(a), r + .005 + r * np.sin(a) * .985, z + 0 * a], -1), .02, RUBBER, FIX, 'black', 6, caps=False); q = r - .022; m.add([(x - q, r + .005 - q, z), (x + q, r + .005 - q, z), (x + q, r + .005 + q, z), (x - q, r + .005 + q, z)], [(0, 1, 2), (0, 2, 3)], SPOKE, FIX, 'steel', [(0, 0), (1, 0), (1, 1), (0, 1)]); tube(m, [(x, r, z - .05), (x, r, z + .05)], .02, METAL, FIX, 'grey', 7)
def bike(m):
    n = Mesh(); R = (-.52, .34); H = (.52, .34); bb = (-.1, .29); st = (-.24, .76); hd = (.33, .82); hl = (.37, .68); L = lambda a, b, r=.017, sl=A, z=0, z2=None: tube(n, [(a[0], a[1], z), (b[0], b[1], z if z2 is None else z2)], r, HARD, sl, 'dark', 7)
    wheel(n, R[0]); wheel(n, H[0]); L(bb, st); L(bb, hl, .02); L(st, hd, .018); L(hd, hl, .021)
    for z in (-.05, .05): L(R, bb, .009, A, z, z * .5); L(R, st, .008, A, z, z * .3); L(hl, H, .012, A, z * .6, z)
    L(st, (-.27, .92), .013, FIX); rbox(n, (.25, .05, .13), .024, RUBBER, FIX, 'dark', 2, .01, (-.27, .91, 0)); L(hd, (.31, .98), .013, FIX); tube(n, curve([(.27, 1.02, -.3), (.33, 1.03, -.15), (.33, 1.0, 0), (.33, 1.03, .15), (.27, 1.02, .3)], 13), .012, METAL, FIX, 'grey', 6); [tube(n, [(.27, 1.02, s * .3), (.31, 1.027, s * .2)], .017, RUBBER, FIX, 'black', 6) for s in (-1, 1)]
    a = S(0, 2 * pi, 15); tube(n, np.stack([bb[0] + .095 * np.cos(a), bb[1] + .095 * np.sin(a), 0 * a + .05], -1), .006, METAL, FIX, 'grey', 4, caps=False); tube(n, [(R[0], .385, .05), (bb[0], bb[1] + .095, .05)], .005, RUBBER, FIX, 'dark', 4); tube(n, [(R[0], .305, .05), (bb[0], bb[1] - .095, .05)], .005, RUBBER, FIX, 'dark', 4)
    for s in (-1, 1): e = (bb[0] + s * .11, bb[1] + s * .125); tube(n, [(*bb, s * .07), (*e, s * .075)], .009, METAL, FIX, 'grey', 5); rbox(n, (.09, .02, .07), .008, HARD, FIX, 'dark', at=(e[0], e[1] - .01, s * .115))
    [tube(n, [(-.3, .74, z), (-.68, .74, z), (-.53, .36, z)], .006, METAL, FIX, 'grey', 4) for z in (-.06, .06)]; rbox(n, (.36, .2, .3), .08, PLAIN, B, 'white', 2, .03, (-.5, .75, 0), .03, 3); bag(n, .13, .34, FILM, FIX, 'black', 31, at=(-.5, .4, .16)); rbox(n, (.3, .3, .12), .04, PLAIN, C, 'olive', 2, .02, (-.5, .4, -.13), .015, 6); bag(n, .12, .36, FILM, FIX, 'white', 33, at=(.34, .68, .16)); [tube(n, np.stack([-.5 + 0 * a + d, .84 + .13 * np.sin(a), .17 * np.cos(a)], -1), .005, RUBBER, FIX, 'red', 4, caps=False) for d in (-.08, .08)]
    m.put(n, tilt=-.16, at=(0, 0, .05))
def bucket(m): P = [(0, .012), (.125, .012), (.13, 0), (.133, .01), (.148, .34), (.156, .34), (.158, .365), (.15, .37), (.143, .36), (.125, .03), (0, .03)]; lathe(m, P, HARD, FIX, 'white', 18, (-.11, 0, -.01)); a = S(0, pi, 11); tube(m, np.stack([-.11 + .155 * np.cos(a), .345 - .1 * np.sin(a), .0 + .13 * np.sin(a)], -1), .003, METAL, FIX, 'steel', 4); lathe(m, [(0, 0), (.1, 0), (.112, .012), (.112, .06), (.106, .07), (.112, .08), (.112, .21), (.09, .26), (.03, .29), (.028, .32), (.033, .32), (.033, .345), (0, .346)], HARD, FIX, 'skyb', 14, (.16, 0, .04)); lathe(m, [(0, .28), (.05, .281), (.062, .3), (.055, .33), (0, .345)], WOOL, FIX, 'pale', 9, (-.13, .03, .02))
def leaf(m, p, yaw, l, w, up, droop, col): t = S(0, 1, 5); r = l * (1 - .15 * t) * t; P = [[[math.sin(yaw) * r[i] + math.cos(yaw) * s * w * math.sin(pi * min(1, t[i] * .93 + .07)) ** .8, up * l * t[i] - droop * l * t[i] ** 2 + abs(s) * .15 * w, math.cos(yaw) * r[i] - math.sin(yaw) * s * w * math.sin(pi * min(1, t[i] * .93 + .07)) ** .8] for s in (-1, 0, 1)] for i in range(5)]; sheet(m, np.array(P) + p, LEAF, FIX, col, sway=np.outer(t, [1, 1, 1]) * .7)
def plant(m):
    lathe(m, [(0, 0), (.1, 0), (.11, .01), (.14, .19), (.155, .19), (.157, .235), (.142, .235), (.138, .2), (0, .2)], PLAIN, FIX, 'clay', 16); lathe(m, [(0, .206), (.137, .2)], PLAIN, FIX, 'soil', 12); g = np.random.default_rng(5)
    for k in range(17): h = .02 + .3 * (k / 17) ** 1.2; leaf(m, (g.normal() * .012, .2 + h, g.normal() * .012), k * 2.4, g.uniform(.17, .25) * (1.1 - k / 40), .038, g.uniform(.5, 1.1), g.uniform(.5, .9), 'leaf' if k % 3 else 'leaf2')
    for k in range(4): a = k * 1.7; tube(m, [(0, .19, 0), (.03 * math.cos(a), .38, .03 * math.sin(a)), (.05 * math.cos(a), .52, .05 * math.sin(a))], .006, LEAF, FIX, 'leaf2', 4)
def flag(m):
    crate(m, (0, 0, 0), .2, FIX, 'grey') if False else lathe(m, [(0, 0), (.1, 0), (.12, .24), (.13, .25), (.115, .25), (.1, .03), (0, .03)], HARD, FIX, 'grey', 12); lathe(m, [(0, .2), (.114, .19)], PLAIN, FIX, 'soil', 10); top = np.array([.03, 1.42, .02]); tube(m, [(0, .04, 0), top], .009, WOOD, FIX, 'wood', 6); u, v = np.meshgrid(S(0, 1, 13), S(0, 1, 6), indexing='ij'); L = .4; P = np.stack([top[0] + .009 + u * L * .92, top[1] - .02 - v * .27 * (1 - u * .72) - u * .045 - .135 * u * .72 * 0, top[2] + .03 * np.sin(u * 7 + v) * u], -1); sheet(m, P, PLAIN, A, sway=.2 + 1.6 * u)
def bagsm(m): bags(m, 4)
def bedm(m): bed(m)
MODELS = dict(dome=dome, fly=fly, pup=lambda m: dome(m, 2.08, 1.42, 1.1, 9, (-.07, -.03), .42, low=.11, sag=.085, ajar=True), low=low, tall=tall, draped=draped, lean=lean, leanlow=leanlow, cart=cart, cartfull=cartfull, bed=bedm, heap=heap, card=boards, cases=cases, crates=crates, stool=stool, chair=chair, bike=bike, bags=bagsm, bucket=bucket, plant=plant, flag=flag, mat=matt)
def shade(P, N, F, part, n=56):
    """How open each corner is to the sky and the street, 0..1, over a floor. Turns parts that were built inside out (N, F change)."""
    V = np.vstack([P, [[-9, 0, -9], [9, 0, -9], [9, 0, 9], [-9, 0, 9]]]); k = len(P); G = np.vstack([F, [[k, k + 2, k + 1], [k, k + 3, k + 2]]]); t = BVHTree.FromPolygons([Vector(p) for p in V], G.tolist()); i = np.arange(n) + .5; f = np.arccos(1 - 2 * i / n); a = pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(a) * np.sin(f), np.cos(f), np.sin(a) * np.sin(f)], -1); 
    def open(q, m):
        c = D @ m; s = w = 0.
        for e in np.nonzero(c > .05)[0]: d = t.ray_cast(Vector(P[q] + m * .006 + D[e] * .003), Vector(D[e]), 1.1)[3]; w += c[e]; s += c[e] * (1 if d is None else min(1, d / 1.1) ** .7)
        return s / w if w else 1
    for g in range(part.max() + 1):
        v = np.nonzero(part == g)[0]; some = v[::max(1, len(v) // 24)]
        if np.mean([open(q, -N[q]) - open(q, N[q]) for q in some]) > .02: N[v] *= -1; f = part[F[:, 0]] == g; F[f] = F[f][:, ::-1]
    return np.array([open(q, N[q]) for q in range(len(P))])
def main():
    out, *only = sys.argv[sys.argv.index('--') + 1:]; only = only[0].split(',') if only else list(MODELS); os.makedirs(out, exist_ok=True)
    for name in only:
        bpy.ops.wm.read_factory_settings(use_empty=True); m = Mesh(); MODELS[name](m); P, N, U, K, L, C0, W, part, F = m.done(); o = shade(P, N, F, part); lo, hi = P.min(0), P.max(0); d = os.path.join(out, name)
        np.savez(d + '.npz', P=P, N=N, U=U, K=K, L=L, C=C0, W=W, F=F, O=o); head = np.array([len(P), len(F)], np.uint32); open(d + '.raw', 'wb').write(head.tobytes() + b''.join(np.asarray(x, np.float32).tobytes() for x in (P, N, U, K, L, C0, W, o)) + F.astype(np.uint32).tobytes())
        print(f'MODEL {name:9s} {len(P):5d} points {len(F):5d} triangles  x {lo[0]:.2f}..{hi[0]:.2f}  y {lo[1]:.2f}..{hi[1]:.2f}  z {lo[2]:.2f}..{hi[2]:.2f}  open {o.mean():.2f}', flush=True)
main()
