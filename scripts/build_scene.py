"""Construit le film produit « Lisible par l'IA » de zéro (Blender 3.4+), paramétré par config/films/<FILM>.json
(forme et matière du produit, couleurs, fiches, lumière, durée, décor, textes).

Deux usages, même résultat :
  - par le MCP : FILM=cave scripts/mcp_exec.py scripts/build_scene.py   (Blender ouvert, piloté depuis Claude Code)
  - en direct  : FILM=cave Blender --background --python scripts/build_scene.py
Sauvegarde blender/<FILM>.blend. Plans et timing de base (12 s) : docs/brief-realisateur.md.
"""
import math
import random
import sys

import bmesh
import bpy

ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
PH = f"{ROOT}/assets/polyhaven"
sys.path.insert(0, f"{ROOT}/scripts")
import film  # noqa: E402

CFG = film.load()
PROD = CFG["produit"]

# Traits de l'avatar : à caler sur refs/photos/ (couleurs RGB 0-1).
AVATAR = {
    "skin": (0.87, 0.66, 0.52),
    "hair": (0.22, 0.16, 0.12),
    "shirt": (0.078, 0.102, 0.29),  # #141a4a
    "beard": False,
    "glasses": False,
}

NAVY = (0.078, 0.102, 0.29)
GREEN = (0.024, 0.95, 0.455)  # #06f274
FPS, END = 30, 360

# ---------------------------------------------------------------- utilitaires


def srgb(c):
    """Couleur sRGB (comme dans la charte) vers linéaire pour Blender."""
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, color, rough=0.5, emit=0.0, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*srgb(color), 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission"].default_value = (*srgb(color), 1)
        p.inputs["Emission Strength"].default_value = emit
    return m


def smooth(obj):
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))


def prim(kind, name, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), material=None, parent=None, smooth_it=True, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(location=(0, 0, 0), **kw)
    o = bpy.context.active_object
    o.name = name
    if parent:
        o.parent = parent
    o.location, o.scale, o.rotation_euler = loc, scale, rot
    if material:
        o.data.materials.append(material)
    if smooth_it and kind not in ("cube", "plane"):
        smooth(o)
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    o.empty_display_size = 0.2
    return o


def key(obj, path, frame, value, interp=None):
    """Clé posée sur l'animation de base (12 s), étirée à la durée du film."""
    frame = film.T(frame, CFG)
    setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame)
    if interp:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if kp.co[0] == frame:
                        kp.interpolation = interp


def cut_mesh(obj, keep):
    """Supprime les sommets dont la position locale ne vérifie pas keep(co)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


# ---------------------------------------------------------------- remise à zéro

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.curves, bpy.data.images, bpy.data.actions):
    for b in list(coll):
        if b.name != "Render Result":
            coll.remove(b)
sc = bpy.context.scene
sc.timeline_markers.clear()
sc.frame_start, sc.frame_end, sc.render.fps = 1, film.frames(CFG), FPS
sc["k"], sc["film"] = film.k(CFG), CFG["id"]
random.seed(7)

# ---------------------------------------------------------------- décor

floor_m = bpy.data.materials.new("Sol_bois")
floor_m.use_nodes = True
nt = floor_m.node_tree
p = nt.nodes["Principled BSDF"]
tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (3, 3, 3)
nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
for f, inp, col in (("wood_floor_diff_1k.jpg", "Base Color", True), ("wood_floor_rough_1k.jpg", "Roughness", False)):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(f"{PH}/{f}")
    if not col:
        t.image.colorspace_settings.name = "Non-Color"
    nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], p.inputs[inp])
tn = nt.nodes.new("ShaderNodeTexImage")
tn.image = bpy.data.images.load(f"{PH}/wood_floor_nor_gl_1k.jpg")
tn.image.colorspace_settings.name = "Non-Color"
nm = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])

prim("plane", "Sol", scale=(6, 6, 1), material=floor_m, size=2)
prim("plane", "Mur", loc=(0, 3.05, 3), rot=(math.pi / 2, 0, 0), scale=(6, 3, 1), material=mat("Mur", film.hexrgb(CFG["decor"]["mur"]), 0.9), size=2)
prim("plane", "Plafond", loc=(0, 0, 3.4), scale=(6, 6, 1), material=mat("Plafond", (0.95, 0.95, 0.96), 0.9, emit=0.55), size=2)
prim("plane", "Mur_cote", loc=(-3.2, 0, 3), rot=(math.pi / 2, 0, math.pi / 2), scale=(6, 3, 1), material=mat("Mur2", (0.88, 0.87, 0.85), 0.9), size=2)

wood = mat("Etagere", (0.55, 0.38, 0.24), 0.6)
SHELF_X0, SHELF_X1, SHELF_Y = -1.75, 0.45, 2.8
SHELVES = (0.95, 1.45, 1.95)
for i, z in enumerate(SHELVES):
    prim("cube", f"Planche_{i}", loc=((SHELF_X0 + SHELF_X1) / 2, SHELF_Y, z - 0.02), scale=((SHELF_X1 - SHELF_X0) / 2, 0.22, 0.02), material=wood)
for x in (SHELF_X0, SHELF_X1):
    prim("cube", "Montant", loc=(x, SHELF_Y, 1.1), scale=(0.025, 0.22, 1.1), material=wood)

prim("cube", "Fond_etagere", loc=((SHELF_X0 + SHELF_X1) / 2, 3.03, 1.42), scale=((SHELF_X1 - SHELF_X0) / 2 + 0.05, 0.01, 0.62), material=mat("Fond_etagere", (0.83, 0.88, 0.86), 0.8))
ITEM_H = {"bocal": 0.255, "bouteille": 0.395, "boite": 0.223}[CFG["produit"]["forme"]]  # hauteur du produit
bpy.ops.object.text_add(location=((SHELF_X0 + SHELF_X1) / 2, 3.0, max(2.25, SHELVES[-1] + ITEM_H + 0.09)), rotation=(math.pi / 2, 0, 0))
sign = bpy.context.active_object
sign.name, sign.data.body = "Enseigne", CFG["decor"]["enseigne"]
sign.data.align_x, sign.data.size, sign.data.extrude, sign.data.space_character = "CENTER", 0.2, 0.015, 1.15
sign.data.materials.append(mat("Enseigne", NAVY, 0.4))
leaf = mat("Feuille", (0.2, 0.45, 0.25), 0.6)
pot = mat("Pot", (0.82, 0.5, 0.36), 0.7)
for px, py in ((-2.5, 2.4), (2.4, 2.5)):
    prim("cylinder", "Pot", loc=(px, py, 0.18), scale=(0.18, 0.18, 0.18), material=pot, vertices=24)
    for k in range(7):
        a_ = k * 2 * math.pi / 7
        prim("uv_sphere", "Feuillage", loc=(px + 0.12 * math.cos(a_), py + 0.12 * math.sin(a_), 0.55 + 0.15 * (k % 3)), scale=(0.16, 0.16, 0.22), material=leaf, segments=16, ring_count=8)
prim("cylinder", "Tapis", loc=(-0.4, -0.2, 0.004), scale=(0.85, 0.85, 0.004), material=mat("Tapis", (0.82, 0.74, 0.6), 0.95), vertices=64)
prim("cube", "Comptoir", loc=(1.3, 0.6, 0.5), scale=(0.65, 0.18, 0.5), material=mat("Comptoir", NAVY, 0.45))
prim("cube", "Comptoir_dessus", loc=(1.3, 0.6, 1.01), scale=(0.68, 0.21, 0.015), material=wood)
prim("cube", "Comptoir_liseré", loc=(1.3, 0.415, 0.9), scale=(0.65, 0.005, 0.012), material=mat("Liseré", GREEN, 0.4, emit=1.5))

# ---------------------------------------------------------------- produits (forme × matière)

JAR_COLORS = [film.hexrgb(h) for h in PROD["couleurs"]]
label_m = mat("Etiquette", GREEN, 0.5, emit=0.6)
label_txt = mat("Etiquette_trait", NAVY, 0.6)
# matière du contenant : rugosité, métal, vernis
MATIERE = {"verre": dict(rough=0.06, metal=0.0, coat=1.0), "metal": dict(rough=0.22, metal=0.9, coat=0.3),
           "ceramique": dict(rough=0.32, metal=0.0, coat=0.6), "carton": dict(rough=0.92, metal=0.0, coat=0.0)}[PROD["matiere"]]
cap_m = mat("Couvercle", (0.75, 0.6, 0.3), 0.3, metal=0.8)
# hauteur au sol quand le produit est couché (moitié de son épaisseur)
LYING_Z = {"bocal": 0.1, "bouteille": 0.068, "boite": 0.052}[PROD["forme"]]


def body_mat(name, color):
    m = mat(name, color, MATIERE["rough"], metal=MATIERE["metal"])
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Clearcoat"].default_value = MATIERE["coat"]
    return m


def label(name, root, loc, w=0.065, h=0.045):
    lab = empty(f"{name}_etiq", loc=loc, parent=root)
    prim("cube", f"{name}_etiq_fond", scale=(w, 0.003, h), material=label_m, parent=lab)
    for j, lw in enumerate((w * 0.7, w * 0.45)):
        prim("cube", f"{name}_etiq_l{j}", loc=(-w + lw + 0.012, -0.004, h * 0.4 - j * h * 0.55), scale=(lw, 0.002, h * 0.13), material=label_txt, parent=lab)
    return lab


def make_jar(name, color):
    """Un produit selon config : bocal, bouteille ou boîte. Origine au pied, face avant vers -y."""
    root = empty(name)
    m = body_mat(f"{name}_m", color)
    forme = PROD["forme"]
    if forme == "bocal":
        prim("cylinder", f"{name}_corps", loc=(0, 0, 0.11), scale=(0.1, 0.1, 0.11), material=m, parent=root, vertices=24)
        prim("cylinder", f"{name}_couv", loc=(0, 0, 0.235), scale=(0.104, 0.104, 0.02), material=cap_m, parent=root, vertices=24)
        lab = label(name, root, (0, -0.102, 0.11))
    elif forme == "bouteille":
        prim("cylinder", f"{name}_corps", loc=(0, 0, 0.13), scale=(0.066, 0.066, 0.13), material=m, parent=root, vertices=32)
        prim("uv_sphere", f"{name}_epaule", loc=(0, 0, 0.26), scale=(0.066, 0.066, 0.05), material=m, parent=root, segments=32, ring_count=12)
        prim("cylinder", f"{name}_col", loc=(0, 0, 0.33), scale=(0.022, 0.022, 0.06), material=m, parent=root, vertices=16)
        prim("cylinder", f"{name}_couv", loc=(0, 0, 0.385), scale=(0.025, 0.025, 0.02), material=cap_m, parent=root, vertices=16)
        lab = label(name, root, (0, -0.068, 0.12), w=0.05, h=0.055)
    else:  # boite (thé, conserve, biscuits)
        prim("cube", f"{name}_corps", loc=(0, 0, 0.1), scale=(0.075, 0.05, 0.1), material=m, parent=root)
        prim("cube", f"{name}_couv", loc=(0, 0, 0.205), scale=(0.078, 0.053, 0.018), material=cap_m, parent=root)
        lab = label(name, root, (0, -0.052, 0.09), w=0.055, h=0.05)
    return root, lab


slots = [(SHELF_X0 + 0.3 + c * 0.53, SHELF_Y - 0.05, z) for z in SHELVES for c in range(4)]
order = list(range(12))
random.shuffle(order)
placed = []


def free(loc, gap):
    return all(math.dist(loc[:2], q[:2]) > gap or abs(loc[2] - q[2]) > 0.3 for q in placed)


for n, i in enumerate(order):
    jar, lab = make_jar(f"Bocal_{i:02d}", JAR_COLORS[i % len(JAR_COLORS)])
    tx, ty, tz = slots[i]
    for _ in range(200):  # désordre, mais sans bocaux qui se traversent
        if n < 3:  # tombés par terre
            mess_loc = (random.uniform(-1.6, 0.2), random.uniform(1.4, 2.2), LYING_Z)
            mess_rot = (math.pi / 2, 0, random.uniform(0, math.pi))
            gap = 0.3
        else:
            z = random.choice(SHELVES)
            mess_loc = (random.uniform(SHELF_X0 + 0.15, SHELF_X1 - 0.15), SHELF_Y + random.uniform(-0.1, 0.06), z)
            mess_rot = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, math.pi))
            gap = 0.24
        if free(mess_loc, gap):
            break
    placed.append(mess_loc)
    s = 170 + n * 6
    key(jar, "location", 1, mess_loc)
    key(jar, "rotation_euler", 1, mess_rot)
    key(jar, "scale", s - 4, (1, 1, 1))
    key(jar, "scale", s, (1.1, 1.1, 0.8))  # anticipation
    key(jar, "location", s, mess_loc)
    key(jar, "rotation_euler", s, mess_rot)
    key(jar, "location", s + 6, ((mess_loc[0] + tx) / 2, (mess_loc[1] + ty) / 2, max(mess_loc[2], tz) + 0.45))
    key(jar, "rotation_euler", s + 12, (0, 0, 0))
    key(jar, "location", s + 12, (tx, ty, tz))
    key(jar, "scale", s + 12, (1.12, 1.12, 0.82))
    key(jar, "scale", s + 16, (1, 1, 1))
    key(lab, "scale", 1, (0, 0, 0), "CONSTANT")
    key(lab, "scale", s + 12, (0, 0, 0))
    key(lab, "scale", s + 16, (1.25, 1.25, 1.25))
    key(lab, "scale", s + 19, (1, 1, 1))

# ---------------------------------------------------------------- robot (agent IA)

R_LOC = (-0.5, -0.3, 0)
white = mat("Robot_blanc", (0.95, 0.95, 0.96), 0.25)
black = mat("Robot_visiere", (0.02, 0.02, 0.03), 0.1)
screen = mat("Robot_ecran", GREEN, 0.3, emit=6)

robot = empty("Robot_Rig", R_LOC)
prim("uv_sphere", "Robot_corps", loc=(0, 0, 0.45), scale=(0.32, 0.3, 0.32), material=white, parent=robot, segments=48, ring_count=24)
prim("uv_sphere", "Robot_visiere", loc=(0, -0.2, 0.5), scale=(0.24, 0.13, 0.15), material=black, parent=robot, segments=48, ring_count=24)
for sx in (-1, 1):
    prim("uv_sphere", "Robot_patte", loc=(0.14 * sx, 0, 0.08), scale=(0.08, 0.1, 0.08), material=white, parent=robot)
    prim("uv_sphere", "Robot_oreille", loc=(0.31 * sx, 0, 0.5), scale=(0.04, 0.06, 0.06), material=screen, parent=robot)
ant = empty("Robot_antenne", (0, 0, 0.76), robot)
prim("cylinder", "Antenne_tige", loc=(0, 0, 0.1), scale=(0.012, 0.012, 0.1), material=white, parent=ant)
prim("cube", "Antenne_bras", loc=(0.06, 0, 0.2), scale=(0.06, 0.01, 0.01), material=white, parent=ant)
prim("uv_sphere", "Antenne_boule", loc=(0.12, 0, 0.2), scale=(0.03, 0.03, 0.03), material=screen, parent=ant)

eye = empty("Robot_oeil", (0, -0.342, 0.5), robot)
eye.rotation_euler = (math.pi / 2, 0, 0)
bpy.ops.object.text_add()
q = bpy.context.active_object
q.name, q.data.body = "Robot_question", "?"
q.data.align_x, q.data.align_y = "CENTER", "CENTER"
q.data.size, q.data.extrude = 0.2, 0.004
q.data.materials.append(screen)
q.parent, q.location = eye, (0, 0, 0)
check = empty("Robot_check", parent=eye)
prim("cube", "Check_court", loc=(-0.035, -0.01, 0), rot=(0, 0, -0.8), scale=(0.035, 0.012, 0.004), material=screen, parent=check)
prim("cube", "Check_long", loc=(0.03, 0.02, 0), rot=(0, 0, 0.9), scale=(0.07, 0.012, 0.004), material=screen, parent=check)

T_OK = 262
key(q, "scale", 1, (1, 1, 1), "CONSTANT")
for f in range(12, 240, 24):  # clignote
    key(q, "scale", f, (1.15, 1.15, 1))
    key(q, "scale", f + 6, (1, 1, 1))
key(q, "scale", T_OK, (0, 0, 0), "CONSTANT")
key(check, "scale", 1, (0, 0, 0), "CONSTANT")
key(check, "scale", T_OK, (0.2, 0.2, 0.2))
key(check, "scale", T_OK + 4, (1.3, 1.3, 1.3))
key(check, "scale", T_OK + 8, (1, 1, 1))

# blague : l'antenne tourne comme un « chargement », puis s'arrête net
key(ant, "rotation_euler", 1, (0, 0, 0), "LINEAR")
key(ant, "rotation_euler", T_OK, (0, 0, 2 * math.pi * 12), "CONSTANT")

for f, rz in ((1, 0), (46, 0), (58, 0.55), (74, 0.55), (86, -0.55), (104, -0.55), (118, 0), (180, 0), (196, 0.5), (246, 0.5), (258, 0)):
    key(robot, "rotation_euler", f, (0, 0, rz))
for f in range(1, 262, 15):  # flottement
    key(robot, "location", f, (R_LOC[0], R_LOC[1], 0.015 * ((f // 15) % 2)))
for f, z, s in ((262, 0, (1, 1, 1)), (266, 0, (1.1, 1.1, 0.85)), (274, 0.38, (0.92, 0.92, 1.1)), (282, 0, (1.1, 1.1, 0.88)),
                (286, 0, (1, 1, 1)), (292, 0.2, (0.96, 0.96, 1.05)), (298, 0, (1.06, 1.06, 0.92)), (302, 0, (1, 1, 1))):
    key(robot, "location", f, (R_LOC[0], R_LOC[1], z))
    key(robot, "scale", f, s)

gift, gift_lab = make_jar("Bocal_cadeau", JAR_COLORS[0])
gift_lab.scale = (1, 1, 1)
key(gift, "location", 1, (0.95, 0.6, 1.025))
key(gift, "location", 286, (0.95, 0.6, 1.025))
key(gift, "location", 294, (0.2, 0.1, 1.55))
key(gift, "location", 302, (R_LOC[0], R_LOC[1], 0.77))
key(gift, "rotation_euler", 286, (0, 0, 0))
key(gift, "rotation_euler", 302, (0, 0, 2 * math.pi))

# ---------------------------------------------------------------- avatar

skin = mat("Peau", AVATAR["skin"], 0.55)
hair_m = mat("Cheveux", AVATAR["hair"], 0.7)
shirt = mat("Chemise", AVATAR["shirt"], 0.6)
eye_w = mat("Oeil_blanc", (0.97, 0.97, 0.97), 0.2)
eye_b = mat("Pupille", (0.02, 0.02, 0.02), 0.1)

av = empty("Avatar_Rig", (1.3, 1.0, 0))
torso = prim("cylinder", "Avatar_torse", loc=(0, 0, 0.95), scale=(0.28, 0.22, 0.36), material=shirt, parent=av, vertices=32)
prim("uv_sphere", "Avatar_epaules", loc=(0, 0, 1.28), scale=(0.3, 0.23, 0.1), material=shirt, parent=av)
prim("cylinder", "Avatar_cou", loc=(0, 0, 1.36), scale=(0.08, 0.08, 0.06), material=skin, parent=av)
neck = empty("Avatar_tete", (0, 0, 1.38), av)
H = 0.38  # tête de caricature
prim("uv_sphere", "Tete", loc=(0, 0, H * 0.85), scale=(H, H * 0.95, H * 1.05), material=skin, parent=neck, segments=48, ring_count=32)
hair = prim("uv_sphere", "Cheveux", loc=(0, 0.02, H * 0.85), scale=(H * 1.04, H * 1.0, H * 1.09), material=hair_m, parent=neck, segments=48, ring_count=32)
cut_mesh(hair, lambda co: co.z > 0.08 - 0.38 * co.y)  # frange haute devant, nuque basse
for sx in (-1, 1):
    prim("uv_sphere", "Oreille", loc=(H * sx, 0.02, H * 0.8), scale=(0.06, 0.04, 0.08), material=skin, parent=neck)
prim("uv_sphere", "Nez", loc=(0, -H * 0.97, H * 0.72), scale=(0.055, 0.05, 0.06), material=skin, parent=neck)
smile = prim("torus", "Sourire", loc=(0.02, -H * 0.9, H * 0.5), rot=(math.pi / 2, 0, 0), material=mat("Bouche", (0.35, 0.08, 0.08), 0.5),
             parent=neck, major_radius=0.11, minor_radius=0.016)
cut_mesh(smile, lambda co: co.y < -0.03)  # garde l'arc du bas (y local = vertical après rotation)
for f, k in ((1, 1), (138, 1), (146, 1.25), (175, 1), (318, 1), (326, 1.35)):
    key(smile, "scale", f, (k, k, 1 + (k - 1) * 0.6))
lids, brows = {}, {}
for side, sx in (("G", -1), ("D", 1)):
    e = empty(f"Oeil_{side}", (0.13 * sx, -H * 0.8, H * 0.98), neck)
    prim("uv_sphere", f"Oeil_{side}_blanc", scale=(0.085, 0.06, 0.095), material=eye_w, parent=e)
    pup = prim("uv_sphere", f"Oeil_{side}_pupille", loc=(0, -0.05, 0), scale=(0.04, 0.02, 0.045), material=eye_b, parent=e)
    for f, dx, dz in ((1, -0.02, -0.01), (118, -0.02, -0.01), (126, 0, 0), (176, -0.025, 0.01), (250, -0.025, 0.01), (300, 0, 0), (318, 0.006, 0)):
        key(pup, "location", f, (dx, -0.05, dz))  # suit le robot, puis l'étagère, puis la caméra
    lids[side] = prim("uv_sphere", f"Paupiere_{side}", loc=(0, -0.008, 0), scale=(0.092, 0.068, 0.0), material=skin, parent=e)
    brows[side] = prim("cube", f"Sourcil_{side}", loc=(0.13 * sx, -H * 0.86, H * 1.17), rot=(0, -0.12 * sx, 0), scale=(0.075, 0.02, 0.018), material=hair_m, parent=neck)
if AVATAR["beard"]:
    beard = prim("uv_sphere", "Barbe", loc=(0, -0.04, H * 0.62), scale=(H * 0.98, H * 0.92, H * 0.7), material=hair_m, parent=neck, segments=48, ring_count=32)
    cut_mesh(beard, lambda co: co.z < -0.1 and co.y < 0.3)
if AVATAR["glasses"]:
    rim = mat("Lunettes", (0.05, 0.05, 0.05), 0.3)
    for sx in (-1, 1):
        prim("torus", "Verre", loc=(0.13 * sx, -H * 0.95, H * 0.98), rot=(math.pi / 2, 0, 0), material=rim, parent=neck, major_radius=0.1, minor_radius=0.012)
    prim("cube", "Pont", loc=(0, -H * 0.97, H * 1.0), scale=(0.035, 0.01, 0.008), material=rim, parent=neck)

prim("cylinder", "Bras_gauche", loc=(-0.31, 0, 1.0), rot=(0, 0.15, 0), scale=(0.075, 0.075, 0.27), material=shirt, parent=av)
sh = empty("Epaule_D", (0.31, 0, 1.24), av)
prim("cylinder", "Bras_droit", loc=(0, 0, -0.26), scale=(0.075, 0.075, 0.26), material=shirt, parent=sh)
hand = prim("uv_sphere", "Main_droite", loc=(0, 0, -0.56), scale=(0.085, 0.085, 0.085), material=skin, parent=sh)
thumb = prim("uv_sphere", "Pouce", loc=(0, -0.04, -0.66), scale=(0.035, 0.035, 0.06), material=skin, parent=sh)

for f in range(1, END + 1, 30):  # respiration
    key(torso, "scale", f, (0.28, 0.22, 0.36))
    key(torso, "scale", f + 15, (0.285, 0.225, 0.366))
key(sh, "rotation_euler", 1, (0, -0.12, 0))
for f, ry in ((124, -0.12), (136, -2.55), (140, -2.4), (178, -2.4), (194, -0.12), (302, -0.12), (316, -2.75), (322, -2.6)):
    key(sh, "rotation_euler", f, (0, ry, 0))
for f, s in ((140, 1), (143, 1.35), (147, 1), (150, 1)):  # claquement de doigts
    key(hand, "scale", f, (0.085 * s,) * 3)
key(thumb, "scale", 1, (0, 0, 0), "CONSTANT")
key(thumb, "scale", 314, (0, 0, 0))
key(thumb, "scale", 320, (0.035, 0.035, 0.06))
for side in brows:
    b = brows[side]
    z0 = b.location.z
    for f, dz in ((1, 0), (128, 0), (134, 0.05), (158, 0.05), (166, 0), (318, 0), (324, -0.02 if side == "D" else 0.04), (344, 0)):
        key(b, "location", f, (b.location.x, b.location.y, z0 + dz))
for f, ry, rz in ((1, 0, 0), (124, 0, 0), (132, -0.15, 0), (160, 0, 0), (196, 0, -0.35), (250, 0, -0.35), (300, 0, -0.35), (312, 0.1, -0.2), (360, 0.12, -0.2)):
    key(neck, "rotation_euler", f, (0, ry, rz))
for side in lids:  # clin d'œil (œil droit), un clignement normal plus tôt
    l = lids[side]
    seq = [(1, 0)]
    for b in (60, 112, 205, 248, 290):  # clignements naturels
        seq += [(b, 0), (b + 3, 1.05), (b + 6, 0)]
    if side == "D":
        seq += [(322, 0), (327, 1.05), (338, 1.05), (344, 0)]
    for f, s in seq:
        key(l, "scale", f, (0.092, 0.068, 0.095 * s))

# ---------------------------------------------------------------- caméras (une par plan)


def camera(name, start, loc0, loc1, target, lens, lens_v, lens1=None, fstop=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd["lens_h"], cd["lens_v"] = lens, lens_v
    cd["zoom"] = (lens1 / lens) if lens1 else 1.0
    cam = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(cam)
    tgt = empty(f"{name}_cible", target)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    if fstop:  # gros plans : fond doux, sujet net
        cd.dof.use_dof, cd.dof.focus_object, cd.dof.aperture_fstop = True, tgt, fstop
    key(cam, "location", start, loc0)
    key(cam, "location", start + 90, loc1)
    m = sc.timeline_markers.new(name, frame=film.T(start, CFG))
    m.camera = cam
    return cam


CAMS = [
    camera("Plan1_robot", 1, (-0.5, -1.75, 0.62), (-0.5, -1.45, 0.6), (-0.5, -0.64, 0.52), 50, 40, fstop=4.0),
    camera("Plan2_large", 46, (-0.3, -5.6, 1.55), (0.1, -5.6, 1.5), (-0.2, 1.0, 0.9), 38, 30),
    camera("Plan3_avatar", 121, (1.25, -1.9, 1.55), (1.25, -1.9, 1.55), (1.3, 0.7, 1.45), 45, 30, fstop=3.5),
    camera("Plan4_rangement", 166, (-0.6, -4.6, 1.45), (-0.6, -3.7, 1.45), (-0.4, 2.0, 1.0), 34, 25),
    camera("Plan5_robot", 256, (-0.15, -2.1, 0.28), (-0.2, -2.0, 0.3), (-0.45, -0.62, 0.7), 33, 27, fstop=4.0),
    camera("Plan6_final", 301, (0.8, -1.7, 1.8), (0.85, -1.6, 1.8), (1.3, 0.66, 1.6), 40, 30, lens1=46, fstop=3.2),
]
sc.camera = CAMS[0]
for f, dx, dz in ((140, 0, 0), (143, 0.012, -0.008), (145, -0.009, 0.006), (147, 0.004, -0.003), (150, 0, 0)):
    key(CAMS[2], "location", f, (1.25 + dx, -1.9, 1.55 + dz))

# ---------------------------------------------------------------- lumière & rendu

world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
wn = world.node_tree
env = wn.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(f"{PH}/studio_small_08_1k.hdr")
wn.links.new(env.outputs["Color"], wn.nodes["Background"].inputs["Color"])
# préréglages : (force HDRI, [(nom, position, rotation, puissance, taille, couleur)])
LUMIERES = {
    "studio": (0.7, [("Lumiere_cle", (-2.2, -3.2, 4.2), (0.75, 0, -0.6), 900, 3, (1, 0.96, 0.9)),
                     ("Lumiere_decoupe", (2.5, 2.2, 3.5), (-0.9, 0, 2.4), 450, 2, (0.75, 0.82, 1))]),
    "chaude": (0.45, [("Lumiere_cle", (-2.4, -2.8, 3.6), (0.85, 0, -0.65), 1000, 2.5, (1, 0.78, 0.55)),
                      ("Lumiere_decoupe", (2.6, 2.0, 3.2), (-0.95, 0, 2.4), 650, 1.5, (1, 0.6, 0.35)),
                      ("Lumiere_ambre", (0.5, -1.0, 3.2), (0, 0, 0), 250, 4, (1, 0.85, 0.65))]),
    "froide": (0.85, [("Lumiere_cle", (-2.0, -3.4, 4.4), (0.7, 0, -0.55), 850, 3.5, (0.85, 0.93, 1)),
                      ("Lumiere_decoupe", (2.4, 2.4, 3.6), (-0.9, 0, 2.4), 500, 2, (0.55, 0.85, 1))]),
}
force, lights = LUMIERES[CFG["lumiere"]]
wn.nodes["Background"].inputs["Strength"].default_value = force

for name, loc, rot, power, size, col in lights:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = power, size, col
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location, lo.rotation_euler = loc, rot

sc.render.engine = "BLENDER_EEVEE"
ee = sc.eevee
ee.use_bloom, ee.bloom_intensity, ee.bloom_threshold = True, 0.04, 1.0
ee.use_gtao, ee.gtao_distance = True, 0.6
ee.use_soft_shadows = True
ee.shadow_cube_size = ee.shadow_cascade_size = "2048"
ee.taa_render_samples = 64
ee.use_motion_blur, ee.motion_blur_shutter = True, 0.3
sc.view_settings.view_transform = "Filmic"
try:
    sc.view_settings.look = "Medium High Contrast"
except TypeError:
    pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080

bpy.ops.wm.save_as_mainfile(filepath=film.paths(CFG["id"])["blend"])
print("SCENE OK", CFG["id"], len(bpy.data.objects), "objets", sc.frame_end, "images")
