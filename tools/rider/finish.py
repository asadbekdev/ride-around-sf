"""Turns the baked arrays of shots/rider/tmp into WebP in public/rider. .venv/bin/python tools/rider/finish.py [names]"""
import os, sys, subprocess, numpy as np
from PIL import Image
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); T = os.path.join(R, 'shots', 'rider', 'tmp'); O = os.path.join(R, 'public', 'rider'); os.makedirs(O, exist_ok=True)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def fill(a, mask):
    """Spread the colours into the empty parts so that small mip levels do not bleed."""
    lev = [(a * mask[..., None], mask.astype(np.float64))]
    while lev[-1][0].shape[0] > 2: c, w = lev[-1]; lev.append((c[::2, ::2] + c[1::2, ::2] + c[::2, 1::2] + c[1::2, 1::2], w[::2, ::2] + w[1::2, ::2] + w[::2, 1::2] + w[1::2, 1::2]))
    out = lev[-1][0] / np.maximum(lev[-1][1], 1e-6)[..., None]
    for c, w in lev[-2::-1]: up = np.repeat(np.repeat(out, 2, 0), 2, 1); m = np.minimum(w, 1)[..., None]; out = up * (1 - m) + c / np.maximum(w, 1e-6)[..., None] * m
    return out
def save(name, a, q): p = os.path.join(T, name + '.png'); Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p); subprocess.run(['cwebp', '-quiet', '-m', '6', '-sharp_yuv', '-q', str(q), p, '-o', os.path.join(O, name + '.webp')], check=True); print(name, f"{os.path.getsize(os.path.join(O, name + '.webp')) / 1e3:.0f} KB", a.shape)
def half(a): return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
def lin(x): return np.where(x < .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def pic(n): return np.asarray(Image.open(os.path.join(T, n + '.png')).convert('RGB'), np.float64) / 255
def blur(a, r): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float64) / 255
def cover(name, a=0, b=None, size=1024, grow=5):
    """Where triangles a..b of a mesh in rider.bin lie in its picture."""
    M, A = view.read('rider.bin'); u = A[name + '_uv'].reshape(-1, 2) / 65535 * size; u[:, 1] = size - u[:, 1]; t = A[name + '_idx'].reshape(-1, 3)[a:b]; im = Image.new('L', (size, size)); d = ImageDraw.Draw(im)
    for q in t: d.polygon([tuple(u[k]) for k in q], fill=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(grow * 2 + 1)), np.float64) / 255
def tint(lum, mid, to, power): return np.clip(np.array(to) * np.clip(lum / mid, .25, 4)[..., None] ** power, 0, .85)
def clothes():
    # gloves in tan leather, sleeves in the cloth of the jacket
    M, _ = view.read('rider.bin'); k = M['arms']['split']; c, r, n = lin(pic('arms_Image_0')), pic('arms_Image_1'), pic('arms_Image_2'); L = c.mean(2); g = blur(np.repeat(cover('arms', 0, k)[..., None], 3, 2), 14)[..., 0] > blur(np.repeat(cover('arms', k)[..., None], 3, 2), 14)[..., 0]; sl = ~g; ao = r[..., 0]
    out = tint(L, np.median(L[g]), (.235, .120, .058), .62); out = np.where(g[..., None], out, tint(L, np.median(L[sl]), CLOTH, .62)); wear = np.clip((L / np.median(L[g]) - 1.5) / 2, 0, 1)[..., None] * g[..., None]; out = out * (1 - .35 * wear) + np.array([.42, .26, .145]) * .35 * wear; out *= (.55 + .45 * np.clip(ao * 1.1, 0, 1))[..., None]
    save('arms_col', srgb(out), 86); save('arms_orm', np.stack([ao, np.where(g, np.clip(r[..., 1] * .92, .38, .95), np.clip(.55 + r[..., 1] * .42, 0, 1)), ao * 0], -1), 82); save('arms_nor', n, 88)
    # jacket: same cloth, darker ribs, the lining a quiet rust
    c, r, n = lin(pic('jacket_Image_0')), pic('jacket_Image_1'), pic('jacket_Image_2'); sat = c.max(2) - c.min(2); metal = r[..., 2] > .5; org = (c[..., 0] > .5) & (c[..., 2] < .2); olive = (c[..., 1] > c[..., 2] * 1.25) & ~metal & ~org; L = c.mean(2); m = np.median(L[olive]); out = tint(L, m, CLOTH, .8); rib = tint(L, np.median(L[~olive & ~metal & ~org]) if (~olive & ~metal & ~org).any() else m, (.045, .046, .042), .8); w = blur(np.repeat(olive[..., None], 3, 2).astype(float), 1); out = out * w + rib * (1 - w); out = np.where(org[..., None], np.array([.30, .105, .040]), out); out = np.where(metal[..., None], np.array([.50, .47, .42]) * np.clip(L / .5, .4, 1.4)[..., None], out); ao = r[..., 0]; ao = np.where(ao < .02, 1, ao); out *= (.6 + .4 * ao)[..., None]
    save('jacket_col', srgb(out), 85); save('jacket_orm', np.stack([ao, np.where(metal, .35, np.clip(.62 + .35 * r[..., 1], 0, 1)), np.where(metal, 1., 0.)], -1), 82); save('jacket_nor', n, 87)
    # jeans: washed a little lighter on the thighs and knees
    c, r, n = lin(pic('jeans_Image_0')), pic('jeans_Image_1'), pic('jeans_Image_2'); metal = r[..., 2] > .5; big = blur(srgb(c), 9); out = c * np.array([1.15, 1.22, 1.35]) * 1.25; save('jeans_col', srgb(np.clip(out, 0, .8)), 86); save('jeans_orm', np.stack([r[..., 0], np.where(metal, .45, .88), metal * 1.], -1), 80); save('jeans_nor', n, 87)
    # sneakers: the round patch, the heel label and everything else a maker would sign goes; warm charcoal canvas, cream rubber
    c, r, n = lin(pic('shoes_Image_0')), pic('shoes_Image_1'), pic('shoes_Image_2'); y, x = np.mgrid[0:1024, 0:1024]; disc = (x - 221) ** 2 + (y - 321) ** 2 < 84 ** 2
    for a in (c, r, n): clone(a, disc, x, y)
    lab = (x > 30) & (x < 162) & (y > 778) & (y < 830); c[lab] = np.median(c[800:810, 200:260], (0, 1)); r[lab] = np.median(r[800:810, 200:260], (0, 1)); n[lab] = (.5, .5, 1)
    L = c.mean(2); dark = np.clip((.10 - L) / .05, 0, 1)[..., None]; out = np.clip(c * 1.6 + np.array([.030, .031, .034]), 0, 1) * dark + c * np.array([1.02, .98, .88]) * 1.15 * (1 - dark); save('shoes_col', srgb(np.clip(out, 0, .8)), 86); save('shoes_orm', np.stack([r[..., 0], np.clip(r[..., 1] * .92, 0, 1), r[..., 2]], -1), 80); save('shoes_nor', n, 87)
CLOTH = (.150, .158, .108)
def clone(a, m, x, y):
    """Fills the mask with the plain canvas next to it, softly."""
    s = np.roll(a, (0, -190), (0, 1)); w = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float64)[..., None] / 255; w = np.where(m[..., None], np.maximum(w, .999 * m[..., None]), w); a[:] = a * (1 - w) + s * w
if __name__ == '__main__':
    from PIL import ImageFilter, ImageDraw; import view
    if sys.argv[1:] == ['clothes']: clothes(); sys.exit()
    want = sys.argv[1:] or ['scoot']
    for n in want:
        c, o, k = (np.load(os.path.join(T, f'{n}_{x}.npy')).astype(np.float64) for x in ('col', 'orm', 'nor')); m = (o[..., 1] > .001); c, o = fill(c, m), fill(o, m); k = np.where(m[..., None], k, (.5, .5, 1.)); ao = o[..., :1]; c = c * (.72 + .28 * np.clip(ao * 1.25, 0, 1)); save(n + '_col', srgb(c), 86); save(n + '_orm', half(o), 82); save(n + '_nor', k, 88)
