"""Procedural horror sound effects, fully local (numpy + wave). Usage: /data/venv/bin/python tools/make_sounds.py <outdir>"""
import sys, wave, numpy as np
SR = 44100
rng = np.random.default_rng(7)
def lp(x, a):                       # one-pole low-pass, a in (0,1): smaller = darker
    y = np.empty_like(x); s = 0.0; a = np.broadcast_to(a, x.shape)
    for i, v in enumerate(x): s += a[i] * (v - s); y[i] = s
    return y
def t(d): return np.arange(int(SR * d)) / SR
def norm(x, g=0.8): return (x / (np.abs(x).max() + 1e-9) * g).astype(np.float32)
def save(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
def squelch(d, seed):
    r = np.random.default_rng(seed); tt = t(d)
    n = lp(r.standard_normal(len(tt)), 0.12 + 0.1 * r.random())
    f = 140 + 90 * r.random(); sweep = f * (1 - 0.5 * tt / d)               # falling bubble pop
    pop = np.sin(2 * np.pi * np.cumsum(sweep) / SR) * np.exp(-tt * 28)
    env = np.exp(-tt * 9) * (1 - np.exp(-tt * 400))
    return norm(n * env * 0.9 + pop * 0.7, 0.7)
def drip(seed):
    r = np.random.default_rng(seed); tt = t(0.28); f0 = 900 + 500 * r.random()
    ph = np.cumsum(f0 * (1 + 2.2 * tt)) / SR                                   # rising plink
    return norm(np.sin(2 * np.pi * ph) * np.exp(-tt * 30) + 0.2 * lp(r.standard_normal(len(tt)), 0.3) * np.exp(-tt * 60), 0.5)
def breath(d=6.0):
    tt = t(d); n = lp(rng.standard_normal(len(tt)), 0.05) + 0.4 * lp(rng.standard_normal(len(tt)), 0.25)
    cyc = 0.5 - 0.5 * np.cos(2 * np.pi * tt / (d / 2)); rasp = 1 + 0.5 * np.sin(2 * np.pi * 38 * tt) * cyc
    x = n * cyc ** 1.5 * rasp
    fade = np.minimum(1, np.minimum(tt, d - tt) * 20); return norm(x * fade, 0.45)   # loops cleanly (starts/ends silent)
def roar(d=2.8):
    tt = t(d); env = np.minimum(1, tt / 0.15) * np.exp(-np.maximum(0, tt - 0.9) * 1.3)
    f = 70 + 35 * np.sin(2 * np.pi * 0.7 * tt) + 40 * tt / d; ph = np.cumsum(f) / SR * 2 * np.pi
    saw = sum(np.sin(k * ph) / k for k in range(1, 14)); sub = np.sin(ph / 2)
    growl = np.sign(np.sin(2 * np.pi * 28 * tt)) * 0.5 + 0.5; grit = lp(rng.standard_normal(len(tt)), 0.35)
    x = (saw * (0.6 + 0.4 * growl) + 0.8 * sub + 0.9 * grit) * env
    return norm(np.tanh(x * 0.9), 0.85)
def hit(d=0.7):
    tt = t(d); x = lp(rng.standard_normal(len(tt)), 0.4) * np.exp(-tt * 14) + np.sin(2 * np.pi * (260 - 160 * tt) * tt) * np.exp(-tt * 10)
    return norm(x, 0.8)
def swing(d=0.5):
    tt = t(d); n = lp(rng.standard_normal(len(tt)), 0.03 + 0.5 * (tt / d) ** 2)
    return norm(n * np.sin(np.pi * tt / d) ** 2, 0.6)
def spawn(d=4.5):
    tt = t(d); x = np.zeros(len(tt))
    for i in range(34):
        s = squelch(0.3, 100 + i); k = int(rng.random() * (len(tt) - len(s)) * (0.2 + 0.8 * (i / 34)))
        x[k:k + len(s)] += s * (0.3 + 0.7 * i / 34)
    rise = lp(rng.standard_normal(len(tt)), 0.04) * (tt / d) * 0.8; return norm(x + rise, 0.8)
def die(d=4.0):
    tt = t(d); x = lp(rng.standard_normal(len(tt)), 0.06) * np.exp(-tt * 0.9) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt))
    for i in range(22):
        s = squelch(0.3, 300 + i); k = int(rng.random() * (len(tt) - len(s)) * 0.7); x[k:k + len(s)] += s * 0.5 * np.exp(-k / SR / 2.5)
    return norm(x, 0.8)
o = sys.argv[1]
for i in range(4): save(f"{o}/step_wet_{i}.wav", squelch(0.35, i + 1))
for i in range(4): save(f"{o}/drip_{i}.wav", drip(i + 20))
save(f"{o}/breath_loop.wav", breath()); save(f"{o}/roar.wav", roar()); save(f"{o}/hit.wav", hit())
save(f"{o}/attack_swing.wav", swing()); save(f"{o}/spawn.wav", spawn()); save(f"{o}/death.wav", die())
print("wrote", o)
