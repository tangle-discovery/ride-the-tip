#!/bin/sh
# Recomputes the headline numbers from source and fails when one has moved, or no longer agrees with a sum by hand or with stored OpenFAST runs.
# Needs only Node 20 or later. usage: ./check.sh [JOBS]   (8 at a time by default)
# Whether these checks can be fooled is itself checked, by breaking the core on purpose: node validation/mutate.mjs (slow, not run here).
cd "$(dirname "$0")" || exit 1; out=$(mktemp -d) || exit 1; trap 'rm -rf "$out"' EXIT
groups=$(node validation/check_core.mjs --groups) || { echo "the core does not load"; exit 1; }
{ echo "node validation/measured/downwind_signs.mjs"; for g in $groups; do echo "node validation/check_core.mjs $g"; done
  for m in "as published" "two blades" "four blades" "farm size, on land" "22 MW"; do echo "node validation/remix_check.mjs '$m'"; done
  for c in section_check wind_check disc_gust_check copy_check estimator_check claims_check; do echo "node validation/$c.mjs"; done
  echo "node validation/readme_check.mjs"
  for f in checks/*.sh; do [ -e "$f" ] && echo "sh $f"; done; true; } > "$out/jobs"
n=0; while read -r l; do n=$((n+1)); printf '%s\n' "$l" > "$out/$n.job"; done < "$out/jobs"
seq "$n" | xargs -P "${1:-8}" -I{} sh -c 'a=$(date +%s); if sh "$0/{}.job" > "$0/{}.log" 2>&1; then echo ok > "$0/{}.ok"; fi; echo $(($(date +%s) - a)) > "$0/{}.s"' "$out"
i=1; bad=0; while [ $i -le $n ]; do echo "== $(cat "$out/$i.job")   ($(cat "$out/$i.s") s)"; cat "$out/$i.log"; [ -e "$out/$i.ok" ] || { bad=$((bad+1)); cat "$out/$i.job" >> "$out/failed"; }; i=$((i+1)); done
if [ $bad -gt 0 ]; then echo; echo "FAILED:"; cat "$out/failed"; exit 1; fi
echo; echo "all headlines hold ($n checks)"
