"""The words on the driverless taxis as outlines: traces the two logos (raw/ref/*/..., both in the public domain as plain lettering, trademarks all the same) once -> letters.json, so that atlas, bodies and app tiles need no other file.
letters.json: word -> [outline, hole, hole ..] per letter or stroke; 0..1 wide, y down, and `tall`, the height in the same measure."""
import json, os, numpy as np; from PIL import Image; from scipy import ndimage as nd
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..', '..')
def simple(p, e):
    """Douglas-Peucker on an open line."""
    if len(p) < 3: return p
    a, b = p[0], p[-1]; d = b - a; l = np.hypot(*d); q = np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / l if l > 1e-9 else np.hypot(*(p - a).T); k = int(q.argmax())
    return np.array([a, b]) if q[k] < e else np.concatenate([simple(p[:k + 1], e)[:-1], simple(p[k:], e)])
def rings(m):
    """Borders of a mask along the pixel edges, each closed, ink on the right hand."""
    m = np.pad(m, 1); E = {}
    for (dy, dx), (a, b) in {(0, -1): ((1, 0), (0, 0)), (-1, 0): ((0, 0), (0, 1)), (0, 1): ((0, 1), (1, 1)), (1, 0): ((1, 1), (1, 0))}.items():
        for y, x in np.argwhere(m & ~np.roll(m, (-dy, -dx), (0, 1))): E.setdefault((y + a[0], x + a[1]), []).append((y + b[0], x + b[1]))
    out = []
    while E:
        s = next(iter(E)); p = [s]; c = s
        while True:
            n = E[c].pop(); E[c] or E.pop(c); c = n
            if c == s: break
            p.append(c)
        out.append(np.array(p, float)[:, ::-1] - 1)
    return out
def soft(p, n=5):
    """Takes the steps of the pixels out of a closed line."""
    k = np.ones(n) / n; return np.stack([np.convolve(np.concatenate([p[-n:, i], p[:, i], p[:n, i]]), k, 'same')[n:-n] for i in (0, 1)], 1)
def trace(png, wide, least, e):
    im = Image.open(png).convert('RGBA'); a = np.asarray(im)[..., 3] / 255 * (1 - np.asarray(im.convert('L')) / 255); s = wide / im.width; a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((wide, round(im.height * s)), Image.LANCZOS)) > 110
    a = nd.binary_opening(nd.binary_closing(a, iterations=1)); lab, n = nd.label(a); size = nd.sum(a, lab, range(1, n + 1)); a = np.isin(lab, [k + 1 for k in range(n) if size[k] > least]); ys, xs = np.nonzero(a); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; lab, n = nd.label(a); W = a.shape[1]; out = []
    for k in range(1, n + 1):
        r = [soft(p) for p in rings(lab == k) if len(p) > 24]; r.sort(key=lambda p: -np.ptp(p[:, 0]) * np.ptp(p[:, 1])); out.append([[[round(float(x) / W, 4), round(float(y) / W, 4)] for x, y in (lambda i: np.concatenate([simple(np.roll(p, -i, 0)[:len(p) // 2 + 1], e), simple(np.roll(p, -i, 0)[len(p) // 2:], e)[1:]]))(int(p[:, 0].argmin()))] for p in r])
    return dict(tall=round(a.shape[0] / W, 4), letters=sorted(out, key=lambda l: min(p[0] for p in l[0])))
L = dict(cybercab=trace(f'{R}/raw/ref/cybercab/Tesla_Cybercab_logo.png', 1200, 90, 1.7), zoox=trace(f'{R}/raw/ref/zoox/Zoox_logo.png', 900, 90, .8))
json.dump(L, open(f'{H}/letters.json', 'w'), separators=(',', ':')); print({k: (v['tall'], len(v['letters']), sum(len(r) for l in v['letters'] for r in l)) for k, v in L.items()}, os.path.getsize(f'{H}/letters.json'))
