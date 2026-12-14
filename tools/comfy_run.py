"""Run a ComfyUI API-format workflow with {{placeholders}} and save its outputs.

Usage:
  python3 tools/comfy_run.py workflows/pixel_art.json --set prompt="engineer, top-down" --out scratch/crew
  python3 tools/comfy_run.py workflows/image_to_3d.json --image scratch/ref/ship.png --out scratch/3d --timeout 3600

Placeholders: any string value "{{name}}" in the workflow is filled from --set name=value
(or the defaults below). --image uploads a file and fills {{image}}.
Prints only a short summary (saved file paths), to keep Claude's context small.
"""
import argparse, json, os, random, re, sys, time, urllib.parse, urllib.request, uuid

BASE = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")
DEFAULTS = {
    "negative": "blurry, text, watermark, signature, jpeg artifacts",
    "width": 1024, "height": 1024, "batch": 1,
    "pw": 128, "ph": 128,            # pixel-art output size (1024 / 8)
    "steps": 30, "cfg": 7.0,
    "prefix": "gf", "denoise": 0.65,
    "res": 1024, "remesh": 512, "faces": 20000, "tex": 2048,   # image_to_3d: shape res, mesh faces, texture size
}
PH = re.compile(r"\{\{(\w+)\}\}")


def typed(v):
    if isinstance(v, str):
        if re.fullmatch(r"-?\d+", v): return int(v)
        if re.fullmatch(r"-?\d+\.\d*", v): return float(v)
    return v


def fill(node, params, missing):
    if isinstance(node, dict):
        return {k: fill(v, params, missing) for k, v in node.items()}
    if isinstance(node, list):
        return [fill(v, params, missing) for v in node]
    if isinstance(node, str):
        whole = PH.fullmatch(node)
        if whole:
            key = whole.group(1)
            if key not in params: missing.add(key); return node
            return typed(params[key])
        def sub(m):
            if m.group(1) not in params: missing.add(m.group(1)); return m.group(0)
            return str(params[m.group(1)])
        return PH.sub(sub, node)
    return node


def http(path, data=None, headers=None):
    req = urllib.request.Request(BASE + path, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ComfyUI error {e.code} on {path}: {e.read().decode(errors='replace')[:1500]}")
    except urllib.error.URLError as e:
        sys.exit(f"Can't reach ComfyUI at {BASE} ({e.reason}). Is it running? (start.ps1)")


def upload(path):
    b = uuid.uuid4().hex
    with open(path, "rb") as f: data = f.read()
    name = os.path.basename(path)
    body = (f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
            f'Content-Type: application/octet-stream\r\n\r\n').encode() + data + \
           (f'\r\n--{b}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{b}--\r\n').encode()
    r = json.loads(http("/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={b}"}))
    return f"{r['subfolder']}/{r['name']}" if r.get("subfolder") else r["name"]


def find_files(obj):
    if isinstance(obj, dict):
        if "filename" in obj and obj.get("type") in ("output", None):
            yield obj
        for v in obj.values(): yield from find_files(v)
    elif isinstance(obj, list):
        for v in obj: yield from find_files(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workflow")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--image", help="local image to upload into {{image}}")
    ap.add_argument("--out", default="scratch")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--keep-loaded", action="store_true", help="don't free VRAM afterwards")
    a = ap.parse_args()

    params = dict(DEFAULTS, seed=random.randint(0, 2**31 - 1))
    for kv in a.set:
        k, _, v = kv.partition("=")
        params[k.strip()] = v
    if a.image:
        params["image"] = upload(a.image)

    with open(a.workflow, encoding="utf-8") as f:
        wf = json.load(f)
    missing = set()
    wf = fill(wf, params, missing)
    if missing:
        sys.exit(f"Missing values for: {', '.join(sorted(missing))}. Pass --set key=value.")

    r = json.loads(http("/prompt", json.dumps({"prompt": wf, "client_id": uuid.uuid4().hex}).encode(),
                        {"Content-Type": "application/json"}))
    pid = r["prompt_id"]
    print(f"queued {pid} (seed {params['seed']})", flush=True)

    t0 = time.time()
    while True:
        h = json.loads(http(f"/history/{pid}"))
        if pid in h:
            entry = h[pid]
            break
        if time.time() - t0 > a.timeout:
            sys.exit(f"timed out after {a.timeout}s - job may still be running in ComfyUI")
        time.sleep(3)

    status = entry.get("status", {})
    if status.get("status_str") == "error":
        msgs = [m for m in status.get("messages", []) if m[0] == "execution_error"]
        detail = msgs[0][1].get("exception_message", "") if msgs else ""
        sys.exit(f"workflow failed: {detail[:800]}")

    os.makedirs(a.out, exist_ok=True)
    saved = []
    for f in find_files(entry.get("outputs", {})):
        q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": "output"})
        data = http(f"/view?{q}")
        dest = os.path.join(a.out, f["filename"])
        with open(dest, "wb") as out: out.write(data)
        saved.append(f"{dest} ({len(data)//1024} KB)")

    if not a.keep_loaded:
        http("/free", json.dumps({"unload_models": True, "free_memory": True}).encode(),
             {"Content-Type": "application/json"})

    print(f"done in {int(time.time()-t0)}s, seed {params['seed']}")
    print("\n".join(saved) if saved else "no output files found")


if __name__ == "__main__":
    main()
