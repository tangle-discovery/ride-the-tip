#!/bin/bash
# runs on the farm: puts the modules drawn there together for the pictures:   stage.sh [PIC_DIR] [open]      skies already drawn for another copy are taken over
# open: draws every module cut open from the source sent along, into a folder of its own (crew/farm.sh draws them closed unless told "all")
main() {
command -v blender > /dev/null || . $HOME/shop/env.sh; cd "$(dirname "$0")/.."; P=${1:-pic}; mkdir -p $P/sky
F=${PIC_FROM:-build}
if [ "$2" = open ]; then F=build_open; mkdir -p $F/mod $F/log $F/slots; for d in build/mod/*/closed; do m=$(basename $(dirname $d)); rm -rf $F/mod/$m/closed; mkdir -p $F/mod/$m; cp -rp $d $F/mod/$m/closed; done
  export SLOT_GEO=14 SLOT_DIR=$PWD/$F/slots SLOT_HELD=1 OMP_NUM_THREADS=1 CAD_THREADS=1; rm -f $F/log/*.exit
  ls $F/mod | xargs -P ${FARM_CPUS:-8} -I% bash -c "CREW_DIR=$PWD/$F ${DRAW:-python crew/build.py} % open > $F/log/%.log 2>&1; echo \$? > $F/log/%.exit; grep -h 'FAILED\|kinds,\|Error' $F/log/%.log | tail -5; true"
fi
rm -f $P/TRIAL; bad=
if [ "$2" = open ] || [ "$2" = again ]; then F=build_open      # "again": what "open" drew the last time
  for m in $(ls $F/mod); do
    if [ "$(cat $F/log/$m.exit 2>/dev/null)" != 0 ] || [ ! -f $F/mod/$m/open/parts.json ] || grep -q "^FAILED" $F/log/$m.log; then bad="$bad $m"; echo "FAULT: $m cannot be drawn cut open from this source, see $F/log/$m.log"
      if [ -n "$PARTIAL" ]; then echo "  for a trial the older one of $(date -r build/mod/$m/open/parts.json +%H:%M) stands in"; rm -rf $F/mod/$m/open; cp -rp build/mod/$m/open $F/mod/$m/open; echo "$m open: older drawing" >> $P/TRIAL; fi; fi; done
  if [ -n "$bad" ] && [ -z "$PARTIAL" ]; then echo "REFUSED: no build for the pictures without:$bad.   (PARTIAL=1 takes older drawings instead, for trials only)"; exit 1; fi
fi
for d in $F/mod/*/*; do [ -f $d/parts.json ] && echo "$d $(python -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' $d/parts.json) kinds, drawn $(date -r $d/parts.json +%H:%M)"; done
[ $P = pic ] || cp -n pic/sky/{evening,clear,bank}.exr $P/sky/ 2>/dev/null
CREW_DIR=$PWD/$P SHOTS_DIR=$PWD/$P/shots python renders/stage.py $F $P; r=$?; [ ! -f $P/TRIAL ] || sed 's/^/TRIAL, NOT FOR FINAL PICTURES: /' $P/TRIAL >> $P/build.txt; return $r
}; main "$@"; exit $?
