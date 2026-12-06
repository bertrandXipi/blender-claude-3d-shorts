"""Banc de coût de rendu Eevee (pour COUTS.md) : temps d'une image selon échantillons, résolution, flou de mouvement.
Une seule session Blender (shaders compilés une fois), image du plan large (rangement) et du gros plan final (profondeur de champ).
  FILM=epicerie Blender -b blender/epicerie.blend --python scripts/bench.py -- h
Écrit render/<film>/bench_<fmt>.json
"""
import json
import os
import sys
import time

import bpy

ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/scripts")
import film  # noqa: E402
from formats import apply_format  # noqa: E402

fmt = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
cfg = film.load(sc.get("film"))
apply_format(sc, fmt)
sc.render.filepath = "/tmp/bench_ignore.png"
images = {"large": film.T(210, cfg), "gros_plan": film.T(330, cfg)}
cas = [(16, 100, True), (32, 100, True), (48, 100, True), (64, 100, True), (32, 100, False), (32, 50, True)]
sc.frame_set(images["large"])
bpy.ops.render.render()  # chauffe : compilation des shaders, non comptée
res = []
for samples, pct, mb in cas:
    for nom, f in images.items():
        sc.frame_set(f)
        sc.eevee.taa_render_samples, sc.render.resolution_percentage, sc.eevee.use_motion_blur = samples, pct, mb
        t0 = time.time()
        bpy.ops.render.render()
        dt = round(time.time() - t0, 2)
        res.append({"samples": samples, "resolution_pct": pct, "flou_mouvement": mb, "image": nom, "secondes": dt})
        print("BENCH", samples, pct, mb, nom, dt, flush=True)
charge = os.getloadavg()[0]
out = f"{film.paths(cfg['id'])['render']}/bench_{fmt}.json"
json.dump({"film": cfg["id"], "format": fmt, "charge_systeme": round(charge, 1), "mesures": res}, open(out, "w"), indent=1)
print("BENCH OK", out, "charge", round(charge, 1))
