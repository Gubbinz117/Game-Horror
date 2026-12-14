"""Have the local coding model write (or fix) a source file from a short spec.
Claude writes the spec and checks the result via compile errors / git diff --stat,
instead of writing the code itself.

Write a new file:
  python3 tools/code_draft.py --spec "MonoBehaviour that drains oxygen in a room..." \
      --context Assets/Scripts/Room.cs --out Assets/Scripts/OxygenSystem.cs
Fix a file using compile errors (paste or save errors to a file first):
  python3 tools/code_draft.py --fix Assets/Scripts/OxygenSystem.cs --errors scratch/errors.txt
"""
import argparse, json, os, re, sys, time, urllib.request

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("LLM_CODE_MODEL", "qwen2.5-coder:7b")
SYSTEM = ("You are an expert Unity C# developer. Output ONLY the complete file contents, no explanations, "
          "no markdown fences. Follow Unity conventions: one public class per file named like the file, "
          "[SerializeField] private fields, no unused usings. Target the Unity version the context implies.")


def read(p, limit=20000):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()[:limit]


def strip_fences(s):
    s = s.strip()
    m = re.match(r"^```[\w#+-]*\n(.*?)\n```\s*$", s, re.S)
    return m.group(1) if m else s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", help="what the file should do")
    ap.add_argument("--out", help="file to create/overwrite")
    ap.add_argument("--fix", help="existing file to repair (overwritten)")
    ap.add_argument("--errors", help="file with compiler errors / failing test output")
    ap.add_argument("--context", nargs="*", default=[], help="related files to show the model")
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args()

    target = a.fix or a.out
    if not target or not (a.spec or a.fix):
        sys.exit("need --spec with --out, or --fix (optionally with --errors/--spec)")

    parts = []
    if a.fix:
        parts.append(f"Repair this file so it compiles and works. Keep its intent.\n=== {a.fix} ===\n{read(a.fix)}")
        if a.errors:
            parts.append(f"=== Errors ===\n{read(a.errors, 8000)}")
        if a.spec:
            parts.append(f"Extra instructions: {a.spec}")
    else:
        parts.append(f"Write the file {os.path.basename(a.out)}.\nSpec:\n{a.spec}")
    for c in a.context:
        parts.append(f"=== Context: {c} ===\n{read(c, 12000)}")

    body = {"model": a.model, "system": SYSTEM, "prompt": "\n\n".join(parts), "stream": False,
            "keep_alive": 0, "options": {"num_ctx": 16384, "temperature": 0.2}}
    t0 = time.time()
    req = urllib.request.Request(URL + "/api/generate", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            code = strip_fences(json.load(r).get("response", ""))
    except Exception as e:
        sys.exit(f"Ollama call failed ({e}). Is '{a.model}' pulled?")
    if not code.strip():
        sys.exit("model returned nothing")

    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\r\n" if target.endswith(".cs") else "\n") as f:
        f.write(code.rstrip() + "\n")
    print(f"wrote {target}: {code.count(chr(10)) + 1} lines in {int(time.time() - t0)}s")


if __name__ == "__main__":
    main()
