# how the scripts reach OpenFOAM 2412: `of tool args`, and `par ranks tool -parallel args` with MPI.
# The conda-forge package (h946d6a9_1) has two faults. Its MPI layer is a stand-in, the real one lies in lib/mpich-*. And one entry of a transposed tensor field is overwritten in the turbulence libraries, which makes friction wrong
# in every flow with a z direction, while the run looks healthy. FOAM_FIX names a small library that puts the second one right; lid.sh finds out whether the solver in use has the fault, and nothing here solves before it has passed.
# The mending library only loads into programs that carry the flow libraries, so mesh tools (topoSet and others) run without it; they compute no friction.
mended() { case "$1" in simpleFoam|pimpleFoam|pisoFoam|postProcess) true;; *) false;; esac; }
export OMP_NUM_THREADS=1; FLOW_ENV=${FLOW_ENV:-flow}; FOAM_FIX=${FOAM_FIX:-$HOME/shop/lib/foam-transpose.so}; [ -f "$FOAM_FIX" ] || FOAM_FIX=
if [ -d "$HOME/shop/mamba/envs/foam" ] && [ -x "$HOME/shop/bin/foam" ]; then       # the shared machines' own command does both
  FOAM_FIX=$HOME/shop/lib/foam-transpose.so; of() { if mended "$1"; then "$HOME/shop/bin/foam" "$@"; else FOAM_AS_SHIPPED=1 "$HOME/shop/bin/foam" "$@"; fi; }
  par() { local n=$1 t=$2; shift 2; local a=(); for x in "$@"; do [ "$x" = -parallel ] || a+=("$x"); done; if mended "$t"; then "$HOME/shop/bin/foam" -n "$n" "$t" "${a[@]}"; else FOAM_AS_SHIPPED=1 "$HOME/shop/bin/foam" -n "$n" "$t" "${a[@]}"; fi; }
else
  [ -f "$HOME/shop/env.sh" ] && . "$HOME/shop/env.sh"
  if command -v simpleFoam >/dev/null; then in_env() { "$@"; }; else in_env() { micromamba run -n "$FLOW_ENV" "$@"; }; fi
  PSTREAM=$(in_env bash -c 'ls "$(dirname "$(command -v simpleFoam)")"/../lib/mpich-*/libPstream.so 2>/dev/null | head -1' 2>/dev/null || true)
  of() { local f=; mended "$1" && f=$FOAM_FIX; in_env env LD_PRELOAD="$f" "$@"; }; par() { local n=$1 f=; shift; mended "$1" && f=$FOAM_FIX; in_env mpirun -n "$n" env LD_PRELOAD="$f:$PSTREAM" "$@"; }
fi
