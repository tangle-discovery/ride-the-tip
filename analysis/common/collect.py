#!/usr/bin/env python3
"""Merge every analysis/*/results_*.json into data/claims/analysis.json. Whether that has been done is checked by validation/claims_check.mjs, part of ./check.sh. Files named in left_out.json are not merged, with the reason."""
import sys, json; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from common import AN, ROOT
out, seen, left = [], set(), json.loads(Path(__file__).with_name('left_out.json').read_text())
for f in sorted(AN.glob('*/results_*.json')):
    d = json.loads(f.read_text()); k = f.relative_to(AN).as_posix()
    if k in left: print('left out:', k, '-', left[k]); continue
    for c in d.get('claims', []) if isinstance(d, dict) else []:
        assert c['id'] not in seen, c['id']; seen.add(c['id']); out.append(c)
p = ROOT / 'data/claims/analysis.json'; p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps(out, indent=1) + '\n'); print(len(out), 'claims ->', p.relative_to(ROOT))
