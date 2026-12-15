#!/usr/bin/env python3
"""Unattended overnight queue (one GPU job at a time, resumable: finished outputs are skipped).
  nohup python3 tools/overnight.py > scratch/overnight/run.log 2>&1 &
Stages: monster variants (from the drawings only) -> sounds -> level textures -> props. No invented monster concepts: monster designs come from the user's son's drawings.  Progress: scratch/overnight/status.txt
Everything lands in scratch/overnight/<stage>/ ; nothing is promoted into Assets automatically."""
import glob, json, os, subprocess, sys, time, shutil
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = "scratch/overnight"; os.makedirs(R, exist_ok=True); T0 = time.time()
NEG = "blurry, text, watermark, cartoon, flat, multiple creatures, cropped, background scenery"
def status(msg):
    line = "[%5.1f min] %s" % ((time.time() - T0) / 60, msg); print(line, flush=True)
    open(f"{R}/status.txt", "a").write(line + "\n")
def run(cmd, **kw): return subprocess.run(cmd, capture_output=True, text=True, **kw)
def first(pattern):
    f = sorted(glob.glob(pattern)); return f[0] if f else None
def comfy(wf, out, sets, image=None, timeout=3600):
    cmd = ["python3", "tools/comfy_run.py", wf, "--out", out, "--timeout", str(timeout)]
    if image: cmd += ["--image", image]
    for k, v in sets.items(): cmd += ["--set", f"{k}={v}"]
    r = run(cmd); return r.returncode == 0, (r.stdout + r.stderr)[-300:]
def ref_img(name, out_dir, wf, sets, image=None):
    done = first(f"{out_dir}/*.png")
    if done: return done
    ok, tail = comfy(wf, out_dir, sets, image, 900); f = first(f"{out_dir}/*.png")
    status(f"ref {name}: {'ok' if f else 'FAILED ' + tail[-120:]}"); return f
def model3d(name, ref, out_dir, res=1024, remesh=512, faces=30000, tex=2048, seed=101):
    done = first(f"{out_dir}/*.glb")
    if done or not ref: return done
    ok, tail = comfy("workflows/image_to_3d.json", out_dir, dict(seed=seed, res=res, remesh=remesh, faces=faces, tex=tex), ref, 3600)
    if not first(f"{out_dir}/*.glb"):                                  # one retry at lower resolution (VRAM is shared with Unity)
        comfy("workflows/image_to_3d.json", out_dir, dict(seed=seed, res=1024, remesh=512, faces=20000, tex=1024), ref, 3600)
    f = first(f"{out_dir}/*.glb"); status(f"3D {name}: {'ok' if f else 'FAILED ' + tail[-120:]}"); return f
def turntable(name, glb, gal):
    gif = f"{gal}/{name}_turntable.gif"
    if os.path.exists(gif) or not glb: return
    fr = f"{R}/_frames/{name}"; shutil.rmtree(fr, ignore_errors=True)
    run(["/opt/blender/blender", "-b", "-P", "tools/turntable.py", "--", "--in", glb, "--out", fr, "--res", "420"])
    run(["/data/venv/bin/python", "tools/turntable_gif.py", fr, gif, f"{gal}/{name}_model.png"]); shutil.rmtree(fr, ignore_errors=True)
def free(): run(["python3", "tools/gpu_free.py"])

# ---------------------------------------------------------------- stage 1: monster variants
VAR = {
 "hookcoil": ("design/source/hookcoil/drawing_upright.jpg", [
  ("gaunt", "gaunt skeletal dark grey-green reptilian predator with visible ribs and very long jointed limbs, hooked claws, a long curled tail, a narrow snarling head with red eyes"),
  ("armoured", "bulky muscular reptilian predator covered in glossy black armoured plates, thick neck, four powerful limbs with hooked claws, curled tail, glowing red eyes, gaping fanged mouth"),
  ("scorpion", "scorpion-like reptile, dark brown chitin armour, four hooked legs, a long curled tail ending in a barbed hook stinger, angry head with a red gaping mouth"),
  ("flayed", "emaciated flayed creature with wet translucent skin and visible veins and muscle, four long limbs with human-like clawed hands, a long curled tail, a screaming toothy head"),
  ("diseased", "diseased reptilian creature with swollen tumours and pustules, mottled green and yellow skin, curled tail with a glowing tip, four hooked limbs, a fanged gaping mouth")]),
 "crescentmaw": ("design/source/crescentmaw/drawing_upright.jpg", [
  ("chitin", "armoured beetle-like creature, glossy dark orange chitin shell, six thin spindly legs, a huge crescent-shaped jaw ringed with teeth, black eyes"),
  ("fleshy", "pulsing translucent fleshy sac body with visible organs inside, pink and orange membrane, six thin legs, a huge dark crescent mouth full of teeth"),
  ("jaw", "enormous glistening pink crescent-shaped jaw filled with rows of teeth dominating a small orange shell body, six thick clawed legs"),
  ("bone", "bone-white cracked shell body with a red wet interior, a wide crescent mouth with jagged teeth, six spiked spindly legs"),
  ("fungal", "rotting orange shell covered in fungus and moss, spore clouds, six thin legs, a huge crescent maw of teeth with dark purple inside")])}
def stage_variants():
    gal = f"{R}/variants"; os.makedirs(gal, exist_ok=True)
    for mon, (drawing, vs) in VAR.items():
        for i, (tag, desc) in enumerate(vs):
            nm = f"{mon}_{tag}"; prompt = f"realistic horror creature concept art, {desc}, wet glistening skin, full body, side view, plain neutral grey background"
            ref = ref_img(nm, f"{R}/variants/ref_{nm}", "workflows/sdxl_img2img.json", dict(prompt=prompt, negative=NEG, denoise=0.68, width=1152, height=896, seed=1000 + i, prefix=f"ref_{nm}"), drawing)
            if ref: shutil.copy(ref, f"{gal}/{nm}_ref.png")
            glb = model3d(nm, ref, f"{R}/variants/3d_{nm}"); turntable(nm, glb, gal); free()
# ---------------------------------------------------------------- stage 2: sounds
SOUNDS = ["hookcoil_step", "hookcoil_hiss", "hookcoil_roar", "crescentmaw_step", "crescentmaw_roar", "crescentmaw_lid", "ambience_drone_b", "ambience_drone_c",
          "door_creak", "distant_thud", "whispers", "heartbeat_b", "sting"]
def stage_sounds():
    os.makedirs(f"{R}/audio", exist_ok=True)
    todo = [n for n in SOUNDS if len(glob.glob(f"scratch/audio_ai/bs_{n}_*.flac")) < 3]
    if todo: run(["python3", "tools/make_sounds_ai.py"] + todo)
    status(f"sounds generated: {len(SOUNDS) - len(todo)} already, {len(todo)} new"); free()
    run(["/data/venv/bin/python", "tools/audio_screen.py", "scratch/audio_ai", "--wav-out", f"{R}/audio"])
    for f in glob.glob(f"{R}/audio/*.wav"): pass
# ---------------------------------------------------------------- stage 3: new monster concepts
NEWMON = [("stretch", "tall impossibly thin pale humanoid with elongated arms dragging on the floor, tattered grey clothes, no face, smooth skin"),
          ("mannequin", "a crawling mass of tangled mannequin limbs and torsos fused together, cracked white plastic, many hands, a single cracked smiling face"),
          ("hound", "skinned hound-like creature, exposed red muscle, too many teeth, long limbs, hunched, dripping, empty eye sockets"),
          ("ceilingleech", "giant pale leech-like creature clinging with many small legs, a round toothed sucker mouth, wet translucent skin, a human-like eye")]
def stage_newmon():
    gal = f"{R}/newmonsters"; os.makedirs(gal, exist_ok=True)
    for i, (tag, desc) in enumerate(NEWMON):
        prompt = f"realistic horror creature concept art, {desc}, full body, side view, plain neutral grey background"
        ref = ref_img(tag, f"{gal}/ref_{tag}", "workflows/sdxl_txt2img.json", dict(prompt=prompt, negative=NEG, width=1152, height=896, seed=2000 + i, prefix=f"ref_{tag}"))
        if ref: shutil.copy(ref, f"{gal}/{tag}_ref.png")
        glb = model3d(tag, ref, f"{gal}/3d_{tag}"); turntable(tag, glb, gal); free()
# ---------------------------------------------------------------- stage 4: seamless level textures
TEX = [("ceiling_tile", "stained water-damaged ceiling tiles, grimy, top-down flat"), ("wall_concrete", "dirty concrete wall with moisture stains and cracks, flat front view"),
       ("tile_bathroom", "old cracked bathroom wall tiles with grime and dark grout, flat front view"), ("brick_dark", "dark crumbling brick wall with peeling paint, flat front view"),
       ("wood_rotten", "rotten wooden floor planks, water stained, top-down flat"), ("metal_rust", "rusted corrugated metal sheet with streaks, flat front view")]
def seamless(path):
    from PIL import Image; import numpy as np
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.float32); h, w, _ = im.shape
    wy = np.minimum(np.arange(h), h - 1 - np.arange(h)) / (h / 2); wx = np.minimum(np.arange(w), w - 1 - np.arange(w)) / (w / 2)
    m = np.clip(np.minimum(wy[:, None], wx[None, :]) * 2.2, 0, 1)[..., None]                 # 1 in the middle, 0 at the edges
    out = im * m + np.roll(im, (h // 2, w // 2), (0, 1)) * (1 - m)
    Image.fromarray(out.clip(0, 255).astype("uint8")).save(path.replace(".png", "_seamless.png"))
def stage_textures():
    gal = f"{R}/textures"; os.makedirs(gal, exist_ok=True)
    for tag, desc in TEX:
        for k in range(2):
            nm = f"{tag}_{k}"; ref = ref_img(nm, f"{gal}/raw_{nm}", "workflows/sdxl_txt2img.json", dict(prompt=f"seamless tileable texture, {desc}, photorealistic, even lighting, no perspective", negative=NEG + ", border, frame, vignette, object", width=1024, height=1024, seed=3000 + k, prefix=nm))
            if ref and not os.path.exists(f"{gal}/{nm}_seamless.png"): shutil.copy(ref, f"{gal}/{nm}.png"); seamless(f"{gal}/{nm}.png"); os.remove(f"{gal}/{nm}.png")
# ---------------------------------------------------------------- stage 5: props
PROPS = [("door", "heavy old wooden door with a rusty handle, scratched and stained"), ("crate", "old wooden storage crate with rusty nails, dirty"), ("hospital_bed", "rusty metal hospital bed with stained mattress"),
         ("wardrobe", "tall old wooden wardrobe with one door slightly open, dark and decayed"), ("desk", "old cluttered office desk with drawers, dusty"), ("filing_cabinet", "dented grey metal filing cabinet with open drawer"),
         ("gurney", "old medical gurney with leather straps and rust"), ("barrel", "rusty metal barrel with dark stains")]
def stage_props():
    gal = f"{R}/props"; os.makedirs(gal, exist_ok=True)
    for i, (tag, desc) in enumerate(PROPS):
        prompt = f"single game asset prop, {desc}, three-quarter view, centered, plain neutral grey background, realistic, detailed texture"
        ref = ref_img(tag, f"{gal}/ref_{tag}", "workflows/sdxl_txt2img.json", dict(prompt=prompt, negative=NEG, width=1024, height=1024, seed=4000 + i, prefix=f"ref_{tag}"))
        if ref: shutil.copy(ref, f"{gal}/{tag}_ref.png")
        glb = model3d(tag, ref, f"{gal}/3d_{tag}", res=1024, remesh=512, faces=15000, tex=2048); turntable(tag, glb, gal); free()
STAGES = [("monster variants", stage_variants), ("sounds", stage_sounds), ("level textures", stage_textures), ("props", stage_props)]
if __name__ == "__main__":
    only = sys.argv[1:] 
    status("overnight run started")
    for name, fn in STAGES:
        if only and name.split()[0] not in only: continue
        status(f"== stage: {name}")
        try: fn()
        except Exception as e: status(f"stage {name} crashed: {e!r}")
        status(f"== stage done: {name}")
    status("ALL DONE")
