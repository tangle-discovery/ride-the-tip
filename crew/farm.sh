#!/bin/bash
# Draw modules and test the fit on the big shared machine, answer in about a minute or two instead of ten. Needs the farm command.
#   crew/farm.sh yaw deck          sends the source, draws yaw and deck closed there, tests each against all its neighbours, brings back the meshes, lists and answers into the local CREW_DIR
#   crew/farm.sh fit yaw           only the test, with the solids that are there
#   crew/farm.sh all               draws all twelve, closed and open, and tests everything with everything
# All owners share one folder there (the last solids of everybody), so neighbours are as new as their owners made them. A module with FAILED or bad parts is told.
main() {      # read whole before it runs, so that an edit cannot disturb a copy that is waiting
set -e -o pipefail; cd "$(dirname "$0")/.."; export PATH=$HOME/shop/bin:$PATH; W=${CREW_DIR:-$HOME/scratch/crew}
[ "$1" = fit ] && { draw=; shift; } || draw=1; M="$*"; what="closed"; [ "$M" = all ] && { M="hub blade bearing genrotor stator yaw electrical cooling deck cover tower transition base"; what=both; all=1; }
N=crew-$(echo $M | tr ' ' '-' | cut -c1-24)-$(date +%H%M%S); get=(); for m in $M; do get+=("build/mod/$m/**" "build/fit_$m.json"); done; get+=('build/fit.json' 'build/facts.json')
S=$(mktemp -d "$HOME/scratch/tmp/send.XXXX"); S0=$S; S=$S0/src-$N; mkdir -p $S/crew $S/cad $S/renders $S/data; cp crew/*.py crew/*.sh crew/slot crew/*.json $S/crew/; cp -r crew/fits crew/facts crew/font $S/crew/; cp cad/*.py $S/cad/; cp -r cad/data $S/cad/; cp renders/cut.py renders/common.py $S/renders/; cp data/reference.json $S/data/; for f in analysis/*/*.json; do mkdir -p $S/$(dirname $f); cp $f $S/$f; done; rm -f $S/crew/order.json      # a copy, because others write while we pack      # its own copy of the source there: a newer one sent meanwhile must not change a job that is drawing
cd $S0; farm run $N --cpus ${CPUS:-$([ -n "$all" ] && echo 24 || echo 8)} --hours 2 --send src-$N --get "${get[@]}" -- bash src-$N/crew/farm_job.sh "$draw" "$what" "$all" $M
farm wait $N > /dev/null || true; D=$HOME/lane/farm/done/$N; cd $HOME; rm -rf $S0; cat $D/log.txt | grep -v "^slow\|\[slot\]" | cut -c1-220
if [ -n "$draw" ]; then for m in $M; do for h in closed open; do s=$D/build/mod/$m/$h; [ -f $s/parts.json ] || continue; d=$W/mod/$m; [ $d/$h/parts.json -nt $s/parts.json ] && { echo "$m $h: the solids here are newer, kept"; continue; }; mkdir -p $d; rm -rf $d/$h.farm; cp -rp $s $d/$h.farm; rm -rf $d/$h.old; [ -d $d/$h ] && mv $d/$h $d/$h.old; mv $d/$h.farm $d/$h; done
done; fi
for f in $D/build/fit*.json; do [ -f "$f" ] && cp $f $W/; done; rm -rf $D/build; exit $(cat $D/exit)
}
main "$@"; exit
