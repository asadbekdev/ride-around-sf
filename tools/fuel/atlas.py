"""Draws public/fuel/sheet.webp (what is written and shown on pumps, signs, windows), public/fuel/grit.webp (stains, tileable) and src/features/fuel/sheet.json (where each picture lies).
All our own drawing; letters: fonts under the OFL in raw/fuel/fonts. Names, colours and prices are invented.   .venv/bin/python tools/fuel/atlas.py"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); FONTS = os.path.join(ROOT, 'raw', 'fuel', 'fonts'); W, H, Q = 2048, 1024, 2
sheet = Image.new('RGBA', (W * Q, H * Q), (255, 255, 255, 0)); at = {}; rng = np.random.default_rng(5)
def font(name, size, wght=None):
    f = ImageFont.truetype(os.path.join(FONTS, name + '.ttf'), int(size * Q))
    if wght:
        try: f.set_variation_by_axes([wght] if len(f.get_variation_axes()) == 1 else [wght, *[a['default'] for a in f.get_variation_axes()[1:]]])
        except OSError: pass
    return f
class Pic:
    """A picture of w x h points, drawn at double size."""
    def __init__(s, w, h, fill=(255, 255, 255, 0)): s.w, s.h = w, h; s.im = Image.new('RGBA', (w * Q, h * Q), fill); s.d = ImageDraw.Draw(s.im)
    def box(s, x, y, w, h, c, r=0, line=None, lw=1):
        a = [x * Q, y * Q, (x + w) * Q - 1, (y + h) * Q - 1]; s.d.rounded_rectangle(a, r * Q, fill=c, outline=line, width=int(lw * Q)) if r else s.d.rectangle(a, fill=c, outline=line, width=int(lw * Q))
    def text(s, x, y, t, f, c, anchor='mm', gap=0):
        if not gap: s.d.text((x * Q, y * Q), t, font=f, fill=c, anchor=anchor); return
        w = [f.getlength(q) + gap * Q for q in t]; p = x * Q - (sum(w) - gap * Q) / 2
        for q, a in zip(t, w): s.d.text((p, y * Q), q, font=f, fill=c, anchor='lm'); p += a
    def fit(s, x, y, t, name, size, wide, c, wght=None, anchor='mm'):
        f = font(name, size, wght); k = f.getlength(t) / Q
        if k > wide: f = font(name, size * wide / k, wght)
        s.text(x, y, t, f, c, anchor)
    def poly(s, p, c): s.d.polygon([(a * Q, b * Q) for a, b in p], fill=c)
    def line(s, p, c, w): s.d.line([(a * Q, b * Q) for a, b in p], fill=c, width=int(w * Q), joint='curve')
    def dot(s, x, y, r, c, line=None, lw=1): s.d.ellipse([(x - r) * Q, (y - r) * Q, (x + r) * Q, (y + r) * Q], fill=c, outline=line, width=int(lw * Q))
    def shade(s, top=1., bottom=.8, noise=.03):
        a = np.asarray(s.im).astype(np.float32); h, w = a.shape[:2]; k = np.linspace(top, bottom, h)[:, None] * (1 + noise * ndimage.gaussian_filter(rng.standard_normal((h, w)), 3 * Q) * 3 * Q * 3); a[..., :3] *= k[..., None]; s.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA'); s.d = ImageDraw.Draw(s.im); return s
def put(name, pic, x, y): assert x + pic.w <= W and y + pic.h <= H, name; [None for n, (a, b, c, d) in at.items() if not (x >= a + c or a >= x + pic.w or y >= b + d or b >= y + pic.h) and sys.exit(f'{name} lies on {n}')]; sheet.paste(pic.im, (x * Q, y * Q)); at[name] = [x, y, pic.w, pic.h]
SANS, COND = 'Montserrat', 'Oswald'
# ------------------------------------------------------------------ the face of a pump, .74 m x 1.52 m; the grey parts take on the station's colour (alpha 0)
def pump():
    p = Pic(440, 904); steel, dark, ink = (176, 180, 182, 255), (32, 34, 37, 255), (30, 32, 35, 255)
    p.box(0, 0, 440, 904, (0, 0, 0, 0)); p.box(14, 96, 412, 470, steel, 10); p.box(18, 100, 404, 462, (196, 200, 201, 255), 8)
    # what it costs and how much came out
    p.box(34, 116, 250, 176, dark, 8); p.box(44, 126, 230, 156, (22, 30, 27, 255), 5)
    for k, (t, v) in enumerate((('THIS SALE  $', '41.86'), ('GALLONS', '8.055'))): y = 158 + k * 74; p.text(54, y - 20, t, font(SANS, 11, 600), (150, 165, 158, 255), 'lm'); p.text(262, y + 14, v, font(COND, 40, 500), (196, 226, 206, 255), 'rm')
    p.box(300, 116, 108, 176, dark, 8); p.box(307, 123, 94, 74, (36, 78, 104, 255), 4); [p.text(354, 138 + i * 16, t, font(SANS, 9.5, 600), (214, 232, 240, 255)) for i, t in enumerate(('Lift nozzle', 'Select grade', 'Begin fuelling'))]
    for r in range(4):
        for c in range(3): p.box(311 + c * 30, 204 + r * 21, 26, 17, (188, 190, 190, 255), 3); p.text(324 + c * 30, 212.5 + r * 21, '123456789*0#'[r * 3 + c], font(SANS, 11, 600), ink)
    # three grades
    for k, (n, o, c, v) in enumerate((('Regular', '87', (238, 236, 228), '5.19'), ('Plus', '89', (206, 212, 214), '5.39'), ('Premium', '91', (222, 200, 140), '5.59'))):
        x = 34 + k * 126; p.box(x, 306, 118, 126, (*c, 255), 8, (120, 122, 122, 255), 1.5); p.box(x + 8, 314, 102, 30, dark, 3); p.text(x + 59, 329, v, font(COND, 23, 500), (255, 196, 92, 255)); p.text(x + 59, 356, n, font(SANS, 14, 700), ink); p.box(x + 29, 368, 60, 42, (246, 232, 120, 255), 2, ink, 1); p.text(x + 59, 389, o, font(COND, 31, 600), ink); p.text(x + 59, 421, 'PUSH', font(SANS, 9.5, 700), ink)
    # card, receipt, notices
    p.box(34, 446, 118, 100, (58, 62, 66, 255), 7); p.box(48, 462, 90, 9, (12, 12, 13, 255), 3); p.text(93, 488, 'Insert or tap card', font(SANS, 9.5, 600), (230, 230, 228, 255)); p.dot(93, 518, 15, (84, 150, 108, 255)); [p.d.arc([(93 - 6 - i * 4) * Q, (518 - 6 - i * 4) * Q, (93 + 6 + i * 4 - 8) * Q, (518 + 6 + i * 4) * Q], -50, 50, (240, 245, 240, 255), 2 * Q) for i in range(2)]
    p.box(166, 446, 112, 44, (58, 62, 66, 255), 6); p.box(178, 464, 88, 6, (10, 10, 10, 255)); p.text(222, 481, 'RECEIPT', font(SANS, 9, 700), (225, 225, 222, 255)); p.box(166, 498, 112, 48, (206, 74, 56, 255), 4); p.text(222, 513, 'STOP ENGINE', font(SANS, 11.5, 800), (255, 250, 244, 255)); p.text(222, 531, 'NO SMOKING', font(SANS, 11.5, 800), (255, 250, 244, 255))
    p.box(292, 446, 116, 100, (246, 244, 236, 255), 3); [p.box(300, 456 + i * 9, 100 - (i * 37 % 41), 3.2, (110, 112, 112, 255)) for i in range(9)]
    # below: door of the works, with vents; it keeps the station's colour
    for y in (584, 884): p.box(20, y, 400, 2, (20, 20, 20, 90))
    for x in (20, 418): p.box(x, 584, 2, 302, (20, 20, 20, 90))
    p.dot(392, 610, 7, (70, 72, 74, 255)); [p.box(60, 826 + i * 10, 320, 4, (20, 20, 20, 130), 2) for i in range(5)]
    p.box(20, 8, 400, 78, (0, 0, 0, 0)); p.text(56, 47, '', font(SANS, 10), ink); return p
def digits():
    """White on nothing: digits, point, nine tenths."""
    out = []
    for k, t in enumerate('0123456789'): p = Pic(60, 96); p.text(30, 48, t, font(COND, 84, 600), (255, 255, 255, 255)); out.append(('d' + t, p))
    p = Pic(60, 96); p.text(30, 27, '9', font(COND, 37, 600), (255, 255, 255, 255)); p.box(10, 47, 40, 3.5, (255, 255, 255, 255)); p.text(30, 70, '10', font(COND, 35, 600), (255, 255, 255, 255)); out.append(('tenth', p)); return out
CREAM = (246, 243, 234, 255)
def wave(p, x, y, r, c): [p.line([(x - r + i * r / 12, y + k * r * .5 + np.sin(i / 24 * 4 * np.pi) * r * .16) for i in range(25)], c, r * .17) for k in (-1, 0, 1)]
def mark(p, k, x, y, r, c, c2):
    if k == 0: [p.box(x - r + a, y - r * .6 + i * r * .42, w, r * .2, c, r * .1) for i, (a, w) in enumerate(((r * .3, r * 1.3), (0, r * 1.7), (r * .5, r * 1.4), (r * .1, r * 1.2)))]      # fog
    if k == 1: p.line([(x, y - r), (x, y + r * .8)], c, r * .16); p.poly([(x + r * .16, y - r * .9), (x + r * .95, y - r * .45), (x + r * .16, y)], c); p.poly([(x - r * .16, y - r * .3), (x - r * .95, y + r * .7), (x - r * .16, y + r * .7)], c2)      # a flag on its line
    if k == 2: p.poly([(x - r, y + r * .7), (x - r * .35, y - r * .5), (x + r * .3, y + r * .7)], c); p.poly([(x - r * .1, y + r * .7), (x + r * .45, y - r * .1), (x + r, y + r * .7)], c2)      # two hills
    if k == 3: p.dot(x, y, r * .92, c); [p.line([(x, y + r * .1), (x + np.sin(a) * r * .62, y + r * .1 - np.cos(a) * r * .62)], c2, r * .15) for a in np.arange(5) * 2 * np.pi / 5]; p.dot(x, y + r * .1, r * .1, c2)      # sand dollar
    if k == 4: p.box(x - r * .5, y - r * .5, r, r * 1.3, c, r * .16); p.box(x - r * .26, y - r * .26, r * .52, r * .8, c2, r * .1); p.box(x - r * .3, y - r * .72, r * .6, r * .16, c); p.d.arc([(x - r * .3) * Q, (y - r * 1.05) * Q, (x + r * .3) * Q, (y - r * .45) * Q], 180, 360, c, int(r * .1 * Q))      # lantern
    if k == 5: p.line([(x - r * .8, y - r * .05), (x - r * .2, y - r * .1), (x + r * .15, y - r * .55), (x + r * .5, y - r * .6)], c, r * .2); p.poly([(x + r * .45, y - r * .72), (x + r, y - r * .52), (x + r * .45, y - r * .46)], c2); p.poly([(x - r * .95, y - r * .15), (x + r * .1, y - r * .2), (x - r * .1, y + r * .35)], c); p.line([(x - r * .2, y + r * .2), (x - r * .2, y + r * .95)], c, r * .09)      # a wader
    if k == 6: wave(p, x, y, r * .9, c)
    if k == 7: p.poly([(x, y - r), (x + r * .62, y - r * .15), (x, y + r * .55), (x - r * .62, y - r * .15)], c); p.line([(x, y + r * .55), (x + r * .3, y + r * .75), (x - .1 * r, y + r)], c2, r * .1)      # a kite
#        name           font                    second colour (first: cream)
NAMES = [('FOGLINE', SANS, 800, (182, 204, 210)), ('Halyard', 'AlfaSlabOne-Regular', None, (226, 178, 96)), ('two hills', 'LilitaOne-Regular', None, (206, 196, 128)), ('Sand Dollar', 'Shrikhand-Regular', None, (92, 62, 48)), ('LANTERN', COND, 600, (236, 160, 60)), ('BLUE HERON', 'JosefinSans', 700, (52, 58, 64)), ('driftwood', 'Pacifico-Regular', None, (206, 136, 92)), ('KITE HILL', 'LeagueGothic_wdth', None, (214, 178, 214))]
def names():
    out = []
    for k, (t, f, w, c2) in enumerate(NAMES):
        p = Pic(500, 84); mark(p, k, 44, 42, 32, CREAM, (*c2, 255)); size = {2: 58, 3: 50, 4: 62, 6: 44, 7: 74, 5: 58}.get(k, 52); p.fit(92, 42 if k not in (5, 6) else 47 if k == 5 else 38, t, f, size, 392, CREAM, w, 'lm'); out.append((f'name{k}', p)); q = Pic(84, 84); mark(q, k, 42, 42, 34, CREAM, (*c2, 255)); out.append((f'mark{k}', q))
    return out
def words(t, w, h, name=SANS, size=30, wght=700, c=CREAM): p = Pic(w, h); p.fit(w / 2, h / 2, t, name, size, w - 12, c, wght); return p
# ------------------------------------------------------------------ inside the shop: 9 m wide, 2.6 m high, tiles sideways
def room():
    w, h = 1080, 312; p = Pic(w, h, (208, 204, 194, 255)); p.box(0, 0, w, 40, (236, 236, 230, 255)); [p.box(40 + i * 180, 8, 100, 14, (255, 255, 250, 255), 2) for i in range(6)]; p.box(0, h - 26, w, 26, (150, 140, 128, 255)); pal = [(196, 62, 50), (226, 156, 52), (238, 208, 96), (78, 130, 84), (60, 110, 160), (116, 84, 140), (226, 226, 220), (92, 62, 44), (214, 110, 120), (70, 160, 168), (40, 44, 50), (240, 134, 70)]
    def goods(x0, x1, y0, y1, rows, tall):
        p.box(x0, y0, x1 - x0, y1 - y0, (96, 98, 98, 255)); s = (y1 - y0) / rows
        for r in range(rows):
            y = y0 + r * s; p.box(x0 + 3, y + 2, x1 - x0 - 6, s - 6, (70, 68, 64, 255)); x = x0 + 5
            while x < x1 - 12:
                c = pal[rng.integers(len(pal))]; k = rng.integers(2, 6); b = rng.uniform(6, 13); g = rng.uniform(.6, .95) * (s - 9) * tall
                for _ in range(k):
                    if x + b > x1 - 4: break
                    v = rng.uniform(.85, 1.1); p.box(x, y + s - 4 - g, b - 1.2, g, (*[int(min(255, q * v)) for q in c], 255), 1); p.box(x + 1, y + s - 4 - g * .62, b - 3.2, g * .22, (236, 234, 226, 255)); x += b
            p.box(x0, y + s - 4, x1 - x0, 4, (214, 214, 208, 255)); [p.box(x0 + 6 + i * 26, y + s - 4, 12, 3.4, (244, 214, 90, 255)) for i in range(int((x1 - x0) / 26))]
    for i in range(4):      # cold drinks behind glass
        x = 12 + i * 88; p.box(x, 48, 84, 222, (52, 56, 60, 255), 3); goods(x + 5, x + 79, 56, 262, 5, 1); a = np.asarray(p.im).copy(); s = np.s_[56 * Q:262 * Q, (x + 5) * Q:(x + 79) * Q, :3]; a[s] = np.clip(a[s] * .86 + np.array([26, 34, 40]), 0, 255); p.im = Image.fromarray(a, 'RGBA'); p.d = ImageDraw.Draw(p.im); p.box(x + 74, 130, 4, 60, (200, 204, 206, 255))
    goods(380, 640, 100, 286, 4, .9); p.box(380, 80, 260, 18, (188, 70, 54, 255)); p.text(510, 89, 'SNACKS', font(SANS, 14, 800), CREAM)
    p.box(664, 176, 230, 110, (128, 96, 70, 255), 3); p.box(660, 168, 238, 12, (226, 222, 212, 255), 2); goods(676, 880, 62, 156, 2, .9); p.box(700, 132, 46, 38, (44, 46, 50, 255), 4); p.box(780, 118, 26, 52, (60, 60, 62, 255), 3); [p.box(690 + i * 24, 206, 20, 62, (*pal[(i * 5 + 2) % 12], 255), 1) for i in range(8)]       # the counter
    p.box(916, 150, 150, 136, (170, 172, 170, 255), 3); [p.box(930 + i * 32, 92, 26, 60, (52, 54, 58, 255), 3) for i in range(4)]; [p.box(934 + i * 32, 100, 18, 16, (*pal[(i * 3) % 12], 255), 1) for i in range(4)]; p.box(916, 60, 150, 22, (92, 62, 44, 255)); p.text(991, 71, 'COFFEE', font(SANS, 15, 800), CREAM); return p.shade(1.02, .8, .012)
def door():
    p = Pic(150, 312, (84, 88, 92, 255)); p.box(12, 14, 126, 278, (40, 46, 50, 255)); p.box(112, 130, 7, 66, (206, 208, 208, 255), 3); p.box(26, 60, 74, 40, (240, 238, 230, 255), 2); p.text(63, 72, 'OPEN', font(SANS, 16, 800), (180, 52, 44, 255)); p.text(63, 88, '5 am – midnight', font(SANS, 7.6, 700), (50, 50, 50, 255)); p.box(26, 108, 74, 14, (240, 238, 230, 255)); p.text(63, 115, 'PUSH', font(SANS, 10, 800), (40, 40, 40, 255)); [p.dot(34 + i * 11, 142, 4, (*c, 255)) for i, c in enumerate(((60, 110, 160), (220, 140, 60), (90, 150, 90), (120, 120, 126), (200, 80, 70)))]; return p
def shutter():
    p = Pic(256, 256, (206, 205, 198, 255))
    for i in range(16): y = i * 16; p.box(0, y, 256, 2, (120, 120, 116, 255)); p.box(0, y + 2, 256, 3, (232, 231, 226, 255)); p.box(0, y + 12, 256, 4, (180, 179, 173, 255))
    for i in range(4): p.box(14 + i * 60, 70, 48, 26, (44, 52, 56, 255), 2, (150, 150, 146, 255), 2)
    p.box(120, 226, 18, 8, (60, 60, 60, 255), 2); return p.shade(1, .86, .03)
def cage():
    """Bottles of gas behind wire."""
    p = Pic(256, 288, (54, 56, 56, 255))
    for r in range(2):
        for c in range(4): x, y = 32 + c * 64, 52 + r * 126; p.box(x - 25, y, 50, 84, (222, 221, 214, 255), 16); p.box(x - 25, y + 54, 50, 30, (188, 188, 182, 255), 14); p.box(x - 13, y - 14, 26, 18, (196, 196, 190, 255), 5); p.box(x - 5, y - 10, 10, 9, (150, 120, 60, 255)); p.box(x - 18, y + 26, 36, 20, (206, 84, 54, 255), 2)
        p.box(0, 142 + r * 126, 256, 6, (150, 152, 150, 255))
    for k in range(-10, 22): p.line([(k * 13, 0), (k * 13 + 144, 288)], (156, 158, 156, 255), 1.1); p.line([(k * 13 + 144, 0), (k * 13, 288)], (156, 158, 156, 255), 1.1)
    p.d.rectangle([0, 0, 256 * Q - 1, 288 * Q - 1], outline=(176, 178, 176, 255), width=7 * Q); p.box(125, 0, 6, 288, (176, 178, 176, 255)); p.box(70, 6, 116, 30, (240, 238, 230, 255), 2); p.text(128, 21, 'PROPANE', font(SANS, 17, 800), (176, 48, 40, 255)); p.box(140, 236, 98, 40, (200, 60, 46, 255), 2); p.text(189, 249, 'FLAMMABLE', font(SANS, 11.5, 800), CREAM); p.text(189, 264, 'NO SMOKING', font(SANS, 11.5, 800), CREAM); return p
def ice():
    p = Pic(256, 224, (232, 234, 234, 255)); p.box(8, 60, 118, 156, (218, 226, 230, 255), 4, (170, 178, 184, 255), 2); p.box(130, 60, 118, 156, (218, 226, 230, 255), 4, (170, 178, 184, 255), 2); p.box(0, 0, 256, 50, (58, 116, 158, 255)); f = font('LilitaOne-Regular', 44); p.text(128, 25, 'ICE', f, (244, 250, 252, 255), gap=6)
    for x in (67, 189): p.text(x, 120, 'ICE', font('LilitaOne-Regular', 46), (70, 136, 178, 255)); [p.poly([(x - 44 + i * 18, 160), (x - 38 + i * 18, 160), (x - 41 + i * 18, 178 + i * 7 % 13)], (120, 176, 206, 255)) for i in range(6)]
    p.box(116, 116, 5, 46, (120, 124, 126, 255), 2); p.box(135, 116, 5, 46, (120, 124, 126, 255), 2); return p
def air():
    p = Pic(150, 312, (0, 0, 0, 0)); p.text(75, 34, 'AIR', font(SANS, 44, 800), CREAM); p.text(75, 66, '& WATER', font(SANS, 18, 800), CREAM); p.box(22, 92, 106, 74, (238, 236, 228, 255), 4); p.text(75, 110, 'FREE for', font(SANS, 13, 700), (40, 40, 40, 255)); p.text(75, 127, 'customers', font(SANS, 13, 700), (40, 40, 40, 255)); p.text(75, 149, 'or $2.00', font(SANS, 15, 800), (180, 52, 44, 255)); p.box(22, 176, 106, 60, (60, 64, 68, 255), 4); p.box(34, 188, 34, 8, (12, 12, 12, 255), 2); p.box(34, 206, 34, 18, (150, 154, 154, 255), 2); p.dot(101, 205, 15, (196, 60, 48, 255), (220, 220, 216, 255), 2); p.text(101, 205, 'START', font(SANS, 7.4, 800), CREAM); [p.box(30, 256 + i * 9, 90, 4, (16, 16, 16, 150), 2) for i in range(5)]; return p
def charger():
    p = Pic(130, 312, (0, 0, 0, 0)); p.box(14, 30, 102, 74, (18, 22, 26, 255), 5); p.box(20, 36, 90, 62, (30, 92, 84, 255), 3); p.text(65, 54, '64%', font(SANS, 22, 700), (226, 246, 238, 255)); p.box(28, 72, 74, 10, (16, 52, 48, 255), 4); p.box(28, 72, 47, 10, (120, 226, 170, 255), 4); p.poly([(70, 124), (50, 158), (64, 158), (58, 186), (82, 148), (67, 148), (76, 124)], CREAM); p.text(65, 208, '150 kW', font(SANS, 18, 800), CREAM); p.box(38, 226, 54, 16, (30, 32, 34, 255), 3); [p.box(26, 262 + i * 9, 78, 4, (16, 16, 16, 150), 2) for i in range(4)]; return p
def small(lines, bg, w=128, h=96, c=CREAM, size=17):
    p = Pic(w, h, (*bg, 255)); p.d.rectangle([3 * Q, 3 * Q, (w - 3) * Q, (h - 3) * Q], outline=c, width=2 * Q); n = len(lines); [p.fit(w / 2, h * (k + .5 + .12) / (n + .24), t, SANS, size, w - 18, c, 800) for k, t in enumerate(lines)]; return p
def arrow(): p = Pic(100, 200); p.box(40, 74, 20, 118, (255, 255, 255, 255)); p.poly([(50, 6), (92, 82), (8, 82)], (255, 255, 255, 255)); return p
def grate():
    p = Pic(100, 100, (64, 63, 60, 255)); [p.box(6 + i * 10, 6, 5, 88, (16, 16, 16, 255)) for i in range(9)]; return p
def lid():
    p = Pic(100, 100); p.dot(50, 50, 48, (92, 90, 86, 255)); p.dot(50, 50, 44, None, (54, 53, 50, 255), 3); [p.box(16 + i * 12, 22 + abs(i - 3) * 5, 6, 56 - abs(i - 3) * 10, (70, 69, 66, 255), 1) for i in range(6)]; return p
def grit():
    """R blotches (large), G fine grain, B drops of oil; 512, tiles both ways."""
    N = 512; r = np.random.default_rng(3); g = lambda s: (lambda a: (a - a.mean()) / a.std())(ndimage.gaussian_filter(r.standard_normal((N, N)), s, mode='wrap')); a = g(34) * .55 + g(13) * .3 + g(5) * .2; f = g(.8) * .7 + g(2.2) * .5; o = np.zeros((N, N))
    for _ in range(46):
        x, y, k, d = r.uniform(0, N), r.uniform(0, N), r.uniform(3, 17) * r.uniform(.4, 1), r.uniform(.35, 1); u, v = np.meshgrid((np.arange(N) - x + N / 2) % N - N / 2, (np.arange(N) - y + N / 2) % N - N / 2); ang = np.arctan2(v, u); q = np.hypot(u, v) / (k * (1 + .22 * np.sin(ang * 2 + x) + .13 * np.sin(ang * 5 + y))); o = np.maximum(o, d * np.clip((1.15 - q) * 2.6, 0, 1) * (.72 + .28 * np.clip(q, 0, 1)))
    for _ in range(420): x, y = r.integers(0, N, 2); o[y, x] = max(o[y, x], r.uniform(.4, 1))
    o = np.maximum(o, ndimage.gaussian_filter(o, .7, mode='wrap') * 1.1); c = lambda v: np.clip(v * 255, 0, 255).astype(np.uint8); Image.fromarray(np.dstack([c(.5 + a * .2), c(.5 + f * .17), c(o)])).save(os.path.join(ROOT, 'public', 'fuel', 'grit.webp'), quality=82, method=6)
def main():
    put('pump', pump(), 4, 4); put('room', room(), 452, 4); put('door', door(), 1540, 4); put('air', air(), 1698, 4); put('charger', charger(), 1856, 4)
    for k, (n, p) in enumerate(digits()): put(n, p, 452 + k * 64, 324)
    put('shutter', shutter(), 1164, 324); put('cage', cage(), 1428, 324); put('ice', ice(), 1692, 324); put('arrow', arrow(), 1948, 324); put('grate', grate(), 1692, 556); put('lid', lid(), 1800, 556)
    l = names()
    for k in range(8): put(*l[k * 2], 452 if k < 4 else 956, 620 + (k % 4) * 86); put(*l[k * 2 + 1], 1460 + (k % 4) * 88, 740 + (k // 4) * 88)
    y = 428
    for n, t, s in (('regular', 'Regular', 40), ('plus', 'Plus', 40), ('premium', 'Premium', 40), ('diesel', 'Diesel', 40)): i = ('regular', 'plus', 'premium', 'diesel').index(n); put(n, words(t, 172, 52, SANS, s, 700), 452 + i * 176, y)
    put('mart', words('FOOD MART', 340, 56, SANS, 46, 800), 452, 484); put('snacks', words('Snacks · Coffee · Ice', 360, 56, SANS, 34, 600), 796, 484); put('wash', words('CAR WASH', 300, 56, SANS, 46, 800), 452, 544); put('service', words('AUTO REPAIR', 300, 56, SANS, 44, 800), 756, 544); put('self', words('SELF SERVE', 100, 40, SANS, 20, 700), 1060, 552)
    put('smoke', small(['NO', 'SMOKING'], (188, 52, 42)), 1908, 556); put('pay', small(['PAY', 'HERE'], (52, 92, 72), size=24), 1908, 656); put('cold', small(['COLD', 'DRINKS', '2 for $5'], (50, 104, 150), size=20), 1820, 756); put('coffee', small(['HOT', 'COFFEE', '$1.99'], (112, 70, 44), size=20), 1820, 856)
    for k in range(8): p = Pic(60, 60, (246, 244, 238, 255)); p.text(30, 30, str(k + 1), font(SANS, 44, 800), (34, 36, 38, 255)); put(f'n{k + 1}', p, 452 + k * 64, 964)
    put('exit', small(['EXIT'], (60, 62, 64), 96, 40, size=22), 1952, 756); put('enter', small(['ENTER'], (60, 62, 64), 96, 40, size=20), 1952, 800); put('water', small(['WATER'], (50, 104, 150), 96, 40, size=20), 1952, 844)
    # let colours run on under what is clear, so that no light rim shows at the edges of letters
    a = np.asarray(sheet).astype(np.float32); al = a[..., 3:] / 255; hard = al[..., 0] > .5; i = ndimage.distance_transform_edt(~hard, return_distances=False, return_indices=True); a[..., :3] = np.where(al > .5, a[..., :3], a[i[0], i[1], :3]); full = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    b = np.asarray(full).reshape(H, Q, W, Q, 4).astype(np.float32).mean((1, 3)); Image.fromarray(np.clip(b, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(ROOT, 'public', 'fuel', 'sheet.webp'), quality=84, method=6, exact=True, alpha_quality=85); grit()
    # writing without its empty margins; `word`: the name without the mark before it
    ink = b[..., 3] > 40
    for n in [q for q in at if q[:4] == 'name' or q in ('mart', 'snacks', 'wash', 'service', 'self', 'regular', 'plus', 'premium', 'diesel')]:
        x, y, w, h = at[n]; c = np.nonzero(ink[y:y + h, x:x + w].any(0))[0]; l, r = max(0, c[0] - 3), min(w, c[-1] + 4); at[n] = [int(x + l), y, int(r - l), h]
        if n[:4] == 'name': c = c[c > 86]; l = c[0] - 3; at['word' + n[4:]] = [int(x + l), y, int(r - l), h]
    json.dump(dict(w=W, h=H, at=at), open(os.path.join(ROOT, 'src', 'features', 'fuel', 'sheet.json'), 'w'), separators=(',', ':')); print({f: os.path.getsize(os.path.join(ROOT, 'public', 'fuel', f)) for f in os.listdir(os.path.join(ROOT, 'public', 'fuel'))})
main()
