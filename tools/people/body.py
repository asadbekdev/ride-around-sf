"""Hand-made poses: a body one can bend, and hands and feet that go where they are told (inverse kinematics). Used by poses.py. Game axes: y up, facing +z, the left side is +x."""
import numpy as np, clips as CL
from scipy.spatial.transform import Rotation as Q
IX, NB, J, BONES = CL.IX, CL.NB, CL.J, CL.BONES; X, Y, Z = np.eye(3); V = lambda *a: np.array(a, float)
UP = {'Pelvis': None, 'Spine': 'Pelvis', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Spine2', 'Head': 'Neck', 'Root': None, 'Grip': None}
for s in 'LR': UP.update({f'{s} Clavicle': 'Spine2', f'{s} UpperArm': f'{s} Clavicle', f'{s} Forearm': f'{s} UpperArm', f'{s} Hand': f'{s} Forearm', f'{s} Finger2': f'{s} Hand', f'{s} Finger21': f'{s} Finger2', f'{s} Thigh': 'Pelvis', f'{s} Calf': f'{s} Thigh', f'{s} Foot': f'{s} Calf', f'{s} Toe0': f'{s} Foot'})
def under(b): l = [b]; [l.append(c) for c in BONES if UP[c] in l]; [l.append(c) for c in BONES if UP[c] in l and c not in l]; return l
SUB = {b: [IX[c] for c in BONES if any(k == b for k in (lambda f, c: (lambda r: r(r, c))(f))(lambda r, c: [c] + (r(r, UP[c]) if UP[c] else []), c))] for b in BONES}
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12); rot = lambda axis, deg: Q.from_rotvec(unit(axis) * np.radians(deg)).as_matrix()
def frame(a, b): a = unit(a); b = unit(b - a * (a @ b)); return np.stack([a, b, np.cross(a, b)], 1)
def thumb(g, s):
    d = np.load(f"{CL.W}/lod/{'Male_Adult_20' if g == 'm' else 'Female_Adult_05'}_0.npz"); n = list(d['bones']); return d['rest'][n.index(s + ' Finger0'), :3, 3] @ CL.C.T
HAND = {}       # the hand as modelled: ways of the fingers, the thumb and the palm
for g in 'mf':
    for s in 'LR': h = J[g][IX[s + ' Hand']]; f = unit(J[g][IX[s + ' Finger2']] - h); t = thumb(g, s) - h; t = unit(t - f * (t @ f)); HAND[g, s] = f, t, np.cross(f, t) if s == 'L' else np.cross(t, f)
class Body:
    def __init__(s, g, R=None, p=None): s.g = g; s.j = J[g]; s.R = np.tile(np.eye(3), (NB, 1, 1)) if R is None else R.copy(); s.p = s.j.copy() if p is None else p.copy()
    def copy(s): return Body(s.g, s.R, s.p)
    def at(s, b): return s.p[IX[b]]
    def move(s, v): s.p[:NB - 2] += v; return s
    def turn(s, b, R):       # with everything that hangs on it
        c = s.p[IX[b]].copy(); l = SUB[b]; s.p[l] = c + (s.p[l] - c) @ R.T; s.R[l] = R @ s.R[l]; return s
    def bend(s, deg, axis=X, bones=(('Spine', .3), ('Spine1', .35), ('Spine2', .35))):       # +x: forward
        for b, k in bones: s.turn(b, rot(axis, deg * k)) if deg else 0
        return s
    def head(s, deg, axis=X): return s.bend(deg, axis, (('Neck', .4), ('Head', .6)))
    def two(s, names, goal, pole, h0):       # a limb with a hinge in the middle; returns where its end got to
        a, b, c = (IX[n] for n in names); j = s.j; A = s.p[a]; l1, l2 = np.linalg.norm(j[b] - j[a]), np.linalg.norm(j[c] - j[b]); d = goal - A; L = np.clip(np.linalg.norm(d), abs(l1 - l2) * 1.05 + 1e-3, (l1 + l2) * .9985); d = unit(d); h = (l1 * l1 - l2 * l2 + L * L) / (2 * L); q = unit(pole - d * (pole @ d)); e = A + d * h + q * np.sqrt(max(l1 * l1 - h * h, 0)); w = A + d * L; hinge = unit(np.cross(d, q)) * -1.
        s.R[a] = frame(e - A, hinge) @ frame(j[b] - j[a], h0).T; s.R[b] = frame(w - e, hinge) @ frame(j[c] - j[b], h0).T; s.p[b] = e; s.p[c] = w; return w
    def arm(s, side, goal, fingers, palm, pole=None, hold=(.078, .026), twist=.6):       # goal: what lies in the hand; fingers, palm: the ways they point
        g, j = s.g, s.j; f0, t0, n0 = HAND[g, side]; f = unit(fingers); n = unit(palm - f * (np.dot(palm, f))); k = 1 if side == 'L' else -1; t = np.cross(n, f) * k; F0 = np.stack([f0, t0, n0], 1); F = np.stack([f, t, n], 1); Rh = F @ F0.T
        c, u, a, h = (IX[f'{side} {b}'] for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand')); wrist = np.asarray(goal, float) - f * hold[0] - n * hold[1]; pole = V(k * .5, -1, -.5) if pole is None else np.asarray(pole, float); s.p[u] = s.p[c] + s.R[c] @ (j[u] - j[c]); h0 = np.cross(j[a] - j[u], j[h] - j[a]); s.two([f'{side} {b}' for b in ('UpperArm', 'Forearm', 'Hand')], wrist, pole, h0)
        x = unit(s.p[h] - s.p[a]); q = Q.from_matrix(Rh @ s.R[a].T).as_rotvec(); a2 = 2 * np.arctan2(np.sin(np.linalg.norm(q) / 2) * (unit(q) @ x), np.cos(np.linalg.norm(q) / 2)); a2 = (a2 + np.pi) % (2 * np.pi) - np.pi; s.R[a] = Q.from_rotvec(x * a2 * twist).as_matrix() @ s.R[a]; s.R[h] = Rh; s.fingers(side); return s
    def far(s, side, goal, fingers, palm, hold=(.078, .026)):       # how much of the arm it takes to get there: 1 = all of it
        f = unit(fingers); n = unit(palm - f * (np.dot(palm, f))); c, u, a, h = (IX[f'{side} {b}'] for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand')); j = s.j; A = s.p[c] + s.R[c] @ (j[u] - j[c]); return np.linalg.norm(np.asarray(goal, float) - f * hold[0] - n * hold[1] - A) / (np.linalg.norm(j[a] - j[u]) + np.linalg.norm(j[h] - j[a]))
    def reach(s, arms, most=.965, up=40):       # leans forward (the head stays up) until the arms are long enough; arms: [(side, goal, fingers, palm)]
        if max(s.far(*a) for a in arms) <= most: return s
        lo, hi = 0., float(up)
        for _ in range(18): m = (lo + hi) / 2; b = s.copy().bend(m); ok = max(b.far(*a) for a in arms) <= most; lo, hi = (lo, m) if ok else (m, hi)
        return s.bend(hi).head(-hi * .85)
    def feet(s): return {k: (s.at(k + ' Foot').copy(), s.R[IX[k + ' Foot']].copy(), s.R[IX[k + ' Toe0']].copy()) for k in 'LR'}
    def keep(s, feet, pole=None):       # legs to where the feet were
        for k, (w, Rf, Rt) in feet.items(): i, o, t = (IX[f'{k} {b}'] for b in ('Foot', 'Toe0', 'Thigh')); s.p[t] = s.p[0] + s.R[0] @ (s.j[t] - s.j[0]); s.two([f'{k} {b}' for b in ('Thigh', 'Calf', 'Foot')], w, V((1 if k == 'L' else -1) * .14, 0, 1) if pole is None else pole[k], X); s.R[i] = Rf; s.R[o] = Rt; s.p[o] = s.p[i] + Rf @ (s.j[o] - s.j[i])
        return s
    def fingers(s, side, a=8, b=10):       # degrees by which they close
        h, k, l = (IX[side + q] for q in (' Hand', ' Finger2', ' Finger21')); f0, t0, n0 = HAND[s.g, side]; ax = np.cross(f0, n0); j = s.j; r = rot(ax, a); s.R[k] = s.R[h] @ r; s.p[k] = s.p[h] + s.R[h] @ (j[k] - j[h]); s.p[l] = s.p[k] + s.R[k] @ (j[l] - j[k]); s.R[l] = s.R[k] @ rot(ax, b); return s
    def fist(s, side, k=1.): return s.fingers(side, 62 * k, 78 * k)
    def held(s, side, hold=(.078, .026)): f, t, n = HAND[s.g, side]; h = IX[side + ' Hand']; return s.p[h] + s.R[h] @ (f * hold[0] + n * hold[1])
    def ball(s, side): return V(s.j[IX[side + ' Toe0']][0], 0, s.j[IX[side + ' Toe0']][2] - .012)       # of the foot, on its sole, as modelled
    def sole(s, side, k): return s.ball(side) * k + V(s.j[IX[side + ' Foot']][0], 0, s.j[IX[side + ' Foot']][2] - .02) * (1 - k)
    def leg(s, side, goal, pitch=0, yaw=0, roll=0, pole=None, point=1., toe=0):       # goal: under the ball of the foot (point 1), the heel (0); pitch: heel up; yaw: toes outwards
        j = s.j; t, c, f, o = (IX[f'{side} {b}'] for b in ('Thigh', 'Calf', 'Foot', 'Toe0')); k = 1 if side == 'L' else -1; Rf = rot(Y, k * (yaw - 12)) @ rot(X, pitch) @ rot(Z, k * roll); own = s.sole(side, point); ankle = np.asarray(goal, float) - Rf @ (own - j[f]); s.p[t] = s.p[IX['Pelvis']] + s.R[IX['Pelvis']] @ (j[t] - j[IX['Pelvis']]); pole = V(k * .12, 0, 1) if pole is None else np.asarray(pole, float)
        s.two([f'{side} {b}' for b in ('Thigh', 'Calf', 'Foot')], ankle, pole, X); s.R[f] = Rf; s.R[o] = Rf @ rot(X, -toe); s.p[o] = s.p[f] + Rf @ (j[o] - j[f]); return s
    def foot(s, side, point=1.): f = IX[side + ' Foot']; return s.p[f] + s.R[f] @ (s.sole(side, point) - s.j[f])
def strip(bodies): return np.stack([b.R for b in bodies]), np.stack([b.p for b in bodies])
def small(A, bones, gain=1.):       # the little movements of a recorded clip: how each bone leaves its mean against its parent; rows of rotations
    R = A[0]; out = {}
    for b in bones: L = np.einsum('fji,fjk->fik', R[:, IX[UP[b]]], R[:, IX[b]]); m = Q.from_matrix(L[:-1]).mean(); out[b] = (Q.from_rotvec((Q.from_matrix(L) * m.inv()).as_rotvec() * gain)).as_matrix()
    return out
def alive(B, moves, f):       # and put on a pose
    for b, r in moves.items(): q = B.R[IX[UP[b]]]; B.turn(b, q @ r[f] @ q.T)
    return B
class Skin:       # the outside of a figure, to measure what it touches
    def __init__(s, name, lod=1):
        d = np.load(f'{CL.W}/lod/{name}_{lod}.npz'); B = [str(b) for b in d['bones']]; par = d['par']
        def up(k):
            n = B[k]
            if n in IX: return IX[n]
            if 'Finger' in n and not n.endswith(('Finger0', 'Finger01', 'Finger02')): return IX[n[:2] + ('Finger2' if len(n.split('Finger')[1]) == 1 else 'Finger21')]
            return up(par[k])
        lut = np.array([up(k) for k in range(len(B))] + [0]); s.g = 'f' if 'Female' in name else 'm'; s.co = d['co'].astype(float); s.w = np.zeros((len(s.co), NB)); [np.add.at(s.w, (np.arange(len(s.w)), lut[d['bi'][:, k]]), d['bw'][:, k] * (d['bi'][:, k] >= 0)) for k in range(8)]; s.w /= s.w.sum(1, keepdims=True) + 1e-12; s.main = s.w.argmax(1); s.tri = d['tri']; s.uv = d['uv']; s.mat = d['mat']
    def pose(s, R, p): return np.einsum('vb,bvi->vi', s.w, np.einsum('bij,bvj->bvi', R, s.co[None] - J[s.g][:, None]) + p[:, None])
    def part(s, *names): return np.isin(s.main, [IX[n] for n in names])
