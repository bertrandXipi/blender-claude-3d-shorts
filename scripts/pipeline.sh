#!/usr/bin/env bash
# Gabarit de film produit — une commande, un film :
#   JSON (config/films/<id>.json) → scène Blender → rendu 16:9 + 9:16 → vision IA → bande-son
#   → surcouche Remotion → export FFmpeg → contrôle qualité (6 images fixes par format)
#
#   scripts/pipeline.sh <id> [formats] [--skip-build] [--skip-render]
#     formats : "h v" par défaut (h=16:9, v=9:16, c=1:1)
#     SAMPLES=32 scripts/pipeline.sh cave   → réglage d'échantillons (défaut 32, cf. COUTS.md)
#     MCP=1 → la scène est construite par le connecteur MCP dans le Blender ouvert (sinon Blender en arrière-plan)
# Chaque étape est chronométrée dans render/<id>/temps.json (sert à COUTS.md).
# Un seul rendu à la fois (le Mac a déjà manqué de mémoire le 26/10).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BL=/Applications/Blender.app/Contents/MacOS/Blender
cd "$ROOT"
ID=${1:?usage: scripts/pipeline.sh <id> [formats] [--skip-build] [--skip-render]}; shift
FORMATS="h v"; BUILD=1; RENDER=1
for a in "$@"; do
  case "$a" in
    --skip-build) BUILD=0 ;;
    --skip-render) RENDER=0 ;;
    *) FORMATS="$a" ;;
  esac
done
export FILM=$ID SAMPLES=${SAMPLES:-32}
python3 -c "import sys;sys.path.insert(0,'scripts');import film;film.load('$ID')"  # valide le JSON avant tout
R=render/$ID; mkdir -p "$R"
T=$R/temps.json; [ -f "$T" ] || echo '{}' > "$T"
log() { echo "[$(date +%H:%M:%S)] $ID · $*"; }
step() {  # step <nom> <commande...> : chronomètre et enregistre la durée
  local name=$1; shift; local t0; t0=$(date +%s)
  "$@"
  python3 - "$T" "$name" "$(( $(date +%s) - t0 ))" "$SAMPLES" <<'PY'
import json, sys
p, k, s, smp = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
d = json.load(open(p)); d[k] = {"secondes": s, "samples": smp}; json.dump(d, open(p, "w"), indent=1)
PY
  log "$name : $(( $(date +%s) - t0 )) s"
}
build() {
  if [ "${MCP:-0}" = 1 ]; then vendor/blender-mcp/.venv/bin/python scripts/mcp_exec.py scripts/build_scene.py
  else "$BL" -b --factory-startup --python scripts/build_scene.py 2>&1 | grep -E "SCENE OK|Error|Traceback"; fi
}
render() {  # reprenable : Blender saute les images présentes ; jusqu'à 3 essais si Blender est tué (mémoire)
  local n; n=$(python3 -c "import sys;sys.path.insert(0,'scripts');import film;print(film.frames(film.load('$ID')))")
  for essai in 1 2 3; do
    "$BL" -b "blender/$ID.blend" --python scripts/render.py -- "$1" final 2>&1 | grep -E "RENDU OK|Error|Traceback" || true
    # placeholder vide laissé par un Blender tué : on le supprime pour qu'il soit refait
    find "$R/$1_final" -name '*.png' -size 0 -delete 2>/dev/null || true
    [ "$(ls "$R/$1_final" 2>/dev/null | wc -l | tr -d ' ')" = "$n" ] && return 0
    log "rendu $1 incomplet ($(ls "$R/$1_final" | wc -l | tr -d ' ')/$n), reprise (essai $essai)"
  done
  return 1
}
hud() { "$BL" -b "blender/$ID.blend" --python scripts/export_hud.py -- "$1" 2>&1 | grep -E "HUD OK|Error|Traceback"; }

[ $BUILD = 1 ] && { step scene build; rm -rf "$R"/*_final; }  # nouvelle scène : les anciennes images ne valent plus
step audio python3 scripts/make_audio.py
for f in $FORMATS; do
  [ $RENDER = 1 ] && step "rendu_$f" render "$f"
  step "hud_$f" hud "$f"
  step "surcouche_$f" scripts/overlay.sh "$f"
  step "export_$f" scripts/compose.sh "$f"
done
step qc python3 scripts/qc.py
log "terminé"
