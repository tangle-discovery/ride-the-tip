# source this before any analysis script: tools on the path, two threads each (the box is shared)
. ~/shop/env.sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2 CCX_NPROC_EQUATION_SOLVER=2
