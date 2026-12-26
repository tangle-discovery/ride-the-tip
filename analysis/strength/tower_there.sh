#!/bin/bash
# on the shared machine: all jobs of tower_jobs.json, one process for each processor asked for
cd "$(dirname "$0")"; mkdir -p ../work; rm -f ../work/tower_*.txt; N=${FARM_CPUS:-2}; for i in $(seq 0 $((N-1))); do node tower_stop.mjs tower_jobs.json $i $N > ../work/tower_$i.txt & done; wait; cat ../work/tower_*.txt > tower_done.jsonl; wc -l tower_done.jsonl
