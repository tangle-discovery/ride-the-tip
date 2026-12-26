while pgrep -f "doors_fe.py size=40 threads=3" >/dev/null; do sleep 5; done
for a in "t=50" "t=60" "t=70" "t=60 frame=160,160,100" "t=60 frame=200,180,120" "t=50 frame=200,180,120"; do nice -n 5 python analysis/strength/doors_fe.py size=60 threads=3 $a; done
