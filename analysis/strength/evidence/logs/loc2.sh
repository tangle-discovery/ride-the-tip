cd ~/machine; for q in c d e f; do crew/slot node analysis/strength/tower_stop.mjs analysis/work/loc_$q.json 0 1 > analysis/work/loc_$q.jsonl 2>> ~/scratch/strength/loc.err; done
