"""Run a whole list of local jobs unattended, so one Claude call can kick off
many generations. Jobs run one at a time (safe for 8 GB VRAM).

jobs file (JSON list), each job is a command line as a list:
[
  ["python3", "tools/comfy_run.py", "workflows/pixel_art.json", "--set", "prompt=engineer", "--out", "scratch/px/engineer"],
  ["python3", "tools/comfy_run.py", "workflows/pixel_art.json", "--set", "prompt=pilot", "--out", "scratch/px/pilot"],
  ["python3", "tools/look.py", "scratch/px/engineer/*.png", "--ask", "Rate 1-10, flag defects"]
]
  python3 tools/batch.py scratch/jobs/crew.json            # runs everything, logs to scratch/jobs/crew.log
Prints a compact summary: one line per job (ok/fail + last output line).
"""
import glob, json, os, shlex, subprocess, sys, time

ALLOWED = {"python3", "blender"}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    stop_on_fail = "--stop-on-fail" in sys.argv
    with open(path, encoding="utf-8") as f:
        jobs = json.load(f)
    log_path = os.path.splitext(path)[0] + ".log"
    t_all = time.time()
    ok = 0
    with open(log_path, "w", encoding="utf-8") as log:
        for i, cmd in enumerate(jobs, 1):
            if isinstance(cmd, str):
                cmd = shlex.split(cmd)
            if not cmd or cmd[0] not in ALLOWED:
                print(f"[{i}] skipped: only {sorted(ALLOWED)} commands allowed")
                continue
            t0 = time.time()
            log.write(f"\n### [{i}] {' '.join(cmd)}\n"); log.flush()
            # let the shell-less command still expand globs like *.png
            expanded = []
            for part in cmd:
                if any(ch in part for ch in "*?") and not part.startswith("--"):
                    expanded.extend(sorted(glob.glob(part)) or [part])
                else:
                    expanded.append(part)
            p = subprocess.run(expanded, capture_output=True, text=True)
            log.write(p.stdout + p.stderr); log.flush()
            lines = [l for l in (p.stdout + p.stderr).strip().splitlines() if l.strip()]
            last = lines[-1][:160] if lines else ""
            status = "ok" if p.returncode == 0 else f"FAIL({p.returncode})"
            ok += p.returncode == 0
            print(f"[{i}/{len(jobs)}] {status} {int(time.time()-t0)}s: {last}", flush=True)
            if p.returncode != 0 and stop_on_fail:
                break
    print(f"{ok}/{len(jobs)} ok in {int(time.time()-t_all)}s. Full log: {log_path}")
    subprocess.run(["python3", "tools/gpu_free.py"], capture_output=True)


if __name__ == "__main__":
    main()
