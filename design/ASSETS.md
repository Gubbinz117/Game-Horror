# Asset log

Every promoted asset, so it can be regenerated.

| File | Workflow | Prompt | Seed | Date |
|---|---|---|---|---|
| Assets/Art/Models/bloodstrike/bloodstrike.fbx (+ Textures/bloodstrike/*, Materials/Bloodstrike.mat) | sdxl_img2img (denoise 0.4, drawing + style ref) → image_to_3d (TRELLIS 2, res 1536, remesh 768, 30k faces) → mesh_clean 20k tris → tools/bloodstrike_retouch.py (ivory teeth, deeper mouth, eye sizes, wet-look maps) | realistic horror creature, two round blood-red heads, huge grin, thick limbs crossing in an X (design/specs/bloodstrike.md) | 3D seed 101 | 2026-12-14 |
