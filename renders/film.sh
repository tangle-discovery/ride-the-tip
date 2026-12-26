#!/bin/bash
# One film on the farm: renders/film.sh NAME [W H SAMPLES] [first:last:step]     four jobs of a quarter of the frames, one card each; the last one to end joins them.
# From here it starts the jobs and prints their names; there it is called again as: film.sh share NAME W H SAMPLES PART OF [range]
# The film for the repository (under 45 MB) comes back to ~/lane/farm/done/JOB/pic/film/NAME.mp4. The one in full quality, NAME-full.mp4, stays on the farm in pic/film; FULL=1 brings it too (its size is the last thing in the log).
main() {      # read whole before it runs: the file may be replaced by the next job meanwhile
set -e -o pipefail; cd "$(dirname "$0")/.."
if [ "$1" != share ]; then export PATH=$HOME/shop/bin:$PATH; n=$1 W=${2:-1920} H=${3:-1080} S=${4:-96}; N=${PARTS:-4} RUN=$(date +%H%M%S)
  [ $n != assembly ] || python3 renders/assembly.py count > /dev/null || exit 1      # refuses an order with empty benches before any card is taken
  for k in $(seq 0 $((N-1))); do j=film-$n-$k-$RUN; farm run $j --gpus 1 --cpus ${CPUS:-8} --hours ${HOURS:-4} --send renders/*.py renders/*.sh renders/sun.json crew/*.py crew/order.json cad/*.py cad/data data/reference.json run/cases --get "${PIC_DIR:-pic}/film/$n.mp4" $([ -n "$FULL" ] && echo "${PIC_DIR:-pic}/film/$n-full.mp4") "${PIC_DIR:-pic}/film/$n-*.jpg" $([ -n "$CROP" ] && echo "${PIC_DIR:-pic}/film/patch-*.ppm") -- env CROP=$CROP VIEW=$VIEW PARTIAL=$PARTIAL RUN=$RUN TIMING=$TIMING PIC_DIR=${PIC_DIR:-pic} KEEP="$KEEP" bash renders/film.sh share $n $W $H $S $k $N $5; done; exit; fi
command -v blender > /dev/null || . $HOME/shop/env.sh; shift; n=$1 W=$2 H=$3 S=$4 k=$5 N=$6 R=$7; export CREW_DIR=$PWD/${PIC_DIR:-pic} SHOTS_DIR=$PWD/${PIC_DIR:-pic}/shots; P=$CREW_DIR; D=$P/film/$n-$W-$RUN; find $P/film -maxdepth 1 -name "$n-*-*" -mmin +600 -exec rm -rf {} + 2>/dev/null || true; mkdir -p $D $P/sky
if [ -z "$KEEP" ]; then (flock 9; python renders/stage.py build $P) 9>$P/stage.lock; fi
py=film; [ $n = assembly ] && py=assembly; [ $n = assembly ] && sky=clear || sky=$(python - $n <<'E'
import re,sys; print(re.search(r"^ '%s': .*?sky='(\w+)'" % sys.argv[1], open('renders/film.py').read(), re.M)[1])
E
); (flock 9; [ -f $P/sky/$sky.exr ] && [ "$(cat $P/sky/$sky.of 2>/dev/null)" = "$(cat renders/sky.py renders/heaps.py | md5sum)" ] || { blender -b --python-exit-code 3 -P renders/sky.py -- pano $sky $P/sky/$sky.exr ${PANO:-6144} ${PANOSPP:-192} | grep "^sky\|rror"; cat renders/sky.py renders/heaps.py | md5sum > $P/sky/$sky.of; }) 9>$P/sky/$sky.lock
set +e; blender -b --python-exit-code 3 -P renders/$py.py -- $([ $py = film ] && echo $n) $D $W $H $S $k $N $R 2>&1 | grep --line-buffered -v "^Fra:\|^Saved\|^ *Time\|^Blender\|^$\|^Info"; r=${PIPESTATUS[0]}; set -e; [ $r = 0 ] || exit $r
( flock 9; if [ $n = assembly ]; then t=$(python renders/assembly.py count $R) || exit 1; t=${t##*$'\n'}; else t=$(python - $n $R <<'E'
import re,sys; s=re.search(r"^ '%s': .*?seconds=([\d.]+)" % sys.argv[1], open('renders/film.py').read(), re.M)[1]; n=round(float(s)*60); r=[int(x) for x in sys.argv[2].split(':')] if len(sys.argv)>2 else [0,n,1]; print(len(range(*r)))
E
); fi; have=$(ls $D | grep -c '^[0-9]*\.png$'); echo "$have of $t frames"; [ $have -ge $t ] && [ ! -f $D/joined ] || exit 0
  f=(-y -loglevel error -framerate 60 -pattern_type glob -i "$D/[0-9]*[0-9].png" -c:v libx264 -preset slow -pix_fmt yuv420p -movflags +faststart); ffmpeg "${f[@]}" -crf 14 $P/film/$n-full.mp4
  for q in 19 21 23 25 27 29; do ffmpeg "${f[@]}" -crf $q $P/film/$n.mp4; [ $(stat -c %s $P/film/$n.mp4) -lt 45000000 ] && break; done
  for x in 1 4 7; do ffmpeg -y -loglevel error -sseof -0.0$x -i $P/film/$n.mp4 -frames:v 1 $P/film/$n-$x.jpg 2>/dev/null || true; done; touch $D/joined; ls -la $P/film/$n*.mp4 ) 9>$D/join.lock
}; main "$@"; exit
