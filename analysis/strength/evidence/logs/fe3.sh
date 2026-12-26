cd ~/machine; for a in "hub size=200" "bedplate size=190" "hub size=200 wall=45"; do crew/slot python analysis/strength/fe_castings.py $a threads=2; done
