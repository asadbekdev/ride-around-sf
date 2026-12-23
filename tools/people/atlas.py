"""Step 2: one picture for all figures. .venv/bin/python tools/people/atlas.py <work folder>
Each person has a 1024 x 640 cell: body 640, head 384, hair cards 384 x 256. Clothes and hair are stored as *ratios to their own mean colour* (times GREY), and the mask says
where the shader multiplies by top / trousers / hair colour: with the mean colour the texture comes out as it was, with another one the garment is dyed."""
import sys, os, glob, json, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
W = sys.argv[1]; GREY = .40; CW, CH = 1024, 640
WHO = 'Female_Adult_04 Female_Adult_05 Female_Adult_07 Female_Adult_09 Female_Adult_14 Business_Female_01 Business_Female_02 Sports_Female_02 Male_Adult_03 Male_Adult_04 Male_Adult_05 Male_Adult_07 Male_Adult_10 Male_Adult_12 Male_Adult_18 Male_Adult_20 Delivery_Male_01 Wood_Male_01 Female_Child_01 Female_Child_02 Male_Child_01 Male_Child_02 Male_Adult_14 Business_Male_07 Female_Adult_13 Female_Adult_06'.split()
ROWS = 7; cell = lambda i: (lambda i: (i % 4 * CW, i // 4 * CH))(i if i < 18 else i + 2)       # animals and things have the two cells after the first 18
CHILD = {'Female_Child_01': 1 / .82, 'Female_Child_02': 1 / .82, 'Male_Child_01': 1 / .79, 'Male_Child_02': 1 / .79}       # their skeletons are the grown-ups' made smaller: made as large, they can use the same movements
VEIL = ('Female_Child_02', 'Female_Adult_06')       # a scarf round the head: its colour takes the place of the hair's
SPOT = {'body': (0, 0, 640, 640), 'head': (640, 0, 384, 384), 'opacity': (640, 384, 384, 256)}
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
def lab(c):
    l = lin(c); X = l @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / np.array([.9505, 1, 1.089]); f = np.where(X > .008856, np.cbrt(X), 7.787 * X + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def raster(d, m, w, h):       # per texel: which triangle, and where on the body
    ix = np.full((h, w), -1, 'i4'); pos = np.zeros((h, w, 3), 'f4')
    for t in np.nonzero(d['mat'] == m)[0]:
        uv = d['uv'][t] % 1.0000001 * [w, h]; uv[:, 1] = h - uv[:, 1]; x0, y0 = np.floor(uv.min(0) - 1).astype(int).clip(0); x1, y1 = np.ceil(uv.max(0) + 1).astype(int); x1 = min(x1, w); y1 = min(y1, h)
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); a, b, c = uv; D = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(D) < 1e-6: continue
        v = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / D; u = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / D; e = -.03; ok = (v >= e) & (u >= e) & (u + v <= 1 - e); ix[y0:y1, x0:x1][ok] = t; P = d['co'][d['tri'][t]]; pos[y0:y1, x0:x1][ok] = (P[0] + v[..., None] * (P[1] - P[0]) + u[..., None] * (P[2] - P[0]))[ok]
    return ix, pos
def islands(d, m):       # triangles joined in the picture
    T = np.nonzero(d['mat'] == m)[0]; key = {}; par = {t: t for t in T}
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in T:
        for k in range(3): q = (int(d['tri'][t][k]),) + tuple(np.round(d['uv'][t][k] * 2048).astype(int)); par[f(t)] = f(key.setdefault(q, t))
    return {t: f(t) for t in T}
def load(p, w, h): return np.asarray(Image.open(p).convert('RGBA').resize((w, h), Image.LANCZOS)).astype('f4') / 255
def fill(img, ok, reach=1e9): i = nd.distance_transform_edt(~ok, return_indices=True)[1]; return img[i[0], i[1]]
def person(name, dbg):
    f = np.load(f'{W}/lod/{name}_0.npz'); d = {k: f[k] for k in f.files}; d['co'] = d['co'] * CHILD.get(name, 1); B = list(d['bones']); mats = [m.split('_')[-1].split('.')[0] for m in d['mats']]; src = glob.glob(f'{W}/rb/src/*/{name}/Textures')[0]
    col = np.zeros((CH, CW, 4), 'f4'); col[..., 3] = 1; nor = np.zeros((CH, CW, 2), 'f4') + .5; msk = np.zeros((CH, CW, 3), 'f4'); own = {}; dom = d['bi'][:, 0][d['tri']]; bn = np.array([(B[q] if q >= 0 else '') for q in range(-1, len(B))])
    cls = np.zeros(len(d['tri']), 'i1')       # 1 hand 2 foot 3 arm 4 body 5 leg 6 head
    for t in range(len(cls)):
        b = [B[q] for q in dom[t]]; s = b[0]; cls[t] = 1 if any('Finger' in q or 'Hand' in q for q in b) else 2 if 'Foot' in s or 'Toe' in s else 3 if 'Arm' in s or 'Forearm' in s else 5 if 'Thigh' in s or 'Calf' in s else 4 if 'Spine' in s or 'Clav' in s or 'Pelvis' in s else 6
    img = {}; geo = {}
    for k, m in enumerate(mats):
        if m not in SPOT: continue       # spectacles
        x, y, w, h = SPOT[m]; img[m] = load(sorted(glob.glob(f'{src}/*_{m}_color.*'))[0], w, h); geo[m] = raster(d, k, w, h)
        n = sorted(glob.glob(f'{src}/*_{m}_normal.*')); ok = geo[m][0] >= 0; N = load(n[0], w, h) if n else None
        if m != 'opacity': img[m] = fill(img[m], nd.binary_erosion(ok) if 0 else ok); N = fill(N, ok)
        col[y:y + h, x:x + w] = img[m]
        if m != 'opacity': col[y:y + h, x:x + w, 3] = 1
        if N is not None: nor[y:y + h, x:x + w] = N[..., :2]
    mend(name, img, nor, geo, src, cls); [col.__setitem__((slice(SPOT[m][1], SPOT[m][1] + SPOT[m][3]), slice(SPOT[m][0], SPOT[m][0] + SPOT[m][2]), slice(0, 3)), img[m][..., :3]) for m in ('body', 'head')]
    hx, hy = SPOT['head'][:2]; ix, pos = geo['head']; L = lab(img['head'][..., :3]); hc = pos[(ix >= 0) & (pos[..., 1] > 1.5)]; top = hc[:, 1].max(); mid = np.median(hc[:, 2]); facey = top - .16
    cheek = (ix >= 0) & (np.abs(np.abs(pos[..., 0]) - .035) < .012) & (np.abs(pos[..., 1] - (top - .145)) < .02) & (pos[..., 2] > mid + .03); skin = np.median(L[cheek], 0) if cheek.sum() > 9 else np.median(L[190:215, 180:204].reshape(-1, 3), 0); own['skin'] = srgb(np.median(lin(img['head'][..., :3])[cheek], 0)).tolist() if cheek.sum() > 9 else [.6, .45, .35]
    # hair: unlike the skin; blond hair by where it grows
    dist = np.sqrt(((L - skin) * [.55, 1, 1]) ** 2 @ np.ones(3)); front = step(mid + .02, mid + .05, pos[..., 2]) * step(.085, .07, np.abs(pos[..., 0])) * step(top - .035, top - .06, pos[..., 1]); lo = {'Female_Adult_04': (7, 13), 'Business_Female_02': (7, 13), 'Male_Adult_03': (7, 14), 'Female_Adult_14': (9, 16), 'Female_Child_01': (7, 13), 'Female_Adult_13': (7, 13)}.get(name, (13, 22)); hair = step(*lo, dist) * (ix >= 0) * (pos[..., 1] > top - .42)
    beard = name in ('Male_Adult_04', 'Male_Adult_05', 'Delivery_Male_01', 'Wood_Male_01'); low = step(top - .165, top - .18, pos[..., 1]); hair *= 1 - front * (1 - low * beard); hair *= (ix < 0) | (pos[..., 1] > top - .27) | (np.abs(L[..., 1] - skin[1]) > 6) ; eye = np.zeros_like(hair); Y, X = np.mgrid[0:384, 0:384] / 384; eye[(X < .36) & (Y > .66)] = 1; hair[(eye > 0) & (name != 'Wood_Male_01')] = 0
    hat = name in ('Delivery_Male_01', 'Wood_Male_01', 'Male_Adult_18')
    if name in ('Male_Adult_18', 'Business_Male_07', 'Male_Child_02', 'Male_Child_01'): hair[:] = 0
    if name in VEIL: isl = islands(d, mats.index('head')); rt = np.zeros(len(cls) + 1, 'i4') - 1; [rt.__setitem__(t, r) for t, r in isl.items()]; I = rt[ix]; face = np.bincount(I[105:150, 180:204][I[105:150, 180:204] >= 0]).argmax(); hair = (I >= 0) & (I != face) | (ix < 0) & ~nd.binary_dilation(I == face, iterations=4); hair = hair.astype('f4'); hair[(X < .175) & (Y > .60) | (X < .36) & (Y > .855)] = 0
    hm = nd.gaussian_filter(hair, .7); M = np.zeros((384, 384, 3), 'f4')
    if hat and name != 'Male_Adult_18':       # cap and beanie take the colour of the trousers slot... no: their own, so leave them as painted
        capm = (pos[..., 1] > top - (.115 if name[0] == 'D' else .10)) & (ix >= 0) if name[0] == 'D' else (Y < .33) & ((X < .34) | (X > .66)) | (Y > .7) & (X > .2); hm = hm * ~nd.binary_dilation(capm, iterations=2)
    M[..., 2] = hm; msk[hy:hy + 384, hx:hx + 384] = M
    if 'opacity' in mats:
        ox, oy, ow, oh = SPOT['opacity']; oi, _ = geo['opacity']; lash = np.array([any('Eye' in B[q] for q in dom[t]) for t in range(len(cls))]); O = (oi >= 0) & ~lash[np.maximum(oi, 0)]; O = nd.binary_dilation(O, iterations=2) & ~nd.binary_dilation((oi >= 0) & lash[np.maximum(oi, 0)], iterations=1); msk[oy:oy + oh, ox:ox + ow, 2] = O
    # clothes: by the island each triangle is part of
    ix, pos = geo['body']; k = mats.index('body'); isl = islands(d, k); L = lab(img['body'][..., :3]); area = {}; kind = {}
    for t, r in isl.items(): area.setdefault(r, []).append(cls[t])
    for r, l in area.items(): c = np.bincount(l, minlength=7); kind[r] = 'hand' if c[1] > .5 * len(l) else 'shoe' if c[2] > .45 * len(l) else 'leg' if c[5] > .5 * len(l) and not (name in VEIL and .3 < np.mean([d['uv'][t][:, 0].mean() for t in isl if isl[t] == r]) < .7) else 'top'
    lut = np.zeros(len(cls) + 1, 'i4')
    for t, r in isl.items(): lut[t] = {'hand': 1, 'shoe': 2, 'leg': 3, 'top': 4}[kind[r]] if name != 'Male_Adult_14' or not (abs(d['uv'][t][:, 0].mean() - .5) > .18 and d['uv'][t][:, 1].mean() > .56) else 3
    K = np.where(ix >= 0, lut[ix], 0); K = fill(K, ix >= 0); sk = step(16, 9, np.sqrt(((L - skin) * [.35, 1.3, 1.3]) ** 2 @ np.ones(3))) * (L[..., 1] > 6)
    for slot, c in ((0, 4), (1, 3)):
        a = K == c; own_px = a & (sk < .5) & (ix >= 0)
        if own_px.sum() < 500: continue
        med = np.median(L[own_px], 0) if name not in ('Male_Adult_05', 'Female_Child_01') or slot else np.median(L[100:200, 260:380].reshape(-1, 3), 0)
        if slot == 0:       # the biggest colour of the garment; other colours (shirt under the jacket, lining) stay
            for _ in range(5): D = np.sqrt((((L - med) * [.5, 1, 1]) ** 2).sum(-1)); med = np.median(L[own_px & (D < 22)], 0)
            tol = {'Delivery_Male_01': (900, 999), 'Male_Adult_10': (24, 34), 'Male_Adult_12': (900, 999), 'Business_Female_01': (30, 44), 'Male_Adult_05': (15, 24), 'Female_Adult_05': (26, 40), 'Male_Adult_04': (15, 23)}.get(name, (18, 28)); g = step(tol[1], tol[0], D)
        else: g = np.ones_like(sk) * step(60, 40, np.abs(L[..., 0] - med[0]) * .5)
        g = nd.gaussian_filter((g * (1 - sk * (slot == 0)) * a).astype('f4'), .6); msk[:640, :640, slot] = g
    if name == 'Male_Child_02': msk[:640, :640, 0] = K == 4
    if name in CHILD and name not in VEIL:       # strong colours: only light and shade are kept, or the dye would come out blotched
        l = lin(img['body'][..., :3]) @ np.array([.3, .59, .11]); g = msk[:640, :640, 0]; on = (g > .7) & (sk < .5 if name != 'Male_Child_02' else np.abs(ix * 0 + 1) > 0) & (ix >= 0); c = np.maximum(lin(img['body'][..., :3])[on].mean(0), .014) if name != 'Male_Child_02' else np.full(3, .36); q = np.clip(l / l[on].mean(), .3, 1.8)[..., None] * c; img['body'][..., :3] = srgb(lin(img['body'][..., :3]) * (1 - g[..., None]) + q * g[..., None]).clip(0, 1); col[:640, :640, :3] = img['body'][..., :3]
    if name in ('Sports_Female_02', 'Female_Adult_13', 'Male_Child_02'):      # December: long sleeves over the bare arms
        P = fill(pos, ix >= 0); arm = (K == 4) & ((sk > .1) | (np.abs(P[..., 0]) > .16)) & (P[..., 1] < 1.44) & (np.abs(P[..., 0]) < .53); arm = nd.binary_closing(arm, iterations=2) & (K == 4); rng = np.random.default_rng(1); z = nd.gaussian_filter(rng.normal(size=(640, 640)), (3, 14)); z /= z.std(); z2 = nd.gaussian_filter(rng.normal(size=(640, 640)), 1); z2 /= z2.std(); s = np.clip(.36 + .035 * z + .012 * z2, .1, .6)
        
        if name == 'Male_Child_02': n3 = noise(640, 640, 5, 21); s = np.where(K == 3, np.clip(.36 + .022 * n3 + .012 * z2, .1, .6), s); z = np.where(K == 3, n3 * .5, z); far = (np.abs(P[..., 0]) > .15) & (np.abs(P[..., 0]) < .548) & (P[..., 1] > .75) & (P[..., 1] < 1.5) & (K != 3) & (K != 2); K = np.where(far, 4, K); msk[:640, :640, 0] = K == 4; arm |= far; arm |= K == 3; sk[K == 3] = 0; shoe = K == 2; col[:640, :640, :3][shoe] = srgb(np.array([.030, .032, .036]) * (1 + .15 * z2[..., None])).clip(0, 1)[shoe]
        col[:640, :640][arm] = np.concatenate([srgb(s)[arm][:, None].repeat(3, 1), np.ones((arm.sum(), 1))], 1); gy, gx = np.gradient(z); nor[:640, :640][arm] = np.stack([.5 - gx * 1.2, .5 + gy * 1.2], -1).clip(.2, .8)[arm]; msk[:640, :640, 0][arm & (K == 4)] = 1; msk[:640, :640, 1][arm & (K == 3)] = 1; img['body'] = col[:640, :640].copy()
    C = lin(col[..., :3])
    for s, n in enumerate(('top', 'bottom', 'hair')):
        m = msk[..., s] * (col[..., 3] if n == 'hair' else 1)
        if m.sum() < 400: own[n] = [GREY] * 3; msk[..., s] = 0; continue
        mean = (C * m[..., None]).sum((0, 1)) / m.sum(); mean = np.maximum(mean, .012); on = m > .8; hi = np.percentile(C[on].max(-1) / mean.max(), 99) if on.sum() > 50 else 1; k = max(1., hi * GREY); own[n] = (mean * k).tolist(); own[n + '_gain'] = k; q = msk[..., s:s + 1]; C = C / (1 - q + q * mean * k / GREY)
    col[..., :3] = srgb(np.clip(C, 0, 1)); return col, nor, msk, own
def mend(name, img, nor, geo, src, cls):       # prints and numbers painted out; an older face
    b = img['body']; ix = geo['body'][0]; Y, X = np.mgrid[0:640, 0:640] / 640
    box = {'Male_Child_02': (.38, .62, .55, .82), 'Male_Child_01': (.42, .58, .53, .70), 'Female_Child_01': (.55, .625, .70, .765)}.get(name)
    if box:
        q = (X > box[0]) & (X < box[1]) & (Y > box[2]) & (Y < box[3]); L = lab(b[..., :3]); ring = nd.binary_dilation(q, iterations=14) & ~q; med = np.median(L[ring], 0); bad = q & (np.sqrt((((L - med) * [.6, 1, 1]) ** 2).sum(-1)) > 9); bad = nd.binary_dilation(bad, iterations=5) & (ix >= 0)
        v = fill(b, ~bad); v = nd.gaussian_filter(v, (5, 5, 0)); rng = np.random.default_rng(4); n = nd.gaussian_filter(rng.normal(size=(640, 640)), .8); n /= n.std(); b[..., :3] = np.where(bad[..., None], np.clip(v[..., :3] * (1 + .02 * n[..., None]), 0, 1), b[..., :3])
    if name == 'Female_Adult_13':       # the lines of an older face, taken from the older man's (all faces are laid out alike)
        o = load(glob.glob(f'{W}/rb/src/*/Business_Male_07/Textures/*_head_color.png')[0], 384, 384)[..., :3].mean(-1); l = np.log(np.maximum(o, .02)); hi = nd.gaussian_filter(l, .7) - nd.gaussian_filter(l, 9); U, V_ = np.meshgrid(np.arange(384) / 384, np.arange(384) / 384); face = np.exp(-(((U - .5) / .17) ** 2 + ((V_ - .33) / .17) ** 2) ** 2) * (1 - .8 * np.exp(-(((np.abs(U - .5) - .065) / .035) ** 2 + ((V_ - .29) / .018) ** 2))) * (1 - .8 * np.exp(-(((U - .5) / .05) ** 2 + ((V_ - .435) / .02) ** 2))); h = img['head']; g = (h[..., :3].mean(-1, keepdims=True)); h[..., :3] = np.clip((h[..., :3] * .86 + g * .14) * np.exp(hi * face * 1.15)[..., None] * (1 - .05 * face[..., None]), 0, 1)
        n = load(glob.glob(f'{W}/rb/src/*/Business_Male_07/Textures/*_head_normal.png')[0], 384, 384)[..., :2]; x, y = SPOT['head'][:2]; nor[y:y + 384, x:x + 384] = nor[y:y + 384, x:x + 384] * (1 - .7 * face[..., None]) + n * .7 * face[..., None]
# ---- animals and things: the last two cells, 2048 x 640. Painted from where each texel lies on the body.
ZOO = {'beagle': (0, 0, 420, 420), 'shepherd': (420, 0, 420, 420), 'lab': (840, 0, 420, 420), 'sealion': (1260, 0, 420, 420), 'gullfly': (1680, 0, 368, 368), 'gull': (0, 420, 220, 220), 'pigeon': (220, 420, 220, 220), 'pigeonfly': (440, 420, 220, 220), 'parrot': (660, 420, 220, 220), 'eyes': (880, 420, 110, 110), 'knit': (1100, 420, 200, 200), 'cloth': (1320, 420, 200, 200), 'paper': (1540, 420, 110, 200), 'phone': (1660, 420, 60, 120), 'plain': (1740, 420, 100, 100), 'tyre': (1860, 420, 100, 100), 'lid': (1730, 526, 120, 110), 'box': (1856, 526, 100, 110), 'bits': (1960, 526, 84, 110)}
BITS = {'wood': (.42, .24, .11), 'steel': (.42, .43, .45), 'dark': (.02, .021, .023), 'white': (.68, .68, .66), 'red': (.42, .03, .03), 'blue': (.03, .10, .32), 'green': (.03, .22, .10), 'straw': (.50, .36, .13), 'soup': (.40, .17, .04), 'badge': (.72, .72, .72), 'orange': (.62, .20, .02), 'black': (.008, .008, .009)}       # swatches, 3 x 4
def noise(h, w, s, seed): z = nd.gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), s, mode='wrap'); return z / z.std()
def paint(name):
    x, y, w, h = ZOO[name]; g = {'beagle': 'Dog_Beagle_01', 'shepherd': 'Dog_GermanShepard_01', 'lab': 'Dog_GermanShepard_01'}.get(name, name); d = np.load(f'{W}/lod/{g}_0.npz'); d = {k: d[k] for k in d.files}; m = {'pigeon': 1}.get(name, 0)
    if name == 'pigeon': m = list(d['mats']).index('pigeon_2')
    if name == 'sealion': m = list(d['mats']).index('sealion_0')
    ix, P = raster(d, m, w, h); ok = ix >= 0; P = fill(P, ok); X, Y, Z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; n1, n2 = noise(h, w, 1.2, 3), noise(h, w, 6, 4); nor = np.full((h, w, 2), .5, 'f4'); mk = np.zeros((h, w, 3), 'f4')
    if name in ('beagle', 'shepherd', 'gull', 'gullfly', 'pigeon'):
        f = {'beagle': f'{W}/rb/src/Dog_Beagle_01/Textures/beagle_color.png', 'shepherd': f'{W}/rb/src/Dog_GermanShepard_01/Textures/shepherd_dog_color.png', 'gull': f'{W}/tex/gull_0.png', 'gullfly': f'{W}/tex/gullfly_0.png', 'pigeon': f'{W}/tex/pigeon_2.png'}[name]; c = lin(fill(load(f, w, h)[..., :3], ok))
        if name in ('gull', 'gullfly'): l = c.mean(-1, keepdims=True); c = np.minimum(c, .66 + .05 * n1[..., None]) * (1 + .05 * n2[..., None]); c = np.where(l < .3, c * 1.15 + .012, c)
        if name == 'pigeon': l = c @ [.3, .59, .11]; c = (l[..., None] * .62 + c * .38) * [.78, .8, .84] * .8
        if name in ('beagle', 'shepherd'):
            b = nd.gaussian_filter(load(f.replace('color', 'bump'), w, h)[..., 0], .6); gy, gx = np.gradient(b); nor = np.stack([.5 - gx * 2.5, .5 + gy * 2.5], -1).clip(.1, .9)
    elif name == 'lab':
        k = step(.25, .60, Y) ; c = np.array([.46, .33, .19]) * (1 + .10 * n1 + .10 * n2)[..., None] * (1.18 - .30 * k)[..., None]; gy, gx = np.gradient(n1); nor = np.stack([.5 - gx * .05, .5 + gy * .05], -1); r = lambda p, a: np.sqrt((X - p[0]) ** 2 + (Y - p[1]) ** 2 + (Z - p[2]) ** 2) < a
        i = P[ok]; tip = i[i[:, 2].argmax()]; R = d['rest'][list(d['bones']).index('Xtra Eye L')][:3, 3]; ey = (abs(R[0]) , R[2], -R[1]); print('nose', tip, 'eye', ey); c[r((0, tip[1] + .004, tip[2] - .008), .026)] = .018; c[r((ey[0] + .008, ey[1], ey[2] + .012), .013)] = .012; c[(X > .035) & (Y > ey[1] + .02) & (Z < ey[2])] *= [.78, .68, .56]
    elif name == 'sealion':
        belly = step(.34, .10, Y); c = np.array([.105, .066, .042]) * (1 + .16 * n1 + .10 * n2)[..., None] * (1 + .7 * belly)[..., None]; hd = (Y > .74); c[hd] *= 1.25; tip = P[ok][P[ok][:, 2].argmax()]; c[np.sqrt((X * .9) ** 2 + (Y - tip[1] - .01) ** 2 + (Z - tip[2]) ** 2) < .05] = .02; fl = X > .36; c[fl] *= .55; gy, gx = np.gradient(n1); nor = np.stack([.5 - gx * .06, .5 + gy * .06], -1)
    elif name in ('pigeonfly', 'parrot'):
        sx = {'pigeonfly': .334, 'parrot': .253}[name]; L = .17 if name == 'pigeonfly' else .143; s = X / sx; v = Z / L; wing = step(.14, .20, s)
        if name == 'pigeonfly':
            c = np.ones((h, w, 3)) * [.21, .22, .245]; neck = step(.35, .55, v) * (1 - wing); c = c * (1 - neck[..., None]) + neck[..., None] * np.array([.075, .115, .12]); trail = (.30 - .75 * np.abs(s - .35)); u = Z / L; c = np.where((wing > .5)[..., None], np.array([.40, .41, .43]), c); bar = wing * ((np.abs(u - (trail - .30)) < .045) | (np.abs(u - (trail - .13)) < .04)) * (s < .62); c[bar > .5] = .05; tips = wing * step(.62, .8, s); c = c * (1 - .72 * tips[..., None]); c[(v < -.82) & (s < .5)] = .05; c[(v > .93)] = .12
        else:
            c = np.ones((h, w, 3)) * [.055, .20, .030]; hd = (v > .50) & (s < .3); c[hd] = [.42, .03, .02]; c[(v > .86) & (s < .2)] = [.55, .46, .33]; prim = wing * step(.50, .72, s); c = c * (1 - prim[..., None]) + prim[..., None] * np.array([.03, .10, .055]); lead = wing * (v > .22) * (s < .5); c[lead > .5] = [.26, .045, .02]; c[(v < -.6) & (s < .5)] = [.09, .20, .035]
        c = c * (1 + .13 * n1 + .08 * n2)[..., None]
    if name in ('beagle', 'shepherd', 'lab', 'sealion'): mean = c[ok].mean(0); k = max(1., np.percentile((c[ok] / mean).max(-1), 98) * GREY); mk[..., 0] = 1; own = {'top': (mean * k).tolist(), 'top_gain': k}; c = c / (mean * k) * GREY
    else: own = {}
    return np.clip(c, .004, 1), nor, mk, own
def things():
    o = {}; a = np.arange(200); X, Y = np.meshgrid(a, a); rib = .5 + .5 * np.sin(X / 200 * 2 * np.pi * 34); st = .5 + .5 * np.sin(Y / 200 * 2 * np.pi * 40 + np.pi * (X * 68 // 200 % 2)); c = .30 + .14 * rib + .05 * st + .02 * noise(200, 200, 1, 9); gx = np.cos(X / 200 * 2 * np.pi * 34) * .22; o['knit'] = (c, np.stack([.5 - gx, .5 + 0 * gx], -1))
    wv = .5 + .25 * np.sin(X * np.pi / 2) + .25 * np.sin(Y * np.pi / 2); c = .36 + .05 * wv + .025 * noise(200, 200, 5, 8); c[(np.abs(X - 100) < 2) | (np.abs(Y - 60) < 2)] = .16; o['cloth'] = (c, np.full((200, 200, 2), .5)); p = .40 + .02 * noise(200, 110, 8, 5) + .008 * noise(200, 110, 1, 6); p[:12] *= .9; o['paper'] = (p, np.full((200, 110, 2), .5)); q = np.full((120, 60), .012); q[6:114, 4:56] = .02; o['phone'] = (q, None); o['plain'] = (np.full((100, 100), .40) + .01 * noise(100, 100, 2, 1), None); u = np.hypot(X[:100, :100] - 50, Y[:100, :100] - 50); t = np.where(u > 36, .03, np.where(u > 30, .30, .10)); t[(np.abs((np.arctan2(Y[:100, :100] - 50, X[:100, :100] - 50) * 6 / np.pi) % 2 - 1) < .18) & (u < 31)] = .3; o['tyre'] = (t, None)
    X, Y = np.meshgrid(np.arange(120) / 120, np.arange(110) / 110); c = np.full((110, 120), .42); u = (X * 9 + .5) % 1; slot = np.abs(u - .5) < .27 * np.sin(np.pi * np.clip((Y - .16) / .66, 0, 1)) ** .5 * (np.abs(Y - .50) > .035); c[slot] = .012; c[(Y > .90)] = .05; o['lid'] = (c, None)
    X, Y = np.meshgrid(np.arange(100) / 100, np.arange(110) / 110); c = .38 + .02 * noise(110, 100, 3, 12) + .02 * noise(110, 100, .8, 13); e = np.minimum(np.minimum(X, 1 - X), np.minimum(Y, 1 - Y)); c[(e > .05) & (e < .07)] = .16; c[e < .02] = .2; c[(np.abs(Y - .72) < .035) & (e > .07)] = .85; o['box'] = (c, None)
    c = np.zeros((110, 84, 3))
    for k, v in enumerate(BITS.values()): y, x = k // 3 * 27, k % 3 * 28; c[y:y + 27, x:x + 28] = v
    y, x = 81, 0; c[y + 1:y + 10, x + 4:x + 24] = [.03, .12, .30]; c[y + 12:y + 21, x + 4:x + 12] = [.25, .15, .10]; c[y + 13:y + 14, x + 14:x + 25] = .1; c[y + 17:y + 18, x + 14:x + 22] = .2; o['bits'] = (c, None); return o
if __name__ == '__main__':
    os.makedirs(W + '/out', exist_ok=True); H = CH * ROWS; AW = CW * 4; A = np.zeros((H, AW, 4), 'f4'); A[..., 3] = 1; N = np.zeros((H, AW, 2), 'f4') + .5; M = np.zeros((H, AW, 3), 'f4'); own = {}
    for i, n in enumerate(WHO):
        x, y = cell(i); A[y:y + CH, x:x + CW], N[y:y + CH, x:x + CW], M[y:y + CH, x:x + CW], own[n] = person(n, 1)
    BX, BY = 2 * CW, 4 * CH
    for n in ('beagle', 'shepherd', 'lab', 'sealion', 'gullfly', 'gull', 'pigeon', 'pigeonfly', 'parrot'):
        x, y, w, h = ZOO[n]; x += BX; y += BY; c, nn, mk, own[n] = paint(n); A[y:y + h, x:x + w, :3] = srgb(c); N[y:y + h, x:x + w] = nn; M[y:y + h, x:x + w] = mk
    x, y, w, h = ZOO['eyes']; A[y + BY:y + BY + h, x + BX:x + BX + w] = load(W + '/tex/pigeon_1.png', w, h)
    for n, (c, nn) in things().items():
        x, y, w, h = ZOO[n]; x += BX; y += BY; c = np.clip(c, 0, 1); A[y:y + h, x:x + w, :3] = srgb(c if c.ndim == 3 else c[..., None])
        if nn is not None: N[y:y + h, x:x + w] = nn
    np.savez(W + '/out/people_atlas.npz', A=(A.clip(0, 1) * 255 + .5).astype('u1'), N=(N.clip(0, 1) * 255 + .5).astype('u1'), M=(M.clip(0, 1) * 255 + .5).astype('u1')); json.dump(own, open(W + '/out/own.json', 'w'), default=float); a = Image.fromarray((A.clip(0, 1) * 255 + .5).astype('u1')); b = Image.new('RGB', a.size, (90, 90, 90)); b.paste(a, (0, 0), a); b.resize((2048, 2240)).save(W + '/out/atlas.jpg'); b.crop((BX, BY, BX + 2048, BY + 640)).save(W + '/out/zoo.jpg'); Image.fromarray((M[5 * CH:].clip(0, 1) * 255 + .5).astype('u1')).resize((2048, 640)).save(W + '/out/newmask.jpg'); b.crop((0, 5 * CH, AW, H)).resize((2048, 640)).save(W + '/out/new.jpg')
