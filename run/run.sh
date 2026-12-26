#!/bin/sh
# Everything in run/ again from the solids of today, by one command.
#   RECORD=1 FARM=1 run/run.sh two      THE FINAL RUN, from the solids as they lie there: everything below, on the farm
#   run/run.sh                 weigh, limits of the tower rings (analysis/strength), beats, seven cases, the same in other winds for three machines, the load set for tower and pile, the load series for analysis/ (run/strength_loads.mjs), published and measured figures (run/published.mjs), the emergency stop at every wind (run/stop_check.mjs), table, check
#   run/run.sh two             also the same cases in OpenFAST 4.2.1 (all but the start): OPENFAST=path/of/openfast LIBDISCON=path/of/libdiscon.so DECK=the OpenFAST folder of IEA-15-240-RWT, commit 28ae083
#   run/run.sh codes           only OpenFAST, against the weights as stored
#   RECORD=1 run/run.sh ...    after the drawing changed on purpose: writes the new headline numbers down instead of comparing with the old
#   WEIGH=0                    leaves out the weighing: the weights in run/machine_drawn.json as they stand
#   STOP_PITCH='[[0,1]]'      another pitch program of the emergency stop than the one in run/settings.json
#   SHARE=5                    only every twentieth run of the load set for tower and pile (run/load_set.mjs) and one short run each for the load series, to try the chain; TRY=1 leaves what comes back on the farm's shelf (~/lane/farm/done) and out of run/
#   CODES="stop-12-stiff"     only these cases of OpenFAST (names: run/openfast.py)
#   QUICK=1                    the shortest case of each kind through to the files the page reads: before every long run. Its numbers mean nothing, so in a copy of the folder only
#   JOBS=100                   processes at once (default: all processors)      SEEDS="1 2 3"   the other winds (default ten)
#   FARM=1 run/run.sh ...      weighs and runs everything on a machine reached by a command called farm, brings the results back
# Needs node 20 and python with numpy. The solids are made by ./make.sh and lie in CREW_DIR; without them the weights in run/machine_drawn.json are used as they stand.
# OPENFAST, LIBDISCON and DECK are looked for in ~/ref when they are not given. How long it takes: run/README.md.
[ -z "$QUICK" ] || { export SHARE=5 SEEDS=101 STOP_WINDS=13 ALLOW_OLD=1; CODES="${CODES:-turb-12-stiff stop-12-stiff stop-12-bend gust-12-stiff storm-12-stiff}"; }
set -e; [ -n "$SHARE" ] || unset SHARE; cd "$(dirname "$0")/.."; [ -e "$HOME/shop/env.sh" ] && . "$HOME/shop/env.sh"; export OMP_NUM_THREADS=1 RUN_DIR="${RUN_DIR:-$(mktemp -d)}"; mkdir -p "$RUN_DIR"
R="$HOME/ref"; [ -n "$INSIDE" ] || export OPENFAST="${OPENFAST:-$R/openfast_kit/bin/openfast}" LIBDISCON="${LIBDISCON:-$R/openfast_kit/lib/libdiscon.so}" DECK="${DECK:-$R/IEA-15-240-RWT/OpenFAST}"
command -v node > /dev/null || { echo "no node here"; exit 1; }
ends() {   # what is done where the solids and the page are: numbers checked, new load series laid beside the old, numbers of the page read out of the new files
  node run/check.mjs || r=1
  node --input-type=module -e "import { rating } from '$PWD/run/machine.mjs'; import fs from 'node:fs'; const q = JSON.parse(fs.readFileSync('run/published.json')).rating; console.log('OUTPUT follows the ' + q + ' generator' + (q === rating ? '' : ', but page/rating.json now says ' + rating)); process.exit(q === rating ? 0 : 1)" || r=1
  python analysis/strength/take_loads.py run/strength_loads || echo "the load series could not be compared"; echo "to take them: python analysis/strength/take_loads.py run/strength_loads write; sh analysis/lives.sh"
  [ ! -e page/src/machine.pack ] || { node page/values.mjs > "$RUN_DIR/page.txt" 2>&1 || r=1; echo "numbers of the page: $(wc -l < "$RUN_DIR/page.txt") read, $(grep -c MISSING "$RUN_DIR/page.txt" || true) missing"; grep MISSING "$RUN_DIR/page.txt" | cut -c1-160 || true; }
  return ${r:-0}; }
if [ -n "$INSIDE" ]; then echo "weights came with us"; elif [ "$1" != codes ] && [ "$WEIGH" != 0 ] && [ -e "${CREW_DIR:-$HOME/scratch/crew}/mod/blade/closed/parts.json" ]; then if [ "$FARM" = 1 ]; then sh run/weigh_farm.sh; else python run/mass.py; fi; python analysis/strength/tower_walls.py limits; else echo "weights as stored"; fi
if [ "$FARM" = 1 ] && [ -z "$INSIDE" ]; then W=$(cksum < run/machine_drawn.json); n=run-$(date +%H%M%S)$1; T=.farm-$n; mkdir $T; trap 'rm -rf $T' EXIT; cp -r sim run data $T/; mkdir -p $T/analysis/strength; cp analysis/strength/ring_limits.json $T/analysis/strength/ 2>/dev/null || true; mkdir $T/analysis/shaft; cp analysis/shaft/results_fatigue.json $T/analysis/shaft/; cp machine.json $T/; mkdir $T/analysis/common $T/analysis/support; cp analysis/common/*.mjs $T/analysis/common/; cp analysis/strength/*.mjs $T/analysis/strength/; cp analysis/support/*.mjs $T/analysis/support/; mkdir -p $T/validation/measured $T/page; cp page/rating.json $T/page/; cp validation/*.* $T/validation/; cp validation/measured/* $T/validation/measured/; rm -rf $T/run/strength_loads; rm -rf $T/run/__pycache__
  if [ -n "$1" ]; then mkdir -p $T/of/bin $T/of/lib; cp "$OPENFAST" $T/of/bin/; cp "$LIBDISCON" $T/of/lib/; cc -std=c99 -shared -fPIC -O2 -o $T/of/lib/libstop.so run/stop_program.c -ldl; L=$(dirname "$OPENFAST")/../lib; cp -L $L/libgfortran.so.5 $L/libquadmath.so.0 $L/libgcc_s.so.1 $T/of/lib/; cp -r "$DECK" $T/deck; fi
  farm run "$n" --cpus "${JOBS:-32}" --hours "${HOURS:-12}" --send $T --get $(for q in campbell.json campbell.md cases.md seeds.json headlines.json two_codes.json two_codes.md load_set.json published.json published.md energy.json stop_check.json stop_check.md; do echo "$T/run/$q"; done) "$T/run/cases/*" "$T/run/film/*" "$T/run/strength_loads/*" "$T/validation/measured/mod0_*.json" "$T/out/log/all.txt" "$T/out/log/times.txt" "$T/out/of/*/log.txt" -- "cd $T && INSIDE=1 ${PROBE:+PROBE=1} RECORD=$RECORD SEEDS='$SEEDS' CODES='$CODES' SHARE=$SHARE ${STOP_WINDS:+STOP_WINDS='$STOP_WINDS'} ${STOP_PITCH:+STOP_PITCH='$STOP_PITCH'} JOBS=${JOBS:-32} OPENFAST=\$PWD/of/bin/openfast LIBDISCON=\$PWD/of/lib/libdiscon.so DECK=\$PWD/deck RUN_DIR=\$PWD/out sh run/run.sh $1"
  rm -rf $T; farm wait "$n" || { echo "it stopped with a fault; what came back lies in ~/lane/farm/done/$n"; exit 1; }; [ -z "$PROBE$TRY" ] || exit 0; [ "$W" = "$(cksum < run/machine_drawn.json)" ] || { echo "the weights changed here while it ran; its results stay in ~/lane/farm/done/$n"; exit 1; }
  cp -r "$HOME/lane/farm/done/$n/$T/run/." run/; cp "$HOME/lane/farm/done/$n/$T"/validation/measured/mod0_*.json validation/measured/; echo "back from the farm"; ends; exit; fi
if [ -n "$PROBE" ]; then node --version; MACHINE=published node run/cases.mjs gust 101; python run/openfast.py "$DECK" "$OPENFAST" "$LIBDISCON" "$RUN_DIR/of" turb-12-stiff 2; tail -n 3 "$RUN_DIR/of/turb-12-stiff/log.txt"; ls -l "$RUN_DIR"/of/*/*/*.outb; exit; fi   # PROBE=1: does everything needed run on that computer?
S="${SEEDS:-101 102 103 104 105 106 107 108 109 110}"; mkdir -p "$RUN_DIR/log"; rm -rf "$RUN_DIR/seeds" "$RUN_DIR/set" "$RUN_DIR/steady" "$RUN_DIR/stops"; J="$RUN_DIR/jobs"; : > "$J"
C="${CODES:-turb-12-bend turb-12-stiff turb-13-stiff turb-14-stiff turb-12-stiff-slant stop-12-stiff stop-12-bend turb8-12-stiff turb18-12-stiff gust-12-stiff storm-12-stiff}"
if [ -n "$1" ]; then for c in $C $([ "$1" = codes ] || node run/stop_check.mjs codes); do echo "python run/openfast.py $DECK $OPENFAST $LIBDISCON $RUN_DIR/of $c" >> "$J"; done; fi
if [ "$1" != codes ]; then node run/strength_loads.mjs prepare; { echo "node run/strength_loads.mjs series $(( (${JOBS:-$(nproc)}+1)/2 ))"; for q in top stops still ring-dlc61_U50 ring-dlc13_U10 ring-dlc13_U12 ring-dlc13_U14 ring-dlc13_U18 ring-dlc13_U24; do echo "node run/strength_loads.mjs $q"; done; echo "python run/campbell.py"; echo "node run/energy.mjs"; echo "node validation/measured/mod0.mjs base"; for u in $(node run/published.mjs list); do echo "node run/published.mjs steady $u"; done; } >> "$J"; for c in run18 run12 run08 storm start stop gust; do echo "MACHINE=drawn node run/cases.mjs $c"; done >> "$J"
for c in run18 run12 run08 storm stop gust; do for m in drawn weights published; do for s in $S; do echo "MACHINE=$m node run/cases.mjs $c $s"; done; done; done >> "$J"
for q in $(node run/load_set.mjs list); do echo "node run/load_set.mjs $q"; done >> "$J"
for q in $(node run/stop_check.mjs list); do echo "node run/stop_check.mjs $q"; done >> "$J"; fi
n=$(wc -l < "$J"); i=0; while read -r l; do i=$((i+1)); echo "$l" > "$RUN_DIR/log/$i.job"; done < "$J"
seq "$n" | xargs -P "${JOBS:-$(nproc)}" -I{} sh -c 'a=$(date +%s); nice -n 15 sh "$RUN_DIR/log/{}.job" > "$RUN_DIR/log/{}.log" 2>&1 && echo "$(($(date +%s)-a)) s  $(cut -c1-120 "$RUN_DIR/log/{}.job")" >> "$RUN_DIR/log/times.txt" || { echo "FAILED: $(cat "$RUN_DIR/log/{}.job")"; tail -5 "$RUN_DIR/log/{}.log"; exit 255; }'   # 255: xargs starts nothing more, for with one run missing nothing can be gathered
cat "$RUN_DIR"/log/*.log > "$RUN_DIR/log/all.txt"; [ "$1" = codes ] || { node run/cases.mjs gather; node run/load_set.mjs gather; node run/strength_loads.mjs close; node validation/measured/mod0_compare.mjs > /dev/null; node run/published.mjs gather; [ -z "$1" ] || node run/stop_check.mjs openfast "$RUN_DIR/of" || LOST=1; node run/stop_check.mjs gather; }
if [ -n "$1" ]; then python run/compare.py $(for c in $C; do echo "$RUN_DIR/of/$c"; done); fi
if [ "$1" = codes ]; then exit; fi
node run/table.mjs > /dev/null
[ "$RECORD" != 1 ] || node run/check.mjs --record > "$RUN_DIR/log/check.txt" || true
[ -z "$LOST" ] || { echo "OpenFAST stops without a result: see above"; exit 1; }   # after everything else is gathered, so nothing is lost with it
[ -z "$INSIDE" ] || exit 0      # the check that counts is made at home, where the solids are
ends || { echo "numbers moved, or belong to other solids. If the drawing changed on purpose: RECORD=1 run/run.sh"; exit 1; }
