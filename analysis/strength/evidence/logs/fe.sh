cd ~/machine; . analysis/env.sh; export SLOT_TIME=3400
crew/slot python analysis/strength/fe_castings.py hub --again
for w in 45 30; do crew/slot python analysis/strength/fe_castings.py hub wall=$w; done
crew/slot python analysis/strength/fe_castings.py hub wall=45 plate=1
