cd ~/machine
crew/slot python analysis/strength/fe_castings.py bedplate --again ribs=0 > ~/scratch/strength/bedt.log 2>&1; cp analysis/strength/fe_bedplate.json ~/scratch/strength/bed_plain.json
for a in "hub" "hub plate=1" "hub wall=45" "hub wall=45 plate=1" "hub wall=100" "bedplate" ; do crew/slot python analysis/strength/fe_castings.py $a; done
