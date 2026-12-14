---
name: sprites-from-3d
description: Render a 3D model into consistent pixel-art sprites from multiple angles using headless Blender. Use when a character, ship or prop needs several directions or a consistent look across frames.
---
# 3D → sprites (headless Blender)

```
blender -b -P tools/render_sprites.py -- --model Assets/Art/Models/<name>/<name>.fbx --out scratch/sprites/<name> --angles 8 --size 64 --elevation 90
```
- `--elevation 90` = straight top-down (FTL-style ships and crew); 30-45 for isometric.
- `--size` = sprite size in pixels. Edges are hard (no anti-aliasing); backgrounds are transparent.
- Check one frame, then promote the set to `Assets/Art/Sprites/<name>/` (pixel-art import settings apply automatically), refresh assets via MCP, and log it.
