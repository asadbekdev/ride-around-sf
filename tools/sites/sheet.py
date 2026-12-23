"""Makes the two pictures of features/sites: public/sites/skin.webp (three grey patterns that repeat: stains, grain of wood, grit) and public/sites/signs.webp (plain signs, letters from public/furniture/glyphs).
.venv/bin/python tools/sites/sheet.py"""
import json, sys; from pathlib import Path; import numpy as np; from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'public/sites'; OUT.mkdir(parents=True, exist_ok=True); R = np.random.default_rng(7); S = 512
def noise(fu, fv, slope, lo=0):
    """Noise that repeats: random waves, long ones stronger; fu, fv stretch it."""
    f = np.fft.fft2(R.standard_normal((S, S))); u = np.fft.fftfreq(S) * S; k = np.hypot(u[None] * fu, u[:, None] * fv); k[0, 0] = 1; f *= k ** -slope * (k > lo); f[0, 0] = 0; a = np.fft.ifft2(f).real; return a / a.std()
unit = lambda a, s=.2: np.clip(.5 + a * s, 0, 1)
stain = noise(1, 1, 1.55, 1.5); grain = .75 * noise(9, 1, 1.05, 6) + .45 * noise(30, 1, .7, 30); rings = np.sin(noise(7, 1, 2.1, 1.2) * 5.5) * .5; grit = noise(1, 1, .35, 24)
Image.fromarray((np.dstack([unit(stain, .21), unit(grain * .7 + rings, .2), unit(grit, .2)]) * 255).astype('uint8')).save(OUT / 'skin.webp', quality=82, method=6)
G = json.loads((ROOT / 'public/furniture/glyphs.json').read_text()); SHEET = np.asarray(Image.open(ROOT / 'public/furniture/glyphs.png').convert('L')).astype(float)
def word(im, text, cx, y, h, c):
    """A line of letters, middle at cx, cap height h, top at y (sheet at four times the size)."""
    q = h / G['cap']; adv = [G['glyphs'].get(t, [0, 0, 30, 30])[2] if t != ' ' else 34 for t in text]; x = cx - sum(adv) * q / 2; W, H = im.size
    for t, a in zip(text, adv):
        if t != ' ':
            gx, gy, w = G['glyphs'][t][:3]; cell = Image.fromarray(SHEET[gy:gy + 128, gx:gx + 100].astype('uint8')); n = (max(1, round(100 * q)), max(1, round(128 * q))); m = np.asarray(cell.resize(n, Image.BICUBIC)).astype(float); m = np.clip((m - 128) / 255 * 2 * G['reach'] * q + .5, 0, 1); im.paste(c, (round(x - G['left'] * q), round(y - G['top'] * q)), Image.fromarray((m * 255).astype('uint8')))
        x += a * q
Z = 4; W_, H_ = 512 * Z, 256 * Z; im = Image.new('RGB', (W_, H_), (236, 236, 230)); d = ImageDraw.Draw(im)
def panel(x, y, w, h, bg, edge=None): d.rectangle([x * Z, y * Z, (x + w) * Z - 1, (y + h) * Z - 1], fill=bg); edge and d.rounded_rectangle([(x + 3) * Z, (y + 3) * Z, (x + w - 3) * Z, (y + h - 3) * Z], 5 * Z, outline=edge, width=int(1.8 * Z))
def arrow(cx, cy, l, c): x, y, l = cx * Z, cy * Z, l * Z; t = l * .11; d.polygon([(x - l / 2, y - t), (x + l * .18, y - t), (x + l * .18, y - l * .27), (x + l / 2, y), (x + l * .18, y + l * .27), (x + l * .18, y + t), (x - l / 2, y + t)], fill=c)
BLACK, WHITE, RED, ORANGE, YELLOW, BLUE = (24, 24, 26), (240, 240, 236), (178, 32, 30), (232, 112, 28), (240, 190, 40), (30, 66, 130); w = lambda t, cx, y, h, c: word(im, t, cx * Z, y * Z, h * Z, c)
panel(0, 0, 256, 128, ORANGE, BLACK); w('PEDESTRIAN', 128, 18, 27, BLACK); w('WALKWAY', 128, 54, 27, BLACK); arrow(128, 105, 66, BLACK)
panel(256, 0, 128, 128, WHITE); d.rectangle([260 * Z, 4 * Z, 380 * Z, 40 * Z], fill=RED); w('DANGER', 320, 13, 18, WHITE); w('CONSTRUCTION', 320, 52, 11.5, BLACK); w('AREA', 320, 72, 14, BLACK); w('KEEP OUT', 320, 98, 17, BLACK)
panel(384, 0, 128, 128, YELLOW, BLACK); w('HARD HATS', 448, 24, 15, BLACK); w('AND VESTS', 448, 52, 15, BLACK); w('REQUIRED', 448, 80, 15, BLACK)
panel(0, 128, 128, 128, WHITE, BLACK); w('SIDEWALK', 64, 146, 16, BLACK); w('CLOSED', 64, 170, 16, BLACK); arrow(64, 205, 62, BLACK); w('USE OTHER SIDE', 64, 230, 9.5, BLACK)
panel(128, 128, 128, 128, WHITE, RED); w('NO', 192, 142, 20, RED); w('PARKING', 192, 170, 17, RED); w('7 AM - 6 PM', 192, 198, 12, RED); w('MON - FRI', 192, 220, 12, RED)
panel(256, 128, 256, 64, BLUE, WHITE); w('ALL VISITORS', 384, 138, 15, WHITE); w('REPORT TO OFFICE', 384, 162, 15, WHITE)
for k in range(8): d.polygon([((256 + k * 32 + a) * Z, y * Z) for a, y in ((0, 224), (16, 224), (32, 192), (16, 192))], fill=RED)     # barrier board, stripes
panel(256, 224, 128, 32, ORANGE); w('OPEN TRENCH', 320, 234, 12, BLACK); panel(384, 224, 128, 32, WHITE); w('DELIVERIES', 448, 234, 12, BLACK)
im.resize((512, 256), Image.LANCZOS).save(OUT / 'signs.webp', quality=88, method=6)
if '--look' in sys.argv: im.resize((1024, 512), Image.LANCZOS).save(ROOT / 'shots/sites/signs.png'); Image.open(OUT / 'skin.webp').save(ROOT / 'shots/sites/skin.png')
