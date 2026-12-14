---
name: model-3d
description: Turn a reference image into a game-ready 3D model locally (TRELLIS 2 or Hunyuan3D in ComfyUI), clean it up headlessly in Blender and bring it into Unity. Use for props, ships, characters and environment pieces.
---
# Image → 3D → Unity (local)

Needs `workflows/image_to_3d.json` (see workflows/README.md). If missing, stop and tell Andrew how to create it.

1. Input image (reference-art skill): one object, plain background, three-quarter view.
2. Free the GPU: `python3 tools/gpu_free.py`
3. Generate (several minutes on 8 GB):
   ```
   python3 tools/comfy_run.py workflows/image_to_3d.json --image scratch/ref/<name>/<file>.png --set prefix=m3d_<name> --out scratch/3d/<name> --timeout 3600
   ```
   Out of memory → ask Andrew to set `COMFY_ARGS=--lowvram` in `.env` and restart, or lower the workflow resolution.
4. Clean up and export for Unity:
   ```
   blender -b -P tools/mesh_clean.py -- --model scratch/3d/<name>/<file>.glb --out Assets/Art/Models/<name>/<name>.fbx --tris 5000 --size 2
   ```
   Budgets: props 2-5k tris, ships/hero items 10-20k. `--size` = largest side in metres.
5. Refresh assets via the unity MCP tools, check the console, then place it in a test scene or make a prefab if asked. Judge it with a scene/game-view screenshot, not by reading the mesh.
6. Log in `design/ASSETS.md`, commit the FBX with its `.meta` files (FBX goes through Git LFS).
