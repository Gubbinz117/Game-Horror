"""Ask the local vision model about images, so Claude doesn't spend tokens viewing them.

  python3 tools/look.py scratch/pixel/crew/*.png --ask "Rate each 1-10 for clean pixel art of a crew member; flag any with text, blur or cropped bodies"
  python3 tools/look.py scratch/levels/ship.png --ask "Describe the room layout in 3 lines"
Prints one short answer per image (or one for all with --together).
"""
import argparse, base64, glob, json, os, sys, urllib.request

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("LLM_VISION_MODEL", "qwen2.5vl:7b")


def ask(model, prompt, paths):
    imgs = []
    for p in paths:
        with open(p, "rb") as f:
            imgs.append(base64.b64encode(f.read()).decode())
    body = {"model": model, "prompt": prompt, "images": imgs, "stream": False, "keep_alive": 0,
            "options": {"num_ctx": 8192, "temperature": 0.1}}
    req = urllib.request.Request(URL + "/api/generate", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.load(r).get("response", "").strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("--ask", required=True)
    ap.add_argument("--together", action="store_true", help="send all images in one request (compare/choose)")
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args()

    paths = sorted({p for pat in a.images for p in (glob.glob(pat) or [pat]) if os.path.isfile(p)})
    if not paths:
        sys.exit("no images found")
    prompt = a.ask + "\nAnswer briefly (max 3 lines per image)."
    try:
        if a.together:
            names = "\n".join(f"Image {i+1}: {os.path.basename(p)}" for i, p in enumerate(paths))
            print(ask(a.model, f"{names}\n\n{prompt}", paths))
        else:
            for p in paths:
                print(f"{os.path.basename(p)}: {ask(a.model, prompt, [p])}")
    except Exception as e:
        sys.exit(f"vision call failed ({e}). Is '{a.model}' pulled?")


if __name__ == "__main__":
    main()
