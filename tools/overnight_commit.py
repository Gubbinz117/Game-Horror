#!/usr/bin/env python3
"""Commit overnight results as they appear. scratch/ is git-ignored, so previews are copied into design/overnight/ and committed there
(reference images, turntable GIFs/stills, seamless textures, sound WAVs, status log). GLB meshes stay in scratch (regenerable from seeds).
  setsid nohup python3 tools/overnight_commit.py --loop 900 > scratch/overnight/commit.log 2>&1 &     # every 15 min; pushes about hourly; final commit when the run says ALL DONE"""
import glob, os, shutil, subprocess, sys, time
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R, D = "scratch/overnight", "design/overnight"
TRAIL = "\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01WXcLVudjRRwaV6nrAtMCPD"
def sh(*c): return subprocess.run(c, capture_output=True, text=True)
def sync():
    n = 0
    for pat, sub in (("variants/*.png", "variants"), ("variants/*.gif", "variants"), ("props/*_ref.png", "props"), ("props/*.gif", "props"), ("props/*_model.png", "props"),
                     ("textures/*_seamless.png", "textures"), ("audio/*.wav", "audio")):
        for f in glob.glob(f"{R}/{pat}"):
            dst = f"{D}/{sub}/{os.path.basename(f)}"
            if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(f): os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(f, dst); n += 1
    if os.path.exists(f"{R}/status.txt"): os.makedirs(D, exist_ok=True); shutil.copy(f"{R}/status.txt", f"{D}/status.txt")
    return n
def commit(push):
    sh("git", "add", D)
    if not sh("git", "diff", "--cached", "--name-only", "--", D).stdout.strip(): return False
    last = (open(f"{R}/status.txt").read().strip().splitlines() or ["overnight progress"])[-1]
    r = sh("git", "commit", "-m", f"art: overnight progress ({last[:80]})" + TRAIL, "--", D); print(r.stdout.strip().splitlines()[:1], flush=True)
    if push: print(sh("git", "push").stderr.strip().splitlines()[-1:], flush=True)
    return True
if __name__ == "__main__":
    every = int(sys.argv[sys.argv.index("--loop") + 1]) if "--loop" in sys.argv else 0; k = 0
    while True:
        done = "ALL DONE" in (open(f"{R}/status.txt").read() if os.path.exists(f"{R}/status.txt") else "")
        k += 1; print(time.strftime("%H:%M"), "synced", sync(), flush=True); commit(push=(k % 4 == 0 or done))
        if done or not every: break
        time.sleep(every)
