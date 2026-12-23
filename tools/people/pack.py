"""Step 4: everything into public/people/. .venv/bin/python tools/people/pack.py <work folder>
crowd.bin: vertices of all figures at three levels, triangles, bone movement, tables. colour.webp, detail.webp (normal), mask.webp."""
import sys, os, json, gzip, struct, subprocess, numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Q
W = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get('OUT') or os.path.join(HERE, '..', '..', 'public', 'people'); os.makedirs(OUT, exist_ok=True); sys.path.insert(0, HERE)
import clips as CL, rigs as RG, poses as PS
from atlas import WHO, SPOT, ZOO, CW, CH, ROWS, BITS, CHILD, VEIL, cell
AW, AH = CW * 4, CH * ROWS; at = np.load(W + '/out/people_atlas.npz'); own = json.load(open(W + '/out/own.json')); MASK = at['M']; IX = CL.IX; J = CL.J; step = RG.step
PHONE, CALL, PHOTO, BAG, PACK, HAT, SCARF, UNDER, ALWAYS = 1, 2, 3, 4, 5, 6, 7, 8, 9
def spot(x, y, w, h, uv): u = uv % 1.0000001; return np.stack([(x + .5 + u[..., 0] * (w - 1)) / AW, (y + .5 + (1 - u[..., 1]) * (h - 1)) / AH], -1)
def zoo(n, uv): x, y, w, h = ZOO[n]; return spot(2 * CW + x, 4 * CH + y, w, h, uv)
class Bit:       # a mesh in the making: corner arrays
    def __init__(s, co, tri, uv, nor, bi, bw, part=0, fat=None, band=None): n = len(co); s.co, s.tri, s.uv, s.nor, s.bi, s.bw = co, tri, uv, nor, bi, bw; s.part = np.full(n, part) if np.isscalar(part) else part; s.fat = np.zeros(n) if fat is None else fat; s.band = np.zeros(n) if band is None else band
def smooth(co, tri): n = np.zeros_like(co); f = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]); [np.add.at(n, tri[:, k], f) for k in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def solid(co, tri, uvv, bones, part, flat=False):       # vertices with their own uv; bones: [(bone, weight)] or arrays
    co = np.asarray(co, float); tri = np.asarray(tri); n = len(co); c = co[tri]
    if flat: f = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); f /= np.linalg.norm(f, axis=1, keepdims=True) + 1e-12; nor = np.repeat(f[:, None], 3, 1)
    else: nor = smooth(co, tri)[tri]
    if isinstance(bones, list): bi = np.full((n, 4), -1); bw = np.zeros((n, 4)); [(bi.__setitem__((slice(None), k), b), bw.__setitem__((slice(None), k), w)) for k, (b, w) in enumerate(bones)]
    else: bi, bw = bones
    return Bit(co, tri, np.asarray(uvv)[tri], nor, bi, bw, part)
def grid(P, close=False, tile=(1, 1)):      # rows x cols of points -> vertices, triangles, uv
    r, c = P.shape[:2]; co = P.reshape(-1, 3); uv = np.stack(np.meshgrid(np.linspace(0, tile[0], c), np.linspace(0, tile[1], r)), -1).reshape(-1, 2); uv = np.abs((uv + 1) % 2 - 1); t = []
    for i in range(r - 1):
        for k in range(c - 1): a = i * c + k; t += [(a, a + 1, a + c), (a + 1, a + c + 1, a + c)]
    return co, np.array(t), uv * .98 + .01
def box(c, s, R=np.eye(3)):
    q = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * s; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; co, t, uv = [], [], []
    for k, f in enumerate(F): b = len(co); co += [q[i] for i in f]; t += [(b, b + 1, b + 2), (b, b + 2, b + 3)]; uv += [(.02, .02), (.98, .02), (.98, .98), (.02, .98)] if k in (4, 5) else [(.02, .02), (.02, .98), (.98, .98), (.98, .02)] if k < 2 else [(.05, .05), (.95, .05), (.95, .1), (.05, .1)]
    return np.array(co) @ R.T + c, np.array(t), np.array(uv)
def tube(pts, r, k=6):
    P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0]); rows = []
    for p, t in zip(P, T): a = np.cross(t, up); a /= np.linalg.norm(a) + 1e-9; b = np.cross(t, a); g = np.linspace(0, 2 * np.pi, k + 1); rows.append(p + r * (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b))
    return grid(np.array(rows))
def outward(b, c):       # turn triangles so that they look away from c
    f = np.cross(b.co[b.tri[:, 1]] - b.co[b.tri[:, 0]], b.co[b.tri[:, 2]] - b.co[b.tri[:, 0]]); m = b.co[b.tri].mean(1) - c
    if (f * m).sum() < 0: b.tri = b.tri[:, ::-1]; b.uv = b.uv[:, ::-1]; b.nor = -b.nor[:, ::-1]
    return b
# ---- people
def hold(g, clip, col):       # the pose in one column: R, p
    R, p = CL_OUT[g][clip][0]; return R[col], p[col]
def phone(g, clip, part, lod):       # a phone in the hand, put where it belongs in that clip, then taken back to the pose of the mesh
    R, p = hold(g, clip, 8); L, r = p[IX['L Hand']], p[IX['R Hand']]; head = p[IX['Head']] + R[IX['Head']] @ np.array([0, .10, .09]); s = 'R' if np.linalg.norm(r - head) <= np.linalg.norm(L - head) + .03 or clip != 'call' and r[1] > L[1] - .06 else 'L'
    h, f = IX[s + ' Hand'], IX[s + ' Finger2']; palm = p[h] + .95 * (p[f] - p[h])
    if part == PHOTO: c = (L + r) / 2 + [0, .06, .05]; n = head - c; upv = np.array([1., 0, 0])
    elif part == CALL: ear = p[IX['Head']] + R[IX['Head']] @ np.array([-.085 if s == 'R' else .085, .10, .02]); c = palm * .5 + ear * .5 + [0, 0, .0]; n = ear - palm; n = np.array([1. if s == 'R' else -1., 0, 0]); upv = palm - ear; upv = np.array([0, .9, -.45])
    else: d = R[h] @ (J[g][f] - J[g][h]); d /= np.linalg.norm(d); c = palm + d * .035; n = head - c; upv = d
    n = n / np.linalg.norm(n); c = c + n * (.022 if part == PHONE else 0); x = np.cross(upv, n); x /= np.linalg.norm(x); y = np.cross(n, x); M = np.stack([x, y, n], 1); co, t, uv = box(c, (.073, .150, .009), M); co = (co - p[h]) @ R[h] + J[g][h]; return solid(co, t, zoo('phone', uv), [(h, 1)], part, True)
def hand_bag(g, lod):
    c = J[g][IX['Grip']]; co, t, uv = box(c + [0, -.30, 0], (.13, .36, .29), rot0(0)); co[:, [0, 2]] = (co[:, [0, 2]] - c[[0, 2]]) * np.where(co[:, 1:2] > c[1] - .25, .94, 1.0) + c[[0, 2]]; B = [solid(co, t, zoo('paper', uv), [(IX['Grip'], 1)], BAG, True)]
    if lod == 0:
        for x in (-.05, .05): z = np.linspace(-.07, .07, 7); y = -.12 + .125 * np.sqrt(np.clip(1 - (z / .0701) ** 2, 0, 1)); B.append(solid(*tube_uv(np.stack([np.full(7, x * (1 - np.clip((y + .12) / .125, 0, 1) * .9)), y, z], 1) + c, .0035, 4, 'plain'), [(IX['Grip'], 1)], BAG))
    return B
rot0 = lambda a: Q.from_rotvec([0, a, 0]).as_matrix()
def tube_uv(pts, r, k, tex): co, t, uv = tube(pts, r, k); return co, t, zoo(tex, uv)
def surface(co, x, y, front, band=.05):       # how far the body reaches forward or back at a place
    m = (np.abs(co[:, 0] - x) < band) & (np.abs(co[:, 1] - y) < band); z = co[m, 2]; return (z.max() if front else z.min()) if len(z) else 0.
def backpack(g, co, lod, near=None, nor=None, fat=None, hit=None):       # near: weights of the places `co`: the straps lie on the chest whatever the arms do
    s2, s1 = IX['Spine2'], IX['Spine1']; y0, y1 = (1.06, 1.46) if g == 'm' else (1.02, 1.39); zb = [surface(co, 0, y, False) for y in np.linspace(y0, y1, 5)]; r, c = (11, 13) if lod == 0 else (6, 8) if lod == 1 else (4, 6); rows = []
    for i in range(r):
        v = i / (r - 1); y = y0 + (y1 - y0) * v; e = np.sin(np.pi * np.clip(v * .94 + .03, 0, 1)) ** .32; wz = np.interp(v, np.linspace(0, 1, 5), zb); ring = []
        for k in range(c): a = 2 * np.pi * k / (c - 1); p = 3.2; cx, sz = np.cos(a), np.sin(a); q = (abs(cx) ** p + abs(sz) ** p) ** (-1 / p); ring.append([.148 * e * q * cx, y, wz - .075 - .012 * (1 - v) + .088 * e * q * sz])
        rows.append(ring)
    P = np.array(rows); co2, t, uv = grid(P, tile=(2, 1)); w = step(y0, y1, co2[:, 1]); bi = np.full((len(co2), 4), -1); bw = np.zeros((len(co2), 4)); bi[:, 0], bi[:, 1] = s2, s1; bw[:, 0] = .4 + .6 * w; bw[:, 1] = 1 - bw[:, 0]; B = [outward(solid(co2, t, zoo('cloth', uv), (bi, bw), PACK), co2.mean(0))]
    for j in (0, -1): ring = P[j]; m = ring.mean(0); n = len(ring); co3 = np.concatenate([ring, [m]]); t3 = [(k, k + 1, n) if j else (k + 1, k, n) for k in range(n - 1)]; B.append(outward(solid(co3, t3, zoo('cloth', np.full((n + 1, 2), .3)), [(s2 if j else s1, 1)], PACK), P.mean((0, 1))))
    if lod == 0:
        for x in (-1, 1):
            Y = np.linspace(y0 + .06, y1 + .0, 9); pts = [[x * (.118 - .012 * k / 8), y, hit(x * (.118 - .012 * k / 8), y) + .013] for k, y in enumerate(Y)]; top = max(co[(np.abs(co[:, 0] - x * .10) < .03) & (np.abs(co[:, 2]) < .10) & (co[:, 1] < y1 + .13), 1]); pts += [[x * .10, top + .012, .02], [x * .10, top + .004, -.05], [x * .09, y1 - .04, zb[-1] - .02]]; pts = np.array(pts); a, b = pts + [-.021, 0, 0], pts + [.021, 0, 0]; c3, t3, u3 = grid(np.stack([a, b], 1)); bi = np.full((len(c3), 4), -1); bw = np.zeros((len(c3), 4)); k = step(1.1, 1.3, c3[:, 1]); bi[:, 0], bi[:, 1] = s2, s1; bw[:, 0] = k; bw[:, 1] = 1 - k; q = solid(c3, t3, zoo('cloth', u3 * .4), like(c3, near, co), PACK); B.append(cling(q, co, nor, fat))
    return B
def beanie(g, co, bones, lod):
    h = np.array([bones[i] if i >= 0 else '' for i in range(-1, len(bones))]); pass
def head_shape(d):       # points of the head above the chin
    B = list(d['bones']); hd = {k for k, b in enumerate(B) if b == 'Head' or 'Eye' in b or 'brow' in b or 'Ear' in b}; return np.isin(d['bi'][:, 0], list(hd))
HATS = []
def hat(g, d0, lod):
    m = head_shape(d0) & (d0['co'][:, 1] > J[g][IX['Head']][1] + .05); P = d0['co'][m]; top = P[:, 1].max(); brow = J[g][IX['Head']][1] + (.138 if g == 'm' else .135); f = np.isin(np.arange(len(d0['co'])), np.unique(d0['tri'][np.isin(d0['mat'], [k for k, n in enumerate(d0['mats']) if str(n).split('_')[-1].split('.')[0] == 'head'])])); S = d0['co'][f & (np.abs(d0['co'][:, 1] - brow) < .025)]
    fore = np.percentile(S[np.abs(S[:, 0]) < .03, 2], 90); wide = np.clip(np.percentile(np.abs(S[:, 0]), 96), .070, .080) + .008; deep = .102; c = np.array([0, brow, fore + .006 - deep]); r, k = (10, 21) if lod == 0 else (4, 9) if lod == 1 else (3, 7); H = min(top + .016 - brow, .118); rows = []; HATS.append((g, round(c[2] - J[g][IX['Neck']][2], 3), round(wide, 3), round(H, 3))) if lod == 0 else 0
    a = np.linspace(0, 2 * np.pi, k); rim = 1 / np.sqrt((np.cos(a) / wide) ** 2 + (np.sin(a) / deep) ** 2)
    prof = [(-.014, .97), (-.016, 1.02), (.008, 1.035), (.030, 1.035), (.034, 1.0)] + [(.034 + (H - .034) * np.sin(q), 1.005 * np.cos(q) ** .74) for q in np.linspace(.2, np.pi / 2, r - 5)] if lod == 0 else [(-.016, 1.03)] + [(H * np.sin(q), 1.03 * np.cos(q) ** .74) for q in np.linspace(.2, np.pi / 2, r - 1)]
    for y, s in prof: a = np.linspace(0, 2 * np.pi, k); dip = -.034 * step(.35, -1, np.sin(a)) * (1 if y < .041 else max(0, 1 - y / H)); rows.append(np.stack([np.cos(a) * rim * s, brow + y + dip, c[2] + np.sin(a) * rim * s - .016 * max(0, y / H) ** 2], 1))
    c2, t, uv = grid(np.array(rows), tile=(2, 1)); return outward(solid(c2, t, zoo('knit', uv), [(IX['Head'], 1)], HAT), c), brow + .012
def scarf(g, d0, lod):
    y0 = J[g][IX['Neck']][1] + (.0 if g == 'm' else .015); P = d0['co']; c = np.array([0, y0, J[g][IX['Neck']][2] + .012]); P = P[(np.abs(P[:, 1] - y0) < .05) & (np.abs(P[:, 0]) < .13) & (np.abs(P[:, 2] - c[2]) < .13)]; A = np.arctan2(P[:, 2] - c[2], P[:, 0]); D = np.hypot(P[:, 0], P[:, 2] - c[2]); k = 17 if lod == 0 else 9; n = 9 if lod == 0 else 5; rows = []
    for a in np.linspace(0, 2 * np.pi, k): f = np.abs(np.angle(np.exp(1j * (A - a)))) < .35; r = np.clip(np.percentile(D[f], 55) if f.any() else .08, .065, .095); d = np.array([np.cos(a), 0, np.sin(a)]); q = np.linspace(0, 2 * np.pi, n); w = 1 + .16 * np.sin(3 * a) ; rows.append(c + d * (r + .012) + [0, .018 * -np.sin(a), 0] + np.outer(np.cos(q) * .024 * w, d) + np.outer(np.sin(q) * .040 * w, [0, 1, 0]))
    rows[-1] = rows[0]; c2, t, uv = grid(np.array(rows), tile=(2, 1)); B = [solid(c2, t, zoo('knit', uv[:, ::-1]), [(IX['Neck'], .55), (IX['Spine2'], .45)], SCARF)]; f = np.cross(c2[t[:, 1]] - c2[t[:, 0]], c2[t[:, 2]] - c2[t[:, 0]]); cen = c2.reshape(k, n, 3)[:, :-1].mean(1); m = c2[t].mean(1); near = np.argmin(((m[:, None] - cen[None]) ** 2).sum(-1), 1)
    if (f * (m - cen[near])).sum() < 0: b = B[0]; b.tri = b.tri[:, ::-1]; b.uv = b.uv[:, ::-1]; b.nor = -b.nor[:, ::-1]
    if lod == 0 and g == 'm':       # one end hangs down in front; on women's figures it would stand off
        Y = np.linspace(y0 - .02, y0 - .30, 6); z = [surface(d0['co'], .035, y, True, .035) + .016 for y in Y]; z = np.maximum(z, np.max(z) - .03); L = np.stack([np.full(6, .005), Y, z], 1); R = L + [.075, 0, 0]; M = (L + R) / 2 + [0, 0, .012]; c3, t3, u3 = grid(np.stack([L, M, R], 1)); q = solid(c3, t3, zoo('knit', u3), [(IX['Spine2'], 1)], SCARF); B += [q]
    return B
NOHAT = ('Male_Adult_04', 'Male_Adult_18', 'Delivery_Male_01', 'Wood_Male_01', *VEIL)
def grown(name, d):       # a child's figure as large as a grown-up (see CHILD in atlas.py); bare calves get trousers
    co = d['co'] * CHILD.get(name, 1)
    if name == 'Male_Child_02':
        for s in 'LR': a, b, c = (J['m'][IX[f'{s} {q}']] for q in ('Thigh', 'Calf', 'Foot')); y = co[:, 1]; m = (y > .085) & (y < .74) & (co[:, 0] * (1 if s == 'L' else -1) > 0) & (np.abs(co[:, 0]) < .3); ax = np.stack([np.interp(y, [c[1], b[1], a[1]], [c[k], b[k], a[k]]) for k in (0, 2)], 1); v = co[:, [0, 2]] - ax; r = np.linalg.norm(v, axis=1); want = np.interp(y, [.09, .2, .5, .74], [.064, .064, .074, .092]); to = np.where(y > .62, np.minimum(r, want), want); q = m * step(.085, .105, y) * step(.74, .66, y); k = 1 + q * (to / np.maximum(r, .01) - 1); co = np.where(m[:, None], np.stack([ax[:, 0] + v[:, 0] * k, y, ax[:, 1] + v[:, 1] * k], 1), co)
    return co
def vest(g, co, main):       # for a work vest that is painted on: how far each place is inside it (m, 6 bits), and how far from the middle; hands: 0 and 63
    x, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]; k = 1 if g == 'm' else .955; body = np.isin(main, [IX[b] for b in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'L Clavicle', 'R Clavicle', 'Neck', 'L UpperArm', 'R UpperArm', 'L Thigh', 'R Thigh')]); front = z > J[g][IX['Neck']][2]; neck = np.where(front, x * .93 - np.maximum(0, y - 1.12 * k) * .36, np.maximum(x - .062 * k, 1.44 * k - y)); d = np.minimum(np.minimum(.172 * k - x + .25 * np.maximum(0, 1.28 * k - y), y - .84 * k), neck); d = np.where(body, d, -.16); hand = np.isin(main, [IX[s + b] for s in ('L ', 'R ') for b in ('Hand', 'Finger2', 'Finger21')]); return np.where(hand, 0, np.clip(np.round(d / .005) + 32, 1, 63)).astype('u1'), np.where(hand, 63, np.where(body, np.clip(np.round(x / .005), 0, 30), 0)).astype('u1')
def fatness(co, main):       # how much of somebody's weight shows at each place
    x, y, z = co.T; trunk = np.isin(main, [IX[b] for b in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'L Thigh', 'R Thigh')]); arm = np.isin(main, [IX[s + b] for s in ('L ', 'R ') for b in ('UpperArm', 'Forearm', 'Clavicle')]); bell = np.exp(-((y - 1.02) / .16) ** 2) * (1 + .5 * (z > 0)) / 1.5 + .45 * np.exp(-((y - .80) / .14) ** 2) + .35 * step(1.1, 1.3, y); return np.clip(trunk * bell + arm * .28, 0, 1)
def ray(co, tri, front=True):       # how far the body reaches forward (or back) at a point of the front view: exact
    a, b, c = (co[tri[:, k]] for k in range(3)); D = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); D = np.where(np.abs(D) < 1e-9, 1e9, D)
    def at(x, y): v = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / D; u = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / D; m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6); z = (a[:, 2] + v * (b[:, 2] - a[:, 2]) + u * (c[:, 2] - a[:, 2]))[m]; return None if not len(z) else z.max() if front else z.min()
    return lambda x, y, w=.02: (lambda l: (max if front else min)(l) if l else 0.)([q for q in (at(x + i, y + j) for i in (-w, 0, w) for j in (-.012, 0, .012)) if q is not None])
def cling(b, co, nor, fat, own=False):       # what lies on the body swells with it
    from scipy.spatial import cKDTree; _, i = cKDTree(co).query(b.co, k=4); n = nor[i].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; b.fat = fat[i].max(1); f = np.cross(b.co[b.tri[:, 1]] - b.co[b.tri[:, 0]], b.co[b.tri[:, 2]] - b.co[b.tri[:, 0]]); t = (f * n[b.tri].mean(1)).sum(1) < 0; b.tri = b.tri.copy(); b.uv = b.uv.copy(); b.tri[t] = b.tri[t][:, ::-1]; b.uv[t] = b.uv[t][:, ::-1]; b.nor = b.nor if own else n[b.tri]; return b
def around(d, co): n = np.zeros_like(co); [np.add.at(n, d['tri'][:, k], d['nor'][:, k]) for k in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
def weights(d):       # of every place on the 28 bones
    B = [str(b) for b in d['bones']]; par = d['par']
    def up(k): n = B[k]; return IX[n] if n in IX else IX[n[:2] + ('Finger2' if len(n.split('Finger')[1]) == 1 else 'Finger21')] if 'Finger' in n and not n.endswith(('Finger0', 'Finger01', 'Finger02')) else up(par[k])
    lut = np.array([up(k) for k in range(len(B))] + [0]); full = np.zeros((len(d['co']), CL.NB)); [np.add.at(full, (np.arange(len(full)), lut[d['bi'][:, k]]), d['bw'][:, k] * (d['bi'][:, k] >= 0)) for k in range(8)]; return full
def person(name, lod):
    d = np.load(f'{W}/lod/{name}_{lod}.npz'); d = {k: d[k] for k in d.files}; d0 = np.load(f'{W}/lod/{name}_0.npz'); d0 = {k: d0[k] for k in d0.files}; d['co'], d0['co'] = grown(name, d), grown(name, d0); g = 'f' if 'Female' in name else 'm'; i = WHO.index(name); cx, cy = cell(i); mats = [m.split('_')[-1].split('.')[0] for m in d['mats']]; use = np.isin(d['mat'], [k for k, m in enumerate(mats) if m in SPOT]); B = [str(b) for b in d['bones']]; par = d['par']
    def up(k):
        n = B[k]
        if n in IX: return IX[n]
        if 'Finger' in n and not n.endswith(('Finger0', 'Finger01', 'Finger02')): return IX[n[:2] + ('Finger2' if len(n.split('Finger')[1]) == 1 else 'Finger21')]
        return up(par[k])
    lut = np.array([up(k) for k in range(len(B))] + [0]); full = np.zeros((len(d['co']), CL.NB)); [np.add.at(full, (np.arange(len(full)), lut[d['bi'][:, k]]), d['bw'][:, k] * (d['bi'][:, k] >= 0)) for k in range(8)]; o = np.argsort(-full, 1)[:, :4]; bw = np.take_along_axis(full, o, 1); bw /= bw.sum(1, keepdims=True); tri = d['tri'][use]; uv = d['uv'][use].copy(); mt = d['mat'][use]; UV = np.zeros_like(uv)
    for k, m in enumerate(mats):
        if m in SPOT: x, y, w, h = SPOT[m]; UV[mt == k] = spot(cx + x, cy + y, w, h, uv[mt == k])
    co = d['co']; j = J[g]; main = o[:, 0]; x, y, z = co.T; arm = np.isin(main, [IX[s + b] for s in ('L ', 'R ') for b in ('UpperArm', 'Forearm', 'Clavicle')]); fat = fatness(co, main)
    sh = {s: j[IX[s + ' UpperArm']] for s in 'LR'}; al = np.where(x > 0, np.linalg.norm(co - sh['L'], axis=1), np.linalg.norm(co - sh['R'], axis=1)); band = np.where(arm & (np.abs(x) > .19), al / .078 + 1, (1.5 - y) / .078 + 1); b = Bit(co, tri, UV, d['nor'][use], o, bw, 0, fat, band); hats = name not in NOHAT; parts = [b]; b.vest, b.side = vest(g, co, main)
    if hats: q, rim = hat(g, d0, lod); parts.append(q); hd = np.isin(main, [IX['Head']]) & (y > rim); b.part = np.where(hd, UNDER, 0)
    if lod < 2: parts += [phone(g, 'text', PHONE, lod), phone(g, 'call', CALL, lod), phone(g, 'photo', PHOTO, lod)]
    if name != 'Male_Adult_18' or 1: parts += scarf(g, d0, lod) if lod < 2 and name != 'Male_Adult_18' else []
    parts += hand_bag(g, lod); on = np.isin(d0['bi'][:, 0], [k for k, n in enumerate(B) if 'Spine' in n or 'Clavicle' in n or n == 'Pelvis']); w0 = weights(d0); parts += backpack(g, d0['co'][on], lod, w0[on], around(d0, d0['co'])[on], fatness(d0['co'], w0.argmax(1))[on], ray(d0['co'], d0['tri'][on[d0['tri']].all(1)]) if lod == 0 else None); return parts
# ---- what is worn for work, each a mesh of its own, drawn only for those who wear it
DYED, RAW, SHELL = 10, 11, 12       # coloured by the texel for bags; as in the picture; coloured like a hat
def swatch(n, uv=None): i = list(BITS).index(n); x, y, w, h = ZOO['bits']; uv = np.full((1, 2), .5) if uv is None else np.asarray(uv); X, Y = x + i % 3 * 28 + 4 + uv[..., 0] * 20, y + i // 3 * 27 + 1 + (1 - uv[..., 1]) * 20; return np.stack([(2 * CW + X + .5) / AW, (4 * CH + Y + .5) / AH], -1)
def raw(co, t, n, bones, part=RAW, flat=False): return solid(co, t, np.repeat(swatch(n), len(co), 0), bones, part, flat)
def ribbon(P, side, w): P = np.asarray(P, float); s = np.asarray(side, float); s = np.broadcast_to(s, P.shape) if s.ndim < 2 else s; return grid(np.stack([P - s * w / 2, P + s * w / 2], 1))
def like(co, full, near):       # weights of the nearest places of the body
    from scipy.spatial import cKDTree; dist, i = cKDTree(near).query(co, k=6); w = 1 / (dist + .01); w /= w.sum(1, keepdims=True); f = (full[i] * w[..., None]).sum(1); o = np.argsort(-f, 1)[:, :4]; b = np.take_along_axis(f, o, 1); return o, b / b.sum(1, keepdims=True)
def gear(name, g):
    d = np.load(f'{W}/lod/{name}_0.npz'); d = {k: d[k] for k in d.files}; co = grown(name, d); out = {}; full = weights(d); main = full.argmax(1); body = co[np.isin(main, [IX[b] for b in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'L Clavicle', 'R Clavicle', 'L Thigh', 'R Thigh')]) & (np.abs(co[:, 0]) < .21)]; k = 1 if g == 'm' else .955; ny = J[g][IX['Neck']]; s2, s1 = IX['Spine2'], IX['Spine1']
    trunk = np.isin(main, [IX[b] for b in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'L Clavicle', 'R Clavicle', 'Neck')]); T, Tw = co[trunk], full[trunk]; Tn, Tf = around(d, co)[trunk], fatness(co, main)[trunk]; on = lambda a: [cling(b, T, Tn, Tf, k == 0) for k, b in enumerate(a)]; torso = np.isin(main, [IX[b] for b in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'L Clavicle', 'R Clavicle', 'L Thigh', 'R Thigh')]) & (np.abs(co[:, 0]) < .24); hit = ray(co, d['tri'][torso[d['tri']].all(1)])
    if name not in CHILD:
        # apron: a bib and a skirt that hangs from the belly
        A = []
        for r, c in ((13, 9), (6, 5), (3, 3)):
            Y = np.concatenate([np.linspace(1.33, 1.06, r - r // 2, endpoint=False), np.linspace(1.06, .60, r // 2)]) * k if r > 3 else np.array([1.33, 1.02, .60]) * k; rows = []; last = None
            for y in Y:
                h = np.interp(y / k, [.6, .9, 1.06, 1.33], [.200, .195, .165, .115]) * k; X = np.linspace(-h, h, c); z = np.array([max(hit(x * .92 + u, max(y, .84 * k) + v, .03 if y > 1.05 * k else .05) for u, v in (((0, 0), (-.02, .02), (.02, .02), (-.02, -.02), (.02, -.02)) if r > 3 else ((0, 0),))) for x in X]); z = np.maximum(z, z[c // 2] - .085) + .014 * (np.abs(X) > .11) * (y < 1.0 * k); z = np.convolve(np.pad(z, 1, mode='edge'), [.25, .5, .25], 'valid') + .016 + .008 * (y < 1.05 * k)
                if last is not None and y < 1.04 * k: z = np.maximum(z, last - .004)
                last = z; rows.append(np.stack([X, np.full(c, y), z], 1))
            P = np.array(rows); c2, t, uv = grid(P); o, b = like(c2, Tw, T); F = np.zeros((len(c2), CL.NB)); np.put_along_axis(F, o, b, 1); q = step(.95 * k, .72 * k, c2[:, 1]) * .92; l = step(-.09, .09, c2[:, 0]); F = F * (1 - q[:, None]); F[:, IX['L Thigh']] += q * l; F[:, IX['R Thigh']] += q * (1 - l); o = np.argsort(-F, 1)[:, :4]; b = np.take_along_axis(F, o, 1); b /= b.sum(1, keepdims=True); f = np.cross(c2[t[:, 1]] - c2[t[:, 0]], c2[t[:, 2]] - c2[t[:, 0]]); t = t if f[:, 2].sum() > 0 else t[:, ::-1]; a = [solid(c2, t, zoo('plain', uv), (o, b), DYED)]
            if r == 13:
                for x in (-1, 1): p = [[x * .108 * k, 1.325 * k, hit(x * .108 * k, 1.325 * k) + .014], [x * .098 * k, 1.42 * k, hit(x * .098 * k, 1.42 * k) + .010]]; top = body[(np.abs(body[:, 0] - x * .085) < .03) & (np.abs(body[:, 2] - ny[2]) < .06), 1].max(); p += [[x * .085 * k, top + .010, ny[2] + .02], [x * .055 * k, top + .008, ny[2] - .055], [0, top - .03, surface(body, 0, top - .03, False, .03) - .012]]; c3, t3, u3 = ribbon(p, [1, 0, 0], .024); a.append(solid(c3, t3, zoo('plain', u3), like(c3, Tw, T), DYED))
                w = 1.05 * k; ang = np.linspace(np.pi * 1.02, np.pi * 1.98, 9); R = np.array([(lambda D: np.percentile(D, 96) if len(D) else .15)(np.hypot(*(body[np.abs(body[:, 1] - w) < .03][:, [0, 2]]).T)[np.abs(np.angle(np.exp(1j * (np.arctan2(*(body[np.abs(body[:, 1] - w) < .03][:, [2, 0]]).T) - q)))) < .3]) for q in ang]) + .010; p = np.stack([np.cos(ang) * R, np.full(9, w), np.sin(ang) * R], 1); c3, t3, u3 = ribbon(p, [0, 1, 0], .03); a.append(solid(c3, t3, zoo('plain', u3), like(c3, Tw, T), DYED))
            A.append(on(a))
        out['apron'] = A
        # lanyard: a ribbon round the neck and a card
        A = []
        for r in (7, 3):
            a = []; y0 = 1.10 * k; card = np.array([0, y0 - .045, max(hit(0, y, .03) for y in (y0, y0 - .045, y0 - .09)) + .014]); st = ['blue', 'red', 'dark', 'green', 'orange'][WHO.index(name) % 5]
            for x in (-1, 1):
                top = body[(np.abs(body[:, 0] - x * .07) < .03) & (np.abs(body[:, 2] - ny[2]) < .06), 1].max(); p = [[x * .062 * k, top + .006, ny[2] - .02]]
                for q in np.linspace(0, 1, r): y = (1 - q) * (1.40 * k) + q * y0; X = x * (.062 * (1 - q) + .004) * k; p.append([X, y, hit(X, y, .008) + .008])
                p = np.array(p); p[1:, 2] = np.maximum(p[1:, 2], np.interp(p[1:, 1], [y0, 1.40 * k], [card[2] - .003, p[1, 2]])); c3, t3, u3 = ribbon(p, [1, 0, 0], .016); a.append(raw(c3, t3, st, like(c3, Tw, T)))
            c3, t3, u3 = box(card, (.062, .092, .004)); f = np.all(np.abs(c3[t3][:, :, 2] - card[2] - .002) < 1e-6, 1); uvw = (c3[:, :2] - card[:2]) / [.062, .092] + .5; a.append(solid(c3, t3, swatch('badge', np.where((np.abs(c3[:, 2:3] - card[2] - .002) < 1e-6), uvw, .98)), like(c3, Tw, T), RAW, True)); [cling(b, T, Tn, Tf) for b in a[:-1]]; a[-1].fat[:] = Tf[np.argmin(np.linalg.norm(T - card, axis=1))]; A.append(a)
        A.append(A[1][:0] + [raw(*box(card, (.062, .092, .004))[:2], 'white', like(box(card, (.062, .092, .004))[0], Tw, T))]); out['lanyard'] = A
        # the courier's box, on two straps
        A = []; y1 = 1.50 * k; y0 = y1 - .44; zb = min(surface(co[trunk], 0, y, False, .08) for y in np.linspace(y0, y1 - .06, 5)); c = np.array([0, (y0 + y1) / 2, zb + .008 - .16])
        for l in range(3):
            c3, t3, u3 = box(c, (.43, .44, .32)); a = [outward(solid(c3, t3, zoo('box', u3), [(s2, .7), (s1, .3)], DYED, True), c)]
            if l < 2: st = [b for b in backpack(g, T, 0, Tw, Tn, Tf, hit)[3:] if len(b.co) == 24] if l == 0 else []; [b.part.fill(DYED) for b in st]; a += st
            A.append(a)
        out['box'] = A
    if name not in NOHAT: out['helmet'], out['cap'], out['toque'] = lid(name, g, d, co)
    return out
def lid(name, g, d, co):       # a bicycle helmet with its straps; a cap with a peak
    m = head_shape(d) & (co[:, 1] > J[g][IX['Head']][1] + .05); top = co[m][:, 1].max(); hy = J[g][IX['Head']][1]; brow = hy + (.138 if g == 'm' else .135); f = np.isin(np.arange(len(co)), np.unique(d['tri'][np.isin(d['mat'], [k for k, n in enumerate(d['mats']) if str(n).split('_')[-1].split('.')[0] == 'head'])])); S = co[f & (np.abs(co[:, 1] - brow) < .025)]; fore = np.percentile(S[np.abs(S[:, 0]) < .03, 2], 90); wide = np.clip(np.percentile(np.abs(S[:, 0]), 96), .070, .080) + .008; deep = .102; c = np.array([0, brow, fore + .006 - deep]); H = min(top + .016 - brow, .118); hb = [(IX['Head'], 1)]; hel, cap, toque = [], [], []; face = co[f & (np.abs(co[:, 0]) < .1)]
    for l, (r, k) in enumerate(((7, 25), (4, 11), (3, 7))):
        a = np.linspace(0, 2 * np.pi, k); W1, D1, H1 = wide + .020, deep + .022, H + .026; rim = 1 / np.sqrt((np.cos(a) / W1) ** 2 + (np.sin(a) / D1) ** 2); q = np.linspace(.12, np.pi / 2, r); prof = ([(-.004, .86, .9), (-.006, .97, .97)] if l == 0 else []) + [(H1 * np.sin(x), np.cos(x) ** .62, 1.) for x in q]; rows = []
        for y, s, v in prof: dip = (.022 * np.maximum(np.sin(a), 0) ** 2 - .030 * np.maximum(-np.sin(a), 0) ** 1.5 - .004) * max(0, 1 - max(y, 0) / H1); s2_ = s * (1 + .05 * np.maximum(-np.sin(a), 0) * max(0, 1 - y / H1)); rows.append(np.stack([np.cos(a) * rim * s2_, brow + y + dip, c[2] - .004 + np.sin(a) * rim * s2_], 1))
        P = np.array(rows); c2, t, uv = grid(P); v = np.concatenate([[.03, .06] if l == 0 else [], np.linspace(.12, .98, r)]).repeat(k); uv = np.stack([np.tile(np.linspace(0, 1, k), len(P)), v], 1); b = [outward(solid(c2, t, zoo('lid', uv), hb, SHELL), c)]
        if l == 0:
            chin = face[(np.abs(face[:, 0]) < .012) & (face[:, 1] < hy + .055) & (face[:, 1] > hy - .02)]; ch = chin[np.argmin(chin[:, 1] - .35 * chin[:, 2])] + [0, -.006, -.012]
            for x in (-1, 1):
                jaw = np.array([x * (np.percentile(np.abs(face[(np.abs(face[:, 1] - hy - .045) < .015) & (np.abs(face[:, 2] - c[2] - .01) < .03), 0]), 90) + .006), hy + .045, c[2] + .012])
                for z in (.040, -.045): c3, t3, u3 = ribbon([[x * (W1 - .010), brow + .004, c[2] + z], (np.array([x * (W1 - .010), brow, c[2] + z]) + jaw) / 2 + [x * .004, 0, 0], jaw], [0, .1, 1], .012); b.append(raw(c3, t3, 'black', hb))
                mid = (jaw + ch) / 2 + [x * .012, -.006, .004]; c3, t3, u3 = ribbon([jaw, mid, ch], [0, .5, 1], .012); b.append(raw(c3, t3, 'black', hb))
        hel.append(b)
        W2, D2, H2 = wide + .008, deep + .007, min(H, .102); rim = 1 / np.sqrt((np.cos(a) / W2) ** 2 + (np.sin(a) / D2) ** 2); prof = [(-.018, 1.), (.030, 1.02)] + [(.03 + (H2 - .03) * np.sin(x), 1.02 * np.cos(x) ** .74) for x in np.linspace(.3, np.pi / 2, r - 1)]; P = np.array([np.stack([np.cos(a) * rim * s, np.full(k, brow + y), c[2] + np.sin(a) * rim * s], 1) for y, s in prof]); c2, t, uv = grid(P); b = [outward(solid(c2, t, zoo('plain', uv), hb, SHELL), c)]; n = (9, 5, 3)[l]; a2 = np.linspace(np.pi * .16, np.pi * .84, n); r2 = 1 / np.sqrt((np.cos(a2) / W2) ** 2 + (np.sin(a2) / D2) ** 2); e = np.sin(np.linspace(0, np.pi, n)) ** .6; inn = np.stack([np.cos(a2) * r2, np.full(n, brow - .014), c[2] + np.sin(a2) * r2], 1); o = inn + np.stack([0 * a2, -.022 * e, .074 * e], 1); mid = (inn + o) / 2 + [0, .005, 0]; c3, t3, u3 = grid(np.stack([inn, mid, o], 0)); b.append(solid(c3, t3, zoo('plain', u3), hb, SHELL)); cap.append(b); prof = [(-.006, 1.0), (.03, 1.015), (.072, 1.02), (.086, .97), (.091, .80), (.093, 0.)] if l < 2 else [(-.006, 1.), (.08, 1.01), (.093, 0.)]; P = np.array([np.stack([np.cos(a) * rim * s, brow + y - .02 * np.maximum(-np.sin(a), 0) * (y < .1), c[2] + np.sin(a) * rim * s], 1) for y, s in prof]); c2, t, uv = grid(P); toque.append([outward(solid(c2, t, zoo('plain', uv), hb, SHELL), c)])
    return hel, cap, toque
def hardhat(g):       # a builder's hat, one for all heads of a rig: it stands off the head anyhow. A plain dome and a brim, longer in front
    who = [n for n in WHO if n not in NOHAT and 'Child' not in n and ('Female' in n) == (g == 'f')]; hy = J[g][IX['Head']][1]; brow = hy + (.138 if g == 'm' else .135); fore, wide, top = [], [], []
    for n in who:
        d = np.load(f'{W}/lod/{n}_0.npz'); d = {k: d[k] for k in d.files}; co = grown(n, d); f = np.isin(np.arange(len(co)), np.unique(d['tri'][np.isin(d['mat'], [k for k, q in enumerate(d['mats']) if str(q).split('_')[-1].split('.')[0] == 'head'])])); S = co[f & (np.abs(co[:, 1] - brow) < .025)]; fore.append(np.percentile(S[np.abs(S[:, 0]) < .03, 2], 90)); wide.append(np.percentile(np.abs(S[:, 0]), 96)); top.append(co[f & (np.abs(co[:, 0]) < .03)][:, 1].max())
    deep = .114; cz = np.median(fore) + .010 - deep; W1 = np.clip(np.max(wide), .074, .086) + .017; H = np.clip(np.max(top) + .024 - brow, .115, .150); c = np.array([0, brow, cz]); hb = [(IX['Head'], 1)]; out = []; print('hard hat', g, len(who), 'fore', np.round([min(fore), max(fore)], 3), 'half width', round(W1, 3), 'height', round(H, 3))
    for r, k in ((7, 25), (4, 13), (3, 7)):
        a = np.linspace(0, 2 * np.pi, k); e = 1 / np.sqrt((np.cos(a) / W1) ** 2 + (np.sin(a) / deep) ** 2); fr = np.maximum(np.sin(a), 0) ** 4; lip = .011 + .034 * fr; at = lambda s, y: np.stack([np.cos(a) * (e + s), brow + y - .008 * np.maximum(-np.sin(a), 0), cz + np.sin(a) * (e + s)], 1)
        dome = [np.stack([np.cos(a) * e * s, brow + y + (.005 * np.exp(-(np.cos(a) * e * s / .016) ** 2) * (y > .05)) - .008 * np.maximum(-np.sin(a), 0) * (1 - y / H), cz + np.sin(a) * e * s], 1) for y, s in [(-.004 + (H + .004) * np.sin(x), np.cos(x) ** .56) for x in np.linspace(0, np.pi / 2, r)]]; b = []
        for rows in (dome, [at(-.008, -.010), at(lip, -.013 - .010 * fr), at(lip, -.008 - .010 * fr), at(-.002, -.002)]): c2, t, uv = grid(np.array(rows)); b.append(outward(solid(c2, t, zoo('plain', uv), hb, SHELL), c + [0, 0 if rows is dome else -.0, 0]) if rows is dome else solid(c2, t, zoo('plain', uv), hb, SHELL))
        out.append(b)
    return out
def rigid(g, clip, col, bone, co):       # places something of the pose of a clip back on the body as modelled
    (R, p), i = CL_OUT[g][clip][0], IX[bone]; return (co - p[col, i]) @ R[col, i] + J[g][i]
def tools(g):
    s0 = PS.SIZES[g][1]; out = {}; G = [(IX['Grip'], 1)]; j0 = J[g][IX['Grip']]; L = [(IX['L Hand'], 1)]; r = [(IX['R Hand'], 1)]; A = []       # broom: its own bone (Grip) runs from the head up the stick
    for l in range(3):
        k = (6, 4, 3)[l]; a = [raw(*tube([[0, .05, 0], [0, 1.44 / s0, 0]], .013, k)[:2], 'wood', G)]; a += [raw(*box([0, .055, 0], (.34, .045, .06))[:2], 'red', G, flat=True)]; c, t, _ = box([0, .0, 0], (.36, .09, .075)); c[c[:, 1] > 0, 0] *= .92; c[c[:, 1] > 0, 2] *= .7; a.append(raw(c, t, 'straw', G, flat=True)); [setattr(b, 'co', b.co + j0) for b in a]; A.append(a)
    out['broom'] = A; A = []; hold = lambda clip, col, side: (lambda b: (b.held(side), b.R[IX[side + ' Hand']]))(PS.Body(g, CL_OUT[g][clip][0][0][col], CL_OUT[g][clip][0][1][col]))
    f = 16; h, Rh = hold('ladle 1', f, 'R'); q, _ = hold('ladle 1', f, 'L'); q = CL_OUT[g]['ladle 1'][0][1][f, IX['L Hand']] * .25 + CL_OUT[g]['ladle 1'][0][1][f, IX['L Finger2']] * .75
    for l in range(3):       # ladle in the right hand, bowl on the left
        k = (6, 4, 3)[l]; n = (11, 7, 5)[l]; tip = h + np.array([.045, -.19, .055]); st = tube([h + [-.03, .10, -.03], h, tip], .0055, k); a = [raw(rigid(g, 'ladle 1', f, 'R Hand', st[0]), st[1], 'steel', r)]
        def bowl(c, r0, h0, m): an = np.linspace(0, 2 * np.pi, n); return grid(np.array([[[c[0] + np.cos(x) * r0 * e, c[1] + y * h0, c[2] + np.sin(x) * r0 * e] for x in an] for y, e in ((0, .45), (.35, .85), (1, 1), (.75, .93), (.74, .0))[:m]]))
        c, t, _ = bowl(tip + [0, -.02, 0], .042, .035, 3); a.append(raw(rigid(g, 'ladle 1', f, 'R Hand', c), t, 'steel', r)); c, t, _ = bowl(q + [0, .030, .02], .075, .055, 5); m = len(t) - 2 * (n - 1); a += [raw(rigid(g, 'ladle 1', f, 'L Hand', c), t[:m], 'white', L), raw(rigid(g, 'ladle 1', f, 'L Hand', c), t[m:], 'soup', L)]; A.append(a)
    out['ladle'] = A; A = []; h, _ = hold('picker', 0, 'R'); u = unit3(np.array([-.10, .80, -.42]))
    for l in range(3): k = (6, 4, 3)[l]; tip = h - u * .84; st = tube([h + u * .10, tip], .008, k); a = [raw(rigid(g, 'picker', 0, 'R Hand', st[0]), st[1], 'steel', r)]; a += [raw(rigid(g, 'picker', 0, 'R Hand', c), t, n, r, flat=True) for c, t, n in ((*box(h + u * .06, (.03, .10, .035))[:2], 'dark'), (*box(tip + [0, -.02, .012], (.05, .07, .012))[:2], 'orange'), (*box(tip + [0, -.02, -.018], (.05, .07, .012))[:2], 'orange'))]; A.append(a)
    out['picker'] = A; return out
unit3 = lambda v: v / np.linalg.norm(v)
# ---- the pram: a light folding one
def pram(lod):
    B = []; st = [(0, 1)]; n = (14, 8, 5)[lod]
    for x, z, r in ((.23, -.25, .125), (-.23, -.25, .125), (.20, .36, .085), (-.20, .36, .085)):
        a = np.linspace(0, 2 * np.pi, n + 1)[:-1]; ring = np.stack([0 * a, np.cos(a) * r, np.sin(a) * r], 1)
        for s in (-1, 1): c = np.array([x + s * .018, r, z]); co = np.concatenate([ring + c, [c]]); uv = np.concatenate([np.stack([.5 + .47 * np.sin(a), .5 + .47 * np.cos(a)], 1), [[.5, .5]]]); t = [(k, (k + 1) % n, n) if s < 0 else ((k + 1) % n, k, n) for k in range(n)]; B.append(outward(solid(co, t, zoo('tyre', uv), st, 0), np.array([x, r, z])))
        P = np.stack([np.concatenate([ring, ring[:1]]) + [x - .018, r, z], np.concatenate([ring, ring[:1]]) + [x + .018, r, z]], 0); co, t, uv = grid(P); B.append(outward(solid(co, t, zoo('phone', uv * .3 + .3), st, 0), np.array([x, r, z])))
    k = (6, 4, 3)[lod]
    for x in (-1, 1): B += [solid(*tube_uv([[x * .24, 1.03, -.46], [x * .24, .99, -.42], [x * .235, .60, -.08], [x * .20, .13, .36]], .012, k, 'phone'), st, 0), solid(*tube_uv([[x * .24, .60, -.08], [x * .235, .35, -.18], [x * .23, .125, -.25]], .011, k, 'phone'), st, 0)]
    B.append(solid(*tube_uv([[-.24, 1.03, -.46], [-.12, 1.035, -.47], [.12, 1.035, -.47], [.24, 1.03, -.46]], .016, k, 'phone'), st, 0)); prof = np.array([[1.00, -.27], [.80, -.21], [.60, -.13], [.50, -.03], [.49, .12], [.51, .22], [.40, .30], [.28, .34]])
    def sheet(x0, x1, prof, tex, both=True, part=ALWAYS): P = np.array([[[x, y, z] for x in np.linspace(x0, x1, 4 if lod == 0 else 2)] for y, z in prof]); co, t, uv = grid(P); q = solid(co, t, zoo(tex, uv), st, part); B.extend([q, Bit(q.co, q.tri[:, ::-1], q.uv[:, ::-1], -q.nor[:, ::-1], q.bi, q.bw, part)] if both else [q])
    sheet(-.19, .19, prof if lod < 2 else prof[::2], 'cloth')
    for x in (-.19, .19):
        out = prof[:6]; inn = np.array([[.98, -.10], [.80, -.02], [.68, .04], [.66, .10], [.64, .17], [.60, .24]]); P = np.stack([np.stack([np.full(6, x), out[:, 0], out[:, 1]], 1), np.stack([np.full(6, x), inn[:, 0], inn[:, 1]], 1)], 1); co, t, uv = grid(P); q = solid(co, t, zoo('cloth', uv), st, ALWAYS); B += [q, Bit(q.co, q.tri[:, ::-1], q.uv[:, ::-1], -q.nor[:, ::-1], q.bi, q.bw, ALWAYS)]
    r, c = (8, 9) if lod == 0 else (5, 5) if lod == 1 else (3, 3); rows = []
    for i in range(r): a = np.radians(np.interp(i / (r - 1), [0, 1], [200, 62])); rows.append([[.205 * np.sin(b) , .80 + .30 * np.sin(a) * (.55 + .45 * np.cos(b) ** .5), -.10 + .30 * np.cos(a)] for b in np.linspace(-np.pi / 2 * .98, np.pi / 2 * .98, c)])
    co, t, uv = grid(np.array(rows)); q = solid(co, t, zoo('cloth', uv), st, ALWAYS); B += [q, Bit(q.co, q.tri[:, ::-1], q.uv[:, ::-1], -q.nor[:, ::-1], q.bi, q.bw, ALWAYS)]
    if lod < 2: sheet(-.17, .17, np.array([[.34, -.22], [.24, -.18], [.23, .14], [.32, .20]]), 'phone', True, 0); a = np.linspace(0, np.pi, 6); b = np.linspace(0, 2 * np.pi, 9); P = np.array([[[.13 * np.sin(q) * np.cos(w), .62 + .09 * np.sin(q) * np.sin(w) - .10 * (q / np.pi - .5), -.02 + .22 * -np.cos(q)] for w in b] for q in a]); co, t, uv = grid(P); B.append(outward(solid(co, t, zoo('knit', uv), st, 0), co.mean(0)))       # a blanket with somebody asleep under it
    return B
def animal(name, lod, wf, tex, extra={}, lut=None, tweak=None):
    d = np.load(f"{W}/lod/{extra.get('file', name)}_{lod}.npz"); d = {k: d[k] for k in d.files}; d = tweak(d) if tweak else d; mats = list(d['mats']); keep = np.isin(d['mat'], [k for k, m in enumerate(mats) if tex(m)]); tri = d['tri'][keep]; mt = d['mat'][keep]; uv = d['uv'][keep]; UV = np.zeros_like(uv)
    for k, m in enumerate(mats):
        if tex(m): n = tex(m); UV[mt == k] = zoo(n, uv[mt == k]) if isinstance(n, str) else zoo(n[0], np.full_like(uv[mt == k], n[1]))
    co = d['co']; N = d['nor'][keep] if not tweak else smooth(co, d['tri'])[tri]
    if lut is not None: full = np.zeros((len(co), 64)); [np.add.at(full, (np.arange(len(co)), lut[np.maximum(d['bi'][:, k], 0)]), d['bw'][:, k] * (d['bi'][:, k] >= 0)) for k in range(8)]
    else: full = wf(co)
    o = np.argsort(-full, 1)[:, :4]; bw = np.take_along_axis(full, o, 1); bw = np.clip(bw, 0, 1); bw /= bw.sum(1, keepdims=True); return [Bit(co, tri, UV, N, o, bw)]
# ---- write it all down
V = {k: [] for k in ('pos', 'nor', 'uv', 'bone', 'wgt', 'part', 'mix', 'band', 'vest')}; IDX = []; table = []; nv = ni = 0
def octa(n): n = n / (np.abs(n).sum(-1, keepdims=True) + 1e-12); a = np.where(n[..., 2:3] < 0, (1 - np.abs(n[..., [1, 0]])) * np.where(n[..., :2] >= 0, 1, -1), n[..., :2]); return np.round(a * 127).astype('i1')
def put(name, lod, bits):
    global nv, ni
    C = {k: [] for k in ('co', 'nor', 'uv', 'bi', 'bw', 'part', 'fat', 'band', 'vest', 'side')}
    for b in bits: f = b.tri.reshape(-1); C['co'].append(b.co[f]); C['nor'].append(b.nor.reshape(-1, 3)); C['uv'].append(b.uv.reshape(-1, 2)); C['bi'].append(np.maximum(b.bi[f], 0)); C['bw'].append(b.bw[f]); C['part'].append(b.part[f]); C['fat'].append(b.fat[f]); C['band'].append(b.band[f]); C['vest'].append(b.vest[f] if hasattr(b, 'vest') else np.ones(len(f), 'u1')); C['side'].append(b.side[f] if hasattr(b, 'side') else np.zeros(len(f), 'u1'))
    C = {k: np.concatenate(v) for k, v in C.items()}; lo, hi = C['co'].min(0), C['co'].max(0); pos = np.round((C['co'] - lo) / (hi - lo + 1e-9) * 65535).astype('u2'); nor = octa(C['nor']); uv = np.round(np.clip(C['uv'], 0, 1) * 65535).astype('u2'); w = np.round(C['bw'] * 255).astype(int); w[:, 0] += 255 - w.sum(1); w = np.clip(w, 0, 255).astype('u1'); px = np.minimum((C['uv'] * [AW, AH]).astype(int), [AW - 1, AH - 1]); cloth = MASK[px[:, 1], px[:, 0], 0] / 255 * (C['part'] == 0); mix = (np.round(np.clip(C['fat'], 0, 1) * 15) + 16 * np.round(cloth * 15)).astype('u1'); band = np.clip(np.round(C['band'] * 8), 0, 255).astype('u1'); part = C['part'].astype('u1')
    key = np.concatenate([pos.astype('i8'), nor.astype('i8'), uv.astype('i8') // 4, part[:, None].astype('i8')], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); order = np.full(len(first), -1); seen = 0       # vertices in the order the triangles meet them
    u, f = np.unique(inv, return_index=True); rank = np.argsort(f); order[rank] = np.arange(len(rank)); first = first[rank]; ix = order[inv]
    for k, a in (('pos', pos), ('nor', nor), ('uv', uv), ('bone', C['bi'].astype('u1')), ('wgt', w), ('part', part), ('mix', mix), ('band', band), ('vest', C['vest'].astype('u2') + 64 * C['side'].astype('u2'))): V[k].append(a[first])
    assert len(first) < 65536; IDX.append(ix.astype('u2')); table.append([name, lod, nv, len(first), ni, len(ix), *lo.round(5).tolist(), *(hi - lo).round(5).tolist()]); nv += len(first); ni += len(ix)
CL_OUT = {g: CL.make(g) for g in 'mf'}; [CL_OUT[g].update({k: v for k, v in PS.make(g, CL_OUT[g]).items() if k not in CL_OUT[g]}) for g in 'mf']; rows = 0; T = []; meta = {'figures': {}, 'rigs': {}, 'own': own}
def rig(name, clips, joints, names, order=None):
    global rows
    col = 0; info = {}; parts = []
    for k in clips: R, p, n, dist, dur = clips[k]; q = Q.from_matrix(R.reshape(-1, 3, 3)).as_quat().reshape(*R.shape[:2], 4); s = np.ones((len(q), q.shape[1])); [s.__setitem__(f, np.where((q[f] * q[f - 1]).sum(-1) * s[f - 1] < 0, -1, 1)) for f in range(1, len(q))]; q = q * s[..., None]; J_ = np.asarray(joints); parts.append(np.concatenate([q, p - np.einsum('fbij,bj->fbi', R, J_)], -1)); info[k] = [col, n, round(dist, 4), round(dur, 4)]; col += len(R)
    A = np.concatenate(parts); meta['rigs'][name] = {'row': rows, 'bones': len(names), 'cols': col, 'clips': info, 'joints': np.asarray(joints).round(4).tolist(), 'names': list(names)}; rows += len(names); T.append(A)
if __name__ == '__main__':
    for g in 'mf': rig(g, {k: (*(A if k[:5] == 'sweep' else CL.grip(g, *A)), len(A[0]) - 1, t, d) for k, (A, t, d) in CL_OUT[g].items()}, J[g], CL.BONES)
    lab = 'Dog_GermanShepard_01'; bg, lb = RG.dog(f'{W}/lod/Dog_Beagle_01_0.npz', .62, .66); sh, ls = RG.dog(f'{W}/lod/{lab}_0.npz', .92, .92); wing = {'gullfly': (.678, .308), 'pigeonfly': (.334, .17), 'parrot': (.253, .143)}
    for n, r in (('beagle', bg), ('shepherd', sh), ('pigeon', RG.bird(.23, .07, [0, .15, .085], [.022, .065, .01])), ('gull', RG.bird(.42, .15, [0, .28, .10], [.035, .13, .0])), *((k, RG.flyer(*v)) for k, v in wing.items()), ('sealion', RG.sealion())): rig(n, r.clips, r.J, r.names)
    rig('still', {'still': (np.tile(np.eye(3), (2, 1, 1, 1)), np.zeros((2, 1, 3)), 1, 0, 1)}, [[0, 0, 0]], ['Root'])
    fig = lambda n, r, **k: meta['figures'].__setitem__(n, {'rig': r, **k})
    for n in WHO:
        g = 'f' if 'Female' in n else 'm'; fig(n, g, hat=n not in NOHAT); [put(n, l, person(n, l)) for l in range(3)]
        for k, bits in gear(n, g).items(): fig(f'{n}+{k}', g); [put(f'{n}+{k}', l, b) for l, b in enumerate(bits)]
    for g in 'mf':
        for k, bits in {**tools(g), 'hardhat': hardhat(g)}.items(): fig(f'{g}+{k}', g); [put(f'{g}+{k}', l, b) for l, b in enumerate(bits)]
    def tilt(d):       # a pigeon carries its tail clear of the ground
        c = d['co']; f = RG.step(.045, .075, c[:, 1])[:, None]; a = RG.rot(x=.26); q = (c - [0, .07, 0]) @ a.T + [0, .07, 0]; d['co'] = c * (1 - f) + q * f; return d
    def lion(d):       # thicker neck, smaller head than the model
        c = d['co'].copy(); u = RG.step(.45, .62, c[:, 1]) * (np.abs(c[:, 0]) < .34) * (c[:, 2] > .2); hd = RG.step(.74, .86, c[:, 1]) * (c[:, 2] > .2); ax = np.stack([0 * c[:, 0], c[:, 1], np.interp(c[:, 1], [.4, .66, .9, 1.1], [.46, .56, .62, .62])], 1); k = 1 + .22 * u * (1 - hd) - .06 * hd; c = ax + (c - ax) * k[:, None]; d['co'] = c; return d
    for l in range(3):
        put('beagle', l, animal('beagle', l, None, lambda m: 'beagle', {'file': 'Dog_Beagle_01'}, lb)); put('shepherd', l, animal('shepherd', l, None, lambda m: 'shepherd', {'file': lab}, ls)); put('lab', l, animal('lab', l, None, lambda m: 'lab', {'file': lab}, ls, RG.droop))
        put('pigeon', l, animal('pigeon', l, lambda c: RG.birdweights(c, .055, -.03, .145, .035, .02), lambda m: 'eyes' if m == 'pigeon_1' else 'pigeon', tweak=tilt)); put('gull', l, animal('gull', l, lambda c: RG.birdweights(c, .125, -.06, .27, .03, .03), lambda m: 'gull'))
        for k, v in wing.items(): put(k, l, animal(k, l, lambda c, v=v: RG.flyweights(c, *v), lambda m, k=k: k))
        put('sealion', l, animal('sealion', l, RG.sealionweights, lambda m: {'sealion_0': 'sealion', 'sealion_1': ('phone', .5)}.get(m), tweak=lion)); put('pram', l, pram(l))
    for n, r in (('beagle', 'beagle'), ('shepherd', 'shepherd'), ('lab', 'shepherd'), ('pigeon', 'pigeon'), ('gull', 'gull'), ('gullfly', 'gullfly'), ('pigeonfly', 'pigeonfly'), ('parrot', 'parrot'), ('sealion', 'sealion'), ('pram', 'still')): fig(n, r)
    A = {k: np.concatenate(v) for k, v in V.items()}; A['idx'] = np.concatenate(IDX); q = np.concatenate([np.round(np.concatenate([t[..., :4], t[..., 4:] / 4], -1) * 32767).astype('i4').transpose(1, 2, 0).reshape(-1, t.shape[0]) for t in T for t in [t]], 0) if 0 else None
    dl = []
    for t in T: z = np.round(np.concatenate([t[..., :4], t[..., 4:] / 4], -1) * 32767).astype('i4').transpose(1, 2, 0); z = np.concatenate([z[..., :1], np.diff(z, axis=-1)], -1); dl.append(((z + 32768) % 65536 - 32768).astype('i2').reshape(-1))
    A['move'] = np.concatenate(dl); meta['table'] = table
    def split(a, bits):       # small steps from one vertex to the next, low bytes and high bytes apart: this halves the file
        o = []
        for q in (a >> (16 - bits)).astype('i4').T: d = np.diff(q, prepend=0); z = ((d << 1) ^ (d >> 31)).astype('u2'); o += [(z & 255).astype('u1'), (z >> 8).astype('u1')]
        return np.concatenate(o)
    A['pos'] = split(A['pos'].reshape(-1, 3), 13); A['uv'] = split(A['uv'].reshape(-1, 2), 14); hw = []
    for t in table: a = A['idx'][t[4]:t[4] + t[5]].astype('i4'); hw.append(np.maximum.accumulate(np.concatenate([[-1], a[:-1]])) + 1 - a)       # how far back from the first vertex not used yet
    hw = np.concatenate(hw).astype('u2'); A['idx'] = np.concatenate([(hw & 255).astype('u1'), (hw >> 8).astype('u1')]); meta['rows'] = rows; head = {}; off = 0; blob = []
    for k, a in A.items():
        a = np.ascontiguousarray(a); pad = -off % 4; blob.append(b'\0' * pad); off += pad; head[k] = [a.dtype.name, off, int(a.size)]; b = a.tobytes(); blob.append(b); off += len(b)
    j = json.dumps({'meta': meta, 'arrays': head}, default=float, separators=(',', ':')).encode(); j += b' ' * (-(len(j)) % 4); raw = struct.pack('<I', len(j)) + j + b''.join(blob); open(OUT + '/crowd.bin', 'wb').write(gzip.compress(raw, 9)); print('vertices', nv, 'corners', ni, 'rows', rows, 'raw', len(raw) / 1e6, 'gz', os.path.getsize(OUT + '/crowd.bin') / 1e6); print(HATS); print({l: max(t[5] // 3 for t in table if t[1] == l) for l in range(3)}); print([(t[0], t[1], t[5] // 3) for t in table if t[1] != 1 or t[0] in ('pram', 'sealion')])
    if '--mesh' not in sys.argv:
        Image.fromarray(at['A']).save(W + '/out/c.png'); n = np.zeros((AH // 2, AW // 2, 3), 'u1'); h = np.asarray(Image.fromarray(np.dstack([at['N'], np.full(at['N'].shape[:2] + (1,), 128, 'u1')])).resize((AW // 2, AH // 2), Image.BOX)); Image.fromarray(h).save(W + '/out/n.png'); Image.fromarray(at['M']).resize((AW // 2, AH // 2), Image.BOX).save(W + '/out/m.png')
        for a, b, q in (('c', 'colour', ['-q', '80', '-alpha_q', '70', '-exact', '-sharp_yuv']), ('n', 'detail', ['-q', '78']), ('m', 'mask', ['-q', '70'])): subprocess.run(['cwebp', '-quiet', '-m', '6', *q, f'{W}/out/{a}.png', '-o', f'{OUT}/{b}.webp'], check=True); print(b, os.path.getsize(f'{OUT}/{b}.webp') / 1e6)
