"""The player's own figure, step 1: the rider's clothes, head and backpack (tools/rider/rider.py does the tailoring) fitted to somebody who stands upright with loose arms.
Blender -b --factory-startup --python tools/people/player_fit.py -- <work folder>      writes <work>/player/fit.npz and fit.json; nothing in public/rider is touched.
Space as in rider.py: x right, y forward, z up, metres; the hips are where they are on the scooter, so the coat hangs the same."""
import sys, os, json; W = sys.argv[-1]; T = os.path.join(W, 'player'); os.makedirs(T, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rider'))); import rider as R; from kit import *
v, unit, about, axis_rot, mat4, app = R.v, R.unit, R.about, R.axis_rot, R.mat4, R.app; rad = math.radians
# two more fingers, so that the whole hand can close; and a bone for the backpack
src = open(R.__file__).read(); old = "(k if k[:4] not in ('ring', 'pink') else 'hand')"; assert old in src and '__main__' in src
more = [f'{f}{k}{s}' for s in 'LR' for f in ('ring', 'pink') for k in (1, 2, 3)] + ['bag']; seam = 'u0 = u0[len(u0) // 2]'; assert seam in src; exec(compile(src.replace(old, 'k').replace(seam, 'u0 = cloth(u0)').split("if __name__ == '__main__'")[0], R.__file__, 'exec'), R.__dict__); R.BONES += more; R.ID.update({b: i for i, b in enumerate(R.BONES)}); R.TMP = T
def cloth(us):      # the sewn edge above the elbow takes its picture from the sleeve, never from the glove
    if 'px' not in R.__dict__: im = bpy.data.images.load(os.path.join(ROOT, 'public', 'rider', 'arms_col.webp')); a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32); im.pixels.foreach_get(a); R.px = a.reshape(im.size[1], im.size[0], -1)
    h, w = R.px.shape[:2]; bad = lambda u: sum(abs(c[0] - .40) + abs(c[1] - .41) + abs(c[2] - .34) for c in (R.px[int(np.clip(u[1] + b, 0, .999) * h), int(np.clip(u[0] + a, 0, .999) * w)] for a in (0, .005, .01, .015, .02) for b in (0, .004, .008, .012))); return min(us, key=bad)
R.cloth = cloth
# joints: hips, neck and shoulders of the rider, legs of the walkers' skeleton (straight), arms hanging out by 17 degrees with a soft elbow
J = R.J; hipz = J['pelvis'][2]
for s, n in ((-1, 'L'), (1, 'R')):
    J['hip' + n] = v(.088 * s, -.075, hipz); J['kn' + n] = J['hip' + n] + v(.021 * s, .016, -.398); J['an' + n] = J['kn' + n] + v(.008 * s, -.031, -.395); yaw = -rad(13) * s; d = v(-math.sin(yaw), math.cos(yaw), 0); R.FEET[n].update(yaw=yaw, dir=d, at=J['an' + n] + d * .062 - v(0, 0, .098))
SH = v(-.170, -.050, 1.440); EL = SH + .292 * unit(v(-math.sin(rad(17)), -.05, -math.cos(rad(17)))); WR = EL + .262 * unit(v(-.06, .40, -.91)); R.two_bone = lambda *a: EL.copy()
for s, n in ((-1, 'L'), (1, 'R')): J['el' + n] = EL * v(-s, 1, 1); J['wr' + n] = WR * v(-s, 1, 1)
LOOSE = dict(thumb=(6, 8, 10), point=(14, 22, 14), middle=(20, 28, 16), ring=(24, 32, 18), pink=(26, 34, 20)); FIST = dict(thumb=(10, 22, 26), point=(58, 88, 52), middle=(66, 92, 54), ring=(70, 94, 54), pink=(74, 92, 54))
def pose_hand(p, Jp, own, right, log):
    """A left hand (right ones come mirrored) that hangs from the wrist, palm to the thigh, fingers a little bent; and the same hand as a fist."""
    fing = ['point', 'middle', 'ring', 'pink']; mcp = np.array([Jp[f + '1'] for f in fing]); m = mcp.mean(0); wr = Jp['wrist']; a = unit(mcp[3] - mcp[0]); f = m - wr; f = unit(f - a * (f @ a)); n = np.cross(a, f)
    if n[0] < 0: raise SystemExit('the hand is the wrong way round')
    F = unit(unit(WR - EL) + v(.10, -.06, 0)); N = v(.95, -.30, 0); N = unit(N - F * (N @ F)); D = np.cross(F, N); Q0 = np.stack([D, F, N], 1) @ np.stack([a, f, n], 1).T; H = mat4(Q0, WR - Q0 @ wr); Q = {k: app(H, x[None])[0] for k, x in Jp.items()}; log.append(f'{len(p)} points, palm {np.linalg.norm(m - wr):.3f}')
    def hand(A):
        M = {}
        for g, ang in A.items():
            B = np.eye(4); ax = D if g != 'thumb' else unit(np.cross(Q['thumb4'] - Q['thumb1'], N * .8 + D * .6))
            for k in (1, 2, 3): B = B @ about(axis_rot(ax, rad(ang[k - 1])), Q[f'{g}{k}']); M[f'{g}{k}'] = B
        return M
    for g in fing: log.append(g + ' ' + ' '.join(str((Q[f'{g}{k}'] - Q['wrist']).round(3)) for k in (1, 2, 3, 4)))
    log.append('thumb ' + ' '.join(str((Q[f'thumb{k}'] - Q['wrist']).round(3)) for k in (1, 2, 3, 4))); fist = hand(FIST); R.HANDS = getattr(R, 'HANDS', []) + [np.stack([D, F, N], 1)]; loose = hand(LOOSE); R.KNOTS = {k: (app(loose[k], q[None])[0] if k in loose else q).round(5).tolist() for k, q in Q.items()}; return H, Q, loose, {'fist': fist}
R.pose_hand = pose_hand
bag0 = R.do_bag
def do_bag(jacket, Wj, head):
    all_ = R.tris; arm = Wj[:, [R.ID[b + s] for s in 'LR' for b in ('uarm', 'farmA', 'farmB', 'farmC')]].sum(1); R.NEAR.clear(); R.tris = lambda o: (lambda t: t[arm[t].max(1) < .12])(all_(o)) if o is jacket else all_(o); out = bag0(jacket, Wj, head); R.tris = all_; I = np.eye(len(R.BONES))[R.ID['bag']]; return [(o, c, r, np.tile(I, (len(o.data.vertices), 1)) if w is None else w) for o, c, r, w in out]
R.do_bag = do_bag; got = {}
def collar(jacket, body):
    """The neck stays inside the collar: a little slimmer behind, and the collar as wide as it must be."""
    from mathutils.bvhtree import BVHTree; e0 = R.EYE; p = R.get(body); d = e0[2] - p[:, 2]; w = R.step(.095, .150, d); back = np.clip(-.050 - p[:, 1], 0, None); p[:, 1] += back * .30 * w; p[:, 0] *= 1 - .08 * w; R.put(body, p); B = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(int(k) for k in t) for t in R.tris(body)])
    q = R.get(jacket); yc = -.045; o = np.stack([q[:, 0] * 0, q[:, 1] * 0 + yc, q[:, 2]], 1); u = q - o; r = np.linalg.norm(u, axis=1); near = (q[:, 2] > 1.455) & (r < .10); push = np.zeros(len(q)); nn = R.vnormals(q, R.tris(jacket)); wall = np.where((nn * u).sum(1) < 0, .0030, .0085)      # the lining lies inside the outer cloth
    for i in np.where(near)[0]:
        h = B.ray_cast(Vector(o[i]), Vector(u[i] / r[i]), .2)
        if h[0] is not None: push[i] = max(0, h[3] + wall[i] - r[i])
    e = R.edges(jacket); k = np.bincount(e.ravel(), minlength=len(q)).astype(float); s = push.copy()
    for _ in range(14): s = np.maximum(R.lap(s[:, None], e, k, 1, .5)[:, 0], push * near)
    R.put(jacket, q + u / np.maximum(r, 1e-6)[:, None] * s[:, None]); print('collar', near.sum(), 'pushed by up to', push.max().round(4))
R.write = lambda path, meta, arrs: got.update(meta=meta, arrs=arrs)      # the rider's own file stays as it is
bpy.ops.wm.read_factory_settings(use_empty=True); arms, Wa, meta, glove, _ = R.do_arms(None); jacket, Wj, sleeve, _ = R.do_jacket(); jeans, Wt = R.do_jeans(); shoes, Ws = R.do_shoes(); head = R.do_head(None); collar(jacket, head[0]); R.export(arms, Wa, meta, glove, jacket, Wj, sleeve, jeans, Wt, shoes, Ws, head)
np.savez(os.path.join(T, 'fit.npz'), hand=R.HANDS[0], **got['arrs']); json.dump({'bones': R.BONES, 'knots': R.KNOTS, **got['meta']}, open(os.path.join(T, 'fit.json'), 'w')); print({k: x for k, x in got['meta'].items() if isinstance(x, dict) and 'tris' in x})
