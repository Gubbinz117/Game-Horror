"""Hand a text task to the local LLM (Ollama). It reads the files itself and writes
the answer to disk, so Claude only sees a short preview.

Usage:
  python3 tools/llm.py --task "Summarise the design decisions" --files design/*.md --out scratch/summary.md
  python3 tools/llm.py --task "Write 20 crew names and one-line bios as JSON" --json --out scratch/crew.json
"""
import argparse, glob, json, os, sys, time, urllib.request

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("GAMEFORGE_LLM", "qwen3:8b")
MAX_CHARS = 48000  # ~12k tokens of input, fits a 16k context on 8 GB


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--system", default="You are a precise assistant for a game project. Answer only with what was asked.")
    ap.add_argument("--out", help="write the answer here (recommended)")
    ap.add_argument("--json", action="store_true", help="force JSON output")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--ctx", type=int, default=16384)
    ap.add_argument("--preview", type=int, default=400, help="chars of answer to print")
    a = ap.parse_args()

    paths = [p for pat in a.files for p in (glob.glob(pat, recursive=True) or [pat])]
    parts, total = [], 0
    for p in paths:
        try:
            with open(p, encoding="utf-8", errors="replace") as f: txt = f.read()
        except OSError as e:
            sys.exit(f"can't read {p}: {e}")
        if total + len(txt) > MAX_CHARS:
            txt = txt[: max(0, MAX_CHARS - total)]
            print(f"warning: input truncated at {p}", file=sys.stderr)
        parts.append(f"=== FILE: {p} ===\n{txt}")
        total += len(txt)
        if total >= MAX_CHARS: break

    prompt = a.task + ("\n\n" + "\n\n".join(parts) if parts else "")
    body = {"model": a.model, "prompt": prompt, "system": a.system, "stream": False,
            "keep_alive": 0, "think": False, "options": {"num_ctx": a.ctx}}
    if a.json: body["format"] = "json"

    t0 = time.time()
    req = urllib.request.Request(URL + "/api/generate", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            ans = json.load(r).get("response", "")
    except Exception as e:
        sys.exit(f"Ollama call failed ({e}). Is Ollama running and is '{a.model}' pulled?")

    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f: f.write(ans)
        print(f"wrote {a.out} ({len(ans)} chars, {int(time.time()-t0)}s, {len(paths)} files in)")
        print("preview:", ans[: a.preview].replace("\n", " "))
    else:
        print(ans)


if __name__ == "__main__":
    main()
