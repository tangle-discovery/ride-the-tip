#!/bin/sh
# The page alone, from the pieces already packed in page/src/machine.pack: research rows, knowledge, page/index.html. Needs Node 20 or newer and Python 3; a minute.
# Everything from the solids on: ./make.sh (this file with the word all does the same)
set -e; cd "$(dirname "$0")"; [ "${1:-page}" != all ] || exec ./make.sh; [ "${1:-page}" = page ] || { echo "usage: ./rebuild.sh [page|all]"; exit 2; }
python3 frontier/make.py; python3 knowledge/make.py
[ -d page/node_modules ] || (cd page && npm ci --no-audit --no-fund)
node page/build.mjs
node crew/page_files.mjs
echo "open page/index.html; ./check.sh recomputes the headline numbers"
