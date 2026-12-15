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
 "hookcoil_step": (1.0, "light dry clicking claw steps of a large reptile on concrete floor, sharp tick tick, close, dry"),
 "hookcoil_hiss": (2.5, "long menacing reptilian hiss and rattling throat growl, dry, close"),
 "hookcoil_roar": (3.0, "high screeching reptilian shriek of a large predator, raspy and harsh, aggressive"),
 "crescentmaw_step": (1.2, "many tiny hard chitinous legs tapping and skittering on stone floor, dry clicks, insect-like"),
 "crescentmaw_roar": (3.0, "wet clicking and gurgling, heavy shell clatter then a deep wet bellow from a huge toothed mouth"),
 "crescentmaw_lid": (2.0, "heavy wet shell opening with a slow creak and slimy squelch, thick fluid, flesh stretching"),
 "ambience_drone_b": (20.0, "dark horror ambience, low wind moving through empty concrete corridors, distant slow metal groans, ominous, sparse"),
 "ambience_drone_c": (20.0, "oppressive low pressure room tone, very deep slow pulse far away, faint distant dripping, dread"),
 "door_creak": (2.5, "slow old wooden door creaking open, long low creak, heavy hinge, quiet room"),
 "distant_thud": (2.0, "single heavy distant thud from another room, muffled impact, then silence"),
 "whispers": (4.0, "faint breathy unintelligible whispers in an empty room, very quiet, creepy"),
 "heartbeat_b": (1.5, "single slow heavy heartbeat, deep chest resonance thump thump, muffled, close microphone, dry"),
 "sting": (2.0, "short low horror stinger, deep impact boom with a dark swell, cinematic"),
 "death": (5.0, "creature dying, long low wet gurgling groan fading, flesh melting into liquid, slimy collapse"),
}
os.makedirs("scratch/audio_ai", exist_ok=True)
for n in (sys.argv[1:] or S):
    sec, p = S[n]
    for take in range(3):
        subprocess.run(["python3", "tools/comfy_run.py", "workflows/audio_sfx.json", "--set", f"prompt={p}", "--set", f"negative={NEG}",
                        "--set", f"seconds={sec}", "--set", f"prefix=bs_{n}_{take}", "--out", "scratch/audio_ai"], check=False)
