#!/bin/bash
# Draws the whole set again and puts it into renders/:   COMMIT=abc1234 renders/all.sh [pictures|films] [name ...]
# COMMIT: the version it is all made from. Shapes, cases and picture programs here must be exactly those of that commit, else it refuses. BUILD=1 draws the solids of that commit first (crew/farm.sh all); without it they must stand on the farm already.
# Pictures: the meshes are put together once, then the main picture goes out in four strips and the others in three lists, a card each (renders/lists/{sea,inside,parts}.txt). Then the films, four jobs each.
# PIC_FROM=folder: the solids lie there on the farm instead of in build/; SHAPES=commit: the version they were drawn from, when the picture programs are newer. The set shown:
#   COMMIT=$(git rev-parse --short HEAD) SHAPES=816d626 PIC_FROM=final-1-solids renders/all.sh pictures hero cutaway
# TRY=1: the whole way at a quarter of the size, few samples, every 12th frame, from the build that is there; nothing in renders/ is touched, answers in $TRY_OUT (default ~/scratch/set_try). Older drawings may stand in then.
# STAGE=pic-stage-NNNNNN: takes the meshes that job has put together (trials).
# One alone: renders/draw.sh NAME, renders/film.sh NAME. Full-quality films stay on the farm; with FULL=1 they come to $FILMS (default ~/scratch/films). How long each part took is said at the end.
main() {
cd "$(dirname "$0")/.."; export PATH=$HOME/shop/bin:$PATH PIC_DIR=${PIC_DIR:-pic}; [ -z "$TRY" ] || export PIC_DIR=pic_try PARTIAL=1; D=$HOME/lane/farm/done; P=$PIC_DIR; FILMS=${FILMS:-$HOME/scratch/films}; what=${1:-both}; shift; T=$(date +%H%M%S); bad=0; OUT=renders; t0=$(date +%s); L=$(mktemp -d renders/lists/run.XXXX); trap "rm -rf $L" EXIT
if [ -n "$TRY" ]; then OUT=${TRY_OUT:-$HOME/scratch/set_try}; mkdir -p "$OUT"
else
  [ -n "$COMMIT" ] && git rev-parse -q --verify "$COMMIT^{commit}" > /dev/null || { echo "REFUSED: say which version, COMMIT=..."; exit 1; }
  d=$(git diff --name-only "$COMMIT" -- run/cases renders/*.py renders/*.sh renders/lists; git diff --name-only "${SHAPES:-$COMMIT}" -- 'crew/*.py' cad; git ls-files -o --exclude-standard -- 'crew/*.py' cad run/cases renders/*.py); [ -z "$d" ] || { echo "REFUSED: not as in $COMMIT:"; echo "$d" | head -20; exit 1; }
  if [ -n "$BUILD" ]; then crew/farm.sh all || { echo "REFUSED: the solids of $COMMIT are not all sound, see above"; exit 1; }; fi
fi
said() { echo "$1: $((($(date +%s)-t0)/60)) min after the start"; }
size() { [ -z "$TRY" ] || python3 - "$1" <<'Q'
import re,sys; d=re.search(r"^ '%s': dict\(.*?size=\((\d+), (\d+)\)" % sys.argv[1], open('renders/pic.py').read(), re.M); w,h=(int(v)//8*2 for v in d.groups()); print(w, h, 48)
Q
}
take() { if cp "$D/$1/$P/out/$2.png" "$OUT/$2.png"; then echo "$2 from $1"; else echo "FAILED $2: see $D/$1/log.txt"; bad=1; fi; }
if [ "$what" != films ]; then
  if [ -n "$STAGE" ]; then ln -sfn $STAGE $D/pic-stage-$T; farm wait $STAGE | tail -3; else farm run pic-stage-$T --cpus 16 --hours 1 --send renders/*.py renders/*.sh crew/*.py cad/*.py cad/data data/reference.json --get $P/build.txt -- env PIC_FROM=$PIC_FROM PARTIAL=$PARTIAL PART_BUILD=$PARTIAL bash renders/stage.sh $P; farm wait pic-stage-$T | tail -3; fi; [ "$(cat $D/pic-stage-$T/exit)" = 0 ] || { echo "the build could not be put together: $D/pic-stage-$T/log.txt"; exit 1; }
  [ -n "$TRY" ] || ! grep "^TRIAL" $D/pic-stage-$T/$P/build.txt || { echo "REFUSED: this build is for trials only"; exit 1; }
  cp "$D/pic-stage-$T/$P/build.txt" "$OUT/build.txt" || { echo "REFUSED: no list of what the meshes were drawn from"; exit 1; }      # only the stage job brings it: the farm leaves at home what a job did not write itself
  [ -z "$COMMIT" ] || echo "solids of commit ${SHAPES:-$COMMIT}, pictures by the programs of commit $COMMIT" >> "$OUT/build.txt"
  export KEEP=1; said "meshes together"
  if [ $# -gt 0 ]; then h=; case " $* " in *" hero "*) h=$(PARTS=2 HOURS=3 NOWAIT=1 SKYSPP=96 PANO=4096 renders/draw.sh hero $(size hero) | grep -o "^pic-hero-[0-9]*-p[0-9]" | sort -u); set -- $(printf '%s\n' "$@" | grep -vx hero);; esac      # the main picture in two strips, a card each
    for n in "$@"; do echo "- $n $(size $n)"; done > $L/some.txt; [ $# = 0 ] || { HOURS=4 renders/many.sh pic-some-$T $L/some.txt; farm wait pic-some-$T > /dev/null; for n in "$@"; do take pic-some-$T $n; done; }
    [ -z "$h" ] || { for j in $h; do farm wait $j > /dev/null; done; g=none; for j in $h; do [ -f $D/$j/$P/out/hero.png ] && g=$j; done; take $g hero; }
  else
    H=$(PARTS=4 HOURS=3 NOWAIT=1 SKYSPP=48 PANO=4096 renders/draw.sh hero $(size hero) | grep -o "^pic-hero-[0-9]*-p[0-9]" | sort -u)
    for l in sea inside parts; do while read -r _ n _; do echo "- $n $(size $n)"; done < renders/lists/$l.txt > $L/$l.txt; HOURS=4 renders/many.sh pic-$l-$T $L/$l.txt; done
    for j in $H; do farm wait $j > /dev/null; done; for j in $H; do [ -f $D/$j/$P/out/hero.png ] && h=$j; done; take "${h:-none}" hero; said "main picture"
    for l in sea inside parts; do farm wait pic-$l-$T > /dev/null; while read -r _ n _; do take pic-$l-$T $n; done < $L/$l.txt; said "pictures of the list $l"; done
  fi
fi
if [ "$what" != pictures ]; then
  [ "$what" = films ] && [ $# -gt 0 ] && F="$*" || F="stop running start gust inside assembly"      # each shows computed motion only: run/cases, the ways of crew/order.json
  J=; for n in $F; do r=; if [ -n "$TRY" ]; then t=$([ $n = assembly ] && python3 renders/assembly.py count | tail -1 || python3 -c "import re; print(round(60*float(re.search(r\"^ '$n': .*?seconds=([\d.]+)\", open('renders/film.py').read(), re.M)[1])))"); r="640 360 24 0:$t:12"; fi; J="$J $(PARTS=$([ -n "$TRY" ] && echo 1 || echo 4) KEEP=1 renders/film.sh $n $r | grep -o "^film-[a-z]*-[0-9]-[0-9]*" | sort -u)"; done
  for j in $J; do farm wait $j > /dev/null; [ "$(cat $D/$j/exit)" = 0 ] || { echo "FAILED $j: $D/$j/log.txt"; bad=1; }; n=${j#film-}; n=${n%%-*}; [ -f $D/$j/$P/film/$n.mp4 ] && { cp $D/$j/$P/film/$n.mp4 "$OUT/$n.mp4"; echo "$n from $j"; [ ! -f $D/$j/$P/film/$n-full.mp4 ] || { mkdir -p "$FILMS"; cp $D/$j/$P/film/$n-full.mp4 "$FILMS/"; }; }; done; said "films"
  for n in $F; do [ -f "$OUT/$n.mp4" ] && [ "$OUT/$n.mp4" -nt "$L" ] || { echo "FAILED film $n: none came"; bad=1; }; done
fi
exit $bad
}; main "$@"
