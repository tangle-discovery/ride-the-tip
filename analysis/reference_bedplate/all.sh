#!/bin/bash
# The published bedplate from the reference files to the table and the figure. Needs a copy of github.com/IEAWindSystems/IEA-15-240-RWT (commit 28ae083f) at ~/ref/IEA-15-240-RWT or in IEA15_REF, NGSolve, CalculiX; many processor hours with the yielding runs, a few minutes with "quick".
cd "$(dirname "$0")/../.."; . analysis/env.sh; B=analysis/reference_bedplate/bedplate.py; P="threads=${THREADS:-4}"; set -e; python $B inputs; export BED_OUT=${BED_OUT:-$PWD/analysis/work/fe_again}; mkdir -p $BED_OUT                         # a folder of its own: nothing found before is overwritten there
if [ "$1" = quick ]; then for a in "n=32" "n=48" "n=48 rings=none foot=soft"; do python $B run $a $P; done
else for a in n=48 n=64 n=96 n=144 "n=48 ccx=1" "n=96 ccx=1" "n=96 rings=none" "n=96 rings=foot" "n=96 rings=none foot=soft" "n=144 rings=none foot=soft" "n=96 rings=foot foot=soft" "n=96 t=75" "n=96 t=100" "n=96 t=150" "n=96 t=200" "n=96 webs=.25,.5,.75"; do python $B run $a $P; done
  L="led=1 load=1188000,0,-8363000,30020000,-90740000,30070000"; U="led=1 load=834000,0,-7575000,22165000,-74121000,18786000 fy=485"          # worst load with factors; without factors and with the full yield stress
  for a in "n=48 reach=2.5 $L" "n=72 reach=2 $L" "n=96 reach=1.6 $L" "n=48 small=1 reach=2.5 $L" "n=48 fy=20000 reach=8 $L" "n=48 reach=2.5 $U" "n=72 reach=2 $U" "n=48 reach=2.5 hard=2100 $U" "n=48 webs=.25,.5,.75 reach=2.5 $L" "n=48 t=100 reach=2.5 $L"; do python $B limit $a $P limit=36000; done; fi
python $B take; python $B figure
