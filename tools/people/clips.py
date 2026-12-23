"""Step 3: movement. Turns the Rocketbox clips into loops of rigid bone transforms. .venv/bin/python tools/people/clips.py <work folder>
A bone is (R, p): x -> R (x - j) + p, j = where the joint is in the mesh as modelled. Game axes: y up, facing +z. Column layout is the same for men and women."""
import sys, json, numpy as np
from scipy.spatial.transform import Rotation as Q, Slerp
W = sys.argv[1]
BONES = 'Pelvis,Spine,Spine1,Spine2,Neck,Head'.split(',') + [f'{s} {b}' for s in 'LR' for b in 'Clavicle,UpperArm,Forearm,Hand,Finger2,Finger21,Thigh,Calf,Foot,Toe0'.split(',')] + ['Grip', 'Root']
IX = {b: i for i, b in enumerate(BONES)}; NB = len(BONES); C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])
def rest(g):
    d = np.load(f"{W}/lod/{'Male_Adult_20' if g == 'm' else 'Female_Adult_05'}_0.npz"); n = list(d['bones']); return np.array([d['rest'][n.index(b)] for b in BONES[:-2]])
REST = {g: rest(g) for g in 'mf'}; J = {g: np.concatenate([REST[g][:, :3, 3] @ C.T, np.zeros((2, 3))]) for g in 'mf'}
for g in 'mf': J[g][IX['Grip']] = J[g][IX['L Finger2']]
def clip(g, name):       # all frames of a clip as (R, p), travel taken out; returns R, p, distance covered
    d = np.load(f'{W}/npz/m_{g}_{name}.npz'); n = list(d['names']); A = d['anim'][:, [n.index(b) for b in BONES[:-2]]].astype(float); F = len(A); travel = float(d['help'][-1][1, 3]) if abs(d['help'][-1][1, 3]) > .3 else 0.
    M = A[..., :3, :3] @ np.linalg.inv(REST[g][:, :3, :3]); R = C @ M @ C.T; u, _, v = np.linalg.svd(R); R = u @ v; p = A[..., :3, 3].copy(); p[..., 1] -= travel * (np.arange(F) / (F - 1))[:, None]; p = p @ C.T; return grip(g, R, p), abs(travel)
def grip(g, R, p):       # what hangs from the left hand stays upright
    F = len(R); R = np.concatenate([R[:, :NB - 2], np.tile(np.eye(3), (F, 2, 1, 1))], 1); p = np.concatenate([p[:, :NB - 2], np.zeros((F, 2, 3))], 1); a, f = IX['L Hand'], IX['L Finger2']; p[:, IX['Grip']] = p[:, f] + np.einsum('fij,j->fi', R[:, a], np.array([-.02, -.03, 0])); return R, p
def sample(R, p, t):       # at fractional frames
    F = len(R); t = np.clip(t, 0, F - 1); i = np.minimum(t.astype(int), F - 2); f = (t - i)[:, None]; P = p[i] * (1 - f[..., None]) + p[i + 1] * f[..., None]; O = np.empty((len(t), NB, 3, 3))
    for b in range(NB): O[:, b] = Slerp(np.arange(F), Q.from_matrix(R[:, b]))(t).as_matrix()
    return O, P
def mix(A, B, k): k = np.broadcast_to(np.asarray(k, float), (len(A[0]),)); r = Q.from_matrix(A[0].reshape(-1, 3, 3)); s = Q.from_matrix(B[0].reshape(-1, 3, 3)); return (r * Q.from_rotvec((r.inv() * s).as_rotvec() * np.repeat(k, NB)[:, None])).as_matrix().reshape(-1, NB, 3, 3), A[1] * (1 - k[:, None, None]) + B[1] * k[:, None, None]
def loop(R, p, length, over=18):      # the stretch of the clip that closes on itself best
    F = len(R); length = min(length, F - over - 1); f = np.concatenate([R[:, :NB - 2].reshape(F, -1), p[:, :NB - 2].reshape(F, -1) * 3], 1); f = np.concatenate([f, np.gradient(f, axis=0) * 4], 1); best = min(range(over, F - length), key=lambda s: ((f[s] - f[s + length]) ** 2).sum()); t = np.arange(length + 1); a = (R[best:best + length + 1], p[best:best + length + 1]); before = (R[best - over:best + 1], p[best - over:best + 1])
    k = np.clip((t - (length - over)) / over, 0, 1); k = k * k * (3 - 2 * k); b = (a[0].copy(), a[1].copy()); b[0][length - over:] = before[0]; b[1][length - over:] = before[1]; return mix(a, b, k)
def cols(A, n): return sample(*A, np.linspace(0, len(A[0]) - 1, n + 1))       # n columns and one more, equal to the first
def turn(a, b):       # smallest rotation from direction a to b
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; s = np.linalg.norm(v); return np.eye(3) if s < 1e-9 else Q.from_rotvec(v / s * np.arctan2(s, c)).as_matrix()
def limb(g, R, p, f, names, goal, pole, parent):      # two-bone reach
    a, b, c = (IX[n] for n in names); j = J[g]; l1, l2 = np.linalg.norm(j[b] - j[a]), np.linalg.norm(j[c] - j[b]); d = goal - p[f, a]; L = min(np.linalg.norm(d), (l1 + l2) * .995); d = d / np.linalg.norm(d); h = (l1 * l1 - l2 * l2 + L * L) / (2 * L); q = pole - d * (pole @ d); q /= np.linalg.norm(q); e = p[f, a] + d * h + q * np.sqrt(max(l1 * l1 - h * h, 0)); w = p[f, a] + d * L; P = R[f, IX[parent]]
    R[f, a] = turn(P @ (j[b] - j[a]), e - p[f, a]) @ P; R[f, b] = turn(R[f, a] @ (j[c] - j[b]), w - e) @ R[f, a]; p[f, b] = e; p[f, c] = w; return w
def follow(g, R, p, f, side, Rh=None):      # hand and fingers after the wrist has moved
    h = IX[side + ' Hand']; R[f, h] = R[f, IX[side + ' Forearm']] if Rh is None else Rh
    for b in (side + ' Finger2', side + ' Finger21'): k = IX[b]; pk = h if b.endswith('r2') else IX[side + ' Finger2']; p[f, k] = p[f, pk] + R[f, pk] @ (J[g][k] - J[g][pk]); R[f, k] = R[f, h]
def curl(g, R, p, f, side, a, b):      # close the hand
    h, k, l = (IX[side + q] for q in (' Hand', ' Finger2', ' Finger21')); s = 1 if side == 'L' else -1; ax = J[g][IX[side + ' Finger21']] - J[g][IX[side + ' Hand']]; ax = np.cross(ax, [0, 0, 1.]); ax /= np.linalg.norm(ax); r = Q.from_rotvec(ax * a * -s).as_matrix(); R[f, k] = R[f, h] @ r; p[f, l] = p[f, k] + R[f, k] @ (J[g][l] - J[g][k]); R[f, l] = R[f, k] @ Q.from_rotvec(ax * b * -s).as_matrix()
ARM = {s: [IX[f'{s} {b}'] for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger2', 'Finger21')] for s in 'LR'}; LEG = {s: [IX[f'{s} {b}'] for b in ('Thigh', 'Calf', 'Foot', 'Toe0')] for s in 'LR'}
def wear(A, B, bones, root='Spine2'):       # bones of B, hung on A
    R, p = A[0].copy(), A[1].copy(); r = IX[root]; K = A[0][:, r] @ B[0][:, r].transpose(0, 2, 1)
    for b in bones: R[:, b] = K @ B[0][:, b]; p[:, b] = p[:, r] + np.einsum('fij,fj->fi', K, B[1][:, b] - B[1][:, r])
    return R, p
def still(A, n): m = len(A[0]) // 3; return np.repeat(A[0][m:m + 1], n, 0), np.repeat(A[1][m:m + 1], n, 0)
def make(g):
    O = {}; walks = {'walk': 'walk_neutral_01', 'brisk': 'walk_neutral', 'stroll': 'walk_stroll_01', 'fast': 'walk_fast_01', 'jog': 'run_slow_02'}
    for k, s in walks.items(): A, t = clip(g, s); O[k] = (cols(A, 28 if k == 'jog' else 32), t, (len(A[0]) - 1) / 30)
    for k, s, L, n in (('idle', 'idle_neutral_01', 240, 48), ('idle2', 'idle_neutral_02', 240, 48), ('look', 'idle_look_around_01', 110, 40), ('talk', 'gestic_talk_relaxed_01', 330, 100), ('listen', 'gestic_listen_neutral_01', 260, 52), ('laugh', 'gestic_laugh_low', 260, 72), ('text', 'cell_phone_textmessage', 240, 36), ('call', 'cell_phone_talk_01', 300, 50), ('sit', 'sit_chair_idle_neutral_01', 260, 40), ('sit2', 'sit_chair_idle_relaxed_01', 260, 40), ('photo', 'take_picture', 200, 56)):
        A, _ = clip(g, s)
        if k == 'photo': m = len(A[0]) // 2; A = (A[0][m - 40:m + 41], A[1][m - 40:m + 41]); L = 60
        A = loop(*A, L, 16); O[k] = (cols(A, n), 0, (len(A[0]) - 1) / 30)
    n = 33; walk, t, dur = O['walk']; head = [IX['Neck'], IX['Head']]; txt = still(O['text'][0], n); call = still(O['call'][0], n)
    A = wear(walk, txt, ARM['L'] + ARM['R'] + head); A = mix(A, walk, .12); O['wtext'] = (A, t, dur * 1.06)
    A = wear(walk, call, ARM['R'] + [IX['Head']]) if np.linalg.norm(call[1][0, IX['R Hand']] - call[1][0, IX['Head']]) < np.linalg.norm(call[1][0, IX['L Hand']] - call[1][0, IX['Head']]) else wear(walk, call, ARM['L'] + [IX['Head']]); O['wcall'] = (A, t, dur)
    j = J[g]; R, p = walk[0].copy(), walk[1].copy()
    for f in range(n):      # both hands on the bar of a pram
        for s, x in (('L', 1), ('R', -1)): limb(g, R, p, f, [s + ' UpperArm', s + ' Forearm', s + ' Hand'], np.array([x * .2, 1.02, .40]), np.array([x * .7, -1, -.5]), 'Spine2'); Rh = turn(R[f, IX[s + ' Forearm']] @ (j[IX[s + ' Finger2']] - j[IX[s + ' Hand']]), np.array([-x * .25, -.25, 1.])) @ R[f, IX[s + ' Forearm']]; follow(g, R, p, f, s, Rh); curl(g, R, p, f, s, .7, .9)
    O['wpram'] = ((R, p), t, dur); st = O['stroll']; R, p = st[0][0].copy(), st[0][1].copy()
    for f in range(n):      # the lead in the right hand
        a = 2 * np.pi * f / (n - 1); limb(g, R, p, f, ['R UpperArm', 'R Forearm', 'R Hand'], np.array([-.27 + .01 * np.sin(a), .93 + .012 * np.cos(2 * a), .26 + .02 * np.cos(a)]), np.array([-.5, -.3, -1.]), 'Spine2'); follow(g, R, p, f, 'R'); curl(g, R, p, f, 'R', .9, 1.1)
    O['wdog'] = ((R, p), st[1], st[2]); mean = [ (walk[0][:-1][:, b], walk[1][:-1][:, b]) for b in range(NB)]; B = (walk[0].copy(), walk[1].copy()); base = wear(walk, still(O['idle'][0], n), ARM['L']); O['wbag'] = (wear(walk, mix(walk, base, .62), ARM['L']), t, dur)
    s = O['sit'][0]; k = len(s[0]); O['sittext'] = (mix(wear(s, still(O['text'][0], k), ARM['L'] + ARM['R'] + head), s, .1), 0, O['sit'][2])
    # a fright: hands come up, the body leans away, one foot goes back. Not a loop.
    I = O['idle'][0]; N = 24; R = np.repeat(I[0][:1], N + 1, 0); p = np.repeat(I[1][:1], N + 1, 0); foot = {s: p[0, IX[s + ' Foot']].copy() for s in 'LR'}; fr = {s: R[0, IX[s + ' Foot']].copy() for s in 'LR'}; trunk = [IX[b] for b in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head')] + ARM['L'] + ARM['R']
    for f in range(N + 1):
        t0 = f / N; k = np.interp(t0, [0, .16, .5, 1], [0, 1, .85, 0]); k = k * k * (3 - 2 * k); drop = -.07 * np.sin(np.pi * min(t0 / .8, 1)) ; lean = Q.from_rotvec([-.20 * k, .10 * k, 0]).as_matrix(); c = p[f, IX['Pelvis']].copy()
        for b in trunk: p[f, b] = c + lean @ (p[f, b] - c) + [0, drop, -.05 * k]; R[f, b] = lean @ R[f, b]
        for s, x in (('L', 1), ('R', -1)):
            g0 = np.array([x * .24, 1.30 + .07 * (s == 'L'), .30]); h0 = p[f, IX[s + ' Hand']].copy(); Rf = R[f, IX[s + ' Hand']].copy(); k2 = np.clip(k * 1.1, 0, 1); limb(g, R, p, f, [s + ' UpperArm', s + ' Forearm', s + ' Hand'], h0 * (1 - k2) + g0 * k2, np.array([x * 1., -1.1, -.4]), 'Spine2'); up = turn(R[f, IX[s + ' Forearm']] @ (j[IX[s + ' Finger2']] - j[IX[s + ' Hand']]), np.array([-x * .1, 1., .35])) @ R[f, IX[s + ' Forearm']]; Rh = Slerp([0, 1], Q.from_matrix([Rf, up]))(k2).as_matrix(); follow(g, R, p, f, s, Rh)
            for q, b in enumerate(('Thigh',)): i = IX[f'{s} {b}']; p[f, i] = p[f, IX['Pelvis']] + R[f, IX['Pelvis']] @ (j[i] - j[IX['Pelvis']])
            ph = np.clip((t0 - (.02 if s == 'R' else .30)) / .3, 0, 1); lift = .07 * np.sin(np.pi * ph); back = (-.16 if s == 'R' else .0) * (np.interp(t0, [0, .3, .7, 1], [0, 1, 1, 0])); limb(g, R, p, f, [s + ' Thigh', s + ' Calf', s + ' Foot'], foot[s] + [0, lift, back], np.array([x * .15, 0, 1.]), 'Pelvis'); i, o = IX[s + ' Foot'], IX[s + ' Toe0']; R[f, i] = Q.from_rotvec([lift * 3, 0, 0]).as_matrix() @ fr[s]; R[f, o] = R[f, i]; p[f, o] = p[f, i] + R[f, i] @ (j[o] - j[i])
    O['fright'] = ((R, p), 0, .95); return O
if __name__ == '__main__':
    out = {}; meta = {'bones': BONES, 'clips': {}, 'joints': {g: J[g].round(4).tolist() for g in 'mf'}}; col = 0; rows = {}
    for g in 'mf': out[g] = make(g)
    for k in out['m']: n = len(out['m'][k][0][0]); meta['clips'][k] = {'at': col, 'n': n - 1, 'm': [round(out['m'][k][1], 4), round(out['m'][k][2], 4)], 'f': [round(out['f'][k][1], 4), round(out['f'][k][2], 4)]}; col += n
    T = np.empty((2, col, NB, 7)); lowest = {}
    for gi, g in enumerate('mf'):
        for k, (A, t, d) in out[g].items():
            R, p = A; R, p = grip(g, R, p) if k not in () else (R, p); q = Q.from_matrix(R.reshape(-1, 3, 3)).as_quat().reshape(len(R), NB, 4)
            q[..., :] *= np.where((q * q[:1]).sum(-1, keepdims=True) < 0, -1, 1); a = meta['clips'][k]['at']; T[gi, a:a + len(R), :, :4] = q; T[gi, a:a + len(R), :, 4:] = p; f = [IX['L Toe0'], IX['R Toe0'], IX['L Foot'], IX['R Foot']]; lowest[g, k] = p[:, f, 1].min().round(3)
    print('columns', col, 'bones', NB); print({k: v for k, v in meta['clips'].items()}); print(lowest)
    # how well feet stay put: speed of the lower foot over the ground while it stands
    for g in 'mf':
        for k in ('walk', 'brisk', 'stroll', 'fast', 'jog'):
            c = meta['clips'][k]; a = T['mf'.index(g), c['at']:c['at'] + c['n'] + 1]; v = c[g][0] / c[g][1]; dt = c[g][1] / c['n']; z = a[:, [IX['L Toe0'], IX['R Toe0']], 6]; y = a[:, [IX['L Toe0'], IX['R Toe0']], 5]; sp = np.diff(z, axis=0) / dt + v; low = y[1:] < y.min() + .012; print(g, k, 'speed', round(v, 2), 'slip while planted m/s', np.abs(sp[low]).mean().round(3))
    np.savez(W + '/out/clips.npz', T=T); json.dump(meta, open(W + '/out/clips.json', 'w'))
