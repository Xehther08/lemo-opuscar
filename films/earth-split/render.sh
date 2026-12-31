#!/bin/sh
# render.sh a|b: Cycles frames, resumable. The bright interior is rendered at 75% and upscaled in post.py; everything else is full size.
cd "$(dirname "$0")"
r() { blender -b -P scene.py -- --frames "$1" --scale "$2" --spp 4 --assets hi --out out/exr --threads 4 2>&1 | grep -E "FRAME|OSL f|Error:"; }
full() { n=$1; while [ "$n" -lt "$2" ]; do f=out/exr/f$(printf %04d "$n").exr; [ -f "$f" ] || { echo "MISSING $f: Blender stopped early (out of memory?), run again" >&2; exit 1; }; n=$((n+1)); done; }
case "$1" in
  a) r 0:588 100; full 0 588 ;;
  b) r 588:845 75; r 845:1068 100; full 588 1068 ;;
  *) echo "usage: render.sh a|b (one after the other: each needs about 7 GB of memory)" >&2; exit 2 ;;
esac
