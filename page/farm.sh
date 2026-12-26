#!/bin/bash
# The page from today's solids and the proof that it works, in one command, on the farm:
#   page/farm.sh NAME all        facts of every part -> pack -> build -> page/check at 390x844 and 1440x900
#   page/farm.sh NAME build      the same without packing again: build -> check
#   page/farm.sh NAME            only page/check on the page as it is built
#   REHEARSAL=1 page/farm.sh ... a rehearsal: rules of crew/facts that do not fit the solids yet are told and do not stop it. Never for the last run.
# Ends with 0 only when every step is well. NAME must be new each time. Pictures: ~/lane/farm/done/NAME-check, folder pictures
set -e -o pipefail; T=$(mktemp); trap 'rm -f "$T"' EXIT; cd "$(dirname "$0")/.."; . ~/shop/env.sh; export PATH=$HOME/shop/bin:$PATH; N=${1:?name}; say() { echo "== $(date +%H:%M:%S) $*"; }
if [ "$2" = all ] || [ "$2" = build ]; then
  say 'facts of every part'; python crew/facts.py > "$T" 2>&1 && f=0 || f=1; tail -25 "$T"; [ $f = 0 ] || [ -n "$REHEARSAL" ] || { say 'the facts do not fit the solids: mend crew/facts first'; exit 1; }
  [ "$2" = build ] || { say 'pack'; bash crew/pack_farm.sh "$N-pack"; }
  say 'build'; [ -n "$REHEARSAL" ] || export FINAL=1      # the last build stops when run/published.json is missing or of another weighing
  node page/build.mjs; fi
say 'check'; n=$N-check; S=page_farm/$n; mkdir -p ~/scratch/$S; cp page/index.html page/check page/browser.sh page/slow.py crew/font/DejaVuSans-Bold.ttf ~/scratch/$S/; [ ! -f page/wind.js ] || cp page/wind.js ~/scratch/$S/; cd ~/scratch      # a folder of its own there, so that two jobs never share a page
farm run "$n" --gpus 1 --cpus 6 --hours 1 --send "$S" --get "$S/pictures/**" -- bash "$S/browser.sh" "$S/check" "$S/pictures"
farm wait "$n" > /dev/null || true; L=~/lane/farm/done/$n/log.txt; grep -E 'WRONG|OPEN' "$L" || true; tail -1 "$L"; [ "$(cat ~/lane/farm/done/"$n"/exit)" = 0 ] && say "well; look at the pictures: lane/farm/done/$n/$S/pictures"
