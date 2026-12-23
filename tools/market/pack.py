"""Paints the sheet of pictures and writes the game's files:  .venv/bin/python tools/market/pack.py <work folder> <folder with the fonts>
public/market/sheet.webp (skins, heaps, cloth, signs, price cards) and public/market/kit.bin (all models, heaps of fruit). Everything but the fruit's skins is painted here."""
import os, sys, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(ROOT, 'pipeline')); from common import pack
W, FONTS = sys.argv[1:3]; OUT = os.path.join(ROOT, 'public', 'market'); WIDE = 1536; PAD = 3
F, FI, G, GI = np.load(f'{W}/fruit.npz'), json.load(open(f'{W}/fruit.json')), np.load(f'{W}/gear.npz'), json.load(open(f'{W}/gear.json')); KINDS = list(FI)
rgb = lambda h: np.array([h >> 16, h >> 8 & 255, h & 255]) / 255; hx = lambda h: (h >> 16, h >> 8 & 255, h & 255)
def noise(w, h, cx, cy, seed, oct_=4):
    out = np.zeros((h, w)); tot = 0
    for i in range(oct_):
        a, b = cx * 2 ** i, cy * 2 ** i; r = np.random.default_rng(seed * 77 + i).random((b, a)); u, v = np.arange(w) / w * a, np.arange(h) / h * b; x, y = u.astype(int), v.astype(int); f, g = u - x, v - y; f, g = f * f * (3 - 2 * f), (g * g * (3 - 2 * g))[:, None]; out += ((r[np.ix_(y, x)] * (1 - f) + r[np.ix_(y, (x + 1) % a)] * f) * (1 - g) + (r[np.ix_((y + 1) % b, x)] * (1 - f) + r[np.ix_((y + 1) % b, (x + 1) % a)] * f) * g) * .5 ** i; tot += .5 ** i
    return out / tot
grey = lambda a: np.repeat(np.clip(a, 0, 1)[..., None], 3, 2); mixc = lambda a, b, t: rgb(a) + (rgb(b) - rgb(a)) * np.clip(t, 0, 1)[..., None]
class Pen:
    """Draws four times too large, shrinks at the end."""
    def __init__(s, w, h, bg=None, S=4): s.S, s.w, s.h = S, w, h; s.im = Image.new('RGBA', (w * S, h * S), (*hx(bg), 255) if bg is not None else (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def poly(s, pts, c): s.d.polygon([(x * s.S, y * s.S) for x, y in pts], fill=(*hx(c), 255))
    def disc(s, x, y, r, c, ry=None): ry = ry or r; s.d.ellipse([(x - r) * s.S, (y - ry) * s.S, (x + r) * s.S, (y + ry) * s.S], fill=(*hx(c), 255))
    def line(s, pts, c, w): s.d.line([(x * s.S, y * s.S) for x, y in pts], fill=(*hx(c), 255), width=max(1, round(w * s.S)), joint='curve')
    def rect(s, x, y, w, h, c, r=0): s.d.rounded_rectangle([x * s.S, y * s.S, (x + w) * s.S - 1, (y + h) * s.S - 1], r * s.S, fill=(*hx(c), 255))
    def leaf(s, x, y, a, l, w, c, vein=None):
        ca, sa = math.cos(a), math.sin(a); n = 10; p = [(t, math.sin(math.pi * t ** .8) * w / 2) for t in np.linspace(0, 1, n)]; f = lambda t, q: (x + ca * t * l - sa * q, y + sa * t * l + ca * q); s.poly([f(t, q) for t, q in p] + [f(t, -q) for t, q in p[::-1]], c)
        if vein is not None: s.line([f(.05, 0), f(.92, 0)], vein, .9)
    def text(s, t, x, y, font, size, c, fit=None, spin=0, edge=None):
        f = ImageFont.truetype(os.path.join(FONTS, font), int(size * s.S)); b = f.getbbox(t); w = b[2] - b[0]
        if fit and w > fit * s.S: f = ImageFont.truetype(os.path.join(FONTS, font), int(size * s.S * fit * s.S / w)); b = f.getbbox(t)
        l = Image.new('RGBA', s.im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((x * s.S - (b[0] + b[2]) / 2, y * s.S - (b[1] + b[3]) / 2), t, font=f, fill=(*hx(c), 255), stroke_width=int(edge[1] * s.S) if edge else 0, stroke_fill=(*hx(edge[0]), 255) if edge else None); s.im.alpha_composite(l.rotate(spin, center=(x * s.S, y * s.S), resample=Image.BICUBIC) if spin else l)
    def done(s, under=None):
        a = np.asarray(s.im, float) / 255; rgb_, al = a[..., :3] * a[..., 3:], a[..., 3:]; sh = lambda q: q.reshape(s.h, s.S, s.w, s.S, -1).mean((1, 3)); c, al = sh(rgb_), sh(al); out = np.concatenate([np.where(al > .01, c / np.maximum(al, .01), rgb(under) if under is not None else 0), al], 2); return out
rnd = np.random.default_rng(11); P = {}
def cell(f): P[f.__name__] = f(); return f
opaque = lambda c: np.concatenate([np.clip(c, 0, 1), np.ones(c.shape[:2] + (1,))], 2)
@cell
def plain(): return opaque(grey(.94 + .06 * noise(64, 64, 4, 4, 1)))
@cell
def wood():
    S = 256; n = noise(S, S, 2, 40, 2); g = noise(S, S, 3, 90, 3); board = (np.arange(S) // 43)[:, None]; tone = np.random.default_rng(3).uniform(.86, 1.08, 7)[board]; c = mixc(0xb98f5e, 0xe6c796, n * .8 + g * .45 - .1) * tone[..., None]; c *= (1 - .45 * np.exp(-((np.arange(S) % 43 - 0) / 1.3) ** 2))[:, None, None]
    for k in range(6): x, y = rnd.integers(20, S - 20, 2); yy, xx = np.mgrid[:S, :S]; d = np.hypot((xx - x) / 2.2, yy - y); c *= (1 - .5 * np.exp(-(d / 3.2) ** 2) - .12 * np.exp(-((d - 6) / 2.) ** 2))[..., None]
    return opaque(c)
@cell
def card(): n = noise(128, 128, 5, 5, 4); f = noise(128, 128, 60, 6, 5, 2); return opaque(mixc(0xa87e52, 0xcfa878, n * .6 + f * .5 - .05))
@cell
def steel(): return opaque(grey(.86 + .12 * noise(128, 128, 2, 60, 6, 2) + .04 * noise(128, 128, 3, 3, 7)))
@cell
def turf():
    p = Pen(128, 128, 0x2c5a22)
    for i in range(2600): x, y = rnd.uniform(-3, 131, 2); a = rnd.uniform(-2.2, -.9); l = rnd.uniform(3, 7); p.line([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l)], [0x3c7a2c, 0x4a8c36, 0x2f6626, 0x5a9a40][i % 4], .8)
    return p.done()
@cell
def weave(): S = 128; x, y = np.meshgrid(np.arange(S), np.arange(S)); return opaque(grey(.90 + .07 * noise(S, S, 4, 4, 8) + .03 * (((x // 2 + y // 2) % 2) - .5)))
@cell
def stripe(): x = np.arange(128) // 16 % 2; return opaque(grey(np.repeat(np.where(x, .97, .25)[None], 128, 0)))
@cell
def picado():
    """Paper with holes cut in it: a flower between leaves, a row of diamonds, a wavy hem."""
    p = Pen(128, 104, 0xffffff); E = lambda pts: p.d.polygon([(x * p.S, y * p.S) for x, y in pts], fill=(0, 0, 0, 0)); H = lambda x, y, r: p.d.ellipse([(x - r) * p.S, (y - r) * p.S, (x + r) * p.S, (y + r) * p.S], fill=(0, 0, 0, 0))
    for k in range(8): a = k * math.pi / 4; cx, cy = 64 + 19 * math.cos(a), 42 + 19 * math.sin(a); c, s = math.cos(a), math.sin(a); E([(cx - c * 8, cy - s * 8), (cx - s * 5, cy + c * 5), (cx + c * 9, cy + s * 9), (cx + s * 5, cy - c * 5)])
    H(64, 42, 4.5)
    for s in (-1, 1):
        for k in range(3): x, y = 64 + s * (36 + k * 9), 26 + k * 15; E([(x - 6, y + 6), (x - 1, y - 6), (x + 6, y - 7), (x + 1, y + 5)])
        H(64 + s * 52, 22, 4)
    for k in range(11): x = 9 + k * 11; E([(x, 76), (x + 4, 81), (x, 86), (x - 4, 81)]); H(x + 5.5, 12, 2)
    for k in range(8): x = k * 16; E([(x - 8, 106), (x - 5, 96), (x, 91), (x + 5, 96), (x + 8, 106)])
    return p.done(under=0xffffff)
@cell
def leaf():
    p = Pen(128, 128)
    for i in range(46): x = rnd.uniform(14, 114); t = rnd.uniform(0, 1); a = -math.pi / 2 + (x - 64) / 64 * .7 + rnd.uniform(-.7, .7); c = [0xd8e0c8, 0xb4c498, 0xf0f4e0, 0x94a878][i % 4]; p.leaf(x, 128 - t * 74, a, rnd.uniform(26, 44), rnd.uniform(7, 13), c, 0xffffff if i % 4 < 2 else None)
    for i in range(16): x = 10 + i * 7.2; p.line([(x, 128), (x + (x - 64) * .12, 60)], 0xa8b890, 2)
    return p.done(under=0xb4c498)
def head(n, rings, dark, S=96):
    p = Pen(S, S, int(dark * 255) * 0x10101)
    for r in range(rings, -1, -1):
        q = (r + .6) / (rings + .6); m = max(5, int(n * q))
        for i in range(m): a = i / m * 2 * math.pi + r * .7 + rnd.uniform(-.12, .12); d = q * S * .47; w = S * .16; t = int(255 * (.72 + .28 * (1 - q) + rnd.uniform(-.09, .05))); t = min(255, t); x, y = S / 2 + math.cos(a) * d * .72, S / 2 + math.sin(a) * d * .72; e = int(t * .74); p.disc(x + math.cos(a) * 1.2, y + math.sin(a) * 1.2, w * .62, e * 0x10101); p.disc(x - math.cos(a) * .8, y - math.sin(a) * .8, w * .56, t * 0x10101)
    return p.done()
@cell
def marigold(): return head(22, 6, .62)
@cell
def rose():
    p = Pen(96, 96, 0x909090)
    for r in range(9, 0, -1):
        for i in range(3): a = i / 3 * 6.283 + r * 1.1; d = r * 2.7; t = int(150 + (r % 3) * 26 + rnd.uniform(0, 24)); p.disc(48 + math.cos(a) * d, 48 + math.sin(a) * d, r * 3.9 + 4, int(t * .72) * 0x10101); p.disc(48 + math.cos(a) * d * .92, 48 + math.sin(a) * d * .92, r * 3.7 + 3, min(255, t + 30) * 0x10101)
    p.disc(48, 48, 6, 0x787878); p.disc(47, 47, 4, 0xc0c0c0); return p.done()
@cell
def sunflower():
    p = Pen(128, 128)
    for k, (m, l, c) in enumerate(((22, 62, 0xe89a10), (20, 58, 0xfabc1c))):
        for i in range(m): p.leaf(64, 64, i / m * 6.283 + k * .15, l, 15, c, 0xd88a08)
    p.disc(64, 64, 27, 0x4a2a10); p.disc(64, 64, 19, 0x2c1a0a)
    for i in range(260): a = i * 2.39996; r = 26 * math.sqrt(i / 260); p.disc(64 + r * math.cos(a), 64 + r * math.sin(a), .9, 0x8a5a24 if r > 13 else 0x5a4a20)
    return p.done(under=0xfabc1c)
@cell
def daisy():
    p = Pen(96, 96)
    for i in range(17): p.leaf(48, 48, i / 17 * 6.283, 46, 14, 0xffffff if i % 2 else 0xe8e8e8, 0xd4d4d4)
    p.disc(48, 48, 12, 0xe8a818); p.disc(47, 46, 8, 0xf8cc40); return p.done(under=0xffffff)
@cell
def plant():
    p = Pen(128, 128)
    for i in range(20): a = -math.pi / 2 + (i % 10 - 4.5) * .27 + rnd.uniform(-.1, .1); p.leaf(64, 124, a, rnd.uniform(70, 116), rnd.uniform(16, 24), [0xc8d8b0, 0xf0f8e0, 0x9cb488][i % 3], 0xffffff)
    return p.done(under=0xc8d8b0)
@cell
def onions():
    p = Pen(256, 128, 0x8a5a24)
    for i in range(900):
        x, y = rnd.uniform(0, 256), rnd.uniform(0, 128); a, l, q = rnd.uniform(0, 6.3), rnd.uniform(7, 17), rnd.uniform(-.9, .9); pts = [(x + math.cos(a + q * t) * l * t, y + math.sin(a + q * t) * l * t) for t in np.linspace(0, 1, 6)]; pep = x > 128 and i % 3 == 0; c = ([0x4a8a2a, 0xc83a20, 0x5a9a34][i // 3 % 3]) if pep else [0xe8c27a, 0xf4dca0, 0xd09a4a, 0xf8e8c0, 0xb87a30][i % 5]
        if x < 128 and max(q_[0] for q_ in pts) > 126: continue
        p.line([(u + .8, v + 1) for u, v in pts], 0x6a4018, 3.4); p.line(pts, c, 2.6)
    return p.done()
@cell
def bacon():
    p = Pen(64, 128, 0xa84a2c)
    for k in range(-2, 9): y = k * 17; p.poly([(0, y), (64, y + 22), (64, y + 35), (0, y + 13)], 0x9a2f1c if k % 2 else 0xb8452a); p.line([(0, y + 4), (64, y + 26)], 0xe8b088, 2.6); p.line([(0, y + 9), (64, y + 31)], 0xd08a60, 1.6); p.line([(0, y + 13.5), (64, y + 35.5)], 0x5a1c10, 1.6)
    im = p.done(); im[..., :3] *= (.8 + .4 * noise(64, 128, 6, 12, 21))[..., None]; return np.clip(im, 0, 1)
@cell
def cup():
    p = Pen(256, 64, 0xf8d890); pal = [(0xf5a51c, 0xf8bc3a, 0xf2c860), (0xe5383a, 0xf0605a, 0xf6b0a0), (0xf2dd72, 0xf6e898, 0xe8c840), (0xbfe08a, 0xe8f0c0, 0x8fc65a)]
    for i in range(420): k = i % 4; x, y, s = k * 64 + rnd.uniform(5, 59), rnd.uniform(0, 64), rnd.uniform(5, 9); a = rnd.uniform(0, 1.6); q = pal[k][rnd.integers(3)] if rnd.random() < .8 else pal[(k + 1) % 4][0]; pts = [(min(k * 64 + 63.5, max(k * 64 + .5, x + s * math.cos(a + j * math.pi / 2))), y + s * math.sin(a + j * math.pi / 2)) for j in range(4)]; p.poly([(u + .8, v + 1.2) for u, v in pts], 0xb06a20); p.poly(pts, q)
    im = p.done(); u = np.arange(256) % 64 / 64; im[..., :3] = im[..., :3] * .86 + .14 * np.exp(-((u - .28) / .07) ** 2)[None, :, None] + .06; return np.clip(im, 0, 1)
@cell
def cases():
    p = Pen(256, 128); D = [0x1c1e24, 0xf4b8c8, 0x2f6ab8, 0xf6f2e8, 0x8a48b0, 0x38a890, 0xf0b428, 0xe04840]
    for i, c in enumerate(D):
        x, y = i % 4 * 64, i // 4 * 64; p.rect(x, y, 64, 64, c)
        if i == 1: [p.disc(x + 10 + a * 15 + (b % 2) * 7, y + 8 + b * 13, 3.4, 0xffffff) for a in range(4) for b in range(5)]
        if i == 2: [p.line([(x, y + 14 + k * 9), (x + 63, y + 6 + k * 9)], [0xffffff, 0x9ad0f0][k % 2], 2.4) for k in range(5)]
        if i == 3: [(p.disc(x + a, y + b, 6, 0xe86a8a), p.disc(x + a, y + b, 2.2, 0xf6d050), p.leaf(x + a, y + b + 6, .8, 10, 5, 0x5a9a50)) for a, b in ((16, 14), (44, 24), (20, 40), (48, 52))]
        if i == 4: [p.disc(x + rnd.uniform(4, 60), y + rnd.uniform(4, 60), rnd.uniform(.6, 1.5), 0xffffff) for _ in range(40)]
        if i == 5: [p.rect(x + a * 16, y + b * 16, 8, 8, 0xf4f0e0) for a in range(4) for b in range(4)]
        if i == 6: [p.disc(x + 32, y + 64, 34 - k * 7, [0xe86a28, 0xf09a30, 0xf8d060, 0xfff0b0][k]) for k in range(4)]
        if i == 7: p.disc(x + 32, y + 34, 13, 0xffffff); p.disc(x + 32, y + 34, 9, 0xe04840); p.disc(x + 32, y + 34, 5, 0xffffff)
        p.rect(x + 34, y + 4, 24, 11, 0x26282c, 3); [p.disc(x + 40 + k * 10, y + 9.5, 3, 0x0a0a0c) for k in range(2)]
    return p.done()
@cell
def sock():
    p = Pen(128, 128); C = [(0xf6f6f4, 0x2a62b0), (0x2a2c32, 0xd83a30), (0xc8ccd2, 0x2c8a50), (0xf0b8cc, 0xffffff)]
    for i, (c, s) in enumerate(C):
        x = i * 32; p.rect(x, 0, 32, 128, c); [p.rect(x, y, 32, 5, s) for y in (14, 24)]; [p.line([(x + k * 2.7, 0), (x + k * 2.7, 128)], sum(int(v * .9) << b for v, b in zip(hx(c), (16, 8, 0))), .7) for k in range(12)]; p.rect(x, 56, 32, 24, 0xf2e8c8 if i % 2 else 0xe04a3a); p.rect(x + 5, 62, 22, 12, 0xffffff); p.line([(x, 100), (x + 32, 100)], 0x606060, 1.2)
    return p.done()
@cell
def print1():
    p = Pen(96, 96, 0xffffff)
    for i in range(18): x, y = (i % 4) * 24 + (i // 4 % 2) * 12, i // 4 * 21 + 8; c = [0xe04a70, 0xf0a030, 0x4a80d0][i % 3]; [p.disc(x + 5 * math.cos(a), y + 5 * math.sin(a), 3.6, c) for a in np.arange(5) * 1.2566]; p.disc(x, y, 2.4, 0xf8e080); p.leaf(x + 6, y + 6, .8, 9, 4, 0x4a9a58)
    return p.done()
@cell
def print2(): p = Pen(96, 96, 0xffffff); [p.rect(0, y, 96, 6, [0x2a4a88, 0xffffff, 0xd84040][y // 12 % 3]) for y in range(0, 96, 12)]; return p.done()
@cell
def print3(): p = Pen(96, 96, 0xe8e8e8); [p.disc(x + (y // 12 % 2) * 6, y, 2.6, 0x505050) for x in range(6, 100, 12) for y in range(6, 100, 12)]; return p.done()
@cell
def print4():
    a = np.arange(96); s = lambda k, w: ((a % k) < w).astype(float); x, y = s(24, 10), s(24, 10); g = .95 - .28 * (x[None] + y[:, None]) - .2 * (s(24, 2)[None] + s(24, 2)[:, None]) * .5; return opaque(np.stack([g + .1 * x[None], g, g + .05 * y[:, None]], 2))
@cell
def jean(): n = noise(96, 96, 40, 6, 31, 2); m = noise(96, 96, 3, 3, 32); return opaque(mixc(0x2c4470, 0x7c9cc8, n * .55 + m * .5 - .05))
@cell
def pops():
    p = Pen(256, 128, 0xfdf6e4); p.rect(0, 0, 256, 9, 0xe0457a); p.rect(0, 119, 256, 9, 0x38a8d0)
    for i, (a, b) in enumerate(((0xe8344a, 0xf46a78), (0xf5a51c, 0xfcd25a), (0x6fbf4a, 0xb0e080), (0x8a4ac0, 0xc08ae8), (0x5a3420, 0x8a5a3c), (0xf48ab0, 0xfcd0e0))):
        x = 24 + i * 42; y = 22 + (i % 2) * 7; p.rect(x - 3, y + 50, 6, 28, 0xd8b078, 2); p.rect(x - 14, y, 28, 56, a, 12); p.rect(x - 9, y + 6, 5, 42, b, 2); p.rect(x + 3, y + 6, 5, 42, b, 2); [p.disc(x + rnd.uniform(-10, 10), y + rnd.uniform(10, 48), 1.6, 0xffffff) for _ in range(5)] if i % 2 == 0 else None
    return p.done()
@cell
def gum(): p = Pen(64, 64, 0x503030); [(p.disc(x, y, 5.6, c), p.disc(x - 1.6, y - 1.8, 1.4, 0xffffff)) for x, y, c in ((rnd.uniform(0, 64), rnd.uniform(0, 64), [0xe03a30, 0xf5c020, 0x2f8fd8, 0x38b058, 0xf07a20, 0xf4f4f0, 0xe860a0][i % 7]) for i in range(170))]; return p.done()
@cell
def shades(): p = Pen(64, 64, 0xf6f6f2); [p.line([(0, y), (64, y)], 0xd4d4d0, 1) for y in range(5, 64, 10)]; return p.done()
@cell
def husk(): return opaque(mixc(0xc8b078, 0xf2e6bc, noise(64, 64, 26, 3, 41, 2) * 1.2 - .1))
@cell
def straw(): a = np.arange(64); w = .5 + .5 * np.sin(a[None] * .8 + (a[:, None] // 4 % 2) * 3.14); return opaque(mixc(0xb08a48, 0xf0dca0, w * .7 + noise(64, 64, 8, 8, 42) * .4))
@cell
def ribs(): a = np.arange(64) / 64; return opaque(grey(np.repeat((.80 + .2 * np.abs(np.sin(a * math.pi * 8)) ** .5)[None], 64, 0)))
@cell
def plaid():
    """Oilcloth: red squares, white between them, a daisy here and there."""
    p = Pen(128, 128, 0xffffff); [p.rect(x, 0, 16, 128, 0xf09a90) for x in range(0, 128, 32)]; im = p.done()[..., :3]; q = np.arange(128) // 16 % 2 == 0; c = np.ones((128, 128, 3)); r = rgb(0xd8342c); t = (q[None].astype(float) + q[:, None]) / 2; return opaque(1 + (r - 1) * t[..., None])
@cell
def crate(): p = Pen(64, 64, 0xf2f2f2); [p.rect(x + 1.5, y + 2, 5, 10, 0x565656, 1.5) for x in range(0, 64, 8) for y in (18, 34)]; p.rect(0, 0, 64, 3, 0xffffff); p.rect(0, 52, 64, 2, 0xc8c8c8); return p.done()
def sign(t, bg, ink, edge, font='Lobster-Regular.ttf', extra=None):
    p = Pen(256, 80, bg); p.rect(4, 4, 248, 72, edge, 8); p.rect(8, 8, 240, 64, bg, 6); p.text(t, 128, 40, font, 58, ink, fit=214, edge=(0xffffff if sum(hx(bg)) < 380 else 0x5a1a10, .9)); im = p.done(); im[..., :3] *= (.9 + .12 * noise(256, 80, 8, 3, len(t)))[..., None]; return np.clip(im, 0, 1)
P |= dict(sElotes=sign('Elotes', 0xf8d040, 0x1f7a3a, 0xd8342c), sTamales=sign('Tamales', 0xc8281e, 0xfde9a8, 0xf8d040), sFruta=sign('Fruta', 0x1f8a4c, 0xffe25a, 0xffffff), sDogs=sign('Hot Dogs', 0xf6c02c, 0xb81f18, 0xb81f18), sHelados=sign('Helados', 0xfdf6e4, 0xd8306a, 0x38a8d0), sFlores=sign('Flores', 0xf4b8cc, 0x9a1c4a, 0xffffff))
# --- price cards: neon card and marker pen
MARK, GOCHI, KAI = 'PermanentMarker-Regular.ttf', 'GochiHand-Regular.ttf', 'LXGWWenKaiTC-Bold.ttf'; NEON = [0xf8ee4a, 0xfaf8f0, 0xf8a0c0, 0xb8f07a, 0xfaf8f0, 0xf9b84a]; INK = [0x18181c, 0xc01c18, 0x1c3f9a]
CARDS, TEXT = {}, [('', p) for p in ('3 x $1', '2 x $3', '4 x $5', '$1.49 lb', '99¢ lb', '$2.99', '$1.99 lb', '5 x $2', '$3.99', '79¢ lb', '2 x $5', '6 x $1', '$29', '$35', '$10', '3 x $10', '$5', '$15')]
ES = dict(mango=('MANGOS', '3 x $5'), manila=('MANGOS', '4 x $5'), lime=('LIMONES', '8 x $1'), avocado=('AGUACATE', '2 x $3'), orange=('NARANJAS', '99¢ lb'), banana=('PLÁTANOS', '69¢ lb'), tomato=('TOMATE', '$1.29 lb'), nopal=('NOPALES', '$1.99'), papaya=('PAPAYA', '99¢ lb'), pineapple=('PIÑA', '2 x $5'), onion=('CEBOLLA', '3 lb $2'), corn=('ELOTE', '5 x $2'), watermelon=('SANDÍA', '49¢ lb'), jalapeno=('JALAPEÑO', '$1.49 lb'), tomatillo=('TOMATILLO', '$1.79 lb'), pumpkin=('CALABAZA', '$4.99'))
ZH = dict(mango=('芒果', '2 x $3'), orange=('橙', '4 x $2'), mandarin=('柑', '$1.29 lb'), dragon=('火龍果', '$3.99 lb'), bokchoy=('白菜', '89¢ lb'), lychee=('荔枝', '$4.99 lb'), ginger=('薑', '$1.99 lb'), garlic=('蒜', '3 x $1'), gala=('蘋果', '99¢ lb'), jujube=('紅棗', '$5.99 lb'), shiitake=('冬菇', '$9.99 lb'), carrot=('紅蘿蔔', '69¢ lb'), broccoli=('西蘭花', '$1.29 lb'), pear=('梨', '$1.39 lb'))
def price(i, name, num, zh):
    bg = [0xf8ee4a, 0xfaf8f0, 0xf8a0c0][i % 3] if zh else NEON[i % 6]; c = INK[1] if zh else INK[i % 3]; p = Pen(96, 64, bg); f = [MARK, GOCHI][i % 2]; sp = [-2.5, 1.5, 0, 3][i % 4]
    if name: p.text(name, 48, 21 if zh else 18, KAI if zh else f, 32 if zh else 24, c, fit=84, spin=sp); p.text(num, 48, 48 if zh else 44, MARK if zh else f, 22 if zh else 30, INK[0] if c != INK[0] else INK[1], fit=84, spin=sp)
    else: p.text(num, 48, 32, f, 44, c, fit=82, spin=sp)
    im = p.done(); im[..., :3] *= .94 + .06 * noise(96, 64, 3, 2, i)[..., None]; return im
cards = [(f'n{i}', price(i, '', t[1], False)) for i, t in enumerate(TEXT)] + [(f'es_{k}', price(i, *v, False)) for i, (k, v) in enumerate(ES.items())] + [(f'zh_{k}', price(i, *v, True)) for i, (k, v) in enumerate(ZH.items())]
# --- the sheet: rows of cells, tallest first, each with a rim of its own edge
load = lambda f, w, h: opaque(np.asarray(Image.open(f).convert('RGB').resize((w, h), Image.LANCZOS), float) / 255)
def lift(a, m=1.0): return a
items = [('skin_' + k, load(f'{W}/skin_{k}.png', 128, 128)[::-1]) for k in KINDS] + [('heap_' + k, load(f'{W}/heap_{k}.png', 128, 108)) for k in KINDS] + [('c_' + k, v) for k, v in P.items()] + [('card_' + k, v) for k, v in cards]
items.sort(key=lambda v: (-v[1].shape[0], -v[1].shape[1], v[0])); shelves, R, H = [], {}, 0
for n, im in items:
    h, w = im.shape[:2]; w2, h2 = w + PAD * 2, h + PAD * 2; s = next((s for s in shelves if s[0] + w2 <= WIDE and s[2] >= h2), None)
    if s is None: s = [0, H, h2]; shelves.append(s); H += h2
    R[n] = (s[0] + PAD, s[1] + PAD, w, h); s[0] += w2
H = (H + 3) // 4 * 4; A = np.zeros((H, WIDE, 4)); A[..., 3] = 1
for n, im in items: x, y, w, h = R[n]; A[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = np.pad(im, ((PAD, PAD), (PAD, PAD), (0, 0)), 'edge')
im = Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'); os.makedirs(OUT, exist_ok=True); im.save(f'{OUT}/sheet.webp', quality=80, method=6, exact=True, alpha_quality=90); im.save(f'{W}/atlas.png'); json.dump(dict(w=WIDE, h=H, cells={k: R['c_' + k] for k in P}), open(f'{W}/atlas.json', 'w'))
# --- the models. Texture coordinates count from the sheet's upper left corner.
B = dict(p=[], n=[], s=[], uv=[], t=[]); nv = nt = 0; meta = dict(w=WIDE, h=H, parts={}, fruit=[], cells={k: R['c_' + k] for k in ('plain', 'wood', 'turf', 'weave', 'plaid', 'picado', 'card', 'steel', 'leaf', 'sFlores')}, cards={k: R['card_' + k] for k, _ in cards})
def put(p, n, uv, t, s): global nv, nt; B['p'].append(np.round(p * 1000).astype(np.int16)); B['n'].append(np.round(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) * 127).astype(np.int8)); B['uv'].append(np.round(np.clip(uv, 0, 1) * 65535).astype(np.uint16)); B['t'].append(t.astype(np.uint16)); B['s'].append(s.astype(np.uint8)); r = [nv, len(p), nt, len(t)]; nv += len(p); nt += len(t); return r
for k in GI['parts']:
    r = np.array([R['c_' + c] for c in GI['cells']], float)[G[k + '_cell']]; u = np.clip(G[k + '_uv'], 0, 1); uv = np.stack([(r[:, 0] + u[:, 0] * r[:, 2]) / WIDE, (r[:, 1] + (1 - u[:, 1]) * r[:, 3]) / H], 1); meta['parts'][k] = put(G[k + '_p'], G[k + '_n'], uv, G[k + '_t'], np.concatenate([np.clip(G[k + '_c'], 0, 1) * 255, G[k + '_ao'][:, None] * 255, G[k + '_m'][:, None]], 1))
at, ao, top = [], [], []; na = no = 0; turn = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)       # Blender's axes -> the game's
for k in KINDS:
    r = R['skin_' + k]; u = F[k + '_uv']; uv = np.stack([(r[0] + u[:, 0] * r[2]) / WIDE, (r[1] + u[:, 1] * r[3]) / H], 1); n = len(u); part = put(turn(F[k + '_p']), turn(F[k + '_n']), uv, F[k + '_t'], np.full((n, 5), 255)); a = F[k + '_at']; q = np.concatenate([turn(a[:, :3]) * 20000, a[:, 3:4] * 32767, turn(a[:, 4:7]) * 32767, a[:, 7:] * 10000], 1); at.append(np.round(np.clip(q, -32767, 32767)).astype(np.int16)); ao.append(np.round(F[k + '_ao'] * 255).astype(np.uint8).ravel()); top.append(np.round(F[k + '_top'] * 1000).astype(np.int16).ravel()); meta['fruit'].append(dict(name=k, part=part, at=na, n=len(a), ao=no, heap=R['heap_' + k])); na += len(a); no += len(a) * n
size = pack(f'{OUT}/kit.bin', meta, dict(p=np.concatenate(B['p']).ravel(), uv=np.concatenate(B['uv']).ravel(), t=np.concatenate(B['t']).ravel(), at=np.concatenate(at).ravel(), top=np.concatenate(top), n=np.concatenate(B['n']).ravel(), s=np.concatenate(B['s']).ravel(), ao=np.concatenate(ao)))
print(f'sheet {WIDE}x{H}', os.path.getsize(f'{OUT}/sheet.webp') // 1024, 'KB; kit', size // 1024, 'KB;', nv, 'corners', nt, 'triangles', na, 'pieces of fruit')
