---
name: reference-art
description: Generate concept art, reference images, mood boards and textures locally with ComfyUI (SDXL). Use whenever the game needs a reference or concept image, before 3D or pixel work.
---
# Reference art (local, SDXL)

Run:
```
python3 tools/comfy_run.py workflows/sdxl_txt2img.json --set prompt="<prompt>" --set batch=4 --set prefix=ref_<name> --out scratch/ref/<name>
```
- Write prompts as: subject, view, style, lighting, palette. E.g. `small sci-fi scout ship interior, top-down cutaway, clean flat colours, retro sci-fi, muted teal and orange palette`.
- For 3D input images: single object, plain light-grey background, centred, whole object visible, three-quarter view.
- Tileable textures: add `seamless tileable texture, flat lighting` and use 1024x1024.
- Sizes: keep width/height at multiples of 64, max 1024 on this GPU.
- Generate 4, judge them with the image-check skill (`tools/look.py`), re-roll with a tweaked prompt. For many images, put the jobs in one `tools/batch.py` file.
- Keepers → `Assets/Art/Reference/<group>/`, logged in `design/ASSETS.md` with prompt and seed.
