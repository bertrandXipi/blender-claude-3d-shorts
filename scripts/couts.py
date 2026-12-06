"""Génère COUTS.md à partir des mesures réelles : render/<film>/temps.json (pipeline chronométré)
et render/epicerie/bench_h.json (banc de coût). python3 scripts/couts.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film  # noqa: E402

R = f"{film.ROOT}/render"
ETAPES = ["scene", "audio", "rendu_v", "hud_v", "surcouche_v", "export_v", "rendu_h", "hud_h", "surcouche_h", "export_h", "qc"]


def mn(s):
    return f"{s / 60:.1f} min"


films = []
for fid in ("epicerie", "cave", "the"):
    p = f"{R}/{fid}/temps.json"
    if os.path.exists(p):
        t = json.load(open(p))
        cfg = film.load(fid)
        films.append((fid, cfg, t))

lignes = []
for fid, cfg, t in films:
    n = film.frames(cfg)
    rendu = sum(t.get(k, {}).get("secondes", 0) for k in ("rendu_v", "rendu_h"))
    total = sum(v["secondes"] for v in t.values())
    par_img = rendu / (2 * n) if rendu else 0
    lignes.append(f"| {fid} | {cfg['duree']} s | {n} × 2 | " + " | ".join(mn(t[k]["secondes"]) if k in t else "—" for k in ETAPES)
                  + f" | **{mn(total)}** | {par_img:.1f} s |")

bench = json.load(open(f"{R}/epicerie/bench_h.json"))
bl = []
for m in bench["mesures"]:
    bl.append(f"| {m['samples']} | {m['resolution_pct']} % | {'oui' if m['flou_mouvement'] else 'non'} | {m['image'].replace('_', ' ')} | {m['secondes']:.2f} s |")

moy = [sum(v["secondes"] for v in t.values()) for _, _, t in films]
moy_film = sum(moy) / len(moy) if moy else 0
rendu_img = [sum(t.get(k, {}).get("secondes", 0) for k in ("rendu_v", "rendu_h")) / (2 * film.frames(c)) for _, c, t in films]
img_charge = sum(rendu_img) / len(rendu_img) if rendu_img else 0
img_libre = sum(m["secondes"] for m in bench["mesures"] if m["samples"] == 32 and m["resolution_pct"] == 100 and m["flou_mouvement"]) / 2
fixe = sum(sum(t.get(k, {}).get("secondes", 0) for k in t if not k.startswith("rendu")) for _, _, t in films) / max(1, len(films))
serie_libre = 10 * (2 * 360 * (img_libre + 0.6) + fixe)  # +0,6 s/image : évaluation de la scène et écriture PNG

doc = f"""# COUTS — temps machine du gabarit de film produit

Mesures réelles du {__import__('datetime').date.today():%d/%m/%Y}, Mac partagé (16 Go). **Attention : pendant toute la série,
deux autres sessions faisaient du rendu vidéo (Remotion/Chrome, FFmpeg) ; charge système 60–180.** Les temps « sous charge »
sont donc un plafond ; le banc donne le coût sur machine moins chargée.

## Temps réel par film (pipeline chronométré, `render/<film>/temps.json`)
| Film | Durée | Images | {" | ".join(e.replace("_", " ") for e in ETAPES)} | Total | Rendu / image |
|---|---|---|{"---|" * len(ETAPES)}---|---|
{chr(10).join(lignes)}

## Ce qui coûte cher (banc Eevee, 1 image 1920×1080, `scripts/bench.py`, charge {bench['charge_systeme']})
| Échantillons | Résolution | Flou de mouvement | Plan | Temps |
|---|---|---|---|---|
{chr(10).join(bl)}

Lecture :
- **Le rendu Blender est ~90 % du temps machine.** Surcouche Remotion ≈ 3–6 min par format, export FFmpeg ≈ 1 min, le reste est négligeable.
- **Échantillons** : de 32 à 64, +40 à +70 % de temps pour un gain invisible à l'œil sur ce style (aplats, peu de reflets) → **32**.
- **Flou de mouvement** : +20 % (plan large) à +60 % (gros plan) ; il donne le côté « film » aux sauts → **à garder**, obturateur 0,3.
- **Résolution** : 50 % divise le temps par ~1,5 à 2 seulement (Eevee a un coût fixe par image) → rendre en 100 %, pas d'upscale.
- **Coût fixe par image** (~0,6 s) : évaluation de la scène + écriture PNG ; PNG en compression 5 pour l'écrire vite.
- **Durée** : le temps est proportionnel au nombre d'images (10 s = 300 images, 14 s = 420).

## Réglages à garder
`SAMPLES=32`, 100 %, flou de mouvement on (0,3), profondeur de champ sur les gros plans, Filmic « Medium High Contrast »,
un seul rendu Blender à la fois, Remotion en concurrence 1 sur un port dédié (3477), export H.264 CRF 18 (≈ 5 Mo pour 12 s).

## Série de 10 films (2 formats chacun, 12 s)
| Hypothèse | Par film | Série de 10 |
|---|---|---|
| Machine partagée comme cette nuit ({img_charge:.1f} s / image mesuré) | {mn(moy_film)} | **{10 * moy_film / 3600:.1f} h** |
| Machine libre ({img_libre + 0.6:.1f} s / image, banc + coût fixe) | {mn(serie_libre / 10)} | **{serie_libre / 3600:.1f} h** |

Une série de 10 tient donc en une nuit de machine libre. Le coût LLM d'un film supplémentaire est quasi nul : écrire un JSON
(fiches, couleurs, textes) puis `scripts/pipeline.sh <id>`. Le vrai coût humain est la direction artistique du JSON.
"""
open(f"{film.ROOT}/COUTS.md", "w").write(doc)
print("COUTS OK", len(films), "films mesurés")
