"""Props Remotion d'un film : format, durée, HUD exporté de Blender, textes → render/<film>/props_<fmt>.json
FILM=<id> python3 scripts/props.py <h|v|c>"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film  # noqa: E402

fmt = sys.argv[1]
cfg = film.load()
d = film.paths(cfg["id"])["render"]
hud = json.load(open(f"{d}/hud_{fmt}.json"))
out = f"{d}/props_{fmt}.json"
json.dump({"format": fmt, "overlay": True, "duree": cfg["duree"], "hud": hud, "textes": cfg["textes"]}, open(out, "w"), ensure_ascii=False)
print(out)
