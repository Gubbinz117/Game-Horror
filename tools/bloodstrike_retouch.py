"""Retouch Bloodstrike's baked textures in texture space (teeth -> ivory, mouth interior deeper,
eye sizes), using a position map (see posmap step) to find the face regions.
Usage: python tools/bloodstrike_retouch.py <posmap_prefix> <tex_dir> <out_dir>
  tex_dir has Image_0.png (base colour), Image_1.png (ORM), Image_2.png (normal).
Writes bloodstrike_basecolor/normal/occlusion/metal_smooth.png into out_dir.
"""
import sys, numpy as np
from PIL import Image
pref, tdir, out = sys.argv[1:4]
pos = np.load(pref + "_pos.npy"); val = np.load(pref + "_valid.npy"); S = pos.shape[0]
rd = lambda n: np.asarray(Image.open(f"{tdir}/{n}").convert("RGB").resize((S, S))).astype(np.float32) / 255
base, orm, nrm = rd("Image_0.png"), rd("Image_1.png"), rd("Image_2.png")
X, Z, Y = pos[..., 0], pos[..., 2], pos[..., 1]
front = val & (Y < 0.02)
lum = lambda c: c @ np.array([.3, .59, .11], np.float32)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def dil(m, n):
    for _ in range(n):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m
rng = np.random.default_rng(1)
L0 = lum(base); mx = base.max(-1); mn = base.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
smooth = np.clip(0.92 - (L0 - 0.15) * 1.1, 0.45, 0.95)          # wet-look from colour
flat = np.array([0.5, 0.5, 1.0], np.float32)

# ---- mouths: (x0,x1,z0,z1) in model units
mouths = [(-0.265, -0.093, 0.2855, 0.37), (0.061, 0.243, 0.254, 0.3415)]
for x0, x1, z0, z1 in mouths:
    box = front * sstep(x0, x0 + .008, X) * sstep(x1, x1 - .008, X) * sstep(z0, z0 + .008, Z) * sstep(z1, z1 - .008, Z)
    teeth = box * sstep(0.62, 0.38, sat) * sstep(0.22, 0.38, L0)
    inner = box * (1 - teeth) * sstep(0.75, 0.5, sat)
    # normalised tooth brightness -> ivory
    tl = np.clip((L0 - 0.25) / 0.45, 0, 1)[..., None]
    ivory = np.array([0.92, 0.85, 0.70], np.float32) * (0.6 + 0.4 * tl)
    base = base * (1 - teeth[..., None]) + ivory * teeth[..., None]
    deep = base * 0.5 * np.array([1.0, 0.6, 0.6], np.float32)
    base = base * (1 - inner[..., None]) + deep * inner[..., None]
    smooth = smooth * (1 - teeth) + 0.5 * teeth
    smooth = smooth * (1 - inner) + 0.8 * inner

# ---- eyes: (cx, cz, old_radius, new_radius)   (radius in model units; None = leave alone)
eyes = [(-0.2484, 0.4115, 0.0231, None),      # left head, left eye  (already good, big)
        (-0.1371, 0.3835, 0.0210, 0.0145),    # left head, right eye (shrink)
        (0.1121, 0.3765, 0.0175, 0.0120),     # right head, left eye (shrink)
        (0.1919, 0.3674, 0.0189, 0.0250)]     # right head, right eye (enlarge)
for cx, cz, ro, rn in eyes:
    if rn is None: continue
    d = np.sqrt((X - cx) ** 2 + ((Z - cz) / 1.1) ** 2)
    reg = front & (d < 2.4 * ro)
    old = dil(reg & (L0 < 0.16) & (d < 1.5 * ro), 3) & reg
    ring = reg & ~old & (d > 1.5 * ro) & (d < 2.2 * ro)
    samp = base[ring]
    if rn < ro and len(samp):
        idx = rng.integers(0, len(samp), int(old.sum()))
        base[old] = samp[idx]
        fm = dil(old, 2) & reg                       # soften the fill so it reads as skin, not noise
        acc = np.zeros_like(base); 
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2): acc += np.roll(np.roll(base, dy, 0), dx, 1)
        base[fm] = 0.35 * base[fm] + 0.65 * (acc / 25)[fm]
        nrm[old] = flat; nrm[dil(old, 2) & reg] = 0.5 * nrm[dil(old, 2) & reg] + 0.5 * flat
    de = np.sqrt((X - cx) ** 2 + ((Z - cz) / 1.1) ** 2) / rn
    a = (front * np.clip((1.0 - de) / 0.14, 0, 1)).astype(np.float32)
    eye = np.array([0.012, 0.008, 0.008], np.float32)
    base = base * (1 - a[..., None]) + eye * a[..., None]
    smooth = smooth * (1 - a) + 1.0 * a
    nrm = nrm * (1 - a[..., None]) + flat * a[..., None]

import os; os.makedirs(out, exist_ok=True)
sv = lambda n, arr: Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(f"{out}/{n}")
sv("bloodstrike_basecolor.png", base); sv("bloodstrike_normal.png", nrm)
ao = orm[..., 0]; sv("bloodstrike_occlusion.png", np.stack([ao] * 3, -1))
ms = np.zeros((S, S, 4), np.float32); ms[..., 3] = smooth
Image.fromarray((ms * 255).astype(np.uint8), "RGBA").save(f"{out}/bloodstrike_metal_smooth.png")
print("wrote", out)
