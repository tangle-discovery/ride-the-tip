cd ~/machine; . analysis/env.sh; export PATH=$HOME/shop/bin:$PATH
one() { n=$1; shift; bash analysis/strength/farm_fe.sh $n 32 "$@"; farm wait $n | tail -60 | cut -c1-200; mkdir -p analysis/work/fe; cp ~/lane/farm/done/$n/analysis/work/fe/*.npz analysis/work/fe/; }

one strength-fe-3a "hub size=130 plate=1" "hub size=130 wall=45 plate=1"
one strength-fe-3b "towertop size=250" "towertop size=150" "towertop size=100" "analysis/strength/check_elbow.py 8"
one strength-fe-3d "bedplate size=260" "bedplate size=130"
one strength-fe-3e "bedplate size=260 wall=150" "bedplate size=260 wall=150 rings=.2,.45,.62:450 door=.75"
one strength-fe-3f "bedplate size=260 nose=1" "bedplate size=260 rings=.2,.45,.62:450"
one strength-fe-3g "hub size=130 wall=140 plate=1" "hub size=130 wall=200" "hub size=130 wall=200 plate=1"
