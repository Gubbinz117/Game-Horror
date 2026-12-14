# Asset log

Every promoted asset, so it can be regenerated.

| File | Workflow | Prompt | Seed | Date |
|---|---|---|---|---|
| Assets/Art/Models/bloodstrike/bloodstrike.fbx (+ Textures/bloodstrike/*, Materials/Bloodstrike.mat) | sdxl_img2img (denoise 0.4, drawing + style ref) → image_to_3d (TRELLIS 2, res 1536, remesh 768, 30k faces) → mesh_clean 20k tris → tools/bloodstrike_retouch.py (ivory teeth, deeper mouth, eye sizes, wet-look maps) | realistic horror creature, two round blood-red heads, huge grin, thick limbs crossing in an X (design/specs/bloodstrike.md) | 3D seed 101 | 2026-12-14 |
| Assets/Art/Models/bloodstrike/bloodstrike_rigged.fbx, Assets/Animation/Bloodstrike.controller, Assets/Prefabs/Bloodstrike.prefab | tools/rig_bloodstrike.py (Blender: 17-bone rig + puddle bone, auto weights, Idle/Walk/Run/Attack/Roar/Hit/Death (melts into blood puddle)/Spawn (crawls out of it)) | n/a (procedural keyframes; two independent head/neck chains) | n/a | 2026-12-14 |
| Assets/Art/Models/hookcoil/hookcoil.fbx, hookcoil_rigged.fbx, Assets/Art/Textures/hookcoil/*, Assets/Prefabs/Hookcoil.prefab, Assets/Animation/Hookcoil.controller | design/source/hookcoil/ref.png → image_to_3d (TRELLIS 2, res 1536, remesh 768, 30k faces) → mesh_clean 20k tris → tools/rig_creature.py (design/rigs/hookcoil.json) → BuildMonster | n/a (from drawing) | 3D seed 101 | 2026-12-14 |
| Assets/Art/Models/crescentmaw/*, Assets/Art/Textures/crescentmaw/*, Assets/Prefabs/Crescentmaw.prefab, Assets/Animation/Crescentmaw.controller | design/source/crescentmaw/ref.png → image_to_3d (TRELLIS 2, res 1024, remesh 512, 30k faces; 1536 ran out of VRAM with Unity open) → mesh_clean 20k tris → rig_creature.py (design/rigs/crescentmaw.json) → BuildMonster | n/a (from drawing) | 3D seed 101 | 2026-12-14 |
