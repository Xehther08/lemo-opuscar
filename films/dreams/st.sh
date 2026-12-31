#!/bin/bash
# st.sh sheet.png t t t ... : stills in 4 parallel jobs, then a contact sheet
o=$1; shift; rm -rf /tmp/claude-0/s/998796404208/scratchpad/st; S=/tmp/claude-0/s/998796404208/scratchpad/st; mkdir -p $S; g=("" "" "" ""); i=0; for t in "$@"; do g[$((i%4))]+="$t,"; i=$((i+1)); done
for q in "${g[@]}"; do [ -n "$q" ] && (GL=swiftshader timeout 100 node render.mjs stills "${q%,}" $S 2>&1 | grep -v Performance | grep -v ^still | head -8) & done; wait
montage $(ls $S/*.png | sort -t_ -k2 -V) -resize 400x -tile 5x -geometry +4+4 $o 2>/dev/null || ffmpeg -v error -y -pattern_type glob -i "$S/*.png" -vf "scale=400:-1,tile=5x$(( ($i+4)/5 ))" -frames:v 1 $o
