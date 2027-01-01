#!/bin/sh
# preview.sh <name> <frames,comma> [cols]: half-size Cycles frames through the finishing pass, tiled
cd "$(dirname "$0")"; blender -b -P scene.py -- --frames "$2" --scale 50 --spp 4 --out out/$1 2>&1 | grep -E "FRAME|OSL f|Error:" > out/$1.log
../../.venv/bin/python post.py --frames "$2" --src out/$1 --out out/$1_p --scale .5 >> out/$1.log 2>&1
../../.venv/bin/python - "$1" "${3:-8}" <<'P'
import sys,glob,cv2,numpy as np
f=[cv2.imread(p) for p in sorted(glob.glob(f'out/{sys.argv[1]}_p/p*.png')) if 'tmp' not in p];n=int(sys.argv[2]);f=[cv2.resize(i,None,fx=.52,fy=.52,interpolation=cv2.INTER_AREA) for i in f]
while len(f)%n:f.append(np.zeros_like(f[0]))
cv2.imwrite(f'out/{sys.argv[1]}.jpg',np.vstack([np.hstack(f[i:i+n]) for i in range(0,len(f),n)]),[1,90])
P
