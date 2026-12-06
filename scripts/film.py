"""Gabarit de film produit : lecture du JSON d'un film, chemins de travail, étirement du temps.
Importable dans Blender (build_scene, render, export_hud) et en Python système (audio, props, qc).

  FILM=<id> → config/films/<id>.json ; rendus dans render/<id>/, livrables dans out/<id>/
"""
import json
import os

ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
BASE_DUREE, FPS, BASE_FRAMES = 12.0, 30, 360  # l'animation est écrite pour 12 s, puis étirée

DEFAUTS = {
    "duree": 12,
    "lumiere": "studio",
    "produit": {"forme": "bocal", "matiere": "verre"},
    "decor": {"mur": "#e8ebf2"},
}
FORMES = ("bocal", "bouteille", "boite")
MATIERES = ("verre", "metal", "ceramique", "carton")
LUMIERES = ("studio", "chaude", "froide")


def film_id():
    return os.environ.get("FILM", "epicerie")


def load(fid=None):
    fid = fid or film_id()
    cfg = json.load(open(f"{ROOT}/config/films/{fid}.json"))
    for k, v in DEFAUTS.items():
        if isinstance(v, dict):
            cfg[k] = {**v, **cfg.get(k, {})}
        else:
            cfg.setdefault(k, v)
    cfg["id"] = fid
    assert 10 <= cfg["duree"] <= 15, "durée hors 10-15 s"
    assert cfg["produit"]["forme"] in FORMES, cfg["produit"]["forme"]
    assert cfg["produit"]["matiere"] in MATIERES, cfg["produit"]["matiere"]
    assert cfg["lumiere"] in LUMIERES, cfg["lumiere"]
    assert len(cfg["produit"]["fiches"]) == 12, "12 fiches produit attendues"
    return cfg


def k(cfg):
    """Facteur d'étirement du temps (1.0 pour 12 s)."""
    return cfg["duree"] / BASE_DUREE


def T(frame, cfg):
    """Image de l'animation de base (1..360) → image du film à la durée demandée."""
    return max(1, round(1 + (frame - 1) * k(cfg)))


def frames(cfg):
    return round(cfg["duree"] * FPS)


def paths(fid=None):
    fid = fid or film_id()
    r, o = f"{ROOT}/render/{fid}", f"{ROOT}/out/{fid}"
    return {"blend": f"{ROOT}/blender/{fid}.blend", "render": r, "out": o, "audio": f"{r}/audio.wav"}


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
