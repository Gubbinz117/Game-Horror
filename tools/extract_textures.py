"""Save the images used by a GLB/FBX's materials as PNGs (headless Blender).
  /opt/blender/blender -b -P tools/extract_textures.py -- --in model.glb --out Assets/Art/Textures/name --prefix name"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return a[a.index(n) + 1] if n in a else d
src, out, pre = arg("--in"), arg("--out"), arg("--prefix", "tex"); os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
(bpy.ops.import_scene.gltf if src.lower().endswith((".glb", ".gltf")) else bpy.ops.import_scene.fbx)(filepath=src)
seen = set()
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image and n.image.name not in seen:
            seen.add(n.image.name); role = n.image.name.replace(" ", "_")
            for l in n.outputs[0].links:
                tn = l.to_node.type; ts = l.to_socket.name.lower() if l.to_socket else ""
                role = "basecolor" if "base color" in ts else "normal" if tn == "NORMAL_MAP" else "emission" if "emission" in ts else "orm" if tn == "SEPARATE_COLOR" else role
            img = n.image; path = os.path.join(out, f"{pre}_{role}.png"); img.filepath_raw = path; img.file_format = "PNG"; img.save(); print("saved", path, img.size[0], img.size[1])
