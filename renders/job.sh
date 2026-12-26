#!/bin/bash
# runs on the farm, started by renders/draw.sh:  job.sh NAME [W H SAMPLES] [key=value ...] [-- lens options]
# meshes -> pic/ (once a build), sky (once a weather), what the lens sees of the sky, the picture, the development
main() {      # read whole before it runs: the file may be replaced by the next job meanwhile
set -e -o pipefail; command -v blender > /dev/null || . $HOME/shop/env.sh; cd "$(dirname "$0")/.."; export CREW_DIR=$PWD/${PIC_DIR:-pic} SHOTS_DIR=$PWD/${PIC_DIR:-pic}/shots; P=$CREW_DIR; mkdir -p $P/sky $P/out
b() { set +e; blender -b --python-exit-code 3 -P "$@" 2>&1 | grep --line-buffered -v "^Fra:\|^Saved\|^ *Time\|^Blender\|^$\|Warning: \|^Info"; local r=${PIPESTATUS[0]}; set -e; return $r; }
if [ -z "$KEEP" ]; then (flock 9; python renders/stage.py ${PIC_FROM:-build} $P) 9>$P/stage.lock; fi
name=$1; shift; read W H S <<< $(python - $name <<'E'
import re,sys; t=open('renders/pic.py').read(); l=re.search(r"^ '%s': (dict\(.*\)),?}?$" % sys.argv[1], t, re.M); d=eval(l.group(1), {'on_shaft': lambda *a: a, 'CUT': (), 'BOAT': eval(re.search(r'^BOAT = (dict\(.*\))$', t, re.M).group(1))}); print(*d['size'], d['spp'])
E
); if [[ "$1" =~ ^[0-9]+$ ]]; then W=$1 H=$2 S=$3; shift 3; fi
o=(); while [ $# -gt 0 ] && [ "$1" != -- ]; do o+=("$1"); shift; done; [ "$1" = -- ] && shift
sk=$name$TAG${PART:+-p${PART%/*}}; b renders/pic.py -- cam $name $P/out/$sk.json $W $H "${o[@]}"; sky=$(python -c "import json;print(json.load(open('$P/out/$sk.json')).get('sky') or '')")
if [ -n "$sky" ]; then
  (flock 9; [ -f $P/sky/$sky.exr ] && [ "$(cat $P/sky/$sky.of 2>/dev/null)" = "$(cat renders/sky.py renders/heaps.py | md5sum)" ] || b renders/sky.py -- pano $sky $P/sky/$sky.exr ${PANO:-6144} ${PANOSPP:-192} && cat renders/sky.py renders/heaps.py | md5sum > $P/sky/$sky.of) 9>$P/sky/$sky.lock
  (flock 9; k=$(cat $P/out/$sk.json renders/sky.py renders/heaps.py | md5sum | cut -c1-12)-$W-${SKYSPP:-96}; [ "$(cat $P/sky/$sk.key 2>/dev/null)" = $k ] || { b renders/sky.py -- plate $sky $P/sky/view-$sk.exr $W $H ${SKYSPP:-96} $P/out/$sk.json; echo $k > $P/sky/$sk.key; }) 9>$P/sky/$sk.lock
fi
b renders/pic.py -- draw $name $P/out/$name$TAG $W $H $S "${o[@]}"
dev=$(python -c "import json;print(json.load(open('$P/out/$sk.json')).get('dev') or '')")
if [ -n "$SOLO" ]; then python renders/lens.py $P/out/$name$TAG-p${PART%/*}.npy $P/out/$name$TAG-p${PART%/*}.png $dev line=0 "$@"; exit 0; fi      # one strip alone, for a look; raw light stays on the farm
if [ -n "$PART" ]; then      # the last strip to end joins them all
  n=${PART#*/}; touch $P/out/$name$TAG-p${PART%/*}.done-$RUN; flock $P/out/$name$TAG.join true; [ $(ls $P/out/$name$TAG-p*.done-$RUN | wc -l) = $n ] && mkdir $P/out/$name$TAG.joined-$RUN 2>/dev/null || { echo "strip $PART is there"; exit 0; }
  python -c "import sys; sys.path.insert(0,'renders'); import common; common.join('$P/out/$name$TAG', $n, $H)"
fi
python renders/lens.py $P/out/$name$TAG.npy $P/out/$name$TAG.png $dev "$@"
}; main "$@"; exit
