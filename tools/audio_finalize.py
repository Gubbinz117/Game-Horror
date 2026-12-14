"""Pick the darkest non-tonal take of each Stable Audio sound, soften/trim it and write WAVs for Unity.
Usage: /data/venv/bin/python tools/audio_finalize.py scratch/audio_ai Assets/Resources/Bloodstrike"""
import sys, glob, numpy as np
sys.path.insert(0, "tools"); from audio_screen import load, save
src, dst = sys.argv[1], sys.argv[2]
LEN = {"step_wet": 0.9, "drip": 0.7, "hit": 1.0, "attack_swing": 1.2, "roar": 3.2, "spawn": 5.0, "death": 5.0, "breath": 8.0, "ambience_drone": 18.0}
LP = {"step_wet": 1800, "drip": 2800, "hit": 2500, "attack_swing": 3000, "roar": 4000, "spawn": 3500, "death": 3500, "breath": 3000, "ambience_drone": 2000}
def lowpass(x, sr, hz):
    a = 1 - np.exp(-2 * np.pi * hz / sr); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s += a * (v - s); y[i] = s
    return y
def stats(x, sr):
    S = np.abs(np.fft.rfft(x * np.hanning(len(x)))) + 1e-9; fr = np.fft.rfftfreq(len(x), 1 / sr); return (S * fr).sum() / S.sum(), S.max() / S.mean()
def resample(x, f): return np.interp(np.arange(0, len(x) - 1, f), np.arange(len(x)), x).astype(np.float32)
for name, secs in LEN.items():
    takes = []
    for f in sorted(glob.glob(f"{src}/bs_{name}_*.flac")):
        x, sr = load(f); cen, ton = stats(x[: int(sr * secs)], sr); takes.append((cen + (4000 if ton > 3000 else 0), x, sr))
    takes.sort(key=lambda t: t[0]); outs = []
    for k, (_, x, sr) in enumerate(takes):
        x = x - x.mean(); x = lowpass(x, sr, LP[name]); x = x[: int(sr * secs)]
        if name in ("step_wet", "drip", "hit", "attack_swing"):          # one-shots: fade edges
            n = int(sr * 0.03); x[-n * 4:] *= np.linspace(1, 0, n * 4); x[:n // 3] *= np.linspace(0, 1, n // 3)
        elif name in ("breath", "ambience_drone"):                                         # seamless loop: crossfade tail into head
            n = int(sr * 0.6); x = x.copy(); x[:n] = x[:n] * np.linspace(0, 1, n) + x[-n:] * np.linspace(1, 0, n); x = x[:-n]
        else: n = int(sr * 0.3); x[-n:] *= np.linspace(1, 0, n)
        outs.append((x / (np.abs(x).max() + 1e-9) * 0.85, sr))
    if name in ("step_wet", "drip"):                                    # need 4 variants: 3 takes + one pitch-shifted copy
        outs = outs[:3] + [(resample(outs[0][0], 1.12), outs[0][1])]
        for i, (x, sr) in enumerate(outs): save(f"{dst}/{name}_{i}.wav", x, sr)
    else:
        save(f"{dst}/{'breath_loop' if name == 'breath' else name}.wav", *outs[0])
    print(name, "picked take with centroid-score %.0f of %d takes" % (takes[0][0], len(takes)))
