#!/bin/sh
# Every number that depends on the load series in analysis/loads, in one go (about 6 minutes; the ring creep runs at fixed loads and is not here). usage: sh analysis/lives.sh
# When the loads change, first run: node analysis/support/ring_moment.mjs analysis/support/ring_moment.json   (moments at the 106 m ring and the sea bed; about a quarter of an hour)
cd "$(dirname "$0")/.." && . analysis/env.sh
for f in root_joint/fatigue root_joint/insert_tip bearings/bearings bearings/pitch shaft/fatigue support/strength; do echo "== $f"; python -u analysis/$f.py || echo "FAILED $f"; done
python analysis/common/collect.py
