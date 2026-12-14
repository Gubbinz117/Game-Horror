---
name: pixel-art
description: Make pixel-art sprites, tiles, icons and UI elements locally (SDXL + pixel-art LoRA in ComfyUI). Use for any 2D game art.
---
# Pixel art (local)

Run:
```
python3 tools/comfy_run.py workflows/pixel_art.json --set prompt="<subject>, <view>, simple background" --set batch=4 --set pw=64 --set ph=64 --set prefix=px_<name> --out scratch/pixel/<name>
```
- The model renders at 1024 and the workflow downsizes with nearest-neighbour. `pw`/`ph` = final sprite size: 1024/8=128 is the natural size; 64 or 32 for small sprites (more loss of detail).
- Judge results with the image-check skill (`tools/look.py`), not by viewing them. For many sprites, use one `tools/batch.py` job file.
- Keep a consistent style line in every prompt for the project (store it in `design/style.md` once chosen), e.g. `top-down, 3/4 view, limited palette, dark outline`.
- For characters needing many angles or animation frames with a consistent look, prefer the sprites-from-3d skill over generating each frame.
- Backgrounds: ask for `plain white background`; for clean transparency prefer the sprites-from-3d route.
- Keepers → `Assets/Art/Sprites/<group>/` (pixel-art import settings apply automatically), then refresh assets via the unity MCP tools and log in `design/ASSETS.md`.
