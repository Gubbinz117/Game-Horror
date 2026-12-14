"""Generate Bloodstrike sound effects locally with Stable Audio Open in ComfyUI (one GPU job at a time).
Usage: python3 tools/make_sounds_ai.py [name ...]   -> scratch/audio_ai/<name>_N.flac (3 takes each)"""
import subprocess, sys, os
NEG = "music, melody, speech, singing, metallic, ringing, buzzing, insect, whining, high pitched, tonal, beeping, reverb, noise"
S = {  # name: (seconds, prompt)
 "step_wet": (1.0, "single heavy wet footstep squelch of a large fleshy creature on a stone floor, thick slimy mud splat, close up, dry recording"),
 "drip": (1.0, "single thick blood drip splashing onto a wet floor, soft wet plop, close up"),
 "breath": (8.0, "slow deep wet raspy breathing of a huge monster, low guttural, gurgling, close microphone"),
 "roar": (3.0, "deep monstrous guttural roar of a large horror creature, low growl, wet throat, powerful"),
 "hit": (1.0, "dull wet flesh impact, heavy thud and squelch, creature pain grunt, low"),
 "attack_swing": (1.0, "heavy fleshy limb whoosh with a wet slap, low, creature attack"),
 "spawn": (5.0, "thick blood and flesh bubbling and slithering, wet squelching gurgles rising, horror creature forming from a pool of blood"),
 "ambience_drone": (20.0, "dark horror ambience, very low deep rumbling drone, distant slow creaks and wet dripping in an empty abandoned building, ominous, sparse, no melody"),
 "heartbeat": (1.5, "single human heartbeat, deep soft lub-dub thump thump, low frequency chest thud, close microphone, dry, no reverb, then silence"),
 "death": (5.0, "creature dying, long low wet gurgling groan fading, flesh melting into liquid, slimy collapse"),
}
os.makedirs("scratch/audio_ai", exist_ok=True)
for n in (sys.argv[1:] or S):
    sec, p = S[n]
    for take in range(3):
        subprocess.run(["python3", "tools/comfy_run.py", "workflows/audio_sfx.json", "--set", f"prompt={p}", "--set", f"negative={NEG}",
                        "--set", f"seconds={sec}", "--set", f"prefix=bs_{n}_{take}", "--out", "scratch/audio_ai"], check=False)
