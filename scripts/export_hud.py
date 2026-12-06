"""Exporte, image par image, la position à l'écran de chaque produit → render/<film>/hud_<fmt>.json
pour la surcouche « vision de l'IA » de Remotion.

FILM=<id> Blender -b blender/<id>.blend --python scripts/export_hud.py -- <h|v|c>
"""
import json
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/scripts")
from formats import apply_format  # noqa: E402

fmt = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
apply_format(sc, fmt)

import film  # noqa: E402

CFG = film.load(sc.get("film"))  # fiches produit que l'IA « lit »

jars = sorted((o for o in bpy.data.objects if o.name.startswith("Bocal_") and o.type == "EMPTY" and "_" not in o.name[6:]), key=lambda o: o.name)
bodies = {j.name: bpy.data.objects[f"{j.name}_corps"] for j in jars}
frames = []
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cam = sc.camera
    items = []
    for j in jars:
        body = bodies[j.name]
        pts = [world_to_camera_view(sc, cam, body.matrix_world @ Vector(c)) for c in body.bound_box]
        if min(p.z for p in pts) <= 0:
            continue
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = 1 - max(p.y for p in pts), 1 - min(p.y for p in pts)
        if x1 < 0 or x0 > 1 or y1 < 0 or y0 > 1:
            continue
        # caché (robot, comptoir…) : un rayon caméra → centre du bocal touche autre chose
        center = body.matrix_world.translation
        origin = cam.matrix_world.translation
        hit, _, _, _, obj, _ = sc.ray_cast(dg, origin, (center - origin).normalized(), distance=(center - origin).length - 0.02)
        if hit and not obj.name.startswith(j.name):
            continue
        lab = bpy.data.objects.get(f"{j.name}_etiq")
        lu = lab.scale.x > 0.5 if lab else True
        items.append({"id": j.name, "b": [round(v, 4) for v in (x0, y0, x1, y1)], "ok": lu})
    frames.append({"cam": cam.name, "jars": items})

meta = {j.name: dict(zip(("nom", "prix"), CFG["produit"]["fiches"][int(j.name[6:])] if j.name[6:].isdigit() else CFG["produit"]["cadeau"])) for j in jars}
out = f"{film.paths(CFG['id'])['render']}/hud_{fmt}.json"
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump({"frames": frames, "produits": meta}, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
print("HUD OK", out, len(frames))
