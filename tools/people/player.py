"""The player's own figure, step 2: bones, weights and movement. .venv/bin/python tools/people/player.py <work folder>      (step 1: player_fit.py)
Writes public/people/player.bin: the meshes of the fit (their pictures are the rider's, public/rider/*_{col,nor,orm}.webp), 4 bones a vertex, joints, recordings as turns relative to the parent.
Axes of the page: x right, y up, looking along -z; origin between the feet. A bone's turn is "from the fit to now"."""
import sys, os, json, gzip, numpy as np
W = sys.argv[1]; ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clips as C; from scipy.spatial.transform import Rotation as Q, Slerp
unit = lambda a: a / (np.linalg.norm(a) + 1e-12); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
# ---- bones: those that move by themselves (recorded), then those that follow
MOVE = ['pelvis', 'spine', 'spine1', 'spine2', 'neck', 'head'] + [b + s for s in 'LR' for b in ('clav', 'uarm', 'farm', 'hand', 'thigh', 'shin', 'foot', 'toe')]
PARENT = {'spine': 'pelvis', 'spine1': 'spine', 'spine2': 'spine1', 'neck': 'spine2', 'head': 'neck', 'bag': 'spine2'}
for s in 'LR': PARENT |= {b + s: (p + s if p != 'spine2' and p != 'pelvis' else p) for b, p in (('clav', 'spine2'), ('uarm', 'clav'), ('farm', 'uarm'), ('hand', 'farm'), ('thigh', 'pelvis'), ('shin', 'thigh'), ('foot', 'shin'), ('toe', 'foot'))}
FING = [f'{f}{k}' for f in ('thumb', 'point', 'middle', 'ring', 'pink') for k in (1, 2, 3)]
BONES = MOVE + ['bag'] + [b + s for s in 'LR' for b in ['shoulder', 'elbow', 'farmB', 'farmC', 'hip', 'knee'] + FING]; ID = {b: i for i, b in enumerate(BONES)}
RB = {'pelvis': 'Pelvis', 'spine': 'Spine', 'spine1': 'Spine1', 'spine2': 'Spine2', 'neck': 'Neck', 'head': 'Head'} | {b + s: f'{s} {r}' for s in 'LR' for b, r in (('clav', 'Clavicle'), ('uarm', 'UpperArm'), ('farm', 'Forearm'), ('hand', 'Hand'), ('thigh', 'Thigh'), ('shin', 'Calf'), ('foot', 'Foot'), ('toe', 'Toe0'))}
M = json.load(open(f'{W}/player/fit.json')); A = dict(np.load(f'{W}/player/fit.npz')); OLD = {b: i for i, b in enumerate(M['bones'])}
TURN = np.diag([-1., 1, -1]); G = {b: TURN @ C.J['m'][C.IX[r]] for b, r in RB.items()}      # the recordings' skeleton in the axes of the page
FJ = {k: np.array(p) for k, p in M['joints'].items() if isinstance(p, list)}; GROUND = FJ['anL'][1] - .098; BACK = FJ['pelvis'][2]; DOWN = G['footL'][1] - .098      # DOWN: their ankles are that much higher
place = lambda p: p - np.array([0, GROUND, BACK])
J = {'pelvis': place(FJ['pelvis'])}; neck, top = place(FJ['neck']), G['neck']; k = (neck[1] - J['pelvis'][1]) / (top[1] - G['pelvis'][1])
for b in ('spine', 'spine1', 'spine2'): t = (G[b][1] - G['pelvis'][1]) / (top[1] - G['pelvis'][1]); J[b] = J['pelvis'] * (1 - t) + neck * t + [0, 0, .012 * np.sin(np.pi * t)]
J['neck'], J['head'], J['bag'] = neck, place(FJ['head']), J['spine2']
for s, x in (('L', -1), ('R', 1)):
    for b, q in (('uarm', 'sh'), ('farm', 'el'), ('hand', 'wr'), ('thigh', 'hip'), ('shin', 'kn'), ('foot', 'an')): J[b + s] = place(FJ[q + s])
    J['clav' + s] = np.array([x * .045, J['uarm' + s][1] + .02, J['uarm' + s][2]]); J['toe' + s] = J['foot' + s] + G['toe' + s] - G['foot' + s]; J['toe' + s][1] = .012
    for b, q in (('shoulder', 'uarm'), ('elbow', 'farm'), ('farmB', 'farm'), ('farmC', 'farm'), ('hip', 'thigh'), ('knee', 'shin')): J[b + s] = J[q + s]
    for f in FING: q = np.array(M['knots'][f]); J[f + s] = place(np.array([q[0] * -x, q[2], -q[1]]))      # knots: a left hand in Blender's axes
# ---- how the recordings' rest and the fit differ, bone by bone: only the arms do
def frame(d, side): d = unit(d); z = unit(side - d * (side @ d)); return np.stack([d, np.cross(z, d), z], 1)
def palm(a, b, m, w): x = unit(b - a); f = unit((m - w) - x * ((m - w) @ x)); return np.stack([x, f, np.cross(x, f)], 1)
d0 = np.load(f'{W}/npz/m_m_run_fast_01.npz'); av = np.load(f'{W}/lod/Male_Adult_20_0.npz'); an = [str(b) for b in av['bones']]; rb = lambda n: TURN @ C.C @ av['rest'][an.index(n)][:3, 3]; FIX = {b: np.eye(3) for b in MOVE}
for s in 'LR':
    u, f, U, F = G['farm' + s] - G['uarm' + s], G['hand' + s] - G['farm' + s], J['farm' + s] - J['uarm' + s], J['hand' + s] - J['farm' + s]; FIX['uarm' + s] = frame(U, np.cross(U, F)) @ frame(u, np.cross(u, f)).T; FIX['farm' + s] = frame(F, np.cross(U, F)) @ frame(f, np.cross(u, f)).T
    kn = [rb(f'{s} Finger{i}') for i in (1, 2, 3, 4)] if f'{s} Finger1' in an else None; mine = [J[f'{q}1{s}'] for q in ('point', 'middle', 'ring', 'pink')]
    if kn is None: raise SystemExit(f'no fingers in {an}')
    FIX['hand' + s] = palm(mine[0], mine[3], np.mean(mine, 0), J['hand' + s]) @ palm(kn[0], kn[3], np.mean(kn, 0), rb(f'{s} Hand')).T
# ---- weights
def nape(p):
    """How chest, neck and head share the skin between collar and jaw: by height, the throat sooner, so that it bends as one piece."""
    t = 2 * step(J['neck'][1] - .03, 1.505, p[:, 1] + .55 * np.clip(-(p[:, 2] - J['neck'][2]) - .015, 0, .2)); return np.clip(1 - t, 0, 1), 1 - np.abs(t - 1), np.clip(t - 1, 0, 1)
def weights(name):
    p = A[name + '_pos'].reshape(-1, 3) * M[name]['scale'] / 32767 - [0, GROUND, BACK]; n = len(p); o = np.zeros((n, len(OLD))); np.put_along_axis(o, A[name + '_bone'].reshape(-1, 4).astype(int), 0, 1); w4 = A[name + '_weight'].reshape(-1, 4) / 255.; b4 = A[name + '_bone'].reshape(-1, 4).astype(int); [np.add.at(o, (np.arange(n), b4[:, i]), w4[:, i]) for i in range(4)]; o /= o.sum(1, keepdims=True); w = np.zeros((n, len(BONES))); y = p[:, 1]; old = lambda *k: o[:, [OLD[q] for q in k]].sum(1); mid3 = lambda t: (np.clip(1 - 2 * t, 0, 1), 1 - np.abs(2 * t - 1), np.clip(2 * t - 1, 0, 1))
    trunk = old('chest') + (old('pelvis') if name in ('jacket', 'arms') or name == 'shade' else 0); keep = trunk.copy()
    if name == 'shade': trunk = np.where(old('thighL', 'thighR') > 0, old('chest'), trunk)
    ladder = [J['spine'][1] + .01, J['spine1'][1], J['spine2'][1] - .01]; up = [step(h - .055, h + .055, y) for h in ladder]; share = [1 - up[0], up[0] * (1 - up[1]), up[1] * (1 - up[2]), up[2]]
    if name == 'head': share = [0, 0, 0, 1]
    for b, q in zip(('pelvis', 'spine', 'spine1', 'spine2'), share): w[:, ID[b]] += trunk * q
    if name != 'jacket' and name != 'arms': w[:, ID['pelvis']] += old('pelvis') - (keep - old('chest') if name == 'shade' else 0) * (trunk > old('chest'))
    for s, x in (('L', -1), ('R', 1)):
        c = step(.05, .125, p[:, 0] * x) * step(J['uarm' + s][1] - .16, J['uarm' + s][1] - .02, y) * (name != 'head') * .8; m = w[:, ID['spine2']] * c; w[:, ID['spine2']] -= m; w[:, ID['clav' + s]] += m
        w[:, ID['shoulder' + s]] += old('clav' + s); fa, u = old('farmA' + s, 'farmB' + s, 'farmC' + s), old('uarm' + s); t = fa / np.maximum(fa + u, 1e-9); a, b, c = mid3(t); al = (J['hand' + s] - J['farm' + s]); far = step(.0, .11, (p - J['farm' + s]) @ unit(al)); c, b = c + b * far * (t > .5), b * (1 - far * (t > .5)); w[:, ID['uarm' + s]] += (fa + u) * a; w[:, ID['elbow' + s]] += (fa + u) * b; q = (fa + u) * c / np.maximum(fa, 1e-9)
        for v, z in (('farm', 'farmA'), ('farmB', 'farmB'), ('farmC', 'farmC')): w[:, ID[v + s]] += old(z + s) * q
        w[:, ID['hand' + s]] += old('hand' + s)
        for f in FING: w[:, ID[f + s]] += old(f + s)
        th, sh = old('thigh' + s), old('shin' + s); a, b, c = mid3(sh / np.maximum(sh + th, 1e-9)); w[:, ID['shin' + s]] += (sh + th) * c; w[:, ID['knee' + s]] += (sh + th) * b; w[:, ID['thigh' + s]] += (sh + th) * a
        toe = step(-.030, .022, -(p - J['toe' + s])[:, 2] * np.cos(.23)); w[:, ID['foot' + s]] += old('foot' + s) * (1 - toe); w[:, ID['toe' + s]] += old('foot' + s) * toe
    if name == 'jeans':      # the hem lies on the shoe: wide enough for the heel, and goes half with the foot
        for s in 'LR':
            on = w[:, ID['shin' + s]] > .5; c, b = J['foot' + s], unit(np.array([-.225 if s == 'R' else .225, 0, .974])); u = (p - c)[:, [0, 2]] @ b[[0, 2]]; k = on * np.clip(1 - (y - .07) / .09, 0, 1); p[:, 0] += k * .24 * np.clip(u, 0, None) * b[0]; p[:, 2] += k * .24 * np.clip(u, 0, None) * b[2]; m = w[:, ID['shin' + s]] * np.clip(1 - (y - .045) / .08, 0, 1) * .4; w[:, ID['shin' + s]] -= m; w[:, ID['foot' + s]] += m
    if name in ('jeans', 'shade'):      # between hip and thigh: half the turn
        for s in 'LR':
            i, h, q = ID['thigh' + s], ID['hip' + s], ID['pelvis']; T = w[:, i] / np.maximum(w[:, i] + w[:, q], 1e-9); on = (w[:, i] > 0) & (w[:, q] > 0); a, b, c = mid3(T); s0 = w[:, i] + w[:, q]; w[:, h] = np.where(on, s0 * b, 0); w[:, i] = np.where(on, s0 * c, w[:, i]); w[:, q] = np.where(on, s0 * a, w[:, q])
    if name in ('head', 'shade'):      # the skin of the neck; helmet, its straps and the ears go with the head
        h = old('head'); lo = h > 0; skin = lo & (np.abs(p[:, 0]) < .0835)
        if name == 'head': k = np.zeros(n, bool); k[np.unique(A['head_idx'][:M['head']['split'] * 3])] = True; skin = k & (np.abs(p[:, 0]) < .0835); lo = lo | skin
        a, b, c = [np.where(skin, v, v1) for v, v1 in zip(nape(p), (0, 0, 1))]; hh = h + (old('chest') if name == 'head' else 0); w[:, ID['head']] += np.where(lo, hh * c, 0); w[:, ID['neck']] += np.where(lo, hh * b, 0); w[:, ID['spine2']] += np.where(lo, hh * a - (old('chest') if name == 'head' else 0), 0)
    if name == 'arms':      # the sewn edge above the elbow belongs to the sleeve, though the coat hangs close by
        for s, x in (('L', -1), ('R', 1)):
            on = p[:, 0] * x > 0; body = [ID[q] for q in ('pelvis', 'spine', 'spine1', 'spine2')] + [ID['shoulder' + s], ID['clav' + s]]; w[on, ID['uarm' + s]] += w[np.ix_(on, body)].sum(1); w[np.ix_(on, body)] = 0
    if name in ('jacket', 'arms', 'shade'):      # round the shoulder only half the turn of the arm: no peak when it swings back
        for s in 'LR':
            a = J['uarm' + s]; f = (p - a) @ unit(J['farm' + s] - a); m = w[:, ID['uarm' + s]] * (1 - step(.05, .26, f)); w[:, ID['uarm' + s]] -= m; w[:, ID['shoulder' + s]] += m
    w[:, ID['bag']] += old('bag'); w = np.clip(w, 0, None); bad = np.abs(w.sum(1) - 1); assert bad.max() < .02, (name, bad.max(), p[bad.argmax()]); i = np.argsort(-w, 1)[:, :4]; r = np.take_along_axis(w, i, 1); r /= r.sum(1, keepdims=True); q = np.round(r * 255).astype(int); q[:, 0] += 255 - q.sum(1); return p, i.astype(np.uint8), q.astype(np.uint8)
def shirt():
    """What one sees between collar and neck: a dark shirt, closed, so that nobody looks through the coat. A tube of rings inside the collar."""
    q = A['jacket_pos'].reshape(-1, 3) * M['jacket']['scale'] / 32767 - [0, GROUND, BACK]; k = A['head_pos'].reshape(-1, 3) * M['head']['scale'] / 32767 - [0, GROUND, BACK]; k = k[np.unique(A['head_idx'][:M['head']['split'] * 3])]; k = k[np.abs(k[:, 0]) < .073]; m = 32; th = np.arange(m) * 2 * np.pi / m; mid = np.array([0, -.035]); down = [0, .02, .04, .06, .08, .10, .125, .15]; top = 1.430 + .037 * np.clip(np.sin(th) * 1.7, -1, 1); rings = np.array([top - d for d in down]); R = np.empty((len(rings), m))
    def reach(p, y, dy, how):
        s = p[np.abs(p[:, 1] - y) < dy][:, [0, 2]] - mid; r = np.linalg.norm(s, axis=1); a = np.arctan2(s[:, 1], s[:, 0]); return np.array([(lambda v: how(v) if len(v) else np.nan)(r[(np.abs((a - t + np.pi) % (2 * np.pi) - np.pi) < .22) & (r < .16)]) for t in th])
    neck = np.array([reach(k, y, .016, np.median)[i] for i, y in enumerate(top)]); neck = np.where(np.isnan(neck), np.nanmedian(neck), neck); neck = np.minimum(neck, (np.roll(neck, 1) + np.roll(neck, -1)) / 2 + .002); F = q[A['jacket_idx'].reshape(-1, 3).astype(int)]; F = F[(F[:, :, 1].max(1) > 1.25) & (np.abs(F[:, :, 0]).min(1) < .16)]; e1, e2 = F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]
    def inside(y):      # how far it is to the cloth, looking out from the middle of the neck
        out = np.full(m, .15)
        for i, t in enumerate(th):
            for o in (-.007, 0, .007): d = np.array([np.cos(t), 0, np.sin(t)]); s = np.array([0, y[i] + o, mid[1]]) - F[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); det = np.where(np.abs(det) < 1e-12, 1e-12, det); u = (s * h).sum(1) / det; g = np.cross(s, e1); w = (g @ d) / det; r = (e2 * g).sum(1) / det; r = r[(u >= -.01) & (w >= -.01) & (u + w <= 1.01) & (r > .02)]; out[i] = min(out[i], r.min() if len(r) else .15)
        return np.minimum(out, np.minimum(np.roll(out, 1), np.roll(out, -1)))
    for i, y in enumerate(rings): c = inside(y) - .006; r = neck * ((.87 if i < 2 else .90) + (.09 if i < 2 else .11) * np.clip(np.sin(th) * 2, -1, 1)) + np.where(down[i] > .03, down[i] - .03, 0) * .75; r = np.where(np.isnan(c), r, np.minimum(r, c)); R[i] = r
    for _ in range(3): R = np.minimum(R, (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4)
    P = np.stack([np.stack([R[i] * np.cos(th), y, mid[1] + R[i] * np.sin(th)], 1) for i, y in enumerate(rings)]); N = np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)); N /= np.linalg.norm(N, axis=2, keepdims=True); N *= np.sign((N[..., [0, 2]] * (P[..., [0, 2]] - mid)).sum(-1, keepdims=True)); a = lambda i, j: i * m + j % m; T = np.array([t for i in range(len(rings) - 1) for j in range(m) for t in ((a(i, j), a(i, j + 1), a(i + 1, j)), (a(i, j + 1), a(i + 1, j + 1), a(i + 1, j)))]); P, N = P.reshape(-1, 3), N.reshape(-1, 3); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = np.where(((f * N[T[:, 0]]).sum(1) < 0)[:, None], T[:, ::-1], T)
    N[:64] = np.stack([np.cos(th), 0 * th + .05, np.sin(th)], 1)[np.arange(64) % m]      # the two skin-coloured rings are lit as the skin they continue
    _, n, h = nape(P); B = np.zeros((len(P), 4), np.uint8); B[:, :3] = ID['spine2'], ID['neck'], ID['head']; W4 = np.zeros((len(P), 4), np.uint8); W4[:, 1], W4[:, 2] = np.round(n * 255), np.round(h * 255); W4[:, 0] = np.clip(255 - W4[:, 1].astype(int) - W4[:, 2], 0, 255); return P, N, T, B, W4
def tuck(p, t, n):
    """The lower edge of the neck's skin reaches down into the collar all round; at both sides of the nape it ended above."""
    _, u = np.unique(np.round(p, 4), axis=0, return_inverse=True); u = u.reshape(-1); k = u[t[:n]]; e = np.sort(np.concatenate([k[:, [0, 1]], k[:, [1, 2]], k[:, [2, 0]]]), 1); q, c = np.unique(e, axis=0, return_counts=True); rim = np.isin(u, q[c == 1]) & (np.abs(p[:, 0]) < .0835) & (p[:, 1] < 1.475) & (p[:, 1] > 1.436) & (p[:, 2] > -.03)
    s = p[rim][:, [0, 2]] - [0, -.035]; r = np.linalg.norm(s, axis=1); d = p[rim, 1] - 1.428; p[np.ix_(rim, [0, 2])] = [0, -.035] + s * ((r - .6 * d) / r)[:, None]; p[rim, 1] -= d; print('neck rim', rim.sum(), 'cm down', (d.max() * 100).round(1) if rim.any() else 0); return p
def waist(p):
    """The trousers' top goes under the coat all round; it stood out behind."""
    q = A['jacket_pos'].reshape(-1, 3) * M['jacket']['scale'] / 32767 - [0, GROUND, BACK]; q = q[(np.abs(q[:, 0]) < .19) & (q[:, 1] < .97)]; mid = np.array([0, .047]); n = 72; th = np.arange(n) * 2 * np.pi / n
    def ring(v, y, how):
        s = v[np.abs(v[:, 1] - y) < .014][:, [0, 2]] - mid; r, a = np.linalg.norm(s, axis=1), np.arctan2(s[:, 1], s[:, 0]); return np.array([(lambda z: how(z) if len(z) else np.nan)(r[np.abs((a - t + np.pi) % (2 * np.pi) - np.pi) < .16]) for t in th])
    D = np.nanmax([ring(p, y, np.max) - ring(q, y, np.max) + .012 for y in (.905, .92, .935)], 0); D = np.clip(np.nan_to_num(D), 0, .055); D = np.maximum(D, (np.roll(D, 1) + np.roll(D, -1)) / 2)
    for _ in range(3): D = (np.roll(D, 1) + 2 * D + np.roll(D, -1)) / 4
    s = p[:, [0, 2]] - mid; r, a = np.linalg.norm(s, axis=1), np.arctan2(s[:, 1], s[:, 0]) % (2 * np.pi); d = np.interp(a, np.append(th, 2 * np.pi), np.append(D, D[0])) * step(.80, .905, p[:, 1]); p[:, [0, 2]] = mid + s * ((r - np.minimum(d, r * .7)) / np.maximum(r, 1e-6))[:, None]; print('waist, cm in:', (D[::6] * 100).round(1)); return p
def straps(p):
    """The lower ends of the straps lie on the coat instead of diving into its folds."""
    q = A['jacket_pos'].reshape(-1, 3) * M['jacket']['scale'] / 32767 - [0, GROUND, BACK]; F = q[A['jacket_idx'].reshape(-1, 3).astype(int)]; F = F[(F[:, :, 1].min(1) < 1.16) & (F[:, :, 1].max(1) > .90) & (np.abs(F[:, :, 0]).max(1) < .24)]; e1, e2 = F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]; N = A['head_nor'].reshape(-1, 3) / 32767.; navy = np.abs(A['head_paint'].reshape(-1, 4)[:, :3].astype(int) - [42, 47, 55]).max(1) < 14
    for i in np.flatnonzero(navy & (p[:, 1] < 1.13) & (p[:, 1] > .92) & (p[:, 2] < .115) & (np.abs(p[:, 0]) > .05)):
        d = np.array([p[i, 0], 0, p[i, 2]]); l = np.linalg.norm(d); d /= l; s = np.array([0, p[i, 1], 0]) - F[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); det = np.where(np.abs(det) < 1e-12, 1e-12, det); u = (s * h).sum(1) / det; g = np.cross(s, e1); w = (g @ d) / det; r = (e2 * g).sum(1) / det; r = r[(u >= -.01) & (w >= -.01) & (u + w <= 1.01) & (r > .03) & (r < .25)]
        if len(r): p[i] += d * max(0, r.max() + (.008 if N[i] @ d > 0 else .001) - l) * step(1.13, 1.09, p[i, 1])
    return p
# ---- movement: a pose is (turns of MOVE in the world, place of the hips), a recording a list of them
def recording(n):
    (R, p), t = C.clip('m', n); d = np.load(f'{W}/npz/m_m_{n}.npz'); h = np.abs(d['help'][:, 1, 3]); D = np.empty((len(R), len(MOVE), 3, 3))
    for i, b in enumerate(MOVE): D[:, i] = TURN @ R[:, C.IX[RB[b]]] @ TURN @ FIX[b].T
    hip = p[:, C.IX['Pelvis']] @ TURN; hip[:, 2] -= (np.linspace(0, 1, len(R)) * t - h) * (1 if abs(t) > 0 else 0); hip[:, 1] -= DOWN; return D, hip, h      # clips.py takes the way out evenly; here it goes the way it was walked
def fk(D, hip):      # joints of a pose
    P = {'pelvis': hip}
    for b in MOVE[1:]: q = PARENT[b]; P[b] = P[q] + np.einsum('fij,j->fi', D[:, MOVE.index(q)], J[b] - J[q])
    return P
HEEL, BALL, TIP = np.array([0, -.098, .062]), np.array([0, 0, 0]), np.array([0, 0, -.09])
def soles(D, hip):      # heel, ball and tip of both shoes
    P = fk(D, hip); o = {}
    for s in 'LR': f, t = D[:, MOVE.index('foot' + s)], D[:, MOVE.index('toe' + s)]; o[s] = (P['foot' + s] + f @ HEEL, P['toe' + s] - [0, .012, 0], P['toe' + s] - [0, .012, 0] + t @ TIP)
    return o
def at(D, hip, t):      # the pose at fractional frames
    t = np.clip(t, 0, len(D) - 1); i = np.minimum(t.astype(int), len(D) - 2); f = (t - i)[:, None]; O = np.empty((len(t), len(MOVE), 3, 3))
    for b in range(len(MOVE)): O[:, b] = Slerp(np.arange(len(D)), Q.from_matrix(D[:, b]))(t).as_matrix()
    return O, hip[i] * (1 - f) + hip[i + 1] * f
def local(D):      # world turns -> relative to the parent, as x y z of a quaternion with w > 0
    out = np.empty((len(D), len(MOVE), 4))
    for i, b in enumerate(MOVE): L = D[:, i] if b == 'pelvis' else D[:, MOVE.index(PARENT[b])].transpose(0, 2, 1) @ D[:, i]; out[:, i] = Q.from_matrix(L).as_quat()
    return out * np.where(out[..., 3:] < 0, -1, 1)
def cycle(n, cols):
    """One stride, from left foot down to left foot down, right foot down in the very middle; says when each foot is on the ground."""
    D, hip, h = recording(n); F = len(D) - 1; v = h[-1] / F; S = soles(D, hip); T = 960; t = np.arange(T) * F / T; down = {}
    for s in 'LR':
        c = np.zeros(T, bool)
        for q in S[s][:2]:
            y, z = (np.interp(t, np.arange(F + 1), q[:, a]) for a in (1, 2)); dz = np.gradient(np.concatenate([z[-8:], z, z[:8]]))[8:-8] * T / F; c |= (y < min(S[s][0][:, 1].min(), S[s][1][:, 1].min()) + .035) & (np.abs(dz - v) < .30 * v)
        for _ in range(2):      # close little gaps
            for k in range(T):
                if c[k - 1] and not c[k] and c[(k + 1 + np.arange(40)) % T].any(): c[k] = True
        down[s] = c
    first = lambda c: int(np.where(c & ~np.roll(c, 1))[0][0]); a, b = first(down['L']), first(down['R']); half = (b - a) % T; u = np.arange(cols + 1) / cols; f = np.where(u < .5, a + u * 2 * half, a + half + (u - .5) * 2 * (T - half)); O, H = at(np.concatenate([D[:-1]] * 3), np.concatenate([hip[:-1]] * 3), (f % T) * F / T + F); con = np.stack([down[s][np.round(f).astype(int) % T] for s in 'LR'], 1)
    print(f'{n:18s} {h[-1] / F * 30:.2f} m/s, stride {h[-1]:.2f} m, right foot after {half / T:.3f}, on the ground {down["L"].mean():.2f} {down["R"].mean():.2f}, lowest {min(q[:, 1].min() for s in "LR" for q in S[s][:2]):.3f}'); return O, H, con, float(h[-1]), F / 30
# ---- poses made by hand: jumps, landings, stepping off and on. Angles in degrees; ahead = -z
rx = lambda a: Q.from_euler('x', -a, degrees=True).as_matrix(); ry = lambda a: Q.from_euler('y', a, degrees=True).as_matrix(); rz = lambda a: Q.from_euler('z', a, degrees=True).as_matrix(); REST = {b: i for i, b in enumerate(MOVE)}
def pose(hip, lean, feet, arms, yaw=0, bow=0, twist=0, knees=.14):
    """hip: place; lean: of the hips, bow: how much more the chest bends; feet: {side: (ankle x, y, z, sole up at the heel, turned out)}; arms: {side: (upper arm ahead, out, elbow)}."""
    D = np.tile(np.eye(3), (len(MOVE), 1, 1)); I = REST; P = {'pelvis': np.array(hip, float)}; D[I['pelvis']] = ry(yaw) @ rx(lean)
    for b, k in (('spine', .3), ('spine1', .65), ('spine2', 1.)): D[I[b]] = ry(yaw + twist * k) @ rx(lean + bow * k)
    D[I['neck']] = ry(yaw * .5 + twist * .4) @ rx((lean + bow) * .55); D[I['head']] = ry(yaw * .3) @ rx((lean + bow) * .2 + 4)
    for b in MOVE[1:]: q = PARENT[b]; P[b] = P[q] + D[I[q]] @ (J[b] - J[q]) if b[:-1] not in ('uarm', 'farm', 'hand', 'thigh', 'shin', 'foot', 'toe') else 0
    for s, x in (('L', -1), ('R', 1)):
        T = D[I['spine2']]; D[I['clav' + s]] = T; P['uarm' + s] = P['clav' + s] + T @ (J['uarm' + s] - J['clav' + s]); a, o, e = np.radians(arms[s][:3]); d = np.array([x * np.sin(o), -np.cos(o) * np.cos(a), -np.cos(o) * np.sin(a)]); fwd = np.array([-x * .35 * np.sin(e), np.sin(a), -np.cos(a)]); fwd = unit(fwd - d * (fwd @ d)); f = d * np.cos(e) + fwd * np.sin(e); d, f = T @ d, T @ f
        if len(arms[s]) > 3: d, f = (unit(np.array(v) * [x, 1, 1]) for v in arms[s][3:])      # given as ways: shoulder to elbow, elbow to wrist
        U, F = J['farm' + s] - J['uarm' + s], J['hand' + s] - J['farm' + s]; h = np.cross(d, f); D[I['uarm' + s]] = frame(d, h) @ frame(U, np.cross(U, F)).T; D[I['farm' + s]] = frame(f, h) @ frame(F, np.cross(U, F)).T; D[I['hand' + s]] = D[I['farm' + s]]
        ax, ay, az, heel, out = feet[s]; hipj = P['pelvis'] + D[0] @ (J['thigh' + s] - J['pelvis']); A = np.array([ax, ay, az], float); l1, l2 = np.linalg.norm(J['shin' + s] - J['thigh' + s]), np.linalg.norm(J['foot' + s] - J['shin' + s]); v = A - hipj; L = min(np.linalg.norm(v), (l1 + l2) * .998); v = unit(v); c = (l1 * l1 - l2 * l2 + L * L) / (2 * L); pole = np.array([x * knees, .0, -1.]); pole = unit(pole - v * (pole @ v)); K = hipj + v * c + pole * np.sqrt(max(l1 * l1 - c * c, 0)); A = hipj + v * L
        side = np.array([1., 0, 0]); D[I['thigh' + s]] = frame(K - hipj, np.cross(v, pole)) @ frame(J['shin' + s] - J['thigh' + s], side).T; D[I['shin' + s]] = frame(A - K, np.cross(v, pole)) @ frame(J['foot' + s] - J['shin' + s], side).T; D[I['foot' + s]] = ry(-x * out) @ rx(heel); D[I['toe' + s]] = ry(-x * out) @ rx(max(heel - 28, 0) if ay < .2 else heel * .6)
    return D, P['pelvis']
def flip(p): D, h = p; m = np.diag([-1., 1, 1]); E = m @ D @ m; o = [REST[b[:-1] + {'L': 'R', 'R': 'L'}[b[-1]]] if b[-1] in 'LR' and b[:-1] in ('clav', 'uarm', 'farm', 'hand', 'thigh', 'shin', 'foot', 'toe') else i for i, b in enumerate(MOVE)]; return E[o], h * [-1, 1, 1]
both = lambda *a: {'L': a, 'R': a}; pair = lambda y, z, heel, x=.12, out=12: {'L': (-x, y, z, heel, out), 'R': (x, y, z, heel, out)}
POSES = {
    'dip': pose((0, .72, .03), 24, pair(.098, .015, 0), both(-38, 12, 30), bow=14),
    'off': pose((0, .97, -.01), 4, pair(.205, .03, 52), both(72, 16, 48), bow=-4),
    'tuck': pose((0, .90, .0), 12, {'L': (-.12, .30, .10, 30, 8), 'R': (.12, .36, .02, 22, 8)}, both(30, 40, 66), bow=12),
    'reach': pose((0, .90, .02), 7, {'L': (-.14, .130, -.04, 12, 8), 'R': (.14, .150, -.09, 8, 8)}, both(10, 42, 44), bow=6),
    'fall': pose((0, .92, .02), 4, {'L': (-.17, .20, .03, 20, 8), 'R': (.16, .24, -.12, 10, 8)}, {'L': (20, 72, 40), 'R': (35, 62, 46)}, bow=8, twist=-6),
    'soft': pose((0, .755, .04), 20, pair(.098, -.01, 0, .13), both(16, 26, 46), bow=16),
    'aboard': pose((0, .92, .03), 6, pair(.098, -.01, 0, .13), both(0, 0, 0, (.136, -.256, .026), (-.066, -.246, -.063)), bow=4),      # on the deck: the hands where the rider's hang before they take the bar
    'hard': pose((0, .50, .09), 34, {'L': (-.15, .098, -.10, 0, 14), 'R': (.14, .150, .10, 34, 10)}, {'L': (34, 30, 38), 'R': (18, 22, 24)}, bow=26, knees=.3),
    'leap': pose((0, .945, -.03), 9, {'L': (-.09, .27, .42, 62, 4), 'R': (.10, .43, -.17, -4, 4)}, {'L': (58, 10, 78), 'R': (-48, 14, 62)}, bow=6, twist=-10),      # pushed off with the left, right knee up
    'glide': pose((0, .93, .0), 8, {'L': (-.10, .36, .43, 66, 4), 'R': (.10, .30, -.46, -14, 4)}, {'L': (46, 20, 70), 'R': (-36, 26, 52)}, bow=8, twist=-9),
    'touch': pose((0, .90, .03), 8, {'L': (-.10, .30, .33, 54, 4), 'R': (.10, .125, -.36, -14, 4)}, {'L': (34, 18, 62), 'R': (-28, 20, 50)}, bow=9, twist=-6)}
# ---- all of it into one file
LOOPS = {'slow': 'walk_neutral_01', 'walk': 'walk_neutral', 'brisk': 'walk_fast_01', 'jog': 'run_slow_01', 'run': 'run_neutral', 'sprint': 'run_fast_01'}; COLS = 32
ONCE = {'gowalk': 'walk_start', 'gorun': 'run_start', 'endwalk': 'walk_stop', 'endrun': 'run_stop'}      # with the way walked at every column, for the page plays them by the way
IDLE = {'stand': ('idle_neutral_01', 0, 240), 'look': ('idle_look_around_01', 0, 139), 'look2': ('idle_look_around_02', 0, 135), 'shift': ('idle_neutral_06', 0, 260), 'wait': ('idle_waiting_02', 60, 420), 'leg': ('idle_shake_leg_01', 0, 134), 'neck': ('idle_roll_head_01', 0, 230)}
def match(D, hip, cyc):      # where in a stride a pose belongs
    f = lambda D, h: np.concatenate([D[:, [REST[b + s] for s in 'LR' for b in ('thigh', 'shin', 'foot', 'uarm')]].reshape(len(D), -1), h[:, 1:2] * 2], 1); e = ((f(cyc[0][:-1], cyc[1][:-1]) - f(D[None], hip[None])) ** 2).sum(1); return round(float(e.argmin()) / COLS, 3), round(float(e.min()), 2)
if __name__ == '__main__':
    clips, col, L, H, WAY, CON = {}, 0, [], [], [], []
    def add(name, D, hip, dur, way=None, con=None, **more):
        global col; n = len(D); clips[name] = {'at': col, 'n': n - 1, 'dur': round(dur, 3), **more}; L.append(local(D)); H.append(hip); WAY.append(np.zeros(n) if way is None else way); CON.append(np.ones((n, 2), bool) if con is None else con); col += n
    cyc = {}
    for k, n in LOOPS.items(): D, hip, con, stride, dur = cyc[k] = cycle(n, COLS); add(k, D, hip, dur, con=con, stride=round(stride, 3))
    for k, n in ONCE.items():
        D, hip, h = recording(n); S = soles(D, hip); con = np.zeros((len(D), 2), bool)
        for i, s in enumerate('LR'):
            for q in S[s][:2]: z = q[:, 2] - h; con[:, i] |= (np.abs(np.gradient(z)) * 30 < .35) & (q[:, 1] < .045)
        near = cyc['walk' if 'walk' in k else 'run'][:2]; e = match(D[-1], hip[-1], near) if k.startswith('go') else match(D[0], hip[0], near); print(k, len(D), 'way', h[-1].round(3), 'joins the stride at', e); add(k, D, hip, (len(D) - 1) / 30, way=h, con=con, joins=e[0])
    for k, (n, a, b) in IDLE.items():
        D, hip, _ = recording(n)
        if k == 'stand':      # closes on itself
            R, p = D, hip; m, over = b, 24; f = np.concatenate([R.reshape(len(R), -1), p * 3], 1); s = min(range(over, len(R) - m), key=lambda s: ((f[s] - f[s + m]) ** 2).sum()); w = np.clip((np.arange(m + 1) - (m - over)) / over, 0, 1); w = w * w * (3 - 2 * w); X, Y = R[s:s + m + 1].copy(), p[s:s + m + 1].copy()
            for t in range(m - over, m + 1):
                g = s - (m - t); Y[t] = Y[t] * (1 - w[t]) + p[g] * w[t]
                for i in range(len(MOVE)): X[t, i] = Slerp([0, 1], Q.from_matrix([X[t, i], R[g, i]]))(w[t]).as_matrix()
            D, hip = X, Y
        else: D, hip = D[a:b + 1], hip[a:b + 1]
        t = np.arange(0, len(D) - .5, 2.); t[-1] = len(D) - 1; con = np.ones((len(t), 2), bool); O, h2 = at(D, hip, t); S = soles(O, h2)
        for i, s in enumerate('LR'): con[:, i] = np.minimum(S[s][0][:, 1], S[s][1][:, 1]) < .02
        add(k, O, h2, (len(D) - 1) / 30, con=con)
    names = list(POSES); O = [POSES[n] for n in names]; add('poses', np.stack([p[0] for p in O]), np.stack([p[1] for p in O]), 1., names=names)
    meta = {'bones': BONES, 'move': MOVE, 'parent': [MOVE.index(PARENT[b]) if b in PARENT else -1 for b in MOVE], 'joints': {b: np.round(J[b], 5).tolist() for b in BONES}, 'clips': clips, 'fist': {s: {f: M['poses']['fist'][s][f] for f in FING} for s in 'LR'}, 'eye': np.round(place(FJ['eye']), 4).tolist()}; arr = {}
    for n in ('arms', 'jacket', 'jeans', 'shoes', 'head', 'shade'):
        p, b, w = weights(n)
        if n == 'jeans': p = waist(p)
        if n == 'head':
            k = np.zeros(len(p), bool); k[np.unique(A['head_idx'][:M['head']['split'] * 3])] = True; k &= (np.abs(p[:, 0]) < .0835) & (p[:, 1] < 1.475); A['head_ao'] = np.where(k, np.maximum(A['head_ao'], 178), A['head_ao'])      # no black line where the skin once met the collar
            p = straps(p); q, N, T, b2, w2 = shirt(); t = A['head_idx'].reshape(-1, 3).astype(int); t = t[~((np.arange(len(t)) < M['head']['split']) & (p[t][:, :, 1].max(1) < 1.4305) & (np.abs(p[t][:, :, 0]).max(1) < .075) & (p[t][:, :, 2].min(1) > -.01))]; p = tuck(p, t, M['head']['split'] - (len(A['head_idx']) // 3 - len(t))); A['head_idx'] = t; A['head_idx'] = np.concatenate([A['head_idx'].reshape(-1), (T + len(p)).reshape(-1)]).astype(np.uint16); p, b, w = np.concatenate([p, q]), np.concatenate([b, b2]), np.concatenate([w, w2]); A['head_nor'] = np.concatenate([A['head_nor'].reshape(-1, 3), N * 32767]); A['head_paint'] = np.concatenate([A['head_paint'].reshape(-1, 4), np.where((np.arange(len(q)) < 64)[:, None], [172, 130, 106, 140], [58, 60, 66, 225])]).astype(np.uint8); A['head_ao'] = np.concatenate([A['head_ao'], np.full(len(q), 178)]).astype(np.uint8); M['head'] = {**M['head'], 'n': len(p), 'tris': len(A['head_idx']) // 3}
        s = float(np.abs(p).max()); meta[n] = {**M[n], 'scale': s}; arr[n + '_pos'] = np.round(p / s * 32767).astype(np.int16); arr[n + '_nor'] = np.round(A[n + '_nor'].reshape(-1, 3) / 32767. * 127).astype(np.int8); arr[n + '_bone'] = b; arr[n + '_weight'] = w
        for x in ('uv', 'idx', 'paint', 'ao'):
            if f'{n}_{x}' in A: arr[f'{n}_{x}'] = A[f'{n}_{x}']
    arr['turns'] = np.round(np.concatenate(L)[..., :3] * 32767).astype(np.int16); arr['hips'] = np.round(np.concatenate(H) * 16000).astype(np.int16); arr['way'] = np.round(np.concatenate(WAY) * 16000).astype(np.int16); arr['down'] = (np.concatenate(CON) @ [1, 2]).astype(np.uint8)
    toc, blobs, off = {}, [], 0
    for k, a in arr.items(): a = np.ascontiguousarray(a); b = a.tobytes(); toc[k] = [a.dtype.name, off, int(a.size)]; b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b)
    head = json.dumps({'meta': meta, 'arrays': toc}, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4); d = gzip.compress(len(head).to_bytes(4, 'little') + head + b''.join(blobs), 9, mtime=0); out = os.path.join(ROOT, 'public', 'people', 'player.bin'); open(out, 'wb').write(d)
    print('columns', col, 'bones', len(BONES), 'triangles', {n: meta[n]['tris'] for n in ('arms', 'jacket', 'jeans', 'shoes', 'head', 'shade')}, f'{len(d) / 1e3:.0f} KB', {k: len(gzip.compress(np.ascontiguousarray(a).tobytes(), 9)) // 1000 for k, a in arr.items() if a.nbytes > 40000})
