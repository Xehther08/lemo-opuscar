#!/bin/sh
# Rebuild the film from source: sh build.sh (needs blender >= 5.0, ffmpeg >= 7 and the library's .venv; about 4 h on 4 CPU cores and 8 GB of free memory)
# Every step skips work that is already done, so it can be stopped and restarted.
set -e
cd "$(dirname "$0")"; PY=../../.venv/bin/python
$PY physics_check.py
$PY textures.py
[ -f out/geo.npz ] || $PY gen_geo.py
[ -f tex/flow.exr ] || $PY bake.py
sh render.sh a; sh render.sh b
$PY post.py --frames 0:1068 --out out/film
$PY timeline.py
$PY mix.py
ffmpeg -v error -y -framerate 24 -i out/film/p%04d.png -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:v libx264 -preset slow -crf 14 -movflags +faststart out/video.mp4
sh ../../core/render/mux.sh out/video.mp4 out/mix.wav earth-split.mp4 24 0   # no LEMO_COLOR: video.mp4 is already limited-range bt709, converting it again washes out the blacks
$PY check_film.py earth-split.mp4
ffmpeg -v error -y -ss 40 -i earth-split.mp4 -frames:v 1 -q:v 2 poster.jpg
