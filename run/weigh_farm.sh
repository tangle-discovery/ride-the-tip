#!/bin/sh
# The weighing on another computer:  run/weigh_farm.sh    -> run/machine_drawn.json, mass.md, mass_rows.json, hub.json      called by run/run.sh when FARM=1
# Sends the solids of CREW_DIR/mod/*/closed (linked, not copied) and the drawing programs with their dates, and takes the weights only when no solid was built anew here meanwhile.
set -e; cd "$(dirname "$0")/.."; M="${CREW_DIR:-$HOME/scratch/crew}/mod"; n=weigh-$(date +%H%M%S); T=.farm-$n
stamp() { for f in "$M"/*/closed/parts.json; do stat -c '%Y %n' "$f"; done | cksum; }
S=$(stamp); mkdir "$T"; trap 'rm -rf "./.farm-${n:?}"' EXIT
mkdir "$T/run" "$T/data" "$T/crew" "$T/cad"; cp -p run/*.py run/*.json run/mass.md "$T/run/"; cp -p data/*.json "$T/data/"; cp -p crew/*.* "$T/crew/"; cp -p cad/*.* "$T/cad/"
for d in "$M"/*/closed; do m=$(basename "$(dirname "$d")"); mkdir -p "$T/solids/mod/$m"; cp -rl "$d" "$T/solids/mod/$m/closed" 2> /dev/null || cp -rpL "$d/." "$T/solids/mod/$m/closed"; done
farm run "$n" --cpus 1 --hours 1 --send "$T" --get "$T/run/machine_drawn.json" "$T/run/mass.md" "$T/run/mass_rows.json" "$T/run/hub.json" -- "cd $T && ${ALLOW_OLD:+ALLOW_OLD=1} CREW_DIR=\$PWD/solids python3 run/mass.py"
farm wait "$n" || { echo "the weighing stopped with a fault: ~/lane/farm/done/$n"; exit 1; }
[ "$S" = "$(stamp)" ] || { echo "solids were built anew while they were being weighed: nothing taken over"; exit 1; }
cp "$HOME/lane/farm/done/$n/$T/run/"* run/
