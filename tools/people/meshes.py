"""Blender step 1: thins every figure to three levels and writes plain arrays. Blender -b --factory-startup --python meshes.py -- <work folder>
Reads <work>/rb/src/**/<name>.fbx (Microsoft Rocketbox, MIT) and raw/models/*.glb (animals); writes <work>/lod/<name>_<level>.npz (game axes: x, y up, faces +z)."""
import bpy, sys, os, glob, math, numpy as np, mathutils
W = sys.argv[sys.argv.index('--') + 1]; ONLY = sys.argv[sys.argv.index('--') + 2:] ; os.makedirs(W + '/lod', exist_ok=True)
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'raw', 'models')
nm = lambda b: b.split(' ', 1)[1] if ' ' in b else b
def game(p): return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)
def clean(): bpy.ops.wm.read_factory_settings(use_empty=True)
def tris(o):
    o.data.calc_loop_triangles(); return len(o.data.loop_triangles)
def dump(o, name, lod, bones=None, rest=None, A=None, extra={}):
    m = o.data; M = np.array(o.matrix_world); m.calc_loop_triangles(); n = len(m.vertices); T = len(m.loop_triangles)
    co = np.zeros(n * 3, 'f4'); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    tl = np.zeros(T * 3, 'i4'); m.loop_triangles.foreach_get('loops', tl); tm = np.zeros(T, 'i4'); m.loop_triangles.foreach_get('material_index', tm); lv = np.zeros(len(m.loops), 'i4'); m.loops.foreach_get('vertex_index', lv)
    uv = np.zeros(len(m.loops) * 2, 'f4')
    if m.uv_layers: (m.uv_layers.active or m.uv_layers[0]).data.foreach_get('uv', uv)
    cn = np.zeros(len(m.loops) * 3, 'f4'); m.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); cn /= np.linalg.norm(cn, axis=1, keepdims=True) + 1e-9
    bi = np.zeros((n, 8), 'i4') - 1; bw = np.zeros((n, 8), 'f4')
    if bones is not None:
        vg = [bones.index(nm(g.name)) if nm(g.name) in bones else -1 for g in o.vertex_groups]
        for v in m.vertices:
            for k, (w, b) in enumerate(sorted(((e.weight, vg[e.group]) for e in v.groups if vg[e.group] >= 0 and e.weight > 0), reverse=True)[:8]): bi[v.index, k] = b; bw[v.index, k] = w
    np.savez(f'{W}/lod/{name}_{lod}.npz', co=game(co), tri=lv[tl].reshape(-1, 3), uv=uv.reshape(-1, 2)[tl].reshape(-1, 3, 2), nor=game(cn[tl]).reshape(-1, 3, 3), mat=tm, mats=[s.material.name if s.material else '' for s in o.material_slots], bi=bi, bw=bw, bones=bones or [], **extra); print('LOD', name, lod, n, T, game(co).min(0).round(3), game(co).max(0).round(3))
def thin(o, target):
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    for q in list(o.modifiers): o.modifiers.remove(q)
    t = tris(o)
    if t > target: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = target / t; bpy.ops.object.modifier_apply(modifier='d')
    if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for p in o.data.polygons: p.use_smooth = True
def cut(o, drop):       # delete faces for which drop(material name, mean uv, mean co) holds
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); uv = b.loops.layers.uv.active; names = [s.material.name for s in o.material_slots]
    kill = [f for f in b.faces if drop(names[f.material_index], sum((l[uv].uv for l in f.loops), mathutils.Vector((0, 0))) / len(f.loops), f.calc_center_median())]
    bmesh.ops.delete(b, geom=kill, context='FACES'); b.to_mesh(o.data); b.free()
def copy(o): q = o.copy(); q.data = o.data.copy(); bpy.context.scene.collection.objects.link(q); return q
for f in sorted(glob.glob(W + '/rb/src/**/*.fbx', recursive=True)):
    name = os.path.basename(f)[:-4]
    if ONLY and name not in ONLY: continue
    if name.startswith('Bird'): continue
    clean(); bpy.ops.import_scene.fbx(filepath=f); A = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); o = next(o for o in bpy.data.objects if o.type == 'MESH'); bones = [nm(b.name) for b in A.data.bones]
    rest = np.array([np.array(A.matrix_world @ b.matrix_local) for b in A.data.bones]); par = [bones.index(nm(b.parent.name)) if b.parent else -1 for b in A.data.bones]; X = dict(rest=rest, par=par); dog = name.startswith('Dog')
    if not dog:
        lash = lambda m, u, c: m.endswith('head') and u.x < .172 and u.y < .36 and name != 'Wood_Male_01' or m.endswith('head') and name == 'Wood_Male_01' and u.x < .12 and u.y < .36
        cut(o, lash)        # the inside of the mouth
    z = copy(o)
    if not dog and tris(z) > 6400: thin(z, 6400)
    dump(z, name, 0, bones, extra=X)
    q = copy(o)
    if not dog: cut(q, lambda m, u, c: m.endswith('head') and .17 < u.x < .36 and u.y < .2)       # eyeballs
    thin(q, 900 if dog else 1300); dump(q, name, 1, bones, extra=X)
    r = copy(o)
    if not dog: cut(r, lambda m, u, c: m.endswith('opacity') or m.endswith('head') and u.x < .36 and u.y < .2)
    thin(r, 140 if dog else 260); dump(r, name, 2, bones, extra=X)
