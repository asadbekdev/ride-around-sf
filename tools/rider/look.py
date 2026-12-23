"""Contact sheets of raw models, to choose from: Blender -b --python tools/rider/look.py -- out_dir uid [uid ...]"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; os.makedirs(out, exist_ok=True); R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'raw', 'models')
for u in a[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
    try: bpy.ops.import_scene.gltf(filepath=os.path.join(R, u + '.glb'))
    except Exception as e: print('FAILED', u, e); continue
    me = [o for o in S.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]; dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo; t = 0
    for o in me:
        e = o.evaluated_get(dg); t += len(o.data.polygons)
        for c in e.bound_box:
            p = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    arms = [o for o in S.objects if o.type == 'ARMATURE']; print('MODEL', u, 'faces', t, 'size', [round(v, 3) for v in hi - lo], 'meshes', [(o.name, len(o.data.polygons), [m.name for m in o.data.materials if m]) for o in me][:8], 'bones', [len(x.data.bones) for x in arms], [b.name for x in arms for b in x.data.bones][:12], 'images', [(i.name, tuple(i.size)) for i in bpy.data.images][:10])
    m = (lo + hi) / 2; r = (hi - lo).length / 2 or 1; S.render.engine = 'BLENDER_EEVEE'; S.render.resolution_x = S.render.resolution_y = 420; S.render.film_transparent = False
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .68, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7; S.world = w
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 3.5; l.rotation_euler = (.7, .3, .4); S.collection.objects.link(l); c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera = c; c.data.lens = 60; c.data.clip_start = r / 100; c.data.clip_end = r * 100; S.view_settings.view_transform = 'AgX'
    for k, d in enumerate([(0, -1, .15), (1, -.6, .5), (0, .3, 1)]):
        v = Vector(d).normalized(); c.location = m + v * r * 3.6; c.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = f'{out}/{u[:6]}_{k}.png'; bpy.ops.render.render(write_still=True)
