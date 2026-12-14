---
name: code-draft
description: Get the free local coding model to write or fix Unity C# scripts from a short spec, with Unity compile errors fed back automatically. Use for ANY new script or routine code change before writing code yourself.
---
# Local code drafting (Unity C#)

1. Write a spec to `design/specs/<Name>.md` (template in `design/specs/README.md`), 5-15 lines.
2. Draft:
   ```
   python3 tools/code_draft.py --spec "$(cat design/specs/<Name>.md)" --context <1-3 related scripts> --out Assets/Scripts/<Name>.cs
   ```
3. Refresh/compile via the unity MCP tools; request errors only.
4. If errors: write just the error lines to `scratch/errors.txt`, then
   ```
   python3 tools/code_draft.py --fix Assets/Scripts/<Name>.cs --errors scratch/errors.txt
   ```
   Repeat up to 3 times.
5. Still failing: read only the lines the errors point to and fix them yourself.
6. Check with `git diff --stat`; skim the file only for risky logic (save/load, networking, anything destructive).
7. Commit the script, its `.meta` and the spec together.

Keep specs per file; give context files sparingly (they cost the local model context, not your tokens).
