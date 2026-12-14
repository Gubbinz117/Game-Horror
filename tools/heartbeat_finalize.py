"""Pick the best 'lub-dub' take (two clear thumps, quiet tail), low-pass, trim from first onset, write one WAV for Unity.
Usage: /data/venv/bin/python tools/heartbeat_finalize.py scratch/audio_ai Assets/Resources/Heartbeat"""
import sys, glob, os, numpy as np
sys.path.insert(0, "tools"); from audio_screen import load, save
src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
def lowpass(x, sr, hz):
    a = 1 - np.exp(-2 * np.pi * hz / sr); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s += a * (v - s); y[i] = s
    return y
best = None
for f in sorted(glob.glob(f"{src}/bs_heartbeat_*.flac")):
    x, sr = load(f); x = lowpass(x - x.mean(), sr, 220); w = int(sr * 0.04)
    env = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same")); thr = env.max() * 0.3; pk = []
    for i in range(1, len(env) - 1):
        if env[i] > thr and env[i] >= env[i - 1] and env[i] > env[i + 1] and (not pk or i - pk[-1] > 0.12 * sr): pk.append(i)
    on = next((i for i in range(len(env)) if env[i] > thr * 0.5), 0)
    seg = pk[:4]; rel = [round((p - on) / sr, 2) for p in seg]
    score = (2 if len(pk) >= 2 else 0) - abs((rel[1] - rel[0]) - 0.28 if len(rel) > 1 else 1) - (0.5 if len(pk) > 3 else 0)
    print(f.split("/")[-1], "peaks(s from onset):", rel, "score %.2f" % score)
    if best is None or score > best[0]: best = (score, x, sr, on, f)
_, x, sr, on, f = best
x = x[max(0, on - int(sr * 0.02)): max(0, on - int(sr * 0.02)) + int(sr * 0.6)].copy()
n = int(sr * 0.15); x[-n:] *= np.linspace(1, 0, n); x[:int(sr * 0.01)] *= np.linspace(0, 1, int(sr * 0.01))
save(f"{dst}/heartbeat.wav", x / (np.abs(x).max() + 1e-9) * 0.9, sr); print("picked", f, "->", f"{dst}/heartbeat.wav")
