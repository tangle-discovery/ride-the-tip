#!/bin/bash
# THE ONE COMMAND after shapes have changed: finds the way of every piece again and checks it, on the big shared machine. Nobody edits ways by hand.
#   crew/order_run.sh            plans all steps (order.py), checks all steps (order_check.py), brings back order.json, order_blocked.md and order_result.json
#   crew/order_run.sh check      only the check of the order.json that is here
#   crew/order_run.sh plan 'hub-4 nac-9'   finds the ways of these steps only and writes no order: for the work on the story
#   crew/order_run.sh few 'tp-2 nac-3a'    plans these steps and checks them, forwards and backwards, with tool and hand; no verdict on the whole, nothing copied into crew
#   crew/order_run.sh great      finds and checks the great steps only; the ways of the single pieces in order.json stay
# Takes the solids that crew/farm.sh drew there last (the same set that crew/fit.py judged), copies them first and reads only the copy, so owners can go on drawing. The result names them by time and md5. DRAW=1: draws again in that copy every part whose source here differs, so the proof belongs to the source as it stands here; DRAW='yaw tower': only these. WITH='CREW_BED=new': a setting for the drawing, to try shapes that are planned.
# CPUS=32 (the most one job may have).
# A kind that no step takes is told: then its name goes into the story in order.py. Ends with 1 if something is blocked, missing or not planned.
main() {
set -e -o pipefail; cd "$(dirname "$0")/.."; export PATH=$HOME/shop/bin:$PATH; W=${CREW_DIR:-$HOME/scratch/crew}; N=order-$(date +%H%M%S); O=${AT:-order}      # AT=name: a folder of its own there, so that two runs do not write into each other
S=$(mktemp -d "$HOME/scratch/tmp/send.XXXX"); T=$S/$O; mkdir -p $T/crew $T/cad $T/renders $T/data; cp crew/*.py crew/*.sh crew/slot crew/*.json $T/crew/; cp -r crew/fits crew/facts crew/font $T/crew/; mkdir $T/crew/checks; cp crew/checks/*_way.json crew/checks/lock_hold.json $T/crew/checks/; cp cad/*.py $T/cad/; cp -r cad/data $T/cad/; cp renders/cut.py renders/common.py $T/renders/; cp data/reference.json $T/data/; for f in analysis/*/*.json; do mkdir -p $T/$(dirname $f); cp $f $T/$f; done; { [ "$1" != try ] && [ "$1" != few ]; } || cp ${ORDER:-crew/order.json} $T/crew/order.json; [ "$1" = check ] || [ "$1" = try ] || [ "$1" = few ] || [ "$1" = great ] || rm -f $T/crew/order.json; rm -f $T/crew/order_result.json; cp $W/now/closed/frames.json $T/frames.json; for q in $W/tools/mod/*/closed; do [ ! -d $q ] || { mkdir -p $T/tools/mod/$(basename $(dirname $q)); cp -r $q $T/tools/mod/$(basename $(dirname $q))/; }; done
cd $S; farm run $N --cpus ${CPUS:-32} --hours ${HOURS:-3} --send $O --get "$O/crew/order*.json" "$O/crew/order_blocked.md" "$O/out/log/*" "$O/out/blocked_*.json" "$O/out/plan_*.json" "$O/out/result_*.json" $([ "${DRAW:-0}" = 0 -o "${DRAW:-0}" = 1 ] || for m in $DRAW; do echo "$O/snap/mod/$m/closed/parts.json"; done) -- env ${WITH:-A=0} bash $O/crew/order_run.sh there ${1:-all} "${DRAW:-0}" "${2:-}" $O
cd $HOME; farm wait $N > /dev/null || true; D=$HOME/lane/farm/done/$N; tail -n 150 $D/log.txt
cd - > /dev/null; cd $HOME/machine; for f in order.json order_blocked.md order_result.json order_great.json; do [ "$1" != plan ] && [ "$1" != try ] && [ "$1" != few ] && [ -s $D/$O/crew/$f ] || continue; [ $f != order.json ] || python3 -c "import json, sys; q = json.load(open(sys.argv[1])); sys.exit(len(q['great'].get('steps', [])) < 34)" $D/$O/crew/$f || { echo "order.json of this run has not all great steps: it stays in $D/$O/crew and does not replace the one here"; continue; }; cp $D/$O/crew/$f crew/; done
[ "$1" != plan ] && [ "$1" != try ] && [ "$1" != few ] && [ -s $D/$O/crew/order_result.json ] && python3 - <<'P'
import json, subprocess      # names the commit that is checked out here for each module whose source is the one it was drawn from. No older commit is asked: the proof is the print of the files, and it must hold in a repository that begins today
def git(*a):
    try: return subprocess.run(['git', *a], capture_output=True, text=True).stdout.strip()
    except OSError: return ''
f = 'crew/order_result.json'; R = json.load(open(f)); head = git('rev-parse', '--short', 'HEAD')
for m, q in (R.get('solids') or {}).items(): q['commit'] = head if head and q.get('source') and git('rev-parse', f'HEAD:crew/{m}.py') == q['source'] else None
json.dump(R, open(f, 'w'), separators=(',', ':')); print('drawn from the files of commit', head or '(none here)', '; not from it:', [m for m, q in R['solids'].items() if not q['commit']] or 'none')
P
exit $(cat $D/exit)
}
there() {      # runs on the big machine
. $HOME/shop/env.sh 2>/dev/null; R=$PWD; export O=$4; n=${FARM_CPUS:-8}; mkdir -p $O/snap/now/closed $O/snap/log $O/snap/slots $O/out/log; date; export DRAW=${2:-0}; python - <<'C'
import os, shutil, time; O = os.environ['O']; from concurrent.futures import ThreadPoolExecutor      # many small files on a shared disk: 24 at a time; a file cut off by a stopped run differs in size or time and is copied again
def one(q):
    a, b = q
    try:
        x = os.stat(a)
        if os.path.exists(b) and (y := os.stat(b)).st_size == x.st_size and int(y.st_mtime) == int(x.st_mtime): return 0
        shutil.copy2(a, b); return x.st_size
    except FileNotFoundError: return 0      # its owner has just replaced it
t = time.time()
for d in ('mod', 'cache', 'solids')[:3 if os.environ['DRAW'] != '0' else 1]:
    L = []
    for p, D, F in os.walk('build/'+d):
        D[:] = [q for q in D if not q.endswith('.new') and not q.startswith('try_')]; o = O+'/snap'+p[5:]; os.makedirs(o, exist_ok=True); L += [(p+'/'+q, o+'/'+q) for q in F]
    print(d, len(L), 'files', flush=True)
    old = {p+'/'+q for p, _, F in os.walk(O+'/snap/'+d) for q in F}-{b for _, b in L}
    if d == 'mod' and old:      # shapes that are gone are set aside, not cleared
        k = O+'/aside/'+time.strftime('%m%d-%H%M%S')
        for q in old: z = k+q[len(O+'/snap'):]; os.makedirs(os.path.dirname(z), exist_ok=True); os.rename(q, z)
    with ThreadPoolExecutor(24) as E: n = sum(E.map(one, L))
    print(f'  {n/1e9:.1f} GB copied, {time.time()-t:.0f} s', flush=True)
C
echo copied; date
cp $O/frames.json $O/snap/now/closed/; [ ! -d $O/tools ] || { mkdir -p $O/aside; [ ! -d $O/snap/tools ] || mv $O/snap/tools $O/aside/tools-$(date +%m%d-%H%M%S); cp -r $O/tools $O/snap/tools; }; export CREW_DIR=$R/$O/snap ORDER_DIR=$R/$O/out SLOT_GEO=14 SLOT_DIR=$R/$O/snap/slots SLOT_HELD=1 OMP_NUM_THREADS=1 CAD_THREADS=1; cd $O; t=$SECONDS
ALL='cover hub yaw blade tower transition deck cooling electrical stator genrotor bearing base'; [ "$DRAW" = 1 ] && DO=$ALL || DO=$DRAW
[ "$DRAW" = 0 ] || printf '%s\n' $DO | xargs -P $(((n+1)/2)) -I% bash -c 'date +"%% %H:%M:%S begins"; timeout 3000 python crew/build.py % closed > snap/log/%.log 2>&1; grep -h "FAILED\|kinds,\|Error" snap/log/%.log | tail -4 | cut -c1-200; echo % done'
# the turning tool is no part of the machine and nobody draws it into the shared folder: drawn here every time, so that it is never an old one
mkdir -p snap/tools snap/log; ( export CREW_DIR=$CREW_DIR/tools; timeout 1500 python crew/build.py turner closed > $R/$O/snap/log/turner.log 2>&1 ) || { echo "STOPPED: the turning tool could not be drawn"; tail -3 snap/log/turner.log; exit 3; }; grep -h "kinds," snap/log/turner.log | cut -c1-160
echo "drawn in $((SECONDS-t)) s"; cd $R
mkdir -p $O/aside; [ ! -f $O/snap/source.json ] || mv $O/snap/source.json $O/aside/source-$(date +%m%d-%H%M%S).json      # which source each module was drawn from stands in its own sum.json, written by the drawing itself
cd $O/crew; bad=0
if [ "$1" = plan ]; then set -- $3; python order.py step=$1; shift; printf '%s\n' "$@" | xargs -r -P $n -I% bash -c 'a=step=%; [ % != exchange ] || a="bench=exchange part=1"; python order.py $a > ../out/log/plan_%.log 2>&1; grep -h "blocked\|no way\|Error\|STOP" ../out/log/plan_%.log'; exit 0; fi
if [ "$1" = few ]; then for q in $3; do echo $q; done | xargs -r -P $n -I% bash -c 't=$SECONDS; python order.py step=% > ../out/log/plan_%.log 2>&1; echo "planned % ended $?, $((SECONDS-t)) s"; grep -h "blocked\|no way\|Error\|STOP" ../out/log/plan_%.log | cut -c1-300'; python order.py join=$(echo $3 | tr ' ' ',') || exit 1; set -- try "$2" "$3"; fi      # plans these steps, then checks them
if [ "$1" = try ]; then set -- $3; python order_check.py selftest | tail -3; printf '%s\n' "$@" | xargs -r -P $n -I% bash -c 't=$SECONDS; timeout 7200 python order_check.py step==% show=20 > ../out/log/check_%.log 2>&1; echo "== % ended $?, $((SECONDS-t)) s"; tail -n 45 ../out/log/check_%.log | cut -c1-300'; exit 0; fi      # a few steps only, forwards and backwards, with room for tool and hand: no verdict on the whole, nothing is copied into crew
if [ "$1" = great ]; then python order.py great || bad=1; python order_check.py great || bad=1; exit $bad; fi
[ "$1" = check ] || python order.py JOBS=$n || { [ $? = 3 ] && exit 3; bad=1; }
python order_check.py JOBS=$n || bad=1; exit $bad      # selftest, great steps, every step, exchange, rotor: one verdict in the last line
}
if [ "$1" = there ]; then there "$2" "$3" "$4" "$5"; else main "$@"; fi; exit
