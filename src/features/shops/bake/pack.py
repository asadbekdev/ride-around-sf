""".venv/bin/python src/features/shops/bake/pack.py <rooms folder> <art folder> <ambientCG folder>: packs all pictures of the shops into strips of equal layers in public/shops/. With the rooms folder alone only the rooms."""
import sys, subprocess, tempfile, os; import numpy as np; from PIL import Image
rooms, art, tex = (sys.argv[1:] + ['', ''])[:3]; OUT = 'public/shops'; os.makedirs(OUT, exist_ok=True)
ROOMS = 'cafe restaurant chinese taqueria bar grocery clothes beauty laundry bakery office bookshop goods gallery pharmacy hotel bikes florist herbs gym phones super lobby lunch clinic cleaner studio sofas'.split()
def save(im, name, q, aq=90, lossless=False): t = tempfile.mktemp('.png'); im.save(t); subprocess.run(['cwebp', '-quiet', '-m', '6', '-sharp_yuv', '-q', str(q), '-alpha_q', str(aq), t, '-o', f'{OUT}/{name}.webp'], check=True); os.remove(t); print(name, im.size, os.path.getsize(f'{OUT}/{name}.webp') // 1024, 'KB')
def strip(ims, w, h, mode='RGBA'): s = Image.new(mode, (w, h * len(ims))); [s.paste(i, (0, k * h)) for k, i in enumerate(ims)]; return s
def small(im, w, h):    # shrink without dark fringes: colour is spread under the see-through parts first
    a = np.asarray(im.convert('RGBA')).astype(np.float32) / 255; p = a.copy(); p[..., :3] *= a[..., 3:]; q = np.stack([np.asarray(Image.fromarray(p[..., k]).resize((w, h), Image.BOX)) for k in range(4)], -1); al = q[..., 3:]; c = np.where(al > .02, q[..., :3] / np.maximum(al, .02), 0)
    if al.min() < .5:
        f, m = c * (al > .3), (al > .3).astype(np.float32)
        for _ in range(24): g = lambda v: (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1)) ; nf, nm = g(f), g(m); f = np.where(m > 0, f, nf / np.maximum(nm, 1e-6)); m = np.maximum(m, (nm > 0).astype(np.float32))
        c = np.where(al > .3, c, f)
    return Image.fromarray((np.clip(np.concatenate([c, al], -1), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
def im(n, p):
    i = Image.open(f'{rooms}/{n}_{p}.png')
    if (n, p) != ('restaurant', 'back'): return i
    a = np.asarray(i.convert('RGB')).astype(np.float32); h, w, _ = a.shape; y0, y1, x0, x1 = (np.array([.232, .6, .358, .642]) * [h, h, w, w]).astype(int); q = a[y0:y1, x0:x1]; H, W, _ = q.shape; Y, X = np.mgrid[0:H, 0:W]; v, u = Y / H, X / W    # the lamp behind the kitchen hatch burnt it out: a kitchen instead
    k = np.array([196, 176, 142.]) * (1.05 - .35 * v)[..., None]; k[(v * 9 % 1 < .06) | ((u * 16 + (np.floor(v * 9) % 2) * .5) % 1 < .03)] *= .86; k[(v > .02) & (abs(u - .5) < .24 + v * .3) & (v < .2)] = [122, 122, 118]; k[(v > .62) & (v < .66)] = [96, 92, 86]
    for n2 in range(9): m = ((u - .1 - n2 * .1) / .034) ** 2 + ((v - .57) / .06) ** 2 < 1; k[m & (v < .62)] = [[222, 214, 198], [168, 70, 48], [64, 92, 84]][n2 % 3]
    k[(v > .8)] = [150, 146, 138]; t = np.clip((q.min(-1) - 150) / 60, 0, 1)[..., None]; a[y0:y1, x0:x1] = q * (1 - t) + k * t; return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert('RGBA')
save(strip([small(im(n, 'back'), 512, 256).convert('RGB') for n in ROOMS], 512, 256, 'RGB'), 'backs', 78); save(strip([small(im(n, 'mid'), 512, 256) for n in ROOMS], 512, 256), 'mids', 76, 70); save(strip([small(im(n, 'near'), 512, 128) for n in ROOMS], 512, 128), 'nears', 80, 75)
if not art: sys.exit()
d = small(Image.open(f'{rooms}/doors.png'), 1024, 1024); doors = [d.crop((x, y, x + 512, y + 512)) for y in (512, 0) for x in (0, 512)]
pics = doors + [Image.open(f'{art}/{n}.png').convert('RGBA') for n in 'sun bird lily cards trip koi posters'.split()] + [small(Image.open(f'{rooms}/produce.png'), 512, 512)] if os.path.exists(f'{rooms}/produce.png') else doors + [Image.open(f'{art}/{n}.png').convert('RGBA') for n in 'sun bird lily cards trip koi posters posters'.split()]
save(strip(pics, 512, 512), 'pics', 80, 80)
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4); srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055); rng = np.random.default_rng(3)
def noise(n, seed=0):
    r = np.random.default_rng(seed); a = r.normal(size=(n, n)); a = np.concatenate([a, a[:1]], 0); a = np.concatenate([a, a[:, :1]], 1); y = np.linspace(0, n, 512, endpoint=False); i = y.astype(int); f = y - i; f = f * f * (3 - 2 * f); r0 = a[i][:, i] * (1 - f)[None] + a[i][:, i + 1] * f[None]; r1 = a[i + 1][:, i] * (1 - f)[None] + a[i + 1][:, i + 1] * f[None]; return r0 * (1 - f)[:, None] + r1 * f[:, None]
def skin(name, gain=1.):
    p = f'{tex}/{name}/{name}_1K-JPG_'; g = lambda k, m='RGB': np.asarray(Image.open(p + k + '.jpg').convert(m).resize((512, 512), Image.LANCZOS)).astype(np.float32) / 255; c = lin(g('Color')); 
    if os.path.exists(p + 'AmbientOcclusion.jpg'): c = c * (.4 + .6 * g('AmbientOcclusion', 'L')[..., None])
    c = c / c.reshape(-1, 3).mean(0); c = 1 + (c - 1) * gain; n = g('NormalGL'); return c, np.dstack([n[..., 0], n[..., 1], g('Roughness', 'L')])
def flat(h, c, rough, k=6.): dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; l = np.sqrt(dx * dx + dy * dy + 1); return np.repeat(c[..., None], 3, 2), np.dstack([.5 - dx / l / 2, .5 + dy / l / 2, np.broadcast_to(rough, h.shape)])
y = np.arange(512) / 512 * 12 % 1; prof = np.sin(np.pi * np.clip(y / .86, 0, 1)) ** .55; slat = np.repeat(prof[:, None], 512, 1); dirt = noise(5, 1) * .5 + noise(23, 2) * .3 + noise(90, 3) * .2
shutter = flat(slat * 6, (.55 + .5 * np.repeat(np.clip(prof * 1.1, 0, 1)[:, None], 512, 1)) * (1 + dirt * .07), .5, .5)
folds = noise(3, 5) * .6 + noise(8, 6) * .3; weave = rng.normal(size=(512, 512)); canvas = flat(folds * 5 + weave * .25, 1 + dirt * .05 + weave * .02 + noise(14, 9) * .025, .92, .5)
L = [skin('PaintedPlaster017', 1.6), skin('PaintedWood009C', .75), skin('WoodFloor064', 1.1), skin('Tiles010', 1.1), skin('Tiles036', 1.2), skin('Tiles071', 1.), shutter, canvas, skin('Terrazzo005', .8), skin('Marble006', .25)]
save(strip([Image.fromarray((np.clip(srgb(np.clip(c / 2, 0, 1)), 0, 1) * 255 + .5).astype(np.uint8)) for c, _ in L], 512, 512, 'RGB'), 'skins', 80); save(strip([Image.fromarray((np.clip(n, 0, 1) * 255 + .5).astype(np.uint8)) for _, n in L], 512, 512, 'RGB'), 'skins_n', 82)
