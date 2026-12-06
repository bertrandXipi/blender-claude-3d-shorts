"""Index HTML local des films (out/index.html) : pour juger sur pièce, sans rien publier.
Pour chaque film de out/<id>/ ayant un qc.json : lecteurs 9:16 et 16:9, les 6 images fixes de chaque format,
résultat du contrôle qualité, paramètres du JSON et temps de rendu (render/<id>/temps.json).
  python3 scripts/index.py   puis   cd out && python3 -m http.server 8765 --bind 127.0.0.1
"""
import datetime
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film  # noqa: E402

OUT = f"{film.ROOT}/out"
ORDRE = ["9x16", "16x9", "1x1"]


def temps(fid):
    p = f"{film.ROOT}/render/{fid}/temps.json"
    return json.load(open(p)) if os.path.exists(p) else {}


def minutes(sec):
    return f"{sec // 60} min {sec % 60:02d} s" if sec >= 60 else f"{sec} s"


cartes = []
for fid in sorted(os.listdir(OUT)):
    qcp = f"{OUT}/{fid}/qc.json"
    if not os.path.exists(qcp):
        continue
    qc, cfg, tps = json.load(open(qcp)), film.load(fid), temps(fid)
    total = sum(v["secondes"] for v in tps.values())
    p = cfg["produit"]
    params = (f"{cfg['duree']} s · {p['forme']} · {p['matiere']} · lumière {cfg['lumiere']} · "
              f"« {html.escape(cfg['decor']['enseigne'])} » · {tps.get('rendu_v', {}).get('samples', '?')} échantillons")
    pastilles = "".join(f'<span class="sw" style="background:{c}"></span>' for c in p["couleurs"])
    blocs = []
    for name, r in sorted(qc["fichiers"].items(), key=lambda kv: next((i for i, o in enumerate(ORDRE) if o in kv[0]), 9)):
        fmt = next(o for o in ORDRE if o in name)
        imgs = "".join(
            f'<a href="{fid}/{im["fichier"]}"><img src="{fid}/{im["fichier"]}" loading="lazy" alt="plan {im["plan"]}"'
            f' title="plan {im["plan"]} · {im["t"]} s · luminance {im["luminance"]} · écart-type {im["ecart_type"]}"'
            f'{"" if im["ok"] else " class=bad"}></a>' for im in r["images"])
        ctrl = " · ".join(f'<span class="{"ok" if v else "ko"}">{k.replace("_", " ")}</span>' for k, v in r["controles"].items())
        rend = tps.get(f"rendu_{'v' if fmt == '9x16' else 'h' if fmt == '16x9' else 'c'}", {}).get("secondes")
        blocs.append(f'''<div class="fmt fmt-{fmt}">
  <video src="{fid}/{name}" poster="{fid}/images/{fmt}-plan6.jpg" controls playsinline preload="metadata"></video>
  <div class="meta"><b>{fmt}</b> · {r["resolution"]} · {r["duree"]} s · {r["poids_mo"]} Mo · {r["audio"] or "sans audio"}
  {f"· rendu {minutes(rend)}" if rend else ""}<br>{ctrl}</div>
  <div class="strip strip-{fmt}">{imgs}</div></div>''')
    etat = '<span class="badge ok">QC OK</span>' if qc["ok"] else '<span class="badge ko">QC KO</span>'
    cartes.append(f'''<section class="film">
<header><h2>{html.escape(cfg["nom"])} {etat}</h2>
<p>{params} {pastilles}</p>
<p class="muted">Temps machine total : {minutes(total)} · <code>scripts/pipeline.sh {fid}</code> · <code>config/films/{fid}.json</code></p></header>
<div class="formats">{"".join(blocs)}</div></section>''')

page = f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Films produit</title>
<style>
:root{{--ink:#141a4a;--accent:#06f274;--bg:#f4f4f4;--paper:#fff;--line:#e2e2e2;--soft:#5a5f7a;--ko:#c0392b}}
@media (prefers-color-scheme:dark){{:root{{--ink:#e9ebff;--bg:#0d1030;--paper:#161a45;--line:#2a2f63;--soft:#a9aed6}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}
.top{{max-width:1240px;margin:auto;padding:28px 16px 4px}}h1{{margin:0;font-size:26px;letter-spacing:-.02em}}
.top p,.muted{{color:var(--soft);margin:4px 0}}
.film{{max-width:1240px;margin:16px auto;padding:18px 16px;background:var(--paper);border:1px solid var(--line);border-radius:14px}}
.film h2{{margin:0;font-size:20px}}.film header p{{margin:4px 0}}
.sw{{display:inline-block;width:12px;height:12px;border-radius:50%;margin-left:3px;vertical-align:-1px;border:1px solid var(--line)}}
.formats{{display:flex;flex-wrap:wrap;gap:18px;margin-top:12px;align-items:flex-start}}
.fmt{{flex:1 1 300px;min-width:0}}.fmt-9x16{{flex:0 1 300px}}.fmt-16x9{{flex:1 1 520px}}
video{{width:100%;border-radius:8px;background:#000;display:block}}.fmt-9x16 video{{max-height:540px;object-fit:contain}}
.meta{{font-size:13px;margin:6px 0}}.ok{{color:#0a8f4a}}.ko{{color:var(--ko);font-weight:600}}
.strip{{display:grid;grid-template-columns:repeat(6,1fr);gap:4px}}.strip img{{width:100%;border-radius:4px;display:block}}
.strip img.bad{{outline:2px solid var(--ko)}}
.badge{{font-size:12px;padding:2px 8px;border-radius:99px;vertical-align:3px;margin-left:6px}}
.badge.ok{{background:var(--accent);color:#141a4a}}.badge.ko{{background:var(--ko);color:#fff}}
code{{font-size:12px}}
</style></head><body>
<div class="top"><h1>Films produit — gabarit « Lisible par l'IA »</h1>
<p>{len(cartes)} films générés par le même pipeline, seul le JSON change · page locale non publiée · {datetime.datetime.now():%d/%m/%Y %H:%M}</p></div>
{"".join(cartes)}
</body></html>'''
open(f"{OUT}/index.html", "w").write(page)
print("INDEX OK", f"{OUT}/index.html", len(cartes), "films")
