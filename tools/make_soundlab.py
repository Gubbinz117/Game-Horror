#!/usr/bin/env python3
"""Build design/soundlab/index.html + MP3s from scratch/overnight/audio WAVs (so takes can be auditioned in a published page).
  /data/venv/bin/python tools/make_soundlab.py"""
import av, glob, os, wave, html, numpy as np
D = "design/soundlab"; os.makedirs(D + "/audio", exist_ok=True)
GROUPS = [("Hookcoil", ["hookcoil_step", "hookcoil_hiss", "hookcoil_roar"]), ("Crescentmaw", ["crescentmaw_step", "crescentmaw_roar", "crescentmaw_lid"]),
          ("Ambience and moments", ["ambience_drone_b", "ambience_drone_c", "door_creak", "distant_thud", "whispers", "sting"]), ("Heartbeat alternatives", ["heartbeat_b"])]
def mp3(src, dst):
    w = wave.open(src); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16); n = len(x) / sr
    out = av.open(dst, "w"); st = out.add_stream("mp3", rate=sr); st.layout = "mono"
    fr = av.AudioFrame.from_ndarray(x.reshape(1, -1), format="s16", layout="mono"); fr.sample_rate = sr
    for p in st.encode(fr): out.mux(p)
    for p in st.encode(None): out.mux(p)
    out.close(); f = x.astype(np.float32) / 32768; S = np.abs(np.fft.rfft(f * np.hanning(len(f)))) + 1e-9; fq = np.fft.rfftfreq(len(f), 1 / sr)
    return n, (S * fq).sum() / S.sum()
h = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Bloodstrike: sound lab</title>',
 '<meta name="claude:search" content="An audition page for generated horror game sound effects: monster footsteps, hisses and roars, ambience drones, a door creak, whispers and heartbeats, three takes each with play buttons and short notes. Also known as a sound test page.">',
 '<style>:root{color-scheme:dark light;--bg:#120d0c;--card:#1c1614;--ink:#eee6df;--mute:#a09389;--red:#c0242c}@media(prefers-color-scheme:light){:root{--bg:#f5f1ed;--card:#fff;--ink:#241e1a;--mute:#6e635a;--red:#a31f27}}',
 '*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}main{max-width:900px;margin:auto;padding:24px 16px 60px}h1{color:var(--red);margin:0 0 6px}h2{margin:30px 0 8px}',
 'p{color:var(--mute);margin:0 0 12px}.row{background:var(--card);border-radius:10px;padding:10px 14px;margin-bottom:10px}.row b{display:block;margin-bottom:4px}.t{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:4px 0}.t span{color:var(--mute);font-size:13px;min-width:120px}audio{flex:1;min-width:200px;height:34px}</style></head><body><main>',
 '<h1>Sound lab</h1><p>Generated locally with Stable Audio Open. I can only screen these by numbers, not hear them, so you are the judge. Three takes each; tell me which you like (or which to regenerate). Brightness is the spectral centre in Hz: lower sounds darker.</p>']
for g, names in GROUPS:
    h.append(f"<h2>{html.escape(g)}</h2>")
    for n in names:
        h.append(f'<div class="row"><b>{n.replace("_", " ")}</b>')
        for k in range(3):
            src = f"scratch/overnight/audio/{n}_{k}.wav"
            if not os.path.exists(src): continue
            dur, cen = mp3(src, f"{D}/audio/{n}_{k}.mp3"); h.append(f'<div class="t"><span>take {k + 1} · {dur:.1f}s · {cen:.0f} Hz</span><audio controls preload="none" src="audio/{n}_{k}.mp3"></audio></div>')
        h.append("</div>")
h.append("</main></body></html>"); open(D + "/index.html", "w").write("\n".join(h)); print("wrote", D)
