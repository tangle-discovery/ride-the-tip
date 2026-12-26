#!/bin/sh
# The size question once more: blades that twist, wind wide and long enough. Five sizes, two wind samples. usage: run_final.sh [SECONDS] [JOBS]
cd "$(dirname "$0")/.."; T=${1:-300}; O=frontier/runs_final; mkdir -p "$O"
for s in 1 1.3 1.15 1.45 1.6; do for sd in 11 12; do echo "$s $T $sd"; done; done | xargs -P "${2:-3}" -L 1 sh -c 'nice -n 5 node frontier/limit_run.mjs "$@" > "'"$O"'/$(echo "$*" | tr " " _).json"; echo "$* exit $?"' _
