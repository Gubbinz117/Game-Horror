"""Clean up an AI-generated mesh for Unity (headless Blender): join parts, merge
duplicate vertices, decimate to a triangle budget, fix normals, apply transforms,
centre on the floor, export FBX (Unity's native format, textures embedded).

Usage:
  blender -b -P tools/mesh_clean.py -- --model scratch/3d/ship/m3d_ship_00001_.glb --out Assets/Art/Models/ship/ship.fbx --tris 5000
Prints before/after triangle counts only.
"""
import argparse, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--out", required=True, help=".fbx (recommended for Unity) or .glb")
ap.add_argument("--tris", type=int, default=5000, help="target triangle count")
ap.add_argument("--size", type=float, default=0.0, help="scale so the largest side is this many metres (0 = keep)")
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(a.model)[1].lower()
{".glb": lambda: bpy.ops.import_scene.gltf(filepath=a.model),
 ".gltf": lambda: bpy.ops.import_scene.gltf(filepath=a.model),
 ".obj": lambda: bpy.ops.wm.obj_import(filepath=a.model),
 ".fbx": lambda: bpy.ops.import_scene.fbx(filepath=a.model)}.get(ext, lambda: sys.exit(f"unsupported {ext}"))()

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    sys.exit("no meshes in model")

# Unparent (keep transforms) and join into one object
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
for o in list(bpy.context.scene.objects):
    if o is not obj:
        bpy.data.objects.remove(o, do_unlink=True)

def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

before = tri_count(obj)

# Merge duplicates, decimate, normals
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
if tri_count(obj) > a.tris:
    mod = obj.modifiers.new("decimate", "DECIMATE")
    mod.ratio = max(0.001, a.tris / tri_count(obj))
    bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.ops.object.shade_smooth()

# Scale, apply transforms, put origin at bottom centre
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
dims = obj.dimensions
if a.size > 0 and max(dims) > 0:
    s = a.size / max(dims)
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)
pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
bottom = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2,
                 (min(p.y for p in pts) + max(p.y for p in pts)) / 2,
                 min(p.z for p in pts)))
bpy.context.scene.cursor.location = bottom
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
obj.location = (0, 0, 0)
obj.name = os.path.splitext(os.path.basename(a.out))[0]

os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
if a.out.lower().endswith(".fbx"):
    bpy.ops.export_scene.fbx(filepath=a.out, use_selection=False, apply_scale_options="FBX_SCALE_UNITS",
                             path_mode="COPY", embed_textures=True, axis_forward="-Z", axis_up="Y")
else:
    bpy.ops.export_scene.gltf(filepath=a.out, export_format="GLB")
print(f"{before} -> {tri_count(obj)} tris, size {tuple(round(d, 2) for d in obj.dimensions)} m, saved {a.out}")
