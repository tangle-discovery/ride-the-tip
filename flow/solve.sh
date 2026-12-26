#!/bin/bash
# solve.sh CASE_DIR [STATE.npz TO START FROM, from carry.py keep]   runs one prepared case (mesh.py, case.py) to its endTime. RANKS (2). Logs stay in the case folder.
set -e
D=$(cd "$(dirname "$0")"; pwd); . "$D/of.sh"
cd "$1"; say() { echo "$(date +%H:%M:%S) $(basename "$(pwd)"): $*" | tee -a "${FLOW_STATUS:-status.txt}"; }; R=${RANKS:-2}
[ -f ../lid.json ] || bash "$D/lid.sh" "$(realpath ..)/lid.json"; grep -q '"sound": true' ../lid.json; cp ../lid.json solver.json      # no solving with a solver that gets friction wrong
if [ ! -f ready ]; then
  [ -d 0 ] || cp -r 0.orig 0; of topoSet > log.topo 2>&1;
  if [ -n "$2" ]; then say "carrying $2 over"
    "${FLOW_PY:-python3}" "$D/carry.py" "$2" . > log.map 2>&1
  fi
  [ $R = 1 ] || of decomposePar -force > log.decompose 2>&1
  touch ready
fi
run() { if [ $R = 1 ]; then of simpleFoam; else par $R simpleFoam -parallel; fi; }
stage() { say "solving, $1 settings, to iteration $2"; cp system/fvSchemes.$1 system/fvSchemes; cp system/fvSolution.$1 system/fvSolution; sed -i "s/^endTime .*/endTime $2;/" system/controlDict; }
[ -f end ] || sed -n 's/^endTime \(.*\);/\1/p' system/controlDict | tail -1 > end; END=$(cat end); START=${START:-150}
if [ -z "$2" ] && [ ! -f started ]; then stage start $START; run > log.simple 2>&1; touch started; fi
stage run $END
run >> log.simple 2>&1
[ $R = 1 ] || of reconstructPar -latestTime > log.reconstruct 2>&1; say "solver ended"
