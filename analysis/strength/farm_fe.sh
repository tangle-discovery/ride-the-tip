#!/bin/bash
# the finite element runs on the shared machine:  farm_fe.sh NAME CPUS "ARGS OF ONE RUN" ["ARGS" ...]; all at once there, results in analysis/work/fe
cd "$(dirname "$0")/../.."; [ $2 -gt 32 ] && { echo "at most 32 processors: the machine is shared"; exit 1; }; export PATH=$HOME/shop/bin:$PATH; N=$1; C=$2; shift 2; python analysis/strength/fe_castings.py meta || exit 1
exec 9> /tmp/farm_fe.lock; flock 9                                      # one sender at a time: the list of runs is one file
printf '%s\n' "$@" > analysis/strength/fe_jobs.txt
farm run $N --cpus $C --hours 1 --send crew/*.py cad/*.py cad/data data/reference.json renders/cut.py renders/common.py analysis/common analysis/env.sh analysis/strength/*.py analysis/reference_bedplate/*.py analysis/strength/fe_meta.json analysis/strength/fe_jobs.txt analysis/strength/fe_there.sh analysis/*/*.json analysis/loads --get 'analysis/work/fe/*.npz' analysis/strength/results_check_elbow.json -- bash analysis/strength/fe_there.sh 9>&-
