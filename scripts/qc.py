"""Contrôle qualité automatique d'un film : pour chaque MP4 de out/<film>/
  - durée = durée du JSON (± 0,1 s), résolution attendue, piste audio présente, poids ≤ 16 Mo (limite WhatsApp)
  - 6 images fixes (milieu de chacun des 6 plans) → out/<film>/images/ ; chaque image doit être
    ni noire (luminance moyenne > 25) ni vide/uniforme (écart-type > 12)
Écrit out/<film>/qc.json. Code de sortie 1 si un contrôle échoue.
  FILM=<id> python3 scripts/qc.py
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film  # noqa: E402

cfg = film.load()
out = film.paths(cfg["id"])["out"]
ATTENDU = {"16x9": (1920, 1080), "9x16": (1080, 1920), "1x1": (1080, 1080)}
PLANS = [(1, 45), (46, 120), (121, 165), (166, 255), (256, 300), (301, 360)]  # animation de base
POIDS_MAX = 16e6


def probe(path):
    return json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                                     capture_output=True, text=True, check=True).stdout)


def still(path, t, dest, w, h):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-q:v", "3", dest], check=True)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1",
                          "-vf", "scale=192:-2", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    px = np.frombuffer(raw, np.uint8).astype(float)
    return round(float(px.mean()), 1), round(float(px.std()), 1)


rapport, ok_all = {"film": cfg["id"], "duree_attendue": cfg["duree"], "fichiers": {}}, True
os.makedirs(f"{out}/images", exist_ok=True)
mp4s = sorted(f for f in os.listdir(out) if f.endswith(".mp4"))
if not mp4s:
    print("QC KO : aucun MP4 dans", out)
    sys.exit(1)
for name in mp4s:
    path = f"{out}/{name}"
    d = probe(path)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = [s for s in d["streams"] if s["codec_type"] == "audio"]
    fmt = next((k for k in ATTENDU if k in name), None)
    dur, size = float(d["format"]["duration"]), int(d["format"]["size"])
    images = []
    for i, (a0, a1) in enumerate(PLANS, 1):
        t = (film.T((a0 + a1) / 2, cfg) - 1) / film.FPS
        dest = f"{out}/images/{fmt}-plan{i}.jpg"
        mean, std = still(path, t, dest, *ATTENDU[fmt])
        images.append({"plan": i, "t": round(t, 2), "fichier": os.path.relpath(dest, out), "luminance": mean, "ecart_type": std,
                       "ok": bool(mean > 25 and std > 12)})
    checks = {
        "duree": abs(dur - cfg["duree"]) <= 0.1,
        "resolution": fmt is not None and (int(v["width"]), int(v["height"])) == ATTENDU[fmt],
        "audio": bool(a),
        "poids": size <= POIDS_MAX,
        "plans_non_vides": all(im["ok"] for im in images),
    }
    ok = all(checks.values())
    ok_all &= ok
    rapport["fichiers"][name] = {"ok": ok, "controles": checks, "duree": round(dur, 2), "resolution": f"{v['width']}x{v['height']}",
                                 "codec": v["codec_name"], "audio": f"{a[0]['codec_name']} {a[0]['sample_rate']} Hz" if a else None,
                                 "poids_mo": round(size / 1e6, 2), "images": images}
    print(f"{'OK ' if ok else 'KO '} {cfg['id']}/{name} | {dur:.2f} s | {v['width']}x{v['height']} | audio {'oui' if a else 'NON'} | "
          f"{size / 1e6:.1f} Mo | plans " + " ".join(f"{im['luminance']:.0f}/{im['ecart_type']:.0f}" for im in images))
    for k, c in checks.items():
        if not c:
            print("    échec :", k)
rapport["ok"] = ok_all
json.dump(rapport, open(f"{out}/qc.json", "w"), ensure_ascii=False, indent=1)
sys.exit(0 if ok_all else 1)
