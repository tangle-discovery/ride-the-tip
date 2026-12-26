# one change at a time on our blade's smallest mesh
J=$(cd "$(dirname "$0")"; pwd); . ~/shop/env.sh 2>/dev/null; export PATH=~/shop/bin:$PATH; PY=~/shop/mamba/envs/cad/bin/python; W=$(pwd)/frun/diag2; mkdir -p $W; bash $J/flow/lid.sh $W/lid.json
one() { v=$1; F=$J/f_$v; cp -r $J/flow $F
 case $v in firstcell) sed -i "s#h = 2\*R0\['nu'\]/ut;#h = 2*R0['nu']/ut*lv['r'];#" $F/mesh.py;; stations) sed -i "s#if ro == 'ours':  #if False:  #" $F/mesh.py;; esac
 mkdir -p $W/$v; echo '{}' > /dev/null; c=$W/$v/ours_10_quick; cp $W/lid.json $W/$v/
 $PY - $F $c > $W/$v/log.make 2>&1 <<P || { echo "$v: not made"; tail -5 $W/$v/log.make; return; }
import sys,subprocess; sys.path.insert(0,sys.argv[1]); import campaign
r=next(r for r in campaign.table() if r['name']=='ours_10_quick'); subprocess.run([sys.executable,sys.argv[1]+'/mesh.py',sys.argv[2],*r['mesh']],check=True); q=r['case']; subprocess.run([sys.executable,sys.argv[1]+'/case.py',sys.argv[2],*sum([['--'+k,str(x)] for k,x in q.items()],[]),'--iters','400','--ranks','8'],check=True)
P
 cd $c; sed -i 's/writeInterval 50;/writeInterval 5;/; s/purgeWrite 2;/purgeWrite 6;/' system/controlDict
 for s in start run; do case $v in
  simple) sed -i 's/consistent yes/consistent no/; s/U [0-9.]*; k [0-9.]*; omega [0-9.]*;/U 0.7; k 0.5; omega 0.5;/; s/p [0-9.]*; } }/p 0.3; } }/' system/fvSolution.$s;;
  orthogonal) sed -i 's/limited corrected 0.33/limited corrected 0/g' system/fvSchemes.$s;;
  gradient) sed -i 's/limited cellLimited Gauss linear 1;/limited cellLimited Gauss linear 1; grad(U) cellLimited Gauss linear 1;/' system/fvSchemes.$s; sed -i 's/relTol 0.1; maxIter 20/relTol 0.001; maxIter 60/' system/fvSolution.$s;; esac; done
 RANKS=8 timeout 2400 bash $J/f_$v/solve.sh $c > $W/$v/log.out 2>&1; e=$?; . $J/flow/of.sh; of reconstructPar > log.rec 2>&1; of postProcess -func writeCellCentres > log.cc 2>&1
 { echo "=== $v exit $e, last $(grep '^Time =' log.simple | tail -1)"; grep Solving\ for\ Ux log.simple | awk 'NR%20==0{print $8}' | tr '\n' ' '; echo; grep -v '#' postProcessing/forces/*/moment.dat -h | awk 'NR%4==0{print $1,$2}' | tr '\n' ';'; echo; for t in $(ls -d [1-9]* | sort -n | tail -6); do echo "-- $t"; $PY $J/chk.py . $t; done; head -c 600 mesh.json; echo; } > $W/$v/report.txt 2>&1; cat $W/$v/report.txt; }
for v in asis firstcell stations simple orthogonal gradient; do one $v & done; wait
