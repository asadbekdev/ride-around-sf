"""Bakes public/houses/skin.webp and skin2.webp: the surfaces of the houses, 512 x 512 each, one above the other.
skin = (normal x, normal y, -) and skin2 = (brightness / 2, roughness, height). Patterns are drawn here; grain comes from ambientCG (CC0).
Run: .venv/bin/python -I pipeline/x_houses.py <folder with unpacked ambientCG materials>"""
import glob, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
SRC = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'houses'); S = 512
rng = np.random.default_rng(5); Y, X = np.mgrid[0:S, 0:S] / S          # Y grows downwards in the picture; v = 1 - Y
V = 1 - Y - .5 / S; U = X + .5 / S
blur = lambda a, s: gaussian_filter(a, s, mode='wrap')
def pic(name, kind): return np.asarray(Image.open(glob.glob(f'{SRC}/{name}/*_{kind}.jpg')[0]).convert('RGB').resize((S, S), Image.LANCZOS), float) / 255
def noise(s, k=1): n = blur(rng.standard_normal((S, S)), s); return n / n.std() * k
def grain(name, k=1, turn=False):
    """(nx, ny, brightness around 1, roughness) of a photographed material."""
    n = pic(name, 'NormalGL'); c = pic(name, 'Color') ** 2.2 @ [.3, .59, .11]; r = pic(name, 'Roughness')[..., 0]; c = c / c.mean()
    if turn: n = n.transpose(1, 0, 2)[..., [1, 0, 2]]; c = c.T; r = r.T
    n = (n[..., :2] * 2 - 1); n -= n.mean((0, 1)); return n * k, c, r
def slope(h, per):
    """Height in metres over a tile `per` metres wide -> normal x, y (y up)."""
    d = per / S; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * d); gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * d); l = np.sqrt(gx * gx + gy * gy + 1); return np.stack([-gx / l, -gy / l], -1)
L = []
def layer(n, lum, rough, h=None): L.append((np.clip(n, -1, 1), np.clip(lum, 0, 2), np.clip(rough, 0, 1), np.zeros((S, S)) if h is None else h))
pw_n, pw_c, pw_r = grain('PaintedWood006A', 1.4); pw_c = 1 + (pw_c - 1) * .35
# 0 clapboard: 8 boards a metre, each leaning out at the foot
k = 8; f = (V * k) % 1; h = (1 - f) * .011; edge = f < .06; board = np.floor(V * k).astype(int); tone = rng.normal(1, .025, k)[board]
gap = np.zeros((S, S)); 
for b in range(k): x = rng.random(); gap[(board == b) & (np.abs((U - x + .5) % 1 - .5) < .0022)] = 1
n = slope(blur(h, .6), 1); n += pw_n * .5; lum = tone * pw_c * (1 - .5 * np.exp(-((f - 1.0) / .07) ** 2)) * (1 - .10 * f) * (1 - gap * .4); lum[edge] *= 1.05; layer(n, lum, .62 + .1 * (pw_r - pw_r.mean()), h / .011)
# 1 fish-scale shingles: 8 rows, 8 across, round butts
def shingles(rows, cols, shape, thick, jitter):
    best = np.full((S, S), -1.); tone = np.ones((S, S)); sh = np.zeros((S, S)); r0 = np.floor(V * rows).astype(int)
    for dr in (1, 0, -1):                                                # rows above lie on top of the ones below
        r = r0 + dr; rr = r % rows; off = (rr % 2) * .5; c = U * cols + off; ci = np.floor(c).astype(int) % cols; cx = c % 1 - .5; y = V * rows - r   # 0 at the row's line, grows up
        if shape == 'scale': low = -.62 + .62 * (1 - np.sqrt(np.clip(1 - (np.abs(cx) / .5) ** 2, 0, 1)))
        else: low = -.12 + rng.random((rows, cols))[rr, ci] * jitter
        on = (y >= low) & (y < 1.6) & (np.abs(cx) < (.485 if shape == 'scale' else .475 + 0 * cx)); z = thick * (1.7 - (y - low)) * on; t = rng.normal(1, .05 if shape == 'scale' else .1, (rows, cols))[rr, ci]
        dark = np.exp(-((y - low) / .08) ** 2) * 0; new = on & (z + (rows * 0) > -1) & (best < 0); best = np.where(new, z, best); tone = np.where(new, t, tone); sh = np.where(new, y - low, sh)
    best = np.maximum(best, 0); return best, tone, sh
h, tone, sh = shingles(8, 8, 'scale', .012, 0); under = np.clip(blur(h, 5) - h, 0, None); n = slope(blur(h, .8), 1); layer(n * .9 + pw_n * .3, tone * pw_c * (1 - np.clip(under / .009, 0, .75)), .66 + 0 * h, h / h.max())
# 2 stucco
a, c1, r1 = grain('Plaster003', 1.); b, c2, r2 = grain('PaintedPlaster017', 1.); fine = slope(noise(1.1, .0016) + noise(2.6, .0022), 2); layer(a * .5 + b * .6 + fine * .9, 1 + (c1 - 1) * .35 + (c2 - 1) * .5 + noise(40, .02), .86 + 0 * r1)
# 3 smooth paint
layer(pw_n * .8 + slope(noise(3, .0004), 1), pw_c, .5 + .2 * (pw_r - pw_r.mean()))
# 4 tar and gravel
a, c1, r1 = grain('Gravel041', 1.); layer(a * .9, .45 + .55 * c1 + noise(30, .05), .95 + 0 * r1)
# 5 concrete
a, c1, r1 = grain('Concrete034', 1.); layer(a * .8, 1 + (c1 - 1) * .7, .82 + 0 * r1)
# 6 clay barrel tiles: 5 across, 3 rows a metre
f = U * 5 % 1; r = V * 3; row = np.floor(r).astype(int) % 3; col = np.floor(U * 5).astype(int) % 5; g = r % 1; arch = np.where(f < .62, np.sqrt(np.clip(1 - ((f - .31) / .31) ** 2, 0, 1)), -.45 * np.sqrt(np.clip(1 - ((f - .81) / .19) ** 2, 0, 1))); h = arch * .055 + (1 - g) * .03; n = slope(blur(h, 1), 1); t = rng.normal(1, .16, (3, 5))[row, col]; layer(n, t * (1 + noise(6, .05)) * np.where(f < .62, 1, .55) * (1 - .55 * np.exp(-((g - 1) / .09) ** 2)), .8 + 0 * h, (arch + .5) / 1.5)
# 7 asphalt shingles
h, tone, sh = shingles(8, 6, 'flat', .004, .05); layer(slope(blur(h, .7), 1) + a * .3, tone * (1 + noise(.8, .10)) * (1 - .4 * np.exp(-(sh / .07) ** 2)), .95 + 0 * h)
# 8 brick: 5 across, 14 courses
r = V * 14; row = np.floor(r).astype(int) % 14; c = U * 5 + (row % 2) * .5; col = np.floor(c).astype(int) % 5; g, f = r % 1, c % 1; d = np.minimum(np.minimum(g, 1 - g) / 14, np.minimum(f, 1 - f) / 5); m = np.clip((d - .0045) / .003, 0, 1); h = m * .006 + noise(1.5, .0006); t = rng.normal(1, .16, (14, 5))[row, col]; layer(slope(blur(h, .8), 1), np.where(m > .5, t * (1 + noise(1.2, .07)), 1.35), .9 + 0 * h, m)
# 9 cedar slats: 14 a metre, lying flat, dark gaps
_, c1, _ = grain('WoodSiding008', 1.); r = V * 14; row = np.floor(r).astype(int) % 14; g = r % 1; m = np.clip((np.minimum(g, 1 - g) - .07) / .04, 0, 1); long = blur(rng.standard_normal((S, S)), (0.7, 26)); long /= long.std(); t = rng.normal(1, .14, 14)[row]; layer(slope(blur(m * .018, .8), 1) * .8, np.where(m > .5, t * (1 + long * .09), .16), .72 + 0 * m, m)
# 10 cedar shakes
h, tone, sh = shingles(6, 9, 'flat', .010, .06); g = blur(rng.standard_normal((S, S)), (14, .8)); g /= g.std(); layer(slope(blur(h, .7), 1) + slope(g * .0005, 1), tone * (1 + g * .06) * (1 - .55 * np.exp(-(sh / .06) ** 2)), .85 + 0 * h)
# 11 fibre-cement panels, 2 m tile: joints every metre up, two metres along
d = np.minimum(np.abs((V * 2 + .5) % 1 - .5) / 1, np.abs((U + .5) % 1 - .5) * 2); m = np.clip((d - .006) / .004, 0, 1); a, c1, r1 = grain('Concrete034', 1.); p = rng.normal(1, .03, 2)[np.floor(V * 2).astype(int) % 2]; layer(slope(blur(m * .008, .7), 2) + a * .15, np.where(m > .5, p * (1 + (c1 - 1) * .25), .25), .55 + 0 * m, m)
N = len(L); one = np.zeros((S * N, S, 3), np.uint8); two = np.zeros((S * N, S, 3), np.uint8); q = lambda a: np.clip(a * 255 + .5, 0, 255).astype(np.uint8)
for i, (n, l, r, h) in enumerate(L):
    l = l / l.mean() if i not in (6, 8, 9, 11) else l; s = slice(i * S, (i + 1) * S); one[s, :, 0], one[s, :, 1], one[s, :, 2] = q(n[..., 0] * .5 + .5), q(n[..., 1] * .5 + .5), 128; two[s, :, 0], two[s, :, 1], two[s, :, 2] = q(l * .5), q(r), q(h)
os.makedirs(OUT, exist_ok=True)
for name, a, qy in (('skin', one, 90), ('skin2', two, 84)):
    f = tempfile.mktemp('.png'); Image.fromarray(a).save(f); subprocess.run(['cwebp', '-quiet', '-q', str(qy), '-sharp_yuv', f, '-o', f'{OUT}/{name}.webp'], check=True); os.remove(f); print(name, os.path.getsize(f'{OUT}/{name}.webp') // 1024, 'KB', a.shape)
Image.fromarray(np.concatenate([one, two], 1)).save('shots/houses/skin.png')
