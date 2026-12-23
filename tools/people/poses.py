"""Movements the Rocketbox clips do not have, made by hand on a body with inverse kinematics (body.py), kept alive with the small movements of recorded clips. pack.py calls make(); called by itself it measures
what hands, feet and seats touch: .venv/bin/python tools/people/poses.py <work folder>
Where something has to be touched there is one clip for each of the three sizes ('cycle 0', 'cycle 1', 'cycle 2'; SIZES here = SIZES in src/features/people/cast.ts): a small person's hands reach the same bar."""
import sys, numpy as np, clips as CL
from scipy.spatial.transform import Rotation as Q
from body import Body, Skin, IX, NB, J, HAND, V, X, Y, Z, rot, unit, strip, small, alive
SIZES = {'m': [.94, .975, 1.01], 'f': [.92, .955, .99]}; CHILD = {'m': [.62, .70, .79], 'f': [.645, .73, .82]}       # shares of the grown-up figure
SKIN = {g: Skin('Male_Adult_20' if g == 'm' else 'Female_Adult_14') for g in 'mf'}
sin, cos, pi = np.sin, np.cos, np.pi; ease = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1)); TRUNK = ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head')
def key(t, *k):       # smooth way through (time, value), round and round
    T = [a for a, _ in k]; A = [np.asarray(b, float) for _, b in k]; t = t % 1
    for i in range(len(T)):
        a, b = T[i], T[i + 1] if i + 1 < len(T) else T[0] + 1
        if a <= t <= b: u = ease((t - a) / (b - a)); return A[i] * (1 - u) + A[(i + 1) % len(T)] * u
    a, b = T[-1] - 1, T[0]; u = ease((t - a) / (b - a)); return A[-1] * (1 - u) + A[0] * u
def lay(b, floor=0., back=None, on=None, wall=('Pelvis', 'Spine', 'Spine1', 'Spine2', 'L Clavicle', 'R Clavicle')):       # sets a body down: its lowest point at `floor`, its back at `back`
    v = SKIN[b.g].pose(b.R, b.p); m = SKIN[b.g].part(*on) if on else np.ones(len(v), bool); d = V(0, floor - np.sort(v[m, 1])[2], 0)
    if back is not None: d[2] = back - np.sort(v[SKIN[b.g].part(*wall), 2])[2]
    return b.move(d)
def make(g, O):
    out = {}; j = J[g]; tall = 1. if g == 'm' else .97; idle = O['idle'][0]; k1 = {'L': 1, 'R': -1}; seat = .118 if g == 'm' else .122
    def lib(name, a=0, b=None): A, t = CL.clip(g, name); return (A[0][a:b], A[1][a:b]), t
    def full(A, t=0., d=1.): return (A, t, d)
    def stand(f=0): return Body(g, idle[0][f], idle[1][f])
    def upper(b, src, f, arms='LR', rest=True):       # chest, head and arms of a recorded clip on another lower body: angles against the hips
        for q in TRUNK: L = src[0][f, IX[UPB[q]]].T @ src[0][f, IX[q]]; own = b.R[IX[UPB[q]]].T @ b.R[IX[q]]; w = b.R[IX[UPB[q]]]; b.turn(q, w @ L @ own.T @ w.T)
        for s in arms:
            for q in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger2', 'Finger21'): n = f'{s} {q}'; u = IX['Spine2'] if q == 'Clavicle' else IX[UPB[n]]; L = src[0][f, u].T @ src[0][f, IX[n]]; w = b.R[u]; own = w.T @ b.R[IX[n]]; b.turn(n, w @ L @ own.T @ w.T)
        return b
    still = small(idle, TRUNK); n0 = len(idle[0]) - 1       # 48 columns of standing about, 8 s
    calm = lambda f, n: int(round(f * n0 / n)) % n0
    def hang(b, s, fwd=.02, out=.05, bent=.0):       # an arm that just hangs
        a = b.at(f'{s} UpperArm'); L = np.linalg.norm(j[IX['L Forearm']] - j[IX['L UpperArm']]) + np.linalg.norm(j[IX['L Hand']] - j[IX['L Forearm']]); k = k1[s]; return b.arm(s, a + V(k * out, -L * (.985 - bent) - .07, fwd), V(-k * .06, -1, .12), V(-k, 0, -.25), (k * .4, 0, -1), hold=(.07, 0))
    # ---- on the ground
    def sit(t, knees):
        b = Body(g).move(V(0, seat - j[0][1], 0)); f = calm(t, 1); b.turn('Pelvis', rot(X, -16 if not knees else -12)); b.bend(20 if not knees else 26).head(6 + 5 * sin(2 * pi * t) if not knees else -8); b.turn('Neck', rot(Y, 9 * sin(2 * pi * t + 1))); alive(b, still, f); lay(b, 0, -.275, ('Pelvis',)); hz = b.at('Pelvis')[2]
        if not knees:
            for s, x, z in (('L', .17, .955), ('R', -.20, .915)): b.leg(s, V(x, .047 if g == 'm' else .025, hz + z * (j[IX['L Thigh']][1] - .09)), -62, 26 if s == 'L' else 34, pole=V(k1[s] * .35, 1, 0), point=0)
            for s in 'LR': K = b.at(s + ' Calf') * .5 + b.at(s + ' Thigh') * .5; b.arm(s, K + V(-k1[s] * .035, .085, .02), V(-k1[s] * .35, -.12, 1), V(-k1[s] * .15, -1, 0), V(k1[s] * .9, -.4, -.5), hold=(.07, .0))
        else:
            for s, x, z in (('L', .16, .34), ('R', -.15, .30)): b.leg(s, V(x, 0, hz + .50 * tall + z - .30), 0, 14, pole=V(k1[s] * .06, 1, .3))
            for s, h in (('L', V(.055, -.02, .15)), ('R', V(-.04, -.05, .16))): K = b.at(s + ' Calf'); b.arm(s, V(h[0], K[1] + .015 + h[1], K[2] + h[2]), V(-k1[s] * .55, -.55, .6), V(-k1[s] * .5, -.45, -.5), V(k1[s], -.55, -.35), hold=(.07, .0)); b.fingers(s, 22, 26)
        return b
    n = 24; out['sitwall'] = full(strip([sit(f / n, False) for f in range(n + 1)]), 0, 9); out['sitwall2'] = full(strip([sit(f / n, True) for f in range(n + 1)]), 0, 9.5)
    def sleep(t):       # made standing, then laid on the right side: that way -x is down
        b = Body(g); br = sin(2 * pi * t); b.turn('Pelvis', rot(X, 8)); b.bend(26 + 1.2 * br).head(14).bend(-5, Z); b.bend(-7, Z, (('Neck', .5), ('Head', .5)))
        P = b.at('Pelvis'); b.leg('R', P + V(-.10, -.60, .02), 38, 0, pole=V(-.1, .15, 1)); b.leg('L', P + V(-.035, -.50, .10), 42, -4, pole=V(-.3, .2, 1))
        h = b.at('Head'); b.turn('R Clavicle', rot(Y, 22)); b.arm('R', h + V(-.115, .03, .10), V(.0, .55, .5), V(1, 0, 0), V(.5, -.5, 1), hold=(.07, .02)); c = b.at('Spine2'); b.arm('L', V(-.085, c[1] - .02, c[2] + .30), V(-.5, .35, .6), V(-1, -.1, -.4), V(.05, -1, .35), hold=(.07, .02))
        M = rot(Z, 90); c = b.at('Pelvis').copy(); b.p[:NB - 2] = (b.p[:NB - 2] - c) @ M.T; b.R[:NB - 2] = M @ b.R[:NB - 2]; b.move(V(-.02, .3, -.07)); return lay(b, -.012, on=('Pelvis', 'Spine1', 'Spine2', 'R Clavicle', 'R Thigh', 'R UpperArm'))
    n = 12; out['sleep'] = full(strip([sleep(f / n) for f in range(n + 1)]), 0, 4.6)
    # ---- standing, but only just
    def bent(t, deep):
        b = stand(); a = 2 * pi * t; sway = sin(a) + .35 * sin(2 * a + .8); side = .5 * sin(a + 1.9); hip, back = (52, 44) if deep else (24, 34); knee = (.055 if deep else .035) + .012 * sin(a + .6)
        c = b.at('Pelvis').copy(); b.move(V(.012 * side, -knee, (-.15 if deep else -.075) + .010 * sway)); b.turn('Pelvis', rot(X, hip + 2.6 * sway)); b.turn('Pelvis', rot(Z, 1.6 * side)); b.bend(back + 2.0 * sin(a - .7)); b.head(26 + 3 * sin(a - 1.2) if deep else 30 + 3 * sin(a - 1.2)); b.turn('Neck', rot(Y, 5 * side))
        for s in 'LR': b.leg(s, V(k1[s] * .135, 0, .075 if s == 'L' else .045), 0, 12); hang(b, s, .05 + .035 * sin(a - 1.1 - .4 * k1[s]), .0 if deep else .035, .02).fingers(s, 14, 18)
        return b
    n = 28; out['bent'] = full(strip([bent(f / n, True) for f in range(n + 1)]), 0, 8.5); out['bent2'] = full(strip([bent(f / n, False) for f in range(n + 1)]), 0, 7.5)
    look = O['look'][0]; seen = small(look, TRUNK, .8)
    def lean(t):       # the back on the wall, one foot crossed over the other, thumbs in the pockets
        b = stand(); f = int(round(t * (len(look[0]) - 1))) % (len(look[0]) - 1); b.move(V(0, -.035, 0)); b.turn('Pelvis', rot(X, -7)).bend(1); b.head(8); alive(b, seen, f); lay(b, 0, -.215); b.move(V(0, -b.p[0][1] + idle[1][0][0][1] - .045, 0)); hz = b.at('Pelvis')[2]
        b.leg('L', V(.10, 0, .235), 0, 6); b.leg('R', V(-.135, 0, .20), 0, 16)
        for s in 'LR': P = b.at(s + ' Thigh'); b.arm(s, P + V(k1[s] * .098, .035, .085), V(-k1[s] * .30, -1, .22), V(-k1[s], -.25, -.35), V(k1[s] * .8, 0, -1), hold=(.075, .012)).fingers(s, 16, 22)
        return b
    n = 40; out['lean'] = full(strip([lean(f / n) for f in range(n + 1)]), 0, 7.5)
    # ---- low, and busy
    cr, _ = lib('crouch_idle'); cm = CL.loop(*cr, 150, 16); cr = CL.cols(cm, 48); sq = small(cr, TRUNK)
    def crouch(t):
        f = int(round(t * 48)) % 48; b = Body(g, cr[0][f], cr[1][f]); feet = b.feet(); knee = {s: unit(b.at(s + ' Calf') - (b.at(s + ' Thigh') + b.at(s + ' Foot')) / 2) for s in 'LR'}; b.turn('Pelvis', rot(X, 14)).keep(feet, knee); b.bend(20).head(-4 + 4 * sin(2 * pi * t)); c = V(-.03, 0, .45)
        L = key(t, (0, (.11, .10, .03)), (.22, (.05, .16, -.02)), (.40, (.12, .09, .05)), (.62, (.07, .13, .02)), (.82, (.13, .08, -.01))); r = key(t, (.05, (-.10, .11, .0)), (.2, (-.02, .16, .05)), (.36, (-.13, .09, .04)), (.55, (-.05, .15, -.03)), (.72, (-.11, .10, .05)), (.9, (-.03, .13, .02)))
        for s, q in (('L', L), ('R', r)): b.arm(s, c + q, V(-k1[s] * .25, -.55, .8), V(-k1[s] * .45, -.8, -.3), V(k1[s] * 1., .1, -.6), hold=(.08, .02)).fingers(s, 25 + 14 * sin(6 * pi * t + k1[s]), 30)
        return b
    n = 48; out['crouch'] = full(strip([crouch(f / n) for f in range(n + 1)]), 0, 7)
    def squat(t):
        b = stand(); f = calm(t, 1); b.move(V(0, .30 - b.p[0][1], -.13 - b.p[0][2])); b.turn('Pelvis', rot(X, 20)); b.bend(34).head(-32 + 4 * sin(2 * pi * t)); b.turn('Neck', rot(Y, 12 * sin(2 * pi * t + .5))); alive(b, still, f)
        for s in 'LR': b.leg(s, V(k1[s] * .185, 0, .13), 0, 26, pole=V(k1[s] * .62, .7, 1))
        for s in 'LR': K = b.at(s + ' Calf'); b.arm(s, V(k1[s] * (.055 if s == 'L' else .045), K[1] - .02, K[2] + .155), V(-k1[s] * .75, -.45, .45), V(-k1[s] * .35, -.65, -.45), V(k1[s], -.6, -.2), hold=(.07, .0)).fingers(s, 24, 30)
        return b
    n = 24; out['squat'] = full(strip([squat(f / n) for f in range(n + 1)]), 0, 8)
    talk = O['talk'][0]; nt = len(talk[0]) - 1
    def kneel(t):
        b = stand(); f = int(round(t * nt)) % nt; f = min(f, nt - 1); b.move(V(0, .475 - b.p[0][1], .02 - b.p[0][2])); upper(b, talk, f, 'LR'); b.turn('Pelvis', rot(X, 7)); b.head(8); hip = b.at('Pelvis')
        b.leg('L', V(.125, 0, .43), 0, 8, pole=V(.12, .6, 1)); b.leg('R', V(-.12, .022, -.33), 72, 4, pole=V(-.1, -.7, 1), toe=60); K = b.at('L Calf'); b.arm('L', K + V(-.01, .075, .03), V(-.35, -.25, 1), V(-.1, -1, -.1), V(1, -.2, -.4), hold=(.07, .0)); return b
    n = 80; out['kneeltalk'] = full(strip([kneel(f / n) for f in range(n + 1)]), 0, 10)
    # ---- talk
    A, _ = lib('gestic_talk_nervous_01'); A = CL.loop(*A, 330, 18); B = []; A = CL.cols(A, 96)
    for f in range(97): b = Body(g, A[0][f], A[1][f]); a = 2 * pi * f / 96; b.head(9 + 5 * sin(a * 2)); b.turn('Neck', rot(Y, 17 * sin(a) + 9 * sin(3 * a + 1))); B.append(b)
    out['mutter'] = full(strip(B), 0, 11); A, _ = lib('gestic_talk_angry_02'); A = CL.loop(*A, 330, 18); out['argue'] = full(CL.cols(A, 96), 0, 11)
    A, _ = lib('wave_01', 0, 87 if g == 'm' else 82); out['wave'] = full(CL.cols(closed(A), 44), 0, 2.8); A, _ = CL.clip('m', 'cheer_02'); A = A[0][290:385], A[1][290:385]; A = CL.loop(*A, 60, 14); A = CL.cols(A, 40); out['cheer'] = full(A if g == 'm' else strip([upper(stand(), A, f) for f in range(41)]), 0, 2)
    # ---- running, and what children do
    A, t = lib('run_neutral_01'); out['run'] = full(CL.cols(A, 26), t, (len(A[0]) - 1) / 30)
    wk, tw, dw = O['walk']; nw = len(wk[0]) - 1
    def skip(t):       # step, hop, step, hop
        b = stand(); D, T = 1.75, .92; a = 4 * pi * t; air = max(0, sin(a - .9)); b.move(V(0, -.03 + .085 * air, 0)); b.turn('Pelvis', rot(X, 5)); b.turn('Pelvis', rot(Y, -7 * cos(2 * pi * t))); b.bend(8 * cos(2 * pi * t), Y).bend(-2)
        for s in 'LR':
            u = (t + (0 if s == 'R' else .5)) % 1       # 0..: this foot lands; hops on until .5; then its knee comes up
            if u < .5: hop = sin(pi * np.clip((u - .18) / .20, 0, 1)); z = .26 - D * u + D * .20 * ease((u - .17) / .22); y = .012 + .075 * hop; pitch = -5 * (1 - ease(u / .06)) + 34 * hop + 46 * ease((u - .43) / .07)
            else: q = (u - .5) / .5; z0, z1 = .26 - D * .5 + D * .20, .26; z = z0 + (z1 - z0) * ease(q) + .02 * sin(pi * q); y = .025 * (1 - q) + .36 * sin(pi * ease(q * .96 + .02)) ** .9; pitch = 46 - 60 * ease(q * 1.25)
            b.leg(s, V(k1[s] * .085, y, z), pitch, 2, pole=V(k1[s] * .05, .1, 1), toe=.75 * max(0, pitch) * (1 - ease(y / .12))); w = -cos(2 * pi * (t + (0 if s == 'L' else .5)) - .35); U = b.at(s + ' UpperArm'); b.arm(s, U + V(k1[s] * .10, -.42 + .12 * abs(w) + .05 * max(0, w), .10 + .30 * w), V(-k1[s] * .1, -.5 + .5 * w, .8), V(-k1[s], -.2, 0), V(k1[s] * .3, -.2, -1), hold=(.07, 0)).fingers(s, 22, 26)
        return b
    n = 36; out['skip'] = full(strip([skip(f / n) for f in range(n + 1)]), 1.75, .92)
    def hop(t):       # both feet, on the spot
        b = stand(); y = .15 * sin(pi * np.clip((t - .30) / .42, 0, 1)); dip = .13 * np.exp(-((t - .20) / .085) ** 2) + .10 * np.exp(-((t - .80) / .07) ** 2); b.move(V(0, y - dip - .01, -.02 * dip / .13)); b.turn('Pelvis', rot(X, 14 * dip / .13)); b.bend(12 * dip / .13).head(-14 * dip / .13); up = ease((t - .22) / .16) * (1 - ease((t - .62) / .2))
        for s in 'LR': U = b.at(s + ' UpperArm'); b.leg(s, V(k1[s] * .08, max(0, y - .015), .06), 34 * ease(y / .05), 5, toe=24 * ease(y / .05) * (1 - ease(y / .1))); b.arm(s, U + V(k1[s] * (.12 + .14 * up), -.50 + .30 * up, .06 + .22 * up - .16 * dip / .13), V(k1[s] * .1 * up, -1 + .8 * up, .5), V(-k1[s], -.3, 0), V(k1[s] * .4, -.3, -1), hold=(.07, 0)).fingers(s, 22, 26)
        return b
    n = 26; out['hop'] = full(strip([hop(f / n) for f in range(n + 1)]), 0, .86)
    for i, s0 in enumerate(CHILD[g]):       # a small hand held up in a big one: it holds two fingers
        B = []
        for f in range(nw + 1): b = Body(g, wk[0][f], wk[1][f]); b.turn('L Clavicle', rot(Z, 9 if i < 2 else 4)); b.arm('L', V(.24, .95, .02) / s0, V(-.05, 1, .16), V(-1, -.1, -.1), V(.5, -.7, -.35), hold=(.07, .02)).fingers('L', 40, 45); B.append(b)
        out[f'holdhand {i}'] = full(strip(B), tw, dw); B = []
        for f in range(0, n0 + 1, 3): b = stand(f); b.turn('L Clavicle', rot(Z, 9 if i < 2 else 4)); b.head(-6); b.arm('L', V(.24, .95, .02) / s0, V(-.05, 1, .16), V(-1, -.1, -.1), V(.5, -.7, -.35), hold=(.07, .02)).fingers('L', 40, 45); B.append(b)
        out[f'holdwait {i}'] = full(strip(B), 0, 8)
    for i, s0 in enumerate(SIZES[g]):
        B = []
        for f in range(nw + 1): b = Body(g, wk[0][f], wk[1][f]); b.bend(-2, Z); b.arm('R', V(-.24, .95, .02) / s0, V(.12, -1, .25), V(-.75, -.1, .6), V(-.7, -.2, -1), hold=(.07, .02)).fingers('R', 34, 40); B.append(b)
        out[f'leadchild {i}'] = full(strip(B), tw, dw); B = []
        for f in range(0, n0 + 1, 3): b = stand(f); b.bend(-2, Z); b.arm('R', V(-.24, .95, .02) / s0, V(.12, -1, .25), V(-.75, -.1, .6), V(-.7, -.2, -1), hold=(.07, .02)).fingers('R', 34, 40); B.append(b)
        out[f'leadwait {i}'] = full(strip(B), 0, 8)
    # ---- work
    for i, s0 in enumerate(SIZES[g]):
        def push(f, walks):
            b = Body(g, wk[0][f], wk[1][f]) if walks else stand(f); b.turn('Spine', rot(X, 5)).turn('Spine1', rot(X, 4)).head(-5); bar = [(s, V(k1[s] * .21, .98, .46) / s0, V(-k1[s] * .10, -.12, 1), V(0, -1, -.25)) for s in 'LR']; b.reach(bar)
            for a in bar: b.arm(*a, V(k1[a[0]] * .75, -1, -.5)).fist(a[0], .95)
            return b
        out[f'push {i}'] = full(strip([push(f, True) for f in range(nw + 1)]), tw, dw); out[f'pushstand {i}'] = full(strip([push(f, False) for f in range(0, n0 + 1, 3)]), 0, 8)
        S0, S1 = V(.18, 1.28, .30) / s0, V(0, .03, .95) / s0
        def sweep(t):       # the whole stick swings about the body: by .24 sin(2 pi ph)
            a = .24 * sin(2 * pi * t); M = rot(Y, np.degrees(a)); b = stand(calm(t, 1)); b.move(V(-.018 * sin(2 * pi * t - .3), -.035 - .008 * cos(4 * pi * t), -.045)); b.turn('Pelvis', rot(X, 9)); b.turn('Pelvis', rot(Y, 5 * sin(2 * pi * t - .25))); b.bend(17).bend(8 * sin(2 * pi * t - .1), Y).head(-2)
            b.leg('L', V(.15, 0, .15), 0, 14); b.leg('R', V(-.14, 0, -.07), 0, 22); u = M @ unit(S0 - S1); hi, lo = M @ (S0 + (S1 - S0) * .045), M @ (S0 + (S1 - S0) * .30)
            f, q = M @ V(-.75, .15, .75), M @ V(.55, .1, .8); both = [('L', hi, f, np.cross(f, u)), ('R', lo, q, np.cross(u, q))]; b.reach(both); b.arm(*both[0], V(1, -.3, -.5)).fist('L', 1); b.arm(*both[1], V(-1, -.7, -.3)).fist('R', 1); c = np.cross(M @ X, u); b.R[IX['Grip']] = np.stack([M @ X - u * (u @ (M @ X)), u, c], 1); b.R[IX['Grip']][:, 0] = unit(b.R[IX['Grip']][:, 0]); b.R[IX['Grip']][:, 2] = np.cross(b.R[IX['Grip']][:, 0], u); b.p[IX['Grip']] = M @ S1; return b
        n = 28; out[f'sweep {i}'] = full(strip([sweep(f / n) for f in range(n + 1)]), 0, 1.75)
        def ladle(t):       # from the pot on the right to a plate in the left hand, and back
            b = stand(calm(t, 1)); w = key(t, (0, 0.), (.16, 0.), (.42, 1.), (.58, 1.), (.86, 0.)); b.turn('Pelvis', rot(X, 4)).bend(9).bend(10 * (w - .5), Y).head(9); b.bend(10 * (w - .5), Y, (('Neck', 1),)); dip = key(t, (0, -.055), (.08, -.06), (.2, .05), (.40, .06), (.5, .035), (.62, .06), (.85, .03))
            c = V(-.17 + .20 * w, 1.10 + dip, .41 + .02 * w) / s0; b.arm('R', c, V(.35, -.30, .9), V(.55, -.75, -.3), V(-1, -.6, -.4), hold=(.08, .022)).fist('R', .95); q = V(.19 - .02 * w, 1.03 + .02 * w, .37) / s0; b.arm('L', q, V(-.62, .0, .8), V(0, 1, .05), V(1, -.8, -.4), hold=(.09, .01)).fingers('L', 10, 10); return b
        n = 40; out[f'ladle {i}'] = full(strip([ladle(f / n) for f in range(n + 1)]), 0, 4.2)
        def take(t):       # out, hold, back to the chest, down again
            b = stand(0); w = key(t, (0, 0.), (.06, 0.), (.32, 1.), (.46, 1.), (.68, 0.), (.96, 0.)); h = key(t, (0, 0.), (.40, 0.), (.66, 1.), (.76, 1.), (.97, 0.)); b.bend(9 * w).bend(10 * w, Y); b.head(8 * w + 12 * h); r0 = b.held('R'); f0 = b.R[IX['R Hand']] @ HAND[g, 'R'][0]; p0 = b.R[IX['R Hand']] @ HAND[g, 'R'][2]; near = V(-.07, 1.10, .24) / s0; k = max(w, h); goal = V(0, 1.05, .45) / s0
            way = r0 * (1 - k) + (goal * w + near * h) / max(w + h, 1e-6) * k; way = way + V(0, .06 * sin(pi * k) * (1 - w), 0); f = unit(f0 * (1 - k) + V(.25, .05, 1) * k); p = p0 * (1 - k) + V(.75, .45, 0) * k; b.arm('R', way, f, p, V(-.6, -1, -.5), hold=(.085, .02)).fingers('R', 12 + 30 * ease((t - .3) / .08) * (1 - ease((t - .86) / .1)), 16 + 34 * ease((t - .3) / .08) * (1 - ease((t - .86) / .1))); return b
        n = 40; out[f'take {i}'] = full(strip([take(f / n) for f in range(n + 1)]), 0, 3.4)
        # ---- on wheels
        def ride(t, waits, up_=False):
            a = 2 * pi * t; b = Body(g); up = .97 / s0 + (.092 if g == 'm' else .098); bar = [(s, V(k1[s] * .24, 1.06, .56) / s0, V(-k1[s] * .12, -.32, 1), V(0, -1, -.36)) for s in 'LR']
            up -= (.028, .012, 0.)[i]
            if up_: d = .034 * sin(a); b.move(V(-d, (.29 - .17 + .012) / s0 + j[0][1] * .985 - .012 - .018 * cos(2 * a), .155) - b.p[0]).turn('Pelvis', rot(X, 27)).turn('Pelvis', rot(Z, 4.5 * cos(a))); b.bend(16).bend(-2.4 * cos(a), Z).head(-31)      # out of the saddle, over the pedals, from one leg to the other
            elif waits: b.move(V(.075, min(up - .03, .865 * (1. if g == 'm' else 1.03)), .165) - b.p[0]).turn('Pelvis', rot(X, 9)); b.bend(14).bend(-3, Z).head(-16)
            else: b.move(V(-.006 * cos(a), up, (.022, .008, -.012)[i]) - b.p[0]).turn('Pelvis', rot(Z, (5, 4, 2.4)[i] * cos(a))).turn('Pelvis', rot(X, 14)); b.bend(23).bend(-1.6 * cos(a), Z).head(-27)
            b.reach(bar)
            for q in bar: b.arm(*q, V(k1[q[0]] * (.9 if up_ else .55), -1, -.35)).fist(q[0], .95)
            for s in 'LR':
                c = a + (0 if s == 'R' else pi); P = V(k1[s] * .125, .29 + .17 * cos(c), .17 + .17 * sin(c)) / s0 + V(0, .012, 0); pitch = (30, 24, 17)[i] - (29, 21, 13)[i] * cos(c - .35)
                if waits and s == 'L': b.leg('L', V(.235, 0, .115) / s0, 0, 12); continue
                lo, hi = pitch, 66.
                if np.linalg.norm(b.leg(s, P, lo, 1, pole=V(k1[s] * .10, .25, 1)).foot(s) - P) > .004:       # short legs point their toes
                    for _ in range(14): m = (lo + hi) / 2; ok = np.linalg.norm(b.leg(s, P, m, 1, pole=V(k1[s] * .10, .25, 1)).foot(s) - P) < .004; lo, hi = (lo, m) if ok else (m, hi)
                    b.leg(s, P, hi, 1, pole=V(k1[s] * .10, .25, 1))
            return b
        n = 32; out[f'cycle {i}'] = full(strip([ride(f / n, False) for f in range(n + 1)]), 0, .85); out[f'cyclewait {i}'] = full(strip([ride(f / n, True) for f in range(n + 1)]), 0, 6); out[f'cyclestand {i}'] = full(strip([ride(f / n, False, True) for f in range(n + 1)]), 0, 1.1)
        def scoot(t, waits):
            b = stand(calm(t, 1)); a = 2 * pi * t; hip = b.at('Pelvis')[1]; b.move(V(.0 if not waits else .07, (.17 / s0 - .045 + .006 * sin(a)) if not waits else -.02, -.035 if not waits else .0) - V(b.p[0][0], 0, b.p[0][2])); b.turn('Pelvis', rot(Y, -9 if not waits else 0)); b.turn('Pelvis', rot(X, 4)).bend(6).bend(9 if not waits else 0, Y); b.head(-6)
            b.leg('R', V(-.02, .17, -.12) / s0, 0, 15, point=.5, pole=V(-.25, 0, 1)); b.leg('L', V(.03, .17, .14) / s0, 0, 2, point=.5) if not waits else b.leg('L', V(.24, 0, .07) / s0, 0, 12, point=.5)
            bar = [(s, V(k1[s] * .24, 1.11, .40) / s0, V(-k1[s] * .10, -.25, 1), V(0, -1, -.28)) for s in 'LR']; b.reach(bar)
            for q in bar: b.arm(*q, V(k1[q[0]] * .7, -1, -.6)).fist(q[0], .95)
            return b
        n = 16; out[f'scoot {i}'] = full(strip([scoot(f / n, False) for f in range(n + 1)]), 0, 3.6); out[f'scootwait {i}'] = full(strip([scoot(f / n, True) for f in range(n + 1)]), 0, 6)
    st, ts, ds = O['stroll']; slow, tl = lib('walk_slow_01'); dl = (len(slow[0]) - 1) / 30; slow = CL.cols(slow, 32)
    def picker(f):       # slowly along, eyes on the ground, the tool in the right hand, a bag in the left
        b = Body(g, slow[0][f], slow[1][f]); a = 2 * pi * f / 32; b.bend(7).bend(3 * sin(a), Y).head(20); u = unit(V(-.10, .80, -.42)); f1 = V(.12, -.25, 1); b.arm('R', V(-.27 + .01 * sin(a), .86, .23 + .015 * cos(a)), f1, np.cross(u, f1), V(-.8, -.3, -1)).fist('R', 1); hang(b, 'L', .03 + .02 * cos(a), .11, .01).fist('L', .9); return b
    out['picker'] = full(strip([picker(f) for f in range(33)]), tl, dl * 1.08)
    # ---- old age: a round back, the head held up against it, soft knees, short steps
    def aged(A, back=16, dip=.026, step=1., arms=.0):
        B = []; F = len(A[0]); mean = {s: A[1][:-1, IX[s + ' Foot']].mean(0) for s in 'LR'}
        for f in range(F):
            b = Body(g, A[0][f], A[1][f]); foot = {s: (b.at(s + ' Foot').copy(), b.R[IX[s + ' Foot']].copy(), b.R[IX[s + ' Toe0']].copy()) for s in 'LR'}; b.move(V(0, -dip, -.02)); own = {s: (b.R[IX[s + ' UpperArm']].copy()) for s in 'LR'}; b.turn('Pelvis', rot(X, 4)); b.bend(back, X, (('Spine', .15), ('Spine1', .4), ('Spine2', .45))); b.head(-back * .78)
            for s in 'LR':
                b.turn(s + ' UpperArm', rot(X, -back * .8)); w, Rf, Rt = foot[s]; g0 = w.copy(); g0[2] = mean[s][2] + (w[2] - mean[s][2]) * step; g0[1] = j[IX['L Foot']][1] + (w[1] - j[IX['L Foot']][1]) * (1 if step == 1 else .75); g0[0] *= 1.12; b.p[IX[s + ' Thigh']] = b.p[0] + b.R[0] @ (j[IX[s + ' Thigh']] - j[0]); b.two([f'{s} {q}' for q in ('Thigh', 'Calf', 'Foot')], g0, V(k1[s] * .14, 0, 1), X); i, o = IX[s + ' Foot'], IX[s + ' Toe0']; b.R[i] = Rf; b.R[o] = Rt; b.p[o] = b.p[i] + Rf @ (j[o] - j[i])
            B.append(b)
        return strip(B)
    out['old walk'] = full(aged(slow, 15, .022, .86), tl * .86, dl * 1.0); bag = O['wbag']; out['old idle'] = full(aged(O['idle'][0]), 0, 8); out['old idle2'] = full(aged(O['idle2'][0]), 0, 8.5); out['old look'] = full(aged(look), 0, 4.4); out['old listen'] = full(aged(O['listen'][0], 14), 0, O['listen'][2]); out['old talk'] = full(aged(O['talk'][0], 14), 0, 11.6); A = aged(slow, 15, .022, .86); d = aged(CL.cols(bag[0], 32), 15, .022, .86); out['old wbag'] = full(CL.wear(A, d, CL.ARM['L']), tl * .86, dl * 1.0)
    return out
UPB = {'Spine': 'Pelvis', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Spine2', 'Head': 'Neck'}
for _s in 'LR': UPB.update({f'{_s} UpperArm': f'{_s} Clavicle', f'{_s} Forearm': f'{_s} UpperArm', f'{_s} Hand': f'{_s} Forearm', f'{_s} Finger2': f'{_s} Hand', f'{_s} Finger21': f'{_s} Finger2'})
def closed(A, over=10):       # a clip that begins and ends standing: made to end exactly as it began
    F = len(A[0]); k = np.clip((np.arange(F) - (F - 1 - over)) / over, 0, 1); k = k * k * (3 - 2 * k); return CL.mix(A, (np.repeat(A[0][:1], F, 0), np.repeat(A[1][:1], F, 0)), k)
def check():
    for g in 'mf':
        O = CL.make(g); P = make(g, O); S = {n: Skin(n, 0) for n in (('Male_Adult_20', 'Male_Adult_04') if g == 'm' else ('Female_Adult_05', 'Female_Adult_09'))}; print('=====', g, 'columns', sum(len(v[0][0]) for v in P.values()))
        for i, s0 in enumerate(SIZES[g]):
            for clip, hand in (('cycle', (.24, 1.06, .56)), ('cyclewait', (.24, 1.06, .56)), ('cyclestand', (.24, 1.06, .56)), ('scoot', (.24, 1.11, .40)), ('scootwait', (.24, 1.11, .40)), ('push', (.21, .98, .46)), ('pushstand', (.21, .98, .46)), ('sweep', 0), ('ladle', 0), ('take', 0), ('leadchild', 0), ('holdhand', 0), ('leadwait', 0), ('holdwait', 0)):
                R, p = P[f'{clip} {i}'][0]; n = len(R) - 1; e = {'hand': 0, 'foot': 0, 'seat': []}
                for f in range(n + 1):
                    b = Body(g, R[f], p[f])
                    if clip == 'sweep': a = .24 * sin(2 * pi * f / n); M = rot(Y, np.degrees(a)); S0, S1 = M @ V(.18, 1.28, .30), M @ V(0, .03, .95); d = unit(S1 - S0); e['hand'] = max([e['hand']] + [np.linalg.norm(np.cross(b.held(s) * s0 - S0, d)) for s in 'LR']); continue
                    if clip == 'ladle': e['hand'] = 0; continue
                    if clip == 'take': e['hand'] = min(e['hand'] or 9, np.linalg.norm(b.held('R', (.085, .02)) * s0 - V(0, 1.05, .45))); continue
                    if clip[:4] in ('lead', 'hold'): small_ = clip[0] == 'h'; e['hand'] = max(e['hand'], np.linalg.norm(b.held('L' if small_ else 'R', (.07, .02)) * (CHILD[g][i] if small_ else s0) - V(.24 if small_ else -.24, .95, .02))); continue
                    for s, k in (('L', 1), ('R', -1)):
                        e['hand'] = max(e['hand'], np.linalg.norm(b.held(s) * s0 - V(k * hand[0], *hand[1:])))
                        if clip.startswith('cycle'): c = 2 * pi * f / n + (0 if k < 0 else pi); T = V(k * .125, .29 + .17 * cos(c) + .012 * s0, .17 + .17 * sin(c)) if clip != 'cyclewait' or s == 'R' else V(.235, 0, .115); e['foot'] = max(e['foot'], np.linalg.norm(b.foot(s) * s0 - T))
                        if clip in ('scoot', 'scootwait'): T = V(-.02, .17, -.12) if s == 'R' else V(.03, .17, .14) if clip == 'scoot' else V(.24, 0, .07); e['foot'] = max(e['foot'], np.linalg.norm(b.foot(s, .5) * s0 - T))
                    if clip in ('cycle', 'cyclestand') and f % 8 == 0:
                        for q in S.values(): v = q.pose(R[f], p[f]) * s0; m = q.part('Pelvis') & (np.abs(v[:, 0]) < .05) & (np.abs(v[:, 2] + .03) < .07); e['seat'] += [v[m, 1].min() - .97] if m.any() else []
                print(g, s0, clip.ljust(10), 'hand off by', round(e['hand'] * 100, 1), 'cm, foot', round(e['foot'] * 100, 1), 'cm, seat', [round(float(q) * 100, 1) for q in (min(e['seat']), max(e['seat']))] if e['seat'] else '')
        for k, (A, t, d) in P.items():       # lowest point of everybody, back, depth
            if k[-1] in '02' and k[-2] == ' ': continue
            q = list(S.values())[0]; v = np.array([q.pose(A[0][f], A[1][f]) for f in range(0, len(A[0]), 4)]); print(g, k.ljust(12), 'low', v[..., 1].min((1)).min().round(3), v[..., 1].min(1).max().round(3), 'z', v[..., 2].min().round(2), v[..., 2].max().round(2), 'x', v[..., 0].min().round(2), v[..., 0].max().round(2), 'top', v[..., 1].max().round(2), 'dist', round(t, 2), 'time', round(d, 2), 'loop', np.abs(A[1][0] - A[1][-1])[:26].max().round(4), 'jump', np.abs(np.diff(A[1][:, :26], axis=0)).max().round(3))
if __name__ == '__main__': check()
