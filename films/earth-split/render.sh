#!/bin/sh
# render.sh a|b: Cycles frames, resumable. The bright interior is rendered at 75% and upscaled in post.py; everything else is full size.
cd "$(dirname "$0")"
r() { blender -b -P scene.py -- --frames "$1" --scale "$2" --spp 4 --assets hi --out out/exr --threads 4 2>&1 | grep -E "FRAME|OSL f|Error:"; }
case "$1" in
  a) r 0:588 100 ;;
  b) r 588:845 75; r 845:1068 100 ;;
esac
