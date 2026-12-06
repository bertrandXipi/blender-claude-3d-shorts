"""Réglages par format, partagés par render.py et export_hud.py (exécutés dans Blender)."""
SIZES = {"h": (1920, 1080), "v": (1080, 1920), "c": (1080, 1080)}


def apply_format(sc, fmt):
    """Résolution + objectif de chaque caméra (lens_h / lens_v, zoom pendant le plan)."""
    w, h = SIZES[fmt]
    sc.render.resolution_x, sc.render.resolution_y = w, h
    for m in sc.timeline_markers:
        cd = m.camera.data
        base = cd["lens_h"] if fmt == "h" else cd["lens_v"] if fmt == "v" else (cd["lens_h"] + cd["lens_v"]) / 2
        cd.sensor_fit = "AUTO"
        if cd.animation_data:
            cd.animation_data_clear()
        cd.lens = base
        if cd["zoom"] != 1.0:
            cd.keyframe_insert("lens", frame=m.frame)
            cd.lens = base * cd["zoom"]
            cd.keyframe_insert("lens", frame=m.frame + round(59 * sc.get("k", 1.0)))  # durée du zoom suit la durée du film
