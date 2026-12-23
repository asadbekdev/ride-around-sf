"""Pictures of a candidate model: Blender -b --python tools/cars/sheet.py -- out_dir a.glb b.glb ...   (three-quarter front, rear, side)"""
import bpy, sys, math, os, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]
for f in a[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); me = [o for o in bpy.data.objects if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in me for c in o.bound_box]; lo = Vector(map(min, zip(*pts))); hi = Vector(map(max, zip(*pts))); c = (lo + hi) / 2; r = (hi - lo).length / 2
    print('MODEL', os.path.basename(f)[:8], 'size', [round(v, 3) for v in hi - lo], 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in me))
    for o in me: print('   ', o.name[:40], len(o.data.polygons), [round(v, 2) for v in o.dimensions], [m.name[:24] if m else None for m in o.data.materials][:14])
    print('   images', [(i.name[:30], tuple(i.size)) for i in bpy.data.images if i.size[0]])
    s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_x = 640; s.render.resolution_y = 400; s.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .7, .85, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 3; l.rotation_euler = (.8, .3, .6); s.collection.objects.link(l); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 60; cam.data.clip_end = 1e5; cam.data.clip_start = r / 100
    for n, (yaw, pit) in enumerate(((35, 18), (215, 18), (90, 8), (0, 8))):
        d = Vector((math.sin(math.radians(yaw)) * math.cos(math.radians(pit)), -math.cos(math.radians(yaw)) * math.cos(math.radians(pit)), math.sin(math.radians(pit)))); cam.location = c + d * r * 3.4; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = os.path.join(out, f'{os.path.basename(f)[:8]}_{n}.png'); bpy.ops.render.render(write_still=True)
