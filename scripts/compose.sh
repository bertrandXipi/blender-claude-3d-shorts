#!/usr/bin/env bash
# Export final FFmpeg : rendu Blender + surcouche Remotion (PNG transparents) + bande-son → out/<film>/<film>-<format>.mp4
#   FILM=<id> scripts/compose.sh <h|v|c>
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
f=$1; id=${FILM:-epicerie}
case $f in h) n=16x9 ;; v) n=9x16 ;; c) n=1x1 ;; esac
N=$(python3 -c "import sys;sys.path.insert(0,'scripts');import film;print(film.frames(film.load('$id')))")
for d in "render/$id/${f}_final" "render/$id/${f}_overlay"; do
  [ "$(ls "$d" | wc -l | tr -d ' ')" = "$N" ] || { echo "COMPOSE ÉCHEC : $d incomplet"; exit 1; }
done
mkdir -p "out/$id"
ffmpeg -y -loglevel error \
  -framerate 30 -i "render/$id/${f}_final/%04d.png" \
  -framerate 30 -pattern_type glob -i "render/$id/${f}_overlay/element-*.png" \
  -i "render/$id/audio.wav" \
  -filter_complex "[0:v][1:v]overlay=format=auto,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 18 -profile:v high -movflags +faststart \
  -c:a aac -b:a 192k -shortest "out/$id/$id-$n.mp4"
echo "COMPOSE OK out/$id/$id-$n.mp4"
