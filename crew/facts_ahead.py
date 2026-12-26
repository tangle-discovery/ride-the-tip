#!/usr/bin/env python3
"""Which kinds that a builder in crew/ names have no full answer yet, before they are drawn?   python crew/facts_ahead.py
Only names written out in the source are seen (add('NAME', 'MATERIAL', ...)); names put together by the program are not. crew/facts.py check on the solids stays the judge."""
import re, pathlib, sys
import facts as f
def main():
    K = f.kinds(); have = {k.split('.', 1)[1] for k in K}; new = {}
    for p in sorted(f.HERE.glob('*.py')):
        if p.stem not in {v['mod'] for v in K.values()}: continue
        for n, m in re.findall(r"\badd\('([a-z]\w*)',\s*'(\w+)'", p.read_text()):
            if n not in have and not any(re.fullmatch(re.escape(n)+r'_?\d+', h) for h in have): new[f'{p.stem}.{n}'] = dict(mod=p.stem, group=p.stem, part=n, mat=m, what='(not drawn yet)', box=[1., 1., 1.], copies=1, stems=f.stems(p.stem, n) if f.stems.__code__.co_argcount == 2 else [n])
    F, why, *_ = f.resolve(new, f.load_rules()[1]); bad = 0
    for k, v in F.items():
        no = [q for q in ('does', 'without', 'made', 'size') if not v.get(q)]; bad += bool(no); print(k, 'LACKS '+', '.join(no) if no else 'answered')
    print(len(new), 'kinds named in the source and not in the solids;', bad, 'without a full answer'); return bool(bad)
if __name__ == '__main__': sys.exit(main())
