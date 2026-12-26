#!/bin/bash
# One picture on the farm, answer in ~/lane/farm/done/JOB/pic/out:   renders/draw.sh NAME [W H SAMPLES] [key=value ...] [-- lens options]
# NAME: a line of SHOTS in renders/pic.py. The build is the one crew/farm.sh all left there in build/mod: meshes are never sent, only programs. NOWAIT=1 does not wait; TAG=-b keeps a variant apart; PARTS=4 draws a large picture as four strips on four cards, the job that ends last brings the whole
set -e; cd "$(dirname "$0")/.."; export PATH=$HOME/shop/bin:$PATH; RUN=${RUN:-$(date +%H%M%S)}; J=pic-$1$TAG-$RUN
if [ -n "$PARTS" ]; then n=$PARTS; unset PARTS; for k in $(seq 0 $((n-1))); do PART=$k/$n RUN=$RUN NOWAIT=1 bash renders/draw.sh "$@"; done; [ -n "$NOWAIT" ] || for k in $(seq 0 $((n-1))); do farm wait $J-p$k; done; exit; fi
[ -z "$PART" ] || J=$J-p${PART%/*}
farm run $J --gpus ${GPUS:-1} --cpus ${CPUS:-8} --hours ${HOURS:-1} --send renders/*.py renders/*.sh renders/sun.json crew/*.py cad/*.py cad/data data/reference.json run/cases --get "${PIC_DIR:-pic}/out/$1$TAG.png" "${PIC_DIR:-pic}/out/$1$TAG.refused.png" $([ -n "$SOLO" ] && echo "${PIC_DIR:-pic}/out/$1$TAG-p*.png") "${PIC_DIR:-pic}/build.txt" -- env PARTIAL="$PARTIAL" SOLO="$SOLO" PART="$PART" RUN="$RUN" TAG="$TAG" KEEP="$KEEP" PIC_FROM="${PIC_FROM:-build}" PIC_DIR="${PIC_DIR:-pic}" SKYSPP="$SKYSPP" PANO="$PANO" STEP="$STEP" CROP="$CROP" bash renders/job.sh "$@"
[ -n "$NOWAIT" ] || farm wait $J
