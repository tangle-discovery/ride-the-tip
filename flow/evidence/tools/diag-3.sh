# one change at a time on our blade's smallest mesh
J=$(cd "$(dirname "$0")"; pwd); . ~/shop/env.sh 2>/dev/null; export PATH=~/shop/bin:$PATH; PY=~/shop/mamba/envs/cad/bin/python; W=$(pwd)/frun/diag3; mkdir -p $W; bash $J/flow/lid.sh $W/lid.json
one() { v=$1; F=$J/f_$v; cp -r $J/flow $F
 L=quick; [ $v = coarse ] && L=coarse
 mkdir -p $W/$v; echo '{}' > /dev/null; c=$W/$v/ours_10_$L; cp $W/lid.json $W/$v/
 $PY - $F $c > $W/$v/log.make 2>&1 <<P || { echo "$v: not made"; tail -5 $W/$v/log.make; return; }
import sys,subprocess; sys.path.insert(0,sys.argv[1]); import campaign
r=next(r for r in campaign.table() if r['name']==sys.argv[2].split('/')[-1]); subprocess.run([sys.executable,sys.argv[1]+'/mesh.py',sys.argv[2],*r['mesh']],check=True); q=r['case']; subprocess.run([sys.executable,sys.argv[1]+'/case.py',sys.argv[2],*sum([['--'+k,str(x)] for k,x in q.items()],[]),'--iters','600','--ranks','8'],check=True)
P
 cd $c; sed -i 's/writeInterval 50;/writeInterval 5;/; s/purgeWrite 2;/purgeWrite 10;/' system/controlDict
 s=run; case $v in
  slower) sed -i 's/U 0.85; k 0.7; omega 0.7;/U 0.7; k 0.5; omega 0.5;/' system/fvSolution.$s;;
  gradient) sed -i 's/limited cellLimited Gauss linear 1;/limited cellLimited Gauss linear 1; grad(U) cellLimited Gauss linear 1;/' system/fvSchemes.$s;;
  tight) sed -i 's/relTol 0.05;/relTol 0.01;/; s/maxIter 40;/maxIter 200;/; s/nNonOrthogonalCorrectors 0; consistent/nNonOrthogonalCorrectors 1; consistent/' system/fvSolution.$s;;
  firstorder) cp system/fvSchemes.start system/fvSchemes.run;; esac
 RANKS=8 timeout 4800 bash $J/f_$v/solve.sh $c > $W/$v/log.out 2>&1; e=$?; . $J/flow/of.sh; of reconstructPar > log.rec 2>&1; of postProcess -func writeCellCentres > log.cc 2>&1
 { echo "=== $v exit $e, last $(grep '^Time =' log.simple | tail -1)"; grep Solving\ for\ Ux log.simple | awk 'NR%20==0{print $8}' | tr '\n' ' '; echo; grep -v '#' postProcessing/forces/*/moment.dat -h | awk 'NR%4==0{print $1,$2}' | tr '\n' ';'; echo; for t in $(ls -d [1-9]* | sort -n | tail -10); do echo "-- $t"; $PY $J/chk.py . $t; done; head -c 600 mesh.json; echo; } > $W/$v/report.txt 2>&1; cat $W/$v/report.txt; }
for v in asis slower gradient tight firstorder coarse; do one $v & done; wait
