#!/bin/bash
# clones a repository of one commit with a new history into an empty folder with an empty home; the one command; then every check there is.   run4.sh [words for make.sh]
set -u; . $HOME/shop/env.sh 2>/dev/null; T=$PWD; D=$T/$NAME; [ ! -e $D ] || { echo "$D is there already: take a new name"; exit 9; }; mkdir -p $D/home $D/tmp $T/back-$NAME; cd $D; cp -r $T/$SRC $D/src.git; chown -R $(id -u) $D/src.git; git clone -q file://$D/src.git machine || exit 9; cd machine; ls build page/node_modules 2>/dev/null && echo "NOT EMPTY"
export HOME=$D/home TMPDIR=$D/tmp SLOT_HELD=1 JOBS=$(( (FARM_CPUS+1)/2 )) OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=$FARM_CPUS; unset CREW_DIR; bad=0
date -u; git log --format='commit %h by %an: %s'; echo "processors $FARM_CPUS, jobs $JOBS"
step() { echo "=== $*"; local s=$(date +%s); "$@"; local r=$?; echo "=== exit $r after $((($(date +%s)-s)/60)) min: $*"; [ $r = 0 ] || bad=1; }
K=$T/back-$NAME; step ./make.sh "$@"; B=$(ls -d build/hub_* 2>/dev/null || echo build); export CREW_DIR=$PWD/$B
git status --short | head -30; cp -r $B/log $K/; cp $B/hero.png $B/index.html $B/wind.js $B/PARTS* $K/ 2>/dev/null; [ $B != build ] || cp crew/PARTS* crew/FACTS.md page/index.html page/wind.js $K/
for f in $B/mod/*/*/sum.json; do d=$K/sum/${f#$B/mod/}; mkdir -p $(dirname $d); cp $f $d; done
if [ $B = build ]; then step python crew/one_machine.py solids; step python crew/one_machine.py; step ./check.sh $FARM_CPUS > $K/check.txt 2>&1; tail -4 $K/check.txt; step python crew/no_secrets.py files; AUTHORS="New History" step python crew/no_secrets.py history
  [ -d build/step ] && { ls -la build/step; cp build/step/*.json $K/; export CARGO_TARGET_DIR=$T/truck; touch $T/truck/release/step-check; step python step/check.py dir=build/step n=16 jobs=8; }
else export MACHINE=hub_height=130000; fi
step python crew/fit.py all JOBS=$FARM_CPUS show=40; cp $CREW_DIR/fit.json $K/; du -sh $B; exit $bad
