#!/bin/bash
# THE ONE RUN of the order on frozen shapes, from the files of ONE commit, in legs, so that a machine that goes away takes one leg with it and not the night.
#   crew/order_final.sh COMMIT            sends the files of COMMIT, draws every part from them, takes the smallest step to its end (planned, checked), then plans and checks the whole
#   crew/order_final.sh COMMIT next       the next leg, in the folder that is there; nothing is drawn or planned twice
#   crew/order_final.sh COMMIT from JOB   the folder there is gone: draws again and goes on from what leg JOB brought home, if the shapes come out the same to the last byte
# A leg takes no new steps after LEG minutes (50): the steps under way then are lost, all others come home. Exit 75: there is more to do, call `next`. 0 or 1: the verdict stands in the last line.
#   SOLIDS=build/mod crew/order_final.sh COMMIT ...   takes the solids of that folder on the big machine (the one build of COMMIT) instead of drawing: copied first, and refused if a module there was not drawn from the source of COMMIT
#   AT=order_final2      another folder there, so that no older copy of the first one is taken for the state of today
#   TOOLS=DIR/tools      with `from`: the turning tool as the leg before had it, used only if its prints are the same
#   STORY=COMMIT2    the shapes and everything else of COMMIT, the story of the order (crew/order.py) of a later one: for kinds that are gone or new. Stands in the file `story`
# Copies nothing into crew/, clears nothing: the folder there (order_final) is cleared by hand when the results are home.
main() {
set -e -o pipefail; cd "$(dirname "$0")/.."; export PATH=$HOME/shop/bin:$PATH; C=$(git rev-parse --short "$1"); O=${AT:-order_final}; N=order-final-$(date +%H%M%S); send=()
if [ "$2" != next ]; then
  S=$(mktemp -d "$HOME/scratch/tmp/send.XXXX"); T=$S/$O; mkdir -p $T; git archive $C crew cad renders/cut.py renders/common.py data/reference.json analysis | tar x -C $T; rm -f $T/crew/order.json $T/crew/order_result.json $T/crew/order_great.json $T/crew/order_blocked.md; echo $C > $T/commit
  [ -z "$STORY" ] || { git show $STORY:crew/order.py > $T/crew/order.py; echo "$C, with crew/order.py of $(git rev-parse --short $STORY)" > $T/story; }
  cp crew/order_final.sh $T/crew/      # this script as it stands here: it starts the work and judges nothing
  if [ "$2" = from ]; then D=$(ls -d $HOME/lane/farm/done/$3/order_final*); grep -q "^commit $C," $HOME/lane/farm/done/$3/log.txt || { echo "$3 was not of commit $C"; exit 2; }; cp -r $D/out $T/out; [ -z "$TOOLS" ] || { mkdir -p $T/brought; cp -rp $TOOLS $T/brought/; }; for f in order.json order_blocked.md; do [ ! -f $D/crew/$f ] || cp $D/crew/$f $T/crew/; done; fi
  cd $S; send=(--send $O)
fi
farm run $N --cpus ${CPUS:-24} --hours 3 "${send[@]}" --get "$O/commit" "$O/story" "$O/crew/order*.json" "$O/crew/order_blocked.md" "$O/out/plan*" "$O/out/result_*.json" "$O/out/blocked_*.json" "$O/out/*.ok" "$O/out/check.key" "$O/out/meshes.md5" "$O/out/log/*" "$O/snap/log/*" "$O/snap/mod/*/closed/sum.json" -- bash $O/crew/order_final.sh there $C ${LEG:-50} "$SOLIDS"
echo "$N"; cd $HOME; farm wait $N > /dev/null || true; tail -n 60 $HOME/lane/farm/done/$N/log.txt | cut -c1-400; exit $(cat $HOME/lane/farm/done/$N/exit)
}
leg() {      # runs a command; after the leg's minutes it is ended while it still works on single steps, but not in the last sums over the whole. 75: ended so
"$@" & local p=$!; while kill -0 $p 2>/dev/null; do sleep 5
  if [ $((SECONDS-T0)) -gt $((MIN*60)) ] && [ -n "$(pgrep -P $p)" ] || [ $((SECONDS-T0)) -gt 9600 ]; then local k; k=$(pgrep -P $p || true); kill $p $k 2>/dev/null; wait $p 2>/dev/null; return 75; fi; done; wait $p; }
there() {
. $HOME/shop/env.sh 2>/dev/null; T0=$SECONDS; MIN=$2; free=$(awk '/MemAvailable/ {print int($2/3e6)}' /proc/meminfo); n=${FARM_CPUS:-8}; [ $n -le $free ] || n=$free; O=$(cd "$(dirname "$0")/.." && pwd); [ -d $O/crew ] && [ "$(cat $O/commit)" = "$1" ] || { echo "STOPPED: the folder of commit $1 is not here; use: from JOB"; exit 2; }
free=$(df -BG --output=avail . | tail -1 | tr -dc 0-9); cat $O/story 2>/dev/null; echo "commit $1, $n processors, $free GB free"; date; trap 'cd $O; touch commit out/plan* out/result_* out/blocked_* out/*.ok out/check.key out/meshes.md5 out/log/* crew/order*.json crew/order_blocked.md -c' EXIT      # the farm brings home only what is newer than the job: so everything that is known comes home with every leg
[ $free -ge 20 ] || { echo "STOPPED: less than 20 GB free"; exit 2; }
cd $O; mkdir -p snap/log snap/slots snap/now/closed out/log; export CREW_DIR=$O/snap ORDER_DIR=$O/out SLOT_GEO=14 SLOT_DIR=$O/snap/slots SLOT_HELD=1 OMP_NUM_THREADS=1 CAD_THREADS=1
if [ ! -f snap/drawn ]; then
  python crew/frames.py > /dev/null; export -f draw
  if [ -n "$3" ]; then W=$(dirname $O)/$3; r=$(dirname $W)/READY; [ -f $r ] || { echo "STOPPED: $r is not there"; exit 2; }; echo "READY says:"; head -c 1500 $r; echo
    for m in hub blade bearing genrotor stator yaw electrical cooling deck cover tower transition base; do [ -f $W/$m/closed/sum.json ] || { echo "STOPPED: no solids of $m in $3"; exit 2; }; mkdir -p snap/mod/$m; cp -rL $W/$m/closed snap/mod/$m/; [ ! -d $W/$m/open ] || cp -rL $W/$m/open snap/mod/$m/; done
    python crew/one_machine.py solids || { echo "STOPPED: these solids are not all drawn from the files of commit $1"; exit 2; }
  else
  printf '%s\n' stator hub electrical deck tower transition cover cooling genrotor yaw blade bearing base | xargs -P $(((n+1)/2)) -I% bash -c 'draw %'; fi
  k=$O/brought; if [ -f out/meshes.md5 ] && [ -d $k/tools ] && (cd $k 2>/dev/null && grep ' tools/mod/' $O/out/meshes.md5 | md5sum -c --quiet > /dev/null 2>&1); then cp -r $k/tools snap/; echo 'turning tool: the very solids of the leg before, by their print'; else
  mkdir -p snap/tools; CREW_DIR=$O/snap/tools timeout 1500 python crew/build.py turner closed > snap/log/turner.log 2>&1 || touch snap/log/turner.failed; fi
  grep -h "kinds,\|FAILED" snap/log/*.log | cut -c1-200; ls snap/log/*.failed 2>/dev/null && { echo "STOPPED: not everything could be drawn"; exit 2; }; find snap/mod snap/tools/mod -name "*.npz" -exec touch -d @1766620800 {} +      # one date for all: whether shapes are the same is told by their content, below, not by the hour they were drawn
  (cd snap; find mod tools/mod -name "*.npz" -o -name parts.json | sort | xargs md5sum) > snap/log/meshes.now; [ ! -f out/meshes.md5 ] || cmp -s snap/log/meshes.now out/meshes.md5 || { k=out.other-$(date +%H%M%S); mv out $k; mkdir -p out/log; rm -f crew/order.json; echo "the shapes came out otherwise than in the leg before: everything is planned again; what was brought is in $k"; }
  cp snap/log/meshes.now out/meshes.md5; touch snap/drawn; echo "drawn in $((SECONDS-T0)) s"
fi
cd crew
if [ ! -f ../out/first.ok ]; then t=$SECONDS; python order.py step=pile-1 > ../out/log/first_plan.log 2>&1 && python order.py join=pile-1 >> ../out/log/first_plan.log 2>&1 && { python order_check.py step==pile-1 show=20 > ../out/log/first_check.log 2>&1; [ -s ../out/result_=pile-1.json ]; } || { echo "STOPPED: the smallest step did not come to its end"; tail -n 5 ../out/log/first_*.log | cut -c1-300; exit 2; }
  echo "smallest step planned and checked to its end in $((SECONDS-t)) s"; rm -f order.json; touch ../out/first.ok; fi
if [ ! -f ../out/planned.ok ]; then r=0; leg python order.py JOBS=$n || r=$?; echo "plans so far: $(ls ../out/plan_*.json 2>/dev/null | wc -l)"; [ $r -le 1 ] || exit $r; touch ../out/planned.ok; echo "planned, $((SECONDS-T0)) s"; fi
r=0; leg python order_check.py JOBS=$n || r=$?; echo "steps checked so far: $(ls ../out/result_=*.json 2>/dev/null | wc -l)"; exit $r
}
draw() { timeout 3000 python crew/build.py $1 closed > snap/log/$1.log 2>&1 || touch snap/log/$1.failed; }
if [ "$1" = there ]; then there "$2" "$3" "$4"; else main "$@"; fi; exit
