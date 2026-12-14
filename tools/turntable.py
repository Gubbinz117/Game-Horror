"""Headless Blender turntable of a model (GLB/FBX), textured Workbench render, 24 frames -> PNGs in --out.
  /opt/blender/blender -b -P tools/turntable.py -- --in model.glb --out scratch/turn/name [--frames 24] [--res 480]
Then tools/turntable_gif.py <dir> <out.gif> stitches them."""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return a[a.index(n) + 1] if n in a else d
src, out = arg("--in"), arg("--out"); N = int(arg("--frames", 24)); R = int(arg("--res", 480)); os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith((".glb", ".gltf")): bpy.ops.import_scene.gltf(filepath=src)
else: bpy.ops.import_scene.fbx(filepath=src)
ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
dg = bpy.context.evaluated_depsgraph_get(); pts = []
for o in ms:
    e = o.evaluated_get(dg); me = e.to_mesh(); pts += [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ctr = (mn + mx) / 2; size = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
piv = bpy.data.objects.new("piv", None); bpy.context.scene.collection.objects.link(piv); piv.location = ctr; bpy.context.view_layer.update()
for o in bpy.context.scene.objects:
    if o.type in ("MESH", "ARMATURE") and o.parent is None: o.parent = piv; o.matrix_parent_inverse = piv.matrix_world.inverted()
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x = R; sc.render.resolution_y = int(R * 1.15)
sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "TEXTURE"; sc.display.shading.show_shadows = True
sc.render.film_transparent = False; w = bpy.data.worlds.new("w"); w.color = (0.07, 0.06, 0.06); sc.world = w
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60; d = size * 2.6; cam.location = ctr + Vector((0, -d, size * 0.12)); 
dirv = ctr - cam.location; cam.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
for i in range(N):
    piv.rotation_euler = (0, 0, math.radians(360 * i / N)); sc.render.filepath = os.path.join(out, "t%03d.png" % i); bpy.ops.render.render(write_still=True)
print("rendered", N, "frames to", out, "extents", [round(v, 2) for v in (mx - mn)])
