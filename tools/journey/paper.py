"""The paper under the map: land, parks, sand and water with the hills shaded, 8 m a pixel -> public/journey/paper.webp
.venv/bin/python tools/journey/paper.py   (run it again after the pipeline)"""
import os, sys, glob, subprocess
import numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pipeline'))
from common import OUT, ROOT, I0, I1, J0, J1, unpack
W, D = (I1 - I0) * 64, (J1 - J0) * 64; cell = np.full((D, W), 10, np.uint8); H = np.zeros((D, W), np.float32)
for f in glob.glob(os.path.join(OUT, 'tiles', '*.bin')):
    i, j = map(int, os.path.basename(f)[:-4].split('_')); _, a = unpack(f); r, c = (j - J0) * 64, (i - I0) * 64
    cell[r:r+64, c:c+64] = a['cell'].reshape(64, 64); d = a['h'].reshape(67, 67).astype(np.int64); d[:, 0] = np.cumsum(d[:, 0]); H[r:r+64, c:c+64] = np.cumsum(d, 1)[1:65, 1:65] / 100
# ground.png knows what the middle of a mixed cell is, at half the detail
g = np.asarray(Image.open(os.path.join(OUT, 'ground.png'))).repeat(2, 0).repeat(2, 1); mix = cell == 255; cell[mix] = g[mix]; cell[cell == 255] = 10
hexa = lambda s: np.array([int(s[k:k+2], 16) for k in (0, 2, 4)], np.float32)
LAND, BLOCK, PARK, WOOD, SAND, SEA, DEEP = map(hexa, ('f0e7d6', 'eadfcb', 'c3cf9f', 'a9bd8b', 'ecd7a6', 'a9c6c9', '8fb3ba'))
wood, green, sand, sea = cell == 6, np.isin(cell, (3, 4, 7)), cell == 5, cell == 10
soft = lambda m, s: nd.gaussian_filter(m.astype(np.float32), s)[..., None]
img = np.broadcast_to(LAND, (D, W, 3)).copy(); img += (BLOCK - LAND) * soft(cell == 2, 1.2)
# small gardens between houses are not parks: keep patches of green over half a hectare
def big(m, n): l, k = nd.label(m); s = np.bincount(l.ravel()); s[0] = 0; return (s >= n)[l]
green = big(nd.binary_opening(green | wood, iterations=1), 320)
for m, c, s in ((green, PARK, .9), (green & (nd.uniform_filter(wood.astype(np.float32), 5) > .45), WOOD, 2.2), (sand, SAND, .9)): k = soft(m, s); img = img * (1 - k) + c * k
# hills: light from the north-west, a little from the west
h = nd.gaussian_filter(H, 2.2); gy, gx = np.gradient(h, 4.0); z = 2.6; n = np.sqrt((gx * z) ** 2 + (gy * z) ** 2 + 1); s = (.55 * (gx * z + gy * z + 1.25) + .45 * (gx * z + 1)) / n
flat = (.55 * 1.25 + .45); s = np.clip(s / flat, .2, 1.8); k = np.where(s < 1, (1 - s) * .62, 0)[..., None]; img = img * (1 - k) + hexa('5d5a63') * k; k = np.where(s > 1, (s - 1) * .55, 0)[..., None]; img = img * (1 - k) + hexa('fffaf0') * k
# water: paler along the shore, with the thin lines old charts have
real = big(sea, 200); d = nd.distance_transform_edt(real) * 4; w = SEA + (DEEP - SEA) * np.clip(d / 900, 0, 1)[..., None] ** .6
for at, a in ((22, .5), (52, .34), (92, .22), (146, .13)): w += (hexa('f7f3e6') - w) * (a * np.exp(-((d - at) / 6.5) ** 2))[..., None]
k = nd.gaussian_filter(real.astype(np.float32), .8)[..., None]; img = img * (1 - k) + w * k
rng = np.random.default_rng(3); img += nd.gaussian_filter(rng.normal(0, 1, (D, W)), 1.1)[..., None] * 3.2     # a little tooth, like paper
out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W // 2, D // 2), Image.BOX); t = os.path.join(ROOT, 'shots', 'journey', 'paper.png'); os.makedirs(os.path.dirname(t), exist_ok=True); out.save(t)
subprocess.run(['cwebp', '-quiet', '-q', '78', '-m', '6', t, '-o', os.path.join(ROOT, 'public', 'journey', 'paper.webp')], check=True); print(out.size, os.path.getsize(os.path.join(ROOT, 'public', 'journey', 'paper.webp')) / 1e3, 'kB')
