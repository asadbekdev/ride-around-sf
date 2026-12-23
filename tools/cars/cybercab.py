"""The Tesla Cybercab as it drives in San Francisco since 2026: gold, two seats, two doors that swing up. own.cyber() asks for it.
Measured from ten photos at once (raw/ref/cybercab; shots/two/cyber/fit.py finds the cameras, picks.py the lines). The skin is a cage whose rounded surface passes through the measured points; panels, glass and lamps are cut into it, black skirts, wheels, door, jambs and cabin are built round it.
Axes: x left, y up, z forward, metres."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import own
from own import NAMES
K = NAMES.index
AX, REAR, RF, RR = 1.456, -1.262, .3575, .4015      # axles, radii of the tyres
FA = [(1.033, .20), (1.033, .296), (1.052, .431), (1.108, .558), (1.206, .664), (1.333, .738), (1.476, .762), (1.612, .737), (1.739, .660), (1.823, .555), (1.869, .470), (1.893, .287), (1.893, .20)]      # front wheel arch (z, y), rear one
RA = [(-1.712, .20), (-1.712, .487), (-1.675, .572), (-1.601, .679), (-1.515, .757), (-1.386, .819), (-1.258, .837), (-1.130, .816), (-1.002, .746), (-.888, .618), (-.831, .505), (-.811, .371), (-.811, .20)]
FA, RA = ([A[0], *[tuple(map(float, q)) for q in own.curve(A[1:-1], 2)], A[-1]] for A in (FA, RA))
BELT = [(-1.074, 1.187), (-1.050, 1.166), (-1.000, 1.137), (-.929, 1.111), (-.786, 1.083), (-.643, 1.059), (-.492, 1.043), (-.372, 1.033), (-.144, 1.010), (.083, .987), (.371, .962), (.654, .939), (.796, .926), (.950, .908)]      # lower and upper edge of the side windows
HEAD = [(-1.074, 1.187), (-.943, 1.221), (-.818, 1.247), (-.670, 1.279), (-.484, 1.311), (-.298, 1.331), (-.083, 1.341), (.074, 1.343), (.221, 1.329), (.364, 1.294), (.506, 1.235), (.648, 1.154), (.791, 1.058), (.876, .988), (.950, .908)]
# ------------------------------------------------------------------ the skin
LINES = [      # from the sill over the side to the middle of the roof: (z, half width, height)
    [(-2.005, .687, .505), (-1.85, .748, .492), (-1.711, .792, .478), (-1.26, .800, .42), (-.80, .804, .355), (-.24, .805, .325), (.40, .832, .300), (1.03, .836, .280), (1.46, .850, .265), (1.892, .833, .262)],
    [(-2.012, .680, .605), (-1.85, .746, .575), (-1.711, .794, .555), (-1.26, .812, .50), (-.80, .815, .47), (-.24, .826, .450), (.40, .850, .440), (1.03, .858, .430), (1.46, .870, .43), (1.888, .850, .375)],
    [(-2.033, .665, .725), (-1.85, .737, .70), (-1.711, .782, .690), (-1.26, .816, .74), (-.80, .826, .68), (-.24, .848, .640), (.40, .866, .620), (1.03, .872, .620), (1.46, .8765, .63), (1.882, .862, .490)],
    [(-2.055, .642, .914), (-1.961, .676, .926), (-1.825, .697, .937), (-1.676, .712, .945), (-1.533, .728, .950), (-1.378, .743, .951), (-1.215, .756, .950), (-1.05, .769, .947), (-.885, .785, .941), (-.714, .802, .933), (-.446, .830, .917), (-.21, .842, .900), (.09, .850, .870), (.23, .852, .850), (.445, .856, .822), (.75, .859, .800), (1.04, .863, .790), (1.25, .866, .795), (1.46, .866, .790), (1.66, .858, .725), (1.874, .834, .592)],
    [(-2.055, .642, .914), (-1.85, .625, .965), (-1.6, .630, .998), (-1.35, .642, 1.026), (-1.076, .660, 1.062), (-.93, .675, 1.080), (-.79, .690, 1.084), (-.631, .719, 1.057), (-.492, .734, 1.043), (-.144, .753, 1.010), (.40, .776, .960), (.956, .800, .906), (1.04, .812, .888), (1.25, .824, .864), (1.46, .822, .833), (1.66, .812, .775), (1.866, .806, .661)],
    [(-2.055, .642, .914), (-1.961, .601, .954), (-1.841, .565, .992), (-1.664, .546, 1.044), (-1.503, .547, 1.087), (-1.349, .556, 1.124), (-1.194, .568, 1.162), (-1.076, .578, 1.187), (-.943, .588, 1.221), (-.81, .598, 1.248), (-.484, .612, 1.311), (-.298, .617, 1.331), (-.083, .620, 1.341), (.074, .622, 1.343), (.221, .626, 1.329), (.364, .640, 1.294), (.506, .664, 1.235), (.648, .698, 1.154), (.791, .740, 1.058), (.876, .766, .988), (.952, .783, .940), (1.06, .790, .900), (1.25, .790, .880), (1.46, .777, .853), (1.66, .756, .803), (1.84, .735, .728), (1.985, .700, .634)],
    [(-2.105, .500, .9105), (-1.95, .472, .972), (-1.84, .455, 1.007), (-1.6, .450, 1.085), (-1.35, .460, 1.166), (-1.076, .490, 1.237), (-.81, .522, 1.297), (-.47, .530, 1.343), (-.126, .536, 1.363), (.05, .546, 1.364), (.2, .564, 1.356), (.343, .588, 1.338), (.47, .611, 1.288), (.60, .640, 1.224), (.75, .675, 1.143), (.88, .707, 1.065), (.99, .735, .991), (1.118, .765, .885), (1.25, .752, .879), (1.42, .732, .865), (1.607, .703, .836), (1.79, .656, .778), (1.95, .612, .708), (2.118, .541, .603)],
    [(-2.138, .360, .908), (-2.0, .342, .961), (-1.84, .330, 1.015), (-1.6, .330, 1.098), (-1.35, .340, 1.182), (-1.076, .360, 1.262), (-.81, .380, 1.319), (-.47, .384, 1.368), (-.126, .388, 1.388), (.05, .392, 1.386), (.2, .398, 1.370), (.355, .405, 1.341), (.47, .411, 1.289), (.75, .425, 1.150), (.99, .438, 1.012), (1.185, .450, .899), (1.31, .510, .901), (1.46, .540, .897), (1.62, .543, .868), (1.79, .530, .806), (1.95, .505, .727), (2.06, .460, .667), (2.177, .380, .603)],
    [(-2.160, .190, .9065), (-2.0, .192, .966), (-1.84, .194, 1.021), (-1.6, .196, 1.105), (-1.35, .198, 1.191), (-1.076, .200, 1.274), (-.81, .200, 1.335), (-.47, .200, 1.387), (-.126, .200, 1.406), (.05, .200, 1.402), (.2, .200, 1.382), (.362, .200, 1.342), (.47, .203, 1.290), (.75, .210, 1.152), (.99, .218, 1.017), (1.210, .226, .898), (1.35, .250, .889), (1.5, .260, .870), (1.66, .262, .833), (1.83, .256, .772), (1.98, .245, .706), (2.09, .225, .652), (2.206, .200, .604)],
    [(-2.166, 0, .906), (-2.0, 0, .964), (-1.84, 0, 1.019), (-1.6, 0, 1.102), (-1.35, 0, 1.186), (-1.076, 0, 1.268), (-.81, 0, 1.328), (-.47, 0, 1.379), (-.126, 0, 1.397), (.05, 0, 1.393), (.2, 0, 1.374), (.365, 0, 1.341), (.47, 0, 1.290), (.75, 0, 1.152), (.99, 0, 1.019), (1.217, 0, .898), (1.36, 0, .884), (1.5, 0, .864), (1.66, 0, .827), (1.83, 0, .768), (1.98, 0, .703), (2.09, 0, .650), (2.212, 0, .604)]]
#        side lines 0..4   L5     L6     L7     L8     L9 : where each ring crosses each line
RINGS = [(None, 9), (1.66, 1.66, 1.79, 1.84, 1.85, 1.86), (1.46, 1.46, 1.55, 1.58, 1.60, 1.61), (1.25, 1.25, 1.29, 1.35, 1.38, 1.39), (1.04, 1.04, 1.118, 1.185, 1.210, 1.217), (.90, .876, .97, 1.02, 1.03, 1.035), (.72, .70, .75, .77, .78, .78), (.52, .506, .54, .55, .55, .55), (.33, .32, .343, .355, .362, .365), (.12, .12, .16, .16, .16, .16), (-.13, -.13, -.13, -.13, -.13, -.13), (-.446, -.45, -.45, -.45, -.45, -.45), (-.72, -.72, -.72, -.72, -.72, -.72), (-.92, -.92, -.92, -.92, -.92, -.92), (-1.10, -1.10, -1.10, -1.10, -1.10, -1.10), (-1.32, -1.32, -1.32, -1.32, -1.32, -1.32), (-1.56, -1.56, -1.56, -1.56, -1.56, -1.56), (-1.78, -1.78, -1.79, -1.79, -1.79, -1.79), (-1.93, -1.93, -1.96, -1.98, -1.99, -1.99), (None, 0)]
FRONT = [[(.735, .262, 2.045), (.620, .262, 2.105), (.420, .262, 2.140), (.210, .262, 2.158), (0, .262, 2.163)],      # nose: rows from below, columns under the lines 5..9
         [(.752, .365, 2.030), (.625, .365, 2.112), (.422, .365, 2.158), (.212, .365, 2.182), (0, .365, 2.188)],
         [(.748, .480, 2.012), (.605, .480, 2.110), (.415, .480, 2.168), (.210, .480, 2.196), (0, .480, 2.203)],
         [(.717, .572, 1.998), (.560, .558, 2.121), (.392, .564, 2.180), (.203, .570, 2.209), (0, .571, 2.215)]]
BACK = [[(.530, .507, -2.088), (.375, .508, -2.126), (.196, .508, -2.150), (0, .508, -2.156)],      # tail: under the lines 6..9
        [(.525, .605, -2.094), (.372, .605, -2.133), (.194, .605, -2.158), (0, .605, -2.164)],
        [(.515, .727, -2.102), (.367, .728, -2.139), (.192, .728, -2.163), (0, .728, -2.169)]]
def along(line, z):
    """Point of a line at z: a smooth curve through its points that does not swing over (Fritsch-Carlson)."""
    p = np.array(line, float); x = p[:, 0]; h = np.diff(x); out = []
    for k in (1, 2):
        y = p[:, k]; d = np.diff(y) / h; m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
        for i in range(1, len(x) - 1):
            if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
        i = int(np.clip(np.searchsorted(x, z) - 1, 0, len(h) - 1)); t = (z - x[i]) / h[i]; out.append((2 * t ** 3 - 3 * t * t + 1) * y[i] + (t ** 3 - 2 * t * t + t) * h[i] * m[i] + (3 * t * t - 2 * t ** 3) * y[i + 1] + (t ** 3 - t * t) * h[i] * m[i + 1])
    return out[0], out[1], z
def rounded_through(V, Q, creases, n=14):
    """Moves a cage until its rounded surface passes through the points it was given."""
    goal = np.array(V, float); cage = goal.copy()
    for k in range(n):
        me = bpy.data.meshes.new('t'); me.from_pydata(cage.tolist(), [], [tuple(q) for q in Q]); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); me.update(); a = me.attributes.new('crease_edge', 'FLOAT', 'EDGE'); find = {tuple(sorted(e.vertices)): e.index for e in me.edges}
        for i, j, w in creases: a.data[find[tuple(sorted((i, j)))]].value = w
        m = o.modifiers.new('mirror', 'MIRROR'); m.use_axis = (True, False, False); m.use_clip = True; m.merge_threshold = 1e-4; m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 1; bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); now = np.array([v.co[:] for v in ev.vertices[:len(cage)]]); bpy.data.objects.remove(o); off = goal - now
        if k == n - 1: print('  cage: furthest from its point', round(float(np.abs(off).max()) * 1000, 2), 'mm'); break
        off[np.abs(goal[:, 0]) < 1e-6, 0] = 0; cage += off * .9
    return cage
def skin(levels=3):
    V, id_ = [], {}
    def v(p):
        k = tuple(np.round(p, 4)); id_.setdefault(k, len(V)) == len(V) and V.append(tuple(map(float, p))); return id_[k]
    G = []
    for r in RINGS:
        if r[0] is None: G.append([v((x, y, z)) for z, x, y in (l[-1] if r[1] else l[0] for l in LINES)])
        else: G.append([v(along(LINES[i], r[0] if i < 5 else r[i - 4])) for i in range(10)])
    Q = []; face = lambda *q: (lambda u: Q.append(u) if len(u) > 2 else None)([a for i, a in enumerate(q) if a != q[i - 1]])
    for a, b in zip(G, G[1:]):
        for i in range(9): face(a[i], b[i], b[i + 1], a[i + 1])
    F = [[G[0][i]] + [v(p) for p in FRONT[i]] for i in range(4)] + [G[0][4:]]; B = [[G[-1][i]] + [v(p) for p in BACK[i]] for i in range(3)] + [G[-1][5:]]
    for i in range(4):
        for j in range(5): face(F[i + 1][j], F[i + 1][j + 1], F[i][j + 1], F[i][j])
    for i in range(3):
        for j in range(4): face(B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j])
    C = []; run = lambda ids, w: [C.append((a, b, w if isinstance(w, (int, float)) else w[k])) for k, (a, b) in enumerate(zip(ids, ids[1:])) if a != b]
    n = len(G); run([G[k][3] for k in range(n - 1, 6, -1)], [1, 1, 1, 1, 1, 1, .97, .9, .8, .62, .45, .3]); run(B[3], 1); run([B[i][0] for i in range(4)], 1); run(F[4], 1); run(G[4][6:], .9); run(F[3], .55); run([G[k][7] for k in (4, 3, 2, 1)], [.7, .6, .42])
    return own.Skin(rounded_through(V, Q, C), Q, C, levels)
# ------------------------------------------------------------------ helpers
import itertools, json, struct, subprocess
import cyber_spec
from cyber_spec import CELLS, WORD
from own import cushion, curve, lathe, mesh, tube
R = os.path.join(H, '..', '..'); DOOR, SOMEONE = 'door', 'chance'; J = json.load(open(f'{R}/src/features/cars/cabs/cyber.json')); unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
import waymo; from waymo import quads, outline, inset, dense, mirror      # (tools only; nothing of the other car)
class Look(waymo.Look):
    def at(s, view, a, b):
        """As in waymo, but does not slip through the seam in the middle or past an edge."""
        for d, e in ((0, 0), (2e-4, 1e-4), (-3e-4, 2e-4), (1e-3, -1e-3), (-2e-3, -3e-3), (0, -6e-3)):
            r = s.ray(*s.VIEW[view](a + d, b + e))
            if r is not None: p, n = r; k = {'left': 2, 'right': 2}.get(view, 0); p[k] = a; return p, n
        raise ValueError((view, a, b))
def cell(name, nx, ny, part=(0, 0, 1, 1)):
    x, y, w, h = CELLS[name]; a, b = np.meshgrid(np.linspace(part[0], part[2], nx + 1), np.linspace(part[1], part[3], ny + 1)); return np.stack([(x + .5 + a * (w - 1)) / 4096, (y + .5 + b * (h - 1)) / 2048], 2)
def patch(on, view, box, name, mat, nx=6, ny=3, off=.0016):
    """A picture laid on a surface. box: left, top, right, bottom as somebody standing on that side sees it."""
    G = [[on.at(view, a, b) for a in np.linspace(box[0], box[2], nx + 1)] for b in np.linspace(box[1], box[3], ny + 1)]; return quads([[p + n * off for p, n in r] for r in G], [[n for _, n in r] for r in G], mat, uv=cell(name, nx, ny))
def flat(c, u, v, mat, name=None):
    """A plate round c, u to its right and v upwards as one reads it."""
    c, u, v = (np.array(q, float) for q in (c, u, v)); n = unit(np.cross(u, v)); return quads([[c - u + v, c + u + v], [c - u - v, c + u - v]], [[n, n], [n, n]], mat, uv=None if name is None else cell(name, 1, 1))
def thin(groups):
    """waymo.thin with files of its own, for two cars may be built at the same time."""
    h = json.dumps([dict(n=len(P), **o) for P, N, o in groups]).encode(); h += b' ' * (-len(h) % 4); a, b = f'{R}/raw/cars/_cyber.in', f'{R}/raw/cars/_cyber.out'
    with open(a, 'wb') as f: f.write(struct.pack('<I', len(h)) + h); [f.write(P.astype('<f4').tobytes() + N.astype('<f4').tobytes()) for P, N, _ in groups]
    subprocess.run(['node', f'{H}/thin.mjs', a, b], check=True); d = open(b, 'rb').read(); l = struct.unpack('<I', d[:4])[0]; o = 4 + l; out = []
    for n in json.loads(d[4:o]): P = np.frombuffer(d, '<f4', n * 9, o).reshape(-1, 3, 3).astype(float); N = np.frombuffer(d, '<f4', n * 9, o + n * 36).reshape(-1, 3, 3).astype(float); o += n * 72; out.append((P, N))
    os.remove(a); os.remove(b); return out
def strips(s, view, low, high, mat, only=None, least=.12, tag=None):
    """Cuts what lies between two lines (a, b) that both run along a into the skin; they may be bent as they like."""
    lo, hi = np.array(low, float), np.array(high, float); a = sorted({*np.round(lo[:, 0], 5), *np.round(hi[:, 0], 5)}); a = [q for q in a if max(lo[:, 0].min(), hi[:, 0].min()) - 1e-5 <= q <= min(lo[:, 0].max(), hi[:, 0].max()) + 1e-5]; out = []
    for p, q in zip(a, a[1:]):
        if q - p < 1e-4: continue
        l, h = np.interp([p, q], lo[:, 0], lo[:, 1]), np.interp([p, q], hi[:, 0], hi[:, 1]); c = [(p, l[0]), (q, l[1]), (q, h[1]), (p, h[0])]; c = [x for i, x in enumerate(c) if math.dist(x, c[i - 1]) > 1e-4]
        if len(c) > 2: out += s.cut(view, c, mat, only, least=least)
    return [f for f in out if f.is_valid]
def recess(s, faces, by, mat):
    """As Skin.push, but level: every point goes in by the same way, so that edges stay clean where two panels meet at an angle."""
    faces = [f for f in faces if f.is_valid]; fs = set(faces); bm = s.bm; k = K(mat); new, out = {}, []; rim = [(l.vert, l.link_loop_next.vert) for f in faces for l in f.loops if not all(g in fs for g in l.edge.link_faces) or len(l.edge.link_faces) < 2]; rim = [(a, b) for a, b in rim if not (abs(a.co.x) < 1e-4 and abs(b.co.x) < 1e-4)]
    for v in {v for f in faces for v in f.verts}: n = s.normal(v.co); n.y = 0; new[v] = bm.verts.new(v.co - n.normalized() * by * (1 if v.co.x > 1e-4 else 1)); new[v].co.x = 0 if v.co.x < 1e-4 else new[v].co.x
    for f in faces: g = bm.faces.new([new[v] for v in f.verts]); g.material_index = f.material_index; out.append(g)
    for a, b in rim: bm.faces.new([a, b, new[b], new[a]]).material_index = k
    bmesh.ops.delete(bm, geom=faces, context='FACES'); bm.normal_update(); return out
def slabs(s, front, back, tag):
    """Marks the faces of the skin between two edges that run upwards (z, y): the door."""
    fr, bk = np.array(front, float), np.array(back, float); ys = sorted({*np.round(fr[:, 1], 5), *np.round(bk[:, 1], 5)}); ys = [y for i, y in enumerate(ys) if i == 0 or y - ys[i - 1] > .003]
    for a, b in zip(ys, ys[1:]):
        f, r = np.interp([a, b], fr[:, 1], fr[:, 0]), np.interp([a, b], bk[:, 1], bk[:, 0]); c = [(r[0], a), (f[0], a), (f[1], b), (r[1], b)]; c = [x for i, x in enumerate(c) if math.dist(x, c[i - 1]) > 1e-4]
        for g in s.cut('side', c, None, None, least=-.2): g[tag] = 1
def soup_of(s, tag):
    """own.Skin.soup for half a car, and which triangles belong to the door. Light is rounded over the skin but stops at its sharp edges."""
    F = np.array(s.F); V = np.array([v[:] for v in s.V]); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); u = unit(f); at = [[] for _ in V]; [at[v].append(i) for i, t in enumerate(F) for v in t]; memo = {}
    def corner(i, k):
        if (i, k) not in memo: l = np.array(at[F[i, k]]); memo[i, k] = unit(f[l[u[l] @ u[i] > .968]].sum(0))
        return memo[i, k]
    bm = s.bm.copy(); t = bm.faces.layers.int['door']; bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update(); P, N, M, D = [], [], [], []
    for g in bm.faces:
        if g.calc_area() < 1e-9: continue
        q = np.array([v.co[:] for v in g.verts]); n = np.array(g.normal); i = s.bvh.find_nearest(Vector(q.mean(0)))[2]; A, B, C = V[F[i]]; w = f[i]; d = w @ w or 1; r = []
        for v in q: a, b = np.cross(C - B, v - B) @ w / d, np.cross(A - C, v - C) @ w / d; m = unit(corner(i, 0) * a + corner(i, 1) * b + corner(i, 2) * (1 - a - b)); r.append(m if m @ n > .8 else n)
        P.append(q); N.append(r); M.append(g.material_index); D.append(g[t])
    bm.free(); return np.array(P), np.array(N), np.array(M), np.array(D, bool)
def sweep(rows, mat, toward=None, uv=None): return quads(rows, None, mat, toward, uv)[:3]
def fan(ring, mat, d):
    """A flat or slightly bent face inside a ring of points."""
    r = np.array(ring, float); d = np.array(d, float); k = int(np.argmin(np.abs(unit(d)))); u = unit(np.cross(d, np.eye(3)[k])); v = np.cross(unit(d), u); out = []
    for t in tessellate_polygon([[Vector((p @ u, p @ v, 0)) for p in r]]): p = r[list(t)]; g = np.cross(p[1] - p[0], p[2] - p[0]); out.append(p if g @ d > 0 else p[::-1])
    P = np.array(out); return P, np.repeat(unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))[:, None], 3, 1), np.full(len(P), K(mat))
def soft(q, limit=.55):
    """Rounds the light over the edges of a part made of nets: corners at one place share a direction where the faces do not turn too far."""
    P, N, M = q[:3]; f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); key = np.round(P.reshape(-1, 3) * 4000).astype(int); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); own_ = np.repeat(f, 3, 0); u = unit(own_); out = np.zeros_like(u); order = np.argsort(inv)
    for g in np.split(order, np.flatnonzero(np.diff(inv[order])) + 1): out[g] = unit((u[g] @ u[g].T > limit) @ own_[g])
    return P, out.reshape(-1, 3, 3), M
# ------------------------------------------------------------------ panels, glass and lamps cut into the skin
SHUT = [(1.033, .280), *FA[1:7], (1.066, .782), (.952, .908)]      # front edge of the door from below: along the wheel arch, then the shut line up to the tip of the window
REARCUT = [(-.216, .290), (-.233, .335), (-.366, .682), (-.454, .919), (-.487, 1.044), (-.481, 1.312)]
FRONT_EDGE = [*SHUT, *[(z, y) for z, y in HEAD[::-1] if y > .93 and z >= .074]]; BACK_EDGE = [*REARCUT, *[(z, y) for z, y in HEAD if y > 1.315 and z <= .074]]
GOLD = [(-2.02, .505), (-1.70, .487), (-1.262, .42), (-.811, .369), (-.235, .336), (.091, .326), (.587, .309), (1.033, .290), (1.40, .288), (1.90, .286)]      # lower end of the gold along the side
LAMP_T = [(0, .6045), (.20, .6045), (.38, .6035), (.541, .6035), (.62, .616), (.70, .6345), (.76, .6485), (.806, .662)]; LAMP_B = [(0, .572), (.203, .571), (.392, .565), (.56, .5585), (.66, .5625), (.717, .571), (.770, .5835), (.806, .598)]
TAIL_L = [(0, .915), (.70, .925)]; TAIL_T = [(0, .852), (.196, .852), (.375, .853), (.53, .855), (.70, .859)]; TAIL_B = [(0, .787), (.196, .787), (.375, .789), (.53, .793), (.70, .800)]
line_y = lambda l, z: float(np.interp(z, [p[0] for p in l], [p[1] for p in l]))
arc = lambda p: [tuple(map(float, q)) for q in own.curve(p, 2)]
def body():
    """The skin with everything that is drawn on it: half a car."""
    s = skin(3); bm = s.bm; tag = bm.faces.layers.int.new('door'); P = ('paint',)
    # arches and the lower end of the gold
    s.drop(s.cut('side', FA, least=-1)); s.drop(s.cut('side', RA, least=-1)); s.drop([f for f in strips(s, 'side', [(-1.99, .1), (1.90, .1)], GOLD, None, least=.05)])
    s.drop(s.cut('front', [(0, .1), (.605, .1), (.605, .345), (.45, .352), (0, .356)], least=.2)); [s.drop(s.cut('front', q, least=.02, keep=lambda c: c.z > 1.8)) for q in ([(.605, .1), (.655, .1), (.655, .288), (.605, .345)], [(.655, .1), (.95, .1), (.95, .287), (.655, .288)])]; s.drop(s.cut('rear', [(0, .1), (.8, .1), (.8, .505), (0, .509)], least=.35, keep=lambda c: c.z < -1.9))
    # windows: black glass all along, clear in the middle of the door, dark behind it
    strips(s, 'side', BELT, HEAD, 'c_black', P, -.1)
    inner_h = [(-.440, 1.292), (-.298, 1.303), (-.083, 1.313), (.074, 1.315), (.200, 1.302), (.320, 1.270), (.430, 1.215), (.530, 1.145), (.610, 1.070), (.665, .995), (.690, .955)]; inner_h = arc(inner_h); inner_b = [(-.375, 1.052), (-.144, 1.030), (.083, 1.007), (.371, .982), (.600, .961), (.690, .9549)]
    strips(s, 'side', [(-.440, 1.291), (-.375, 1.052), *inner_b[1:]], inner_h, 'c_side', ('c_black',), -.1)
    strips(s, 'side', [(-1.030, 1.171), (-.985, 1.146), (-.920, 1.126), (-.786, 1.099), (-.643, 1.075), (-.512, 1.062)], [(-1.030, 1.172), (-.943, 1.206), (-.818, 1.232), (-.670, 1.264), (-.503, 1.293)], 'c_dark', ('c_black',), -.1)
    # windscreen with its black border and the black tray for the wipers
    s.cut('top', [(0, .366), (.20, .364), (.405, .356), (.588, .344), (.690, .765), (.767, 1.116), (.610, 1.155), (.450, 1.186), (.226, 1.211), (0, 1.218)], 'c_black', P, least=.1)
    s.cut('top', [(0, .418), (.20, .416), (.395, .410), (.520, .402), (.556, .422), (.600, .600), (.660, .850), (.690, .985), (.684, 1.010), (.655, 1.024), (.450, 1.066), (.226, 1.092), (0, 1.098)], 'c_wind', ('c_black',), least=.1)
    # lamps in front, black glass across the tail with the red light below
    lamp = strips(s, 'front', LAMP_B, LAMP_T, 'c_black', P, .02); recess(s, [f for f in lamp if f.is_valid and f.calc_center_median().z > 1.80], .010, 'c_black')
    band = [f for f in strips(s, 'rear', TAIL_T, TAIL_L, 'c_black', P, .6) if f.calc_center_median().z < -2.0]; bar = [f for f in strips(s, 'rear', TAIL_B, TAIL_T, 'c_tail', P, .6) if f.is_valid and f.calc_center_median().z < -2.0]; recess(s, band, .026, 'c_black'); recess(s, bar, .012, 'c_red')
    # amber light at the edge of the front arch
    s.cut('side', [(1.862, .492), (1.880, .287), (1.910, .287), (1.888, .478), (1.876, .497)], 'c_amber', P)
    # seams
    g = .0055; s.line('side', SHUT[6:], g); s.line('side', REARCUT[1:5], g); s.line('side', [(-.4870, 1.040), (-.481, 1.312)], .004, 'gap', ('c_black',)); s.line('side', [(-2.046, .914), (-2.040, .85), (-2.022, .72), (-2.000, .60), (-1.994, .500)], .006); s.line('side', [(1.874, .659), (1.80, .672), (1.715, .672)], g)
    s.line('top', [(z_x[1], z_x[0]) for z_x in ((1.118, .766), (1.25, .752), (1.42, .732), (1.607, .703), (1.79, .656), (1.95, .612), (2.10, .5475))], g); s.line('top', [(x, z) for z, x in ((.345, .589), (.2, .566), (.05, .547), (-.126, .536), (-.47, .530), (-.812, .522))], .005); s.line('top', [(0, -.814), (.20, -.814), (.522, -.812), (.602, -.806)], .0065)
    s.line('top', [(x, z) for z, x in ((-1.070, .579), (-1.194, .568), (-1.349, .556), (-1.503, .547), (-1.664, .546), (-1.841, .565), (-1.961, .601), (-2.050, .639))], .0065)
    slabs(s, FRONT_EDGE, BACK_EDGE, tag); return s

# ------------------------------------------------------------------ all the parts
SPLIT = [(.838, 1.893), (.826, 1.955), (.795, 2.015), (.748, 2.062), (.675, 2.108), (.612, 2.138), (.42, 2.186), (.21, 2.213), (0, 2.2225)]      # lip under the nose, seen from above (x, z)
CHIN = [(.832, 1.893, .286), (.815, 1.955, .286), (.782, 2.008, .287), (.735, 2.045, .287), (.655, 2.092, .288), (.606, 2.108, .344), (.42, 2.152, .351), (.21, 2.176, .355), (0, 2.182, .356)]      # lower end of the gold above it
LEDGE = [(.803, -1.712), (.796, -1.76), (.787, -1.80), (.765, -1.894), (.737, -1.975), (.703, -2.042), (.62, -2.106), (.53, -2.149), (.33, -2.203), (.15, -2.2205), (0, -2.2225)]      # shelf behind
GEND = [(.792, -1.712), (.780, -1.76), (.768, -1.80), (.737, -1.888), (.711, -1.950), (.687, -2.004), (.615, -2.053), (.53, -2.088), (.33, -2.136), (.15, -2.153), (0, -2.156)]
INNER = [(.700, .46), (.715, .60), (.715, .80), (.692, .90), (.605, 1.02), (.485, 1.13), (.335, 1.212), (.150, 1.258), (-.100, 1.270), (-.330, 1.256), (-.415, 1.228), (-.440, 1.165), (-.420, 1.02), (-.355, .80), (-.278, .56), (-.252, .45), (-.215, .400), (.100, .388), (.450, .395), (.645, .410)]      # the hole one gets in by, from the front lower corner up and round (z, y)
INNER = [tuple(map(float, q)) for q in own.curve(INNER, 2, True)]
def plan(p):
    """Directions to the outside along a line seen from above, half a car from the side to the middle."""
    p = np.array(p, float); t = np.gradient(p, axis=0); n = unit(np.stack([-t[:, 1], t[:, 0]], 1)); n = n * np.sign((n * (p - [0, 0])).sum(1))[:, None]; n[-1] = [0, np.sign(p[-1, 1])]; return n
def road_wheel(at, sg, r, half, disc, ring, n=32):
    """Tyre and the flat golden disc with its groove and the dimple in the middle; outside towards sg * x."""
    T = lathe([(r * .60, -half * .9, 'gap'), (r * .955, -half, 'c_tyre'), (r, -half * .74, 'c_tyre'), (r, half * .70, 'c_tyre'), (r * .985, half * .90, 'c_tyre'), (disc + .012, half * 1.02, 'c_tyre'), (disc - .004, half * .99, 'c_tyre')], (0, 0, 0), 'x', n)
    D = lathe([(disc, half * .93, 'paint'), (disc, half * .985, 'paint'), (disc - .008, half * 1.03, 'paint'), (ring, half * 1.135, 'paint'), (.044, half * 1.155, 'paint')], (0, 0, 0), 'x', n); G = lathe([(ring + .0030, half * 1.135 + .0008, 'c_groove'), (ring - .0030, half * 1.135 + .0014, 'c_groove')], (0, 0, 0), 'x', n); E = lathe([(.044, half * 1.155, 'paint'), (.036, half * 1.13, 'paint'), (0, half * .97, 'paint')], (0, 0, 0), 'x', n)
    P, N, M = own.join(T, D, G, E); P, N = (P, N) if sg > 0 else ((P * [-1, 1, 1])[:, ::-1], (N * [-1, 1, 1])[:, ::-1]); return P + at, N, M
def pad(path, w, side=.05, seams=(), x=0, crown=.012):
    """An upholstered cushion: path = its top line (z, y) from one end to the other, rounded off at its edges, with sewn seams across it."""
    p = np.array(curve(path, 3)); t = unit(np.gradient(p, axis=0)); n = np.stack([-t[:, 1], t[:, 0]], 1); n = n * (1 if n[len(n) // 2] @ [.15, 1] > 0 else -1); u = [(-w / 2, -side), (-w / 2 - .004, -.030), (-w / 2 + .016, -.004), (-w * .30, crown * .2), (0, -crown), (w * .30, crown * .2), (w / 2 - .016, -.004), (w / 2 + .004, -.030), (w / 2, -side)]; G, mats = [], []; m = len(p); l = np.linspace(0, 1, m); rows = [(q, 0, 0) for q in l]
    for s in seams: rows = [q for q in rows if abs(q[0] - s) > .035] + [(s - .016, 0, 0), (s, -.011, 1), (s + .016, 0, 0)]
    rows.sort(); G = []
    for q, d, _ in rows: c, k = np.array([np.interp(q, l, p[:, j]) for j in (0, 1)]), unit(np.array([np.interp(q, l, n[:, j]) for j in (0, 1)])); e = min(q, 1 - q); r = -.020 * max(0, 1 - e / .05) ** 2; G.append([(x + a, *(c + k * (b + (d if abs(a) < w / 2 else d * .5) + r))[::-1]) for a, b in u])
    G = np.array(G); out = [soft(quads(G, None, 'c_seat', lambda c: np.array([c[0] - x, 0, 0]) * 3 + np.array([0, *n[m // 2][::-1]]))[:3])]; c0 = p.mean(0) - n.mean(0) * .08
    back = G[np.unique([*range(0, len(G), 4), len(G) - 1])]; out.append(quads(np.stack([back[:, 0], back[:, -1]], 1), None, 'c_seat', np.array([0, *-n[m // 2][::-1]]))[:3])
    for k, s_ in ((0, -1), (-1, 1)): g = G[k]; out.append(fan(g, 'c_seat', np.array([0, *(t[k] * s_)[::-1]])))
    return own.join(*out)
def seats():
    """Two seats with bench-like cushions, head rests, what is between them."""
    out = []
    for x in (.345, -.345):
        out += [pad([(.325, .425), (.318, .478), (.285, .508), (.12, .500), (-.06, .472), (-.13, .455)], .50, .10, (.42, .68), x), pad([(-.055, .455), (-.135, .56), (-.195, .70), (-.260, .86), (-.315, .985), (-.352, 1.018)], .47, .11, (.36, .66), x)]
        out += [cushion((x - .245, .285, -.12), (x + .245, .434, .318), 'c_low', .02), cushion((x - .150, .980, -.455), (x + .150, 1.152, -.340), 'c_seat', .050, 2, -.16), cushion((x - .07, .95, -.415), (x + .07, 1.01, -.375), 'c_low', 0)]
    out += [cushion((-.094, .285, -.30), (.094, .448, .262), 'c_low', .012), cushion((-.082, .555, -.330), (.082, .640, .105), 'c_seat', .032, 2), cushion((-.082, .46, -.40), (.082, .93, -.30), 'c_low', .02, 1, -.30)]
    for x in (.044, -.044): out.append(lathe([(.041, .004, 'c_edge'), (.037, .005, 'c_soft'), (.034, -.030, 'gap'), (0, -.030, 'gap')], (x, .449, .195), 'y', 12))
    for x in (.083, -.083): out.append(cushion((x - .012, .455, -.125), (x + .012, .520, -.080), 'c_buckle', .003))
    return out
def build():
    s = body(); P, N, M, D = soup_of(s, None); parts = []; look = None
    def add(q, move=0, ins=0): parts.append((q if len(q) == 4 else (*q, None), move, ins))
    def both(q, ins=0, door=False): add(q, 0, ins); add(mirror(q), DOOR if door else 0, ins)      # q is made for the left side, x > 0
    # --- the skin, thinned heap by heap
    keys = sorted({(int(m), bool(d)) for m, d in zip(M, D)}); err = {'c_black': .0012, 'gap': .0012, 'c_tail': .0008, 'c_red': .0008, 'c_amber': .0008, 'c_wind': .0014, 'c_side': .0012, 'c_dark': .0012, 'paint': .0008}; heaps = [(P[(M == m) & (D == d)], N[(M == m) & (D == d)], dict(err=err.get(NAMES[m], .0016), wn=.06 if NAMES[m] == 'paint' else .02)) for m, d in keys]; full = own.mirrored(P, N, M); skin = Look(*full[:2]); F_ = np.array(s.F); whole = Look(np.array([v[:] for v in s.V])[F_], np.array([v[:] for v in s.N])[F_])      # the skin with its cuts, and before them
    for (m, d), (p, n) in zip(keys, thin(heaps)): both((p, n, np.full(len(p), m)), 0, d)
    print('  skin:', {NAMES[m] + ('/door' if d else ''): f'{len(h[0])}' for (m, d), h in zip(keys, heaps)}, '->', sum(len(q[0]) for q, *_ in parts))
    P, N, M = full; q = (M == K('c_black')) & (np.abs(P[..., 2].mean(1) - .75) < .5) & (P[..., 1].mean(1) > .88) & (np.abs(P[..., 0]).mean(1) < np.interp(P[..., 2].mean(1), [.34, 1.12], [.60, .775])) & (np.abs(N[..., 0]).mean(1) < .6); (p, n), = thin([(P[q], N[q], dict(err=.003, wn=.01))]); add((p[:, ::-1] - n[:, ::-1] * .010, -n[:, ::-1], np.full(len(p), K('c_black'))), 0, 1)      # border of the windscreen seen from inside
    skirts(whole, both, add); lamps(skin, both, add); doors(whole, both, add); cabin(whole, both, add)
    for sg, z, *w in ((1, AX, RF, .108, .306, .238), (-1, AX, RF, .108, .306, .238), (1, REAR, RR, .110, .340, .275), (-1, REAR, RR, .110, .340, .275)): add(road_wheel(np.array([sg * (.722 if z > 0 else .684), w[0], z]), sg, *w), 'wheel')
    script(skin, add)
    q = own.sitter(0, 0, 0); f = .86; add((q[0] * f + [.345, .485, -.10], q[1], q[2]), SOMEONE, 1)
    hubs = dict(wheel=[[sg * x, r, z, r] for z, r, x in ((AX, RF, .722), (REAR, RR, .684)) for sg in (1, -1)]); hubs[DOOR] = [*J['hinge'], 0, 12]; hubs[SOMEONE] = [.345, .6, -.2, 0, 5]
    O = own.finish([(q[:3], m, i) for q, m, i in parts], hubs); O['uv'] = np.concatenate([np.full((len(q[0]), 3, 2), np.nan) if q[3] is None else q[3] for q, _, _ in parts]); e = J['seat']; O['eyes'] = [(e[0] + x, e[1] + y, e[2] + z) for x in (-.07, 0, .07) for y in (-.05, .04) for z in (-.08, .08)] + [(.34, 1.08, -.2), (0, 1.12, .1), (-.3, 1.1, .3)]
    count = {}; [count.__setitem__((m or 'still', i), count.get((m or 'still', i), 0) + len(q[0])) for q, m, i in parts]; print('  triangles', count, sum(v for k, v in count.items() if k[1] != 3)); return O
def skirts(skin, both, add):
    """Black parts below: lip and intake under the nose, sills, the bumper behind with its shelf, linings of the arches, the floor."""
    # nose
    fine = lambda a, i=np.linspace(0, 8, 17): np.stack([np.interp(i, range(9), q) for q in np.array(a, float).reshape(9, -1).T], 1); c = fine(CHIN)
    for q in c: q[1] = skin.at('front', q[0], q[2] + .002)[0][2] if q[0] < .77 else q[1]
    nc = plan(c[:, :2]); sp = fine(SPLIT); ns = plan(sp); deep = fine([.010, .010, .010, .010, .012, .036, .040, .040, .040])[:, 0]; lift = np.linspace(0, 1, 17) ** .7; row = lambda p, n, d, y: np.stack([p[:, 0] - n[:, 0] * d, np.broadcast_to(y, len(p)), p[:, 1] - n[:, 1] * d], 1); out = lambda q: np.array([q[0], 0, q[2] - .9])
    ring = [row(c[:, :2], nc, .006, c[:, 2] + .012), row(c[:, :2], nc, deep, c[:, 2] - .004), row(c[:, :2], nc, deep + .004, .236 + .008 * lift), row(sp, ns, 0, .226 + .006 * lift), row(sp, ns, -.001, .204 + .004 * lift), row(sp, ns, .030, .178), row(sp, ns, .30, .168)]
    both(sweep(ring[:3], 'c_trim', out)); both(soft(sweep(ring[2:5], 'c_edge', lambda q: out(q) + [0, .6, 0]))); both(sweep(ring[4:], 'c_trim', lambda q: out(q) * .3 + [0, -.6, 0])); both(fan([r[0] for r in ring], 'c_trim', (0, 0, -1)))
    for y in (.278, .312): both(sweep([row(c[9:, :2], nc[9:], deep[9:] - .012, y + .006), row(c[9:, :2], nc[9:], deep[9:] - .012, y - .006), row(c[9:, :2], nc[9:], deep[9:] + .002, y - .007)], 'c_edge', out))
    # sills
    z = np.array([1.033, .70, .30, -.10, -.45, -.811]); yg = np.array([line_y(GOLD, q) for q in z]); xg = np.interp(z, [-.811, -.24, .40, 1.033], [.804, .805, .832, .836]); r = lambda x, y: np.stack([np.broadcast_to(x, 6), np.broadcast_to(y, 6), z], 1); g = [r(xg - .016, yg + .012), r(xg - .014, yg - .006), r(xg + .002, yg - .012), r(np.maximum(xg + .010, .838), yg - .030), r(.848, .200), r(.838, .172), r(.60, .160)]
    both(sweep(g[:3], 'gap', (1, .2, 0))); both(soft(sweep(g[2:6], 'c_trim', (1, .15, 0)), .8)); both(sweep(g[5:], 'c_trim', (0, -1, 0))); [both(fan([q[k] for q in g], 'c_trim', (0, 0, d))) for k, d in ((0, 1), (-1, -1))]
    # behind
    l, e = np.array(LEDGE), np.array(GEND); nl, ne = plan(l), plan(e); u = np.clip((np.arange(len(l)) - 2) / 4, 0, 1); bh = lambda q: np.array([q[0], 0, q[2] + .9]); y0 = np.interp(np.arange(len(e)), [0, 5, 10], [.487, .505, .509]); g = [row(e, ne, .014, y0 + .015), row(e, ne, .014, .478 + .002 * u), row(l, nl, 0, .474), row(l, nl, .001, .460), row(l, nl, .006 + .049 * u, .444), row(l, nl, .012 + .030 * u, .322), row(l, nl, .006 + .012 * u, .302), row(l, nl, .008 + .012 * u, .280), row(l, nl, .045 + .040 * u, .230), row(l, nl, .30, .206)]
    for a, b, m in ((0, 1, 'c_trim'), (1, 4, 'c_red'), (4, 7, 'c_turn'), (7, 8, 'c_clear'), (8, 10, 'c_trim')): both(sweep([q[a:b + 1] for q in g[:2]], m, bh))
    both(sweep(g[1:3], 'c_trim', (0, 1, 0))); both(soft(sweep(g[2:4], 'c_edge', bh))); both(sweep(g[3:5], 'c_trim', lambda q: bh(q) * .2 + [0, -.5, 0])); both(soft(sweep(g[4:6], 'c_trim', bh))); both(soft(sweep(g[5:8], 'c_edge', lambda q: bh(q) + [0, .2, 0]))); both(soft(sweep(g[7:], 'c_trim', lambda q: bh(q) * .4 + [0, -.4, 0]))); both(fan([q[0] for q in g], 'c_trim', (0, 0, 1)))
    # arches: a black lip and the lining behind it
    for A, (zc, yc) in ((FA, (AX, .34)), (RA, (REAR, .40))):
        p = np.array([(z, max(y, np.interp(z, [-1.70, -1.60, 1.80, 1.88], [.235, .165, .165, .180]))) for z, y in A]); c = np.array([zc, yc]); x = np.array([beneath(skin, w, 0)[0] for w in p]); q = c + (p - c) * .975; g = [np.stack([x - .0015, p[:, 1], p[:, 0]], 1), np.stack([x - .022, q[:, 1], q[:, 0]], 1), np.stack([np.full(len(p), .50), np.where(p[:, 1] < .24, p[:, 1] - .014, q[:, 1]), q[:, 0]], 1)]; d = lambda v: np.array([0, yc - v[1], zc - v[2]]); both(sweep(g[:2], 'c_trim', d)); both(sweep(g[1:], 'gap', d)); both(fan(g[2], 'gap', (1, 0, 0)))
    both(sweep([[(0, y, z), (x, y, z)] for z, y, x in ((2.05, .172, .30), (1.90, .170, .495), (1.034, .166, .495), (1.033, .166, .62), (-.811, .166, .62), (-.812, .166, .495), (-1.70, .206, .495), (-1.93, .214, .20))], 'gap', (0, -1, 0)))
def lamps(skin, both, add):
    """The thin white light with what stands under it, the glow at the tail, eyes of the cameras, wipers."""
    f = lambda x, y, off, v='front': (lambda r: r[0] + r[1] * off)(skin.at(v, x, y)); top = lambda x: float(np.interp(x, *np.array(LAMP_T).T)); low = lambda x: float(np.interp(x, *np.array(LAMP_B).T)); xs = [0, .20, .38, .50, .60, .68, .74, .778, .796]; d = lambda q: np.array([q[0] * .8, .1, q[2] - 1.3])
    h = lambda x: float(np.interp(x, [0, .5, .8], [.0165, .014, .010])); G = [[f(x, top(x) - .0045 - h(x) * k, .0045) for x in xs] for k in (0, 1)]; B = [[p - np.array([0, 0, .010]) for p in G[k]] for k in (0, 1)]; both(sweep(G, 'c_head', d)); both(sweep([G[1], B[1]], 'c_black', (0, -1, 0)))
    xs = np.linspace(.590, .742, 5); G = [[(lambda r: r[0] + r[1] * .0030)(skin.at('front', x, low(x) + (top(x) - low(x) - .020) * k + .005)) for x in xs] for k in (1, 0)]; both(quads(G, None, 'c_led', d, cell('c_leds', 4, 1))); G = [[f(x, low(x) + .014 + .016 * k, .003) for x in (.758, .778)] for k in (1, 0)]; both(sweep(G, 'c_signal', d))
    y = lambda x: float(np.interp(x, *np.array(TAIL_T).T)); xs = [0, .10, .20, .29, .375, .45, .53, .58, .628]; b = lambda q: np.array([0, 0, -1.]); G = [[f(x, y(x) - a, .0045, 'rear') for x in xs] for a in (.004, .019)]; both(sweep(G, 'c_hot', b)); G = [[f(x, .886 - a, .0025, 'rear') for x in (0, .12)] for a in (0, .008)]; both(sweep(G, 'c_red', b)); p = f(0, .867, .003, 'rear'); add(flat(p, (-.013, 0, 0), (0, .013, 0), 'c_pic', 'c_eye'))
    # camera on the wing, looking back: a small golden fin with a black face behind
    a, b_, c = (skin.at('left', z, y_)[0] for z, y_ in ((1.137, .777), (1.188, .712), (1.252, .757))); t = skin.at('left', 1.196, .752)[0] + [.020, 0, 0]
    for tri, m, o in (((a, b_, t), 'c_black', (.5, 0, -1)), ((a, t, c), 'paint', (.4, 1, .2)), ((b_, t, c), 'paint', (.4, -1, .3))): both(fan(tri, m, o))
    # wipers
    for l, w in (([(.655, 1.010), (.42, 1.052), (.08, 1.070)], .013), ([(.02, 1.118), (-.30, 1.100), (-.585, 1.030)], .013), ([(.10, 1.165), (.17, 1.115), (.26, 1.068)], .018), ([(-.45, 1.150), (-.38, 1.115), (-.30, 1.103)], .018)):
        p = np.array(curve(l, 2)); t = unit(np.gradient(p, axis=0)); n = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2; g = [[(lambda r: r[0] + r[1] * o)(skin.at('top', *(q + m * k))) for q, m in zip(p, n)] for k, o in ((1, .002), (.5, .016), (-.5, .016), (-1, .002))]; add(sweep(g, 'c_trim', (0, 1, .5)))
def script(skin, add):
    """CYBERCAB in black by hand: on both doors towards the front wheel, across the lid behind."""
    top = .622; L = [(l[0], l[1:]) for l in WORD['letters']]
    for view, a, b, mv, put in (('right', .255, .955, DOOR, lambda u, v, w: ('right', u, top - v * w)), ('left', .935, .235, 0, lambda u, v, w: ('left', u, top - v * w)), ('top', .365, -.365, 0, lambda u, v, w: ('top', u, -1.750 - v * w))):
        w = abs(b - a); on = lambda p, v, off: (lambda r: (r[0] + r[1] * off, r[1]))(skin.at(*put(a + p * (b - a), v, w)))
        for o, hs in L: add(outline(o, hs, lambda p, v: on(p, v, .0022), 'c_ink'), mv)
        m, n = 10, 4; G = [[on((p - 8) / 356, (v - 5) / 356, .010) for p in np.linspace(4, 368, m + 1)] for v in np.linspace(3, 145, n + 1)]; add(quads([[p for p, _ in r] for r in G], [[q for _, q in r] for r in G], 'c_word', uv=cell('c_script', m, n, (4 / 372, 3 / 148, 368 / 372, 145 / 148))), mv, 3)
def inside(poly, p):
    """Is a point within an outline?"""
    q = np.array(poly, float); a, b = q, np.roll(q, -1, 0); c = (a[:, 1] > p[1]) != (b[:, 1] > p[1]); return bool((c & (p[0] < (b[:, 0] - a[:, 0]) * (p[1] - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1, b[:, 1] - a[:, 1]) + a[:, 0])).sum() % 2)
def area(outer, holes, fields, put, base, d, grid=.16):
    """Fills an outline seen from the side, round holes and fields of other materials [(outline, mat)], with triangles; put((z, y)) -> place; d: which way it looks."""
    L = [np.array(l, float) for l in (outer, *holes, *[f for f, _ in fields])]; V, E = [], []
    for l in L: k = len(V); V += [tuple(q) for q in l]; E += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
    lo, hi = L[0].min(0), L[0].max(0); far = lambda q: min(np.hypot(*(np.array(l) - q).T).min() for l in L) > grid * .45; V += [q for q in ((a, b) for a in np.arange(lo[0] + grid / 2, hi[0], grid) for b in np.arange(lo[1] + grid / 2, hi[1], grid)) if inside(outer, q) and far(q)]
    v, _, f = delaunay_2d_cdt([Vector(q) for q in V], E, [], 0, 1e-5)[:3]; pos = [np.array(put(tuple(q))) for q in v]; P, M = [], []; d = np.array(d, float)
    for t in f:
        for k in range(1, len(t) - 1):
            i = (t[0], t[k], t[k + 1]); c = np.mean([v[j][:] for j in i], 0)
            if not inside(outer, c) or any(inside(h, c) for h in holes): continue
            q = np.array([pos[j] for j in i]); g = np.cross(q[1] - q[0], q[2] - q[0])
            if np.linalg.norm(g) > 1e-9: P.append(q if g @ d > 0 else q[::-1]); M.append(K(next((m for h, m in fields if inside(h, c)), base)))
    P = np.array(P); return soft((P, None, np.array(M)), .8)
PANE = [*arc([(.690, .955), (.665, .995), (.610, 1.070), (.530, 1.145), (.430, 1.215), (.320, 1.270), (.200, 1.302), (.074, 1.315), (-.083, 1.313), (-.298, 1.303), (-.440, 1.292)]), (-.375, 1.052), (-.144, 1.030), (.083, 1.007), (.371, .982), (.600, .961)]      # the clear part of the window in the door
CARD = [(.632, .428), (.688, .478), (.702, .60), (.700, .80), (.672, .900), (.590, .940), (.371, .963), (.083, .988), (-.144, 1.011), (-.372, 1.033), (-.398, 1.010), (-.343, .80), (-.266, .565), (-.240, .465), (-.205, .418), (.10, .406), (.45, .413)]      # padded part of the door inside
FIELD = [(.520, .885), (.300, .915), (.0, .940), (-.330, .968), (-.300, .82), (-.235, .650), (-.17, .618), (.10, .598), (.32, .605), (.44, .660), (.505, .760)]      # its lighter cloth, and the rail below it that one pulls the door by
RAIL = [(-.245, .672), (-.17, .640), (0, .624), (.20, .616), (.33, .627), (.425, .680), (.482, .770), (.500, .862)]
def beneath(skin, q, d):
    """The place d under the side of the car at (z, y)."""
    y = min(max(q[1], line_y(GOLD, q[0]) + .006), 1.341); p, m = skin.at('left', q[0], y); return p + [0, q[1] - y if q[1] < y else 0, 0] - unit(m * [1, 1, .5]) * d
def doors(skin, both, add):
    """The door on either side from within, and the hole behind it: frame, step, seal. The right one moves."""
    out = dense([(1.033, .291), *FRONT_EDGE[2:], *BACK_EDGE[::-1][1:-2], (-.2335, .336)], .075); ring = lambda r, d: np.array([put(q, d) for q in r]); mid = np.array([.96, .15]); close = lambda g: np.concatenate([g, g[:1]])
    put = lambda q, d: beneath(skin, q, d)
    inn = np.array(INNER[::-1]); hole = lambda c: np.array([0, .82 - c[1], .15 - c[2]]); away = lambda c: -hole(c); o2, o3 = inset(out, -.0015), inset(out, .0045)
    # the body: edge, flange, seal and the way in
    both(sweep([close(ring(o2, .002)), close(ring(o2, .050))], 'c_soft', hole), 1); fl = lambda q: put(q, .050 + (.014 if min(math.dist(q, i) for i in inn) < .02 else 0)); both(area(o2, [inn], [], fl, 'c_soft', (1, 0, 0), .2), 1); r = ring(inn, .064); t = r - [.070, 0, 0]; both(sweep([close(r + [.010, 0, 0]), close(r - [.002, 0, 0])], 'c_edge', away), 1); both(sweep([close(r + [.010, 0, 0]), close(t)], 'c_soft', hole), 1)
    # the leaf: edge, frame of the window, padded card with its rail
    both(sweep([close(ring(o3, .003)), close(ring(o3, .040))], 'c_soft', away), 1, True); pane, card = inset(PANE, .0015), np.array(CARD); both(area(o3, [pane, card], [], lambda q: put(q, .040), 'c_soft', (-1, 0, 0), .3), 1, True); both(sweep([close(ring(pane, .040)), close(ring(pane, .004))], 'c_soft', lambda c: np.array([0, 1.14 - c[1], .13 - c[2]])), 1, True)
    c2 = inset(card, .024); a, b = ring(card, .040), ring(c2, .098); m = (ring(inset(card, .006), .084)); both(soft(own.join(sweep([close(a), close(m), close(b)], 'c_low', lambda c: np.array([-.02, *(away(c)[1:] * .3)])))), 1, True); both(area(c2, [], [(FIELD, 'c_card')], lambda q: put(q, .098 if not inside(FIELD, q) and min(math.dist(q, f) for f in FIELD) > .004 else .088), 'c_low', (-1, 0, 0), .24), 1, True)
    w = np.array(curve(RAIL, 2)); g = unit(np.gradient(w, axis=0)); g = np.stack([-g[:, 1], g[:, 0]], 1); g = g * np.sign((g * (w - [.05, .80])).sum(1))[:, None]; k = np.clip(np.minimum(np.arange(len(w)), np.arange(len(w))[::-1]) / 2, .25, 1); rail = [np.array([put(q + v * e, .086 + h * f) for q, v, f in zip(w, g, k)]) for e, h in ((-.020, 0), (-.018, .044), (-.004, .054), (.014, .044), (.026, .006))]; both(soft(sweep(rail, 'c_card', (-1, .15, 0)), .3), 1, True)
    # black for the car seen from some way off: into the hole, and the back of the leaf
    f = t + [.02, 0, 0]; add(fan(mirror_ring(f[::2]), 'gap', (-1, 0, 0)), 0, 3); add(fan(mirror_ring(ring(inset(out, .012), .035)[::2]), 'gap', (1, 0, 0)), DOOR, 3)
    return t
mirror_ring = lambda r: np.array(r) * [-1, 1, 1]
def cabin(skin, both, add):
    """Everything round the two riders: lining, floor, the flat dashboard with its light, one screen, the seats."""
    IN = lambda q, m=0: add(q, m, 1); W = lambda q: both(q, 1); mid = np.array([0, .85, 0]); to = lambda c: mid - c; roof = lambda x, z, d=.030: skin.at('top', x, z)[0] - [0, d, 0]
    put = lambda q, d: beneath(skin, q, d)
    T = np.array([put(q, .064) for q in INNER]) - [.070, 0, 0]; net = lambda rows, mat, d=to: W(soft(sweep(rows, mat, d), .5))
    # headlining and what joins it to doors, windscreen and rear windows
    P65, P51 = put((-.65, 1.270), .012), put((-.52, 1.268), .018); zs = [.385, *[q[0] for q in INNER[12:20]], -.45, -.65, -.90, -1.06]; xs = [0, .20, .40, .50]; G = np.array([[roof(x, z, .026 if i == 0 else .032) for x in xs] for i, z in enumerate(zs)]); net(G, 'c_roof', (0, -1, 0)); net([G[1:9, 3], T[12:20]], 'c_roof'); net([G[8:, 3], [T[19], T[20], P65, *[put((z, line_y(HEAD, z) - .012), .012) for z in (-.90, -1.06)]]], 'c_roof')
    E = np.array([skin.at('top', x, z)[0] - [0, .006, 0] for x, z in curve([(.690, .988), (.662, .85), (.603, .60), (.560, .415)], 2)]); net([T[6:13], E], 'c_roof'); H_ = np.array([skin.at('top', x, z)[0] - [0, .006, 0] for x, z in ((0, .420), (.20, .418), (.40, .412), (.560, .415))]); net([H_, G[0]], 'c_roof', (0, -.6, -1)); W(fan([T[6], E[0], (.690, .912, 1.035)], 'c_roof', (-1, 0, -.6))); W(fan([T[18], T[19], T[20], P65, P51], 'c_roof', (-1, 0, .3))); W(fan([T[12], E[-1], G[0, 3], G[1, 3]], 'c_roof', (-.6, -1, 0)))
    # case of the cameras above the windscreen, that runs back along the roof and ends between two strips of light
    y = lambda x, z: roof(x, z, .024)[1]; case = [(.400, 1.318, 1.297, .070), (.330, 1.318, 1.283, .078), (.180, None, .040, .092), (.060, None, .030, .104), (-.030, None, .004, .110)]; W(soft(sweep([[(0, a if h else y(0, z) - a, z), (w * .82, a if h else y(w, z) - a, z), (w, h or y(w, z), z)] for z, h, a, w in case], 'c_roof', (.2, -1, 0)), .75)); W(fan([(0, 1.322, .402), (.070, 1.319, .402), (.058, 1.297, .400), (0, 1.297, .400)], 'c_soft', (0, 0, 1))); W(sweep([[(x, y(x, z) - .010, z) for z in (.02, -.18, -.38, -.58)] for x in (.128, .142)], 'c_glim', (0, -1, 0))); W(sweep([[(x, y(x, z) - o, z) for z in (.02, -.18, -.38, -.58)] for x, o in ((.112, .002), (.128, .010))], 'c_roof', (-.5, -1, 0))); W(sweep([[(x, y(x, z) - o, z) for z in (.02, -.18, -.38, -.58)] for x, o in ((.142, .010), (.158, .002))], 'c_roof', (.5, -1, 0)))
    # posts behind the doors, wall and shelf behind the seats
    post = [T[18:23], [put((-.484, y), .056) for y in (1.262, 1.23, 1.20, 1.133, 1.066)], [put((-.52, y), .018) for y in (1.268, 1.23, 1.20, 1.133, 1.066)]]; net(post, 'c_soft', lambda c: c - mid); net([[(.70, 1.04, -.70), (.60, 1.15, -1.10)], [put((-.70, 1.076), .010), put((-1.06, 1.190), .010)]], 'c_soft')
    net([T[20:33], [[.655, q[1], -.64] for q in T[20:33]]], 'c_soft'); net(post, 'c_soft'); net([[(x, .285, -.60) for x in (0, .35, .68)], [(x, .98, -.64) for x in (0, .35, .68)], [(x, 1.04, -.70) for x in (0, .35, .70)], [(x, 1.15, -1.10) for x in (0, .35, .60)]], 'c_soft', (0, .5, 1)); net([[(x, 1.148, -1.10) for x in (0, .20, .40, .62)], G[-1] + [0, .012, 0]], 'c_soft', (0, 0, 1))
    # floor, sides below the doors, wall in front of the feet
    fl = [(-.62, .285), (.30, .285), (.82, .285), (.96, .345), (1.05, .50), (1.06, .72)]; net([[(x, y, z) for x in (0, .22, .46, .745 if z > .7 else .775)] for z, y in fl], 'c_floor', (0, 1, -.6)); low = np.array([*T[30:], T[0]]); net([low, low * [1, 0, 1] + [0, .285, 0]], 'c_soft'); net([T[:7], [[.69, .30, 1.06], [.69, .45, 1.07], [.69, .60, 1.08], [.69, .70, 1.08], [.69, .80, 1.08], [.695, .87, 1.05], [.70, .93, 1.02]]], 'c_low'); W(fan([T[0], (.69, .30, 1.06), (T[0][0], .285, .64)], 'c_low', (-1, 0, 0)))
    # dashboard: a dark shelf below the glass, a grey panel that slopes towards the riders, a silver bar under it, a dark lower part
    prof = [(1.150, .902, 'c_low'), (1.02, .907, 'c_low'), (.905, .911, 'c_low'), (.897, .902, 'gap'), (.888, .908, 'c_dash'), (.800, .889, 'c_dash'), (.712, .856, 'c_dash'), (.698, .846, 'c_dash'), (.697, .838, 'gap'), (.712, .830, 'c_low'), (.700, .826, 'c_strip'), (.672, .800, 'c_strip'), (.668, .791, 'c_low'), (.664, .770, 'c_low'), (.684, .690, 'c_low'), (.740, .600, 'c_low'), (.90, .520, 'c_low'), (1.06, .52, 'c_low')]; X = np.array([0, .24, .46, .60, .672, .690]); push = np.array([0, .004, .014, .026, .040, .070]); front = np.array([0, -.004, -.02, -.055, -.10, -.115])
    rows = [[(x, y + (.004 if z > .95 else 0), z + (f if z > .95 else g)) for x, g, f in zip(X, push, front)] for z, y, _ in prof]; dirs = [(0, 1, 0)] * 2 + [(0, .5, -1), (0, .5, 1), *[(0, 1, -.4)] * 2, (0, .6, -1), (0, 0, -1), (0, -1, -.3), (0, 1, -.3), (0, .8, -1), (0, 0, -1), (0, 0, -1), (0, -.2, -1), (0, -.4, -1), (0, -1, -.6), (0, -1, 0)]
    for m, g in itertools.groupby(range(len(prof) - 1), lambda k: prof[k][2]): g = list(g); net(rows[g[0]:g[-1] + 2], m, lambda c, o=dirs[g[len(g) // 2]]: np.array(o))
    # the screen: a thin black pane that leans back a little, on a foot out of the slot
    c = np.array([0, .862, .612]); lean = .10; IN(cushion(c + [-.232, -.138, .002], c + [.232, .138, .013], 'c_low', .003, 1, lean)); up = np.array([0, math.cos(lean), math.sin(lean)]); IN(flat(c, (-.232, 0, 0), up * .138, 'c_black')); IN(flat(c - [0, 0, .0015], (-.2245, 0, 0), up * .1305, 'c_screen', 'c_map')); IN(cushion((-.05, .80, .620), (.05, .850, .72), 'c_low', .008))
    for q in seats(): IN(q)
    [W(sweep([[(.640, 1.12, -.445), (.628, .80, -.372), (.600, .47, -.262)], [(.640, 1.12, -.400), (.628, .80, -.327), (.600, .47, -.217)]], 'c_low', (d, 0, 0))) for d in (-1, 1)]      # belts
