#!/bin/bash
# Many pictures in one job on one card, answers in ~/lane/farm/done/JOB/pic/out:   renders/many.sh JOB LIST
# LIST: a file inside this folder tree, one picture a line:  TAG NAME [W H SAMPLES] [key=value ...] [-- lens options]      TAG "-" for none; no blanks inside a value
if [ "$1" = there ]; then
  cd "$(dirname "$0")/.."; r=0; while read -r t a; do [ -z "$t" ] && continue; [ "$t" = - ] && t=; echo "== $a"; set -f; TAG=$t bash renders/job.sh $a </dev/null || r=1; set +f; done < "$2"; exit $r
fi
set -e; cd "$(dirname "$0")/.."; export PATH=$HOME/shop/bin:$PATH; J=$1; L=$2
G=$(awk 'NF{t=$1=="-"?"":$1; printf "PD/out/%s%s.png PD/out/%s%s.refused.png ",$2,t,$2,t}' "$L" | sed "s/PD/${PIC_DIR:-pic}/g")
farm run $J --gpus 1 --cpus ${CPUS:-8} --hours ${HOURS:-2} --send renders/*.py renders/*.sh renders/sun.json "$L" crew/*.py cad/*.py cad/data data/reference.json run/cases --get $G ${PIC_DIR:-pic}/build.txt -- env PARTIAL="$PARTIAL" KEEP="$KEEP" PIC_FROM="${PIC_FROM:-build}" PIC_DIR="${PIC_DIR:-pic}" SKYSPP="${SKYSPP:-96}" PANO="$PANO" STEP="$STEP" bash renders/many.sh there "$L"
