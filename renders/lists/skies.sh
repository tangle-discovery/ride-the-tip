#!/bin/bash
# quick look at skies through the lens of a picture, no machine:  bash renders/lists/skies.sh SHOT W H SPP WEATHER[:STEP] ...    (on the farm; STEP: how finely the clouds are walked through; DEV: lens options)
. $HOME/shop/env.sh 2>/dev/null || true; export CREW_DIR=$PWD/pic SHOTS_DIR=$PWD/pic/shots; n=$1 W=$2 H=$3 S=$4; shift 4; mkdir -p pic/try; e=${EV:--3.6}
blender -b --python-exit-code 3 -P renders/pic.py -- cam $n pic/try/$n.json $W $H > pic/try/cam.log 2>&1 || { tail -5 pic/try/cam.log; exit 1; }
for q in "$@"; do w=${q%%:*}; [ "$q" = "$w" ] || export STEP=${q#*:}; o=$(echo $q | tr : -); blender -b --python-exit-code 3 -P renders/sky.py -- plate $w pic/try/$o.exr $W $H $S pic/try/$n.json 2>&1 | grep "^sky\|rror"; python - pic/try/$o.exr $e <<'P'
import sys, subprocess, numpy as np; f=sys.argv[1]
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
try: import cv2; a=cv2.imread(f, -1)[..., 2::-1]
except Exception:
    subprocess.run(['blender','-b','--python-expr',f"import bpy,numpy as np; i=bpy.data.images.load(bpy.path.abspath(__import__('os').path.abspath('{f}'))); i.colorspace_settings.name='Non-Color'; w,h=i.size; np.save('{f[:-4]}.npy',np.array(i.pixels[:],np.float32).reshape(h,w,-1)[::-1,:,:3])"],stdout=subprocess.DEVNULL); a=np.load(f[:-4]+'.npy')
np.save(f[:-4]+'.npy', (a*2.**float(sys.argv[2])).astype(np.float16))
P
python renders/lens.py pic/try/$o.npy pic/try/$o.png $DEV; done
