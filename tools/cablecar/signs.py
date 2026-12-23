""".venv/bin/python tools/cablecar/signs.py   Draws the lettering of the cable cars -> public/cablecar/signs.webp and signs.json (where each piece lies), and the grain of the varnished wood -> wood.webp.
A picture of masks: red = gold leaf, green = the painter's second colour (behind it), blue = the dark shade beside the letters. The shader mixes them over whatever colour the panel has.
Fonts (SIL Open Font License, from the google/fonts repository) in raw/cablecar/fonts, wood from ambientCG in raw/cablecar/wood."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); RAW = os.path.join(ROOT, 'raw', 'cablecar'); OUT = os.path.join(ROOT, 'public', 'cablecar'); S = 2
F = {'serif': 'PlayfairDisplaySC-Bold.ttf', 'old': 'OldStandard-Bold.ttf', 'tall': 'LeagueGothic_wdth.ttf', 'roman': 'Cinzel_wght.ttf'}
def font(k, px):
    f = ImageFont.truetype(os.path.join(RAW, 'fonts', F[k]), round(px * S))
    if k == 'roman': f.set_variation_by_axes([800])
    return f
W, H = 2048, 1240; gold, second, shade = (Image.new('L', (W * S, H * S), 0) for _ in range(3)); G, B, D = map(ImageDraw.Draw, (gold, second, shade)); place = {}
def cell(name, x, y, w, h): place[name] = [x / W, y / H, w / W, h / H]; return x, y, w, h
def text(t, k, px, cx, cy, wide=None, track=0., drop=.05):
    """Letters with a dark shade below and to the left, as sign writers do it. Squeezed or spread to `wide`."""
    f = font(k, px); gap = px * S * track; ws = [f.getlength(c) + gap for c in t]; w = sum(ws) - gap; a, d = f.getmetrics(); L = Image.new('L', (round(w + px * S), round((a + d) * 1.1)), 0); q = ImageDraw.Draw(L); x = px * S / 2
    for c, v in zip(t, ws): q.text((x, 0), c, 255, f); x += v
    box = L.getbbox(); L = L.crop(box); big = f.getbbox('H'); cap = big[3] - big[1]
    if wide: L = L.resize((round(wide * S), L.height), Image.LANCZOS)
    top = round(cy * S - cap / 2 - (big[1] - box[1])); x0 = round(cx * S - L.width / 2); off = max(1, round(px * S * drop)); shade.paste(255, (x0 - off, top + off), L); gold.paste(255, (x0, top), L)
def frame(x, y, w, h, inset, t, notch=0): # a fine gold line with cut-in corners
    a, b, c, d = (x + inset) * S, (y + inset) * S, (x + w - inset) * S, (y + h - inset) * S; n = notch * S; p = [(a + n, b), (c - n, b), (c - n, b + n), (c, b + n), (c, d - n), (c - n, d - n), (c - n, d), (a + n, d), (a + n, d - n), (a, d - n), (a, b + n), (a + n, b + n), (a + n, b)] if n else [(a, b), (c, b), (c, d), (a, d), (a, b)]; G.line(p, 255, round(t * S), joint='curve')
def scroll(x, y, r, sx, sy, d=G): # an ornament for a corner: two curls and leaves
    pts = []
    for k in range(60): a = k / 59 * 4.6; q = r * (1 - a / 5.4) * .52; pts.append((x + sx * (r * .55 + math.cos(a + 3.1) * q) , y + sy * (r * .3 + math.sin(a + 3.1) * q)))
    for k in range(len(pts) - 1): w = (1 - k / 60) * r * .085 + .8; d.line([(pts[k][0] * S, pts[k][1] * S), (pts[k + 1][0] * S, pts[k + 1][1] * S)], 255, round(w * S))
    pts = [(b, a) for a, b in [((p[0] - x) * sx, (p[1] - y) * sy) for p in pts]]; pts = [(x + sx * p[0], y + sy * p[1]) for p in pts]
    for k in range(len(pts) - 1): w = (1 - k / 60) * r * .085 + .8; d.line([(pts[k][0] * S, pts[k][1] * S), (pts[k + 1][0] * S, pts[k + 1][1] * S)], 255, round(w * S))
    for a in (.2, .55, .79, 1.02, 1.37): u, v = math.cos(a), math.sin(a); c = r * (.95 if .7 < a < .9 else .72); d.polygon([((x + sx * u * r * .12) * S, (y + sy * v * r * .12) * S), ((x + sx * (u * c * .6 - v * r * .06)) * S, (y + sy * (v * c * .6 + u * r * .06)) * S), ((x + sx * u * c) * S, (y + sy * v * c) * S), ((x + sx * (u * c * .6 + v * r * .06)) * S, (y + sy * (v * c * .6 - u * r * .06)) * S)], 255)
# long boards on the roof: one for each Powell line; California Street's in two halves
for i, t in enumerate(('POWELL & HYDE STS.', 'POWELL & MASON STS.')): x, y, w, h = cell(f'board{i}', 0, i * 128, W, 120); B.rectangle([0, y * S, W * S, (y + h) * S], 255); frame(x, y, w, h, 9, 3, 7); text(t, 'serif', 88, W / 2, y + 60, 1500 if i else 1440); [scroll(sx, y + 60 - 30 * sy, 48, d, sy) for sx, d in ((70, 1), (W - 70, -1)) for sy in (1, -1)]
for i, t in enumerate(('MARKET ST.   CHINATOWN   NOB HILL', '& VAN NESS   VIA   CALIFORNIA ST.')): x, y, w, h = cell(f'long{i}', 0, 256 + i * 104, W, 96); B.rectangle([0, y * S, W * S, (y + h) * S], 255); G.rectangle([0, (y + 8) * S, W * S, (y + 11) * S], 255); G.rectangle([0, (y + h - 11) * S, W * S, (y + h - 8) * S], 255); text(t, 'roman', 60, W / 2, y + 49, 1800)
# over the front windows
for i, t in enumerate(('MARKET & BEACH STS.', 'MARKET & BAY STS.', 'CALIFORNIA ST.')): x, y, w, h = cell(f'brow{i}', (i % 2) * 1032, 464 + i // 2 * 92, 1016, 84); B.rectangle([x * S, y * S, (x + w) * S, (y + h) * S], 255); frame(x, y, w, h, 7, 3); text(t, 'tall', 66, x + w / 2, y + 43, (800, 740, 640)[i], .06)
# along the steps and under the windows
x, y, w, h = cell('step', 1032, 556, 640, 60); text('HOLD ON TO THE POLE', 'tall', 40, x + w / 2, y + 31, 500, .1, 0)
x, y, w, h = cell('belly', 0, 648, 1500, 80); text('SAN FRANCISCO CABLE CAR', 'roman', 50, x + w / 2, y + 41, 1280, .05)
x, y, w, h = cell('mind', 1512, 648, 536, 80); text('MIND THE STEP', 'tall', 40, x + w / 2, y + 41, 340, .1, 0)
# figures
for k in range(10): x, y, w, h = cell(f'n{k}', 1240 + k * 80, 1092, 76, 128); text(str(k), 'old', 118, x + w / 2, y + 64)
place['digits'] = [1240 / W, 1092 / H, 80 / W, 128 / H]
# round boards on the dash
def round_text(t, k, px, cx, cy, r, mid, up=True):
    f = font(k, px); ws = [f.getlength(c) * 1.06 for c in t]; tot = sum(ws) / (r * S); a = mid - tot / 2 if up else mid + tot / 2
    for c, w in zip(t, ws):
        da = w / (r * S); a += da / 2 if up else -da / 2; L = Image.new('L', (round(px * S * 1.8),) * 2, 0); ImageDraw.Draw(L).text((L.width / 2, L.height / 2), c, 255, f, anchor='mm'); L = L.rotate(-math.degrees(a) if up else -math.degrees(a) + 180, Image.BICUBIC); gold.paste(255, (round((cx + math.sin(a) * r) * S - L.width / 2), round((cy - math.cos(a) * r) * S - L.height / 2)), L); a += da / 2 if up else -da / 2
for i, (t, u) in enumerate((('BEACH & HYDE', 'WASHINGTON & JACKSON'), ('BAY & TAYLOR', 'MASON & COLUMBUS'))):
    x, y, w, h = cell(f'disc{i}', i * 420, 740, 412, 412); cx, cy = x + 206, y + 206; B.ellipse([(cx - 190) * S, (cy - 190) * S, (cx + 190) * S, (cy + 190) * S], 255); [G.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], None, 255, round(q * S)) for r, q in ((196, 7), (180, 2.5))]
    round_text('POWELL & MARKET', 'roman', 38, cx, cy, 150, 0); round_text(u, 'roman', 30, cx, cy, 152, math.pi, False); text('TO', 'roman', 24, cx, cy - 74); text(t, 'roman', 42, cx, cy - 14, 258); text('VIA', 'roman', 24, cx, cy + 46); [scroll(cx + s * 100, cy + 48, 26, -s, 1) for s in (1, -1)]
# California Street's dash: a ribbon in gold with dark letters cut out of it
x, y, w, h = cell('ribbon', 848, 740, 1190, 344); up = lambda u: math.sin(u * math.pi * 2) * 38
def band(y0, t, k, px, a, b, bow):
    n = 80; P = [(a + (b - a) * i / n, y0 + bow * math.sin(i / n * math.pi)) for i in range(n + 1)]; q = 47; G.polygon([(p[0] * S, (p[1] - q) * S) for p in P] + [(p[0] * S, (p[1] + q) * S) for p in P[::-1]], 255); D.line([((p[0] - 5) * S, (p[1] + q + 5) * S) for p in P], 255, 9 * S)
    f = font(k, px); ws = [f.getlength(c) + px * S * .05 for c in t]; k = sum(ws); at = (a + b) / 2 - k / S / 2
    for c, wd in zip(t, ws): u = (at + wd / S / 2 - a) / (b - a); L = Image.new('L', (round(px * S * 1.7),) * 2, 0); ImageDraw.Draw(L).text((L.width / 2, L.height / 2), c, 255, f, anchor='mm'); L = L.rotate(-math.degrees(math.atan(bow * math.pi / (b - a) * math.cos(u * math.pi))), Image.BICUBIC); o = (round((at + wd / S / 2) * S - L.width / 2), round((y0 + bow * math.sin(u * math.pi)) * S - L.height / 2)); gold.paste(0, o, L); at += wd / S
band(y + 74, 'VAN NESS AVE., CALIFORNIA', 'tall', 78, x + 60, x + w - 200, 26); band(y + 252, '& MARKET STREETS', 'tall', 78, x + 330, x + w - 60, -26)
G.polygon([(p[0] * S, p[1] * S) for p in ((x + w - 200, y + 27), (x + w - 60, y + 205), (x + w - 60, y + 299), (x + w - 200, y + 121))], 170); G.polygon([(p[0] * S, p[1] * S) for p in ((x + 60, y + 27), (x + 14, y + 74), (x + 60, y + 121))], 255); G.polygon([(p[0] * S, p[1] * S) for p in ((x + 330, y + 205), (x + 270, y + 230), (x + 300, y + 299), (x + 330, y + 299))], 255); scroll(x + 40, y + 300, 110, 1, -1); scroll(x + w - 30, y + 30, 110, -1, 1)
x, y, w, h = cell('curl', 0, 1160, 76, 76); scroll(x + 6, y + 6, 66, 1, 1)
out = Image.merge('RGB', [i.resize((W, H), Image.LANCZOS) for i in (gold, second, shade)]); out.save(os.path.join(RAW, 'signs.png')); out.save(os.path.join(OUT, 'signs.webp'), quality=82, method=6); json.dump({k: [round(q, 5) for q in v] for k, v in place.items()}, open(os.path.join(RAW, 'signs.json'), 'w'))
# varnished wood: only its grain (mean 0.5), the colour comes from the shader. Grain along x.
w = np.asarray(Image.open(os.path.join(RAW, 'wood', 'Wood030', 'Wood030_1K-JPG_Color.jpg')).convert('RGB').resize((512, 512), Image.LANCZOS), np.float32) / 255; lin = w ** 2.2; m = lin.mean((0, 1)); g = np.clip((lin / m) * .42, 0, 1); Image.fromarray((g ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(OUT, 'wood.webp'), quality=80, method=6)
for f in ('signs.webp', 'wood.webp'): print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, 'KB')
