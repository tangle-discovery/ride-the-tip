#!/bin/sh
# The sizes that decide the crossing, again with the published controller in the core. usage: run_rosco.sh SECONDS OUT
cd "$(dirname "$0")/.."; T=${1:-300}; O=${2:-frontier/runs_rosco}; mkdir -p "$O"
for s in 1.3 1.15 1; do for sd in 11 12; do echo "$s $T $sd"; done; done | xargs -P 3 -L 1 sh -c 'nice -n 5 node frontier/limit_run.mjs "$@" > "'"$O"'/$(echo "$*" | tr " " _).json"; echo "$* exit $?"' _
