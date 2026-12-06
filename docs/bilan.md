# Bilan chiffré — pilote « Lisible par l'IA » (v1)

Nuit du 28/10/2026, session Claude Code (Opus 5.5) en autonomie. Mesures relevées pendant la session.

## Livrables
| Livrable | Fichier | Contrôle |
|---|---|---|
| MP4 16:9 | out/xipirons-lisible-ia-16x9.mp4 | 12,00 s · 1920×1080 · H.264 30 i/s · AAC 48 kHz · 4,7 Mo · fin lisible |
| MP4 9:16 | out/xipirons-lisible-ia-9x16.mp4 | 12,00 s · 1080×1920 · H.264 30 i/s · AAC 48 kHz · 4,9 Mo · fin lisible |
| Brief du réalisateur | docs/brief-realisateur.md | écrit avant tout objet 3D |
| Scène Blender | blender/scene.blend (+ scripts/build_scene.py) | rouverte : même image que le rendu final (PSNR 42,8 dB à l'image 135) |
| Projet Remotion | remotion/ (Film.tsx, Hud.tsx) | `npx tsc` OK, `npm run studio` pour éditer |
| Licences | SOURCES.md | 2 ressources Poly Haven CC0 vérifiées ; polices OFL ; son synthétisé |

Contrôle automatique : `python3 scripts/check_mp4.py out/*.mp4` (durée 10–15 s, résolution, piste audio, luminance de la dernière image).

## Temps réel (horodatage des commits et des journaux)
| Étape | Début → fin | Durée |
|---|---|---|
| Lecture du brief, choix du sujet (échanges) | 01:49 → 01:53 | 4 min |
| Relecture sécurité du connecteur MCP + installation + test cube | 01:53 → 01:59 | 6 min (dont 2 blocages de permission) |
| Brief réalisateur, charte, Poly Haven | 02:05 → 02:11 | 6 min |
| Scène + animation scriptées, 3 itérations de cadrage | 02:11 → 02:16 | 5 min |
| Rendu final Eevee 16:9 (360 img, 64 échantillons) | 02:16 → 02:40 | 24 min |
| Rendu final Eevee 9:16 | 02:40 → 03:30 | 50 min (machine saturée par d'autres sessions) |
| Audio, Remotion, HUD « vision IA », pipeline (en parallèle des rendus) | 02:20 → 03:20 | — |
| Montage : 2 échecs Remotion plein cadre → surcouche + FFmpeg | 02:50 → 03:36 | 46 min |
| **Total jusqu'aux 2 MP4 contrôlés** | 01:49 → 03:36 | **1 h 47** |

Sur une machine libre, la chaîne complète (`scripts/pipeline.sh`) tient en **~35 min** : rendu ~2,8 s/image au calme × 720 + surcouches ~4 min/format + export 1 min/format.

## Mémoire et charge
- Blender en rendu Eevee : ~200 à 280 Mo de mémoire résidente (pic mesuré 278 Mo), 1 seul rendu à la fois.
- Remotion (Chrome headless) : ~380 Mo ; **plantages « Target closed »** quand une autre session (what-if-cartoons) faisait aussi du Remotion à concurrence 3. Charge système observée : 90 à 178.
- Mémoire libre système pendant la nuit : 27 % à 70 %. Aucun processus tué par manque de mémoire de notre côté.
- Parade retenue : Remotion ne rend que la surcouche (PNG transparents, concurrence 1, 3 essais) ; FFmpeg compose. Plus léger et plus fiable que de faire décoder la vidéo 3D par Chrome.

## Usage Claude
- Non mesurable depuis la session (pas de compteur de jetons exposé). À lire dans `/cost` ou la console Anthropic.
- Ordre de grandeur : une session longue Opus, ~120 appels d'outils ; l'essentiel du temps machine est du rendu, pas du LLM.
- Une fois la chaîne figée en scripts, une déclinaison ne consomme presque plus de LLM : `VARIANTE=chocolaterie scripts/pipeline.sh`.

## Qualité : 6,5 / 10
Ce qui marche : histoire lisible sans le son en 12 s, gag de l'antenne « chargement », HUD « vision de l'IA » qui rend l'idée concrète (cadres rouges « ? » → verts, compteur 0→12/12, journal des fiches lues), charte Xipirons respectée, son synchronisé à l'image.

Défauts restants :
1. Personnages en formes simples (sphères, cylindres) : sympathique mais « démo technique », pas niveau studio ; pas de vrai rig à os, pas de mains.
2. Avatar générique (aucune photo) : il ne ressemble pas à Bertrand.
3. Éclairage plat, pas de flou de mouvement ni de profondeur de champ en v1 (préparés dans le script v2, pas encore rendus).
4. Décor pauvre (une étagère, un comptoir) ; plafond gris visible en 9:16 sur les plans larges.
5. Bocaux qui se traversent dans l'état « en désordre ».
6. Musique synthétique simple (correcte, pas mémorable).
7. Remotion plein cadre instable sous charge : contourné, pas résolu.

## Faisabilité pour une offre
- **Faisable** et reproductible : tout est scripté, une variante sectorielle = un fichier JSON.
- Le coût réel est le temps machine (rendu) et la direction artistique, pas le code.
- Pour vendre : passer à des personnages modélisés (ou kit de personnages CC0 rigués), et garder ce pipeline pour la mise en scène, le HUD et les déclinaisons.
