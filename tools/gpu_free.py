"""Free GPU memory: unload ComfyUI models and any loaded Ollama models."""
import json, os, urllib.request

COMFY = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r: return r.read()


try:
    post(COMFY + "/free", {"unload_models": True, "free_memory": True})
    print("ComfyUI: freed")
except Exception as e:
    print(f"ComfyUI: skipped ({e})")

try:
    with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=10) as r:
        models = [m["name"] for m in json.load(r).get("models", [])]
    for m in models:
        post(OLLAMA + "/api/generate", {"model": m, "keep_alive": 0})
    print(f"Ollama: unloaded {models or 'nothing'}")
except Exception as e:
    print(f"Ollama: skipped ({e})")
