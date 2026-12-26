#!/usr/bin/env python3
"""Computes every utilisation again from the parts as they are now and compares it with analysis/load_path.json. Ends with 1 if a verdict changed, a kind could not be computed, a failing kind has no change written down, or a part is neither computed, marked by eye, nor known to carry nothing.   python analysis/check.py   (about a minute and a half of processor time)
The finite element stresses are kept (fe_*.json) and refused when the drawn casting has another weight or box. After a wanted change: python analysis/strength/run_all.py writes the new verdicts."""
import sys, json; from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE / 'strength')); import run_all, fixes
def main():
    old = {k['id']: k for k in json.loads((HERE / 'load_path.json').read_text())['kinds']}; new = run_all.compute(); left, dead, idle, n = run_all.cover(new); bad = []
    for k in new:
        o = old.get(k['id'])
        if k['verdict'] == 'not computed': bad.append(f"{k['id']}: {k['result']}")
        elif o is None: bad.append(f"{k['id']}: new, not in load_path.json")
        elif o['verdict'] != k['verdict']: bad.append(f"{k['id']}: was '{o['verdict']}' ({o.get('utilisation')}), now '{k['verdict']}' ({k.get('utilisation')}): {k.get('limit', '')}, {k.get('result', '')}")
        elif o.get('utilisation') and abs(k['utilisation'] / o['utilisation'] - 1) > .05: print(f"  moved: {k['id']} {o['utilisation']} -> {k['utilisation']}")
        if k['verdict'] == 'fails' and k['id'] not in fixes.FIX: bad.append(f"{k['id']}: fails and no change is written in analysis/strength/fixes.py")
    bad += [f'{i}: gone' for i in old if i not in {k['id'] for k in new}] + [f'{i}: names parts that do not exist' for i in dead] + [f'{q}: nobody has said whether it carries load' for q in left]
    c = {v: sum(k['verdict'] == v for k in new) for v in ('holds', 'fails', 'by eye', 'not computed')}; print(f"{c['holds']} kinds hold, {c['fails']} fail as written down, {c['by eye']} by eye, {c['not computed']} not computed; {n} part names, {idle} carry nothing, {len(left)} unknown")
    for b in bad[:60]: print('WRONG', b)
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main())
