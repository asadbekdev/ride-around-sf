"""Bones and movement for the animals and the pram: joints, weights from where a vertex lies, loops made by hand. Game axes, metres."""
import numpy as np
from scipy.spatial.transform import Rotation as Q
from clips import turn
W = None
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rot = lambda x=0, y=0, z=0: Q.from_euler('YXZ', [y, x, z]).as_matrix()       # yaw, pitch (nose down > 0), roll
def frames(names, joints, par, n, pose, closed=True):       # pose(t, k) -> ({bone: (matrix relative to parent)}, {bone: shift})
    R = np.zeros((n + 1, len(names), 3, 3)); p = np.zeros((n + 1, len(names), 3))
    for f in range(n + 1):
        t = (f % n if closed else f) / n; A, B = pose(t)
        for b, nm in enumerate(names):
            q = par[b]; L = A.get(nm, np.eye(3)); s = B.get(nm, 0)
            if q < 0: R[f, b] = L; p[f, b] = joints[b] + s
            else: R[f, b] = R[f, q] @ L; p[f, b] = p[f, q] + R[f, q] @ (joints[b] - joints[q] + s)
    return R, p
class Rig:
    def __init__(s, names, joints, par): s.names, s.J, s.par, s.clips = list(names), np.array(joints, float), list(par), {}
    def add(s, name, n, dist, dur, pose, closed=True): s.clips[name] = (*frames(s.names, s.J, s.par, n, pose, closed), n, dist, dur)
# ---- dogs
KEEP = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Neck1', 'Neck2', 'Head', 'EarR', 'Ear L'] + [f'{s} {b}' for s in 'LR' for b in ('UpperArm', 'Forearm', 'Hand', 'Finger0', 'Thigh', 'Calf', 'Foot', 'Toe0')] + ['Tail', 'Tail1', 'Tail2']
def dog(file, stride, dur):
    d = np.load(file); n = [str(b).replace('Ear R', 'EarR') for b in d['bones']]; J0 = np.stack([d['rest'][:, 0, 3], d['rest'][:, 2, 3], -d['rest'][:, 1, 3]], 1); par0 = d['par']
    def up(k):
        while n[k] not in KEEP: k = par0[k]
        return KEEP.index(n[k])
    J = np.array([J0[n.index(b)] for b in KEEP]); par = [-1 if par0[n.index(b)] < 0 else up(par0[n.index(b)]) for b in KEEP]; lut = np.array([up(k) for k in range(len(n))]); r = Rig(KEEP, J, par); I = {b: k for k, b in enumerate(KEEP)}; H = J[I['Pelvis']][1]
    def legs(R, p, t, walk):
        for s, x in (('L', 1), ('R', -1)):
            for chain, ph, back in ((('Thigh', 'Calf', 'Foot', 'Toe0'), 0. if x > 0 else .5, True), (('UpperArm', 'Forearm', 'Hand', 'Finger0'), .22 if x > 0 else .72, False)):
                a, b, c, e = (I[f'{s} {q}'] for q in chain); toe = J[e].copy(); th = 0.
                if walk:
                    u = (t + ph) % 1; B = .62; S = stride
                    if u < B: v = u / B; toe[2] += S * B * (.5 - v); th = step(.72, 1, v) * .5 - (1 - step(0, .15, v)) * .12
                    else: v = (u - B) / (1 - B); w = v * v * (3 - 2 * v); toe[2] += S * B * (w - .5); lift = np.sin(np.pi * v ** .85); toe[1] += lift * H * (.13 if back else .16); th = (1 - v) * .5 + np.sin(np.pi * v) * (.75 if back else 1.1) - v * .12
                P = rot(x=th); C = toe + P @ (J[c] - J[e]); par_ = R[I['Pelvis']] if back else R[I['Spine2']]; pa = p[I['Pelvis']] + par_ @ (J[a] - J[I['Pelvis']]) if back else p[I['Spine2']] + par_ @ (J[a] - J[I['Spine2']])
                l1, l2 = np.linalg.norm(J[b] - J[a]), np.linalg.norm(J[c] - J[b]); D = C - pa; L = np.linalg.norm(D); g = D / L
                if L > (l1 + l2) * .998: L = (l1 + l2) * .998
                h = (l1 * l1 - l2 * l2 + L * L) / (2 * L); pole = J[b] - (J[a] + J[c]) / 2; pole = np.array([0, 0, 1. if back else -1.]) + pole * 2; pole -= g * (pole @ g); pole /= np.linalg.norm(pole); E = pa + g * h + pole * np.sqrt(max(l1 * l1 - h * h, 0)); w = pa + g * L
                p[a] = pa; R[a] = turn(J[b] - J[a], E - pa); p[b] = E; R[b] = turn(J[c] - J[b], w - E); p[c] = w; R[c] = P; p[e] = w + P @ (J[e] - J[c]); R[e] = rot(x=min(th * .4, .3))
    def make(name, n, dist, dur, pose, walk): r.add(name, n, dist, dur, pose); R, p = r.clips[name][:2]; [legs(R[f], p[f], (f % n) / n, walk) for f in range(n + 1)]
    s, c, pi2 = np.sin, np.cos, 2 * np.pi; curl = -.5 if 'Beagle' in file else .25
    make('walk', 24, stride, dur, lambda t: ({'Pelvis': rot(y=.05 * s(pi2 * t), z=.035 * s(pi2 * t)), 'Spine1': rot(y=-.05 * s(pi2 * t)), 'Spine2': rot(y=-.04 * s(pi2 * t), x=.02 * s(pi2 * 2 * t)), 'Neck1': rot(x=.05 * s(pi2 * 2 * t + 1)), 'Head': rot(x=-.05 * s(pi2 * 2 * t + .6), y=.05 * s(pi2 * t)), 'EarR': rot(z=.10 * s(pi2 * 2 * t)), 'Ear L': rot(z=-.10 * s(pi2 * 2 * t)), 'Tail': rot(y=.28 * s(pi2 * t), x=curl * .3), 'Tail1': rot(y=.22 * s(pi2 * t - .7)), 'Tail2': rot(y=.20 * s(pi2 * t - 1.4))}, {'Pelvis': np.array([0, .008 * c(pi2 * 2 * t) - .006, 0])}), True)
    wag = lambda t, k, a: a * s(pi2 * 14 * t - k) * (.35 + .65 * step(.2, .5, abs((t * 2) % 1 - .5) * 2))
    make('stand', 64, 0, 7., lambda t: ({'Neck1': rot(x=.08 * s(pi2 * t), y=.35 * s(pi2 * t)), 'Neck2': rot(y=.25 * s(pi2 * t)), 'Head': rot(y=.30 * s(pi2 * t + .3), z=.14 * s(pi2 * 2 * t)), 'Tail': rot(y=wag(t, 0, .35), x=curl * .3), 'Tail1': rot(y=wag(t, .8, .25)), 'Tail2': rot(y=wag(t, 1.6, .2))}, {}), False)
    dn = lambda t: step(0, .16, t) * (1 - step(.84, 1, t))
    make('sniff', 64, 0, 6., lambda t: ({'Spine2': rot(x=.10 * dn(t)), 'Neck': rot(x=.62 * dn(t)), 'Neck1': rot(x=.42 * dn(t), y=.25 * dn(t) * s(pi2 * 2 * t)), 'Neck2': rot(x=.22 * dn(t)), 'Head': rot(x=(-.15 + .08 * s(pi2 * 9 * t)) * dn(t), y=.18 * dn(t) * s(pi2 * 3 * t)), 'Tail': rot(y=wag(t, 0, .25), x=curl * .3)}, {'Pelvis': np.array([0, -.01 * dn(t), 0])}), False)
    return r, lut
def droop(d):       # shepherd -> labrador: soft ears that hang
    co = d['co'].copy(); n = [str(b).replace('Ear R', 'EarR') for b in d['bones']]
    for b, x in (('EarR', -1), ('Ear L', 1)):
        k = n.index(b); w = np.where(d['bi'] == k, d['bw'], 0).sum(1); j = np.array([d['rest'][k, 0, 3], d['rest'][k, 2, 3], -d['rest'][k, 1, 3]]); q = co - j; q = q * [1, .72, .9] @ rot(z=-x * 2.35, x=.35).T + [x * -.012, .012, 0]; co = co * (1 - w[:, None]) + (q + j) * w[:, None]
    m = np.linalg.norm(np.stack([co[:, 0]], 1), axis=1); t = np.isin(d['bi'][:, 0], [n.index(q) for q in ('Tail1', 'Tail2', 'Tail3')]); co[t, 0] *= .7; d['co'] = co; return d
# ---- birds that stand
def bird(h, hip, neck, legtop, names=('Body', 'Head', 'LegL', 'LegR')):
    r = Rig(names, [[0, hip, 0], neck, [legtop[0], legtop[1], legtop[2]], [-legtop[0], legtop[1], legtop[2]]], [-1, 0, -1, -1]); s = np.sin; pi2 = 2 * np.pi
    snap = lambda t, a: sum(v * step(k, k + .02, t) * (1 - step(e, e + .02, t)) for k, e, v in a)
    r.add('stand', 48, 0, 6., lambda t: ({'Head': rot(y=snap(t, [(.08, .3, .9), (.38, .56, -.7), (.7, .86, .4)]), z=snap(t, [(.2, .3, .3), (.72, .8, -.35)]))}, {'Body': np.array([0, h * .008 * s(pi2 * 2 * t), 0])}))
    dip = lambda t: sum(step(a, a + .10, t) * (1 - step(a + .14, a + .26, t)) for a in (.05, .33, .62)); lean = lambda t: step(0, .08, t) * (1 - step(.88, 1, t))
    r.add('peck', 48, 0, 2.6, lambda t: ({'Body': rot(x=.38 * lean(t) + .50 * dip(t)), 'Head': rot(x=.35 * lean(t) + .85 * dip(t), y=.25 * s(pi2 * t) * (1 - dip(t)))}, {}))
    r.add('walk', 16, h * .62, .52, lambda t: ({'LegL': rot(x=.55 * s(pi2 * t)), 'LegR': rot(x=-.55 * s(pi2 * t)), 'Body': rot(z=.05 * s(pi2 * t), x=.04)}, {'Head': np.array([0, 0, h * .09 * (2 * abs((2 * t) % 1 - .5) - .5)])})); return r
def birdweights(co, legy, legz, necky, neckz, sm):       # Body Head LegL LegR
    x, y, z = co.T; leg = step(legy + sm, legy - sm, y) * (z > legz); head = step(necky - sm, necky + sm, y) * step(neckz - sm, neckz + sm, z) * (1 - leg); w = np.zeros((len(co), 4)); w[:, 1] = head; w[:, 2] = leg * (x > 0); w[:, 3] = leg * (x <= 0); w[:, 0] = 1 - w.sum(1); return w
# ---- birds that fly: Body, wing in two parts each side, Head, Tail
def flyer(S, L):       # half span, half length
    y = .055 * S / .68; r = Rig(('Body', 'L1', 'L2', 'R1', 'R2', 'Head', 'Tail'), [[0, y, 0], [.08 * S, y, .02], [.44 * S, y, .02], [-.08 * S, y, .02], [-.44 * S, y, .02], [0, y, L * .5], [0, y, -L * .55]], [-1, 0, 1, 0, 3, 0, 0]); s = np.sin; pi2 = 2 * np.pi
    r.add('glide', 32, 0, 5., lambda t: ({'Body': rot(z=.10 * s(pi2 * t), x=.03 * s(pi2 * 2 * t)), 'L1': rot(z=.20 + .04 * s(pi2 * t + 1)), 'L2': rot(z=-.27 + .05 * s(pi2 * t)), 'R1': rot(z=-.20 + .04 * s(pi2 * t + 1)), 'R2': rot(z=.27 + .05 * s(pi2 * t)), 'Tail': rot(z=-.10 * s(pi2 * t)), 'Head': rot(y=.22 * s(pi2 * t + 2), x=.12)}, {}))
    def flap(A, B): return lambda t: ({'Body': rot(x=-.05), 'L1': rot(z=.16 + A * s(pi2 * t), x=-.12 * np.cos(pi2 * t)), 'L2': rot(z=-.22 + B * s(pi2 * t - 1.15), x=-.2 * np.cos(pi2 * t - .5)), 'R1': rot(z=-.16 - A * s(pi2 * t), x=-.12 * np.cos(pi2 * t)), 'R2': rot(z=.22 - B * s(pi2 * t - 1.15), x=-.2 * np.cos(pi2 * t - .5)), 'Tail': rot(x=.06 * s(pi2 * t)), 'Head': rot(x=.1)}, {'Body': np.array([0, -.05 * S * s(pi2 * t), 0])})
    r.add('flap', 20, 0, .42, flap(.55, .55)); r.add('burst', 16, 0, .12, flap(.95, .6)); return r
def flyweights(co, S, L):
    x, y, z = co.T; a = np.abs(x) / S; w1 = step(.06, .12, a); w2 = step(.38, .50, a); w = np.zeros((len(co), 7)); b = x > 0; w[:, 1] = w1 * (1 - w2) * b; w[:, 2] = w2 * b; w[:, 3] = w1 * (1 - w2) * ~b; w[:, 4] = w2 * ~b; q = 1 - w1; w[:, 5] = q * step(.42 * L, .58 * L, z); w[:, 6] = q * step(-.45 * L, -.65 * L, z); w[:, 0] = 1 - w.sum(1); return w
# ---- sea lion: Body, two neck bones, Head
def sealion():
    r = Rig(('Body', 'Neck', 'Neck2', 'Head'), [[0, .25, 0], [0, .42, .46], [0, .66, .56], [0, .86, .60]], [-1, 0, 1, 2]); s = np.sin; pi2 = 2 * np.pi; br = lambda t, k: .012 * s(pi2 * k * t)
    r.add('sway', 64, 0, 5.6, lambda t: ({'Neck': rot(x=-.10 + .10 * s(pi2 * 2 * t), y=.22 * s(pi2 * t), z=.12 * s(pi2 * t)), 'Neck2': rot(x=-.12 + .10 * s(pi2 * 2 * t + .8), y=.30 * s(pi2 * t - .3)), 'Head': rot(x=-.28 + .16 * s(pi2 * 3 * t), y=.35 * s(pi2 * t - .6), z=.15 * s(pi2 * 2 * t))}, {'Body': np.array([0, br(t, 1), 0])}))
    r.add('rest', 48, 0, 7., lambda t: ({'Neck': rot(x=.72 + br(t, 2), y=.10), 'Neck2': rot(x=.62, y=.12), 'Head': rot(x=-1.02 + br(t, 2), y=.16, z=.2)}, {'Body': np.array([0, br(t, 2), 0])}))
    r.add('bark', 48, 0, 3.4, lambda t: ({'Neck': rot(x=-.22 + .10 * abs(s(pi2 * 3 * t))), 'Neck2': rot(x=-.10 - .10 * abs(s(pi2 * 3 * t))), 'Head': rot(x=-.45 + .28 * abs(s(pi2 * 3 * t)), y=.2 * s(pi2 * t))}, {'Body': np.array([0, br(t, 1), 0])})); return r
def sealionweights(co):
    x, y, z = co.T; u = np.where(z > .2, y + .35 * (z - .55), 0) * (np.abs(x) < .34); a, b, c = step(.36, .56, u), step(.60, .74, u), step(.80, .92, u); w = np.zeros((len(co), 4)); w[:, 3] = c; w[:, 2] = b * (1 - c); w[:, 1] = a * (1 - b) * (1 - c); w[:, 0] = 1 - w.sum(1); return w
