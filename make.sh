#!/bin/bash
# The whole machine from source: every solid, the assembly, the parts list, the page, one picture. Read REMAKE.md first.
#   ./make.sh                              everything; the first time takes hours of one core, later only what has changed is drawn again
#   ./make.sh hub_height=130000            the same machine with other sizes (names in cad/params.py, millimetres), in a folder of its own
#   ./make.sh modules=yaw                  only these builders' files (yaw,tower,... or base), to try something; no page and no picture unless you add the words page, picture
#   ./make.sh step                         also the STEP files, every part, one file a subsystem: build/step/<subsystem>.step.gz (step/ has smaller ones, ready)
#   ./make.sh nopage nopicture             leave these out
#   ./make.sh rehearsal                    before run/published.json is written: the page may leave out how far we miss published figures; without this word a whole build stops there
# What it draws goes to build/ (or CREW_DIR). Two solids programs run at a time (JOBS=n to change).
set -u -o pipefail; cd "$(dirname "$0")"; ROOT=$PWD; [ -f $HOME/shop/env.sh ] && . $HOME/shop/env.sh
ALL="transition tower yaw deck bearing stator genrotor electrical cooling hub cover blade"; mods="$ALL base"; sizes=; step=; page=1; picture=1; final=1
for a in "$@"; do case $a in
  modules=*) mods=$(echo "${a#modules=}" | tr , ' '); page=; picture=;; page) page=1;; picture) picture=1;; step) step=1;; nopage) page=;; nopicture) picture=;; rehearsal) final=;; -h|--help|help) sed -n 2,9p "$0"; exit 0;;
  *=*) sizes="$sizes $a";; *) echo "make.sh: what is '$a'? See ./make.sh help"; exit 2;; esac; done
sizes=$(echo $sizes | tr ' ' '\n' | sort | xargs); export MACHINE="$sizes"; [ -z "$sizes" ] || [ -n "${CREW_DIR:-}" ] || export CREW_DIR="$ROOT/build/$(echo "$sizes" | tr ' =' '_-')"
export CREW_DIR=${CREW_DIR:-$ROOT/build} CREW_MOD PACK_DIR SHOTS_DIR; CREW_MOD=$CREW_DIR/mod PACK_DIR=$CREW_DIR/pack SHOTS_DIR=$CREW_DIR/shots; bad=
say() { echo "$(date +%H:%M:%S) $*"; }
python - <<'P' || exit 1
import sys
try: import build123d, numpy, scipy, shapely, PIL
except ImportError as e: sys.exit(f'{e}. Needed: Python 3.12 with build123d 0.13, numpy, scipy, shapely, pillow (and the system library libGL); see REMAKE.md')
sys.path.insert(0, 'crew')
try: import layout
except KeyError as e: sys.exit(f'no such size: {e}')
print('sizes changed:', layout.P.overrides or 'none')
P
[ -z "$page" ] || command -v node > /dev/null || { echo 'no Node on this computer: no page. Node 20 or newer, nodejs.org; or say nopage'; exit 1; }
mkdir -p "$CREW_DIR/log"
one() { crew/slot python crew/build.py "$1" both > "$CREW_DIR/log/$1.log" 2>&1 && tail -2 "$CREW_DIR/log/$1.log" | cut -c1-200 || { echo "$1" >> "$CREW_DIR/log/failed"; echo "FAILED $1: see $CREW_DIR/log/$1.log"; tail -1 "$CREW_DIR/log/$1.log" | cut -c1-200; }; }
rm -f "$CREW_DIR/log/failed"; export SLOT_TIME=${SLOT_TIME:-7200}; say "solids of: $mods"
for m in $mods; do while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-2}" ]; do wait -n; done; one $m & done; wait
python - $mods <<'P' || bad="$bad some-parts"
import sys, json, os, pathlib
n = 0
for m in sys.argv[1:]:
    for how in ('closed', 'open'):
        f = pathlib.Path(os.environ['CREW_DIR'])/'mod'/m/how/'sum.json'
        for p, why in (json.loads(f.read_text())['bad'] if f.exists() else []): n += 1; print(f'  {m} {how}: {p} could not be drawn: {why}')
sys.exit(n > 0)
P
say 'putting it together'; python crew/frames.py && python crew/assemble.py || bad="$bad assemble"
[ -n "$step" ] && { say 'STEP files'; for m in $mods; do [ $m = base ] || crew/slot python crew/export.py $m || bad="$bad step-$m"; done; python crew/export.py whole || bad="$bad step-whole"; }
say "facts of every part"; cp -p crew/FACTS.md "$CREW_DIR/log/"; python crew/facts.py > "$CREW_DIR/log/facts.log" 2>&1
if [ "$mods" = "$ALL base" ]; then python crew/facts.py check | tail -3 || bad="$bad facts"; else echo "some modules only: written, not judged"; fi
[ "$mods" = "$ALL base" ] && [ -z "$sizes" ] || cp -p "$CREW_DIR/log/FACTS.md" crew/            # the published list stays that of the whole published machine
say 'parts list'; PARTS_DIR=${PARTS_DIR:-$([ -z "$sizes" ] && [ "$mods" = "$ALL base" ] && echo "$ROOT/crew" || echo "$CREW_DIR")} python crew/parts_list.py | tail -1 || bad="$bad parts-list"
if [ -n "$page" ]; then say 'page'; [ -d page/node_modules ] || (cd page && npm ci --no-audit --no-fund) || bad="$bad npm"
  [ "$mods" = "$ALL base" ] && [ -z "$sizes" ] || final=            # only the whole published machine can be held against the published figures
  [ -z "$sizes" ] || cp -p page/index.html page/wind.js page/src/machine.pack "$CREW_DIR/log/"            # another size gets a page of its own; the published one is put back
  python crew/pack.py && FINAL=$final node page/build.mjs && at="$ROOT/page/index.html" || { bad="$bad page"; at=; }
  if [ -n "$sizes" ]; then [ -n "$at" ] && { rm -f "$CREW_DIR/wind.js"; cp page/index.html "$CREW_DIR/index.html"; [ ! -f page/wind.js ] || cp page/wind.js "$CREW_DIR/"; at="$CREW_DIR/index.html"; }; mv "$CREW_DIR/log/index.html" "$CREW_DIR/log/wind.js" page/; mv "$CREW_DIR/log/machine.pack" page/src/; fi
  [ -z "$at" ] || { FINAL=$final node crew/page_files.mjs "$at" || { bad="$bad page-files"; at=; }; }            # wind.js must lie beside the page
  [ -n "$at" ] && echo "open $at (to pass it on: wind.js beside it goes with it)"
fi
if [ -n "$picture" ]; then say 'picture'; if command -v blender > /dev/null; then crew/slot blender -b -P renders/shots.py -- hero "$CREW_DIR/hero.png" 1200 675 32 "$CREW_DIR/now/closed" > "$CREW_DIR/log/picture.log" 2>&1; ls "$CREW_DIR/hero.png" || bad="$bad picture"; else echo 'no Blender on this computer: no picture'; fi; fi
[ "$mods" = "$ALL base" ] && git rev-parse -q --verify HEAD > /dev/null 2>&1 && { say "are the solids those of this commit?"; python crew/one_machine.py solids || bad="$bad other-source"; }
[ -f "$CREW_DIR/log/failed" ] && bad="$bad $(sort -u "$CREW_DIR/log/failed" | tr '\n' ' ')"; [ -z "$bad" ] && say "done, in $CREW_DIR" || { say "done, but these did not work: $bad"; exit 1; }
