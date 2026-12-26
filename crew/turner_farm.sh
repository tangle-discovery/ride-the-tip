#!/bin/bash
# The turning tool on the farm: draws it in the job's own folder, tests it against the machine's solids that are there (stator with its new mounts first: crew/farm.sh stator), at both ends of the stroke.
# Brings home only the log. With angles behind it, also tests the way through the nose with the rotor turned: crew/turner_farm.sh 60 63 57
set -e -o pipefail; cd "$(dirname "$0")/.."; export PATH=$HOME/shop/bin:$PATH; N=turner-$(date +%H%M%S); S0=$(mktemp -d "$HOME/scratch/tmp/send.XXXX"); S=$S0/src-$N
mkdir -p $S/crew $S/cad $S/renders $S/data; cp crew/*.py crew/*.json $S/crew/; cp -r crew/fits crew/facts crew/font crew/checks $S/crew/; cp cad/*.py $S/cad/; cp -r cad/data $S/cad/; cp renders/cut.py renders/common.py $S/renders/; cp data/reference.json $S/data/; rm -f $S/crew/order.json
for f in analysis/*/*.json; do mkdir -p $S/$(dirname $f); cp $f $S/$f; done
cat > $S/job.sh <<'J'
. $HOME/shop/env.sh 2>/dev/null; W=$PWD; SRC=$(cd "$(dirname "$0")" && pwd); export CREW_DIR=$W/build SLOT_DIR=$W/build/slots SLOT_HELD=1 OMP_NUM_THREADS=2 CAD_THREADS=2 NUMBA_NUM_THREADS=${FARM_CPUS:-8}; export FARM_CPUS=${FARM_CPUS:-8} SLOT_GEO=$FARM_CPUS
case $(basename "$SRC") in src-turner-*) trap 'cd "$W"; rm -rf "$SRC"' EXIT;; esac; cd "$SRC"; bad=0
for t in 0 10; do echo "== stroke $t of 10 degrees"; TURNER_STROKE=$t TURNER_OUT=$SRC/tools python crew/turner_test.py JOBS=$FARM_CPUS show=40 2>&1 | grep -v "^slow" || bad=1; done
for a in "$@"; do echo "== way through the nose, rotor turned by $a"; python crew/checks/passage.py turn=$a || bad=1; done; exit $bad
J
sed -i '1a set -o pipefail' $S/job.sh; cd $S0; farm run $N --cpus 8 --hours 1 --send src-$N -- bash src-$N/job.sh "$@"; farm wait $N > /dev/null || true; rm -rf "$S0"; D=$HOME/lane/farm/done/$N; cut -c1-240 $D/log.txt; exit $(cat $D/exit)
