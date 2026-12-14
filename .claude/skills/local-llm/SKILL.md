---
name: local-llm
description: Delegate text work to the free local LLM (Ollama) to save tokens — summarising files, drafting docs, item/enemy/dialogue lists, bulk renaming plans, first-pass code review. Use before reading many or large files yourself.
---
# Local LLM (Ollama)

```
python3 tools/llm.py --task "<clear, narrow instruction>" --files <paths or globs> --out scratch/llm/<name>.md
```
- Add `--json` when you need structured output, and describe the exact shape in the task.
- The tool reads files itself and only prints a short preview. Read the output file only if you need more.
- Good for: summaries, lists, flavour text, dialogue drafts, boilerplate, checking a file against a checklist.
- Not for: architecture decisions, tricky bugs, anything needing judgement — do those yourself.
- It's a small (~8B) model: give one task at a time, with an example of the output you want.
- It unloads itself after each call (keep_alive 0), so it never competes with ComfyUI for VRAM.
