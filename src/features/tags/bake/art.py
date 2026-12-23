"""Draws the paint itself: tags, throw-ups, stickers, rolled-over patches, murals. Everything is made of strokes with a cap, a pressure and drips, no font and nobody's piece copied.
The words are harmless inventions (fog, food, sea). Used by pipeline/x_tags.py art."""
import math, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
R = np.random.default_rng
# ------------------------------------------------ hand: letters as strokes; a point given twice is a corner
A = {'A': [[(0, 0), (.45, 1), (.45, 1), (.95, 0)], [(.12, .36), (.88, .42)]], 'B': [[(.1, 0), (.1, 1), (.1, 1), (.7, .95), (.72, .65), (.2, .52), (.2, .52), (.85, .45), (.85, .08), (.05, 0)]], 'C': [[(.9, .82), (.55, 1), (.1, .65), (.12, .25), (.5, 0), (.95, .18)]], 'D': [[(.12, 0), (.12, 1), (.12, 1), (.75, .85), (.9, .45), (.6, .05), (0, .02)]],
    'E': [[(.85, .87), (.4, 1), (.15, .75), (.5, .53), (.5, .53), (.1, .3), (.35, 0), (.92, .14)]], 'F': [[(.92, 1), (.1, .95), (.1, .95), (.15, -.12)], [(.1, .5), (.72, .56)]], 'G': [[(.9, .85), (.5, 1), (.08, .6), (.15, .12), (.6, 0), (.9, .2), (.88, .48), (.88, .48), (.5, .46)]], 'H': [[(.1, 1), (.12, 0)], [(.85, 1.05), (.85, -.05)], [(.1, .48), (.88, .55)]], 'I': [[(.3, 1), (.28, 0)]],
    'J': [[(.72, 1), (.72, .2), (.4, -.05), (.05, .2)], [(.35, 1), (1, 1)]], 'K': [[(.12, 1), (.12, 0)], [(.85, 1), (.15, .45), (.15, .45), (.95, -.05)]], 'L': [[(.15, 1), (.12, .04), (.12, .04), (.95, .08)]], 'M': [[(0, 0), (.12, 1), (.12, 1), (.5, .3), (.5, .3), (.9, 1), (.9, 1), (1.05, 0)]], 'N': [[(.08, 0), (.1, 1), (.1, 1), (.85, .02), (.85, .02), (.9, 1.05)]], 'O': [[(.55, 1), (.1, .75), (.1, .2), (.5, 0), (.92, .3), (.86, .82), (.45, 1), (.28, .9)]],
    'P': [[(.12, -.08), (.12, 1), (.12, 1), (.8, .95), (.85, .6), (.5, .42), (.12, .45)]], 'Q': [[(.55, 1), (.1, .75), (.1, .2), (.5, 0), (.92, .3), (.86, .82), (.45, 1)], [(.55, .3), (1.02, -.12)]], 'R': [[(.1, 0), (.1, 1), (.1, 1), (.8, .92), (.78, .58), (.15, .48), (.15, .48), (.95, -.05)]], 'S': [[(.9, .88), (.5, 1.02), (.12, .78), (.45, .52), (.88, .28), (.5, -.02), (.05, .15)]], 'T': [[(-.05, .95), (1, 1)], [(.5, .98), (.48, -.05)]],
    'U': [[(.08, 1), (.08, .25), (.45, -.02), (.85, .25), (.88, 1.02)]], 'V': [[(.05, 1), (.45, 0), (.45, 0), (.95, 1.05)]], 'W': [[(0, 1), (.25, 0), (.25, 0), (.5, .7), (.5, .7), (.75, 0), (.75, 0), (1.05, 1.05)]], 'X': [[(.05, 1), (.95, 0)], [(.92, 1.02), (.02, -.02)]], 'Y': [[(.05, 1), (.45, .5)], [(.95, 1.03), (.3, -.15)]], 'Z': [[(.05, .95), (.92, 1), (.92, 1), (.05, .02), (.05, .02), (1, .05)]],
    '2': [[(.1, .8), (.5, 1), (.85, .75), (.1, .02), (.1, .02), (.95, .05)]], '3': [[(.1, .92), (.6, 1), (.75, .7), (.35, .53), (.35, .53), (.9, .3), (.5, -.02), (.05, .1)]], '4': [[(.7, 0), (.65, 1), (.65, 1), (.05, .35), (.05, .35), (1, .38)]], '7': [[(.05, .95), (.92, 1), (.92, 1), (.35, 0)]], '8': [[(.5, .52), (.15, .8), (.5, 1), (.82, .8), (.5, .52), (.1, .22), (.5, 0), (.9, .22), (.5, .52)]], '9': [[(.85, .7), (.45, .5), (.15, .75), (.5, 1), (.85, .75), (.7, 0)]]}
SLIT = {'A': [(.46, .5)], 'B': [(.4, .75), (.45, .26)], 'D': [(.45, .5)], 'O': [(.5, .5)], 'P': [(.46, .72)], 'Q': [(.5, .5)], 'R': [(.45, .74)], '8': [(.5, .77), (.5, .25)], '9': [(.5, .75)], '4': [(.45, .5)]}
WIDE = {'I': .4, 'M': 1.25, 'W': 1.3, 'J': .85, 'L': .8, 'E': .8, 'F': .85, 'S': .8, 'T': .9}
def curve(P, n=14):
    """Smooth line through points; a doubled point is a corner."""
    P = [np.array(p, float) for p in P]; runs = [[P[0]]]
    for a, b in zip(P, P[1:]):
        if np.allclose(a, b): runs.append([b])
        else: runs[-1].append(b)
    out = []
    for r in runs:
        if len(r) < 2: continue
        q = [2 * r[0] - r[1]] + r + [2 * r[-1] - r[-2]]
        for k in range(1, len(q) - 2):
            a, b, c, d = q[k - 1:k + 3]; t = np.linspace(0, 1, n, endpoint=k == len(q) - 3)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    return np.vstack(out)
def resample(p, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(2, int(d[-1] / step)); t = np.linspace(0, d[-1], n); return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]
S4 = 4
class Can:
    """A spray can on a wall w x h pixels (drawn four times as large)."""
    def __init__(s, w, h, g): s.w, s.h, s.g = w, h, g; s.core = Image.new('L', (w * S4, h * S4)); s.d = ImageDraw.Draw(s.core); s.dots = Image.new('L', (w * S4, h * S4)); s.e = ImageDraw.Draw(s.dots)
    def line(s, p, r, chisel=None, taper=.0, spit=1., drip=0.):
        """p in pixels; r = half width. The can speeds up in the middle of a stroke (thinner) and rests at its ends (fatter, drips)."""
        g = s.g; p = resample(np.asarray(p, float), max(.6, r * .22)); n = len(p); t = np.linspace(0, 1, n); v = np.gradient(p, axis=0); a = np.arctan2(v[:, 1], v[:, 0]); wob = np.interp(t, np.linspace(0, 1, 7), g.uniform(.86, 1.1, 7)); rr = r * wob * (1 + .16 * np.exp(-t * 14) + .1 * np.exp(-(1 - t) * 14)) * (1 - taper * np.clip((t - .6) / .4, 0, 1))
        if chisel is not None: rr = rr * (.32 + .78 * np.abs(np.sin(a - chisel)))
        for (x, y), q in zip(p * S4, rr * S4): s.d.ellipse((x - q, y - q, x + q, y + q), fill=255)
        m = int(n * .9 * spit)      # what flies past the line
        if m:
            k = g.integers(0, n, m); o = g.normal(0, 1, (m, 2)); o *= (r * g.uniform(1.0, 2.3, m) / np.maximum(np.hypot(*o.T), .1))[:, None]; q = p[k] + o
            for x, y in q * S4: z = g.uniform(.5, 1.7) * S4 * .32; s.e.ellipse((x - z, y - z, x + z, y + z), fill=int(g.uniform(90, 230)))
        for _ in range(g.poisson(drip)): k = int(g.choice([0, n - 1, g.integers(0, n)])); s.run(p[k, 0] + g.uniform(-r, r) * .5, p[k, 1], r * g.uniform(.16, .3), g.uniform(.08, .42) * s.h)
    def run(s, x, y, r, l):
        l = min(l, s.h - 2 - y); 
        if l < 3: return
        ys = np.linspace(y, y + l, int(l * 2)); xs = x + np.cumsum(s.g.normal(0, .02, len(ys)))
        for k, (a, b) in enumerate(zip(xs * S4, ys * S4)): q = max(.55, r * (1 - .35 * k / len(ys))) * S4; s.d.ellipse((a - q, b - q, a + q, b + q), fill=235)
        q = max(.8, r * 1.15) * S4; s.d.ellipse((xs[-1] * S4 - q, ys[-1] * S4 - q * 1.3, xs[-1] * S4 + q, ys[-1] * S4 + q * 1.1), fill=255)
    def done(s, soft=.5, mist=2.2, haze=.35):
        c = np.asarray(s.core.filter(ImageFilter.GaussianBlur(soft * S4)), np.float32) / 255; f = np.asarray(s.core.resize((s.w, s.h), Image.BOX).filter(ImageFilter.GaussianBlur(mist)), np.float32) / 255; d = np.asarray(s.dots, np.float32) / 255
        q = lambda a: a.reshape(s.h, S4, s.w, S4).mean((1, 3)); n = s.g.uniform(.2, 1.5, (s.h, s.w)); return np.clip(1 - (1 - q(c)) * (1 - q(d) * .8) * (1 - np.clip(f * haze * n, 0, 1)), 0, 1)
def fit(ps, w, h, mx, my):
    a = np.vstack(ps); lo, hi = a.min(0), a.max(0); k = min((w - 2 * mx) / (hi[0] - lo[0]), (h - 2 * my) / (hi[1] - lo[1])); o = np.array([w, h]) / 2 - (lo + hi) / 2 * k; return [p * k + o for p in ps], k
def word(txt, g, slant=.15, space=.12, env=0, bounce=.05, jit=.05, wide=1., kick=0., join=False):
    """The strokes of a word in one hand, y downwards, letters about 1 high."""
    x = 0; out = []; n = len(txt); prev = None
    for k, c in enumerate(txt):
        if c == ' ': x += .5; continue
        q = k / max(1, n - 1); size = {0: 1, 1: 1.45 - .55 * min(1, q * 3), 2: 1 + .5 * (2 * q - 1) ** 2, 3: .85 + .5 * q, 4: 1.3 - .5 * q}[env] * g.uniform(1 - bounce, 1 + bounce); w = WIDE.get(c, 1) * .72 * wide * size; dy = g.normal(0, bounce)
        for st in A[c]:
            j = {}; pts = []
            for p in st: j.setdefault(p, (p[0] + g.normal(0, jit), p[1] + g.normal(0, jit))); pts.append(j[p])
            if kick and st is A[c][-1]: a, b = np.array(pts[-2]), np.array(pts[-1]); pts[-1] = tuple(b + (b - a) * kick * g.uniform(.2, 1))
            pts = [(x + a * w, dy + b * size) for a, b in pts]
            if join and prev is not None and st is A[c][0]: out[-1] = out[-1] + [((prev[0] + pts[0][0]) / 2, min(prev[1], pts[0][1]) - .12 * g.uniform(-.5, 1))] + pts
            else: out.append(pts)
        prev = out[-1][-1]; x += w + space * size
    W = x; return [np.array([(a + slant * b, -b) for a, b in p]) for p in out], W
def corners(p, q):
    """Transformed points q keep the doubled points of p."""
    return q
WORDS = 'KELP FOGO MOTH9 PLUMZ NIMBO BUTTR DUNE7 BRINE OTTR LUPIN GULLZ PICKL QUAIL SALTY YUZU3 RAMEN MOSSY FERNO TIDAL KOMBU FENNEL PEBL WOBBL SORREL ZEST OLIVE4 JELLY BISKIT MANGO8 NAPZ VESPR NOODL HUMM CARAWY DRIFT TUBA GINGR LICHN PAPAYA SODA MURK3 SEDGE EGRET9 WREN YARROW ONION LENTL AZUL KITE77 BASIL SPROUT ORBIT TAMARI FIZZ NORI CHOWDA MARSH LEMN JUNCO UMBRA RIPPL SUDS HERON OCHRE CRUMB WAFFL PLANKTN ZIGZAG BAY2BAY'.split()
def tag(i, w=256, h=128):
    """One tag. Every number is another hand: cap, slant, rhythm, flourish."""
    g = R(9100 + i); t = WORDS[i % len(WORDS)]; mode = ['skinny', 'fat', 'chisel', 'mop', 'skinny', 'wide', 'loop'][i % 7]; env = int(g.integers(0, 5)); low = g.random() < .3
    ps, W = word(t, g, slant=g.uniform(-.12, .42), space=g.uniform(-.12, .16), env=env, bounce=g.uniform(.03, .13), jit=g.uniform(.025, .075), wide=g.uniform(.7, 1.15) if mode != 'wide' else 1.35, kick=g.choice([0, .5, 1.2]), join=mode == 'loop' or g.random() < .18); ps = [curve(p) for p in ps]
    f = g.integers(0, 8); base = max(p[:, 1].max() for p in ps); L = ps[0][:, 0].min(); Q = max(p[:, 0].max() for p in ps); extra = []
    if f == 0: extra.append(curve([(Q, base + .1), (L + .1, base + .22), (L + .1, base + .22), (Q + .3, base + .42)]))
    if f == 1: extra.append(curve([(L - .1, base + .25), ((L + Q) / 2, base + .12), (Q + .35, base + .28), (Q + .1, base + .1), (Q + .1, base + .1)][:3])); extra.append(np.array([(Q + .14, base + .1), (Q + .38, base + .28), (Q + .12, base + .46)]))
    if f == 2: c = (L + Q) / 2 + g.uniform(-.6, .6); y = min(p[:, 1].min() for p in ps) - .12; extra.append(np.array([(c - .3, y), (c - .36, y - .36), (c - .13, y - .14), (c, y - .44), (c + .13, y - .14), (c + .36, y - .36), (c + .3, y), (c - .3, y)]))
    if f == 3: y = min(p[:, 1].min() for p in ps) - .1; c = L + .45; a = np.linspace(.4, 6.9, 30); extra.append(np.c_[c + np.cos(a) * .42, y + np.sin(a) * .12])
    if f == 4: extra += [np.array([(Q + .22 + .11 * k, -1.02), (Q + .17 + .11 * k, -.78)]) for k in (0, 1)] + [np.array([(L - .3 + .11 * k, -1.02), (L - .25 + .11 * k, -.78)]) for k in (0, 1)]
    if f == 5: c, y = Q + .42, -.55; a = np.arange(6) * 4 * math.pi / 5 - math.pi / 2; extra.append(np.c_[c + np.cos(a) * .27, y + np.sin(a) * .27])
    ps, k = fit(ps + extra, w, h * (.86 if mode in ('mop', 'fat') else 1), 15, 13); r = {'skinny': 1.75, 'fat': 4.6, 'chisel': 3.7, 'mop': 3.4, 'wide': 2.6, 'loop': 2.1}[mode] * g.uniform(.88, 1.15); r = min(r, k * .16); c = Can(w, h, g)
    for p in ps: c.line(p, r, chisel=.75 if mode == 'chisel' else None, taper=.5 if mode in ('skinny', 'loop') else .15, spit={'fat': 2.6, 'mop': .25, 'chisel': .1}.get(mode, 1.1), drip={'mop': .75, 'fat': .3}.get(mode, .03))
    soft = {'fat': .95, 'mop': .32, 'chisel': .3}.get(mode, .5); return c.done(soft, 3.2 if mode == 'fat' else 1.8, {'fat': .6, 'mop': .06, 'chisel': .04}.get(mode, .3))
BLOBS = 'FOAM KOI YAM OHM BOP SOL OAT MEW PIP JAM DUO WAV OWL ELM LOOP BUN PEA KIT TOFU NOOK HUM ZEN MOSS PUFF ROOK UMI'.split()
def blob(i, w=512, h=256):
    """A throw-up: fat letters leaning on each other, quick fill, one outline, a shine. Returns coverage and tone (0 shine, .5 fill, 1 outline)."""
    g = R(7300 + i); t = BLOBS[i % len(BLOBS)]; ss = 2; W, H = w * ss, h * ss; ps = []; x = 0; own = []; kind = i % 4
    for k, c in enumerate(t):
        s = g.uniform(.92, 1.12); wd = WIDE.get(c, 1) * .86 * s; rot = g.normal(0, .08); dy = g.normal(0, .06)
        for st in A[c]: p = curve([(a, b) for a, b in st]); p = np.c_[p[:, 0] * wd, -p[:, 1] * s * .9]; p = np.c_[p[:, 0] * math.cos(rot) - p[:, 1] * math.sin(rot) + x, p[:, 1] * math.cos(rot) + p[:, 0] * math.sin(rot) + dy]; ps.append(p); own.append((k, 0))
        for a, b in SLIT.get(c, []): ps.append(np.array([(x + a * wd - .02, -(b + .09) * s * .9 + dy), (x + a * wd + .02, -(b - .09) * s * .9 + dy)])); own.append((k, 1))
        x += wd + g.uniform(.12, .22)
    ps, k = fit(ps, W, H * .93, 74, 74); r = k * g.uniform(.2, .25); r = min(r, 62); line = g.uniform(3.4, 5.6) * ss / 2; cov = np.zeros((H, W), np.float32); tone = np.full((H, W), .5, np.float32); order = list(range(len(t))); 
    if g.random() < .5: order.reverse()
    wob = nd.gaussian_filter(g.normal(0, 1, (H, W)), 16); wob *= 2.2 / wob.std(); un = np.zeros((H, W), bool); draw = []
    for n in order:
        im = Image.new('L', (W, H), 255); d = ImageDraw.Draw(im)
        for p, (o, sl) in zip(ps, own):
            if o == n and not sl: d.line([tuple(q) for q in p], fill=0, width=3)
        q = nd.distance_transform_edt(np.asarray(im) > 128) + wob; M = q < r; M = nd.binary_closing(M, iterations=6) | M; sd = nd.distance_transform_edt(~M) - nd.distance_transform_edt(M); draw.append((n, M, sd)); un |= M
    U = nd.distance_transform_edt(~un); aa = lambda q: np.clip(.5 - q / ss, 0, 1)
    if kind == 1: d3 = (int(9 * ss), int(9 * ss)); sh = np.zeros_like(un); [np.logical_or(sh, nd.shift(un, (d3[1] * q / 6, -d3[0] * q / 6), order=0), out=sh) for q in range(1, 7)]; a = aa(nd.distance_transform_edt(~sh) - 1); cov = np.maximum(cov, a); tone = tone * (1 - a) + a
    if kind == 2: a = aa(U - line * 2.6) ; cov = np.maximum(cov, a * .96); tone = tone * (1 - a) + 0 * a      # a pale halo round the whole
    for n, M, sd in draw:
        yy = np.arange(H)[:, None]; streak = nd.gaussian_filter(g.normal(0, 1, (H, W)), (3.2, 60)); streak /= streak.std(); fill = np.clip(.93 + .1 * streak, .55, 1) if kind != 3 else np.clip(.12 + .5 * (streak > .55), 0, 1) * .8; a = aa(sd); cov = np.where(a > 0, cov * (1 - a) + a * np.maximum(fill, 0), cov); tone = tone * (1 - a) + a * (.5 + .05 * np.clip(streak, -1, 1)); o = aa(np.abs(sd + line * .3) - line); o = np.asarray(Image.fromarray((o * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8 * ss)), np.float32) / 255; cov = np.maximum(cov, o); tone = tone * (1 - o) + o
        im = Image.new('L', (W, H)); d = ImageDraw.Draw(im)
        for p, (oo, sl) in zip(ps, own):
            if oo == n and sl: d.line([tuple(q) for q in p], fill=255, width=int(line * 1.7))
        s = np.asarray(im.filter(ImageFilter.GaussianBlur(ss * .8)), np.float32) / 255 * (sd < -line); cov = np.maximum(cov, s); tone = tone * (1 - s) + s
        if kind != 3:       # shine near the upper left edge
            gy, gx = np.gradient(nd.gaussian_filter(sd, 5)); e = np.clip((-gx - gy) * 1.2 - .75, 0, 1) * aa(np.abs(sd + r * .48) - line * .62); e = nd.gaussian_filter(e, ss * .5) * (nd.gaussian_filter(g.random((H, W)), 9) > .49); e = np.clip(e * 1.6, 0, 1); tone = tone * (1 - e); cov = np.maximum(cov, e)
    c = Can(w, h, g); lo = np.argwhere(un); 
    for _ in range(int(g.integers(1, 6))): y, x = lo[g.integers(0, len(lo))]; col = np.nonzero(un[:, x])[0]; c.run(x / ss, col[-1] / ss - 2, g.uniform(1, 1.9), g.uniform(8, 36))
    dr = c.done(.3, 1, 0); q = lambda a: a.reshape(h, ss, w, ss).mean((1, 3)); cov, tone = q(cov), q(tone); new = np.clip(dr - cov, 0, 1); tone = np.where(new > .02, 1, tone); mist = nd.gaussian_filter(q(un.astype(np.float32)), 5) * g.uniform(.1, .6, (h, w)) * .3; cov = np.maximum(np.maximum(cov, dr), mist); return np.clip(cov, 0, 1), np.clip(tone, 0, 1)
def roll(i, w=256, h=128):
    """What the city or the owner leaves behind: a few passes of a roller, not quite square."""
    g = R(5200 + i); a = np.zeros((h, w), np.float32); up = i % 3 == 0; n = int(g.integers(3, 6)); L, D = (h, w) if up else (w, h); s = D / (n + .3); im = np.zeros((L, D), np.float32)
    for k in range(n):
        c = (k + .65) * s + g.normal(0, s * .05); x0, x1 = g.uniform(3, L * .1), L - g.uniform(3, L * .12); x = np.arange(L)[:, None]; y = np.arange(D)[None]; wb = np.interp(np.arange(L), np.linspace(0, L, 6), g.normal(0, 1.4, 6))[:, None]; e = np.clip(s * .56 - np.abs(y - c - wb) + .5, 0, 1) * np.clip(np.minimum(x - x0, x1 - x) / 1.6 + g.normal(0, .5, (1, D)).cumsum(1) * .12, 0, 1); st = nd.gaussian_filter(g.normal(0, 1, (L, D)), (22, .8)); st /= st.std(); im = np.maximum(im, e * np.clip(.93 + .05 * st - .25 * np.clip((x - L * .72) / L, 0, 1) * (st > .4), 0, 1))
    a = im if up else im.T; a = a if up else a; a = a.reshape(h, w) if a.shape != (h, w) else a; t = nd.gaussian_filter(g.normal(0, 1, (h, w)), (1, 14) if not up else (14, 1)); return a, np.clip(.5 + .05 * t / t.std(), 0, 1)
def sticker(i, n=128):
    """Small things on poles and boxes: labels with a scribble, an eye, a fish, a flower, a moth."""
    g = R(3300 + i); ss = 6; N = n * ss; cov = Image.new('L', (N, N)); ton = Image.new('L', (N, N), 0); c, d = ImageDraw.Draw(cov), ImageDraw.Draw(ton); k = i % 8; m = N * .5; u = N / 100
    def both(f, tone): f(c, 255); f(d, int(tone * 255))
    E = lambda x, y, a, b, t: both(lambda q, v: q.ellipse(((x - a) * u, (y - b) * u, (x + a) * u, (y + b) * u), fill=v), t); B = lambda x0, y0, x1, y1, r, t: both(lambda q, v: q.rounded_rectangle((x0 * u, y0 * u, x1 * u, y1 * u), r * u, fill=v), t); L = lambda p, w, t: both(lambda q, v: q.line([(a * u, b * u) for a, b in p], fill=v, width=int(w * u), joint='curve'), t)
    if k in (0, 4): B(4, 22, 96, 78, 5, .5); B(8, 38, 92, 72, 2, 0); B(8, 26, 60, 33, 1, 0); p = [curve(q) for q in word(['OK', 'HI', 'YO', 'AHOY'][i // 4 % 4], g, .2, .05, jit=.05)[0]]; p, _ = fit(p, 78, 27, 3, 3); [L([(a + 11, b + 41) for a, b in q], 3.2, 1) for q in p]
    elif k == 1: E(50, 50, 46, 46, 1); E(50, 50, 42, 42, .5); L([(q[0], q[1]) for q in curve([(16, 50), (50, 26), (84, 50)])], 4, 1); both(lambda q, v: q.polygon([(a * u, b * u) for a, b in np.vstack([curve([(18, 50), (50, 30), (82, 50)]), curve([(82, 50), (50, 70), (18, 50)])])], fill=v), 0); E(50, 50, 14, 14, 1); E(45, 45, 4, 4, 0)
    elif k == 2: B(6, 14, 94, 86, 12, 0); both(lambda q, v: q.polygon([(a * u, b * u) for a, b in np.vstack([curve([(16, 50), (45, 28), (72, 50)]), [(90, 30), (86, 50), (90, 70)], curve([(72, 50), (45, 72), (16, 50)])])], fill=v), .5); E(32, 46, 4, 4, 1); [L(curve([(44 + 9 * j, 36), (49 + 9 * j, 50), (44 + 9 * j, 64)]), 2, 1) for j in range(3)]
    elif k == 3: E(50, 50, 47, 47, 0); [E(50 + 24 * math.cos(a), 50 + 24 * math.sin(a), 15, 15, .5) for a in np.arange(6) * math.pi / 3]; E(50, 50, 13, 13, 1)
    elif k == 5: both(lambda q, v: q.polygon([(50 * u, 4 * u), (96 * u, 90 * u), (4 * u, 90 * u)], fill=v), 1); both(lambda q, v: q.polygon([(50 * u, 15 * u), (87 * u, 84 * u), (13 * u, 84 * u)], fill=v), .5); L(curve([(30, 70), (42, 52), (52, 66), (62, 48), (72, 70)]), 5, 1)
    elif k == 6: E(50, 50, 46, 40, .5); [E(50 + s * 20, 44, 17, 15, 0) for s in (-1, 1)]; [E(50 + s * 15, 66, 11, 10, 0) for s in (-1, 1)]; [E(50 + s * 20, 44, 6, 6, 1) for s in (-1, 1)]; B(47, 28, 53, 78, 3, 1); [L(curve([(50, 30), (50 + s * 8, 18), (50 + s * 18, 14)]), 2, 1) for s in (-1, 1)]
    else: B(8, 8, 92, 92, 3, 1); [B(14, 14 + 13 * j, 86, 21 + 13 * j, 1, (0, .5)[j % 2]) for j in range(6)]; E(50, 50, 18, 18, 1); E(50, 50, 13, 13, 0)
    f = lambda q: np.asarray(q.resize((n, n), Image.BOX), np.float32) / 255; a, t = f(cov), f(ton); wear = nd.gaussian_filter(g.random((n, n)), 2.2); a = a * np.clip((wear - .4) * 30, .25, 1); return a, t

# ------------------------------------------------ murals: own pictures, flat paint and dark lines
MW, MH, M2 = 1024, 512, 2
hx = lambda c: (c >> 16, c >> 8 & 255, c & 255)
class Wall:
    """A wall 200 x 100 units large to paint on with shapes."""
    def __init__(s, bg, seed): s.g = R(seed); s.im = Image.new('RGB', (MW * M2, MH * M2), hx(bg)); s.d = ImageDraw.Draw(s.im); s.k = MW * M2 / 200
    def poly(s, p, c, line=None, w=.5): q = [(x * s.k, y * s.k) for x, y in p]; s.d.polygon(q, fill=hx(c)); line is not None and s.line(np.vstack([p, p[:1]]), w, line)
    def line(s, p, w, c, taper=0): p = resample(np.asarray(p, float), max(.12, w * .2)); n = len(p); [s.d.ellipse(((x - q) * s.k, (y - q) * s.k, (x + q) * s.k, (y + q) * s.k), fill=hx(c)) for (x, y), q in zip(p, w / 2 * (1 - taper * np.abs(np.linspace(-1, 1, n)) ** 2))]
    def dot(s, x, y, r, c, r2=None): r2 = r2 or r; s.d.ellipse(((x - r) * s.k, (y - r2) * s.k, (x + r) * s.k, (y + r2) * s.k), fill=hx(c))
    def ring(s, x, y, r, w, c): a = np.linspace(0, 2 * math.pi, 90); s.line(np.c_[x + np.cos(a) * r, y + np.sin(a) * r], w, c)
    def shape(s, parts, c, line=None, w=.6):
        """A body put together from fat strokes: [(points, width) ..]; one outline round the whole."""
        if line is not None: [s.line(p, q + w * 2, line) for p, q in parts]
        [s.line(p, q, c) for p, q in parts]
    def fade(s, y0, y1, a, b, soft=1.):
        a, b = np.array(hx(a), float), np.array(hx(b), float); A = np.asarray(s.im, float).copy(); i0, i1 = max(0, int(y0 * s.k)), min(MH * M2, int(y1 * s.k)); t = np.linspace(0, 1, i1 - i0)[:, None, None] ** soft; n = nd.gaussian_filter(s.g.random((i1 - i0, MW * M2)), (3, 26))[..., None]; t = np.clip(t + (n - .5) * 1.4, 0, 1); A[i0:i1] = a * (1 - t) + b * t; s.im = Image.fromarray(A.astype(np.uint8)); s.d = ImageDraw.Draw(s.im)
    def leaf(s, x, y, l, w, a, c, c2=None, line=None, veins=0, bend=0.):
        t = np.linspace(0, 1, 26); b = np.sin(math.pi * t ** .8) * w / 2; mid = np.c_[t * l, np.sin(t * math.pi * .5) * bend]; r = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); U = (mid + np.c_[0 * t, b]) @ r + (x, y); D = (mid - np.c_[0 * t, b]) @ r + (x, y); C = mid @ r + (x, y); s.poly(np.vstack([U, D[::-1]]), c); 
        if c2 is not None: s.poly(np.vstack([U, C[::-1]]), c2)
        if line is not None: s.line(np.vstack([U, D[::-1]]), .42, line); s.line(C[:-2], .38, line)
        for k in range(veins): i = int((k + 1) / (veins + 1.5) * 25); j = min(25, i + 3); s.line([C[i], C[i] * .18 + U[j] * .82], .26, line if line is not None else c2); s.line([C[i], C[i] * .18 + D[j] * .82], .26, line if line is not None else c2)
        return C[-1]
    def flower(s, x, y, r, n, c, c2, eye, line=None, turn=0., rows=1, slim=1.):
        for q in range(rows):
            f = 1 - q * .34
            for k in range(n): a = turn + (k + q * .5) * 2 * math.pi / n; s.leaf(x, y, r * f, r * f * 2.7 / n * 1.6 * slim, a, c if q % 2 == 0 else c2, None, line); s.line([(x + math.cos(a) * r * f * .2, y + math.sin(a) * r * f * .2), (x + math.cos(a) * r * f * .7, y + math.sin(a) * r * f * .7)], .45, c2 if q % 2 == 0 else c, .6)
        s.dot(x, y, r * .24, eye); g = s.g
        for k in range(12): a = k * 2.4; s.dot(x + math.cos(a) * r * .055 * k ** .5, y + math.sin(a) * r * .055 * k ** .5, .22, c2)
    def sun(s, x, y, r, c, c2, n=24, line=None, long=.75):
        for k in range(n): a = k * 2 * math.pi / n; q = r * (1 + long * (1 if k % 2 else .62)); v = math.pi / n * .8; s.poly(np.array([(x + math.cos(a - v) * r * 1.08, y + math.sin(a - v) * r * 1.08), (x + math.cos(a) * q, y + math.sin(a) * q), (x + math.cos(a + v) * r * 1.08, y + math.sin(a + v) * r * 1.08)]), c if k % 2 else c2)
        s.dot(x, y, r, c); s.ring(x, y, r * .8, .5, c2); s.ring(x, y, r * .55, .4, c2); [s.dot(x + math.cos(k * .7854) * r * .67, y + math.sin(k * .7854) * r * .67, r * .05, c2) for k in range(8)]
        if line: s.ring(x, y, r, .6, line)
    def hand(s, x, y, h, a, c, line, spread=.2, flip=1, dark=None):
        """An open hand seen from the palm; h = from wrist to the tip of the middle finger."""
        t = lambda p: np.array([(x + (u * flip * math.cos(a) - v * math.sin(a)) * h, y + (u * flip * math.sin(a) + v * math.cos(a)) * h) for u, v in p]); f = [(-.17, -.52, -.75, .092), (-.06, -.55, -.93, .1), (.055, -.55, -.88, .098), (.165, -.5, -.72, .084)]; parts = [(t([(-.09, .3), (-.08, -.2)]), .24 * h), (t([(.07, .3), (.08, -.2)]), .24 * h), (t([(-.1, -.15), (-.1, -.38)]), .2 * h), (t([(.1, -.15), (.1, -.38)]), .2 * h), (t([(0, -.1), (0, -.4)]), .3 * h)]; L = []
        for k, (u, v0, v1, w) in enumerate(f): b = u * (1 + spread * 1.8); parts.append((t(curve([(u, -.38), ((u + b) / 2, (v0 + v1) / 2), (b, v1)])), w * h))
        parts.append((t(curve([(-.12, -.12), (-.26, -.24), (-.36, -.42)])), .11 * h)); s.shape(parts, c, line, .55); d = dark or line
        for q in ([(-.17, -.33), (0, -.29), (.17, -.35)], [(-.17, -.26), (-.02, -.2), (.09, -.08)], [(-.1, -.3), (-.05, -.15), (-.09, .02)]): s.line(t(curve(q)), .42, d, .5)
        for u, v0, v1, w in f: b = u * (1 + spread * 1.8); [s.line(t([(u + (b - u) * q - w * .3, v0 + (v1 - v0) * q), (u + (b - u) * q + w * .3, v0 + (v1 - v0) * q)]), .3, d) for q in (.08, .5)]
        return t
    def wing(s, x, y, l, a0, a1, n, cs, line, w=.2):
        for q, (c, f) in enumerate(cs): [s.leaf(x, y, l * f * (.72 + .28 * math.sin(math.pi * (k + .6) / n)), l * w * f, a0 + (a1 - a0) * k / (n - 1), c, None, line) for k in range(n)]
    def finish(s, grain=.03, wob=2.2):
        A = np.asarray(s.im, np.float32); H, W = A.shape[:2]; g = s.g; n = lambda q: (lambda z: z / z.std())(nd.gaussian_filter(g.normal(0, 1, (H // 4, W // 4)), q)); up = lambda z: np.asarray(Image.fromarray(z.astype(np.float32)).resize((W, H), Image.BILINEAR)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = up(n(9)) * wob, up(n(9)) * wob
        A = np.stack([nd.map_coordinates(A[..., c], [yy + dy, xx + dx], order=1, mode='nearest') for c in range(3)], -1); A = A * (1 + grain * up(n((.8, 5)))[..., None] + .035 * up(n(22))[..., None]); return np.asarray(Image.fromarray(A.clip(0, 255).astype(np.uint8)).resize((MW, MH), Image.LANCZOS))
def bird(w, x, y, k, f, body, belly, wing, line, crest=None, beak=0xe8a030):
    """A round little bird looking to one side (f = 1 right)."""
    q = lambda p: np.array([(x + a * f * k, y + b * k) for a, b in p]); [w.leaf(x - 6 * f * k, y + 1.5 * k, 9 * k, 2.4 * k, math.pi * (0 if f < 0 else 1) + f * d, wing, None, line) for d in (-.35, -.15, .05)]
    w.poly(q(curve([(-8, 1), (-4, -4), (2, -6.5), (5.5, -8.5), (8.6, -5.6), (8, -1.6), (4, 4), (-2, 5), (-8, 1)])), body, line, .5 * k ** .5); w.poly(q(curve([(8, -3), (6, 1.5), (2, 4.2), (-2, 4.6), (1, 1.5), (5, -1.5), (8, -3)])), belly); w.poly(q([(8.2, -7), (12.2, -5.4), (8.3, -4.4)]), beak, line, .3); w.dot(x + 6.3 * f * k, y - 6 * k, .85 * k, 0xfaf6ea); w.dot(x + 6.5 * f * k, y - 6 * k, .5 * k, 0x181418)
    [w.leaf(x + (2.4 - d * 1.6) * f * k, y + (-2.6 + d * .8) * k, 8.5 * k, 3.2 * k, math.pi * (0 if f < 0 else 1) - f * (.28 - d * .16), wing if d % 2 == 0 else body, None, line) for d in range(3)]
    if crest: [w.leaf(x + 5 * f * k, y - 8 * k, 4.5 * k, 1.2 * k, -math.pi / 2 - f * (.2 + d * .3), crest, None, line) for d in range(3)]
def hummer(w, x, y, k, f, c, throat, c2, line):
    q = lambda p: np.array([(x + a * f * k, y + b * k) for a, b in p]); A = (lambda a: a if f > 0 else math.pi - a); [w.leaf(x - 5 * f * k, y + 6 * k, 9 * k, 1.9 * k, A(math.pi * .72 + d * .16), c2, None, line) for d in (-1, 0, 1)]
    w.wing(x + .5 * f * k, y - 1 * k, 15 * k, A(-math.pi * .52), A(-math.pi * .93), 7, [(c2, 1), (c, .62)], line, .2); w.poly(q(curve([(-6, 7), (-4, 0), (1, -5), (5, -8), (8.4, -7), (8, -3.6), (5, 1), (0, 6), (-6, 7)])), c, line, .5); w.poly(q(curve([(8, -4), (6.6, -.6), (3.5, 1), (4.4, -3), (8, -4)])), throat); w.line(q(curve([(8.3, -6), (13, -6.6), (18.5, -6)])), .6 * k ** .5, line); w.dot(x + 6.4 * f * k, y - 6 * k, .7 * k, 0xffffff); w.dot(x + 6.5 * f * k, y - 6 * k, .42 * k, 0x101014)
def waves(w, y, amp, n, cs, line, foam=0xf4f0e2, ph=0.):
    """A row of curling waves."""
    L = 200 / n
    for k in range(-1, n + 1):
        x = (k + ph) * L; p = curve([(x - L * .1, y + amp * 1.4), (x + L * .25, y + amp * .55), (x + L * .62, y - amp * .55), (x + L * .95, y - amp * .5), (x + L * 1.08, y + amp * .12), (x + L * 1.0, y + amp * .34), (x + L * 1.0, y + amp * .34), (x + L * .93, y - amp * .02), (x + L * .78, y + amp * .02), (x + L * .76, y + amp * .55), (x + L * 1.1, y + amp * 1.4)]); w.poly(np.vstack([p, [(x + L * 1.1, 110), (x - L * .1, 110)]]), cs[k % len(cs)]); w.line(p, .9, foam); 
        for q in range(1, 4): e = curve([(x + L * (.1 + q * .09), y + amp * 1.35), (x + L * (.34 + q * .07), y + amp * (.62 + q * .1)), (x + L * (.6 + q * .035), y + amp * (-.25 + q * .2))]); w.line(e, .5, line, .7)
        for q in range(5): a = 2.2 + q * .5; w.dot(x + L * .98 + math.cos(a) * -amp * .32, y - amp * .5 - math.sin(a) * amp * .3, amp * (.05 + .02 * (q % 3)), foam)
def m_birds(w):
    w.fade(0, 100, 0x123f52, 0x2f8f94); w.sun(150, 40, 17, 0xf2b63c, 0xe2632f); g = w.g
    for k in range(17): a = -math.pi / 2 + g.uniform(-.75, .75); w.leaf(k * 12.6 + 2, 106, g.uniform(38, 66), g.uniform(12, 18), a, (0x1f6b4e, 0x2f8a55, 0x155240)[k % 3], (0x2a7d5a, 0x47a35e, 0x1c6650)[k % 3], 0x0d2b2c, 7, g.uniform(-6, 6))
    for x, y, r, c in ((22, 62, 15, 0xe04a63), (62, 78, 13, 0xf08a3c), (188, 80, 14, 0xe04a63), (118, 86, 11, 0xf3c9b4)): w.flower(x, y, r, 7, c, 0xfbe3c6, 0xf6c445, 0x3a1424, x, 2)
    hummer(w, 82, 38, 1.75, -1, 0x2fae7c, 0xd42a55, 0x1d6f94, 0x0c2230); hummer(w, 114, 62, 1.2, 1, 0x49b7a4, 0xe8573a, 0x23577f, 0x0c2230)
def m_hills(w):
    w.fade(0, 60, 0xf7d9a0, 0xf09a6a); w.sun(100, 52, 21, 0xf6c23e, 0xe0512f, 36, None, 1.5)
    for k, (y, c, d) in enumerate(((52, 0x8a4a6d, 0xa35d78), (62, 0x4f5b8c, 0x6673a3), (72, 0x2f7f7a, 0x46988c), (83, 0x2f6a45, 0x47864f))):
        x = np.linspace(0, 200, 80); q = y + 6 * np.sin(x / 200 * math.pi * (2.2 + k * .5) + k * 1.9); w.poly(np.vstack([np.c_[x, q], [(200, 101), (0, 101)]]), c); [w.line(np.c_[x, q + 2.6 + j * 2.6], .7, d) for j in range(3)]
    for k in range(30): x = 3 + k * 6.7 + w.g.uniform(-2, 2); y = w.g.uniform(76, 95); w.line(curve([(x, 102), (x + 1, (y + 102) / 2), (x, y)]), .5, 0x163f2c); w.flower(x, y, w.g.uniform(4, 6.4), 4, 0xf0862a, 0xf7b545, 0x7a2a18, 0x7a2a18, w.g.uniform(0, 2), 1, .8)
    for x, y, q in ((38, 22, 1.4), (52, 15, 1), (148, 18, 1.2), (164, 27, .9)): w.line(curve([(x - 6 * q, y - 1), (x - 3 * q, y - 3 * q), (x, y), (x, y), (x + 3 * q, y - 3 * q), (x + 6 * q, y - 1)]), 1.1 * q, 0x4a2a4a, .7)
def m_hands(w):
    w.fade(0, 100, 0xd8543c, 0xf0a64a); [w.ring(100, 60, r, 1.6, (0xf6c96a, 0xc23f3a)[r // 9 % 2]) for r in range(18, 130, 9)]
    for s, c, d in ((1, 0x8a4a30, 0x4a2016), (-1, 0xc98a5c, 0x6a3420)): w.hand(100 - s * 24, 92, 62, s * .42, c, 0x2a1210, .25, -s, d)
    w.line(curve([(100, 78), (101, 60), (99, 40), (100, 26)]), 1.7, 0x1f5a3a); [w.leaf(100, 66 - k * 9, 17 - k, 7, (-.35 if k % 2 else math.pi + .35), 0x2f8a55, 0x4aa862, 0x123a28, 5) for k in range(5)]; w.flower(100, 22, 13, 8, 0xf7f0dc, 0xe8b04a, 0xd2452f, 0x5a1a1a, .2, 2)
    for x in (14, 186):
        for k in range(5): w.flower(x + (k % 2) * 7 * (1 if x < 100 else -1), 14 + k * 18, 7.5, 6, (0x2f8f94, 0xf7f0dc, 0x7a3a78)[k % 3], 0xf6c445, 0xf6c445, 0x2a1210, k)
def m_sea(w):
    w.fade(0, 60, 0x18305c, 0x6a86b8); w.dot(152, 24, 14, 0xf6ecd2); w.dot(147, 21, 2.4, 0xe2d6b6); w.dot(157, 28, 1.7, 0xe2d6b6); [w.dot(w.g.uniform(0, 200), w.g.uniform(0, 34), w.g.uniform(.25, .6), 0xf6ecd2) for _ in range(60)]
    waves(w, 52, 14, 6, (0x2f6fa0, 0x2a6494), 0x5fa3c4, ph=.3); waves(w, 68, 16, 5, (0x1f5488, 0x24609a), 0x4a90ba, ph=.7); waves(w, 86, 18, 4, (0x153f70, 0x1a4a80), 0x3a78aa, ph=.1)
    for x, y, k, f in ((50, 24, 1.15, 1), (80, 13, .8, 1), (100, 30, .65, 1)): w.line(curve([(x - 17 * k, y - 6 * k), (x - 8 * k, y - 8 * k), (x, y), (x, y), (x + 9 * k, y - 9 * k), (x + 18 * k, y - 5 * k)]), 3 * k, 0xf2efe4, .75); w.shape([(curve([(x - 5 * k, y + 1.4 * k), (x + 2 * k, y + .3 * k), (x + 7 * k, y - 1 * k)]), 3.4 * k)], 0xf2efe4); w.line([(x + 8 * k, y - .8 * k), (x + 14 * k, y + .8 * k)], 1 * k, 0xe89a3a)
def m_parrots(w):
    w.fade(0, 100, 0xf3cf5a, 0xf0a03c); g = w.g
    for k in range(13): x, y, a = [(0, 100, -.9), (200, 100, -2.2), (0, 0, .6), (200, 0, 2.5), (60, 106, -1.3), (140, 106, -1.8), (100, 108, -1.57), (30, -4, 1.2), (170, -4, 1.9), (0, 50, 0), (200, 52, math.pi), (100, -6, 1.4), (120, 108, -1.2)][k]; w.leaf(x, y, g.uniform(52, 74), g.uniform(16, 22), a, (0x1f7a58, 0x2f9a5a, 0x14604c)[k % 3], (0x2f9468, 0x52b466, 0x1f7a5c)[k % 3], 0x0c3a30, 9, g.uniform(-8, 8))
    w.line(curve([(20, 74), (70, 66), (130, 70), (184, 60)]), 2.6, 0x6a3f28)
    for x, y, f, k in ((66, 54, 1, 1.35), (98, 55, -1, 1.35), (142, 53, -1, 1.2)):
        u = lambda p: np.array([(x + a * f * k, y + b * k) for a, b in p]); w.leaf(x - 3 * f * k, y + 8 * k, 24 * k, 5 * k, math.pi / 2 + f * .2, 0x2f9a4a, 0x1f6fae, 0x0f3020); w.poly(u(curve([(-5, 10), (-6, 0), (-3, -9), (3, -13), (8, -9), (7, -3), (5, 6), (0, 12), (-5, 10)])), 0x4fbf4f, 0x0f3020, .6); w.poly(u(curve([(-2.4, -10.5), (3, -13), (8, -9), (7, -5), (2, -6), (-2.4, -10.5)])), 0xd8342c); w.poly(u(curve([(7.6, -9), (11, -7), (9, -3), (9, -3), (7, -5), (7.6, -9)])), 0xf3e6c4, 0x0f3020, .4); w.dot(x + 4.4 * f * k, y - 8.6 * k, 1.5 * k, 0xffffff); w.dot(x + 4.6 * f * k, y - 8.6 * k, .8 * k, 0x101010); [w.leaf(x - 1 * f * k, y + (-3 + q * 2.6) * k, 13 * k, 4.4 * k, math.pi / 2 + f * (.42 - q * .08), (0x2f9a4a, 0x3aa852, 0x1f7f9a)[q], None, 0x0f3020) for q in range(3)]
    for x, y in ((24, 40), (32, 48), (176, 34), (168, 42), (118, 88)): w.dot(x, y, 6, 0x9a3f14); w.dot(x, y, 5.4, 0xf08a28); w.dot(x - 1.8, y - 1.8, 1.2, 0xfbd08a)
def m_weave(w):
    C = (0xd8432f, 0x1f7f88, 0xf2b63c, 0x3a2a5c, 0xe87aa0, 0xf4e8d0); y = 0; r = 0
    while y < 100:
        h = (12, 5, 18, 5, 12, 7)[r % 6]; a, b, c = C[r % 6], C[(r + 2) % 6], C[(r + 5) % 6]; w.poly(np.array([(0, y), (200, y), (200, y + h), (0, y + h)]), a); m = y + h / 2
        if r % 6 == 0: [w.poly(np.array([(x, y + h), (x + 5, y), (x + 10, y + h)]), b) or w.poly(np.array([(x + 2.6, y + h), (x + 5, y + h * .5), (x + 7.4, y + h)]), c) for x in range(0, 200, 10)]
        elif r % 6 == 2:
            for x in range(0, 200, 20): [w.poly(np.array([(x + 10 - q, m), (x + 10, m - q * h / 20), (x + 10 + q, m), (x + 10, m + q * h / 20)]), z) for q, z in ((9.6, b), (7, c), (4.6, a), (2.2, b))]
        elif r % 6 == 4: [w.line([(x, y + h * .8), (x + 4, y + h * .2), (x + 8, y + h * .8)], 1.6, b) for x in range(-4, 200, 8)]; [w.dot(x, y + h * .8, .9, c) for x in range(0, 200, 8)]
        elif r % 6 == 5: [w.flower(x, m, 3.4, 6, c, b, b) for x in range(5, 200, 10)]
        else: [w.dot(x, m, 1.3, c) for x in range(3, 200, 6)]
        y += h; r += 1
    w.poly(np.array([(60, 50), (100, 8), (140, 50), (100, 92)]), 0x3a2a5c); w.poly(np.array([(64, 50), (100, 12), (136, 50), (100, 88)]), 0xf4e8d0); w.sun(100, 50, 12, 0xf2b63c, 0xd8432f, 32); w.dot(100, 50, 5, 0x1f7f88)
def m_moths(w):
    w.fade(0, 100, 0x201c40, 0x4a2a5e); [w.dot(w.g.uniform(0, 200), w.g.uniform(0, 100), w.g.uniform(.2, .6), 0xf4e2b8) for _ in range(110)]
    for k, x in enumerate((20, 56, 100, 144, 180)): r = (6, 7.5, 9.5, 7.5, 6)[k]; w.dot(x, 14, r, 0xf4e2b8); k != 2 and w.dot(x + (k - 2) * -2.6, 14, r * .92, 0x261f48)
    for x, y, k, c, d in ((100, 58, 2.3, 0xe8b86a, 0xb8503c), (36, 62, 1.35, 0x8fc4b4, 0x2f6f7a), (164, 62, 1.35, 0x8fc4b4, 0x2f6f7a)):
        for f in (1, -1): u = lambda p: np.array([(x + a * f * k, y + b * k) for a, b in p]); w.poly(u(curve([(1, 2), (9, 4), (13, 11), (8, 16), (3, 10), (1, 2)])), d, 0x14102a, .5); w.poly(u(curve([(1, -3), (9, -13), (21, -14), (20, -4), (12, 4), (1, 3), (1, -3)])), c, 0x14102a, .6); [w.line(u(curve([(4 + j * 1.6, -5 + j * .2), (13 + j * 1.7, -9.6 + j * 2.6)])), .4, d) for j in range(4)]; w.dot(x + 14 * f * k, y - 7 * k, 2.6 * k, d); w.dot(x + 14 * f * k, y - 7 * k, 1.6 * k, 0xf4e2b8); w.dot(x + 14 * f * k, y - 7 * k, .8 * k, 0x14102a); w.dot(x + 8 * f * k, y + 10 * k, 1.5 * k, 0xf4e2b8); w.line(u(curve([(.6, -7), (3, -12), (7, -14)])), .45, 0xf4e2b8)
        w.shape([(np.array([(x, y - 5 * k), (x, y + 9 * k)]), 3.2 * k)], 0xf0dcc0, 0x14102a); [w.line([(x - 1.3 * k, y + q * k), (x + 1.3 * k, y + q * k)], .5, d) for q in (0, 2.4, 4.8, 7)]
    for x in range(4, 200, 16): w.line(curve([(x, 102), (x + 2, 92), (x, 86)]), .8, 0x3f8a6a); w.leaf(x, 96, 8, 3, -.6, 0x3f8a6a); w.flower(x, 85, 5.6, 5, 0xf4efe2, 0xc8b8e8, 0xf0c860, None, x)
def m_desert(w):
    w.fade(0, 78, 0x3fa3a8, 0xf3dca6); w.dot(40, 34, 15, 0xf0673c); [w.ring(40, 34, r, 1.1, 0xf6b65c) for r in (18, 22, 26)]; x = np.linspace(0, 200, 60); w.poly(np.vstack([np.c_[x, 70 + 4 * np.sin(x / 26)], [(200, 101), (0, 101)]]), 0xd98a4e); w.poly(np.vstack([np.c_[x, 82 + 3 * np.sin(x / 19 + 2)], [(200, 101), (0, 101)]]), 0xb8583a)
    for X, h, k in ((92, 58, 1.), (150, 48, .85)): w.shape([(np.array([(X, 96), (X, 96 - h)]), 10 * k), (curve([(X, 74), (X - 13 * k, 72), (X - 15 * k, 66), (X - 15 * k, 52)]), 7 * k), (curve([(X, 66), (X + 13 * k, 64), (X + 15 * k, 58), (X + 15 * k, 42)]), 7 * k)], 0x2f8a5a, 0x103c30); [w.line([(X + q * k, 94), (X + q * k, 97 - h)], .5, 0x7cc48a) for q in (-2.6, 0, 2.6)]; [w.flower(a, b, 5 * k, 7, 0xe8447a, 0xfbd3c0, 0xf6c445, 0x5a1030, .3) for a, b in ((X, 94 - h), (X - 15 * k, 50), (X + 15 * k, 40))]
    for X, q in ((22, 1.1), (122, 1.), (184, 1.15)): [w.leaf(X, 100, (30 - abs(d) * 2.6) * q, 5.4 * q, -math.pi / 2 + d * .27, (0x5fae9a, 0x3f8f88)[d % 2], 0x7cc4ae, 0x123f40, 0) for d in (-5, 5, -4, 4, -3, 3, -2, 2, -1, 1, 0)]
    for X, Y in ((8, 92), (48, 90), (66, 95), (108, 94), (138, 92), (168, 95), (198, 92)): w.flower(X, Y, 7, 11, 0xf2a02c, 0xf7c94f, 0xb8401f, 0x7a2410, X, 3)
def m_heron(w):
    w.fade(0, 100, 0xe8dcc0, 0x9ec4bc); [w.line([(0, y), (200, y + w.g.uniform(-1, 1))], .55, 0x5f9a9a, .3) for y in np.linspace(70, 99, 9)]; w.dot(134, 32, 18, 0xe0684a)
    for x in np.r_[np.linspace(2, 64, 17), np.linspace(140, 198, 17)]: h = w.g.uniform(40, 84); b = w.g.uniform(-9, 9); p = curve([(x, 102), (x + b * .3, 102 - h * .5), (x + b, 102 - h)]); w.line(p, .9, (0x4a7a4a, 0x6a9a50, 0x2f5f48)[int(x) % 3]); int(x) % 2 == 0 and w.shape([(p[-6:], 2.6)], 0x7a4a2a); w.leaf(x, 100, h * .8, 2.6, -math.pi / 2 + w.g.uniform(-.3, .3), (0x4a7a4a, 0x6a9a50)[int(x) % 2])
    for X, k, f in ((86, 1., 1), (120, .72, -1)): u = lambda p: np.array([(X + a * f * k, 100 + b * k) for a, b in p]); w.line(u([(-1, -34), (0, -18), (-1, 2)]), 1.1 * k, 0x2a2a30); w.line(u([(4, -34), (7, -18), (4, -4)]), 1.1 * k, 0x2a2a30); w.poly(u(curve([(-18, -30), (-10, -44), (4, -47), (10, -40), (6, -33), (-4, -30), (-18, -30)])), 0x5f7f9c, 0x20303f, .7); w.shape([(u(curve([(6, -42), (13, -50), (8, -62), (10, -74), (16, -80)])), 4 * k)], 0xeef0ea, 0x20303f, .6); w.dot(X + 17 * f * k, 100 - 81 * k, 3.1 * k, 0xeef0ea); w.poly(u([(18, -83.4), (35, -80), (18, -78.6)]), 0xe8a030, 0x20303f, .4); w.line(u(curve([(17, -83.6), (10, -86), (3, -84)])), 1.2 * k, 0x20303f, .5); w.dot(X + 18 * f * k, 100 - 81.6 * k, .6 * k, 0x101010); [w.leaf(X + (2 - q * 3) * f * k, 100 + (-42 + q * 2.4) * k, 19 * k, 5 * k, (math.pi - .3 if f > 0 else .3), (0x7f9fb8, 0x4a6a88, 0x34506c)[q], None, 0x20303f) for q in range(3)]
def m_ribbons(w):
    """Kelp in a current: loose bands and big leaves."""
    C = (0xf06a4a, 0xf4b83c, 0x2f9a94, 0x24406f, 0xe88fb0, 0x7a4a9a); w.fade(0, 100, 0xf4ead4, 0xe8c9a8); g = w.g
    for k in range(8): y = -4 + k * 15; p = curve([(-8, y + g.uniform(-9, 9)), (30, y + g.uniform(-20, 20)), (70, y + g.uniform(-24, 24)), (110, y + g.uniform(-24, 24)), (150, y + g.uniform(-20, 20)), (208, y + g.uniform(-9, 9))]); q = g.uniform(9, 16); w.line(p, q, C[k % 6]); [w.line(p + (0, d), .7, C[(k + 1) % 6]) for d in np.linspace(-q * .3, q * .3, 2 + k % 3)]
    for k in range(15): x, y = g.uniform(6, 190), g.uniform(12, 90); a = g.uniform(-2.6, -.5); w.leaf(x, y, g.uniform(16, 32), g.uniform(8, 13), a, C[(k * 5 + 2) % 6], (0xf4ead4, 0x1c1a2a)[k % 2], 0x1c1a2a, 5, g.uniform(-5, 5))
def m_garden(w):
    w.fade(0, 100, 0x24365c, 0x3d6a8a); g = w.g; H = ((14, 40, 14, 9), (46, 26, 17, 12), (82, 46, 14, 8), (112, 24, 18, 13), (148, 42, 15, 10), (182, 26, 16, 9)); P = ((0xf0653c, 0xf6b84a), (0xf6c93e, 0xe8862a), (0xe85a8a, 0xf8c8d4), (0xf4efe0, 0xe8b04a), (0x9a6ac8, 0xd8c0f0), (0xe8432f, 0xf8a070))
    for k, (x, y, r, n) in enumerate(H): w.line(curve([(x + 3, 102), (x - 3, 75), (x, y)]), 1.9, 0x2f7f50); [w.leaf(x - 1, 92 - q * 12, 15, 6.5, (-.5 if q % 2 else math.pi + .5), 0x3a9a5a, 0x57b56a, 0x103a34, 4) for q in range(4 if y < 35 else 3)]
    for k, (x, y, r, n) in enumerate(H): w.flower(x, y, r, n, *P[k], (0x5a2a18, 0x5a2a18, 0xf6c445, 0xe8a030, 0xf6c445, 0x2a1a1a)[k], 0x1a1830, k, 2 + (r > 16))
    bird(w, 66, 72, 1.25, 1, 0x3f8fd0, 0xf0a060, 0x2a5f9f, 0x141c34); bird(w, 132, 74, 1.15, -1, 0xe8b83a, 0xf8ecc8, 0x3a3a3a, 0x141c34, 0xe8b83a); bird(w, 97, 86, .8, -1, 0xd85a4a, 0xf4dcc4, 0x7a2a3a, 0x141c34, 0xd85a4a)
def m_palms(w):
    C = (0x7a3f2a, 0xc98a5c, 0x4a2a20, 0xe2b48c, 0x9a5a3a); w.fade(0, 100, 0x1f6f78, 0x4ab0a0); w.sun(100, 6, 20, 0xf6c23e, 0xf08a3a, 40, None, 1.9)
    for k, x in enumerate((20, 60, 100, 140, 180)): w.hand(x, 100, 58 + (k % 2) * 9, (k - 2) * .07, C[k], 0x1a1216, .3, (1, -1)[k % 2], 0x2a1410); y = 100 - (58 + (k % 2) * 9) * .26; w.flower(x, y, 7, (5, 7, 8, 6, 9)[k], (0xf6c23e, 0xe85a6a, 0xf4efe0, 0x2f8f94, 0xf08a3a)[k], 0xf4efe0, 0xb83a2a, 0x1a1216, k)
    for x in (40, 80, 120, 160): w.leaf(x, 102, 40, 11, -math.pi / 2, 0x174f4a, 0x1f6a5a, 0x0c2a2c, 6)
MURALS = [m_birds, m_hills, m_hands, m_sea, m_parrots, m_weave, m_moths, m_desert, m_heron, m_ribbons, m_garden, m_palms]
def mural(i): w = Wall(0xd8cfc0, 600 + i); MURALS[i](w); return w.finish()
