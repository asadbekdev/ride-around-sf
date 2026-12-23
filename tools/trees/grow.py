"""Grows the trees: 2-5 of each kind, near (about 5000 triangles) and light (about 600). Writes public/trees/trees.bin; src/features/trees/grow.ts turns it back into meshes.
A tree is chains of rings (bark), cards that carry a picture of a twig (leaves), and for palms and cordylines plain triangles. Crowns are made of clumps: spots in them pull the branches out of
the trunk (space colonisation), and twigs sit on the spots. y is up, the wind comes from -x. Usage: .venv/bin/python tools/trees/grow.py [name ...]"""
import json, os, pickle, sys, time
import numpy as np
from scipy.spatial import cKDTree
from scipy.cluster.vq import kmeans2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT + '/pipeline'); from common import pack
KINDS = ['plane','evergreen','blossom','ginkgo','palm_fan','palm_feather','eucalyptus','cypress','pine','olive','cordyline','redwood']
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); UP = np.array([0., 1, 0])
def ball(rng, n, lo=0.): v = unit(rng.standard_normal((n, 3))); return v * (rng.uniform(lo ** 3, 1, n) ** (1 / 3))[:, None]
def smooth(p, k=1):
    for _ in range(k): q = p.copy(); q[1:-1] = p[1:-1] * .5 + (p[:-2] + p[2:]) * .25; p = q
    return p
def wander(rng, a, b, n, amp):
    """A line from a to b that wobbles a little."""
    t = np.linspace(0, 1, n)[:, None]; p = a + (b - a) * t; w = np.cumsum(rng.normal(0, 1, (n, 3)), 0); w -= w[0]; w -= w[-1] * t; return p + w * amp / np.sqrt(n) * (1, .3, 1)

def share(layer):
    """How much of each of a layer's four pictures is leaf."""
    from PIL import Image; a = np.asarray(Image.open(f'{ROOT}/shots/trees/atlas/a{layer:02d}.png')) > 127; return np.array([a[:256, :256].mean(), a[:256, 256:].mean(), a[256:, :256].mean(), a[256:, 256:].mean()])
class Tree:
    def __init__(s, kind, name, d, H, seed): s.kind, s.name, s.d, s.H, s.rng = KINDS.index(kind), name, d, H, np.random.default_rng(seed); s.chains = []; s.cards = []; s.raw = [[], []]; s.per = 1; s.tile = 1.; s.dense = 1.; s.leaf = 12 + s.kind; s.budget = (1700, 230); s.knobs = False
    # -- wood
    def colonise(s, trunk, spots, step, kill, up=.15, r0=.006, power=2.35, wob=.12, reach=9, base=None, limbs=()):
        """Branches grow from the trunk towards the spots."""
        P = list(trunk); par = [i - 1 for i in range(len(P))]; todo = np.asarray(spots, float); dirs = [UP] * len(P); top = len(P) - 1
        for q in limbs:
            a = top
            for v in q: dirs.append(unit(v - P[a])); P.append(v); par.append(a); a = len(P) - 1
        for it in range(260):
            if not len(todo): break
            t = cKDTree(np.array(P)); d, i = t.query(todo); live = d > kill; todo, d, i = todo[live], d[live], i[live]
            if not len(todo): break
            near = d < max(reach, d.min() + .1); pull = {}
            for k, j in zip(np.flatnonzero(near), i[near]): pull.setdefault(j, []).append(k)
            n0 = len(P)
            for j, ks in pull.items():
                v = unit(unit(todo[ks] - P[j]).mean(0) + .55 * dirs[j] + up * UP + s.rng.normal(0, wob, 3)); q = P[j] + v * step
                P.append(q); par.append(j); dirs.append(v)
            if len(P) == n0: break
        P = np.array(P); n = len(P); kids = [[] for _ in range(n)]; [kids[p].append(i) for i, p in enumerate(par) if p >= 0]; r = np.zeros(n); load = np.zeros(n)
        for i in range(n - 1, -1, -1): load[i] = 1 if not kids[i] else sum(load[k] for k in kids[i])
        r = r0 * load ** (1 / power); R = base or s.d * .0127; f = np.log(R / r[0]) if r[0] < R else 0; r = r * np.exp(f * np.clip((np.log(r / r0) / np.log(max(r[0] / r0, 1.01))), 0, 1)); s.parts(P, par, kids, load, r); return P, r
    def parts(s, P, par, kids, load, r):
        start = [(0, None)]
        while start:
            i, p = start.pop(); ids = ([p] if p is not None else []) + [i]
            while kids[i]: k = max(kids[i], key=lambda k: load[k]); start += [(q, i) for q in kids[i] if q != k]; ids.append(k); i = k
            rr = r[ids].copy(); 
            if p is not None: rr[0] = min(rr[0], rr[1] * 1.35)
            q = smooth(P[ids], 2); ds = np.r_[np.linalg.norm(np.diff(q, axis=0), axis=1), 0]
            # wood narrows over a length, not in one step: no bottles
            for j in range(len(rr) - 2, -1, -1): rr[j] = min(rr[j], rr[j + 1] + .40 * ds[j])
            for j in range(1, len(rr)): rr[j] = max(rr[j], min(rr[j - 1] - .13 * ds[j - 1], rr[j] * 1.8))
            if p is not None: a = np.cumsum(np.r_[0, ds[:-1]]); rr = rr * (1 + .4 * np.exp(-a / max(4 * rr[0], .05)))
            s.chains.append((q, rr))
    def limbs(s, top, C, k, step, out=.30, rise=.42, far=.72):
        """The first fork: k limbs that lean out and then turn up, one to each part of the crown."""
        lab = kmeans2((C - top) * (1, .55, 1), k, minit='++', seed=int(s.rng.integers(1e6)))[1]; L = []
        for j in range(k):
            if not (lab == j).any(): continue
            d = C[lab == j].mean(0) - top; e = top + d * far; c = top + d * (out, rise, out) if d[1] > .3 else top + d * (.4, .4, .4) + UP * .25 * np.linalg.norm(d); n = max(int(np.linalg.norm(d) * far / step), 3); t = np.linspace(0, 1, n + 1)[1:, None]; q = top * (1 - t) ** 2 + c * 2 * t * (1 - t) + e * t * t; L.append(q + np.cumsum(s.rng.normal(0, .035 * step / .25, q.shape), 0))
        return L
    def flare(s, k=1.5, h=.5):
        """Roots: the foot of the trunk widens."""
        p, r = s.chains[0]; y = np.arange(-.45, h, .16); base = [np.interp(y, p[:, 1], p[:, c]) for c in range(3)]; up = p[:, 1] > h; q = np.stack([base[0], y, base[2]], 1); rr = np.interp(y, p[:, 1], r) * (1 + (k - 1) * np.exp(-np.maximum(y + .05, 0) / (h * .38))); s.chains[0] = (np.r_[q, p[up]], np.r_[rr, r[up]])
    # -- leaves
    def twigs(s, spots, axis, size, per, out=.5, up=.3, spread=.6, sprite=(0, 1), hang=False, face=None, jitter=.35):
        """per cards at each spot. axis = way the twig grows there."""
        n = len(spots) * per; b = np.repeat(spots, per, 0) + s.rng.normal(0, jitter * size, (n, 3)) * .5; ax = np.repeat(axis, per, 0); U = unit(ax * out + UP * up + s.rng.normal(0, spread, (n, 3))) if not hang else unit(UP + s.rng.normal(0, .22, (n, 3))); f = s.rng.normal(0, 1, (n, 3)) + (np.repeat(face, per, 0) if face is not None else ax * .5 + UP * .7) * 1.2; f = unit(f - U * (f * U).sum(1, keepdims=True)); sz = size * s.rng.uniform(.75, 1.2, n); b = b - U * sz[:, None] * (.35 if not hang else .62)
        s.cards.append(dict(b=b, U=U, F=f, z=sz, q=np.array(sprite)[s.rng.integers(0, len(sprite), n)])); return b
    def finish(s, centres, middle, light=260, z1=None, cover=(1., 1.), sprite1=(2, 3), big=1., clear=0.):
        """Normals that point out of the crown, how much sky each twig sees, and the light version."""
        c = {k: np.concatenate([q[k] for q in s.cards]) for k in s.cards[0]}; m = c['b'] + c['U'] * c['z'][:, None] * .5
        def normals(m, F): d, i = cKDTree(centres).query(m); a = m - centres[i]; return unit(unit(a) * .75 + unit(m - middle) * .75 + UP * .28 + F * .22)
        c['n'] = normals(m, c['F']); S = share(s.leaf); leaf = c['z'] ** 2 * S[c['q']]; s.sky(m, leaf); c['ao'] = s.see(m + c['n'] * .15); s.near = c; k = min(light, len(m)); lab = kmeans2(m, k, minit='++', seed=7)[1]; L = {k: [] for k in ('b', 'U', 'F', 'z', 'q', 'n', 'ao')}; per = len(m) / k; z = z1 or np.sqrt(leaf.sum() / (k * S[list(sprite1)].mean())) * .9 * big
        for j in range(k):
            w = lab == j
            if not w.any(): continue
            mm = m[w].mean(0); f = z * np.clip((w.sum() / per) ** .4, .7, 1.25); i = np.flatnonzero(w)[s.rng.integers(w.sum())]; U = unit(c['U'][w].mean(0) + c['U'][i] * .5); F = c['F'][i]; F = unit(F - U * (F * U).sum()); L['b'].append(mm - U * f * .5); L['U'].append(U); L['F'].append(F); L['z'].append(f); L['q'].append(sprite1[s.rng.integers(len(sprite1))]); L['n'].append(c['n'][w].mean(0)); L['ao'].append(c['ao'][w].mean())
        s.far = {k: np.array(v) for k, v in L.items()}; s.far['n'] = unit(s.far['n']); s.tidy(clear); return s
    def tidy(s, clear):
        """Nothing hangs into the way of people."""
        for c in (s.near, s.far): e = c['b'] + c['U'] * c['z'][:, None]; lo = np.minimum(c['b'][:, 1], e[:, 1]) - c['z'] * .2; k = lo > clear; [c.__setitem__(q, v[k]) for q, v in c.items()]
    def sky(s, p, area, cell=.4):
        s.cell = cell; s.o = p.min(0) - 1; n = np.ceil((p.max(0) - s.o + 1) / cell).astype(int); g = np.zeros(n); i = ((p - s.o) / cell).astype(int); np.add.at(g, tuple(i.T), area * .5); from scipy.ndimage import gaussian_filter; s.g = gaussian_filter(g, .7) / cell ** 3
    def see(s, p, k=.55):
        if not hasattr(s, 'g'): return np.ones(len(p))
        T = []; W = []
        for i in range(16):
            y = .05 + .95 * (i + .5) / 16; a = i * 2.39996; d = np.array([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)]); t = np.zeros(len(p))
            for q in np.arange(.5, 15) * s.cell: j = ((p + d * q - s.o) / s.cell).astype(int); ok = ((j >= 0) & (j < s.g.shape)).all(1); t[ok] += s.g[tuple(j[ok].T)] * s.cell
            T.append(np.exp(-k * t)); W.append(.35 + y)
        return np.average(T, 0, W)
    # -- out
    def wood(s, budget, light=False):
        """Chains as few rings as will do; the least important ones go first."""
        out = []
        for i, (p, r) in enumerate(s.chains):
            sd = (12 if r[0] > .16 else 9 if r[0] > .07 else 6 if r[0] > .03 else 4 if r[0] > .012 else 3) if not light else (5 if i == 0 and r[0] > .1 else 4 if r[0] > .09 else 3)
            if s.knobs and i and not light: sd = 7 if r[0] > .07 else 6
            q = [0]; tol = (.012 + r[0] * .10) * (1 if not light else 2.6 if s.knobs else 6)
            def cut(a, b):
                if b - a < 2: return
                t = np.linspace(0, 1, b - a + 1)[1:-1, None]; e = np.linalg.norm(p[a+1:b] - (p[a] + (p[b] - p[a]) * t), axis=1) + abs(r[a+1:b] - (r[a] + (r[b] - r[a]) * t[:, 0])) * 1.5; k = e.argmax()
                if e[k] > tol: cut(a, a + 1 + k); q.append(a + 1 + k); cut(a + 1 + k, b)
            cut(0, len(p) - 1); q.append(len(p) - 1); ln = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); out.append((1e9 if i == 0 else r.max() * ln ** .7, p[q], r[q], sd, (len(q) - 1) * sd * 2))
        if light and not s.knobs: out = [out[0]] + [(o[0], o[1], o[2] * np.linspace(.9, .3, len(o[2])), *o[3:]) for o in out[1:]]
        out.sort(key=lambda o: -o[0]); n = 0; res = []
        for o in out:
            if n + o[4] > budget and res: continue
            n += o[4]; res.append(o[1:4])
        return res, n

oct_ = lambda n: (lambda p, z: np.where((z < 0)[:, None], (1 - abs(p[:, ::-1])) * np.where(p >= 0, 1, -1), p))(n[:, :2] / np.abs(n).sum(1, keepdims=True), n[:, 2])
def clumps(rng, n, c, R, lo=.45, floor=-1., gap=.55, squash=1.):
    """Centres of leaf clumps spread through the outer part of an egg."""
    out = []; 
    for _ in range(6000):
        v = ball(rng, 1, lo)[0]
        if v[1] < floor: continue
        p = c + v * R
        if all(np.linalg.norm((p - q) / (1, squash, 1)) > gap for q in out): out.append(p)
        if len(out) == n: break
    return np.array(out)
def spots(rng, C, r, n, squash=(1, 1, 1), lo=.55):
    i = np.repeat(np.arange(len(C)), n); v = ball(rng, len(i), lo) * squash; return C[i] + v * (np.asarray(r)[i][:, None] if np.ndim(r) else r), unit(v / squash), i
def prune(p, a, C, r, keep=.72):
    """Drops spots buried deep in other clumps."""
    d = np.linalg.norm((p[:, None] - C[None]) / (np.asarray(r).reshape(1, -1, 1) if np.ndim(r) else r), axis=2); k = (d < keep).sum(1) < 2; return p[k], a[k]

# ---- the kinds --------------------------------------------------------------------------------------------
def leafy(kind, name, seed, d, H, R, clear, n, gap, cr, per, size, twig, trunk=None, squash=.85, floor=-.55, lo=.45, lean=0., arms=4, power=2.35, light=270, cover=(.3, .3), up=.3, spread=.6, step=.28, fork=None, spr=.75, tile=1., flare=1.5, wob=.12, mid=None, big=1., reach=9, lift=.12, hang=False, sprite=(0, 1), axis_out=.6, tw=None):
    t = Tree(kind, name, d, H, seed); g = t.rng; ry = (H - clear) / 2; mid_ = mid if mid is not None else clear + ry; c = np.array([lean, mid_, 0]); E = np.array([R, ry, R]); C = clumps(g, n, c, E - np.minimum(cr, .6 * E), lo, floor, gap, .8); rr = cr * g.uniform(.78, 1.2, len(C)); p, a, _ = spots(g, C, rr, per, (1, squash, 1)); p, a = prune(p, a, C, rr); k = cKDTree(p).query(p, 4)[0][:, 3] < 1.5 * size; p, a = p[k], a[k]       # a twig far from all others would float beside the crown
    top = np.array([lean * .35, clear * (.68 if trunk is None else trunk), 0]); T = wander(g, np.array([0., -.45, 0]), top, max(int((top[1] + .45) / step), 4), .05 + .02 * H / 6); T = smooth(T, 2); t.tile = tile
    t.colonise(T, np.r_[C, p[g.random(len(p)) < spr]], step, step * 1.25, lift, power=power, wob=wob, reach=reach, limbs=t.limbs(T[-1], C, arms, step)); t.flare(flare, .45 + d * .012); t.twigs(p, a, size, twig, axis_out, up, spread, sprite if size < .85 else (2, 3), hang); return t.finish(C, c - (0, ry * .35, 0), light, cover=cover, clear=max(clear * .72, 1.9 if clear > 1.9 else 0), big=big)

def palm_strip(g, base, d, ln, w, droop, seg, u, flip, fold=.35, twist=0., v0=0.):
    """One leaf of a date palm: a folded strip that arches under its weight. Returns points, normals, uv."""
    side = unit(np.cross(d, UP)) if abs(d[1]) < .995 else np.array([1., 0, 0]); side = unit(side * np.cos(twist) + np.cross(side, d) * np.sin(twist)); p = np.array(base, float); v = d.copy(); P = []; N = []; T = []
    for i in range(seg + 1):
        f = i / seg; n = unit(np.cross(side, v)); hw = w * (np.sin(np.pi * min(f * .8 + .14, 1)) ** .6 if f < .999 else .25); e = n * hw * fold
        P += [p - side * hw + e, p, p + side * hw + e]; N += [unit(n + side * .45), n, unit(n - side * .45)]; T += [(u[0], v0 + (1 - v0) * f), ((u[0] + u[1]) / 2, v0 + (1 - v0) * f), (u[1], v0 + (1 - v0) * f)]; p = p + v * ln / seg; v = unit(v - UP * droop / seg * (.4 + 1.4 * f))
    return np.array(P), np.array(N), np.array(T)
def grid(seg, k=3): o = []; [o.extend([(i*k+j, i*k+j+1, (i+1)*k+j), (i*k+j+1, (i+1)*k+j+1, (i+1)*k+j)]) for i in range(seg) for j in range(k - 1)]; return np.array(o)
class Raw:
    """Loose triangles: position, normal, uv in the leaf layer, ao, flutter."""
    def __init__(s): s.p, s.n, s.t, s.ao, s.f, s.i = [], [], [], [], [], []; s.k = 0
    def add(s, P, N, T, I, ao, fl): s.p.append(P); s.n.append(N); s.t.append(T); s.ao.append(np.broadcast_to(ao, len(P)).astype(float)); s.f.append(np.broadcast_to(fl, len(P)).astype(float)); s.i.append(I + s.k); s.k += len(P)
    def done(s): return dict(p=np.concatenate(s.p), n=np.concatenate(s.n), t=np.concatenate(s.t), ao=np.concatenate(s.ao), f=np.concatenate(s.f), i=np.concatenate(s.i))
def phoenix(name, seed, d, H, trunk, r, n, ln, slim=False):
    """Canary Island date palm (or a queen palm when slim)."""
    t = Tree('palm_feather', name, d, H, seed); g = t.rng; t.tile = 1. if not slim else .7; top = np.array([g.normal(0, .12), trunk, g.normal(0, .12)]); T = smooth(wander(g, np.array([0., -.45, 0]), top, 14, .10), 3); y = np.clip(T[:, 1] / trunk, 0, 1); R = r * (1 + .28 * np.exp(-np.maximum(T[:, 1], 0) / .35))
    if not slim: R = R * (1 + .42 * np.exp(-((T[:, 1] - trunk + .55) / .5) ** 2)); T = np.r_[T, [top + (0, .35, 0), top + (0, .75, 0)]]; R = np.r_[R, r * .95, r * .3]
    else: R = R * (1 - .35 * y); T = np.r_[T, [top + (0, .7, 0), top + (0, 1.3, 0)]]; R = np.r_[R, r * .55, r * .2]; top = top + (0, .5, 0)
    t.chains = [(T, R)]
    t.per = [(6 if not slim else 8) * 3 + 3, 12]
    for lod, m, seg in ((0, n, 6 if not slim else 8), (1, int(n * (.62 if not slim else 1)), 3)):
        q = Raw()
        for i in range(m):
            f = (i + .5) / m; a = i * 2.39996 + g.normal(0, .12); e = (1.38 - 2.0 * f ** .92) if not slim else (1.25 - 1.25 * f); e += g.normal(0, .06); dr = np.array([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)]); dead = f > (.93 if not slim else .9); u = (.502, .998) if dead else (.002, .498); L = ln * g.uniform(.88, 1.06) * (1 - .25 * max(0, .25 - f) * 2) * (.8 if dead else 1); dp = (.85 + .7 * (1 - abs(e))) * g.uniform(.8, 1.2) if not slim else 2.3 * g.uniform(.8, 1.2)
            P, N, T_ = palm_strip(g, top + dr * r * .5 * (1, .4, 1) + (0, .28 * (1 - f) if not slim else .1, 0), dr, L, L * (.135 if not slim else .15) * (1.15 if lod else 1), dp, seg, u, 0, .42 if not slim else -.25, g.normal(0, .35)); out = unit(P - (top - (0, 1.2, 0))); N = unit(N * .6 + out * .7 + UP * .15); k = np.repeat(np.arange(seg + 1) / seg, 3); ao = np.clip(.28 + .72 * k ** .7 * (1 - .45 * f) + .2 * (1 - f), .2, 1); I = grid(seg)
            q.add(P, N, T_, I, ao, k)
        t.raw[lod] = q.done()
    return t
def washing(name, seed, d, H, r, live, skirt, bend=.5):
    """Washingtonia: a thin mast, a small round head, a grey-brown skirt of old leaves."""
    t = Tree('palm_fan', name, d, H, seed); g = t.rng; t.tile = .9; a = g.uniform(0, 6.28); top = np.array([np.cos(a) * bend, H - 1.5, np.sin(a) * bend]); s = np.linspace(0, 1, 14)[:, None]; T = np.array([0., -.45, 0]) * (1 - s) + top * s; T[:, [0, 2]] = top[[0, 2]] * (s ** 1.8) + smooth(wander(g, np.zeros(3), np.zeros(3), 14, .10), 3)[:, [0, 2]]; R = r * (.72 + .28 * (1 - s[:, 0]) + .75 * np.exp(-np.maximum(T[:, 1], 0) / .45)); t.chains = [(np.r_[T, [top + (0, .5, 0)]], np.r_[R, r * .3])]
    def leaf(q, base, dr, stalk, w, spr, dead, ao, lod):
        side = unit(np.cross(dr, UP) + 1e-6); n = unit(np.cross(side, dr)); tip = dr if dead else unit(dr - UP * .55); o = base; x, y = (spr & 1) * .5, (spr >> 1) * .5; e = .004; ln = stalk + w; hw = w * .53 * (1 if not dead else .75); c = base + dr * ln * .45; cup = n * hw * (.35 if not dead else .15)
        P = np.array([o - side * hw * .22, o + side * hw * .22, c - side * hw + cup, c, c + side * hw + cup, c + tip * ln * .55 - side * hw * .98 + cup * .6, c + tip * ln * .55 + n * .02, c + tip * ln * .55 + side * hw * .98 + cup * .6]); U = np.array([(.39, 0), (.61, 0), (0, .45), (.5, .45), (1, .45), (0, 1), (.5, 1), (1, 1)]) * (.5 - 2 * e) + (x + e, e); U[:, 1] = U[:, 1] + (.5 - y); f = np.array([0, 0, .5, .4, .5, 1, 1, 1]); out = unit(P - (top - (0, 1, 0))); N = unit(n * .5 + out * .8 + UP * .2)
        if lod: P, N, U, f = P[[0, 1, 5, 7]] - 0, N[[0, 1, 5, 7]], np.array([(0, 0), (1, 0), (0, 1), (1, 1)]) * (.5 - 2 * e) + (x + e, e + .5 - y), f[[0, 1, 5, 7]]; P[0], P[1] = o - side * hw, o + side * hw; I = np.array([(0, 1, 2), (1, 3, 2)])
        else: I = np.array([(0, 3, 2), (0, 1, 3), (1, 4, 3), (2, 3, 5), (3, 6, 5), (3, 4, 6), (4, 7, 6)])
        q.add(P, N, U, I, ao, f * (1 if not dead else .35))
    t.per = [8, 4]
    for lod, k in ((0, 1.), (1, .62)):
        q = Raw(); m = int(live * k)
        for i in range(m): f = (i + .5) / m; b = i * 2.39996; e = 1.4 - 2.1 * f + g.normal(0, .1); dr = np.array([np.cos(b) * np.cos(e), np.sin(e), np.sin(b) * np.cos(e)]); leaf(q, top + (0, .25 * (1 - f), 0) + dr * r * .4, dr, .85 * g.uniform(.7, 1.15), 1.12 * g.uniform(.9, 1.12) * (1 if not lod else 1.12), int(g.integers(2)), False, np.clip(.95 - .5 * f, .3, 1), lod)
        m = int(skirt[0] * (.85 if lod else 1))
        for i in range(m): f = i / max(m, 1); b = i * 2.39996 + g.normal(0, .2); e = -1.02 - .34 * f + g.normal(0, .1); dr = np.array([np.cos(b) * np.cos(e), np.sin(e), np.sin(b) * np.cos(e)]); leaf(q, top - (0, .05 + f * skirt[1], 0) + dr * r * .5, dr, .5, 1.05 * g.uniform(.85, 1.15) * (1 if not lod else 1.1), int(2 + g.integers(2)), True, np.clip(.75 - .3 * f, .3, 1), lod)
        t.raw[lod] = q.done()
    return t
def cordyline(name, seed, d, H, heads, clear, R):
    t = Tree('cordyline', name, d, H, seed); g = t.rng; t.tile = .6; C = []; 
    for i in range(heads): a = i * 2.4 + g.normal(0, .3); f = 0 if heads == 1 else g.uniform(.45, 1); C.append((np.cos(a) * R * f, H - .55 - (0 if i == 0 else g.uniform(.2, 1.2)), np.sin(a) * R * f))
    C = np.array(C); T = smooth(wander(g, np.array([0., -.45, 0]), np.array([g.normal(0, .1), clear, g.normal(0, .1)]), 8, .06), 2); t.colonise(T, C, .22, .26, .35, r0=.055, power=2.6, wob=.05); t.flare(1.6, .4)
    t.per = [6, 4]
    for lod, n in ((0, max(min(int(300 / heads), 90), 42)), (1, 0)):
        q = Raw()
        for c in C:
            if lod == 0:
                for i in range(n):
                    f = (i + .5) / n; a = i * 2.39996; e = 1.45 - 2.15 * f ** 1.05 + g.normal(0, .08); dr = np.array([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)]); side = unit(np.cross(dr, UP)); up = unit(np.cross(side, dr)); l = g.uniform(.62, .82); w = .034; k = 3 if f > .9 else int(g.integers(3)); u0, u1 = k * .125 + .004, k * .125 + .121; dp = g.uniform(.2, .7) * (.4 + f); P = []; U = []
                    for s_, ww in ((0, .8), (.5, 1), (1, .15)): p = c + dr * (.05 + l * s_) - UP * dp * l * s_ ** 2 * .55; P += [p - side * w * ww, p + side * w * ww]; U += [(u0, s_), (u1, s_)]
                    P = np.array(P); N = unit(np.tile(up, (6, 1)) * .5 + unit(P - c + UP * .15)); q.add(P, N, np.array(U), grid(2, 2), np.repeat([.3, .7, .95], 2) * (1 - .3 * f), np.repeat([0, .4, 1.], 2))
            else:
                m = max(int(130 / heads), 17)
                for i in range(m):
                    f = (i + .5) / m; a = i * 2.39996; e = 1.45 - 2.1 * f; dr = np.array([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)]); side = unit(np.cross(dr, UP)); l = g.uniform(.62, .8); w = .062; k = 3 if f > .9 else int(g.integers(3)); u0, u1 = k * .125 + .004, k * .125 + .121; t1 = c + dr * l - UP * .16 * f; P = np.array([c - side * w, c + side * w, t1 - side * w * .3, t1 + side * w * .3])
                    q.add(P, unit(np.tile(unit(np.cross(side, dr)), (4, 1)) * .5 + unit(P - c + UP * .15)), np.array([(u0, 0), (u1, 0), (u0, 1), (u1, 1)]), np.array([(0, 1, 2), (1, 3, 2)]), np.array([.4, .4, .95, .95]) * (1 - .3 * f), np.array([0, 0, 1., 1.]))
        t.raw[lod] = q.done()
    return t
def cypress(name, seed, d, H, W, clear, plates, stems=1, bend=1., young=False):
    """Monterey cypress: heavy limbs pushed over to +x, leaves in flat dark plates on top."""
    t = Tree('cypress', name, d, H, seed); g = t.rng; t.tile = 1.2; C = []; rr = []
    for i in range(400):
        if len(C) >= plates: break
        f = g.random() ** .7; x = W * (g.uniform(-.55, 1.) * bend * .8 + .05); z = W * g.uniform(-.75, .75); q = np.hypot((x - W * .18 * bend) / (W * .82), z / (W * .72))
        if q > 1: continue
        roof = H * (.985 - .26 * q ** 2.2 + .06 * (x / W)); y = roof - (0 if f > .42 else g.uniform(.12, .42) * H * (1 - .3 * q)); r = W * g.uniform(.20, .31)
        if y < clear * 1.25: continue
        p = np.array([x, y - r * .35, z])
        if all(np.linalg.norm((p - o) / (1, .42, 1)) > W * .30 for o in C): C.append(p); rr.append(r)
    C, rr = np.array(C), np.array(rr); p, a, ci = spots(g, C, rr, 17, (1, .36, 1), .35); a = unit(a * (1, .5, 1) + (.35 * bend, .45, 0)); lean = np.array([W * .20 * bend, clear, g.normal(0, .3)]); T = smooth(wander(g, np.array([0., -.45, 0]), lean, max(int(clear / .3), 5), .22), 2); t.colonise(T, np.r_[C - (0, .3, 0), p[g.random(len(p)) < .5]], .34, .42, .02, r0=.008, power=2.2, wob=.20); t.flare(1.75, .8); t.twigs(p, a, .92 * (H / 12) ** .35, 5, .55, .45, .42, (0, 1, 2, 3), face=np.tile(UP, (len(p), 1)) + a * .5); return t.finish(C - np.c_[0 * rr, rr * .5, 0 * rr], np.array([W * .15 * bend, H * .55, 0]), 290, cover=(.3, .3), clear=1.7, big=1.12)
def conifer(kind, name, seed, d, H, R, clear, whorls, arms, droop, size, per, tile, top_round=0., gappy=0., rise=.0, cover=(.2, .2), power=.9, light=290, tuft=None):
    """One straight trunk and tiers of branches."""
    t = Tree(kind, name, d, H, seed); g = t.rng; t.tile = tile; n = int(H / .8); T = smooth(wander(g, np.array([0., -.45, 0]), np.array([g.normal(0, .25), H * .985, g.normal(0, .25)]), n, .05 + .012 * H), 2); y = np.clip(T[:, 1] / H, 0, 1); Rt = d * .0127 * np.maximum((1 - y) ** .82, .02) + .012; t.chains = [(T, Rt)]; S = []; A = []; F = []; C = []
    for w in range(whorls):
        f = (w + g.uniform(.2, .8)) / whorls; h = clear + (H * .97 - clear) * f ** .95
        for k in range(arms):
            if g.random() < gappy: continue
            a = g.uniform(0, 6.283) if gappy else w * 1.1 + k * 6.283 / arms + g.normal(0, .25); hh = h + g.normal(0, .22); fr = np.clip((hh - clear) / (H - clear), 0, 1); prof = (1 - fr) ** power * (1 - top_round) + top_round * np.sqrt(max(1 - fr ** 2.4, 0)); low = np.clip(fr * 7 + .55, 0, 1); L = R * max(prof, .05) * low * g.uniform(.72, 1.12) + .25; o = np.array([np.interp(hh, T[:, 1], T[:, c]) for c in range(3)]); r = np.interp(hh, T[:, 1], Rt); u = np.array([np.cos(a), 0, np.sin(a)]); m = max(int(L / .5), 3); s = np.linspace(0, 1, m + 1); e = rise * (1 - fr) + .45 * fr; P = o + u * (s * L)[:, None] + UP * ((e * s - droop * s ** 1.7) * L)[:, None] + np.cumsum(g.normal(0, .03, (m + 1, 3)), 0); t.chains.append((P, np.linspace(min(r * .5, .012 + L * .014), .006, m + 1)))
            if tuft:         # leaves in balls at the ends
                for q in ([.62, .84, 1.] if L > 1.8 else [.6, 1.]): c = P[int(q * m)] + g.normal(0, .15, 3) + (0, .15, 0); C.append(c); v = ball(g, tuft[0], .3); S.append(c + v * tuft[1] * (1, .62, 1) * (.7 + .3 * L / R)); A.append(unit(v + u * .4 + UP * .5)); F.append(v + UP * .5)
            else:
                k2 = max(int(L * per), 2); q = g.uniform(.12, 1, k2) ** .75; pp = np.stack([np.interp(q, s, P[:, c]) for c in range(3)], 1); sd = g.choice([-1, 1], k2)[:, None] * np.cross(u, UP); S.append(pp + sd * (g.uniform(0, .26, k2) * L * (1.1 - q))[:, None] + g.normal(0, .06, (k2, 3))); A.append(unit(u + sd * g.uniform(.2, 1.1, k2)[:, None] - UP * droop * .6)); F.append(np.tile(UP, (k2, 1)) * 1.6); C.append(P[m // 2])
    S, A, F, C = np.concatenate(S), np.concatenate(A), np.concatenate(F), np.array(C); t.flare(1.55, .7); t.twigs(S, A, size, 2 if not tuft else 1, 1., .1 if not tuft else .3, .28 if not tuft else .5, face=F, jitter=.2, sprite=(2, 3) if tuft else (0, 1) if size < .7 else (0, 1, 2, 3)); return t.finish(C - UP * .3, np.array([0, H * .42, 0]), light, cover=cover, clear=1.9, big=1.3 if tuft else 1.)
def euca(name, seed, d, H, R, clear, n, stems, size, lean=0.):
    """Blue gum: a tall bare mast that forks late, ragged tufts far apart on long bare limbs, leaves that hang."""
    t = Tree('eucalyptus', name, d, H, seed); g = t.rng; t.tile = 2.2; C = []; rr = []
    for i in range(6000):
        if len(C) >= n: break
        f = g.uniform(0, 1) ** .75; y = clear + (H - clear) * (.10 + .88 * f); w = R * (np.sin(np.pi * np.clip(f * .74 + .16, 0, 1)) ** .7); a = g.uniform(0, 6.283); q = (.25 + .75 * np.sqrt(g.random())) * w; r = R * g.uniform(.15, .30); p = np.array([np.cos(a) * q + lean * f, y - r, np.sin(a) * q])
        if all(np.linalg.norm((p - o) / (1, 1.15, 1)) > (r + k) * .66 for o, k in zip(C, rr)): C.append(p); rr.append(r)
    C, rr = np.array(C), np.array(rr); k = np.maximum((rr / rr.mean()) ** 1.6 * 640 / len(C), 8).astype(int); i = np.repeat(np.arange(len(C)), k); v = ball(g, len(i), .2) * (1, 1.05, 1); v *= 1 + g.normal(0, .22, (len(i), 1)); p = C[i] + v * rr[i][:, None]; a = unit(v); top = np.array([lean * .3, clear, 0.]); T = smooth(wander(g, np.array([0., -.45, 0]), top, int(clear / .7) + 3, .45), 3)
    t.colonise(T, np.r_[C + UP * .3, p[g.random(len(p)) < .4]], .62, .8, .34, r0=.010, power=2.15, wob=.10, reach=14, limbs=t.limbs(T[-1], C, stems, .62, .22, .5, .8)); t.flare(1.6, .9); t.twigs(p, a, size, 3, hang=True, sprite=(2, 3)); return t.finish(C + UP * .2, np.array([lean * .5, H * .58, 0]), 290, cover=(.24, .24), clear=2.5)

def clipped(name, seed, d, H, R, arms, forks, stem=2.2, shoot=1.35, per=8):
    """A plane that is cut back to the same knobs every winter: a straight trunk, thick short limbs that spread like a bowl, a knob at the end of each, and out of the knobs the rods of one summer (picture layer 26). R = from the trunk to the knobs."""
    t = Tree('plane', name, d, H, seed); g = t.rng; t.tile = .8; t.leaf = 26; t.knobs = True; t.budget = (2700, 640); r0 = d * .0127; top = np.array([g.normal(0, .05), stem, g.normal(0, .05)]); T = smooth(wander(g, np.array([0., -.45, 0]), top, 10, .05), 2); y = T[:, 1] / stem; t.chains = [(np.r_[T, [top + (0, .14, 0), top + (0, .24, 0)]], np.r_[r0 * (1 - .16 * y + .26 * np.exp(-((y - 1) / .11) ** 2)), r0 * .82, r0 * .3])]; t.flare(1.45, .5); K = []; D = []
    def limb(a, b, c, ra, rb, knob, n):
        """From a by way of b to the knob at c."""
        s = np.linspace(0, 1, n)[:, None]; q = a * (1 - s) ** 2 + b * 2 * s * (1 - s) + c * s * s; w = np.cumsum(g.normal(0, .028, (n, 3)), 0); w -= w[-1] * s; q = q + w; e = unit(c - q[-3]); s = s[:, 0]; rr = ra + (rb - ra) * s ** .7 + .35 * ra * np.exp(-s / .07); rr = rr * (1 + np.clip(g.normal(0, .08, n), -.12, .16)); m = np.array([-.10, 0, .10, .19, .25]); f = np.array([.72, 1., .97, .62, .15]) * g.uniform(.92, 1.08, 5)
        t.chains.append((np.r_[q[:-1], c + e * m[:, None]], np.r_[rr[:-1], knob * f])); K.append(c + e * .08); D.append(e); return q, rr
    for k in range(arms):
        a = (k + g.normal(0, .13)) * 6.283 / arms; o = np.array([np.cos(a), 0, np.sin(a)]); L = R * g.uniform(.84, 1.1); h = H - shoot * .93 - stem + g.normal(0, .12); c = top + o * L + UP * h; q, rr = limb(top - UP * g.uniform(.02, .16), top + o * L * g.uniform(.62, .8) + UP * h * g.uniform(.12, .3), c, r0 * g.uniform(.50, .60), .058, g.uniform(.125, .165), 10)
        if k < forks:      # a second knob further in, or beside the first
            i = int(g.integers(4, 7)); b = a + g.choice([-1, 1]) * g.uniform(.35, .8); c2 = top + np.array([np.cos(b), 0, np.sin(b)]) * R * g.uniform(.38, .72) + UP * h * g.uniform(.96, 1.16); limb(q[i], q[i] * .45 + c2 * .55 - UP * .12, c2, rr[i] * .85, .046, g.uniform(.10, .135), 7)
    K, D = np.array(K), np.array(D); n = len(K); i = np.repeat(np.arange(n), per); out = unit((K - top) * (1, 0, 1)); U = unit(out[i] * .42 + UP * .95 + ball(g, len(i), .5) * .85); U[:, 1] = np.maximum(U[:, 1], .12); U = unit(U); F = g.normal(0, 1, (len(i), 3)); F = unit(F - U * (F * U).sum(1, keepdims=True)); t.cards = [dict(b=K[i] + U * .04 + ball(g, len(i)) * .07, U=U, F=F, z=shoot * g.uniform(.78, 1.1, len(i)) * (.8 + .25 * U[:, 1]), q=g.integers(0, 2, len(i)))]; t.finish(K, top + UP * .5, 8, clear=1.9)
    # from further off: four fuller tufts on every knob, at the same places
    c = t.near; own = cKDTree(K).query(c['b'])[1]; w = np.concatenate([np.flatnonzero(own == k)[:4] for k in range(n)]); t.far = {k: v[w].copy() for k, v in c.items()}; t.far['z'] *= 1.06; t.far['q'] = 2 + np.arange(len(w)) % 2; return t

T_ = {
 'plane_young':   lambda: leafy('plane', 'plane_young', 1, 6, 6.4, 1.75, 2.5, 22, .62, .85, 11, .62, 3, tile=.8, cover=(.18, .18), step=.24, spread=.8, lift=.3, light=230),
 'plane_mid':     lambda: leafy('plane', 'plane_mid', 2, 10, 8.6, 2.9, 2.6, 30, .95, 1.15, 13, .74, 3, tile=.9, cover=(.18, .18), step=.28, spread=.8, lift=.22),
 'plane_old':     lambda: leafy('plane', 'plane_old', 3, 18, 12.0, 4.6, 3.0, 36, 1.35, 1.65, 14, .95, 3, tile=1., cover=(.18, .18), step=.36, spread=.8, lift=.15, trunk=.8, arms=5),
 'plane_old2':    lambda: leafy('plane', 'plane_old2', 5, 20, 12.6, 5.2, 3.2, 34, 1.5, 1.8, 14, 1.0, 3, tile=1., cover=(.18, .18), step=.36, spread=.85, lift=.05, lean=.5, arms=5),
 'ever_young':    lambda: leafy('evergreen', 'ever_young', 11, 4, 4.5, 1.15, 2.05, 13, .55, .68, 18, .46, 5, cover=(.27, .27), step=.2, floor=-.75, tile=.7, light=200),
 'ever_slim':     lambda: leafy('evergreen', 'ever_slim', 12, 6, 6.6, 1.35, 2.3, 22, .62, .82, 17, .52, 5, cover=(.27, .27), step=.24, floor=-.8, tile=.7, up=.6, lift=.4, light=230),
 'ever_round':    lambda: leafy('evergreen', 'ever_round', 13, 10, 6.4, 2.45, 2.3, 30, .85, 1.0, 17, .62, 5, cover=(.27, .27), step=.24, floor=-.42, lo=.6, tile=.8),
 'ever_wide':     lambda: leafy('evergreen', 'ever_wide', 14, 14, 7.6, 3.5, 2.6, 38, 1.08, 1.32, 15, .78, 5, cover=(.27, .27), step=.28, floor=-.38, lo=.6, tile=.8, trunk=.62, arms=5),
 'ever_oval':     lambda: leafy('evergreen', 'ever_oval', 15, 12, 9.6, 2.5, 2.8, 36, 1.0, 1.2, 15, .74, 5, cover=(.27, .27), step=.28, floor=-.75, tile=.8, up=.5, lift=.3),
 'ever_big':      lambda: leafy('evergreen', 'ever_big', 16, 26, 11.6, 5.2, 3.3, 44, 1.5, 1.85, 13, 1.05, 5, cover=(.27, .27), step=.36, floor=-.4, lo=.6, tile=1., trunk=.6, arms=5),
 'blossom_a':     lambda: leafy('blossom', 'blossom_a', 21, 5, 4.7, 1.7, 1.9, 22, .6, .7, 9, .72, 2, cover=(.09, .09), step=.2, up=.75, spread=.45, lift=.35, tile=.6, spr=1, power=2.1, big=.9, light=230),
 'blossom_b':     lambda: leafy('blossom', 'blossom_b', 22, 8, 5.8, 2.5, 1.9, 30, .8, .85, 10, .84, 2, cover=(.09, .09), step=.24, up=.7, spread=.5, lift=.3, tile=.6, spr=1, power=2.1, trunk=.6, arms=5, big=.9),
 'blossom_c':     lambda: leafy('blossom', 'blossom_c', 23, 5, 5.0, 1.35, 1.95, 20, .55, .65, 9, .7, 2, cover=(.09, .09), step=.2, up=.9, spread=.4, lift=.5, tile=.6, spr=1, power=2.1, big=.9, light=220),
 'ginkgo_young':  lambda: leafy('ginkgo', 'ginkgo_young', 31, 4, 5.2, .95, 2.2, 18, .5, .5, 13, .5, 3, cover=(.17, .17), step=.22, up=.7, lift=.45, floor=-.85, tile=.8, light=200),
 'ginkgo_mid':    lambda: leafy('ginkgo', 'ginkgo_mid', 32, 9, 8.6, 1.9, 2.6, 28, .85, .8, 15, .7, 3, cover=(.17, .17), step=.28, up=.6, lift=.45, floor=-.85, tile=.8, trunk=1.3, arms=5),
 'ginkgo_old':    lambda: leafy('ginkgo', 'ginkgo_old', 33, 18, 12.5, 3.5, 3., 36, 1.25, 1.2, 15, .95, 3, cover=(.17, .17), step=.36, up=.5, lift=.35, floor=-.8, tile=.9, trunk=1.3, arms=5),
 'wash_young':    lambda: washing('wash_young', 41, 9, 6.5, .20, 38, (64, 2.6), .15),
 'wash_mid':      lambda: washing('wash_mid', 42, 13, 14, .17, 42, (60, 1.7), .5),
 'wash_tall':     lambda: washing('wash_tall', 43, 16, 21, .19, 42, (76, 2.9), 1.1),
 'queen_palm':    lambda: phoenix('queen_palm', 51, 8, 7.6, 5.0, .13, 17, 3.1, True),
 'canary_mid':    lambda: phoenix('canary_mid', 52, 22, 9.0, 5.6, .40, 84, 4.0),
 'canary_tall':   lambda: phoenix('canary_tall', 53, 34, 13.5, 9.8, .42, 88, 4.3),
 'gum_young':     lambda: euca('gum_young', 61, 11, 14, 3.2, 4.6, 20, 3, .85),
 'gum_tall':      lambda: euca('gum_tall', 62, 21, 27, 6.2, 9.5, 27, 4, 1.25),
 'gum_wide':      lambda: euca('gum_wide', 63, 27, 25, 8.0, 6.0, 30, 5, 1.35, 1.6),
 'gum_lean':      lambda: euca('gum_lean', 64, 23, 30, 5.6, 12, 25, 3, 1.25, 2.6),
 'cyp_young':     lambda: cypress('cyp_young', 71, 9, 7.0, 3.0, 1.9, 15, bend=.45),
 'cyp_flat':      lambda: cypress('cyp_flat', 72, 20, 11.5, 6.8, 3.2, 21),
 'cyp_bent':      lambda: cypress('cyp_bent', 73, 24, 10.0, 7.6, 2.6, 20, bend=1.35),
 'cyp_tall':      lambda: cypress('cyp_tall', 74, 28, 16.0, 7.2, 5.2, 25, bend=.75),
 'pine_young':    lambda: conifer('pine', 'pine_young', 81, 9, 8.5, 2.3, 1.9, 14, 5, .05, .80, 0, .9, .25, .12, .5, (.24, .24), .8, 280, (13, .55)),
 'pine_mid':      lambda: conifer('pine', 'pine_mid', 82, 18, 16.5, 4.2, 5.0, 15, 4, .10, .95, 0, 1.2, .75, .18, .45, (.24, .24), .8, 290, (16, .95)),
 'pine_old':      lambda: conifer('pine', 'pine_old', 83, 25, 19.5, 5.6, 8.0, 13, 4, .12, 1.12, 0, 1.3, 1., .2, .5, (.24, .24), .8, 290, (19, 1.3)),
 'olive_a':       lambda: leafy('olive', 'olive_a', 91, 9, 4.9, 1.75, 1.95, 24, .62, .72, 15, .5, 5, cover=(.15, .15), step=.2, wob=.24, tile=.7, trunk=.55, arms=4, flare=1.8, spread=.7),
 'olive_b':       lambda: leafy('olive', 'olive_b', 92, 15, 6.4, 2.6, 2.1, 32, .9, 1.0, 14, .64, 5, cover=(.15, .15), step=.25, wob=.26, tile=.8, trunk=.45, arms=4, flare=1.9, spread=.7, up=.15),
 'olive_c':       lambda: leafy('olive', 'olive_c', 93, 5, 4.2, 1.2, 1.9, 16, .5, .6, 16, .44, 5, cover=(.15, .15), step=.2, wob=.15, tile=.6, spread=.6, light=210),
 'cord_young':    lambda: cordyline('cord_young', 101, 5, 3.1, 1, 2.0, .3),
 'cord_old':      lambda: cordyline('cord_old', 102, 12, 5.4, 7, 1.7, 1.35),
 'red_young':     lambda: conifer('redwood', 'red_young', 111, 9, 10.5, 2.0, 1.9, 24, 7, .22, .72, 5.2, .9, 0., 0., .15, (.2, .2), .8),
 'red_tall':      lambda: conifer('redwood', 'red_tall', 112, 22, 25, 3.8, 3.2, 34, 7, .30, 1.42, 2.5, 1.2, .12, .03, .12, (.2, .2), .8),
 'red_old':       lambda: conifer('redwood', 'red_old', 113, 28, 30, 4.7, 8., 31, 7, .34, 1.65, 2.2, 1.3, .3, .06, .1, (.2, .2), .8),
 'clip_bowl':     lambda: clipped('clip_bowl', 121, 13, 4.8, 1.95, 7, 4),
 'clip_wide':     lambda: clipped('clip_wide', 122, 14.5, 4.5, 2.15, 8, 4, 2.1, 1.25),
 'clip_slim':     lambda: clipped('clip_slim', 123, 12, 5.4, 1.25, 6, 3, 2.5, 1.4),
}
def held(c, ch):
    """The leaf cards without the few that float: a tiny group apart from the crown and more than a metre from any wood that is drawn."""
    z = c['z']; m = c['b'] + c['U'] * z[:, None] * .5; p = cKDTree(m).query_pairs(z.max() * 1.3, output_type='ndarray'); p = p[np.linalg.norm(m[p[:, 0]] - m[p[:, 1]], axis=1) < .62 * (z[p[:, 0]] + z[p[:, 1]])]
    l = connected_components(coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), shape=(len(m),) * 2), directed=False)[1]; d = np.full(l.max() + 1, 1e9); np.minimum.at(d, l, cKDTree(np.concatenate([a[0] for a in ch])).query(c['b'])[0]); k = (np.bincount(l)[l] > .01 * len(m)) | (d[l] < 1)
    if not k.all(): print('floating cards dropped', (~k).sum())
    return {n: v[k] for n, v in c.items()}
def write(ts):
    M = []; A = {k: [] for k in ('w_node', 'w_ao', 'w_len', 'w_side', 'l_pos', 'l_dir', 'l_misc', 'r_pos', 'r_nor', 'r_misc', 'r_ix')}; n = {k: 0 for k in A}
    def put(k, a): a = np.asarray(a); o = n[k]; A[k].append(a); n[k] += len(a); return o
    q8 = lambda v: np.clip(np.round(v * 127), -127, 127).astype(np.int8); u8 = lambda v: np.clip(np.round(np.asarray(v) * 255), 0, 255).astype(np.uint8)
    for t in ts:
        ch0, b0 = t.wood(t.budget[0]); ch1, b1 = t.wood(t.budget[1], True); ext = 0
        for ch in (ch0, ch1): ext = max(ext, max(np.abs(c[0]).max() for c in ch))
        cs = [held(t.near, ch0), t.far] if t.cards else [None, None]
        for c in cs:
            if c: ext = max(ext, np.abs(c['b']).max() + 2)
        for r in t.raw:
            if r: ext = max(ext, np.abs(r['p']).max())
        ext = float(np.ceil(ext * 10) / 10 + .1); i16 = lambda v: np.round(np.asarray(v) / ext * 32767).astype(np.int16); m = dict(kind=t.kind, name=t.name, d=t.d, ext=ext, tile=t.tile, zmax=1, lods=[], **({'leaf': t.leaf} if t.leaf != 12 + t.kind else {})); zmax = max([c['z'].max() for c in cs if c] or [1]); m['zmax'] = round(float(zmax), 4); tri = []
        for lod, ch in enumerate((ch0, ch1)):
            L = {}; pts = np.concatenate([c[0] for c in ch]); rad = np.concatenate([c[1] for c in ch]); L['w'] = [put('w_len', np.array([len(c[0]) for c in ch], np.uint8)), len(ch), put('w_node', np.c_[i16(pts), np.round(rad * 20000).astype(np.int16)])]; put('w_side', np.array([c[2] for c in ch], np.uint8)); put('w_ao', u8(np.clip(.15 + .9 * t.see(pts + UP * .1), 0, 1) if t.cards else np.ones(len(pts)) * .85)); c = cs[lod]; k = (b0, b1)[lod]
            if c: L['l'] = [put('l_pos', i16(c['b'])), len(c['b'])]; R = np.cross(c['U'], c['F']); put('l_dir', np.c_[q8(oct_(c['U'])), q8(oct_(c['F'])), q8(oct_(c['n']))]); put('l_misc', np.c_[u8(c['z'] / zmax), c['q'].astype(np.uint8), u8(np.clip(.08 + 1.05 * c['ao'], 0, 1))]); k += 2 * len(c['b'])
            if t.raw[lod]: r = t.raw[lod]; L['r'] = [put('r_pos', i16(r['p'])), len(r['p']), put('r_ix', r['i'].astype(np.uint16).ravel()), r['i'].size, t.per[lod]]; put('r_nor', q8(oct_(r['n']))); put('r_misc', np.c_[u8(r['t']), u8(r['ao']), u8(r['f'])]); k += r['i'].size // 3
            m['lods'].append(L); tri.append(k)
        p = [c['b'] + c['U'] * c['z'][:, None] * .8 for c in cs if c] + [r['p'] for r in t.raw if r] + [np.concatenate([c[0] for c in ch0])]; p = np.concatenate(p); m['h'] = round(float(p[:, 1].max()), 2); m['r'] = round(float(np.quantile(np.hypot(p[:, 0], p[:, 2]), .985)), 2); m['box'] = [round(float(v), 2) for v in (*p.min(0), *p.max(0))]; M.append(m); print(f"{t.name:14s} h {m['h']:5.1f} r {m['r']:4.1f} triangles {tri[0]:5d} {tri[1]:4d} wood {b0} {b1}", flush=True)
    size = pack(f'{ROOT}/public/trees/trees.bin', dict(models=M, kinds=KINDS, cut=[[round(v, 3) for v in r] for r in json.load(open(f'{ROOT}/shots/trees/atlas/cut.json'))]), {k: np.concatenate(v).ravel() for k, v in A.items() if v}); print('trees.bin', size / 1e6, 'MB', len(M), 'trees')
    with open(f'{ROOT}/src/features/trees/models.ts', 'w') as f: f.write('/** Written by tools/trees/grow.py: name, kind, trunk diameter in inches the model was grown for, height, crown radius, box (x0 y0 z0 x1 y1 z1). */\nexport interface Model { name: string; kind: number; d: number; h: number; r: number; box: number[] }\nexport const MODELS: Model[] = [\n' + ''.join('  ' + json.dumps({k: m[k] for k in ('name', 'kind', 'd', 'h', 'r', 'box')}) + ',\n' for m in M) + '];\n')
if __name__ == '__main__':
    t0 = time.time(); ts = []; G = f'{ROOT}/shots/trees/grown'; os.makedirs(G, exist_ok=True)        # with names: only these grow again, the others are kept from last time
    for k, f in T_.items():
        c = f'{G}/{k}.pkl'
        if sys.argv[1:] and k not in sys.argv and os.path.exists(c): ts.append(pickle.load(open(c, 'rb')))
        else: ts.append(f()); pickle.dump(ts[-1], open(c, 'wb'))
    write(ts); print(round(time.time() - t0), 's')
