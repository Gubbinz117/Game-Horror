"""Render a 3D model to crisp sprites from several angles (headless Blender, CPU Cycles).

Usage:
  blender -b -P tools/render_sprites.py -- --model Assets/Art/Models/ship/ship.fbx --out scratch/sprites/ship --angles 8 --size 64 --elevation 90
--elevation 90 = straight top-down (FTL-style); 30-45 = isometric-ish.
CPU rendering is used because GPU graphics isn't available inside Docker on Windows; sprites are tiny so it's quick.
"""
import argparse, math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--angles", type=int, default=8)
ap.add_argument("--size", type=int, default=64)
ap.add_argument("--elevation", type=float, default=35.0)
ap.add_argument("--margin", type=float, default=1.15)
ap.add_argument("--samples", type=int, default=16)
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
ext = os.path.splitext(a.model)[1].lower()
if ext in (".glb", ".gltf"):
    bpy.ops.import_scene.gltf(filepath=a.model)
elif ext == ".obj":
    bpy.ops.wm.obj_import(filepath=a.model)
elif ext == ".fbx":
    bpy.ops.import_scene.fbx(filepath=a.model)
else:
    sys.exit(f"unsupported model type {ext}")

meshes = [o for o in scene.objects if o.type == "MESH"]
if not meshes:
    sys.exit("no meshes in model")
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
centre, extent = (mn + mx) / 2, max(mx - mn)

pivot = bpy.data.objects.new("pivot", None)
scene.collection.objects.link(pivot)
for o in [o for o in scene.objects if o.parent is None and o is not pivot]:
    o.location -= centre
    o.parent = pivot
s = 2.0 / extent
pivot.scale = (s, s, s)

# Camera
cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 2.0 * math.sqrt(2) * a.margin
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
e = math.radians(a.elevation)
cam.location = Vector((0, -10 * math.cos(e), 10 * math.sin(e)))
cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# Lighting: key sun + soft ambient
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
scene.collection.objects.link(sun)
world = bpy.data.worlds.new("world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
scene.world = world

# Render: CPU Cycles, hard pixel edges, transparent background
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = a.samples
scene.cycles.use_denoising = False
r.filter_size = 0.01                     # no anti-aliasing blur -> crisp pixels
r.film_transparent = True
r.resolution_x = r.resolution_y = a.size
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"

os.makedirs(a.out, exist_ok=True)
name = os.path.splitext(os.path.basename(a.model))[0]
for i in range(a.angles):
    pivot.rotation_euler = (0, 0, 2 * math.pi * i / a.angles)
    r.filepath = os.path.join(os.path.abspath(a.out), f"{name}_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
print(f"rendered {a.angles} sprites to {a.out}")
