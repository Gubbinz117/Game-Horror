"""Render an animation clip of a rigged FBX from a fixed 3/4 camera (headless Blender, Workbench) -> PNG frames.
  /opt/blender/blender -b -P tools/pose_render.py -- --in x_rigged.fbx --out scratch/anim/x_walk --action Walk [--n 16] [--res 440] [--az 35]
Stitch with tools/turntable_gif.py (expects t*.png)."""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return a[a.index(n) + 1] if n in a else d
src, out, act = arg("--in"), arg("--out"), arg("--action"); N = int(arg("--n", 16)); R = int(arg("--res", 440)); az = math.radians(float(arg("--az", 35)))
os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=src)
rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE"); ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
action = next(x for x in bpy.data.actions if x.name.split("|")[-1] == act); rig.animation_data_create(); rig.animation_data.action = action
f0, f1 = int(action.frame_range[0]), int(action.frame_range[1]); sc = bpy.context.scene
rig.update_tag(); bpy.context.view_layer.update(); sc.frame_set(f0 + 1); sc.frame_set(f0)   # make the depsgraph pick up the newly assigned action
pts = []
for fr_ in range(f0, f1 + 1, max(1, (f1 - f0) // 6)):                      # bounds over the whole clip so lunges stay in frame
    sc.frame_set(fr_); dg = bpy.context.evaluated_depsgraph_get()
    for o in ms:
        e = o.evaluated_get(dg); me = e.to_mesh(); pts += [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ctr = (mn + mx) / 2; size = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z) * 1.15
sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x = R; sc.render.resolution_y = int(R * 0.85)
sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "TEXTURE"; w = bpy.data.worlds.new("w"); w.color = (0.07, 0.06, 0.06); sc.world = w
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 55
d = size * float(arg("--dist", 1.7)); cam.location = ctr + Vector((math.sin(az) * d, -math.cos(az) * d, size * 0.25)); cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
for i in range(N):
    sc.frame_set(f0 + int((f1 - f0) * i / N)); sc.render.filepath = os.path.join(out, "t%03d.png" % i); bpy.ops.render.render(write_still=True)
print("rendered", N, act, "frames", f0, f1)
