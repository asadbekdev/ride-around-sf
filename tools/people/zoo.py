"""Blender step 1b: animals from raw/models (see docs/people.md for authors). Turns them to face +z, gives them their real size, thins them. Same output as meshes.py. The dogs come with the people (Rocketbox, meshes.py)."""
import bpy, sys, os, glob, math, numpy as np, mathutils
sys.argv.append('--none'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); W = sys.argv[sys.argv.index('--') + 1]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meshes.py')).read().split("for f in sorted(glob.glob(W + '/rb/src")[0]; exec(src)
os.makedirs(W + '/tex', exist_ok=True)
#        file, name, turn about z (degrees), scale (x, y, z after turning), lift, triangles per level
Z = [('4383b3f8', 'pigeon', 0, (.0215,) * 3, 0, (1400, 700, 130)), ('dd79fddb', 'gull', 0, (.215,) * 3, 1.0 * .215, (3600, 900, 150)), ('dc42ffc8', 'gullfly', 90, (.67,) * 3, 0, (2600, 700, 110)),
     ('dc42ffc8', 'pigeonfly', 90, (.33, .37, .46), 0, (1300, 420, 80)), ('dc42ffc8', 'parrot', 90, (.25, .31, .42), 0, (1300, 420, 80)), ('0525b008', 'sealion', 180, (1.05,) * 3, .527 * 1.05, (5200, 1100, 220))]
for file, name, rot, sc, lift, target in Z:
    clean(); bpy.ops.import_scene.gltf(filepath=glob.glob(f'{RAW}/{file}*.glb')[0]); bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
        elif o.type == 'ARMATURE': o.data.pose_position = 'REST'
    bpy.context.view_layer.update(); M = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in M:
        o.data = o.data.copy(); mw = o.matrix_world.copy(); o.modifiers.clear(); o.parent = None; o.data.transform(mw); o.matrix_world = mathutils.Matrix(); o.data.materials[0].name = f'{name}_{len([1 for q in M if q.data.materials[0].name.startswith(name)])}'
    mats = []
    for o in M:
        mt = o.data.materials[0]
        img = next((q.image for q in mt.node_tree.nodes if q.type == 'TEX_IMAGE' and q.image and any(l.to_socket.name == 'Base Color' for s in q.outputs for l in s.links)), None)
        if img: img.save(filepath=f'{W}/tex/{mt.name}.png')
        print(name, mt.name, len(o.data.vertices), img and img.name)
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in M: o.select_set(True)
    bpy.context.view_layer.objects.active = M[0]
    if len(M) > 1: bpy.ops.object.join()
    o = M[0]; X = mathutils.Matrix.Translation((0, 0, lift)) @ mathutils.Matrix.Diagonal((*sc, 1)) @ mathutils.Matrix.Rotation(math.radians(rot), 4, 'Z'); o.data.transform(X)
    b = np.array([v.co for v in o.data.vertices]); mid = -(b[:, :].min(0) + b.max(0)) / 2; mid[2] = 0; o.data.transform(mathutils.Matrix.Translation(mid))
    if o.data.has_custom_normals:
        bpy.context.view_layer.objects.active = o; bpy.ops.mesh.customdata_custom_splitnormals_clear()
    import bmesh; bb = bmesh.new(); bb.from_mesh(o.data); bmesh.ops.remove_doubles(bb, verts=bb.verts, dist=max(sc) * 1e-4); bb.to_mesh(o.data); bb.free()
    for p in o.data.polygons: p.use_smooth = True
    for l, t in enumerate(target): q = copy(o); thin(q, t); dump(q, name, l)
