"""Fruit and vegetables for the stands: light meshes with their skin from open scans, and heaps of them that have really fallen into a crate.
  Blender -b --python tools/market/fruit.py -- <work folder>      needs raw/models/*.glb (tools/models.py get ..) and Poly Haven models in <work>/../ph (see docs/market.md)
Writes <work>/fruit.npz + fruit.json (meshes, heaps) and <work>/skin_<name>.png, heap_<name>.png. pack.py makes the game's files of them."""
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree
W = sys.argv[sys.argv.index('--') + 1]; ONLY = sys.argv[sys.argv.index('--') + 2:]; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); M = lambda u: os.path.join(ROOT, 'raw', 'models', u + '.glb'); PH = lambda n: os.path.join(W, '..', 'ph', n, n + '.gltf')
NORGEOT, MEER, MEER2 = M('d3be8fed96eb48be88b47bbe8d2951e1'), M('105da0b01b414fceb2feac631b0f64e8'), M('9846beef2c6b46caadc4a547a4dcd144')
# name: source, object, length of the longest side in metres, 'o' = ball-like with n x n x 8 triangles or 'd' = thinned to n triangles, how they lie, how many, depth of the crate under the rim, colour (gain, or a function)
F = {
 'orange': (NORGEOT, '08_orange', .084, 'o', 3, 'rows', 44, .10, 'orange'), 'mandarin': (MEER, 'Mandarin', .066, 'o', 3, 'toss', 74, .10, (1, .92, .9)), 'lime': (PH('food_lime_01'), 'food_lime', .06, 'o', 2, 'toss', 120, .09, (.92, 1, .7)), 'lemon': (NORGEOT, '11_lemon', .082, 'o', 3, 'toss', 66, .1, (1.32, 1.24, .62)),
 'mango': (NORGEOT, '44_mango', .125, 'o', 3, 'rows', 27, .1, (1, 1, 1)), 'manila': (MEER, 'Mango', .128, 'o', 3, 'rows', 27, .1, (1.06, 1.02, .9)), 'avocado': (PH('food_avocado_01'), 'food_avocado', .105, 'o', 3, 'toss', 46, .1, (2.9, 3.5, 2.1)), 'papaya': (M('3331e1a05cad48ecb95d11e8d7930a20'), '', .27, 'o', 4, 'rows', 7, .05, (.98, 1, .8)),
 'banana': (PH('bananas'), 'bananas_bunch', .23, 'd', 330, 'hands', 9, .05, (1.02, 1.02, .9)), 'tomato': ('tomato', '', .078, 'o', 3, 'toss', 62, .1, None), 'jalapeno': (MEER2, 'Red Pepper', .09, 'd', 70, 'toss', 120, .09, 'green'), 'chilli': (MEER2, 'Red Pepper', .1, 'd', 70, 'toss', 100, .09, None),
 'nopal': ('nopal', '', .24, 'x', 0, 'stack', 34, .06, None), 'onion': (PH('yellow_onion'), 'yellow_onion', .1, 'o', 3, 'toss', 50, .1, None), 'potato': (MEER2, 'Russet', .115, 'o', 3, 'toss', 56, .1, None), 'pineapple': (NORGEOT, '63_pineapple', .3, 'd', 340, 'stand', 12, .02, (1.6, 1.45, .8)),
 'watermelon': (MEER, 'Watermelon', .33, 'o', 4, 'rows', 5, .0, (.6, .72, .46)), 'gala': (NORGEOT, 'apple01', .078, 'o', 3, 'rows', 54, .1, None), 'pear': (NORGEOT, 'pear04', .105, 'o', 3, 'rows', 38, .1, (1.45, 1.42, .85)), 'pepper': (NORGEOT, '79_pepper', .1, 'd', 150, 'toss', 40, .1, None),
 'lychee': (PH('food_lychee_01'), 'food_lychee', .042, 'o', 2, 'toss', 190, .07, (1.25, .86, .8)), 'cabbage': (MEER2, 'Cabbage', .19, 'o', 4, 'rows', 9, .04, None), 'napa': (NORGEOT, '21_napa', .29, 'o', 4, 'rows', 6, .05, (1.24, 1.62, 1.5)), 'broccoli': (MEER2, 'Broccoli', .17, 'd', 260, 'heads', 14, .08, (1, 1.1, .9)), 'carrot': (MEER2, 'Carrot', .19, 'o', 3, 'stack', 60, .09, (1.3, 1.25, 1)),
 'zucchini': (NORGEOT, '10_zucchini', .19, 'o', 3, 'stack', 40, .09, (.9, 1, .85)), 'dragon': (M('c7833d1adf434d66a694d732f6dc5446'), '', .15, 'o', 5, 'rows', 17, .08, (1.08, 1, 1)), 'ginger': (PH('food_ginger_01'), 'food_ginger', .15, 'd', 120, 'toss', 44, .1, (1.0, .92, .75)),
 'garlic': (MEER2, 'Garlic', .06, 'o', 3, 'toss', 100, .09, None), 'corn': ('corn', '', .25, 'o', 3, 'stack', 34, .08, None), 'jujube': ('jujube', '', .044, 'o', 2, 'toss', 230, .03, None), 'shiitake': ('shiitake', '', .062, 'o', 2, 'toss', 120, .035, None), 'bokchoy': ('bokchoy', '', .22, 'x', 0, 'stack', 18, .06, None), 'tomatillo': (M('8f7e5f222f244ecba017e237a9835109'), '', .05, 'o', 2, 'toss', 130, .08, (1.75, 1.85, 1.2)), 'pumpkin': (MEER2, 'Pumpkin', .27, 'o', 4, 'rows', 5, .0, (1.45, 1.2, .8)),
}
OWN = ('tomato', 'corn', 'jujube', 'shiitake'); CELL = 160; CW, CD, RIM = .47, .39, .13; rng = np.random.default_rng(7)
def clear(): [bpy.data.objects.remove(o, do_unlink=True) for o in list(bpy.data.objects)]; [bpy.data.meshes.remove(m) for m in list(bpy.data.meshes) if not m.users]
kept = {}
def source(path, name):
    """Points, triangles, texture coordinates per corner, picture."""
    if path not in kept:
        clear(); bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update(); L = {}
        for o in bpy.data.objects:
            if o.type != 'MESH': continue
            m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles); v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); v = np.c_[v.reshape(-1, 3), np.ones(len(m.vertices))] @ np.array(o.matrix_world).T; t = np.empty(n * 3, int); m.loop_triangles.foreach_get('vertices', t); l = np.empty(n * 3, int); m.loop_triangles.foreach_get('loops', l); uv = np.zeros(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv) if m.uv_layers else None; img = None
            for mt in m.materials:
                b = next((q for q in mt.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None); q = b.inputs['Base Color'].links if b else []
                while q and q[0].from_node.type != 'TEX_IMAGE': q = next((i.links for i in q[0].from_node.inputs if i.links), [])
                img = q[0].from_node.image if q else next((q.image for q in mt.node_tree.nodes if q.type == 'TEX_IMAGE'), None)
                if img: break
            if img: a = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(a); img = a.reshape(img.size[1], img.size[0], 4)[..., :3].copy()
            L[o.name] = (v[:, :3], t.reshape(-1, 3), uv.reshape(-1, 2)[l].reshape(-1, 3, 2), img)
        kept[path] = L
    L = [v for k, v in kept[path].items() if name in k]; L.sort(key=lambda v: -len(v[1])); return L[0]
def octdir(u, v):
    """The square [-1, 1]² folded round a ball; the middle looks up (+z), the corners down."""
    z = 1 - np.abs(u) - np.abs(v); f = np.maximum(-z, 0); x, y = u - np.sign(u) * f, v - np.sign(v) * f; x = np.where((u == 0) & (z < 0), u, x); y = np.where((v == 0) & (z < 0), v, y); d = np.stack([x, y, z], -1); return d / np.linalg.norm(d, axis=-1, keepdims=True)
def octmesh(k):
    """Grid of 2k x 2k squares over that square, cut along the edges of the eight faces."""
    n = 2 * k + 1; g = np.linspace(-1, 1, n); U, V = np.meshgrid(g, g); uv = np.stack([U.ravel(), V.ravel()], 1); T = []
    for j in range(2 * k):
        for i in range(2 * k): a, b, c, d = j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i; T += [[a, b, d], [b, c, d]] if (i < k) == (j < k) else [[a, b, c], [a, c, d]]
    return uv, np.array(T)
def sample(img, uv): h, w = img.shape[:2]; x, y = (uv[:, 0] % 1) * w - .5, (uv[:, 1] % 1) * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); f, g = (x - i)[:, None], (y - j)[:, None]; P = lambda a, b: img[b % h, a % w]; return (P(i, j) * (1 - f) + P(i + 1, j) * f) * (1 - g) + (P(i, j + 1) * (1 - f) + P(i + 1, j + 1) * f) * g
def noise(n, c, seed):
    """Soft clouds 0..1 that meet at the edges: c x c blobs and finer ones on top."""
    out = np.zeros((n, n))
    for i in range(4):
        m = c * 2 ** i; r = np.random.default_rng(seed + i).random((m, m)); g = np.arange(n) / n * m; j = g.astype(int); f = g - j; f = f * f * (3 - 2 * f); k = (j + 1) % m; a = r[np.ix_(j, j)] * (1 - f) + r[np.ix_(j, k)] * f; b = r[np.ix_(k, j)] * (1 - f) + r[np.ix_(k, k)] * f; out += (a * (1 - f)[:, None] + b * f[:, None]) * .5 ** i
    return out / 1.875
def smooth(a, k=2):
    for _ in range(k): a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a
hexc = lambda h: np.array([(h >> 16) / 255, (h >> 8 & 255) / 255, (h & 255) / 255]); lerp = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
def own(name, S=CELL * 2):
    """Shapes and skins made here: radius and colour for a direction."""
    g = (np.arange(S) + .5) / S * 2 - 1; U, V = np.meshgrid(g, g); d = octdir(U, V); n = smooth(noise(S, 8, 3), 6); a = np.arctan2(d[..., 1], d[..., 0])
    if name == 'tomato':
        R = lambda d: np.array([1, 1, .8]) * d * (1 - .16 * np.exp(-((1 - d[:, 2:]) / .045)))* (1 + .02 * np.cos(np.arctan2(d[:, 1], d[:, 0])[:, None] * 5)); c = lerp(hexc(0xc42a1a), hexc(0xd8481e), (d[..., 2] - .1 + (n - .5) * 1.6)); c = c * (.9 + .25 * n)[..., None]; c = lerp(c, hexc(0xd8802c), (d[..., 2] - .86) * 5); r = np.arccos(np.clip(d[..., 2], -1, 1)); star = r < .12 + .42 * np.maximum(0, np.cos(a * 2.5 + n * 2)) ** 3; return R, np.where(star[..., None], lerp(hexc(0x3c6a28), hexc(0x6a9440), n * 1.6 - .3), c)
    if name == 'corn':    # in its husk, the long way is x
        x = d[..., 0]; b = np.arctan2(d[..., 2], d[..., 1]); s = np.sin(b * 26 + np.sin(b * 7) * 3 + x * 2) * .5 + .5; c = lerp(hexc(0x6e9a3c), hexc(0xa9c468), s * .7 + n * .5 - .2); c = lerp(c, hexc(0xd8d8a0), (x - .75) * 5); c = lerp(c, hexc(0x8a6a3a), (-x - .965) * 40); return lambda d: np.concatenate([d[:, :1], d[:, 1:2] * .26 * (1 - .25 * d[:, :1]), d[:, 2:] * .24 * (1 - .25 * d[:, :1])], 1), c
    if name == 'jujube':  # dried red dates: long, dark, full of wrinkles
        w = np.abs(smooth(noise(S, 14, 21), 2) - .5) * 9; c = lerp(hexc(0xb8442c), hexc(0x6a140e), w); c = lerp(c, hexc(0x3a1008), (np.abs(d[..., 0]) - .97) * 40); return lambda d: d * np.array([1, .66, .62]) * (1 + .05 * np.sin(np.arctan2(d[:, 2], d[:, 1])[:, None] * 5)), c
    if name == 'shiitake':  # dried mushrooms: brown caps with light cracks, pale gills below
        w = np.abs(smooth(noise(S, 7, 33), 2) - .5) * 14; c = lerp(hexc(0xd2b68c), hexc(0x5e3e26), w); c = lerp(c, hexc(0x4a2e1c), (.35 - d[..., 2]) * 2); g_ = np.abs(np.sin(a * 24)); c = np.where((d[..., 2] < -.05)[..., None], lerp(hexc(0x7a5832), hexc(0xb08c5c), g_), c); return lambda d: np.concatenate([d[:, :2] * (1 + .06 * np.sin(np.arctan2(d[:, 1], d[:, 0])[:, None] * 3)), np.where(d[:, 2:] > 0, d[:, 2:] * .5, d[:, 2:] * .12 + .02 * 0)], 1), c
def make(name):
    """Mesh (points, normals, uv 0..1, triangles) and skin of one fruit; a heavy version to fall against each other is not needed: hulls do."""
    path, obj, size, how, k, *_ , tone = F[name]; tex = None
    if how == 'x': return leaves(name, size)
    if path in OWN:
        R, tex = own(path); uv, T = octmesh(k); P = R(octdir(uv[:, 0], uv[:, 1])); tex = tex.reshape(tex.shape[0] // 2, 2, tex.shape[1] // 2, 2, 3).mean((1, 3))
    else:
        v, t, tuv, img = source(path, obj); c = (v.min(0) + v.max(0)) / 2; v = v - c; ext = np.ptp(v, axis=0); v = v * (size / ext.max()); ext = np.ptp(v, axis=0); ax = int(ext.argmax())
        if name not in ('pineapple', 'broccoli', 'pumpkin', 'banana', 'pepper', 'onion') and ext.max() > 1.12 * np.median(ext) and ax != 0: v = v[:, [ax, (ax + 1) % 3, (ax + 2) % 3]]      # the long way is x
        bv = BVHTree.FromPolygons([Vector(p) for p in v], t.tolist())
        if how == 'o':
            def shell(D, col):
                P, C = np.zeros((len(D), 3)), np.zeros((len(D), 3))
                for i, d in enumerate(D):
                    o = Vector(d) * size * 2; h, _, f, _ = bv.ray_cast(o, -Vector(d))
                    if h is None: h = Vector(d) * size * .2; f = 0
                    P[i] = h
                    if col: a, b, e = v[t[f]]; w = np.linalg.lstsq(np.stack([a, b, e], 1), np.array(h), rcond=None)[0] if abs(np.linalg.det(np.stack([a, b, e], 1))) > 1e-14 else np.ones(3) / 3; C[i] = np.clip(w, 0, 1) @ tuv[f]  if False else 0; C[i, :2] = np.clip(w, 0, 1) @ tuv[f]
                return P, C
            long = np.median(ext) < .5 * ext.max(); wide = lambda d: (lambda q: q / np.linalg.norm(q, axis=1, keepdims=True))(d * ext / ext.max() * (1 + (d[:, :1] ** 2 * 1.3 if long else 0) * np.array([[0, 1, 1]]))); uv, T = octmesh(k); P, _ = shell(wide(octdir(uv[:, 0], uv[:, 1])), False); S = CELL; g = (np.arange(S) + .5) / S * 2 - 1; U, V = np.meshgrid(g, g); D = wide(octdir(U.ravel(), V.ravel())); _, C = shell(D, True); tex = np.zeros((S * S, 3))
            for a, b in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)): tex += sample(img, C[:, :2] + np.array([a, b]) * 3 / img.shape[0]) / 4
            tex = tex.reshape(S, S, 3)
        else:
            m = bpy.data.meshes.new('d'); m.from_pydata(v.tolist(), [], t.tolist()); l = m.uv_layers.new(); l.data.foreach_set('uv', tuv.reshape(-1).tolist()); o = bpy.data.objects.new('d', m); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=size * .0008); bpy.ops.object.mode_set(mode='OBJECT'); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, k / len(t)); bpy.ops.object.modifier_apply(modifier='d'); m = o.data; m.calc_loop_triangles(); print(name, 'thinned', len(m.loop_triangles))
            key, P, uv, T = {}, [], [], []
            for q in m.loop_triangles:
                r = []
                for vi, li in zip(q.vertices, q.loops):
                    a = m.uv_layers[0].data[li].uv; kk = (vi, round(a[0], 4), round(a[1], 4))
                    if kk not in key: key[kk] = len(P); P.append(tuple(m.vertices[vi].co)); uv.append((a[0] * 2 - 1, a[1] * 2 - 1))
                    r.append(key[kk])
                T.append(r)
            P, uv, T = np.array(P), np.array(uv), np.array(T); lo, hi = uv.min(0), uv.max(0)      # only the part of the picture that is used
            S = CELL; g = (np.arange(S) + .5) / S; U, V = np.meshgrid(g, g); q = np.stack([U.ravel(), V.ravel()], 1) * (hi - lo) + lo; r = (hi - lo) / S / 2; tex = sum(sample(img, (q + 1) / 2 + r * np.array(s)) for s in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25))) / 4; tex = tex.reshape(S, S, 3); uv = (uv - lo) / (hi - lo) * 2 - 1
    if path in OWN: P = P / np.ptp(P, axis=0).max() * size
    e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]; fn = np.cross(e1, e2)
    if how == 'o' and (fn * P[T].mean(1)).sum() < 0: T = T[:, ::-1]; fn = -fn
    key = {}; ids = np.array([key.setdefault(tuple(np.round(p, 5)), len(key)) for p in P]); N = np.zeros((len(key), 3)); [np.add.at(N, ids[T[:, i]], fn) for i in range(3)]; N = N[ids]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    if tone == 'green': l = tex @ np.array([.5, .35, .15]); h = tex.max(-1); red = (tex[..., 0] - tex[..., 1]) > .12; tex = np.where(red[..., None], lerp(hexc(0x14280e), hexc(0x5c8a34), (h - .15) * 1.25), tex)
    elif tone == 'orange': l = tex.mean(-1); l = (l - np.percentile(l, 4)) / (np.percentile(l, 97) - np.percentile(l, 4)); tex = lerp(lerp(hexc(0xe06a0a), hexc(0xffa226), l * 1.05), tex, np.full(l.shape, .06)) * np.where((tex.min(-1) > tex.max(-1) * .62)[..., None], .75, 1)
    elif tone is not None: tex = tex * np.array(tone)
    return P, N, (uv + 1) / 2, T, np.clip(tex, 0, 1)
def leaves(name, size):
    """A cactus paddle, thick and flat; a head of bok choy: stalks round a middle that open into leaves."""
    S = CELL; g = (np.arange(S) + .5) / S; U, V = np.meshgrid(g, g); n = smooth(noise(S, 10, 5), 3)
    if name == 'nopal':
        m = 14; a = np.linspace(0, 2 * np.pi, m, endpoint=False); ring = np.stack([np.cos(a) * .5, np.sin(a) * .29 * (1 + .22 * np.cos(a))], 1) * size; P, uv = [], []
        for s in (1, -1): P += [(x * .62, y * .62, s * .009) for x, y in ring] + [(x, y, s * .002) for x, y in ring] + [(0, 0, s * .011)]; uv += [(.5 + x / size * .62 * .94, .5 + y / size * .62 * .94) for x, y in ring] + [(.5 + x / size * .94, .5 + y / size * .94) for x, y in ring] + [(.5, .5)]
        T = []
        for s, o in ((1, 0), (-1, 2 * m + 1)):
            for i in range(m): j = (i + 1) % m; q = [(o + 2 * m, o + i, o + j), (o + i, o + m + i, o + m + j), (o + i, o + m + j, o + j)]; T += q if s > 0 else [t[::-1] for t in q]
        c = lerp(hexc(0x3f7030), hexc(0x76a04a), n * 1.4 - .2 + (V - .5) * .3); x, y = U * 9 + (np.floor(V * 9) % 2) * .5, V * 9; dot = np.hypot(x % 1 - .5, y % 1 - .5); c = np.where((dot < .13)[..., None], hexc(0x2a4a20), np.where((dot < .19)[..., None], c * 1.18, c)); e = np.hypot((U - .5) / .47, (V - .5) / .3); c = lerp(c, hexc(0x9ab860), (e - .86) * 6)
    else:
        P, uv, T = [], [], []; q = 7
        for i in range(q):
            a = i / q * 2 * np.pi + (i % 2) * .2; r0 = .012 + .01 * (i % 2); w = [.016, .024, .024, .05, .062, .012]; z = [0, .05, .1, .145, .2, .22]; r = [r0, r0 + .016, r0 + .014, r0 + .024, r0 + .04, r0 + .056]; b = len(P); ca, sa = np.cos(a), np.sin(a)
            for k in range(6):
                for s in (-1, 0, 1): rr = r[k] - (.010 if s else 0) * (1 if k < 3 else -.9); P.append((z[k] - .11, ca * rr - sa * w[k] * s, sa * rr + ca * w[k] * s)); uv.append((.04 + .92 * z[k] / .22, .5 + s * w[k] / .062 * .46))
            for k in range(5):
                for s in (0, 1): o = b + k * 3 + s; T += [(o, o + 3, o + 4), (o, o + 4, o + 1)]
        c = lerp(hexc(0xe2e8d2), hexc(0xb8cc90), (U - .3) * 3 + n * .4 - .2); c = lerp(c, lerp(hexc(0x2f6a2a), hexc(0x4f8c3a), n * 1.5 - .3), (U - .52 + np.abs(V - .5) * .5) * 9); vein = np.minimum(np.abs(V - .5) * 40, np.abs(np.sin((U * 1.1 - np.abs(V - .5) * .9) * 40)) * 3 + .4); c = lerp(c, hexc(0xb4c890), (1 - vein) * .7 * (U > .5))
    P, uv, T = np.array(P, float), np.array(uv), np.array(T); fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P); [np.add.at(N, T[:, i], fn) for i in range(3)]
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    if name == 'bokchoy': o = P * [0, 1, 1]; o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9); N = N * np.sign((N * o).sum(1, keepdims=True) + 1e-9); T = np.concatenate([T, T[:, ::-1] + len(P)]); P = np.concatenate([P, P - o * .0006]); N = np.concatenate([N, N]); uv = np.concatenate([uv, uv])
    return P, N, uv, T, np.clip(c, 0, 1)
def scene():
    sc = bpy.context.scene
    if sc.rigidbody_world is None: bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.point_cache.frame_end = 260; sc.rigidbody_world.substeps_per_frame = 8; sc.rigidbody_world.solver_iterations = 20; sc.frame_end = 260; return sc
def heap(name, P, T):
    """Lets them fall into a crate that leans forward (the front is -y), and tells where each came to rest."""
    if name == 'bokchoy': P = P * [1, .58, .58]      # leaves give way
    clear(); sc = scene(); size, lay, count, deep = F[name][2], F[name][5], F[name][6], F[name][7]; sc.gravity = Vector((0, -9.81 * math.sin(.08), -9.81 * math.cos(.08))); objs = []; ext = np.ptp(P, axis=0)
    def solid(x0, x1, y0, y1, z0, z1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); o = bpy.context.object; o.scale = (x1 - x0, y1 - y0, z1 - z0); bpy.ops.object.transform_apply(location=False, rotation=False); bpy.ops.rigidbody.object_add(type='PASSIVE'); o.rigid_body.collision_shape = 'BOX'; o.rigid_body.friction = .7; o.rigid_body.restitution = 0; o.rigid_body.use_margin = True; o.rigid_body.collision_margin = .0008
    b = RIM - deep; a = .1; solid(-CW / 2 - a, CW / 2 + a, -CD / 2 - a, CD / 2 + a, b - .1, b); solid(-CW / 2 - a, -CW / 2, -CD / 2 - a, CD / 2 + a, b - .1, 1.4); solid(CW / 2, CW / 2 + a, -CD / 2 - a, CD / 2 + a, b - .1, 1.4); solid(-CW / 2 - a, CW / 2 + a, -CD / 2 - a, -CD / 2, b - .1, 1.4); solid(-CW / 2 - a, CW / 2 + a, CD / 2, CD / 2 + a, b - .1, 1.4)
    me = bpy.data.meshes.new('f'); me.from_pydata(P.tolist(), [], T.tolist()); r = rng; sx, sy, sz = ext * 1.04; nx = max(1, int(CW / sx)); 
    if lay in ('toss',): s = float(np.median(ext)) * 1.12; s = max(s, ext.max() * .8); nx, ny = max(1, int(CW / s)), max(1, int(CD / s)); sx = sy = s; sz = s
    elif lay == 'stack': nx, ny = max(1, int(CW / ext[0])), max(1, int(CD / sy))
    elif lay in ('stand', 'heads'): nx, ny = max(1, int(CW / sx)), max(1, int(CD / sy))
    elif lay == 'hands': nx, ny = 3, 1; sy = .3
    else: ny = max(1, int(CD / sy))
    if name == 'watermelon': nx, ny = 1, 2
    if name == 'pumpkin': nx, ny = 1, 1; sx = .3
    if name == 'papaya': nx, ny = 1, 3; sx, sy = sy, sx; nx, ny = 3, 1
    for i in range(count):
        l, q = divmod(i, nx * ny); jx, jy = q % nx, q // nx; odd = l % 2; x, y = (jx - (nx - 1) / 2) * CW / nx, (jy - (ny - 1) / 2) * CD / ny
        if odd and lay in ('rows', 'toss'): x += sx * .5 * (1 if x < 0 else -1) * .9; y += sy * .5 * (1 if y < 0 else -1) * .6
        o = bpy.data.objects.new(f'f{i}', me); sc.collection.objects.link(o); k = r.uniform(.9, 1.07); o.scale = (k, k, k); z = b + sz * (.6 + l * 1.12) + (.02 * jx if lay != 'rows' else 0)
        e = Euler((r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0, 6.3))) if lay == 'toss' else Euler((r.uniform(-.5, .5), r.uniform(-.12, .12), r.uniform(-.2, .2) + (math.pi if r.random() < .5 else 0)))
        if lay == 'rows': e = Euler((r.uniform(-.7, .7), r.uniform(-.25, .25), r.uniform(-.25, .25) + (math.pi / 2 if name == 'papaya' else 0)))
        if lay == 'stand': e = Euler((r.uniform(-.1, .1), r.uniform(-.1, .1), r.uniform(0, 6.3)))
        if lay == 'heads': e = Euler((-.25 + r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6.3)))
        if lay == 'hands': e = Euler((-1.2 + r.uniform(-.1, .1), 0, r.uniform(-.12, .12))); z = b + .1 + l * .09; y = .04 - l * .03; x = (jx - 1) * .155 + odd * .03
        o.location = (np.clip(x, -CW / 2 + sx * .5, CW / 2 - sx * .5) + r.uniform(-1, 1) * .002, np.clip(y, -CD / 2 + sy * .5, CD / 2 - sy * .5) + r.uniform(-1, 1) * .002, z); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = e.to_quaternion(); objs.append(o)
    for o in objs: bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_add(type='ACTIVE'); b_ = o.rigid_body; b_.collision_shape = 'CONVEX_HULL'; b_.mass = .15; b_.friction = .75; b_.restitution = 0; b_.linear_damping = .25; b_.angular_damping = .5; b_.use_margin = True; b_.collision_margin = .0006
    for f in range(1, 200 if lay != 'toss' else 230): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); R = [(o.evaluated_get(dg).matrix_world.copy()) for o in objs]; return [m for m in R if abs(m.translation.x) < CW and abs(m.translation.y) < CD and m.translation.z < .75]
def shade(name, P, N, T, H):
    """How much sky every corner of every fruit sees, among its neighbours and the walls of the crate. Those nobody can see are thrown away."""
    V = [np.c_[P, np.ones(len(P))] @ np.array(m).T[:, :3] for m in H]; tr = [T + i * len(P) for i in range(len(V))]; box = []; b = RIM - F[name][7]; X, Y = CW / 2, CD / 2
    A = np.concatenate(V + [np.array([(-X, -Y, b), (X, -Y, b), (X, Y, b), (-X, Y, b), (-X, -Y, RIM), (X, -Y, RIM), (X, Y, RIM + .03), (-X, Y, RIM + .03)])]); o = len(P) * len(V); B = [(0, 1, 2), (0, 2, 3), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]; bv = BVHTree.FromPolygons([Vector(p) for p in A], np.concatenate(tr + [np.array(B) + o]).tolist())
    q = np.random.default_rng(1).normal(size=(40, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); out = []
    for v, m in zip(V, H):
        n = N @ np.array(m.to_3x3().normalized()).T; ao = np.zeros(len(P))
        for i, (p, k) in enumerate(zip(v, n)):
            d = q + k * 1.02; d /= np.linalg.norm(d, axis=1, keepdims=True); up = d[:, 2] > -.35; hit = sum(1 for e in d[up] if bv.ray_cast(Vector(p + k * .0012 + e * .0006), Vector(e), .5)[0] is None); ao[i] = hit / len(d)
        out.append(ao)
    return np.array(out)
def picture(name, P, N, uv, T, tex, H, file):
    """The heap as one picture, lit evenly from everywhere, looked at from the street: 40 degrees above the pavement, square on."""
    clear(); sc = bpy.context.scene; S = tex.shape[0]; im = bpy.data.images.new('t', S, S); im.colorspace_settings.name = 'sRGB'; px = np.ones((S, S, 4), np.float32); px[..., :3] = tex; im.pixels.foreach_set(px.ravel()); mt = bpy.data.materials.new('m'); mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']; t = mt.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; mt.node_tree.links.new(b.inputs['Base Color'], t.outputs[0]); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
    me = bpy.data.meshes.new('f'); me.from_pydata(P.tolist(), [], T.tolist()); l = me.uv_layers.new(); l.data.foreach_set('uv', uv[T].reshape(-1).tolist()); me.materials.append(mt); me.shade_smooth()
    for m in H: o = bpy.data.objects.new('f', me); sc.collection.objects.link(o); o.matrix_world = m
    bk = bpy.data.materials.new('b'); bk.use_nodes = True; bk.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.05, .035, .025, 1)
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, RIM - F[name][7])); bpy.context.object.data.materials.append(bk)
    w = bpy.data.worlds.get('w') or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = CW; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); d = Vector((0, -math.cos(VIEW), math.sin(VIEW))); co.location = Vector((0, 0, RIM)) + d * 2; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x = 256; sc.render.resolution_y = 216; sc.view_settings.view_transform = 'Standard'; sc.render.filepath = file; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
VIEW = .3 + math.radians(40)         # the crate itself leans by .3
def roof(P, T, H):
    """Heights of the heap's top on a grid of 6 x 5, for the version seen from further off."""
    V = np.concatenate([np.c_[P, np.ones(len(P))] @ np.array(m).T[:, :3] for m in H]); bv = BVHTree.FromPolygons([Vector(p) for p in V], np.concatenate([T + i * len(P) for i in range(len(H))]).tolist()); g = np.zeros((5, 6)); s = np.linspace(-.018, .018, 3)
    for j in range(5):
        for i in range(6): x, y = (i / 5 - .5) * CW * .985, (j / 4 - .5) * CD * .985; h = [(lambda r: r[0].z if r[0] else 0)(bv.ray_cast(Vector((np.clip(x + a, -CW / 2 + .012, CW / 2 - .012), np.clip(y + c, -CD / 2 + .012, CD / 2 - .012), 1.5)), Vector((0, 0, -1)))) for a in s for c in s]; g[j, i] = max(np.percentile(h, 65), RIM - .05)
    return g
if __name__ == '__main__':
    try: p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(x, 'use', True) for x in p.devices]; bpy.context.scene.cycles.device = 'GPU'
    except Exception as e: print(e)
    A, J = {}, {}; done = os.path.join(W, 'fruit.npz')
    if ONLY and os.path.exists(done): A = dict(np.load(done)); J = json.load(open(os.path.join(W, 'fruit.json')))
    for name in F:
        if ONLY and name not in ONLY: continue
        P, N, uv, T, tex = make(name); S = tex.shape[0]; H = heap(name, P, T); ao = shade(name, P, N, T, H); see = np.array([a.max() > .1 and np.mean(a) > .02 for a in ao], bool); picture(name, P, N, uv, T, tex, H, os.path.join(W, f'heap_{name}.png')); g = roof(P, T, H); H = [h for h, s in zip(H, see) if s]; ao = ao[see]
        im = bpy.data.images.new('s', S, S); px = np.ones((S, S, 4), np.float32); px[..., :3] = tex; im.pixels.foreach_set(px.ravel()); im.filepath_raw = os.path.join(W, f'skin_{name}.png'); im.file_format = 'PNG'; im.save()
        A |= {f'{name}_p': P, f'{name}_n': N, f'{name}_uv': uv, f'{name}_t': T, f'{name}_ao': ao, f'{name}_at': np.array([[*h.translation, *h.to_quaternion(), h.to_scale()[0]] for h in H]), f'{name}_top': g}; J[name] = dict(tris=len(T), verts=len(P), seen=len(H), of=len(see)); print('FRUIT', name, J[name], flush=True)
        np.savez_compressed(done, **A); json.dump(J, open(os.path.join(W, 'fruit.json'), 'w'))
