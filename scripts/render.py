"""Rendu de blender/scene.blend (Blender en arrière-plan, process séparé).

FILM=<id> Blender -b blender/<id>.blend --python scripts/render.py -- <h|v|c> <stills|preview|final> [images...]
  h = 1920x1080, v = 1080x1920
  stills  : quelques images clés en PNG (contrôle rapide)
  preview : séquence complète à 50 %, 16 échantillons
  final   : séquence complète à 100 %, 64 échantillons
Sortie : render/<id>/<fmt>_<mode>/####.png
"""
import os
import sys

import bpy

ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
argv = sys.argv[sys.argv.index("--") + 1:]
fmt, mode = argv[0], argv[1]
frames = [int(f) for f in argv[2:]] or [20, 90, 135, 210, 248, 290, 340]

sys.path.insert(0, f"{ROOT}/scripts")
from formats import apply_format  # noqa: E402

sc = bpy.context.scene
apply_format(sc, fmt)
sc.render.resolution_percentage = 100 if mode == "final" else 50
sc.eevee.taa_render_samples = int(os.environ.get("SAMPLES", 64 if mode == "final" else 16))  # SAMPLES=32 pour relancer plus vite

sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.compression = 5  # écriture rapide (les PNG sont intermédiaires)
out = f"{ROOT}/render/{sc.get('film', 'epicerie')}/{fmt}_{mode}/"
if mode == "stills":
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = f"{out}{f:04d}.png"
        bpy.ops.render.render(write_still=True)
else:
    # reprise : les images déjà écrites sont sautées (un rendu tué en route repart où il s'était arrêté)
    sc.render.use_overwrite, sc.render.use_placeholder = False, True
    sc.render.filepath = out
    bpy.ops.render.render(animation=True)
print("RENDU OK", out)
