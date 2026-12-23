"""Small modelling kit for Blender: lofts, lathes, tubes and soft boxes with UVs in metres, procedural paint, baking, packing.
Blender space: x right, y forward, z up, metres. The page wants (x, z, -y)."""
import bpy, bmesh, math, os, sys, json, gzip
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..')); TMP = os.path.join(ROOT, 'shots', 'rider', 'tmp'); os.makedirs(TMP, exist_ok=True)
V = lambda *a: Vector(a)
def lerp(a, b, t): return a + (b - a) * t
def smooth(pts, n):
    """Catmull-Rom through pts (tuples of any length), n points out, evenly spaced along the way."""
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for k in range(1, len(P) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False):
            a, b, c, d = P[k - 1:k + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2]); out = np.array(out); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))]); q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, out[:, i]) for i in range(out.shape[1])], 1)
def rrect(w, d, r, n=8):
    """Rounded rectangle, n points a corner, counter-clockwise from +x."""
    r = min(r, w / 2 - 1e-5, d / 2 - 1e-5); o = []
    for cx, cy, a in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        for k in range(n): t = math.radians(a + 90 * k / (n - 1)); o.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return o
def circle(r, n=24): return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
class Kit:
    def __init__(self): self.obs = []
    def add(self, name, verts, faces, uvs, mat, part, dens=1., sharp=35, sm=True):
        """faces: lists of vertex numbers; uvs: one (u, v) in metres for each corner."""
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate(); uv = me.uv_layers.new(name='m'); k = 0
        if uvs is not None:
            for f in uvs:
                for c in f: uv.data[k].uv = c; k += 1
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return self.keep(o, mat, part, dens, sharp, sm, uvs is not None)
    def keep(self, o, mat, part, dens=1., sharp=35, sm=True, has_uv=True):
        o.data.materials.clear(); o.data.materials.append(mat); o['part'] = part; o['dens'] = dens; o['uv'] = has_uv
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.smooth = sm
        lim = math.radians(sharp)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > lim: e.smooth = False
        bm.to_mesh(o.data); bm.free(); self.obs.append(o); return o
    def loft(self, name, st, mat, part, dens=1., cap=(0, 0), capn=4, sharp=40, closed=False):
        """st: list of (origin, ax, ay, [2d points]). cap: rounding radius of each end, None leaves it open."""
        st = list(st)
        def ends(s, nxt, r):
            o, ax, ay, p = s; t = (Vector(o) - Vector(nxt[0])).normalized(); q = np.array(p); m = q.mean(0); out = []
            if r:
                size = np.abs(q - m).max(0); r0 = min(r, size.min() * .98)
                for k in range(1, capn + 1): a = math.pi / 2 * k / capn; g = 1 - r0 * (1 - math.cos(a)) / size; out.append((Vector(o) + t * r * math.sin(a), ax, ay, [tuple(v) for v in (q - m) * g + m]))
            return out
        a = ends(st[0], st[1], cap[0]) if cap[0] and not closed else []; b = ends(st[-1], st[-2], cap[1]) if cap[1] and not closed else []; full = a[::-1] + st + b; n = len(full[0][3]); vs = []
        for o, ax, ay, p in full: vs += [Vector(o) + Vector(ax) * x + Vector(ay) * y for x, y in p]
        m = len(full); L = [0.];
        for k in range(1, m + (1 if closed else 0)): i = (k % m) * n; j = (k - 1) * n; L.append(L[-1] + sum((vs[i + q] - vs[j + q]).length for q in range(0, n, max(1, n // 8))) / len(range(0, n, max(1, n // 8))))
        U = []
        for k in range(m):
            r = [0.]
            for q in range(n): r.append(r[-1] + (vs[k * n + (q + 1) % n] - vs[k * n + q]).length)
            U.append(r)
        big = max(r[-1] for r in U); fs, uv = [], []
        for k in range(m if closed else m - 1):
            l = (k + 1) % m
            for q in range(n):
                p = (q + 1) % n; fs.append([k * n + q, k * n + p, l * n + p, l * n + q]); f = lambda kk, qq: (big / 2 + (U[kk][qq] - U[kk][-1] / 2))
                uv.append([(f(k, q), L[k]), (f(k, q + 1), L[k]), (f(l, q + 1), L[k + 1]), (f(l, q), L[k + 1])])
        if not closed:
            for e, k in ((0, 0), (1, m - 1)):
                if cap[e] is None: continue
                p = full[k][3]; idx = [k * n + q for q in range(n)]; fs.append(idx[::-1] if e == 0 else idx); off = big + .02; uvs = [(off + x, y + e * .4) for x, y in p]; uv.append(uvs[::-1] if e == 0 else uvs)
        return self.add(name, vs, fs, uv, mat, part, dens, sharp)
    def tube(self, name, pts, r, mat, part, dens=1., n=16, res=24, cap=(.001, .001), up=(0, 0, 1), sharp=40, sect=None):
        """Round (or sect(t) -> 2d points) bar along a smooth line; r may be a number or a list of (t, r)."""
        P = smooth(pts, res) if len(pts) > 2 else np.linspace(pts[0], pts[1], res); st = []; prev = None
        for k in range(len(P)):
            t = Vector(P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
            ax = (Vector(up).cross(t) if prev is None else prev - t * prev.dot(t)); ax = ax if ax.length > 1e-4 else Vector((1, 0, 0)).cross(t); ax.normalize(); prev = ax; ay = t.cross(ax); q = k / (len(P) - 1)
            rad = r if not isinstance(r, (list, tuple)) else float(np.interp(q, [a for a, _ in r], [b for _, b in r])); st.append((Vector(P[k]), ax, ay, sect(q) if sect else circle(rad, n)))
        return self.loft(name, st, mat, part, dens, cap, sharp=sharp)
    def lathe(self, name, prof, mat, part, M=None, dens=1., n=48, sharp=35, arc=(0, 360), closed=False):
        """prof: (radius, height) list, turned about z, then moved by M. arc in degrees."""
        full = abs(arc[1] - arc[0]) >= 359.9; steps = n if full else n + 1; vs, fs, uv = [], [], []; M = M or Matrix(); m = len(prof); s = [0.]
        for k in range(1, m + 1): a, b = prof[k - 1], prof[k % m]; s.append(s[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        for k in range(steps):
            a = math.radians(arc[0] + (arc[1] - arc[0]) * k / n); vs += [M @ Vector((r * math.cos(a), r * math.sin(a), z)) for r, z in prof]
        span = math.radians(abs(arc[1] - arc[0])); rm = max(p[0] for p in prof)
        for k in range(n):
            l = (k + 1) % steps
            for q in range(m if closed else m - 1):
                p = (q + 1) % m; f = [k * m + q, l * m + q, l * m + p, k * m + p]; u = [(span * rm * k / n, s[q]), (span * rm * (k + 1) / n, s[q]), (span * rm * (k + 1) / n, s[q + 1]), (span * rm * k / n, s[q + 1])]
                if prof[q][0] < 1e-6: f = [f[0], f[2], f[3]]; u = [u[0], u[2], u[3]]
                elif prof[p][0] < 1e-6: f = f[:3]; u = u[:3]
                fs.append(f); uv.append(u)
        if closed and not full:
            for k in (0, steps - 1): fs.append([k * m + q for q in range(m)]); uv.append([(p[0], p[1] + .3) for p in prof])
        return self.add(name, vs, fs, uv, mat, part, dens, sharp)
    def box(self, name, size, bev, mat, part, M=None, dens=1., seg=3, sharp=40, taper=None):
        """Soft box about the origin, moved by M. taper(v) may bend it first."""
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1);
        for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if taper:
            for v in bm.verts: v.co = Vector(taper(v.co))
        if bev: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        if M: bm.transform(M)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.uv_layers.new(name='m'); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return self.keep(o, mat, part, dens, sharp, True, False)
    def plate(self, name, pts, th, bev, mat, part, M=None, dens=1., seg=2, sharp=40):
        """Flat outline (2d points, ccw) with thickness th and rounded edges."""
        bm = bmesh.new(); a = [bm.verts.new((x, y, -th / 2)) for x, y in pts]; b = [bm.verts.new((x, y, th / 2)) for x, y in pts]; n = len(pts); bm.faces.new(a[::-1]); bm.faces.new(b)
        for k in range(n): bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
        if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        if M: bm.transform(M)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.uv_layers.new(name='m'); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return self.keep(o, mat, part, dens, sharp, True, False)
    def screw(self, at, normal, r, mat, part, dens=1.):
        """Button-head hex screw, 1.6 r proud, with a real socket."""
        z = Vector(normal).normalized(); M = Matrix.Translation(Vector(at)) @ z.to_track_quat('Z', 'Y').to_matrix().to_4x4(); h = r * .62
        self.lathe('screw', [(r * 1.02, -r * .3), (r, r * .12), (r * .93, h * .55), (r * .74, h * .9), (r * .55, h), (r * .5, h * .94), (r * .47, h * .15), (0, h * .1)], mat, part, M, dens, 12, 30)

# ---------------------------------------------------------------- paint
class Paint:
    """A procedural material. col/rough/metal/bump are kept apart so that each can be baked on its own."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.t.nodes.clear(); self.n = self.t.nodes; self.l = self.t.links; self.name = name; self.col = self.rough = self.metal = self.nor = None; self.emit = None
    def node(self, kind, **k):
        n = self.n.new(kind); ins = k.pop('ins', {})
        for a, b in k.items(): setattr(n, a, b)
        for a, b in ins.items(): self.put(n.inputs[a], b)
        return n
    def put(self, s, v):
        if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket): self.l.new(v, s)
        else:
            if s.type == 'RGBA' and not hasattr(v, '__len__'): v = (v, v, v, 1)
            elif s.type == 'RGBA' and len(v) == 3: v = (*v, 1)
            s.default_value = v
    def math(self, op, a, b=0., c=0., clamp=False): n = self.n.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp; self.put(n.inputs[0], a); self.put(n.inputs[1], b); self.put(n.inputs[2], c); return n.outputs[0]
    def mix(self, f, a, b, mode='MIX'): n = self.n.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; self.put(n.inputs[0], f); self.put(n.inputs[6], a); self.put(n.inputs[7], b); return n.outputs[2]
    def lerp(self, f, a, b): n = self.n.new('ShaderNodeMix'); n.data_type = 'FLOAT'; self.put(n.inputs[0], f); self.put(n.inputs[2], a); self.put(n.inputs[3], b); return n.outputs[0]
    def ramp(self, x, a, b): n = self.n.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; self.put(n.inputs[0], x); self.put(n.inputs[1], a); self.put(n.inputs[2], b); return n.outputs[0]
    def obj(self, s=(1, 1, 1), rot=(0, 0, 0)): g = self.node('ShaderNodeNewGeometry'); m = self.node('ShaderNodeMapping'); self.l.new(g.outputs['Position'], m.inputs['Vector']); m.inputs['Scale'].default_value = s; m.inputs['Rotation'].default_value = rot; return m.outputs[0]
    def uvm(self): u = self.node('ShaderNodeUVMap', uv_map='m'); s = self.node('ShaderNodeSeparateXYZ'); self.l.new(u.outputs[0], s.inputs[0]); return s.outputs[0], s.outputs[1]
    def noise(self, vec, scale, detail=4., rough=.55): n = self.node('ShaderNodeTexNoise'); self.l.new(vec, n.inputs['Vector']); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; return n.outputs[0]
    def ao(self, dist, samples=8, inside=False): n = self.node('ShaderNodeAmbientOcclusion', samples=samples, inside=inside); n.inputs['Distance'].default_value = dist; return n.outputs['AO']
    def scratches(self, dens=1.):
        """Thin random lines, few and short: 0..1."""
        out = None
        for k, (rot, sc) in enumerate([((.3, .2, .5), 38), ((1.2, -.4, 1.9), 55), ((-.7, 1.1, -1.2), 47)]):
            v = self.obj((1, 22, 1), rot); n = self.noise(v, sc, 1.5, .4); line = self.math('SUBTRACT', 1, self.ramp(self.math('ABSOLUTE', self.math('SUBTRACT', n, .5)), .0, .006)); patch = self.ramp(self.noise(self.obj(), 23 + 11 * k, 2), .60 - .05 * dens, .72); s = self.math('MULTIPLY', line, patch); out = s if out is None else self.math('MAXIMUM', out, s)
        return out
    def bump(self, h, dist, strength=1., normal=None): n = self.node('ShaderNodeBump'); n.inputs['Strength'].default_value = strength; n.inputs['Distance'].default_value = dist; self.put(n.inputs['Height'], h); (normal is not None) and self.l.new(normal, n.inputs['Normal']); return n.outputs[0]
    def done(self, col, rough, metal=0., nor=None, emit=None):
        """Ordinary shader for looking at it in Blender; bake() rewires it."""
        self.col, self.rough, self.metal, self.nor, self.emit = col, rough, metal, nor, emit; b = self.node('ShaderNodeBsdfPrincipled'); self.put(b.inputs['Base Color'], col); self.put(b.inputs['Roughness'], rough); self.put(b.inputs['Metallic'], metal); (nor is not None) and self.l.new(nor, b.inputs['Normal'])
        if emit is not None: self.put(b.inputs['Emission Color'], col); b.inputs['Emission Strength'].default_value = emit
        self.b = b; self.out = self.node('ShaderNodeOutputMaterial'); self.l.new(b.outputs[0], self.out.inputs[0]); self.e = self.node('ShaderNodeEmission'); self.m['paint'] = 1; PAINTS[self.name] = self; return self.m
PAINTS = {}
def gpu():
    s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
    try: p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; s.cycles.device = 'GPU'
    except Exception as e: print('no gpu', e)
def bake(o, size, out, passes=('col', 'orm', 'nor'), samples=24, margin=10, ao_dist=.09):
    """Bakes the paints of object o to out_col.png (sRGB), out_orm.png (ao, rough, metal), out_nor.png."""
    gpu(); S = bpy.context.scene; S.cycles.samples = samples; S.cycles.use_denoising = False; S.render.bake.margin = margin; S.render.bake.use_clear = True; S.render.bake.margin_type = 'EXTEND'; o.data.uv_layers.active = o.data.uv_layers['UVMap']; o.data.uv_layers['UVMap'].active_render = True
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o; P = [PAINTS[m.name] for m in o.data.materials]; res = {}
    def one(kind, name, colour):
        im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        for p in P: t = p.n.get('T') or p.node('ShaderNodeTexImage', name='T'); t.image = im; p.n.active = t; t.select = True
        for p in P:
            for l in list(p.out.inputs[0].links): p.l.remove(l)
            if kind == 'NORMAL': p.l.new(p.b.outputs[0], p.out.inputs[0])
            elif kind == 'AO': p.l.new(p.b.outputs[0], p.out.inputs[0])
            else:
                for l in list(p.e.inputs[0].links): p.l.remove(l)
                p.put(p.e.inputs[0], {'col': p.col, 'rough': p.rough, 'metal': p.metal}[name]); p.l.new(p.e.outputs[0], p.out.inputs[0])
        bpy.ops.object.bake(type=kind if kind in ('NORMAL', 'AO') else 'EMIT', normal_space='TANGENT'); a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(size, size, 4)[::-1, :, :3].copy()
    if S.world is None: S.world = bpy.data.worlds.new('w')
    S.world.light_settings.distance = ao_dist
    if 'col' in passes: res['col'] = one('EMIT', 'col', True)
    if 'orm' in passes: S.cycles.samples = samples * 3; ao = one('AO', 'ao', False); S.cycles.samples = samples; res['orm'] = np.stack([ao[..., 0], one('EMIT', 'rough', False)[..., 0], one('EMIT', 'metal', False)[..., 0]], -1)
    if 'nor' in passes: res['nor'] = one('NORMAL', 'nor', False)
    for p in P:
        for l in list(p.out.inputs[0].links): p.l.remove(l)
        p.l.new(p.b.outputs[0], p.out.inputs[0])
    for k, a in res.items(): np.save(f'{out}_{k}.npy', a.astype(np.float16))
    return res

# ---------------------------------------------------------------- unwrap, join, export
def join(obs, name):
    for q in bpy.context.selected_objects: q.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o
def unwrap(obs, margin=.003, flat=66):
    """Gives every object a 'UVMap': its metre UVs, or a projection, scaled by its density; then packs all of them into one square."""
    for o in obs:
        me = o.data; uv = me.uv_layers.new(name='UVMap'); me.uv_layers.active = uv; bpy.context.view_layer.objects.active = o
        for q in bpy.context.selected_objects: q.select_set(False)
        o.select_set(True)
        if o['uv']:
            a = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['m'].data.foreach_get('uv', a)
        else:
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(flat), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT'); a = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', a)
            A = a.reshape(-1, 2); s3 = s2 = 0
            for p in me.polygons:
                i = list(p.loop_indices); q = A[i]; s2 += abs(sum(q[k][0] * q[(k + 1) % len(q)][1] - q[(k + 1) % len(q)][0] * q[k][1] for k in range(len(q)))) / 2; s3 += p.area
            a = a * math.sqrt(s3 / max(s2, 1e-12)); me.uv_layers['m'].data.foreach_set('uv', a)
        a = a * o['dens']; me.uv_layers['UVMap'].data.foreach_set('uv', a.astype(np.float32))
def pack(o, margin=.0022):
    bpy.context.view_layer.objects.active = o
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); o.data.uv_layers.active = o.data.uv_layers['UVMap']; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
def arrays(o, extra=None):
    """Triangles with shared corners: position, normal, uv (three.js space), plus per-vertex extras, and the original vertex of each."""
    me = o.data; me.calc_loop_triangles(); n = len(me.loops); lv = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', lv); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    no = np.empty(n * 3, np.float32); me.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-12; uv = np.empty(n * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tri)
    key = np.concatenate([lv[:, None], np.round(no * 400).astype(np.int32), np.round(uv * 16384).astype(np.int32)], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); idx = inv[tri]; used, idx = np.unique(idx, return_inverse=True); first = first[used]; v = lv[first]
    flip = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
    return dict(pos=flip(co[v]), nor=flip(no[first]), uv=uv[first], idx=idx.reshape(-1), vert=v)
def tidy(a):
    """Vertex order for the cache and for gzip: in order of first use."""
    idx = a['idx']; _, first = np.unique(idx, return_index=True); order = idx[np.sort(first)]; back = np.zeros(int(order.max()) + 1, np.int64); back[order] = np.arange(len(order)); return {k: (back[v] if k == 'idx' else v[order]) for k, v in a.items()}
def quant(a, meta, name):
    """float arrays -> int16 with the scale in meta."""
    s = float(np.abs(a['pos']).max()); meta[name] = {'scale': s, 'n': len(a['pos']), 'tris': len(a['idx']) // 3}; o = {f'{name}_pos': np.round(a['pos'] / s * 32767).astype(np.int16), f'{name}_nor': np.round(a['nor'] * 32767).astype(np.int16), f'{name}_uv': np.round(np.clip(a['uv'], 0, 1) * 65535).astype(np.uint16)}; i = a['idx']; o[f'{name}_idx'] = i.astype(np.uint16 if len(a['pos']) < 65536 else np.uint32); return o
def write(path, meta, arrs):
    toc, blobs, off = {}, [], 0
    for k, a in arrs.items(): a = np.ascontiguousarray(a); b = a.tobytes(); toc[k] = [a.dtype.name, off, int(a.size)]; b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b)
    head = json.dumps({'meta': meta, 'arrays': toc}, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4); d = gzip.compress(len(head).to_bytes(4, 'little') + head + b''.join(blobs), 9, mtime=0); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(d); print('wrote', path, f'{len(d)/1e3:.0f} KB', {k: v for k, v in meta.items() if isinstance(v, dict) and 'tris' in v})
def studio(shots, size=(1300, 950), samples=48, sun=(.75, .2, .5), env=.8, view='AgX'):
    """Pictures for looking at the model: [(file, eye, target, lens)]."""
    gpu(); S = bpy.context.scene; S.cycles.samples = samples; S.cycles.use_denoising = True; S.render.resolution_x, S.render.resolution_y = size; S.view_settings.view_transform = view
    if not S.world or 'sky' not in S.world: w = bpy.data.worlds.new('w'); w['sky'] = 1; w.use_nodes = True; t = w.node_tree; g = t.nodes.new('ShaderNodeTexGradient'); c = t.nodes.new('ShaderNodeTexCoord'); m = t.nodes.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value = (0, math.pi / 2, 0); r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.75, .85, 1, 1); r.color_ramp.elements[1].color = (.12, .12, .13, 1); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .6; b = t.nodes['Background']; t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], g.inputs[0]); t.links.new(g.outputs[0], r.inputs[0]); b.inputs[0].default_value = (.55, .65, .8, 1); b.inputs[1].default_value = env; S.world = w
    if 'sun' not in bpy.data.objects: l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); l.data.energy = 4; l.data.angle = .01; l.data.color = (1, .93, .82); S.collection.objects.link(l); l.rotation_euler = sun; bpy.ops.mesh.primitive_plane_add(size=30); f = bpy.context.object; f.name = 'floor'; mt = bpy.data.materials.new('floor'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .12, .125, 1); mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; f.data.materials.append(mt)
    c = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); c.name = 'cam'
    if c.name not in S.collection.objects: S.collection.objects.link(c)
    S.camera = c; c.data.clip_start = .01
    for f, eye, to, lens in shots: c.location = eye; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24; c.data.lens = lens; c.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = f; bpy.ops.render.render(write_still=True); print('picture', f)
