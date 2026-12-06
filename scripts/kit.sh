#!/usr/bin/env bash
# Kit de diffusion d'un film : couverture (carton final) + aperçu GIF léger (3,5 s, 12 i/s) par format.
# Rien n'est publié : tout reste dans out/<film>/. La page de revue est out/index.html (scripts/index.py).
#   FILM=<id> scripts/kit.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
id=${FILM:-epicerie}
cd "$ROOT/out/$id"
dur=$(python3 -c "import sys;sys.path.insert(0,'$ROOT/scripts');import film;print(film.load('$id')['duree'])")
for mp4 in "$id"-*.mp4; do
  base=${mp4%.mp4}
  ffmpeg -y -loglevel error -sseof -0.7 -i "$mp4" -frames:v 1 -q:v 2 "${base}-couverture.jpg"
  start=$(python3 -c "print(round($dur * 0.5, 2))")  # milieu du film : le rangement et le compteur
  ffmpeg -y -loglevel error -ss "$start" -t 3.5 -i "$mp4" \
    -vf "fps=12,scale='if(gt(ih,iw),360,480)':-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" \
    "${base}-apercu.gif"
done
ls -la | grep -E "couverture|apercu"
echo "KIT OK out/$id"
