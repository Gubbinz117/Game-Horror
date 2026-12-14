# Workflows

ComfyUI workflows in **API format**, with `{{placeholders}}` that `tools/comfy_run.py` fills.

- `sdxl_txt2img.json`: reference/concept images and textures.
- `sdxl_img2img.json`: restyle an existing image/drawing (`--image`, `--set denoise=0.5..0.8`; lower = closer to the source). Use width=768 height=1024 for portrait drawings.
- `pixel_art.json`: SDXL + pixel-art LoRA, downscaled with nearest-neighbour to `{{pw}}`x`{{ph}}`.
- `image_to_3d.json`: TRELLIS 2 image → textured GLB (int8 model, shape res `{{res}}`=1024, `{{faces}}`=20000, `{{tex}}`=2048; override with `--set`). Needs these files in ComfyUI `models/` (Hugging Face `Comfy-Org/TRELLIS.2`, `Comfy-Org/Pixal3D`, `Comfy-Org/BiRefNet`):
  - `diffusion_models/trellis_2_int8_convrot.safetensors` (4.9 GB)
  - `vae/trellis_2_shape_vae_bf16.safetensors`, `vae/trellis_2_texture_vae_bf16.safetensors`
  - `clip_vision/dino_v3_L_naf_fp32.safetensors`
  - `background_removal/birefnet.safetensors`
  Out of VRAM: `--set res=768 --set tex=1024`.

## Adding a workflow (e.g. image → 3D)
1. Build it in ComfyUI at http://127.0.0.1:8188. For 3D, install the TRELLIS 2 or Hunyuan3D nodes through Manager, or open one of the built-in 3D templates.
2. Make sure it runs once by hand.
3. Turn on dev mode options in settings if needed, then use **Workflow → Export (API)** and save it here.
4. Edit the JSON: replace the input image filename with `"{{image}}"` and the seed with `"{{seed}}"`.
5. Ask Claude to add a skill or update `model-3d`.
