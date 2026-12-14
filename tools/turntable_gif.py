"""Usage: /data/venv/bin/python tools/turntable_gif.py <frames_dir> <out.gif> [still.png]  (still = frame 0)"""
import sys, glob
from PIL import Image
fs = sorted(glob.glob(sys.argv[1] + "/t*.png")); fr = [Image.open(f).convert("RGB") for f in fs]
base = fr[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT); q = [f.quantize(palette=base, dither=Image.Dither.NONE) for f in fr]
q[0].save(sys.argv[2], save_all=True, append_images=q[1:], duration=90, loop=0, optimize=True)
if len(sys.argv) > 3: fr[0].save(sys.argv[3])
print(sys.argv[2], len(fr), "frames")
