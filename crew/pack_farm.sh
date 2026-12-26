#!/bin/bash
# crew/pack_farm.sh NAME   the full packing of crew/pack.py on the farm, for when this computer is busy; brings home page/src/machine.pack, the order that belongs to it and the list crew/pack_test.mjs compares with
# The marks of the drawing programs (closed/sum.json of every module) go into the head of the pack; crew/one_machine.py compares them.
# Only what is sent now is packed: a module or a frame left there by an earlier job is not looked at. (crew/pack_farm.sh there NAME FOLDER MODULE... is the half that runs on the farm.)
set -e
if [ "$1" = there ]; then
  H=$PWD; C=$H/packin/$2; R=$3; shift 3; mkdir -p packwork "$C/mod" "$C/now"; ln -sfn "$H/$R/now/closed" "$C/now/closed"; for m in "$@"; do ln -sfn "$H/$R/mod/$m" "$C/mod/$m"; done
  export CREW_MOD=$C/mod PACK_DIR=$H/packwork; python3 machine/crew/pack.py; node machine/crew/pack_test.mjs > pack_test.log 2>&1 || { tail -20 pack_test.log; exit 5; }; tail -8 pack_test.log; echo "HERE $C"; exit 0; fi
. ~/shop/env.sh; export PATH=$HOME/shop/bin:$PATH; N=${1:?name}; S=${CREW_DIR:-$HOME/scratch/crew}; R=${S#$HOME/}      # CREW_DIR: solids of another folder under the home folder
(cd ~/machine && python crew/frames.py > /dev/null); cd ~; M=$(cd "$S/mod"; for m in *; do [ -f "$m/closed/parts.json" ] && echo "$m"; done | xargs)
farm run "$N" --cpus "${CPUS:-6}" --hours 1 --send machine/crew/*.py machine/crew/pack_farm.sh machine/crew/pack_mesh.mjs machine/crew/pack_test.mjs machine/crew/order.json machine/page/src/unpack.js machine/page/node_modules/meshoptimizer "$R/now/closed/frames.json" $(for m in $M; do echo "$R/mod/$m/closed"; done) --get 'machine/page/src/machine.pack' 'machine/page/src/order.json.gz' 'packwork/job/src.json' 'pack_test.log' -- bash machine/crew/pack_farm.sh there "$N" "$R" $M
farm wait "$N"; D=~/lane/farm/done/$N; [ "$(cat "$D/exit")" = 0 ] || exit 1
P=$(sed -n 's/^HERE //p' "$D/log.txt" | tail -1); mkdir -p ~/scratch/pack/job
cp "$D/machine/page/src/machine.pack" "$D/machine/page/src/order.json.gz" ~/machine/page/src/; sed "s#$P/#$S/#g" "$D/packwork/job/src.json" > ~/scratch/pack/job/src.json; echo "packed; now: node page/build.mjs"
