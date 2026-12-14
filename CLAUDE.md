# Unity game project — Claude is the director

You plan, review and integrate. Free local AI in this container does the heavy work.
You run inside the GameForge Docker container; `/workspace` is the Unity project, which Andrew also has open in the Unity Editor on Windows.
Hardware: RTX 5060 Laptop (8 GB VRAM), 16 GB RAM. Speed doesn't matter; tokens do.

## LOCAL-FIRST (most important rule)
Andrew's Claude usage limits are the scarce resource; local compute is free and time doesn't matter.
Your job is to **plan, decide, and check short results**. Everything else goes to local models:

| Work | Do it with | You only read |
|---|---|---|
| Writing/fixing C# | `tools/code_draft.py` (local coder) | `git diff --stat`, compile errors |
| Reading/summarising files, docs, logs | `tools/llm.py` | its short preview |
| Lists, names, dialogue, item/enemy data, docs | `tools/llm.py --json` | the file only if needed |
| Judging images (quality, defects, picking best) | `tools/look.py` (local vision) | one line per image |
| Many generations | one `tools/batch.py` job file | the summary lines |
| Images, sprites, 3D | ComfyUI via `tools/comfy_run.py` | saved file paths |

| Sound effects, ambience | Stable Audio Open via `tools/make_sounds_ai.py` (ComfyUI `workflows/audio_sfx.json`) | file names only |

Rules:
- **Always use a specialised local AI when one exists that runs on this hardware (8 GB VRAM)** — audio, animation, image, 3D, vision, text, anything. If no suitable model is installed, search for one (Hugging Face, ComfyUI nodes), download it, and add it to the table above. Never hand-synthesise or hand-write what a specialised local model does better, and never use cloud generation (e.g. `generate_audio`, `generate_image`) unless Andrew asks.
- Before doing any task yourself, ask: can a local model draft it? If yes, delegate and review.
- Write short specs (5-15 lines), not long prompts. Reuse spec files in `design/specs/`.
- Code loop: spec → `code_draft.py` → refresh/compile via Unity MCP → if errors, save only the errors to `scratch/errors.txt` and run `code_draft.py --fix` (up to 3 rounds) → only then step in yourself, and fix just the broken part.
- Don't view images yourself unless `look.py` can't decide; then view one small thumbnail.
- Ask Unity MCP for errors/warnings only, not the full console or full hierarchy dumps.
- Don't re-read files you've already seen this session; don't paste large outputs back.
- Handle architecture, game design decisions, tricky bugs and final review yourself.

## Unity
- Engine: Unity (version in `ProjectSettings/ProjectVersion.txt`). Andrew's editor runs on the Windows host.
- You control the editor through the **unity** MCP server (MCP for Unity): read the console, refresh assets, create and edit GameObjects, scenes, prefabs and materials, run play mode and tests. Prefer these tools over hand-editing `.unity` / `.prefab` / `.asset` YAML.
- If the unity tools are missing or fail: the editor is closed or not connected. Ask Andrew to open the project and check Window > MCP for Unity shows connected. Carry on with file-only work meanwhile.
- C# goes in `Assets/Scripts/` (editor-only code in `Assets/Editor/`). After writing scripts, refresh/compile via MCP and read the console; fix all errors before moving on.
- `.meta` files: never write them by hand. After adding files under `Assets/`, refresh assets via MCP so Unity creates them, then commit assets **together with** their `.meta` files.
- Never touch `Library/`, `Temp/`, `Logs/`, `UserSettings/`.

## Specialists (see .claude/skills/)
| Need | Skill | Runs on |
|---|---|---|
| Concept / reference images, textures | reference-art | ComfyUI (SDXL) |
| Sprites, tiles, icons | pixel-art | ComfyUI (SDXL + pixel-art LoRA) |
| 3D models from an image | model-3d | ComfyUI (TRELLIS 2 / Hunyuan3D) + Blender cleanup |
| 3D model → sprite sheet | sprites-from-3d | Blender (headless) |
| Level / room / ship layouts | level-design | local LLM + tools/level_check.py |
| Summaries, drafts, bulk text, first-pass reviews | local-llm | Ollama |

## Token rules
- Delegate before doing. Bulk reading, summarising, boilerplate and first drafts go to `tools/llm.py`, which reads files itself and writes results to disk. Read only its short output.
- Never open large generated files (images, meshes, logs) unless needed. Check names and sizes first; view one small image only when judging quality.
- Keep job specs short: prompt, seed, output path.

## GPU rules (8 GB)
- One GPU job at a time. Never run a ComfyUI job and an Ollama job together.
- After a batch: `python3 tools/gpu_free.py` (batch.py does this automatically).
- Out-of-memory: free the GPU, lower resolution or batch, retry once, then tell Andrew.

## Asset flow
1. Generate into `scratch/` (git-ignored, outside Assets so Unity ignores it).
2. Review and pick keepers.
3. Promote into `Assets/Art/<Sprites|Models|Textures|Reference>/<group>/` with clear names. Anything under `Assets/Art/Sprites` gets pixel-art import settings automatically (`Assets/Editor/GameForgeImport.cs`).
4. Refresh assets via MCP, check the console.
5. Log each promoted asset in `design/ASSETS.md`: file, workflow, prompt, seed, date.

## Git
- Commit after each promoted batch or working feature (`art: add 8 crew sprites`, `feat: room oxygen system`).
- Push at the end of each session and after milestones.
- Never commit `scratch/`, model weights or secrets. Big binaries go through Git LFS automatically.
- Ask before force-pushing, deleting branches or rewriting history.
