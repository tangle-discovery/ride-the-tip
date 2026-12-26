#!/bin/bash
# The flow over the blade again, from a clean clone.   flow/run.sh quick   smallest mesh: the published rotor at 7 m/s and our blade at 10 m/s
#                                                      flow/run.sh         the runs of the README: three meshes of the published rotor, three of our blade, each starting from the one before
# Time, measured on a busy shared machine, in processor-hours for one speed. Published rotor: smallest mesh 9, second 31, third 56; the fourth (70) did not come to rest and is not run here.
# Our blade needs its pressure solved more tightly: about 40 for the smallest mesh (reckoned from 614 iterations in 29). So "quick" is about 50 in all: give RANKS and SLOTS what the machine has.
# Needs OpenFOAM 2412 and Python with numpy, scipy and numba:  micromamba create -n flow -c conda-forge openfoam=2412 python numpy scipy numba
# WORK (~/scratch/flow/rerun): case folders, a few GB. SLOTS (2): runs at a time, RANKS (1): processes each. Stopped? Start it again, it goes on where it was.
# Results go to $WORK/results, never over the stored ones; check.py then lays the two side by side.
set -e
D=$(cd "$(dirname "$0")"; pwd); . "$D/of.sh"; WORK=${WORK:-$HOME/scratch/flow/rerun}; mkdir -p "$WORK/results"; export FLOW_RESULTS=$WORK/results
PY=python3; python3 -c 'import numpy, scipy' 2>/dev/null || PY="micromamba run -n $FLOW_ENV python3"
of simpleFoam -help > /dev/null 2>&1 || { echo 'OpenFOAM (simpleFoam) not found: see the top of this file'; exit 1; }
case "${1:-all}" in quick) O=phase6_7_quick,ours_10_quick;; all) O=phase6_7_quick,phase6_7_coarse,phase6_7_fine,ours_10_quick,ours_10_coarse,ours_10_fine;; *) echo 'quick or all'; exit 1;; esac
$PY "$D/campaign.py" --work "$WORK" --slots "${SLOTS:-2}" --only "$O"
$PY "$D/check.py" "$WORK/results"
