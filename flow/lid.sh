#!/bin/bash
# lid.sh [FILE]   does this OpenFOAM get friction right in z? One box with a sliding lid, solved lying in x-y and standing in x-z: the strongest back flow must be the same. A sound solver gives -0.2256 twice, the package as shipped -0.2381 standing.
# Writes both numbers and the mending library's name to FILE (./lid.json); ends with 1 if they differ. After the check of the crew that found the fault.
set -e
D=$(cd "$(dirname "$0")"; pwd); . "$D/of.sh"; OUT=$(realpath -m "${1:-./lid.json}"); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
h() { echo "FoamFile{version 2.0;format ascii;class $1;object $2;}"; }
mk() { mkdir -p "$W/$1"/{0,constant,system}; cd "$W/$1"
  (h dictionary blockMeshDict; echo "vertices ($2);blocks (hex (0 1 2 3 4 5 6 7) (20 20 1) simpleGrading (1 1 1));edges ();boundary (lid{type wall;faces ((3 7 6 2));} fixed{type wall;faces ((0 4 7 3)(2 6 5 1)(1 5 4 0));} fb{type empty;faces ((0 3 2 1)(4 5 6 7));});") > system/blockMeshDict
  (h volVectorField U; echo "dimensions [0 1 -1 0 0 0 0];internalField uniform (0 0 0);boundaryField{lid{type fixedValue;value uniform (1 0 0);} fixed{type noSlip;} fb{type empty;}}") > 0/U
  (h volScalarField p; echo "dimensions [0 2 -2 0 0 0 0];internalField uniform 0;boundaryField{lid{type zeroGradient;} fixed{type zeroGradient;} fb{type empty;}}") > 0/p
  (h dictionary transportProperties; echo "transportModel Newtonian;nu .01;") > constant/transportProperties; (h dictionary turbulenceProperties; echo "simulationType laminar;") > constant/turbulenceProperties
  (h dictionary controlDict; echo "application pisoFoam;startFrom startTime;startTime 0;stopAt endTime;endTime 20;deltaT .02;writeControl timeStep;writeInterval 1000;") > system/controlDict
  (h dictionary fvSchemes; echo "ddtSchemes{default Euler;}gradSchemes{default Gauss linear;}divSchemes{default none;div(phi,U) Gauss linear;div((nuEff*dev2(T(grad(U))))) Gauss linear;}laplacianSchemes{default Gauss linear orthogonal;}interpolationSchemes{default linear;}snGradSchemes{default orthogonal;}") > system/fvSchemes
  (h dictionary fvSolution; echo "solvers{p{solver PCG;preconditioner DIC;tolerance 1e-7;relTol .01;}pFinal{\$p;relTol 0;}U{solver smoothSolver;smoother symGaussSeidel;tolerance 1e-7;relTol 0;}}PISO{nCorrectors 2;nNonOrthogonalCorrectors 0;pRefCell 0;pRefValue 0;}") > system/fvSolution
  of blockMesh > b.log 2>&1; of pisoFoam > s.log 2>&1; }
(mk flat "(0 0 0)(1 0 0)(1 1 0)(0 1 0)(0 0 .1)(1 0 .1)(1 1 .1)(0 1 .1)") & (mk standing "(0 .1 0)(1 .1 0)(1 .1 1)(0 .1 1)(0 0 0)(1 0 0)(1 0 1)(0 0 1)") & wait
python3 - "$W" "$(basename "$FOAM_FIX")" > "$OUT" <<'Y'
import json, re, sys
def back(d): t = open(f'{sys.argv[1]}/{d}/20/U').read(); a = t.index('(', t.index('nonuniform'))+1; b = t.index('\n)', a); return round(min(float(r.split()[0]) for r in re.findall(r'\(([^()]+)\)', t[a-1:b+1])), 4)
f, s = back('flat'), back('standing'); print(json.dumps(dict(flat=f, standing=s, sound=abs(f-s) < .001, mending_library=sys.argv[2])))
Y
grep -q '"sound": true' "$OUT" 2>/dev/null || { echo "this OpenFOAM gets friction wrong in z:"; cat "$OUT"; exit 1; }
