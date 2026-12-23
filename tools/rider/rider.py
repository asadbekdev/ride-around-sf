"""Dresses and poses the rider on the scooter. Blender -b --python tools/rider/rider.py
Takes openly licensed clothes (see GLB), fits them to one small skeleton, bends them into the riding pose, closes the gloves round the grips,
and writes public/rider/rider.bin: meshes at rest = riding with the bar straight, weights, joints, finger poses for brake and throttle.
Space as in scooter.py: x right, y forward, z up, metres."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *; from mathutils import Quaternion; import scooter as SC; from scooter import S, on_bar, frame_on; from mathutils import Quaternion
GLB = dict(arms='8416c380544949bb9b224278819cbe6b', jacket='92fa765da6504d2e8ee2c0fe3f41f7df', jeans='42c9ae9b6b724735851cb72417c296c5', shoes='689c29ec3a8a4f44b32f616bcb97cfaa', helmet='660183838e9f4a16b53043e639ad8609', body='15a422001834483c9750ce6117d59cc1', glasses='deeb41e3f5f1480bb6f79f474c9f7ef5')
BONES = ['pelvis', 'chest', 'head'] + [f'{b}{s}' for s in 'LR' for b in ('clav', 'uarm', 'farmA', 'farmB', 'farmC', 'hand', 'thumb1', 'thumb2', 'thumb3', 'point1', 'point2', 'point3', 'middle1', 'middle2', 'middle3', 'thigh', 'shin', 'foot')]; ID = {b: i for i, b in enumerate(BONES)}
v = lambda *a: np.array(a, float); unit = lambda a: a / (np.linalg.norm(a) + 1e-12); nv = lambda a: np.array(a, float); HALFTURN = np.diag([-1., -1., 1.])
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def axis_rot(ax, t): x, y, z = unit(ax); c, s = math.cos(t), math.sin(t); C = 1 - c; return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])
def align(a, b):
    a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-9 else axis_rot(c, math.atan2(s, a @ b))
def mat4(R, t=(0, 0, 0)): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M
def about(R, p): return mat4(R, nv(p) - R @ nv(p))
def app(M, p): return p @ M[:3, :3].T + M[:3, 3]
def segment(a, b, A, B, up, UP, cross=1.):
    """Takes the bone a->b (with side direction up) onto A->B (UP), stretched along, scaled by cross across."""
    def fr(d, u): x = unit(d); z = unit(u - x * (u @ x)); return np.stack([x, np.cross(z, x), z], 1)
    F, G = fr(b - a, up), fr(B - A, UP); k = np.linalg.norm(B - A) / np.linalg.norm(b - a); R = G @ np.diag([k, cross, cross]) @ F.T; return mat4(R, A - R @ a)
# ---------------------------------------------------------------- the rider's joints on the scooter
EYE = v(0, .035, 1.665); J = dict(pelvis=v(0, -.075, .985), chest=v(0, -.075, 1.16), neck=v(0, -.045, 1.500), head=v(0, -.030, 1.565))
for s, n in ((-1, 'L'), (1, 'R')): J['sh' + n] = v(.170 * s, -.050, 1.440); J['hip' + n] = v(.088 * s, -.075, .985)
FEET = {'L': dict(at=v(-.022, .118, .1636), yaw=math.radians(9)), 'R': dict(at=v(.020, -.186, .1636), yaw=math.radians(-24))}      # middle of the sole; yaw to the left positive
for n, f in FEET.items(): f['dir'] = v(-math.sin(f['yaw']), math.cos(f['yaw']), 0); J['an' + n] = f['at'] - f['dir'] * .062 + v(0, 0, .098)
THIGH = SHIN = .392; UARM, FARM = .292, .262
def two_bone(a, b, l1, l2, pole):
    d = b - a; L = np.linalg.norm(d); k = 1.; m = l1 + l2 - .002
    if L > m: k = L / m
    l1, l2 = l1 * k, l2 * k; x = unit(d); q = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(l1 * l1 - q * q, 0)); p = pole - x * (pole @ x); return a + x * q + unit(p) * h
for s, n in ((-1, 'L'), (1, 'R')): J['kn' + n] = two_bone(J['hip' + n], J['an' + n], THIGH, SHIN, v(.10 * s, 1, 0) + FEET[n]['dir'] * .5)
# ---------------------------------------------------------------- reading
def load(key, keep=lambda o: True, posed=False):
    """All meshes of a model as one object at world scale; returns it with its images saved."""
    before = set(bpy.data.objects); bi = set(bpy.data.images); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'raw', 'models', GLB[key] + '.glb')); new = [o for o in bpy.data.objects if o not in before]; obs = []; dg = bpy.context.evaluated_depsgraph_get()
    joints = {}
    for o in new:
        if o.type == 'ARMATURE':
            for b in o.pose.bones: joints[b.name] = nv(o.matrix_world @ b.head)
    for o in new:
        if o.type != 'MESH' or o.name.startswith('Icosphere') or not keep(o): continue
        ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); q = bpy.data.objects.new(key, me); me.transform(o.matrix_world)
        if not len(q.vertex_groups): [q.vertex_groups.new(name=g.name) for g in o.vertex_groups]
        bpy.context.scene.collection.objects.link(q); obs.append(q)
    ims = [i for i in bpy.data.images if i not in bi and i.size[0]]
    for i in ims: i.filepath_raw = os.path.join(TMP, f'{key}_{i.name.split(".")[0]}.png'); i.file_format = 'PNG'; i.save()
    for o in new: bpy.data.objects.remove(o)
    o = join(obs, key) if len(obs) > 1 else obs[0]; [me_uv(o)]; return o, joints
def me_uv(o):
    u = o.data.uv_layers
    while len(u) > 1: u.remove(u[-1])
    u[0].name = 'UVMap'
def get(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def put(o, p): o.data.vertices.foreach_set('co', p.astype(np.float32).ravel()); o.data.update()
def weld(o, d=1e-5): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bm.to_mesh(o.data); bm.free()
def thin(o, tris):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n <= tris: return o
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tris / n; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = me; return o
def smooth_all(o, ang=60):
    for q in bpy.context.selected_objects: q.select_set(False)
    if o.data.has_custom_normals: bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bm = bmesh.new(); bm.from_mesh(o.data)
    for f in bm.faces: f.smooth = True
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang))
    bm.to_mesh(o.data); bm.free()
def edges(o): e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get('vertices', e); return e.reshape(-1, 2)
def lap(p, e, k, n, w=.5):
    for _ in range(n): s = np.zeros_like(p); np.add.at(s, e[:, 0], p[e[:, 1]]); np.add.at(s, e[:, 1], p[e[:, 0]]); p = p + (s / np.maximum(k, 1)[:, None] - p) * w
    return p
def mush(o, rest, posed, n=20):
    """Delta mush: keeps the wrinkles of the resting cloth but the smooth shape of the bent one."""
    e = edges(o); k = np.bincount(e.ravel(), minlength=len(rest)).astype(float); a, b = lap(rest, e, k, n), lap(posed, e, k, n); tri = tris(o)
    def frames(p): f = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]); nn = np.zeros_like(p); [np.add.at(nn, tri[:, i], f) for i in range(3)]; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-15; t = np.zeros_like(p); first = np.full(len(p), -1); first[e[::-1, 0]] = e[::-1, 1]; m = first < 0; first[e[::-1, 1][m[e[::-1, 1]]]] = e[::-1, 0][m[e[::-1, 1]]]; t = p[np.maximum(first, 0)] - p; t -= nn * (t * nn).sum(1, keepdims=True); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-15; return np.stack([t, np.cross(nn, t), nn], 2)
    A, B = frames(a), frames(b); d = np.einsum('nji,nj->ni', A, rest - a); return b + np.einsum('nij,nj->ni', B, d)
def tris(o): me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); return t.reshape(-1, 3)
def skin(p, W, M):
    """W: n x bones, M: list of 4x4."""
    out = np.zeros_like(p)
    for i, m in enumerate(M):
        w = W[:, i]; q = w > 1e-6
        if q.any(): out[q] += app(m, p[q]) * w[q, None]
    return out
def four(W): i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); q = np.round(w * 255).astype(int); q[:, 0] += 255 - q.sum(1); return i.astype(np.uint8), np.clip(q, 0, 255).astype(np.uint8)
# ---------------------------------------------------------------- gloves and forearms
def bar_dist(p, s, lever=None):
    """Distance from the middle line of the bar (worked out in the steering frame, mirrored to the left)."""
    X = np.linspace(.10, .302, 80); pts = np.array([S @ on_bar(x, -1)[0] for x in X]); d = np.linalg.norm(p[:, None] - pts[None], axis=2); return d.min(1)
def capsule(p, a, b): d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1)
def blade(pull=0.):
    """Points down the middle of the left lever, pulled by an angle."""
    F = S @ frame_on(.137, -1, math.radians(28)); pts = np.array([F @ Vector((-x, y, 0)) for x, y in ((.030, .031), (.052, .0395), (.078, .0435), (.106, .0445), (.128, .0425), (.146, .037))]); at = nv(F @ Vector((-.0265, .0297, 0))); ax = nv(F.to_3x3() @ Vector((0, 0, 1))); return app(about(axis_rot(ax, pull), at), pts)
def pose_hand(p, Jp, own, right, log):
    """p, Jp: glove points and joints of a LEFT hand (right ones come mirrored) in metres, fingers forward, thumb to +x. Returns the matrices for bar grip, and the finger poses."""
    fing = ['point', 'middle', 'ring', 'pink']; mcp = np.array([Jp[f + '1'] for f in fing]); m = mcp.mean(0); wr = Jp['wrist']; a = unit(mcp[3] - mcp[0]); f = m - wr; f = unit(f - a * (f @ a)); n = np.cross(a, f); n = n if n[0] > 0 else -n
    c, d = on_bar(.2385, -1); C = nv(S @ c); D = unit(nv(S.to_3x3() @ d)); fy = v(0, 1, 0); fy = unit(fy - D * (fy @ D)); uz = np.cross(D, fy); uz = uz if uz[2] > 0 else -uz; phi = math.radians(-10); F = fy * math.cos(phi) - uz * math.sin(phi); N = -uz * math.cos(phi) - fy * math.sin(phi)
    R = np.stack([D, F, N], 1) @ np.stack([a, f, n], 1).T; rad = .0166; palm = np.concatenate([own['palm']] + [own[g + '1'] for g in fing]); q = p[palm] - m; palm = palm[(np.abs(q @ f - .020) < .016) & (np.abs(q @ a) < .036) & (q @ n > 0)]
    for dn in np.arange(.0390, .0395, .0005):      # the hand comes down on the grip until the palm lies on it
        t = C - R @ (m + n * dn + f * .018); q = np.sort(bar_dist(p[palm] @ R.T + t, -1))
        if q[len(q) // 12] > rad - .0010: break
    log.append(f'palm {dn * 1e3:.1f} mm'); H = mat4(R, t); Q = {k: app(H, x[None])[0] for k, x in Jp.items()}; P = app(H, p); M = {}
    log.append('mcp ' + ' '.join(f'{(Q[g + "1"] - C) @ N * 1e3:.0f},{(Q[g + "1"] - C) @ F * 1e3:.0f},{np.sort(bar_dist(P[own[g + "1"]], -1))[3] * 1e3:.0f},{len(own[g + "1"])}' for g in fing))
    # fingers: each closes round the grip as a whole: all three bones touch, none goes in, the last joint follows the middle one
    ax = np.cross(F, N); ax = unit(ax)
    lead = None; BENT = {}
    for i in (1, 2, 0, 3):
        g = fing[i]; j = [Q[f'{g}{k}'] for k in (1, 2, 3, 4)]; want = unit(F + D * (-.05, -.01, .02, .06)[i]); vs = [P[own[f'{g}{k}']] for k in (1, 2, 3)]; q = unit(j[1] - j[0]); vs[0] = vs[0][(vs[0] - j[0]) @ q > .5 * np.linalg.norm(j[1] - j[0])]; vs = [x[::max(1, len(x) // 60)] for x in vs]; A1 = about(align(j[1] - j[0], want), j[0]); d1 = app(A1, j[1][None])[0] - j[0]; A2 = about(align(A1[:3, :3] @ (j[2] - j[1]), d1), app(A1, j[1][None])[0]) @ A1; A3 = about(align(A2[:3, :3] @ (j[3] - j[2]), d1), app(A2, j[2][None])[0]) @ A2
        def bent(u):
            B1 = about(axis_rot(ax, u[0]), j[0]); p1 = app(B1 @ A1, j[1][None])[0]; B2 = about(axis_rot(ax, u[1]), p1) @ B1; p2 = app(B2 @ A2, j[2][None])[0]; B3 = about(axis_rot(ax, u[2]), p2) @ B2; return [B1 @ A1, B2 @ A2, B3 @ A3]
        def cost(u):
            c = .010 * (u[2] - .62 * u[1]) ** 2 + (.004 * (u[0] - .9) ** 2 if lead is None else (.03, 0, .03, .5)[i] * (u[0] - lead[0]) ** 2 + (.02, 0, .02, .2)[i] * (u[1] - lead[1]) ** 2) + sum(max(0, lo - x) ** 2 + max(0, x - hi) ** 2 for x, lo, hi in zip(u, (.2, .5, .2), (1.6, 1.9, 1.25)))
            for k, T in enumerate(bent(u)): d = np.sort(bar_dist(app(T, vs[k]), -1)); c += (np.clip(rad - .0015 - d[2:], 0, .006) ** 2).sum() * (400, 500, 700)[k] + (d[4] - rad + .0008) ** 2 * (900, 1200, 900)[k]
            return c
        best = min((np.array([x, y, .62 * y]) for x in np.arange(.2, 1.6, .15) for y in np.arange(.6, 2., .2)), key=cost); c0, sp = cost(best), .14; rng = np.random.default_rng(i)
        for r in range(18):
            for _ in range(26):
                u = best + rng.normal(size=3) * sp; c = cost(u)
                if c < c0: best, c0 = u, c
            sp *= .8
        lead = best if lead is None else lead; BENT[g] = (bent, vs, best); T = bent(best); log.append(f'{g} ' + '/'.join(f'{math.degrees(x):.0f}' for x in best) + f' {c0:.4f}')
        for k in range(3): M[f'{g}{k + 1}'] = T[k]
    # thumb: a search over its three joints
    rng = np.random.default_rng(7); at = lambda x, y, z: C + D * x + fy * y + uz * z      # along the bar (outwards), forward, up
    def chain(names, base, ang):
        """ang: rotation vectors, one a joint, in the frame (D, F, N) -> matrices."""
        A = np.eye(4); out = []
        for q, nme in enumerate(names): w = ang[q]; l = np.linalg.norm(w); A = A @ about(axis_rot(np.stack([D, F, N], 1) @ w, l) if l > 1e-9 else np.eye(3), base[nme]); out.append(A)
        return out
    def search(names, start, cost, spread, rounds=26, tries=140):
        best = np.array(start, float); c0 = cost(best); sp = spread
        for r in range(rounds):
            for _ in range(tries):
                q = best + rng.normal(size=best.shape) * sp * mask[names[0][:5]]; c = cost(q)
                if c < c0: best, c0 = q, c
            sp *= .84
        return best, c0
    mask = {'thumb': np.array([[1, 1, 1], [1, .35, .5], [1, .1, .1]]), 'point': np.array([[1, .12, .25], [1, 0, 0], [1, 0, 0]]), 'middl': np.array([[1, .12, .25], [1, 0, 0], [1, 0, 0]])}
    tn = ['thumb1', 'thumb2', 'thumb3']; tv = [P[own[k]][::2] for k in tn]; tipd = unit(Q['thumb4'] - Q['thumb3']); fv = np.concatenate([app(M[k], P[own[k]][::3]) for k in ('point1', 'point2', 'point3')])
    def thumb_cost(target, below, extra):
        def f(ang):
            T = chain(tn, Q, ang); q = [app(T[k], tv[k]) for k in range(3)]; al = np.concatenate(q); d = bar_dist(al[::2], -1); pen = np.clip(rad - .0008 - d, 0, 1); tip = app(T[2], (Q['thumb3'] * .35 + Q['thumb4'] * .65)[None])[0]; c = (pen ** 2).sum() * 9e3 + ((tip - target) ** 2).sum() * 900 + (ang ** 2).sum() * .012 + extra(q, tip, T)
            e = np.linalg.norm(q[2][::3, None] - fv[None, ::3], axis=2).min(); return c + max(.0035 - e, 0) ** 2 * 4e3
        return f
    lo = lambda q, tip, T: 0.; tgt = at(-.040, .010, -.0300)
    if right:
        T3 = S @ frame_on(.164, 1, 0); mir = lambda q: nv(q) * v(-1, 1, 1); pad = [mir(T3 @ Vector(q)) for q in ((.004, -.030, -.0165), (.010, -.045, -.0125))]; top = mir(T3.to_3x3() @ Vector((0, -.15, 1))); tgt = pad[1] * .55 + pad[0] * .45 + unit(top) * .0125
        def lo(q, tip, T): d = capsule(q[2], pad[0], pad[1]); return (np.clip(.0085 - d, 0, 1) ** 2).sum() * 4e3
    th, c = search(tn, np.zeros((3, 3)), thumb_cost(tgt, 0, lo), .55, 34, 150); log.append(f'thumb {c:.4f}'); T = chain(tn, Q, th); [M.__setitem__(k, T[i]) for i, k in enumerate(tn)]; poses = {}
    if right:      # the same thumb with the paddle pushed down
        push = about(axis_rot(mir(T3.to_3x3() @ Vector((1, 0, 0))) * v(1, 1, 1), -.30), mir(T3.translation)); pad2 = [app(push, q[None])[0] for q in pad]
        def lo2(q, tip, T): d = capsule(q[2], pad2[0], pad2[1]); return (np.clip(.0085 - d, 0, 1) ** 2).sum() * 4e3 + ((np.array(T)[..., :3, :3] - np.array(chain(tn, Q, th))[..., :3, :3]) ** 2).sum() * .004
        t2 = app(push, tgt[None])[0]; g, c = search(tn, th, thumb_cost(t2, 0, lo2), .12); log.append(f'gas {c:.4f}'); G = chain(tn, Q, g); poses['gas'] = {k: G[i] for i, k in enumerate(tn)}
    # two fingers on the lever, pulled
    lv = blade(.21); seg = list(zip(lv[:-1], lv[1:])); poses['brake'] = {}
    for g in ('point', 'middle'):
        bent, vs, rest = BENT[g]; along = (app(M[f'{g}3'], Q[f'{g}3'][None])[0] - C) @ D; i = int(np.argmin(np.abs((lv - C) @ D - along))); x, y = lv[max(i - 1, 0)], lv[min(i + 1, len(lv) - 1)]; t = np.clip((along - (x - C) @ D) / ((y - x) @ D), 0, 1); on = x + (y - x) * t; goal = on + fy * .0115 - uz * .006
        def cost(u):
            T = bent(u); c = .006 * (u[2] - .55 * u[1]) ** 2 + .004 * ((u - rest) ** 2).sum() + sum(max(0, lo - q) ** 2 + max(0, q - hi) ** 2 for q, lo, hi in zip(u, (-.45, .1, .0), (1.6, 1.9, 1.25)))
            for k in range(3): q = app(T[k], vs[k]); d = bar_dist(q, -1); l = np.min([capsule(q, a, b) for a, b in seg], 0); c += (np.clip(rad - .001 - d, 0, .006) ** 2).sum() * 300 + (np.clip(.0058 - l, 0, 1) ** 2).sum() * 500; d3 = l
            pad = app(T[2], (Q[f'{g}3'] * .45 + Q[f'{g}4'] * .55)[None])[0]; return c + ((pad - goal) ** 2).sum() * 260 + max(0, np.sort(d3)[2] - .0065) ** 2 * 900
        best = min((np.array([x, y, .55 * y]) for x in np.arange(-.4, 1.3, .15) for y in np.arange(.1, 1.9, .2)), key=cost); c0, sp = cost(best), .14
        for r in range(16):
            for _ in range(26):
                u = best + rng.normal(size=3) * sp; c = cost(u)
                if c < c0: best, c0 = u, c
            sp *= .8
        T = bent(best); log.append(f'{g} brake ' + '/'.join(f'{math.degrees(x):.0f}' for x in best) + f' {c0:.4f}'); [poses['brake'].__setitem__(f'{g}{k + 1}', T[k]) for k in range(3)]
    return H, Q, M, poses
def islands(o, flag):
    """Glove or sleeve is decided for whole pieces of the picture, so that the hem of the glove stays glove."""
    me = o.data; n = len(me.loops); u = np.empty(n * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', u); lv = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', lv); _, key = np.unique(np.concatenate([lv[:, None], np.round(u.reshape(-1, 2) * 4096).astype(np.int32)], 1), axis=0, return_inverse=True); key = key.reshape(-1); up = np.arange(key.max() + 1)
    pairs = np.array([(key[p.loop_start], key[p.loop_start + k]) for p in me.polygons for k in range(1, p.loop_total)])
    while True:
        lo = np.minimum(up[pairs[:, 0]], up[pairs[:, 1]]); new = up.copy(); np.minimum.at(new, pairs[:, 0], lo); np.minimum.at(new, pairs[:, 1], lo); new = new[new]
        if (new == up).all(): break
        up = new
    g = up[key]; _, g = np.unique(g, return_inverse=True); share = np.bincount(g, flag[lv].astype(float)) / np.bincount(g); print('pieces', [(int(a), round(float(b), 2)) for a, b in zip(np.bincount(g), share)]); out = np.zeros(len(flag), bool); out[lv] = share[g] > .5; return out
def do_arms(out):
    o, jo = load('arms'); smooth_all(o, 80); p = get(o) @ HALFTURN.T * .92; jo = {k: x @ HALFTURN.T * .92 for k, x in jo.items()}; names = [g.name for g in o.vertex_groups]; n = len(p); W0 = np.zeros((n, len(names)))
    for i, vv in enumerate(o.data.vertices):
        for g in vv.groups: W0[i, g.group] = g.weight
    W0 /= np.maximum(W0.sum(1, keepdims=True), 1e-9); short = lambda q: q.split('_')[1]; W = np.zeros((n, len(BONES))); final = np.zeros_like(p); meta = {'fingers': {}, 'poses': {}}
    glove = np.zeros(n, bool)
    for s, L in ((-1, 'L'), (1, 'R')):
        col = {short(q): i for i, q in enumerate(names) if q.startswith(L + '_')}; mine = W0[:, list(col.values())].sum(1) > .5; ix = np.where(mine)[0]; mir = v(1, 1, 1) if s < 0 else v(-1, 1, 1); q = p[ix] * mir; Jp = {short(k): x * mir for k, x in jo.items() if k.startswith(L + '_')}; w = W0[ix]; own = {k: np.where(np.argmax(w, 1) == i)[0] for k, i in col.items()}; log = []; H, Q, M, poses = pose_hand(q, Jp, own, s > 0, log); print('HAND', L, log)
        # arm: shoulder, elbow, wrist
        sh, wr = J['sh' + L] * mir, Q['wrist']; el = two_bone(sh, wr, UARM, FARM, v(-1.0, -.35, -.8)); up0 = unit(np.cross(Jp['elbow'] - Jp['arm'], Jp['wrist'] - Jp['elbow'])); up1 = unit(np.cross(el - sh, wr - el)); up0 = up0 if up0[0] * up1[0] >= 0 or True else -up0
        Fa = segment(Jp['elbow'], Jp['wrist'], el, wr, up0, up1, .97); Ua = segment(Jp['arm'], Jp['elbow'], sh, el, up0, up1, .97); ax = unit(wr - el); hr = H[:3, :3] @ (Fa[:3, :3] @ np.diag([1, 1, 1])).T; hr = np.linalg.svd(hr); hr = hr[0] @ hr[2]; q4 = np.array([hr[2, 1] - hr[1, 2], hr[0, 2] - hr[2, 0], hr[1, 0] - hr[0, 1]]); tw = 2 * math.atan2(q4 @ ax / (2 * math.sqrt(max(1 + np.trace(hr), 1e-6))), math.sqrt(max(1 + np.trace(hr), 1e-6)) / 2); print('  twist of the forearm', round(math.degrees(tw)), 'elbow', el.round(3), 'wrist', wr.round(3), 'bend', round(math.degrees(math.acos(np.clip(unit(el - sh) @ ax, -1, 1)))))
        tb = lambda f: about(axis_rot(ax, tw * f), el) @ Fa; t = np.clip(((q - Jp['elbow']) @ (Jp['wrist'] - Jp['elbow'])) / ((Jp['wrist'] - Jp['elbow']) @ (Jp['wrist'] - Jp['elbow'])), 0, 1); fw = w[:, col['elbow']]; aw = w[:, col['arm']]
        t0 = ((q - Jp['elbow']) @ unit(Jp['wrist'] - Jp['elbow'])); aw2 = (aw + fw) * step(.075, -.075, t0); fw = (aw + fw) - aw2; aw = aw2; mats = {'uarm': Ua, 'farmA': tb(0), 'farmB': tb(.5), 'farmC': tb(1.), 'hand': H}; ww = {'uarm': aw, 'farmA': fw * np.clip(1 - t * 2, 0, 1), 'farmB': fw * (1 - np.abs(t * 2 - 1)), 'farmC': fw * np.clip(t * 2 - 1, 0, 1), 'hand': w[:, col['wrist']] + w[:, col['palm']]}
        for k, m in M.items(): mats[k] = m @ H; ww[k] = w[:, col[k]] + (w[:, col[k[:-1] + '4']] if k.endswith('3') and k[:-1] + '4' in col else 0)
        ks = list(mats); r = skin(q, np.stack([ww[k] for k in ks], 1), [mats[k] for k in ks]); final[ix] = r * mir
        for k in ks: W[ix, ID[(k if k[:4] not in ('ring', 'pink') else 'hand') + L]] += ww[k]
        J['el' + L], J['wr' + L] = el * mir, wr * mir; mm = mat4(np.diag(mir)); fin = {}
        for g in ('thumb', 'point', 'middle'): fin[g] = [app(M[f'{g}{k}'], Q[f'{g}{k}'][None])[0] * mir for k in (1, 2, 3)]
        meta['fingers'][L] = fin
        for pn, po in poses.items():
            loc = {}; prev = np.eye(4); lastg = ''
            for k, T in po.items():      # rest (closed) -> pose, as a turn at each joint
                D = T @ np.linalg.inv(M[k]); g = k[:-1]; prev = np.eye(4) if g != lastg else prev; lastg = g; R = (np.linalg.inv(prev) @ D)[:3, :3]; prev = D; R = np.diag(mir) @ R @ np.diag(mir); quat = Matrix(R).to_quaternion(); loc[k] = [quat.x, quat.z, -quat.y, quat.w]      # three.js axes
            meta['poses'].setdefault(pn, {})[L] = loc
        glove[ix] = (w[:, [col[k] for k in col if k not in ('arm', 'elbow')]].sum(1) > .5)
    glove = islands(o, glove); m = mush(o, p, final, 6); k = 1 - W[:, [ID[b + s] for s in 'LR' for b in ('hand', 'thumb1', 'thumb2', 'thumb3', 'point1', 'point2', 'point3', 'middle1', 'middle2', 'middle3')]].sum(1); final = final + (m - final) * np.clip(k, 0, 1)[:, None]; put(o, final); return o, W, meta, glove, p
# ---------------------------------------------------------------- jacket
def do_jacket():
    o, _ = load('jacket'); weld(o, 1e-4); thin(o, 9500); smooth_all(o, 70); p = get(o); k = .207; n = len(p); M = {}; W = np.zeros((n, len(BONES))); r = p @ HALFTURN.T; neck, hem = v(0, -.10, 1.10), v(0, .0, -1.40); top = J['neck'] + v(0, -.012, -.028); low = v(0, -.070, .975)
    C = segment(neck, hem, top, low, v(1, 0, 0), v(1, 0, 0), k); w = {}; tot = np.ones(n); rest = app(C, r)
    zz = np.clip((rest[:, 2] - .98) / .22, 0, 1); w['pelvis'] = (1 - step(0, 1, zz)); w['chest'] = 1 - w['pelvis']; mats = {'pelvis': C, 'chest': C}; armw = np.zeros(n)
    for s, L in ((-1, 'L'), (1, 'R')):
        sh, el, wr = v(.86 * s, -.16, .60), v(1.86 * s, -.10, -.145), v(2.74 * s, .20, -.70); c0 = p.copy(); rr = r * v(s, 1, 1); sh_, el_, wr_ = (x * v(s, 1, 1) for x in (sh, el, wr)); d = unit(el_ - sh_); a = (rr - sh_) @ d; perp = np.linalg.norm(rr - sh_ - a[:, None] * d, axis=1); side = rr[:, 0] > 0; arm = step(-.16, .34, a) * (1 - step(.44, .66, perp) * step(1.04, .90, rr[:, 0])) * side; arm = np.where(rr[:, 0] > 1.15, 1., arm)
        A, E, H = J['sh' + L], J['el' + L], J['wr' + L]; wrist = E + (H - E) * 1.0; upA = np.cross(el - sh, wr - el); upB = np.cross(E - A, wrist - E); U = segment(sh, el, A, E, upA, upB, k); F = segment(el, wr, E, wrist + unit(wrist - E) * .012, upA, upB, k * .96); f = unit(wr_ - el_); t = (rr - el_) @ f; wf = step(-.42, .42, t) * arm; wu = arm - wf; half = 4 * arm * (1 - arm)
        # the shoulder turns half way in a joint of its own
        Rc = C[:3, :3] / k; Ru = np.linalg.svd(U[:3, :3]); Ru = Ru[0] @ Ru[2]; Rc = np.linalg.svd(C[:3, :3]); Rc = Rc[0] @ Rc[2]; D = Matrix(Ru @ Rc.T).to_quaternion(); hq = Quaternion().slerp(D, .5); K = about(nv(hq.to_matrix()), A) @ C; w['clav' + L] = half * wu; w['uarm' + L] = wu * (1 - half) * step(.35, .65, arm) ; back = wu * (1 - half) - w['uarm' + L]; w['farmA' + L] = wf * np.clip(1 - np.clip(t / np.linalg.norm(wr_ - el_), 0, 1) * 1.6, 0, 1); w['farmB' + L] = wf - w['farmA' + L]; mats |= {'clav' + L: K, 'uarm' + L: U, 'farmA' + L: F, 'farmB' + L: F}; armw += w['clav' + L] + w['uarm' + L] + wf
    for b in ('pelvis', 'chest'): w[b] = w[b] * (1 - np.clip(armw, 0, 1))
    ks = list(w); WW = np.stack([w[b] for b in ks], 1); WW /= WW.sum(1, keepdims=True); f = skin(r, WW, [mats[b] for b in ks]); f = mush(o, rest, f, 14); put(o, f)
    for i, b in enumerate(ks): W[:, ID[b]] = WW[:, i]
    return o, W, armw, r
# ---------------------------------------------------------------- jeans
def do_jeans():
    o, _ = load('jeans'); weld(o, 1e-4); thin(o, 9000); smooth_all(o, 60); p = get(o); r = p @ HALFTURN.T; n = len(p); k = .172; W = np.zeros((n, len(BONES))); c = v(0, -.18, 4.74); P = mat4(np.diag([k, k * .97, k]), J['pelvis'] - c * v(k, k * .97, k)); rest = app(P, r); mats, w = {'pelvis': P}, {}; legs = np.zeros(n); mid = step(-.16, .16, r[:, 0])
    for s, L in ((-1, 'L'), (1, 'R')):
        hip, kn, an = v(.55 * s, -.17, 4.74), v(.78 * s, -.30, 2.48), v(.925 * s, -.70, .22); A, K, N = J['hip' + L], J['kn' + L], J['an' + L]; q = mid if s > 0 else 1 - mid; fwd = v(0, 1, 0); T = segment(hip, kn, A, K, fwd, fwd + FEET[L]['dir'] * .3, k); Sh = segment(kn, an, K, N, fwd, FEET[L]['dir'], k); d = unit(kn - hip); a = (r - hip) @ d; low = step(-.35, .75, a) * step(5.1, 4.2, r[:, 2]); f = unit(an - kn); t = (r - kn) @ f; sh = step(-.45, .45, t); w['thigh' + L] = q * low * (1 - sh); w['shin' + L] = q * low * sh; mats |= {'thigh' + L: T, 'shin' + L: Sh}; legs += q * low
    w['pelvis'] = 1 - np.clip(legs, 0, 1); ks = list(w); WW = np.stack([w[b] for b in ks], 1); WW /= WW.sum(1, keepdims=True); f = mush(o, rest, skin(r, WW, [mats[b] for b in ks]), 12); put(o, f)
    for i, b in enumerate(ks): W[:, ID[b]] = WW[:, i]
    return o, W
# ---------------------------------------------------------------- shoes, head, helmet, glasses, bag
def do_shoes():
    o, _ = load('shoes'); weld(o, 1e-6); smooth_all(o, 50); p0 = get(o) @ HALFTURN.T; p = p0.copy(); k = 2.42; W = np.zeros((len(p), len(BONES)))
    for s, L in ((-1, 'L'), (1, 'R')):
        q = p0[:, 0] * s > 0; c = p0[q]; mid = v((c[:, 0].min() + c[:, 0].max()) / 2, (c[:, 1].min() + c[:, 1].max()) / 2, c[:, 2].min()); toe = c[c[:, 1] > c[:, 1].max() - .02].mean(0); heel = c[c[:, 1] < c[:, 1].min() + .015].mean(0); own = math.atan2(-(toe - heel)[0], (toe - heel)[1]); f = FEET[L]; R = axis_rot(v(0, 0, 1), f['yaw'] - own); p[q] = ((c - mid) * k) @ R.T + f['at']; W[q, ID['foot' + L]] = 1
    put(o, p); return o, W
def do_head(P):
    """Head, neck, helmet, glasses and backpack: one mesh, painted together."""
    b, _ = load('body'); bm = bmesh.new(); bm.from_mesh(b.data); bmesh.ops.delete(bm, geom=[x for x in bm.verts if x.co.z < 139 or (x.co.z < 157 and abs(x.co.x) > 7.2)], context='VERTS'); bm.to_mesh(b.data); bm.free(); weld(b, 1e-3); thin(b, 5200); smooth_all(b, 60); p = get(b) @ HALFTURN.T * .0092; eye = v(0, .098, 1.6872 * .92); d = EYE - eye; put(b, p + d); top = (p + d)[:, 2].max(); p = p + d; k = step(EYE[2] - .165, EYE[2] - .215, p[:, 2])[:, None]; mid = v(0, J['neck'][1] + .004, 0); q = p.copy(); q[:, :2] = p[:, :2] - (p[:, :2] - mid[:2]) * k * .16; put(b, q)
    h, _ = load('helmet'); weld(h, 1e-3); smooth_all(h, 45); q = get(h) @ HALFTURN.T; q = q[:] * .01035; shell = q[:, 2] > .10; c = v(0, (q[shell][:, 1].min() + q[shell][:, 1].max()) / 2, q[:, 2].max()); R = axis_rot(v(1, 0, 0), math.radians(-6)); put(h, (q - c) @ R.T + v(0, EYE[1] - .088, top + .022))
    g, _ = load('glasses'); weld(g, 1e-5); smooth_all(g, 40); q = get(g) @ HALFTURN.T; q = q * v(.076, .072, .075); lens = q[:, 1].max(); put(g, q - v(0, lens, 0) + EYE + v(0, .0265, -.009)); return b, h, g
def sample(o, png):
    """Colour of the model's own picture at every vertex."""
    im = bpy.data.images.load(os.path.join(TMP, png)); w, h = im.size; a = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, -1); n = len(o.data.loops); u = np.empty(n * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 2) % 1; lv = np.empty(n, np.int32); o.data.loops.foreach_get('vertex_index', lv); c = np.zeros((len(o.data.vertices), 3)); c[lv] = a[np.minimum((u[:, 1] * h).astype(int), h - 1), np.minimum((u[:, 0] * w).astype(int), w - 1), :3]; return c
def speck(p, s, k=0): q = p * s + k; return (np.sin(q[:, 0] * 1.7 + 1.3 * np.sin(q[:, 1] * 2.1)) * np.sin(q[:, 1] * 1.3 + 1.1 * np.sin(q[:, 2] * 1.9)) * np.sin(q[:, 2] * 1.6 + 1.7 * np.sin(q[:, 0] * 1.2)))
SEAM, UNDER = .082, .070      # metres above the elbow: where the forearm sleeve ends, where the jacket begins
def slice_at(o, W, flag, pick, el, d, at):
    """Cuts clean edges into the picked part of a skin, straight across the arm; weights and flag follow."""
    from mathutils.bvhtree import BVHTree; p, t = get(o), tris(o); B = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(int(k) for k in q) for q in t]); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); mark = bm.verts.layers.int.new('pick')
    for x in bm.verts: x[mark] = int(pick[x.index])
    for a in at:
        fs = [f for f in bm.faces if all(x[mark] for x in f.verts)]; g = list({x for f in fs for x in f.verts}) + list({e for f in fs for e in f.edges}) + fs; r = bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=Vector(el + d * a), plane_no=Vector(d))
        for x in r['geom_cut']:
            if isinstance(x, bmesh.types.BMVert): x[mark] = 1
    bm.verts.index_update(); on = np.array([x[mark] for x in bm.verts], bool); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free(); q = get(o); W2, k = spread(q, B, p, t, W); return W2, (flag[k] if flag is not None else None), on
def spread(q, B, p, t, W):
    """Weights at the places q from the skin (p, t, W) they lie on; also the nearest vertex of each."""
    out = np.zeros((len(q), W.shape[1])); near = np.zeros(len(q), int)
    for i, x in enumerate(q): l, _, f, _ = B.find_nearest(Vector(x)); c = t[f]; b = bary(np.array(l), p[c]); out[i] = b @ W[c]; near[i] = c[np.argmax(b)]
    return out, near
def bary(x, c): a, b, e = c[1] - c[0], c[2] - c[0], x - c[0]; aa, ab, bb, ea, eb = a @ a, a @ b, b @ b, e @ a, e @ b; D = max(aa * bb - ab * ab, 1e-18); u, w = (bb * ea - ab * eb) / D, (aa * eb - ab * ea) / D; q = np.clip(np.array([1 - u - w, u, w]), 0, 1); return q / q.sum()
def vnormals(p, t): f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); n = np.zeros_like(p); [np.add.at(n, t[:, i], f) for i in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)
def join_sleeve(arms, Wa, glove, jacket, Wj):
    """The sleeves of the arms end in a sewn seam on the jacket above the elbow. Returns weights and flags of both, the vertices to leave out, and how far the shading of the arms is that of the jacket."""
    from mathutils.bvhtree import BVHTree; upper = lambda W, L: W[:, [ID[b + L] for b in ('uarm', 'farmA', 'clav')]].sum(1); SEG = 44; ang = np.arange(SEG) / SEG * 2 * math.pi
    def place(x, L): el = J['el' + L]; d = unit(J['sh' + L] - el); a = (x - el) @ d; return el, d, a, x - el - a[:, None] * d, (x - el) @ unit(d - unit(J['wr' + L] - el))      # the last: how far above the crease of the elbow
    for s, L in ((-1, 'L'), (1, 'R')):
        p = get(arms); el, d, a, r, over = place(p, L); Wa, glove, _ = slice_at(arms, Wa, glove, (p[:, 0] * s > 0) & ~glove & (np.linalg.norm(r, axis=1) < .13) & (over > -.01), el, d, (.045, .058, .070, SEAM)); p = get(jacket); Wj, _, _ = slice_at(jacket, Wj, None, (p[:, 0] * s > 0) & (upper(Wj, L) > .5), el, d, (UNDER, SEAM))
    p, jp, jt = get(arms), get(jacket), tris(jacket); gone, goneJ, K, N, rings, soft = np.zeros(len(p), bool), np.zeros(len(jp), bool), np.zeros(len(p)), np.zeros_like(p), [], np.zeros(len(p)); q = p.copy()
    for s, L in ((-1, 'L'), (1, 'R')):
        el, d, a, r, _ = place(jp, L); rr = np.linalg.norm(r, axis=1); mine = (jp[:, 0] * s > 0) & (upper(Wj, L) > .5) & (rr < .13); jp = jp + unit_rows(r) * (.007 * mine * step(.19, .095, a))[:, None]; goneJ |= mine & (a < UNDER - 1e-4)
        keep = mine[jt].all(1); jn = vnormals(jp, jt); tt = jt[keep]; B = BVHTree.FromPolygons([tuple(x) for x in jp], [tuple(int(k) for k in t) for t in tt])
        # the ring of the seam: the radius of the jacket all round
        e1 = unit(np.cross(d, v(0, 0, 1))); e2 = np.cross(d, e1); band = np.where(mine & (np.abs((jp - el) @ d - SEAM) < 1e-4))[0]; o = jp[band].mean(0); R = []
        for g in ang: u = e1 * math.cos(g) + e2 * math.sin(g); h = B.ray_cast(Vector(o + u * .12), Vector(-u), .12); R.append(.12 - h[3] if h[0] is not None else np.nan)
        R = np.array(R); R = np.where(np.isnan(R), np.nanmean(R), R)
        for _ in range(2): R = R * .5 + (np.roll(R, 1) + np.roll(R, -1)) * .25
        rings.append((o, d, e1, e2, R)); _, _, a, r, over = place(p, L); ok = (p[:, 0] * s > 0) & ~glove & (np.linalg.norm(r, axis=1) < .13) & (over > 0) & (a > .02); w = p - o; w = w - (w @ d)[:, None] * d; at = np.linalg.norm(w, axis=1); print('SEAM', L, 'edge', len(band), 'jacket', R.min().round(3), R.max().round(3), 'arm', at[ok & (np.abs(a - SEAM) < 1e-4)].round(3)[::9])
        for i in np.where(ok)[0]:
            gone[i] = a[i] > SEAM + 1e-4; k = float(step(.040, .078, a[i]) * step(.0, .015, over[i])); soft[i] = float(step(.025, .045, a[i]) * step(.081, .070, a[i]) * step(.0, .015, over[i]))
            if k <= 0: continue
            g = math.atan2(w[i] @ e2, w[i] @ e1) % (2 * math.pi); q[i] = p[i] + w[i] / max(at[i], 1e-6) * (np.interp(g, np.append(ang, 2 * math.pi), np.append(R, R[0])) + .0015 - at[i]) * k; l, _, f, _ = B.find_nearest(Vector(q[i])); c = tt[f]; b = bary(np.array(l), jp[c]); Wa[i] = Wa[i] * (1 - k) + (b @ Wj[c]) * k; K[i] = float(step(.058, .081, a[i])); N[i] = unit(b @ jn[c])
    e = edges(arms); n = np.bincount(e.ravel(), minlength=len(q)).astype(float)
    for _ in range(3): q = q + (lap(q, e, n, 1, .5) - q) * soft[:, None]
    put(arms, q); put(jacket, jp); bm = bmesh.new(); bm.from_mesh(arms.data); uv = bm.loops.layers.uv[0]; n0 = len(bm.verts); extra = []
    for (o, d, e1, e2, R), s in zip(rings, (-1, 1)):
        u0 = [l[uv].uv.copy() for f in bm.faces if f.index < len(arms.data.polygons) for l in f.loops if not glove[l.vert.index] and l.vert.co.x * s > 0 and abs((nv(l.vert.co) - J['el' + 'LR'[s > 0]]) @ d + .02) < .008]; u0 = u0[len(u0) // 2]; V = []; T = 7
        for i in range(SEG):
            g = i / SEG * 2 * math.pi; u = e1 * math.cos(g) + e2 * math.sin(g); V.append([bm.verts.new(o + u * (R[i] + .0012 + .0031 * math.cos(h)) + d * .0040 * math.sin(h)) for h in np.arange(T) / T * 2 * math.pi])
        for i in range(SEG):
            for k in range(T):
                f = bm.faces.new((V[i][k], V[(i + 1) % SEG][k], V[(i + 1) % SEG][(k + 1) % T], V[i][(k + 1) % T])); f.smooth = True
                for l, (x, y) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))): l[uv].uv = (u0[0] + .02 * abs((x / SEG * 4) % 2 - 1), u0[1] + .012 * abs(y / T * 2 - 1))
        extra += [x for r in V for x in r]
    bmesh.ops.recalc_face_normals(bm, faces=list({f for x in extra for f in x.link_faces})); bm.to_mesh(arms.data); bm.free(); p2 = get(arms); m = len(p2) - n0; B = BVHTree.FromPolygons([tuple(x) for x in jp], [tuple(int(k) for k in t) for t in jt]); We, _ = spread(p2[n0:], B, jp, jt, Wj)
    return np.concatenate([Wa, We]), np.concatenate([glove, np.zeros(m, bool)]), np.concatenate([gone, np.zeros(m, bool)]), np.concatenate([K, np.zeros(m)]), np.concatenate([N, np.zeros((m, 3))]), Wj, goneJ
def unit_rows(x): return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-12)
def do_bag(jacket, Wj, head):
    """A small backpack of our own: roll of cloth, front pocket, straps laid on the jacket. Returns [(object, colour, rough, weights or None)]."""
    from mathutils.bvhtree import BVHTree; dg = bpy.context.evaluated_depsgraph_get(); jp = get(jacket); B = BVHTree.FromPolygons([tuple(x) for x in jp], [tuple(t) for t in tris(jacket)]); K = Kit(); m = bpy.data.materials.new('bag'); out = []; navy, black, org, grey = (.034, .042, .058), (.016, .016, .018), (.62, .155, .035), (.30, .31, .32)
    back = min(p[1] for p in jp if abs(p[0]) < .08 and 1.15 < p[2] < 1.40); y0 = back + .012
    def body(t):      # t 0 bottom .. 1 top: width, depth, corner
        w = np.interp(t, [0, .12, .5, .85, 1], [.225, .262, .272, .250, .205]); d = np.interp(t, [0, .1, .35, .8, 1], [.095, .128, .135, .105, .060]); return w, d
    st = []
    for t in np.linspace(0, 1, 22): w, d = body(t); st.append((V(0, y0 - d / 2, 1.045 + .40 * t), V(1, 0, 0), V(0, 1, 0), rrect(w, d, min(w, d) * .36, 7)))
    out.append((K.loft('sack', st, m, 0, cap=(.018, .02)), navy, .92, None)); st = []
    for t in np.linspace(0, 1, 14): w, d = body(.08 + .44 * t); g = np.sin(np.pi * np.clip(t * .86 + .1, 0, 1)) ** .5; st.append((V(0, y0 - d - .010 * g + .004, 1.075 + .175 * t), V(1, 0, 0), V(0, 1, 0), rrect(w * .80, .050 * g + .006, .018 * g + .002, 6)))
    out.append((K.loft('pocket', st, m, 0, cap=(.008, .008)), tuple(c * 1.25 for c in navy), .92, None))
    out.append((K.tube('roll', [(-.112, y0 - .038, 1.448), (0, y0 - .040, 1.462), (.112, y0 - .038, 1.448)], .0, m, 0, sect=lambda q: rrect(.062, .040, .018, 5), res=14, cap=(.006, .006)), navy, .92, None))
    for x in (-.075, .075): out.append((K.tube('web', [(x, y0 - .012, 1.478), (x, y0 - .070, 1.474), (x, y0 - .112, 1.40), (x, y0 - .140, 1.30), (x * 1.02, y0 - .152, 1.262)], .0, m, 0, sect=lambda q: rrect(.022, .003, .0012, 2), res=18, cap=(None, None), up=(1, 0, 0)), org, .85, None)); out.append((K.box('buckle', (.030, .009, .020), .003, m, 0, Matrix.Translation(V(x, y0 - .134, 1.335)) @ Matrix.Rotation(math.radians(14), 4, 'X'), seg=2), black, .45, None))
    out.append((K.box('light', (.034, .010, .020), .004, m, 0, Matrix.Translation(V(0, y0 - .176, 1.205)), seg=2), (.55, .02, .015), .25, None)); out.append((K.tube('zip', [(-.088, y0 - .165, 1.238), (0, y0 - .178, 1.243), (.088, y0 - .165, 1.238)], .0, m, 0, sect=lambda q: rrect(.007, .004, .0015, 2), res=12, cap=(None, None)), black, .6, None))
    for s in (-1, 1):
        P = smooth([(.085 * s, back - .004, 1.385), (.108 * s, -.14, 1.455), (.122 * s, -.060, 1.475), (.124 * s, .03, 1.45), (.120 * s, .10, 1.36), (.120 * s, .13, 1.26), (.140 * s, .10, 1.16), (.175 * s, .0, 1.10), (.155 * s, -.12, 1.075), (.110 * s, back - .02, 1.070)], 56); Q = []
        for q in P: l, nn, _, _ = B.find_nearest(Vector(q)); nn = nn if (Vector(q) - l).dot(nn) > 0 or True else -nn; Q.append((np.array(l), np.array(nn)))
        c = np.array([q[0] for q in Q]); nn = np.array([q[1] for q in Q])
        for _ in range(5): c[1:-1] = c[1:-1] * .5 + (c[:-2] + c[2:]) * .25; nn[1:-1] = nn[1:-1] * .5 + (nn[:-2] + nn[2:]) * .25
        nn /= np.linalg.norm(nn, axis=1, keepdims=True); st = []
        for k in range(len(c)): t = unit(c[min(k + 1, len(c) - 1)] - c[max(k - 1, 0)]); q = k / (len(c) - 1); wide = np.interp(q, [0, .1, .52, .60, 1], [.044, .056, .052, .024, .022]); thick = np.interp(q, [0, .52, .60, 1], [.012, .011, .003, .003]); ax = unit(np.cross(t, nn[k])); az = unit(np.cross(ax, t)); az = az if az @ nn[k] > 0 else -az; st.append((V(*(c[k] + az * (thick / 2 + .0035))), V(*ax), V(*az), rrect(wide, thick, thick * .42, 3)))
        o = K.loft('strap', st, m, 0, cap=(None, None)); p = get(o); q = np.array([jacket_nearest(B, jacket, x) for x in p]); out.append((o, tuple(c * .8 for c in navy), .9, Wj[q])); t = 33; o = K.box('slide', (.032, .007, .024), .0022, m, 0, Matrix.Translation(V(*(c[t] + nn[t] * .008))) @ Matrix((Vector(np.cross(unit(c[t + 1] - c[t - 1]), nn[t])), Vector(nn[t]), Vector(-unit(c[t + 1] - c[t - 1])))).transposed().to_4x4(), seg=2); q = np.array([jacket_nearest(B, jacket, x) for x in get(o)]); out.append((o, black, .45, Wj[q]))
    return out
def jacket_nearest(B, jacket, x): l, _, i, _ = B.find_nearest(Vector(x)); t = NEAR.setdefault('t', tris(jacket)); jp = NEAR.setdefault('p', get(jacket)); q = t[i]; return int(q[np.argmin(np.linalg.norm(jp[q] - np.array(l), axis=1))])
NEAR = {}
def paint_head(b, h, g):
    """Colours by place: skin with warmer ears, nose and lips, shaved cheeks, short dark hair under the helmet."""
    p = get(b); e = EYE; x, y, z = p[:, 0], p[:, 1] - e[1], p[:, 2] - e[2]; c = np.tile(v(.50, .285, .195), (len(p), 1)); n = speck(p, 60)[:, None]; c *= 1 + .05 * n; front = step(-.03, .02, y)
    def tint(w, col): nonlocal c; c = c * (1 - w[:, None]) + v(*col) * w[:, None]
    low = step(-.045, -.075, z) * step(-.150, -.105, z) * step(-.075, -.045, y); tint(low * .26, (.21, .145, .115)); tint(step(.030, .012, np.hypot(x, (z + .045) * .9)) * front * .30, (.55, .22, .15)); tint(step(.026, .017, np.abs(x)) * step(.0085, .004, np.abs(z + .0745)) * front * .75, (.42, .165, .135)); tint(step(.060, .068, np.abs(x)) * step(-.055, -.02, z) * .35, (.56, .23, .16))
    hair = np.clip(step(-.052, -.070, y + .25 * np.clip(-z - .02, 0, 1)) * step(-.098, -.080, z) + step(.012, .025, z) * step(-.02, -.045, y) + step(.045, .055, z), 0, 1); back = np.clip(-y - .05, 0, .1); tint(step(-.182, -.188, z - .42 * back), (.42, .41, .39)); tint(step(-.150, -.156, z) * step(.03, .06, back), (.085, .090, .062)); tint(hair * np.clip(.93 + .2 * speck(p, 420), 0, 1), (.030, .021, .016)); r = .52 + .28 * hair - .06 * step(.03, .01, np.abs(x)) * front
    q = sample(h, 'helmet_Image_0.png'); L = q.mean(1); sat = q.max(1) - q.min(1); shell = (L > .45) & (sat < .2) & (get(h)[:, 2] > e[2] - .035); hc = np.where(shell[:, None], v(.74, .72, .66), np.clip(L[:, None], .03, .3) ** 1.4 * .35 * np.ones(3)); hr = np.where(shell, .26, .75); gp = get(g); gc = np.tile(v(.012, .012, .014), (len(gp), 1)); gr = np.where(np.abs(gp[:, 0]) < .066, .07, .3); return [(b, c, r, None), (h, hc, hr, None), (g, gc, gr, None)]
def ao_of(p, n, B, rays=28, far=.16):
    rng = np.random.default_rng(3); d = rng.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); out = np.zeros(len(p))
    for i in range(len(p)):
        o = Vector(p[i] + n[i] * .002); s = 0.; w = 0.
        for q in d:
            k = q @ n[i]; q = q if k > 0 else -q; k = abs(k); hit = B.ray_cast(o, Vector(q), far); w += k; s += k * (1 if hit[0] is None else (hit[3] / far) ** .7)
        out[i] = s / w
    return out
def lay(o, W, order=None):
    """Object -> arrays for the page: three.js axes, four bones a vertex; order(tri of vertices) -> sort key of the triangles, or -1 to drop them."""
    if 'UVMap' not in o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    a = arrays(o); cut = 0
    if order is not None: t = a['idx'].reshape(-1, 3); k = order(a['vert'][t]); q = np.argsort(k, kind='stable'); q = q[k[q] >= 0]; cut = int((k[q] == 0).sum()); a['idx'] = t[q].reshape(-1); used, i = np.unique(a['idx'], return_inverse=True); a = {k: (i.reshape(-1) if k == 'idx' else x[used]) for k, x in a.items()}
    i, w = four(W); a['bone'], a['weight'] = i[a['vert']], w[a['vert']]; return a, cut
def export(arms, Wa, meta, glove, jacket, Wj, sleeve, jeans, Wt, shoes, Ws, head):
    from mathutils.bvhtree import BVHTree; ar, mt = {}, {}; tj = lambda p: [round(float(p[0]), 5), round(float(p[2]), 5), round(float(-p[1]), 5)]; J2 = {k: tj(p) for k, p in J.items()}; J2['eye'] = tj(EYE)
    for s, L in ((-1, 'L'), (1, 'R')): J2['pole' + L] = tj(v(1.0 * s, -.35, -.8)); J2['knee' + L] = tj(v(.10 * s, 1, 0) + FEET[L]['dir'] * .5); J2['sole' + L] = tj(FEET[L]['at']); J2['yaw' + L] = round(FEET[L]['yaw'], 5)
    mt['joints'] = J2; mt['fingers'] = {L: {f: [tj(p) for p in ps] for f, ps in q.items()} for L, q in meta['fingers'].items()}; mt['poses'] = {n: {L: {k: [round(float(x), 5) for x in q] for k, q in o.items()} for L, o in P.items()} for n, P in meta['poses'].items()}
    def add(name, o, W, order=None, K=None, N=None):
        a, cut = lay(o, W, order)
        if K is not None: k = K[a['vert']][:, None]; t = N[a['vert']]; a['nor'] = unit_rows(a['nor'] * (1 - k) + np.stack([t[:, 0], t[:, 2], -t[:, 1]], 1) * k)
        a = tidy(a); a['uv'][:, 0] %= 1.0000001; ar.update(quant(a, mt, name)); mt[name]['split'] = cut; ar[name + '_bone'] = a['bone'].astype(np.uint8); ar[name + '_weight'] = a['weight']; return a
    Wa, glove, gone, K, N, Wj, goneJ = join_sleeve(arms, Wa, glove, jacket, Wj); add('arms', arms, Wa, lambda t: np.where(gone[t].any(1), -1, np.where(glove[t].sum(1) >= 2, 0, 1)), K, N); fore = Wj[:, [ID[b + s] for s in 'LR' for b in ('farmA', 'farmB', 'farmC')]].sum(1); add('jacket', jacket, Wj, lambda t: np.where((fore[t].min(1) > .55) | goneJ[t].any(1), -1, 0)); jp = get(jeans); k = step(.955, 1.0, jp[:, 2])[:, None]; mid = v(0, J['pelvis'][1], 0); q = jp.copy(); q[:, :2] = jp[:, :2] - (jp[:, :2] - mid[:2]) * k * .13; put(jeans, q); add('jeans', jeans, Wt, lambda t: np.where(jp[t][..., 2].min(1) > 1.0, -1, 0)); add('shoes', shoes, Ws)
    hb = paint_head(*head); parts = [(x, 0) for x in hb] + [(hb[0], 2)] + [(x, 1) for x in do_bag(jacket, Wj, head)]; pp, tt, off = [], [], 0
    for o in [q[0][0] for q in parts] + [jacket]: q = get(o); pp.append(q); tt.append(tris(o) + off); off += len(q)
    B = BVHTree.FromPolygons([tuple(x) for x in np.concatenate(pp)], [tuple(int(k) for k in x) for x in np.concatenate(tt)]); acc = []; n0 = 0; split = 0
    for (o, col, rough, W), kind in parts:
        n = len(o.data.vertices); high = get(o)[:, 2] - EYE[2]; w = step(-.215, -.155, high)[:, None] if o is hb[0][0] else 1.; I = np.eye(len(BONES)); W = W if W is not None else I[ID['head']][None] * w + I[ID['chest']][None] * (1 - w) + np.zeros((n, 1)) if kind != 1 else np.tile(I[ID['chest']], (n, 1)); a, _ = lay(o, W, (lambda t: np.where(((high[t].mean(1) < -.186) == (kind == 2)) & ~((high[t].min(1) < -.172) & (get(o)[t][..., 1].mean(1) < EYE[1] - .085)), 0, -1)) if o is hb[0][0] else None); q = a['vert']; col = np.broadcast_to(np.array(col, float), (n, 3)); rough = np.broadcast_to(np.array(rough, float), (n,)); fl = lambda x: np.stack([x[:, 0], -x[:, 2], x[:, 1]], 1); a['col'] = col[q] * (1 + .10 * speck(fl(a['pos']), 90, 3)[:, None]) if kind == 1 else col[q]; a['ao'] = ao_of(fl(a['pos']), fl(a['nor']), B); a['rough'] = rough[q]; a['idx'] = a['idx'] + n0; n0 += len(q); acc.append(a); split += 0 if kind else len(a['idx']) // 3
    a = {k: np.concatenate([x[k] for x in acc]) for k in acc[0]}; a['uv'] = a['uv'] * 0; ar.update(quant(a, mt, 'head')); mt['head']['split'] = split; del ar['head_uv']; ar['head_bone'], ar['head_weight'] = a['bone'].astype(np.uint8), a['weight']; enc = lambda x: np.round(np.sqrt(np.clip(x, 0, 1)) * 255).astype(np.uint8); ar['head_paint'] = np.concatenate([enc(a['col']), np.round(np.clip(a['rough'], 0, 1) * 255).astype(np.uint8)[:, None]], 1); ar['head_ao'] = np.round(a['ao'] * 255).astype(np.uint8); 
    # a coarse stand-in that only throws the shadow
    from mathutils.kdtree import KDTree; I = np.eye(len(BONES)); acc = []; n0 = 0; whole = lambda o, b: np.tile(I[ID[b]], (len(o.data.vertices), 1))
    for o, W, want in [(arms, Wa, 2200), (jacket, Wj, 1300), (jeans, Wt, 1100), (shoes, Ws, 500), (hb[0][0], whole(hb[0][0], 'head'), 500), (hb[1][0], whole(hb[1][0], 'head'), 600)] + [(x[0], whole(x[0], 'chest'), 260) for x in do_bag(jacket, Wj, head)[:2]]:
        kd = KDTree(len(o.data.vertices)); [kd.insert(x.co, x.index) for x in o.data.vertices]; kd.balance(); c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); thin(c, want); a, _ = lay(c, W[[kd.find(x.co)[1] for x in c.data.vertices]]); a['idx'] = a['idx'] + n0; n0 += len(a['pos']); acc.append(a)
    a = {k: np.concatenate([x[k] for x in acc]) for k in acc[0]}; ar.update(quant(a, mt, 'shade')); del ar['shade_uv']; ar['shade_bone'], ar['shade_weight'] = a['bone'].astype(np.uint8), a['weight']; write(os.path.join(ROOT, 'public', 'rider', 'rider.bin'), mt, ar)
if __name__ == '__main__':
    from mathutils import Quaternion
    bpy.ops.wm.read_factory_settings(use_empty=True); arms, Wa, meta, glove, src = do_arms(None); jacket, Wj, sleeve, _ = do_jacket(); jeans, Wt = do_jeans(); shoes, Ws = do_shoes(); head = do_head(None); export(arms, Wa, meta, glove, jacket, Wj, sleeve, jeans, Wt, shoes, Ws, head)
