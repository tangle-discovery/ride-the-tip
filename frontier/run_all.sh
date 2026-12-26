#!/bin/sh
# All sizes and seeds, three at a time, at low priority. usage: run_all.sh SECONDS OUT
cd "$(dirname "$0")/.."; T=${1:-300}; O=${2:-frontier/runs}; mkdir -p "$O"
for sd in 11 12; do for s in 1 1.15 1.3 1.45 1.6; do echo "$s $T $sd"; done; done > "$O/jobs"
echo "1 $T 11 nowaves" >> "$O/jobs"; echo "1.3 $T 11 nowaves" >> "$O/jobs"
xargs -P 3 -L 1 sh -c 'nice -n 5 node frontier/limit_run.mjs "$@" > "'"$O"'/$(echo "$*" | tr " " _).json"; echo "$* exit $?"' _ < "$O/jobs"
