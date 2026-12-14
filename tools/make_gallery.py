#!/usr/bin/env python3
"""Rebuild design/gallery/index.html from design/gallery/manifest.json. Add images to design/gallery/img, edit the manifest, re-run, then republish."""
import json, html, pathlib
d = pathlib.Path(__file__).resolve().parent.parent / "design/gallery"
m = json.loads((d / "manifest.json").read_text())
e = html.escape
out = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
 f'<title>{e(m["title"])}</title>',
 '<meta name="claude:search" content="A visual progress gallery for a first-person horror game in Unity: screenshots and renders of a two-headed blood monster, its animations, the dark level, generated textures and upcoming monsters. Also known as a devlog or art showcase.">',
 '<style>:root{color-scheme:dark light;--bg:#120d0c;--card:#1c1614;--ink:#eee6df;--mute:#a09389;--red:#c0242c}@media(prefers-color-scheme:light){:root{--bg:#f5f1ed;--card:#fff;--ink:#241e1a;--mute:#6e635a;--red:#a31f27}}',
 '*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:24px 16px 60px}',
 'h1{color:var(--red);font-size:clamp(28px,5vw,42px);margin:0 0 6px}h2{margin:34px 0 4px;font-size:22px}p{margin:0 0 12px;color:var(--mute);max-width:70ch}',
 '.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:14px}figure{margin:0;background:var(--card);border-radius:10px;overflow:hidden}',
 'img{width:100%;display:block;cursor:zoom-in}figcaption{padding:8px 12px;font-size:14px;color:var(--mute)}',
 '#z{position:fixed;inset:0;background:#000d;display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}#z img{max-width:96vw;max-height:94vh;width:auto;cursor:zoom-out}</style></head><body><main>',
 f'<h1>{e(m["title"])}</h1><p>{e(m["intro"])} <b>Last updated {e(m["updated"])}.</b></p>']
for s in m["sections"]:
    out.append(f'<h2>{e(s["h"])}</h2><p>{e(s["note"])}</p><div class="g">')
    for f, c in s["items"]:
        out.append(f'<figure><img src="img/{e(f)}" alt="{e(c)}" loading="lazy"><figcaption>{e(c)}</figcaption></figure>')
    out.append('</div>')
out.append('</main><div id="z"><img id="zi" alt=""></div><script>var z=document.getElementById("z"),zi=document.getElementById("zi");document.addEventListener("click",function(ev){var t=ev.target;if(t.tagName==="IMG"&&t.id!=="zi"){zi.src=t.src;z.style.display="flex"}else if(z.contains(t)||t===z){z.style.display="none"}});</script></body></html>')
(d / "index.html").write_text("\n".join(out))
print("wrote", d / "index.html")
