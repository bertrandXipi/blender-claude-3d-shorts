#!/usr/bin/env bash
# Surcouche Remotion (titres + vision IA) en PNG transparents, avec relance si Chrome tombe (mémoire).
#   FILM=<id> scripts/overlay.sh <h|v|c>
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
f=$1; id=${FILM:-epicerie}
n=$(python3 -c "import sys;sys.path.insert(0,'scripts');import film;print(film.frames(film.load('$id')))")
props=$(FILM=$id python3 scripts/props.py "$f")
dir="render/$id/${f}_overlay"
for essai in 1 2 3; do
  rm -rf "$dir"
  (cd remotion && npx remotion render "Surcouche-$f" "../$dir" --props="$props" --sequence --image-format=png \
     --concurrency=1 --timeout=120000 --port=3477 --log=error 2>&1 | grep -v Sequoia)
  got=$(ls "$dir" 2>/dev/null | wc -l | tr -d ' ')
  [ "$got" = "$n" ] && { echo "OVERLAY OK $dir ($n images)"; exit 0; }
  echo "surcouche $f : $got/$n images (essai $essai), relance"
done
echo "OVERLAY ÉCHEC $dir"; exit 1
