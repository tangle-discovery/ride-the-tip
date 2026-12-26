#!/bin/bash
# turning.sh WORK LEVEL FINE REVS_COARSE REVS_FINE [mesh]   the rotor turning in front of its tower: disc mesh, still mesh, join, steady start with the frame turning, then the disc itself turning. RANKS: a multiple of processes (default $FARM_CPUS).
# Takes up again where it stopped; "mesh" ends after the meshes. WORK/disc and WORK/still are the parts, WORK/whole the case.
set -e
D=$(cd "$(dirname "$0")"; pwd); export PATH="$HOME/shop/bin:$PATH"; . "$D/of.sh"; W=${1:?}; LV=${2:-coarse}; FI=${3:-1}; RC=${4:-4}; RF=${5:-1}; ONLY=$6; R=${RANKS:-${FARM_CPUS:-64}}; mkdir -p "$W"; W=$(cd "$W"; pwd)
PY=python3; [ -x "$HOME/shop/mamba/envs/cad/bin/python" ] && PY=$HOME/shop/mamba/envs/cad/bin/python
[ "$ONLY" = mesh ] || [ -f "$W/lid.json" ] || bash "$D/lid.sh" "$W/lid.json"
[ "$ONLY" = mesh ] || grep -q '"sound": true' "$W/lid.json"      # no solving with a solver that gets friction wrong
say() { echo "$(date +%H:%M:%S) $*"; }
sound() { $PY - "$1" "$2" <<'E1'      # sound FORCES_FOLDER LOG: stops here if the forces are not numbers or ran away, so that no stage starts from a broken field
import glob, math, re, sys
bad = []
for q in ('blade1', 'blade2', 'blade3', 'tower'):
    R = {}
    for f in sorted(glob.glob(f'{sys.argv[1]}/forces_{q}/*/force.dat'), key=lambda f: float(f.split('/')[-2])): R.update((float(v[0]), math.hypot(*map(float, v[1:4]))) for v in (re.sub(r'[()]', ' ', l).split() for l in open(f) if l[0] != '#'))
    a = [R[k] for k in sorted(R)]; late = sorted(a[len(a)//2:])
    if not a or not all(map(math.isfinite, a)) or max(a[-20:]) > 5*late[len(late)//2]: bad.append(q)
t = open(sys.argv[2], errors='replace').read(); last = re.findall(r'Solving for (\w+), Initial residual = (\S+),', t)[-6:]
if not last or not all(math.isfinite(float(v)) and float(v) < .1 for _, v in last): bad.append(f'residuals {last}')
sys.exit(f'NOT SOUND: {bad}' if bad else print('sound'))
E1
}
if [ ! -f "$W/disc/ok" ]; then say disc
  mkdir -p "$W/disc/system"; $PY "$D/mesh.py" "$W/disc" --rotor ours --level "$LV" --disc --bent "$D/data/bent_10.json" > "$W/log.disc"; tail -n 1 "$W/log.disc" | cut -c1-300; fi
mkdir -p "$W/still"; $PY "$D/turning.py" "$W/still" --disc "$W/disc" --fine "$FI" --ranks "$R"
if [ ! -f "$W/disc/ok" ]; then
  cp "$W/still/system/"{fvSchemes.steady,fvSolution.steady,controlDict.steady} "$W/disc/system/"; cd "$W/disc/system"; mv fvSchemes.steady fvSchemes; mv fvSolution.steady fvSolution; mv controlDict.steady controlDict; cd ..
  printf 'FoamFile { version 2.0; format ascii; class dictionary; object topoSetDict; }\nactions ( { name disc; type cellZoneSet; action new; source boxToCell; box (-1e9 -1e9 -1e9) (1e9 1e9 1e9); } );\n' > system/topoSetDict
  read -r deg x y z < "$W/still/move.txt"; of topoSet > log.topo 2>&1; of transformPoints -rotate-y "$deg" > log.move 2>&1; of transformPoints -translate "($x $y $z)" >> log.move 2>&1; sed -i 's/^\( *\)shell *$/\1disc_in/' constant/polyMesh/boundary; touch ok; fi
cd "$W/still"
if [ ! -f ok ]; then say still
  cp system/fvSchemes.steady system/fvSchemes; cp system/fvSolution.steady system/fvSolution; cp system/controlDict.steady system/controlDict; of blockMesh > log.block 2>&1; of surfaceFeatureExtract > log.features 2>&1; of decomposePar -force -no-fields > log.dec 2>&1
  par "$R" snappyHexMesh -overwrite -parallel > log.snappy 2>&1; of reconstructParMesh -constant > log.rec 2>&1; rm -rf processor[0-9]*; of checkMesh > log.check 2>&1 || true; grep -E "cells:|orthogonality Max|skewness|\*\*\*" log.check; sed -i 's/^\( *\)shell *$/\1disc_out/' constant/polyMesh/boundary; touch ok; fi
if [ ! -f "$W/whole/ok" ]; then say join
  rm -rf "$W/whole"; mkdir -p "$W/whole"; cp -r constant system 0.orig case.json "$W/whole/"; cd "$W/whole"; of mergeMeshes . "$W/disc" -overwrite > log.merge 2>&1
  $PY - "$R" "$W" <<'E2'
import re, sys, json, subprocess, pathlib, numpy as np
R, W = int(sys.argv[1]), pathlib.Path(sys.argv[2]); b = W/'whole/constant/polyMesh/boundary'; s = b.read_text()
for me, other in (('disc_in', 'disc_out'), ('disc_out', 'disc_in')):
    s, n = re.subn(r'(\n\s*%s\s*\n\s*\{)(.*?)(\})' % me, lambda m: m[1]+'\n        type cyclicAMI; neighbourPatch %s; transform noOrdering; AMIMethod faceAreaWeightAMI; lowWeightCorrection 0.2;\n        nFaces %s; startFace %s;\n    ' % (other, re.search(r'nFaces\s+(\d+)', m[2])[1], re.search(r'startFace\s+(\d+)', m[2])[1])+m[3], s, count=1, flags=re.S); assert n == 1, me
b.write_text(s)
E2
  touch ok; fi
[ "$ONLY" = mesh ] && { say meshes done; exit 0; }
cd "$W/whole"; n0=$(sed -n 's/.*nCells: *\([0-9]*\).*/\1/p' "$W/still/constant/polyMesh/owner" | head -1); n1=$(sed -n 's/.*nCells:\([0-9]*\).*/\1/p' "$W/disc/constant/polyMesh/owner" | head -1); say "cells: still $n0, turning $n1"
if [ ! -f split ]; then
  Q=$($PY -c "import sys; a,b,r=map(int,sys.argv[1:]); print(max(3, 3*round(r*b/(a+b)/3)))" "$n0" "$n1" "$R"); S=$((R-Q)); say "processes: still $S, turning $Q"
  (cd "$W/still"; sed -i "s/numberOfSubdomains .*/numberOfSubdomains $S;/" system/decomposeParDict; of decomposePar -force -no-fields -cellDist > log.cells 2>&1; rm -rf processor[0-9]*)
  $PY - "$S" "$Q" "$W" "$D" <<'E3'
import sys, json, re, pathlib, numpy as np
S, Q, W = int(sys.argv[1]), int(sys.argv[2]), pathlib.Path(sys.argv[3]); sys.path.insert(0, sys.argv[4]); import mesh; from case import H
f = next(iter(sorted((W/'still').glob('**/cellDecomposition')))); t = f.read_bytes(); head = t[:t.index(b'}')]; body = t[t.index(b'}')+1:]; m = re.search(rb'(\d+)\s*\(', body); n = int(m[1])
a = np.frombuffer(body, 'i4', n, m.end()) if b'binary' in head else np.array(body[m.end():body.rindex(b')')].split(), int); I = json.load(open(W/'disc/mesh.json')); b = mesh.parts(I, Q)+S; q = np.concatenate([a, b]); assert len(b) == I['cells']; print('cells per process', np.bincount(q).min(), 'to', np.bincount(q).max())
(W/'whole/constant/cellDecomposition').write_text(H.format('labelList', 'cellDecomposition')+f'{len(q)}\n(\n'+'\n'.join(map(str, q.tolist()))+'\n)\n')
(W/'whole/system/decomposeParDict').write_text(H.format('dictionary', 'decomposeParDict')+f'numberOfSubdomains {S+Q};\nmethod manual;\nmanualCoeffs {{ dataFile "cellDecomposition"; }}\n')
E3
  use() { cp system/fvSchemes.$1 system/fvSchemes; cp system/fvSolution.$1 system/fvSolution; }; cp system/controlDict.steady system/controlDict; use start; cp constant/dynamicMeshDict.still constant/dynamicMeshDict; rm -rf 0; cp -r 0.orig 0; of setExprFields > log.wind 2>&1; of decomposePar -force > log.decompose 2>&1; touch split; fi
use() { cp system/fvSchemes.$1 system/fvSchemes; cp system/fvSolution.$1 system/fvSolution; }; upto() { sed -i "s/^endTime .*/endTime $1;/" system/controlDict; }; T=$($PY -c "import json; print(json.load(open('case.json'))['period'])")
if [ ! -f steady ]; then say steady; END=$(sed -n 's/^endTime \(.*\);/\1/p' system/controlDict.steady); cp system/controlDict.steady system/controlDict; use start; sed -i 's/^writeInterval .*/writeInterval 150;/' system/controlDict; [ -d processor0/150 ] || { upto 150; par "$R" simpleFoam -parallel > log.steady 2>&1; }; use steady; upto "$END"; par "$R" simpleFoam -parallel >> log.steady 2>&1; sound postProcessing log.steady
  for p in processor[0-9]*; do rm -rf "$p/0"; mv "$p/$END" "$p/0"; rm -rf "$p"/[1-9]* "$p/0/uniform" "$p/0/phi"; done; mv postProcessing postProcessing.steady; sed -i 's/active yes/active no/' constant/MRFProperties; touch steady; fi
cp constant/dynamicMeshDict.turn constant/dynamicMeshDict
if [ ! -f coarse ]; then say "turning, 2 degrees a step"; cp system/fvSchemes.coarse system/fvSchemes; cp system/fvSolution.turn system/fvSolution; cp system/controlDict.coarse system/controlDict; upto "$($PY -c "print($RC*$T)")"; par "$R" pimpleFoam -parallel >> log.turn 2>&1; sound postProcessing log.turn; touch coarse; fi
say "turning, half a degree a step"; cp system/fvSchemes.fine system/fvSchemes; cp system/fvSolution.turn system/fvSolution; cp system/controlDict.fine system/controlDict; upto "$($PY -c "print(($RC+$RF)*$T)")"; par "$R" pimpleFoam -parallel >> log.fine 2>&1; sound postProcessing log.fine; $PY "$D/turning_post.py" "$W" "$W/film"; say done
