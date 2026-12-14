---
name: level-design
description: Design levels, rooms, maps and ship layouts as tile-grid JSON using the local LLM for drafts and tools/level_check.py for validation. Use for any layout or map work.
---
# Level design

Format and rules: see the docstring at the top of `tools/level_check.py`. Levels live in `design/levels/<name>.json`.

1. Write a short brief yourself (size, purpose, rooms, flow, difficulty) — 5-10 lines.
2. Draft locally:
   ```
   python3 tools/llm.py --json --task "<brief>. Output ONLY a JSON object in this exact format: <paste the format from level_check.py>" --files design/style.md --out design/levels/<name>.json
   ```
3. Validate and preview:
   ```
   python3 tools/level_check.py design/levels/<name>.json --png scratch/levels/<name>.png
   ```
4. Fix problems with small direct edits to the JSON (cheaper than regenerating). Re-check until OK.
5. Judge the layout with `python3 tools/look.py scratch/levels/<name>.png --ask "<design goals>: does this layout meet them? 3 lines"`; view the PNG yourself only if needed.
6. Commit the JSON. Previews stay in scratch/.

For FTL-style ships: rooms are floor areas walled off with doors between them; mark system rooms (weapons, engines, oxygen, medbay…) with their own legend characters and roles.

## Into Unity
When a layout is approved, copy it to `Assets/Data/Levels/<name>.json` (Unity loads it as a TextAsset) and build it in the editor through the unity MCP tools, or write a small loader script that instantiates tile prefabs from the JSON. Ask Andrew which he prefers the first time.
