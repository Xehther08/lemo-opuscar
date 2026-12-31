#!/bin/bash
# Renders the film in parallel parts, builds the sound and muxes. GL=swiftshader on machines without a GPU.
set -e; cd "$(dirname "$0")"; export GL=${GL:-swiftshader}; PY=${PY:-python3}; mkdir -p parts; f=(0 188 375 524 673 975 1392); p=()
for i in ${ONLY:-0 1 2 3 4 5}; do node render.mjs video parts/p$i.mp4 30 $(python3 -c "print(${f[$i]}/30, ${f[$((i+1))]}/30+.001)") > parts/p$i.log 2>&1 & p+=($!); done
for q in "${p[@]}"; do wait $q; done
(cd snd && FILMDIR=$PWD $PY mix.py)
printf "file p%d.mp4\n" 0 1 2 3 4 5 > parts/list.txt
ffmpeg -y -v error -f concat -safe 0 -i parts/list.txt -i snd/mix.wav -map 0:v -map 1:a -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k -shortest -movflags +faststart why-you-forget-dreams.mp4
