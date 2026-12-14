# Workflows

ComfyUI workflows in **API format**, with `{{placeholders}}` that `tools/comfy_run.py` fills.

- `sdxl_txt2img.json`: reference/concept images and textures.
- `pixel_art.json`: SDXL + pixel-art LoRA, downscaled with nearest-neighbour to `{{pw}}`x`{{ph}}`.
- `image_to_3d.json`: **you create this one** (see below).

## Adding a workflow (e.g. image → 3D)
1. Build it in ComfyUI at http://127.0.0.1:8188. For 3D, install the TRELLIS 2 or Hunyuan3D nodes through Manager, or open one of the built-in 3D templates.
2. Make sure it runs once by hand.
3. Turn on dev mode options in settings if needed, then use **Workflow → Export (API)** and save it here.
4. Edit the JSON: replace the input image filename with `"{{image}}"` and the seed with `"{{seed}}"`.
5. Ask Claude to add a skill or update `model-3d`.
