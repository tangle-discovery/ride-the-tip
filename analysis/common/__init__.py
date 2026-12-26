"""Shared helpers for analysis/: reference data access, claims, results. All SI."""
import json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
AN = ROOT / 'analysis'
WORK = Path(os.environ.get('ANALYSIS_WORK', AN / 'work'))   # solver scratch, git-ignored
WORK.mkdir(parents=True, exist_ok=True)
REFREPO = Path(os.environ.get('IEA15_REF', Path.home() / 'ref/IEA-15-240-RWT'))
SRC = 'https://github.com/IEAWindSystems/IEA-15-240-RWT (commit 28ae083f)'

def reference(): return json.loads((ROOT / 'data/reference.json').read_text())
def rotor(): 
    d = json.loads((ROOT / 'data/rotor_performance.json').read_text())
    import numpy as np
    a = np.array(d['rows'], float); return {c: a[:, i] for i, c in enumerate(d['columns'])}
def ontology():
    import yaml
    L = getattr(yaml, 'CSafeLoader', yaml.SafeLoader)
    return yaml.load(open(REFREPO / 'WT_Ontology/IEA-15-240-RWT.yaml'), Loader=L)

class Results:
    """Collects claims for one topic and writes analysis/<topic>/results*.json."""
    def __init__(s, topic, script):
        s.topic, s.script, s.claims, s.data, s.t0 = topic, script, [], {}, time.time()
    def claim(s, id, label, value, unit, kind, source, note=''):
        assert kind in ('published', 'measured', 'computed', 'assumed'), kind
        assert kind != 'assumed' or note, 'an assumption needs a reason: ' + id
        s.claims.append(dict(id=f'analysis.{s.topic}.{id}', label=label, value=clean(value), unit=unit,
                             kind=kind, source=source, note=note))
        print(f'  {id:34s} {fmt(value):>14s} {unit:8s} [{kind}] {label}')
    def computed(s, id, label, value, unit, note=''):
        s.claim(id, label, value, unit, 'computed', f'analysis/{s.topic}/{s.script}', note)
    def save(s):
        f = AN / s.topic / f'results_{Path(s.script).stem}.json'
        f.write_text(json.dumps(dict(claims=s.claims, data=clean(s.data)), indent=1) + '\n')
        print(f'wrote {f.relative_to(ROOT)}  ({time.time()-s.t0:.0f} s)')

def was(id):
    """the same number on earlier load series, for the note of a claim; analysis/loads_history.json is a record, never rewritten"""
    h = [(q['values'][id]['value'], q['name']) for q in json.loads((AN / 'loads_history.json').read_text()) if id in q['values']]
    return 'Earlier loads: ' + ', '.join(f'{v:.3g} ({n})' for v, n in h) + '. ' if h else ''
def fmt(v): return f'{v:.5g}' if isinstance(v, (int, float)) else str(v)[:14]
def clean(o):
    import numpy as np
    if isinstance(o, np.ndarray) and o.ndim == 0: o = o.item()
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)): return float(f'{float(o):.6g}')
    if isinstance(o, np.integer): return int(o)
    return o
