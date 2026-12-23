"""Pictures of the packed files without a GPU: a small software renderer (sun with shadow, sky, normal maps). .venv/bin/python tools/rider/view.py view,view [brake=1] [gas=1] [only=arms,scooter] [size=1100x850]
Reads public/rider/*.bin and *.webp, i.e. exactly what the game gets. Pictures go to shots/rider/v_<view>.png. Axes of the page: x right, y up, -z forward."""
import sys, os, gzip, json, math, numpy as np
from PIL import Image
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); D = os.path.join(R, 'public', 'rider'); T = os.path.join(R, 'shots', 'rider', 'tmp')
def read(n):
    b = open(os.path.join(D, n), 'rb').read(); b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b; k = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + k]); return h['meta'], {q: np.frombuffer(b, t, c, 4 + k + o) for q, (t, o, c) in h['arrays'].items()}
def pic(n, lin):
    p = os.path.join(D, n + '.webp'); a = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255; return np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) if lin else a
def tex(a, u): h, w = a.shape[:2]; x = u[:, 0] % 1 * w - .5; y = u[:, 1] % 1 * h - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]; g = lambda i, j: a[np.clip(j, 0, h - 1), np.clip(i, 0, w - 1)]; return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy
def raster(S, tri, W, H):
    """S: n x 3 (pixel x, y, 1/depth). Returns triangle number and two weights per pixel (-1: nothing)."""
    a, b, c = S[tri[:, 0]], S[tri[:, 1]], S[tri[:, 2]]; lo = np.floor(np.minimum(np.minimum(a, b), c)[:, :2]).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)[:, :2]).astype(int); lo = np.maximum(lo, 0); hi = np.minimum(hi, [W - 1, H - 1]); area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); ok = (hi >= lo).all(1) & (np.abs(area) > 1e-9) & (a[:, 2] > 0) & (b[:, 2] > 0) & (c[:, 2] > 0); z = np.full(W * H, 0., np.float32); who = np.full(W * H, -1, np.int32); u = np.zeros(W * H, np.float32); v = np.zeros(W * H, np.float32); ix = np.where(ok)[0]; ext = (hi - lo + 1)[ix].max(1); done = 0
    for k in [1, 2, 3, 4, 6, 8, 12, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]:
        g = ix[(ext > done) & (ext <= k)]; done = k
        if not len(g): continue
        gy, gx = np.mgrid[0:k, 0:k]; gx, gy = gx.ravel(), gy.ravel(); step = max(1, 3000000 // (k * k))
        for s in range(0, len(g), step):
            t = g[s:s + step]; px = lo[t, 0, None] + gx; py = lo[t, 1, None] + gy; A, B, C, ar = a[t], b[t], c[t], area[t, None]; X, Y = px + .5, py + .5; w1 = ((X - A[:, 0, None]) * (C[:, 1] - A[:, 1])[:, None] - (Y - A[:, 1, None]) * (C[:, 0] - A[:, 0])[:, None]) / ar; w2 = ((B[:, 0] - A[:, 0])[:, None] * (Y - A[:, 1, None]) - (B[:, 1] - A[:, 1])[:, None] * (X - A[:, 0, None])) / ar; m = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1) & (px <= hi[t, 0, None]) & (py <= hi[t, 1, None]); r, q = np.where(m)
            if not len(r): continue
            w1, w2 = w1[r, q], w2[r, q]; d = A[r, 2] * (1 - w1 - w2) + B[r, 2] * w1 + C[r, 2] * w2; p = py[r, q] * W + px[r, q]; o = np.argsort(d); p, d, w1, w2, r = p[o], d[o], w1[o], w2[o], r[o]; best = d >= z[p]; p, d, w1, w2, r = p[best], d[best], w1[best], w2[best], r[best]; z[p] = d; who[p] = t[r]; u[p] = w1 * B[r, 2] / d; v[p] = w2 * C[r, 2] / d
    return z, who, u, v
def quat(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def around(M, p): m = np.eye(4); m[:3, :3] = M; p = np.array(p); m[:3, 3] = p - M @ p; return m
def slerp(q, w): a = math.acos(min(1, abs(q[3]))); q = np.array(q) * (1 if q[3] >= 0 else -1); s = math.sin(a); return q if s < 1e-6 else np.array([*(q[:3] * math.sin(a * w) / s), math.cos(a * w)])
def scene(opt):
    out = []; only = opt.get('only', 'arms,jacket,jeans,shoes,head,bag,scooter').split(','); br, gs = float(opt.get('brake', 0)), float(opt.get('gas', 0))
    def get(M, A, n): k = M[n]['scale'] / 32767; p = A[n + '_pos'].reshape(-1, 3) * k; q = A[n + '_nor'].reshape(-1, 3) / 32767.; t = A[n + '_idx'].reshape(-1, 3).astype(int); u = A[n + '_uv'].reshape(-1, 2) / 65535. if n + '_uv' in A else np.zeros((len(p), 2)); return p, q, np.stack([u[:, 0], 1 - u[:, 1]], 1), t
    if 'scooter' in only:
        M, A = read('scooter.bin'); p, n, u, t = get(M, A, 'ride'); part = A['ride_part']; keep = part[t[:, 0]] != 8; B = [np.eye(4) for _ in range(9)]
        def rot(at, ax, an): x, y, z = ax; h = math.sin(an / 2); return around(quat([x * h, y * h, z * h, math.cos(an / 2)]), at)
        B[4] = rot(M['levers']['L']['at'], M['levers']['L']['axis'], .21 * br); B[5] = rot(M['levers']['R']['at'], M['levers']['R']['axis'], -.21 * br); B[6] = rot(M['thumb']['at'], M['thumb']['axis'], .3 * gs); B = np.array(B)[part]; p = np.einsum('nij,nj->ni', B[:, :3, :3], p) + B[:, :3, 3]; n = np.einsum('nij,nj->ni', B[:, :3, :3], n); out.append((p, n, u, t[keep], 'scoot'))
    if any(k in only for k in ('arms', 'jacket', 'jeans', 'shoes', 'head', 'bag')):
        M, A = read('rider.bin'); bones = [np.eye(4) for _ in range(39)]; S = {'L': 0, 'R': 18}
        for L, o in S.items():
            for f, base, set_, w in (('thumb', 9, M['poses'].get('gas', {}).get(L), gs), ('point', 12, M['poses']['brake'][L], br), ('middle', 15, M['poses']['brake'][L], br)):
                m = np.eye(4)
                for j in range(3): m = m @ (around(quat(slerp(set_[f'{f}{j + 1}'], w)), M['fingers'][L][f][j]) if set_ else np.eye(4)); bones[base + o + j] = m
        bones = np.array(bones)
        for n_ in ('arms', 'jacket', 'jeans', 'shoes', 'head'):
            if n_ not in only and not (n_ == 'head' and 'bag' in only): continue
            p, n, u, t = get(M, A, n_); b = A[n_ + '_bone'].reshape(-1, 4); w = A[n_ + '_weight'].reshape(-1, 4) / 255.; m = np.einsum('nk,nkij->nij', w / w.sum(1, keepdims=True), bones[b]); p = np.einsum('nij,nj->ni', m[:, :3, :3], p) + m[:, :3, 3]; n = np.einsum('nij,nj->ni', m[:, :3, :3], n); c = None
            if n_ == 'head': c = np.concatenate([(A['head_paint'].reshape(-1, 4)[:, :3] / 255.) ** 2, A['head_paint'].reshape(-1, 4)[:, 3:] / 255., A['head_ao'][:, None] / 255.], 1); s = M['head']['split']; t = t[:s] if 'bag' not in only else t[s:] if 'head' not in only else t
            if n_ == 'arms' and 'gloves' in opt: t = t[:M['arms']['split']]
            out.append((p, n, u, t, c if c is not None else n_))
    return out
def draw(objs, eye, to, fov, size, name, sun=(.45, .72, .55), aa=2, floor=True):
    W, H = size[0] * aa, size[1] * aa; P, N, U, I, K, off = [], [], [], [], [], 0
    if floor: objs = objs + [(np.array([[-6, 0, -6], [6, 0, -6], [6, 0, 6], [-6, 0, 6.]]), np.tile([0, 1., 0], (4, 1)), np.zeros((4, 2)), np.array([[0, 2, 1], [0, 3, 2]]), None)]
    for i, (p, n, u, t, _) in enumerate(objs): P.append(p); N.append(n); U.append(u); I.append(t + off); K.append(np.full(len(t), i)); off += len(p)
    P, N, U, I, K = map(np.concatenate, (P, N, U, I, K)); eye, to = np.array(eye, float), np.array(to, float); L = np.array(sun) / np.linalg.norm(sun)
    def cam(f, upv=(0, 1, 0)): f = f / np.linalg.norm(f); r = np.cross(f, upv); r /= np.linalg.norm(r); return np.stack([r, np.cross(r, f), -f])
    C = cam(to - eye); q = (P - eye) @ C.T; f = H / 2 / math.tan(math.radians(fov) / 2); z = -q[:, 2]; near = z > .06; zz = np.where(near, z, 1); S = np.stack([W / 2 + q[:, 0] / zz * f, H / 2 - q[:, 1] / zz * f, np.where(near, 1 / zz, -1)], 1); _, who, b1, b2 = raster(S, I, W, H)
    # shadow map
    G = cam(-L, (0, 0, -1)); n = 2600; g = P @ G.T; half = 1.5; mid = np.array([0, .85, 0]) @ G.T; Sh = np.stack([(g[:, 0] - mid[0]) / half * n / 2 + n / 2, n / 2 - (g[:, 1] - mid[1]) / half * n / 2, g[:, 2] - mid[2] + 9], 1); body = K < len(objs) - (1 if floor else 0); sz, _, _, _ = raster(Sh, I[body], n, n); hit = np.where(who >= 0)[0]; t = I[who[hit]]; w = np.stack([1 - b1[hit] - b2[hit], b1[hit], b2[hit]], 1)[..., None]; pos = (P[t] * w).sum(1); nor = (N[t] * w).sum(1); nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-9; uv = (U[t] * w).sum(1); kind = K[who[hit]]; view = eye - pos; view /= np.linalg.norm(view, axis=1, keepdims=True); face = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); inside = (face * view).sum(1) < 0; alb = np.full((len(hit), 3), .12); ao = np.ones(len(hit)); ro = np.full(len(hit), .9); me = np.zeros(len(hit)); nn = nor.copy()
    for i, o in enumerate(objs):
        m = kind == i
        if o[4] is None or not m.any(): continue
        if isinstance(o[4], str):
            q = uv[m]; q = np.stack([q[:, 0], q[:, 1]], 1); alb[m] = tex(pic(o[4] + '_col', True), q); r = tex(pic(o[4] + '_orm', False), q); ao[m], ro[m], me[m] = r.T; k = tex(pic(o[4] + '_nor', False), q) * 2 - 1; tt = t[m]; e1, e2 = P[tt[:, 1]] - P[tt[:, 0]], P[tt[:, 2]] - P[tt[:, 0]]; d1, d2 = U[tt[:, 1]] - U[tt[:, 0]], U[tt[:, 2]] - U[tt[:, 0]]; d1, d2 = d1 * [1, -1], d2 * [1, -1]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; sg = np.sign(det) + (det == 0); tx = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * sg[:, None]; ty = (e2 * d1[:, :1] - e1 * d2[:, :1]) * sg[:, None]; n0 = nor[m]; tx -= n0 * (tx * n0).sum(1, keepdims=True); tx /= np.linalg.norm(tx, axis=1, keepdims=True) + 1e-12; ty -= n0 * (ty * n0).sum(1, keepdims=True); ty /= np.linalg.norm(ty, axis=1, keepdims=True) + 1e-12; x = tx * k[:, :1] + ty * k[:, 1:2] + n0 * k[:, 2:]; nn[m] = x / np.linalg.norm(x, axis=1, keepdims=True)
        else: c = (o[4][t[m] - sum(len(x[0]) for x in objs[:i])] * w[m]).sum(1); alb[m] = c[:, :3]; ro[m] = c[:, 3]; ao[m] = c[:, 4]
    alb[inside & (kind < len(objs) - 1)] *= .5; nn = np.where(inside[:, None], -nn, nn); g = (pos + nor * .004) @ G.T; sx = ((g[:, 0] - mid[0]) / half * n / 2 + n / 2); sy = (n / 2 - (g[:, 1] - mid[1]) / half * n / 2); sd = g[:, 2] - mid[2] + 9; lit = np.zeros(len(hit))
    for dx in (-1.5, 0, 1.5):
        for dy in (-1.5, 0, 1.5): lit += (sz[np.clip((sy + dy).astype(int), 0, n - 1) * n + np.clip((sx + dx).astype(int), 0, n - 1)] <= sd + .002) / 9.
    nl = np.clip((nn * L).sum(1), 0, 1); h = L + view; h /= np.linalg.norm(h, axis=1, keepdims=True); nh = np.clip((nn * h).sum(1), 0, 1); nv_ = np.clip((nn * view).sum(1), .15, 1); a2 = np.clip(ro, .05, 1) ** 4; F0 = .04 * (1 - me[:, None]) + alb * me[:, None]; F = F0 + (1 - F0) * (1 - np.clip((view * h).sum(1), 0, 1))[:, None] ** 5; Dg = a2 / (math.pi * (nh * nh * (a2 - 1) + 1) ** 2); vis = .25 / (nl * .5 + .5 * nv_ + .05); sunc = np.array([1, .93, .82]) * 3.6; skyc = np.array([.62, .74, .95]) * (.55 + .45 * nn[:, 1:2]) * .95 + np.array([.30, .27, .24]) * (.5 - .5 * nn[:, 1:2]) * .8; rf = 2 * (nn * view).sum(1, keepdims=True) * nn - view; envc = np.where(rf[:, 1:2] > 0, np.array([.65, .78, 1.]), np.array([.22, .21, .2])) * (1 - .5 * ro[:, None]); Fe = F0 + (1 - F0) * ((1 - nv_)[:, None] ** 5) * (1 - ro[:, None]) ; col = (alb * (1 - me[:, None]) / math.pi + F * (Dg * vis)[:, None]) * sunc * (nl * lit)[:, None] + (alb * (1 - me[:, None]) * skyc * .55 + envc * Fe * .9) * ao[:, None]
    im = np.tile(np.array([.46, .55, .66]), (W * H, 1)); im[hit] = col; im = im * 1.15; im = im * (2.51 * im + .03) / (im * (2.43 * im + .59) + .14); im = np.clip(im, 0, 1) ** (1 / 2.2); im = im.reshape(H, W, 3).reshape(H // aa, aa, W // aa, aa, 3).mean((1, 3)); Image.fromarray((im * 255).astype(np.uint8)).save(os.path.join(R, 'shots', 'rider', f'v_{name}.png'))
VIEWS = {'eye': ((0, 1.64, .36), (0, 1.50, -.36), 68), 'near': ((0, 1.60, .16), (0, 1.12, -.36), 60), 'handL': ((-.05, 1.40, .12), (-.23, 1.12, -.36), 26), 'handR': ((.05, 1.40, .12), (.23, 1.12, -.36), 26), 'inL': ((.02, 1.10, -.30), (-.23, 1.12, -.35), 42), 'inR': ((-.02, 1.10, -.30), (.23, 1.12, -.35), 42), 'under': ((.10, .95, .05), (.22, 1.10, -.36), 32), 'front': ((.10, 1.25, -.95), (.20, 1.12, -.36), 26), 'lever': ((-.02, 1.30, -.80), (-.22, 1.10, -.38), 26), 'leverR': ((.02, 1.30, -.80), (.22, 1.10, -.38), 26), 'all': ((-2.6, 1.5, -1.9), (0, .85, -.05), 32), 'back': ((1.9, 1.8, 2.8), (0, .85, 0), 32), 'side': ((-3.6, 1.2, -.1), (0, .85, -.05), 30), 'right': ((3.6, 1.2, -.1), (0, .85, -.05), 30), 'down': ((0, 1.60, .10), (0, .2, -.16), 68), 'face': ((-.45, 1.72, -1.15), (0, 1.56, 0), 28), 'top': ((-.5, 2.3, 1.0), (0, 1.35, 0), 34), 'feet': ((-1.0, .75, -.7), (0, .16, .05), 32)}
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if '=' not in x]; opt = dict(x.split('=') for x in sys.argv[1:] if '=' in x); size = tuple(int(x) for x in opt.get('size', '1000x740').split('x')); ob = scene(opt); names = (a[0] if a else 'eye').split(',')
    for n in names: draw(ob, *VIEWS[n], size, n + opt.get('tag', ''))
    print('done', names, {i: len(o[3]) for i, o in enumerate(ob)})
