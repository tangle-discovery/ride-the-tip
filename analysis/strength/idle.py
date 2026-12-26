#!/usr/bin/env python3
"""Names of parts that carry nothing but themselves: looked through once by family and then frozen in idle.json. A name that is new after that belongs to nobody, and check.py fails until somebody has put it into a kind or here.   python analysis/strength/idle.py freeze"""
import sys, json; from pathlib import Path
from base import idle, HERE
F = HERE / 'idle.json'
if F.exists():
    for mod, names in json.loads(F.read_text())['names'].items(): idle(' '.join(f'{mod}.{n}' for n in names), 'carries nothing but itself')
if __name__ == '__main__' and 'freeze' in sys.argv:
    F.unlink(missing_ok=True); import base, geo, run_all; base.NOT.clear(); run_all.load(); base.NOT.clear(); left, *_ = run_all.cover([dict(id=k['id'], parts=k['parts']) for k in base.KINDS + base.EYE]); o = {}
    for n in left: m, x = n.split('.', 1); o.setdefault(m, []).append(x)
    F.write_text(json.dumps(dict(what='names of parts that carry nothing but themselves: bolts of light things, labels, seals, cables, lamps, furniture. Looked through by family, not one by one', names=o), indent=0)); print(len(left), 'names in', F.name)
