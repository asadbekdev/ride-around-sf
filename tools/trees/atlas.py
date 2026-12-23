"""The pictures on the trees: 27 square layers of 512 px. 0-11 bark of each kind (they tile), 12-23 twigs of each kind, 24 undergrowth, 25 what lies on the ground, 26 the one-year shoots of clipped planes.
A layer of twigs holds four pictures: two twigs (about 0.6 m wide) and two denser clumps (about 1.5 m). They are laid together leaf by leaf from CC0 scans of ambientCG
or from leaves drawn here. Writes shots/trees/atlas/*.png and public/trees/{color,normal,mask}.webp plus shots/trees/atlas/cut.json (alpha cut for each mip, so that crowns keep their fullness).
Usage: .venv/bin/python tools/trees/atlas.py [layer ...]"""
import json, os, subprocess, sys, urllib.request, zipfile
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); SRC = f'{ROOT}/shots/trees/src'; TMP = f'{ROOT}/shots/trees/atlas'; OUT = f'{ROOT}/public/trees'; os.makedirs(TMP, exist_ok=True); os.makedirs(SRC, exist_ok=True)
N_ = 27               # layers
L, S = 512, 1024      # size of a layer; size a quarter is painted at
KINDS = ['plane','evergreen','blossom','ginkgo','palm_fan','palm_feather','eucalyptus','cypress','pine','olive','cordyline','redwood']
lin = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
rgb = lambda *c: lin(np.array(c, float) / 255)

def scan(name):
    d = f'{SRC}/{name}'
    if not os.path.exists(f'{d}/{name}_1K-JPG_Color.jpg'):
        r = urllib.request.Request(f'https://ambientcg.com/get?file={name}_1K-JPG.zip', headers={'User-Agent': 'Mozilla/5.0'}); open(d + '.zip', 'wb').write(urllib.request.urlopen(r).read()); zipfile.ZipFile(d + '.zip').extractall(d)
    f = lambda k: Image.open(f'{d}/{name}_1K-JPG_{k}.jpg'); return f

class Leaf:
    """A flat leaf: colour (linear), alpha, normal (x right, y up), base at the bottom middle, tip up. y runs down in the arrays."""
    def __init__(s, c, a, n=None): s.c, s.a = c.astype(np.float32), a.astype(np.float32); s.n = np.dstack([np.zeros(a.shape + (2,)), np.ones(a.shape)]).astype(np.float32) if n is None else n.astype(np.float32); s.h, s.w = a.shape
    def tone(s, to, keep=.55, flat=.35):
        """Moves the mean colour to `to`; keeps a share of the light-dark pattern and of the colour pattern."""
        m = s.a > .5; mean = s.c[m].mean(0); r = s.c / mean; g = r.mean(2, keepdims=True); return Leaf(np.clip(to * (1 + (g - 1) * keep + (r - g) * flat), .004, .9), s.a, s.n)
def leaves(name, turn=0, pick=None, least=1500):
    f = scan(name); c = lin(np.asarray(f('Color').convert('RGB')) / 255.); a = np.asarray(f('Opacity').convert('L')) / 255.; n = np.asarray(f('NormalGL').convert('RGB')) / 127.5 - 1; l, k = nd.label(a > .5); out = []
    for i, q in enumerate(nd.find_objects(l)):
        if (l[q] == i + 1).sum() < least: continue
        m = nd.binary_dilation(l[q] == i + 1, iterations=2); C, A, N = c[q], a[q] * m, n[q].copy()
        for _ in range(turn % 4): C, A, N = np.rot90(C), np.rot90(A), np.rot90(N); N = np.dstack([-N[..., 1], N[..., 0], N[..., 2]])
        out.append(Leaf(C, A, N))
    return [out[i] for i in pick] if pick else out

def poly(w, h, f):
    """Paints with a function of (x across -1..1, y up 0..1) -> colour, alpha 0..1 soft."""
    y, x = np.mgrid[0:h, 0:w]; x = (x + .5) / w * 2 - 1; y = 1 - (y + .5) / h; return f(x, y)
def blade(width, bend, col, rib, edge=None, h=420, under=0.):
    """Long narrow leaf; bend = sickle."""
    w = int(h * (width * 2 + abs(bend) * 1.2) + 12); q = h / w * 2
    def f(x, y):
        cx = bend * np.sin(y * np.pi) * q * .5; t = np.clip(y, 0, 1); hw = width * q * .5 * np.maximum(np.sin(np.pi * np.clip(t * 1.02, 0, 1) ** .72), 0) ** .8 + .004 * q; d = (x - cx) / np.maximum(hw, 1e-3); a = np.clip((1 - abs(d)) * hw * w / 2, 0, 1); r = np.exp(-(d / .12) ** 2); v = .92 + .1 * np.sin(y * 95 + abs(d) * 9)
        c = (col * (1 - r[..., None]) + rib * r[..., None]) * v[..., None]; e = np.clip((abs(d) - .8) * 5, 0, 1)[..., None]; c = c if edge is None else c * (1 - e) + edge * e; nx = -np.sign(d) * .28 * np.clip(abs(d) * 3, 0, 1); return Leaf(c, a, np.dstack([nx, 0 * nx, np.sqrt(1 - nx ** 2)]))
    return poly(w, h, f)
def ginkgo_leaf(rng, col, h=300):
    ph = rng.uniform(0, 9, 4); op = rng.uniform(.95, 1.25)
    def f(x, y):
        X, Y = x * 1.05, y * 1.5 - .5; r = np.hypot(X, Y + .02); t = np.arctan2(X, Y); R = .95 + .035 * np.sin(t * 9 + ph[0]) + .02 * np.sin(t * 23 + ph[1]) - .32 * np.exp(-(t / .07) ** 2); inn = np.clip((op - abs(t)) * r * 160, 0, 1) * np.clip((R - r) * 150, 0, 1) * (Y > -.02)
        st = np.clip((.022 - abs(X + .03 * np.sin(Y * 5))) * 150, 0, 1) * (Y <= .02); v = .93 + .09 * np.sin(t * 80); c = col * v[..., None] * (1 - .16 * np.clip((r - .75) * 4, 0, 1))[..., None]; return Leaf(np.where(st[..., None] > inn[..., None], col * .8, c), np.maximum(inn, st), np.dstack([.18 * np.sin(t * 5 + ph[2]), .1 * np.cos(t * 4 + ph[3]), np.ones_like(t) * .97]))
    return poly(int(h * .8), h, f)

class Canvas:
    Z = .7       # painted smaller, so that nothing is cut off; fit() brings it back to full size
    def __init__(s, w=S, h=S, z=1.): s.w, s.h, s.z = w, h, z; s.c = np.zeros((h, w, 3), np.float32); s.a = np.zeros((h, w), np.float32); s.n = np.zeros((h, w, 3), np.float32); s.n[..., 2] = 1
    def put(s, leaf, x, y, size, turn, tilt=(0, 0), shade=1., shadow=.4):
        """Base of the leaf at (x, y) (0..1, y up); size = length as a share of the height; turn = angle from up, clockwise; tilt = leaning back (along the length, across it)."""
        x, y, size = .5 + (x - .5) * s.z, y * s.z, size * s.z; k = size * s.h / leaf.h; cl, cw = np.cos(tilt[0]), np.cos(tilt[1]); ca, sa = np.cos(turn), np.sin(turn); X, Y = x * s.w, (1 - y) * s.h
        P = np.array([[(u * k * cw), v * k * cl] for u in (-leaf.w / 2, leaf.w / 2) for v in (0, leaf.h)]); Q = np.stack([P[:, 0] * ca + P[:, 1] * sa, P[:, 0] * sa - P[:, 1] * ca], 1) + (X, Y); m = 14
        x0, y0 = np.maximum(np.floor(Q.min(0) - m).astype(int), 0); x1, y1 = np.minimum(np.ceil(Q.max(0) + m).astype(int), (s.w, s.h))
        if x1 - x0 < 2 or y1 - y0 < 2: return
        gy, gx = np.mgrid[y0:y1, x0:x1]; dx, dy = gx + .5 - X, gy + .5 - Y; u, v = dx * ca + dy * sa, dx * sa - dy * ca; iu, iv = u / (k * cw) + leaf.w / 2 - .5, leaf.h - v / (k * cl) - .5
        pr = max(1 / (k * min(cl, cw)), 1); src = leaf
        if pr > 1.6: src = leaf_small(leaf, int(np.log2(pr) + .4)); q = leaf.w / src.w; iu, iv = (iu + .5) / q - .5, (iv + .5) / q - .5
        g = lambda A: nd.map_coordinates(A, [iv, iu], order=1, mode='constant', cval=0); a = g(src.a); 
        if a.max() < .02: return
        C = np.dstack([nd.map_coordinates(src.c[..., i], [iv, iu], order=1, mode='nearest') for i in range(3)]); N = np.dstack([nd.map_coordinates(src.n[..., i], [iv, iu], order=1, mode='nearest') for i in range(3)])
        N[..., 0] += np.sin(tilt[1]); N[..., 1] += np.sin(tilt[0]); N = np.dstack([N[..., 0] * ca + N[..., 1] * sa, -N[..., 0] * sa + N[..., 1] * ca, N[..., 2]]); r = np.s_[y0:y1, x0:x1]
        if shadow: s.c[r] *= (1 - shadow * nd.gaussian_filter(nd.shift(a, (5, 2), order=0), 7))[..., None]
        a = np.clip(a, 0, 1)[..., None]; s.c[r] = s.c[r] * (1 - a) + C * shade * a; s.n[r] = s.n[r] * (1 - a) + N * a; s.a[r] = np.maximum(s.a[r], a[..., 0])
    def stroke(s, pts, w0, w1, col, shade=1.):
        """A stem: points (0..1, y up), widths in pixels."""
        p = np.array(pts, float); p = ((p - (.5, 0)) * s.z + (.5, 0)) * (s.w, -s.h) + (0, s.h); w0, w1 = w0 * (s.z + 1) / 2, w1 * (s.z + 1) / 2; n = len(p) - 1; m = max(w0, w1) + 2; x0, y0 = np.maximum((p.min(0) - m).astype(int), 0); x1, y1 = np.minimum((p.max(0) + m).astype(int) + 1, (s.w, s.h))
        if x1 - x0 < 2 or y1 - y0 < 2: return
        for i in range(n):
            a, b = p[i], p[i + 1]; w = w0 + (w1 - w0) * i / n; v = w0 + (w1 - w0) * (i + 1) / n; lo = np.maximum((np.minimum(a, b) - m).astype(int), 0); hi = np.minimum((np.maximum(a, b) + m).astype(int) + 1, (s.w, s.h))
            if (hi - lo).min() < 1: continue
            gy, gx = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]; d = b - a; l2 = max((d ** 2).sum(), 1e-6); t = np.clip(((gx + .5 - a[0]) * d[0] + (gy + .5 - a[1]) * d[1]) / l2, 0, 1); ox, oy = gx + .5 - a[0] - d[0] * t, gy + .5 - a[1] - d[1] * t; dd = np.hypot(ox, oy); r = (w + (v - w) * t) / 2; A = np.clip(r - dd + .5, 0, 1)[..., None]
            q = np.s_[lo[1]:hi[1], lo[0]:hi[0]]; e = dd / np.maximum(r, .5); C = np.asarray(col) * shade * (1.1 - .45 * np.clip(e, 0, 1))[..., None]; s.c[q] = s.c[q] * (1 - A) + C * A; N = np.dstack([ox / np.maximum(r, .7), -oy / np.maximum(r, .7), np.ones_like(ox) * .6]); s.n[q] = s.n[q] * (1 - A) + N * A; s.a[q] = np.maximum(s.a[q], A[..., 0])
    def fit(s):
        """Cuts to what is painted, keeping the foot of the twig at the bottom middle."""
        ys, xs = np.nonzero(s.a > .3); mx = min(2 * np.quantile(np.abs((xs + .5) / s.w - .5), .996) * 1.05, 1); my = min((s.h - ys.min()) / s.h * 1.03, 1); mx, my = max(mx, my / 1.4), max(my, mx / 1.4); nx, ny = int(mx * s.w), int(my * s.h); r = np.s_[s.h - ny:s.h, (s.w - nx) // 2:(s.w - nx) // 2 + nx]; m = max(mx, my)
        f = lambda A: np.asarray(Image.fromarray(A[r]).resize((s.w, s.h), Image.LANCZOS)); a = np.clip(f(s.a), 0, 1); al = np.maximum(a, 1e-3); s.c = np.dstack([np.clip(f(s.c[..., i] * s.a) / al, .002, .95) for i in range(3)]).astype(np.float32); s.n = np.dstack([f(s.n[..., i]) for i in range(3)]).astype(np.float32); s.a = a.astype(np.float32); s.size = m / s.z; return s
    def small(s, w, h):
        """Down to its size in the atlas, colours spread under the clear parts."""
        fy, fx = s.h // h, s.w // w; bx = lambda A: A.reshape(h, fy, w, fx, -1).mean((1, 3)); a = bx(s.a[..., None])[..., 0]; W = np.maximum(a, 1e-4)[..., None]; return spread(bx(s.c * s.a[..., None]) / W, a), a, bx(s.n * s.a[..., None]) / W
_small = {}
def leaf_small(l, k):
    q = _small.get((id(l), k))
    if q is None:
        f = 2 ** k; h, w = max(l.h // f, 2), max(l.w // f, 2); r = lambda A: np.asarray(Image.fromarray(A).resize((w, h), Image.BOX)); a = r(l.a); al = np.maximum(a, 1e-4); q = _small[id(l), k] = Leaf(np.dstack([r(l.c[..., i] * l.a) / al for i in range(3)]), a, np.dstack([r(l.n[..., i]) for i in range(3)])); q.keep = l
    return q
def spread(c, a):
    """Fills clear pixels with the colour of their neighbours (push-pull)."""
    lv = [(c * a[..., None], a)]
    while min(lv[-1][1].shape) > 1: C, A = lv[-1]; h, w = A.shape; bx = lambda X: X[:h//2*2, :w//2*2].reshape(h//2, 2, w//2, 2, -1).mean((1, 3)); lv.append((bx(C), bx(A[..., None])[..., 0]))
    C, A = lv[-1]; u = C / np.maximum(A, 1e-6)[..., None]
    for C, A in lv[-2::-1]: h, w = A.shape; up = np.repeat(np.repeat(u, 2, 0), 2, 1)[:h, :w]; up = nd.uniform_filter(up, (3, 3, 1), mode='nearest'); k = np.clip(A * 4, 0, 1)[..., None]; u = C / np.maximum(A, 1e-6)[..., None] * k + up * (1 - k)
    return u

# ---- twigs ------------------------------------------------------------------------------------------------
def curve(rng, x, y, ang, ln, bend=.5, n=9):
    p = [(x, y)]; a = ang; b = rng.uniform(-bend, bend) / n
    for _ in range(n): x += np.sin(a) * ln / n; y += np.cos(a) * ln / n; a += b + rng.normal(0, bend * .12); p.append((x, y))
    return np.array(p)
def sprig(rng, i, n, reach):
    """One of n short stems spread over a round patch, pointing outwards: a clump without fingers."""
    q = np.sqrt((i + .5) / n) * .36; t = i * 2.39996 + rng.normal(0, .3); x, y = .5 + np.cos(t) * q, .5 + np.sin(t) * q; a = np.arctan2(np.cos(t) * q, np.sin(t) * q + .16) + rng.normal(0, .5); l = reach * rng.uniform(.7, 1.15); return curve(rng, x - np.sin(a) * l * .5, y - np.cos(a) * l * .5, a, l, .7)
def broad(rng, src, wood, twigs, per, size, spread_=.9, tilt=.7, tone=lambda r, l: l, start=.25, stems=5, reach=.72, wide=False):
    """Leaves on both sides of forking stems, bottom ones first."""
    c = Canvas(z=.7); st = []
    for i in range(twigs):
        if wide: st.append(sprig(rng, i, twigs, reach)); continue
        a = 0 if i == 0 else rng.uniform(-spread_, spread_); base = (.5, .02) if i < 3 else (.5 + rng.uniform(-.12, .12), rng.uniform(.05, .35)); st.append(curve(rng, *base, a, reach * (1 if i == 0 else rng.uniform(.55, 1)) * (1 - base[1] * .6) * (1 - abs(a) * .22)))
    for p in st: c.stroke(p, stems, 2, wood, .7)
    jobs = []
    for p in st:
        for t in np.linspace(start, 1, per):
            i = t * (len(p) - 1); k = min(int(i), len(p) - 2); q = p[k] + (p[k + 1] - p[k]) * (i - k); d = p[k + 1] - p[k]; a = np.arctan2(d[0], d[1])
            for sd in (-1, 1): jobs.append((q, a + sd * rng.uniform(.35, 1.25) * (1.25 - t * .8) + rng.normal(0, .15), size * rng.uniform(.75, 1.15) * (1 - .25 * t), t))
    rng.shuffle(jobs := [j for j in jobs]) if False else None; o = rng.permutation(len(jobs))
    for r, j in enumerate(o):
        q, a, z, t = jobs[j]; e = r / len(jobs); l = src[rng.integers(len(src))]; c.put(tone(rng, l), q[0], q[1], z, a, (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt)), (.5 + .5 * e) * rng.uniform(.85, 1.12))
    return c
def needles(rng, col, wood, twigs, dens, length, tuft=1.0, w=4.0, wide=0):
    c = Canvas(z=.7); jobs = []
    for i in range(twigs):
        a = 0 if i == 0 else rng.uniform(-1.15, 1.15); b = (.5, .02) if i < 2 else (.5 + rng.uniform(-.2, .2), rng.uniform(.05, .45)); p = curve(rng, *b, a, rng.uniform(.4, .72) * (1 - b[1] * .6) * (1 - abs(a) * .2)) if not wide else sprig(rng, i, twigs, wide); c.stroke(p, 9 if not wide else 5, 5 if not wide else 3, wood, .8)
        for t in rng.uniform(.2, 1, dens) ** .8: i = t * 9; k = min(int(i), 8); q = p[k] + (p[k + 1] - p[k]) * (i - k); d = p[k + 1] - p[k]; jobs.append((q, np.arctan2(d[0], d[1]), t))
    for r, j in enumerate(rng.permutation(len(jobs))):
        q, a, t = jobs[j]; e = r / len(jobs)
        for _ in range(3): b = a + rng.normal(0, .62) * tuft * (1.3 - .5 * t); l = length * rng.uniform(.6, 1.05); x1 = q + np.array([np.sin(b), np.cos(b)]) * l; mid = (q + x1) / 2 + rng.normal(0, .006, 2) - (0, .008); c.stroke([q, mid, x1 - (0, .012)], w, w * .55, col * rng.uniform(.7, 1.3, 1) * np.array([rng.uniform(.9, 1.2), 1, rng.uniform(.8, 1.1)]), .42 + .62 * e)
    return c
def redwood(rng, col, wood, twigs, size=.05, wide=0):
    c = Canvas(z=.7); st = []
    for i in range(twigs): a = 0 if i == 0 else rng.uniform(-1.2, 1.2); t = 0 if i < 2 else rng.uniform(.05, .5); st.append(curve(rng, .5 + rng.uniform(-.05, .05) * (i > 0), .02 + t, a, rng.uniform(.4, .8) * (1 - t * .7) * (1 - abs(a) * .2), .6, 14) if not wide else np.array([[np.interp(k, range(10), sprig_[:, j]) for j in (0, 1)] for sprig_ in [sprig(rng, i, twigs, wide)] for k in np.linspace(0, 9, 15)]))
    for o, p in enumerate(st):
        e = o / len(st); c.stroke(p, 6, 3, wood, .7)
        for t in np.linspace(.08, 1, int(70 * np.ptp(p, 0).max() / .7)):
            i = t * 14; k = min(int(i), 13); q = p[k] + (p[k + 1] - p[k]) * (i - k); d = p[k + 1] - p[k]; a = np.arctan2(d[0], d[1])
            for sd in (-1, 1): b = a + sd * (1.05 - .5 * t) + rng.normal(0, .08); l = size * (1 - .55 * abs(t - .4)) * rng.uniform(.85, 1.1); c.stroke([q, q + np.array([np.sin(b), np.cos(b)]) * l], 7.5, 3, col * rng.uniform(.75, 1.25), .55 + .5 * e)
    return c
def bare(rng, wood, n, flower, leaf, fl, lv, size=.045):
    """Winter twigs with buds, a few early flowers and last leaves."""
    c = Canvas(z=.7); tips = []
    def grow(p, a, l, w, d):
        q = curve(rng, *p, a, l, .5, 7); c.stroke(q, w, w * .6, wood, rng.uniform(.75, 1.15)); 
        for k in range(1, 8): tips.append((q[k], a + rng.choice([-1, 1]) * rng.uniform(.4, 1)))
        if d: [grow(q[rng.integers(2, 8)], a + rng.choice([-1, 1]) * rng.uniform(.3, .85), l * rng.uniform(.45, .75), max(w * .62, 2.4), d - 1) for _ in range(3 if d > 1 else 4)]
    for i in range(n): grow((.5 + rng.uniform(-.04, .04), .02), rng.uniform(-.75, .75) * (i > 0), rng.uniform(.5, .62), 9, 2)
    for q, a in tips: 
        if rng.random() < .5: c.stroke([q, q + np.array([np.sin(a), np.cos(a)]) * .013], 6, 3, wood * 1.25)
    for j in rng.permutation(len(tips))[:lv]: q, a = tips[j]; c.put(leaf[rng.integers(len(leaf))], *q, rng.uniform(.07, .11), a, (rng.uniform(-.9, .9), rng.uniform(-.9, .9)), rng.uniform(.6, 1.05))
    for j in rng.permutation(len(tips))[:fl]:
        q, a = tips[j]
        for _ in range(rng.integers(1, 3)): c.put(flower, q[0] + rng.normal(0, .012), q[1] + rng.normal(0, .012) - size * .5, size * rng.uniform(.8, 1.15), rng.uniform(0, 6), (rng.uniform(-.8, .8), rng.uniform(-.8, .8)), rng.uniform(.8, 1.05), .25)
    return c
def rods(rng, n, src, tone, open_, z, per):
    """What grows out of the knob of a clipped tree in one summer: straight thin rods from one spot, bare below, the last leaves of the year on them."""
    c = Canvas(z=.7); jobs = []; A = np.linspace(-open_, open_, n) + rng.normal(0, open_ * .5 / n, n)
    for a in A[rng.permutation(n)]:
        l = rng.uniform(.62, 1.) * (1 - .16 * abs(a)); p = curve(rng, .5 + a * .07, .0, a * .8, l * .94, .22, 8); c.stroke(p, 9, 3.4, rgb(118, 96, 70) * rng.uniform(.75, 1.2), rng.uniform(.7, 1.05))
        for t in np.linspace(.22, 1, per): i = t * 8; k = min(int(i), 7); d = p[k + 1] - p[k]; jobs.append((p[k] + d * (i - k), np.arctan2(d[0], d[1]) + rng.choice([-1, 1]) * rng.uniform(.7, 1.9), t))
    for r, j in enumerate(rng.permutation(len(jobs))):
        q, a, t = jobs[j]
        if rng.random() < .36 + .34 * (1 - t) or q[1] < .13: continue       # gone with the wind
        l = tone(rng, None); b = a + (np.pi - a) * .25 if a > 0 else a - (np.pi + a) * .25; b = np.clip(b, -2.1, 2.1); c.put(l, *q, z * rng.uniform(.65, 1.15), b, (rng.uniform(-1., 1.), rng.uniform(-1., 1.)), (.6 + .4 * r / len(jobs)) * rng.uniform(.85, 1.1))
    return c
def flower(col, eye, h=160):
    def f(x, y):
        Y = y * 2 - 1; r = np.hypot(x, Y); t = np.arctan2(x, Y); R = .5 + .42 * abs(np.cos(t * 2.5)) ** .55; a = np.clip((R - r) * h / 2, 0, 1); k = np.clip(1.25 - r * 3.2, 0, 1)[..., None] * .55; return Leaf(col * (1 - k) + eye * k, a, np.dstack([x * .35, Y * .35, np.ones_like(x) * .9]))
    return poly(h, h, f)
def fan(rng, col, open_=2.55, seg=46, droop=0., dead=False):
    """Leaf of a fan palm: stalk from the bottom, folded fingers all round, split tips."""
    c = Canvas(); o = np.array([.5, .40 if not dead else .62]); c.stroke([(.5, 0), (.5, .2), tuple(o)], 17, 13, col * (1.5 if not dead else 1.1)); A = np.linspace(-open_, open_, seg); od = rng.permutation(seg)
    for r, i in enumerate(od):
        a = A[i] + rng.normal(0, .02); l = (.47 if not dead else .5) * (1 - .30 * (abs(a) / open_) ** 2) * rng.uniform(.9, 1.05); d = np.array([np.sin(a), np.cos(a)]); p = [o + d * .015]
        for k in range(1, 9): t = k / 8; g = droop * t ** 2.2 * .5; p.append(o + d * l * t * (1 - g * .25) - np.array([0, g * l * .8]))
        w = 2 * open_ / seg * l * S * .48; p = np.array(p); s = rng.uniform(.8, 1.15) * (.65 + .45 * r / seg); 
        c.stroke(p[:6], w * .45, w * (.8 if not dead else .5), col * s); c.stroke(p[5:], w * (.8 if not dead else .5), 2.5, col * s * 1.05); n = np.array([d[1], -d[0]]) * w * .12 / S; c.stroke(p[:7] + n, 3.5, 2.5, col * s * 1.7)
    return c
def frond(rng, col, w=512, h=2048, n=88, dead=False):
    """Leaf of a date palm lying flat: 3.6 m of midrib up the middle, leaflets on both sides."""
    c = Canvas(w, h); W = w / h
    for r in range(2):
        for i in rng.permutation(n):
            t = .1 + .895 * i / n; sd = 1 if r else -1; ln = .5 * W * np.clip(1.25 * np.sin(np.pi * np.clip(t * .82 + .13, 0, 1)) ** .7, 0, 1) * rng.uniform(.9, 1.03) * 1.3; a = sd * ((1.15 - .8 * t ** 1.5) + rng.normal(0, .07 if not dead else .3)); y = t * .93; p0 = np.array([.5, y]); 
            e = np.array([np.sin(a) * ln / W, np.cos(a) * ln]); k = min(1, .485 / max(abs(e[0]), 1e-3)); e = e * k; bow = np.array([0, -.004 * h / h]); s = rng.uniform(.7, 1.25)
            c.stroke([p0, p0 + e * .35 + bow * .2, p0 + e * .75 + bow * .6, p0 + e + bow * 1.6], 11, 4 if t < .97 else 3, col * s)
    c.stroke([(.5, 0), (.5, .5), (.5, .95)], 26, 5, col * 1.35 + rgb(60, 56, 20) * .5); return c
def sword(rng, col, w=256, h=2048):
    """Four sword leaves side by side."""
    def f(x, y): 
        d = x / np.maximum(.86 * np.clip((1 - y) * 3.4, 0, 1) ** .62 * (.72 + .28 * np.clip(y * 4, 0, 1)), 1e-3); a = np.clip((1 - abs(d)) * w * .4, 0, 1); v = .9 + .12 * np.sin(x * 33) + .25 * np.exp(-(d / .1) ** 2); q = col * v[..., None] * (1.15 - .3 * y)[..., None]; tip = np.clip((y - .93) * 14, 0, 1)[..., None]; q = q * (1 - tip) + rgb(120, 92, 52) * tip; return Leaf(q, a, np.dstack([-d * .35, 0 * d, np.ones_like(d) * .92]))
    return poly(w, h, f)
def rosette(rng, col, n=120):
    c = Canvas()
    for i, a in enumerate(rng.permutation(np.linspace(-2.3, 2.3, n))): l = rng.uniform(.38, .49) * (1 - .12 * abs(a) / 2.3); d = np.array([np.sin(a), np.cos(a)]); o = np.array([.5, .47]); p = [o + d * l * t - (0, .12 * t ** 3 * abs(np.sin(a))) for t in np.linspace(0, 1, 6)]; s = rng.uniform(.7, 1.25) * (.5 + .55 * i / n); c.stroke(p[:4], 12, 20, col * s); c.stroke(p[3:], 20, 3, col * s)
    return c
def tuft(rng, n, h0, cols, w=7):
    c = Canvas()
    for i in range(n): a = rng.normal(0, .33); l = h0 * rng.uniform(.5, 1.02); x = .5 + rng.normal(0, .1); d = a * 1.0; p = [(x + np.sin(a) * l * t + d * .28 * t ** 2.4 * l, .0 + np.cos(a) * l * t - abs(d) * .55 * t ** 3 * l) for t in np.linspace(0, 1, 9)]; c.stroke(p, w, 2.2, cols[rng.integers(len(cols))] * rng.uniform(.75, 1.25), .45 + .6 * i / n)
    return c
def fern(rng, col, n=9):
    c = Canvas()
    for i, a in enumerate(rng.permutation(np.linspace(-1.25, 1.25, n))):
        l = rng.uniform(.62, .86); p = np.array([(.5 + np.sin(a) * l * t * .72, .02 + l * (t * np.cos(a * .8) * 1.12 - .42 * t ** 2.4 * abs(np.sin(a)) - .1 * t ** 3)) for t in np.linspace(0, 1, 15)]); s = (.5 + .55 * i / n) * rng.uniform(.85, 1.15); c.stroke(p, 6, 3, col * .8, s)
        for t in np.linspace(.12, 1, 38):
            k = min(int(t * 14), 13); q = p[k] + (p[k + 1] - p[k]) * (t * 14 - k); d = p[k + 1] - p[k]; b = np.arctan2(d[0], d[1])
            for sd in (-1, 1): e = b + sd * 1.25; z = .092 * np.sin(np.pi * min(t * .85 + .15, 1)) ** .75 * (1 if t < .95 else .5); c.stroke([q, q + np.array([np.sin(e), np.cos(e)]) * z], 14, 4, col * rng.uniform(.8, 1.2), s)
    return c
def scatter(rng, src, n, size, fade=True, tilt=.35, under=None):
    c = Canvas(); 
    for i in range(n): r = .43 * (rng.random() ** .6 if fade else rng.random() ** .5); t = rng.uniform(0, 6.283); z = size * rng.uniform(.7, 1.15); a = rng.uniform(0, 6.283); l = src[rng.integers(len(src))]; x, y = .5 + np.cos(t) * r, .5 + np.sin(t) * r; c.put(l, x - np.sin(a) * z / 2, y - np.cos(a) * z / 2, z, a, (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt)), rng.uniform(.75, 1.08), .45)
    return c

# ---- bark -------------------------------------------------------------------------------------------------
def noise(rng, h, w, sy, sx, k=1): n = nd.gaussian_filter(rng.standard_normal((h, w)), (sy, sx), mode='wrap'); return n / n.std() * k
def relief(H, k): dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * k; dy = (np.roll(H, 1, 0) - np.roll(H, -1, 0)) * k; n = np.dstack([-dx, -dy, np.ones_like(H)]); return n / np.linalg.norm(n, axis=2, keepdims=True)
def skin(name, to, keep=.8, hue=.4, turn=0, squeeze=(1, 1)):
    f = scan(name); a = lambda k: np.asarray(f(k).convert('RGB').resize((L, L), Image.LANCZOS)) / 255.; c, n = lin(a('Color')), a('NormalGL') * 2 - 1
    if turn: c, n = np.rot90(c), np.rot90(n); n = np.dstack([-n[..., 1], n[..., 0], n[..., 2]])
    m = c.mean((0, 1)); r = c / m; g = r.mean(2, keepdims=True); return np.clip(to * (1 + (g - 1) * keep + (r - g) * hue), .006, .8), n
def bark(k, rng):
    if k == 'plane':      # olive, grey and cream plates
        c, n = skin('Bark009', rgb(150, 142, 116), .95, 1.); a, b = noise(rng, L, L, 17, 10), noise(rng, L, L, 5, 4); q = a + b * .5; m = lambda t, s=.12: np.clip((q - t) / s, 0, 1)[..., None]; c = c * (1 - m(.55) * .5) + rgb(118, 114, 92) * m(.55) * .5 * c.mean(2, keepdims=True) / c.mean(); lo = np.clip((-q - .95) / .08, 0, 1)[..., None]; c = c * (1 - lo * .6) + rgb(188, 180, 150) * lo * .6; n2 = relief(np.clip((q - .55) / .08, 0, 1) + np.clip((-q - .95) / .08, 0, 1) * -1., .5); n = n + n2 * (1, 1, 0); return c * .92, n
    if k == 'evergreen': c, n = skin('Bark010', rgb(136, 130, 118), .8, .3); return c * (1 + .1 * np.clip(noise(rng, L, L, 4, 40), -2, 2))[..., None], n
    if k == 'blossom': c, n = skin('Bark003', rgb(84, 72, 65), 1.1, .3, 1); s = np.clip(noise(rng, L, L, 1.6, 16) - 1.5, 0, 1)[..., None]; return c * (1 - s * .6) + rgb(150, 122, 100) * s * .6, n
    if k == 'ginkgo': return skin('Bark001', rgb(122, 113, 100), .8, .4)
    if k == 'palm_fan':   # rings of old leaf bases and fine upright cracks
        c, n = skin('Bark015', rgb(132, 120, 104), .7, .3); y = np.arange(L)[:, None] / L; wob = noise(rng, L, L, 30, 40, .012); p = ((y + wob) * 11) % 1; H = np.exp(-((p - .5) / .09) ** 2) * -1. + noise(rng, L, L, 24, 1.6, .28); return np.clip(c * (1 + .30 * np.clip(H, -1.5, 1))[..., None], .01, .7), n * (.6, .6, 1) + relief(H, 1.1) * (1, 1, 0)
    if k == 'palm_feather':      # diamond scars of cut leaves, eight across and eight up
        y, x = np.mgrid[0:L, 0:L] / L; N = 5; M = 6; H = np.zeros((L, L)); T = np.zeros((L, L)); wx, wy = noise(rng, L, L, 30, 30, .010), noise(rng, L, L, 30, 30, .010); X, Y = (x + wx) * N, (y + wy) * M; best = np.full((L, L), 9.); idd = np.zeros((L, L))
        for o in (0, 1): u = (X + o * .5) % 1 - .5; v = (Y + o * .5) % 1 - .5; d = abs(u) * 2 + abs(v) * 2; i = np.floor(X + o * .5) % N * 7 + np.floor(Y + o * .5) % M * 31 + o * 13; b = d < best; best = np.where(b, d, best); T = np.where(b, v, T); idd = np.where(b, i, idd)
        H = np.clip((1. - best) * 3.2, 0, 1) * (.72 + .35 * T) + noise(rng, L, L, 1.2, 5, .05); r = np.sin(idd * 12.9898) * 43758.5453 % 1; c, n = skin('Bark012', rgb(134, 112, 86), .55, .3); c = c * (.42 + .75 * np.clip(H, 0, 1.2) + .14 * (r - .5))[..., None]; g = np.clip((1. - best) * 4, 0, 1)[..., None]; return np.clip(c, .012, .7), n * (.35, .35, 1) + relief(nd.gaussian_filter(H, .8, mode='wrap'), 3.2) * (1, 1, 0)
    if k == 'eucalyptus':     # cream, blue-grey and tan in long streaks, with ribbons coming off
        yy, xx = np.mgrid[0:L, 0:L]; w = lambda im, o: nd.map_coordinates(im, [yy, xx + o], order=1, mode='wrap'); off = noise(rng, L, L, 70, 45, 16) + noise(rng, L, L, 22, 18, 4)
        a, b, d = w(noise(rng, L, L, 80, 9), off), noise(rng, L, L, 48, 30), w(noise(rng, L, L, 130, 24), off); q = a * .7 + d * .55 + b * .45; q /= q.std(); c5, n5 = skin('Bark005', rgb(166, 156, 138), .8, .3); c15, n15 = skin('Bark015', rgb(140, 120, 99), .7, .3); s = lambda t, w: np.clip((q - t) / w, 0, 1)[..., None]; g = np.clip((w(b, off) + .3) / 1.2, 0, 1)[..., None]
        c = c5 * (1 - g * .6) + rgb(132, 137, 130) * g * .6; c = c * (1 + .05 * w(noise(rng, L, L, 60, 5), off)[..., None]); t = np.clip((-q - .55) / .5, 0, 1)[..., None]; c = c * (1 - t * .55) + rgb(176, 162, 134) * t * .55; m = s(1.5, .3); e = np.clip(1 - abs(q - 1.5) / .1, 0, 1)[..., None]; return np.clip((c * (1 - m) + c15 * m) * (1 - .3 * e), .012, .8), n5 * (1 - m) + n15 * m + relief(np.clip((q - 1.45) / .14, 0, 1), 1.) * (1, 1, 0)
    if k == 'cypress': c, n = skin('Bark014', rgb(120, 106, 93), .8, .25); return c, n
    if k == 'pine': c, n = skin('Bark004', rgb(94, 80, 70), .95, .4); return c, n
    if k == 'olive': c, n = skin('Bark007', rgb(118, 112, 98), .85, .3); return c, n
    if k == 'cordyline': return skin('Bark011', rgb(140, 126, 106), .8, .3)
    if k == 'redwood': c, n = skin('Bark012', rgb(112, 80, 62), .95, .3); f = noise(rng, L, L, 70, 5); return np.clip(c * (1 + .22 * f)[..., None], .01, .6), n + relief(f, .35) * (1, 1, 0)

def tw(k, rng):
    """Four quarters of a kind's layer: twig, twig, clump, clump."""
    W = rgb(92, 78, 62)
    if k == 'plane':
        gr, go = leaves('LeafSet010'), leaves('LeafSet021') + leaves('LeafSet028', 3, [4, 6, 7, 12, 13]); br = leaves('LeafSet028', 3, [8, 9, 12]) + leaves('LeafSet030', 1, [1, 5]); pal = [[l.tone(rgb(*c), .6, .5) for l in s] for s, c in ((gr, (104, 110, 48)), (gr, (132, 122, 52)), (go, (166, 134, 62)), (go, (140, 104, 54)), (br, (118, 80, 48)))]; P = lambda r, _: (lambda s: s[r.integers(len(s))])(pal[r.choice(5, p=[.27, .23, .24, .16, .10])]); return [broad(rng, gr, W, n, p, z, tone=P, reach=w or .8, tilt=.85, wide=w > 0) for n, p, z, w in ((4, 4, .27, 0), (5, 3, .25, 0), (17, 3, .14, .26), (19, 3, .135, .24))]
    if k == 'evergreen':
        a = [l.tone(rgb(66, 86, 44), .7, .3) for l in leaves('LeafSet003', 0, [2, 3]) + leaves('LeafSet022', 0, [1, 2, 4, 5])]; b = [l.tone(rgb(88, 108, 54), .7, .3) for l in leaves('LeafSet022', 0, [1, 2, 5])]; s = [l.tone(rgb(68, 88, 46), .9, .35) for l in leaves('LeafSet002')]; P = lambda r, l: (a if r.random() < .82 else b)[r.integers(3)]
        return [broad(rng, a, W, 7, 7, .165, tone=P, tilt=.9), broad(rng, a, W, 8, 6, .16, tone=P, tilt=.9), broad(rng, a, W, 30, 4, .088, tilt=.9, tone=P, reach=.24, wide=True, stems=3), broad(rng, s, W, 24, 3, .15, tilt=.8, tone=lambda r, l: s[r.integers(6)], reach=.2, wide=True, stems=3)]
    if k == 'blossom': f = flower(rgb(236, 208, 210), rgb(190, 110, 120)); lv = [l.tone(rgb(*c), .6, .4) for l in leaves('LeafSet007', 3)[:3] for c in ((124, 70, 52), (150, 104, 60))]; w = rgb(80, 67, 60); return [bare(rng, w, 3, f, lv, 4, 1, .055), bare(rng, w, 4, f, lv, 2, 2, .055), bare(rng, w, 5, f, lv, 9, 4, .030), bare(rng, w, 6, f, lv, 6, 5, .030)]
    if k == 'ginkgo': a = [ginkgo_leaf(rng, rgb(*c)) for c in ((212, 168, 52), (222, 180, 66), (204, 158, 44), (196, 168, 70), (182, 160, 66), (214, 172, 58))]; return [broad(rng, a, W, 4, 9, .15, .8, .95), broad(rng, a, W, 5, 7, .15, .8, .95), broad(rng, a, W, 17, 6, .08, .9, .95, reach=.34, wide=True, stems=4), broad(rng, a, W, 19, 5, .08, .9, .95, reach=.32, wide=True, stems=4)]
    if k == 'palm_fan': return [fan(rng, rgb(98, 116, 62)), fan(rng, rgb(88, 106, 58), 2.3, 42, .7), fan(rng, rgb(158, 128, 88), 1.0, 26, .35, True), fan(rng, rgb(140, 112, 78), .8, 22, .5, True)]
    if k == 'palm_feather': return [frond(rng, rgb(82, 100, 58)), frond(rng, rgb(150, 124, 80), n=70, dead=True)]
    if k == 'eucalyptus':
        a = [blade(rng.uniform(.10, .14), rng.uniform(.12, .3) * rng.choice([-1, 1]), rgb(*c), rgb(168, 168, 132), rgb(118, 92, 70)) for c in ((92, 108, 78), (102, 116, 92), (84, 102, 74), (114, 122, 92), (98, 112, 86), (128, 112, 74)) for _ in range(2)]
        def hang(n, per, z):      # leaves hang straight down from arching twigs
            c = Canvas(z=.8); jobs = []
            for i in range(n): p = curve(rng, .5 + rng.uniform(-.1, .1), rng.uniform(.3, .62), rng.uniform(-1.9, 1.9), rng.uniform(.3, .5), 1.2); p[:, 1] = np.clip(p[:, 1], .05, .97); p[:, 0] = np.clip(p[:, 0], .04, .96); c.stroke(p, 5, 2.5, rgb(130, 100, 70), .8); jobs += [(p[rng.integers(2, 10)], rng.normal(np.pi, .42)) for _ in range(per)]
            c.stroke([(.5, 0), (.5, .3), (.5, .5)], 7, 5, rgb(130, 100, 70), .7)
            for r, j in enumerate(rng.permutation(len(jobs))): q, t = jobs[j]; c.put(a[rng.integers(len(a))], q[0], q[1], z * rng.uniform(.75, 1.15), t, (rng.uniform(-.5, .5), rng.uniform(-1., 1.)), .55 + .5 * r / len(jobs))
            return c
        def mass(n, per, z):
            c = Canvas(z=.8); jobs = []
            for i in range(n): p = sprig(rng, i, n, .3); p[:, 1] += .07; c.stroke(p, 3.5, 2, rgb(130, 100, 70), .8); jobs += [(p[rng.integers(2, 10)], rng.normal(np.pi, .4)) for _ in range(per)]
            for r, j in enumerate(rng.permutation(len(jobs))): q, t = jobs[j]; c.put(a[rng.integers(len(a))], q[0], q[1], z * rng.uniform(.7, 1.15), t, (rng.uniform(-.5, .5), rng.uniform(-1., 1.)), .55 + .5 * r / len(jobs))
            return c
        return [hang(6, 10, .33), hang(7, 9, .32), mass(24, 7, .165), mass(27, 6, .16)]
    if k == 'cypress': a = [l.tone(rgb(*c), .75, .3) for l in leaves('LeafSet019', 3) for c in ((60, 76, 42), (70, 84, 46), (52, 68, 40))]; f = lambda n, p, z, w=0: broad(rng, a, W, n, p, z, 1.1, .5, start=.0, reach=w or .62, stems=7 if not w else 3, wide=w > 0); return [f(7, 4, .34), f(8, 4, .33), f(22, 2, .17, .16), f(25, 2, .16, .15)]
    if k == 'pine': c = rgb(82, 100, 52); return [needles(rng, c, W, 5, 62, .27, w=5.5), needles(rng, c, W, 6, 55, .26, w=5.5), needles(rng, c, W, 27, 26, .088, w=3.2, wide=.12), needles(rng, c, W, 30, 24, .085, w=3.2, wide=.19)]
    if k == 'olive': a = [blade(rng.uniform(.15, .19), rng.uniform(-.05, .05), rgb(*c), rgb(*c) * 1.5, h=300) for c in ((104, 114, 84), (98, 108, 78), (92, 104, 74), (156, 162, 138), (148, 154, 130), (112, 120, 90)) for _ in range(2)]; return [broad(rng, a, W, 8, 13, .115, 1., .9), broad(rng, a, W, 9, 12, .115, 1., .9), broad(rng, a, W, 40, 6, .064, 1.1, .9, reach=.24, wide=True, stems=3), broad(rng, a, W, 44, 6, .062, 1.1, .9, reach=.23, wide=True, stems=3)]
    if k == 'cordyline': return [sword(rng, rgb(*c)) for c in ((92, 106, 60), (80, 96, 54), (104, 112, 66), (150, 128, 86))] + [rosette(rng, rgb(92, 106, 60)), rosette(rng, rgb(86, 100, 58))]
    if k == 'redwood': c = rgb(64, 84, 46); return [redwood(rng, c, W, 9), redwood(rng, c, W, 11), redwood(rng, c, W, 28, .032, .34), redwood(rng, c, W, 32, .031, .32)]
    if k == 'under':
        iv = [l.tone(rgb(*c), .6, .3) for l in leaves('LeafSet029', 1)[:7] for c in ((58, 78, 42), (72, 92, 48))]; s = [l.tone(rgb(66, 84, 44), .9, .35) for l in leaves('LeafSet002')]; return [fern(rng, rgb(76, 98, 46), 11), scatter(rng, iv, 210, .15, False, .5), tuft(rng, 120, .95, [rgb(104, 122, 58), rgb(126, 134, 70), rgb(168, 152, 96), rgb(92, 110, 52)]), broad(rng, s, W, 16, 6, .15, 1.1, .8, tone=lambda r, l: s[r.integers(6)])]
    if k == 'shoots':
        go, br = leaves('LeafSet021') + leaves('LeafSet028', 3, [4, 6, 7, 12, 13]), leaves('LeafSet028', 3, [8, 9, 12]) + leaves('LeafSet030', 1, [1, 5]); pal = [[l.tone(rgb(*c), .6, .45) for l in s] for s, c in ((go, (146, 126, 82)), (go, (132, 108, 72)), (br, (112, 86, 62)), (go, (122, 116, 74)))]; P = lambda r, _: (lambda s: s[r.integers(len(s))])(pal[r.choice(4, p=[.32, .33, .22, .13])])
        return [rods(rng, n, go, P, o, z, p) for n, o, z, p in ((6, .45, .125, 10), (7, .6, .12, 9), (12, .95, .108, 9), (14, 1.1, .104, 9))]
    if k == 'litter':
        gr = [l.tone(rgb(*c), .6, .5) for l, c in zip(leaves('LeafSet028', 3, [4, 6, 7, 12, 13]) + leaves('LeafSet021')[:4] + leaves('LeafSet028', 3, [8, 9, 12]), [(168, 136, 64), (150, 112, 58), (134, 92, 52), (172, 142, 78), (120, 84, 52)] * 3)]; gk = [ginkgo_leaf(rng, rgb(*c)) for c in ((216, 176, 62), (206, 164, 54), (190, 158, 72), (222, 184, 82))]; eu = [blade(.13, .22, rgb(*c), rgb(170, 140, 100)) for c in ((138, 106, 74), (112, 90, 66), (128, 116, 84), (92, 78, 60))]
        c = Canvas(); d = np.hypot(*(np.mgrid[0:S, 0:S] / S - .5)); sq = np.maximum(*abs(np.mgrid[0:S, 0:S] / S - .5)); H = noise(rng, S, S, 5, 5) + noise(rng, S, S, 2, 2, .6) + noise(rng, S, S, 40, 40, .7); c.a[:] = np.clip((.485 - sq) * 200, 0, 1); c.c[:] = rgb(82, 68, 54) * np.clip(1 + .22 * H, .3, 2)[..., None]; c.n[:] = relief(H, 1.2)
        chip = [blade(.2, 0, rgb(*q), rgb(*q), h=120) for q in ((128, 100, 74), (106, 82, 62), (150, 122, 92), (92, 74, 58))]
        for _ in range(420): c.put(chip[rng.integers(4)], rng.uniform(.04, .96), rng.uniform(.04, .96), rng.uniform(.03, .07), rng.uniform(0, 6.28), (rng.uniform(-.5, .5), rng.uniform(-.5, .5)), rng.uniform(.6, 1.1), .3)
        c.a *= np.clip((.485 - sq) * 200, 0, 1); return [scatter(rng, gr, 34, .115), scatter(rng, gk, 150, .06), scatter(rng, eu, 60, .13), c]

def layer(i):
    if i < 12: c, n = bark(KINDS[i], np.random.default_rng(100 + i)); return c, np.ones((L, L)), n
    k = (KINDS + ['under', 'litter', 'shoots'])[i - 12]; q = tw(k, np.random.default_rng(200 + i)); C, A, N = np.zeros((L, L, 3)), np.zeros((L, L)), np.zeros((L, L, 3)); N[..., 2] = 1; H = L // 2
    if k == 'palm_feather': parts = [(q[0], 0, 0, H, L), (q[1], H, 0, H, L)]; parts = [(p.small(128, L) if False else p.small(H, L), x, y, w, h) for p, x, y, w, h in parts]
    elif k == 'cordyline':
        parts = []
        for j in range(4): cv = Canvas(256, 2048); cv.c, cv.a, cv.n = q[j].c, q[j].a, q[j].n; parts.append((cv.small(64, L), j * 64, 0, 64, L))
        parts += [(q[4].small(H, H), H, 0, H, H), (q[5].small(H, H), H, H, H, H)]
    else: parts = [((p.fit() if p.z < 1 else p).small(H, H), (j & 1) * H, (j >> 1) * H, H, H) for j, p in enumerate(q)]
    for (c, a, n), x, y, w, h in parts:
        if k != 'cordyline' or w > 64: a = a.copy(); a[:, :1] = a[:, -1:] = 0; a[:1] = 0
        C[y:y+h, x:x+w], A[y:y+h, x:x+w], N[y:y+h, x:x+w] = c, a, n
    return C, A, N
def cuts(A):
    """For each quarter and mip the alpha at which as much of the picture stays as at full size."""
    out = []
    for q in range(4):
        x, y = (q & 1) * L // 2, (q >> 1) * L // 2; a = A[y:y+L//2, x:x+L//2]; want = (a > .5).mean(); r = [.5]
        while len(r) < 8: a = a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean((1, 3)); r.append(float(np.clip(np.quantile(a, 1 - want), .04, .5)) if 0 < want < 1 else .5)
        out.append(r)
    return out
def main():
    todo = [int(a) for a in sys.argv[1:]] or range(N_)
    for i in todo:
        C, A, N = layer(i); N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6); u8 = lambda v: np.clip(np.round(v * 255), 0, 255).astype(np.uint8); Image.fromarray(u8(srgb(np.clip(C, 0, 1)))).save(f'{TMP}/c{i:02d}.png'); Image.fromarray(u8(A)).save(f'{TMP}/a{i:02d}.png'); Image.fromarray(u8(N * .5 + .5)).save(f'{TMP}/n{i:02d}.png'); json.dump(cuts(A), open(f'{TMP}/k{i:02d}.json', 'w')); print(i, 'mean', np.round(srgb((C * A[..., None]).sum((0, 1)) / A.sum()) * 255).astype(int), 'cover', round(float((A > .5).mean()), 2), flush=True)
    if any(not os.path.exists(f'{TMP}/c{i:02d}.png') for i in range(N_)): return
    COL = 7; ROW = 4
    for p, q in (('c', 'color'), ('n', 'normal'), ('a', 'mask')):
        im = Image.new('RGB' if p != 'a' else 'L', (COL * L, ROW * L), (128, 128, 255) if p == 'n' else 0)
        for i in range(N_): im.paste(Image.open(f'{TMP}/{p}{i:02d}.png'), ((i % COL) * L, i // COL * L))
        im.save(f'{TMP}/{q}.png'); subprocess.run(['cwebp', '-quiet', '-mt', '-m', '6', *(['-q', '84', '-sharp_yuv'] if p == 'c' else ['-q', '78'] if p == 'n' else ['-q', '90']), f'{TMP}/{q}.png', '-o', f'{OUT}/{q}.webp'], check=True); print(q, os.path.getsize(f'{OUT}/{q}.webp') / 1e6, 'MB')
    json.dump([c for i in range(N_) for c in json.load(open(f'{TMP}/k{i:02d}.json'))], open(f'{TMP}/cut.json', 'w'))
if __name__ == '__main__': main()
