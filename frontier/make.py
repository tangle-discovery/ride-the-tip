#!/usr/bin/env python3
"""Merge the research files into frontier.jsonl: the rows a visitor may meet. usage: python frontier/make.py
A row gets in only if it has a source with a page and supporting words, and only if our model has been put to it:
rows still 'not yet run' stay behind in their own files and are listed on screen."""
import json,sys
from pathlib import Path
here=Path(__file__).parent; need=('id','claim','kind','who','when','how_found','physics','model','source','where','moment','line'); kinds={'craft','settled','disputed','lost','open'}
rows=[]; left=[]; bad=0
for f in ('limit.jsonl','lull.jsonl','archive.jsonl','edge.jsonl','drum.jsonl','craft.jsonl','dig.jsonl'):
    p=here/f
    if not p.exists(): continue
    for n,l in enumerate(p.read_text().splitlines(),1):
        if not l.strip(): continue
        r=json.loads(l); miss=[k for k in need if not r.get(k)]; s=r.get('source') or {}
        if r.get('kind') not in kinds: miss.append('kind')
        for k in ('title','page','url','quote'):
            if not s.get(k): miss.append('source.'+k)
        if miss: print('REFUSED',f,n,r.get('id'),'lacks',miss); bad+=1; continue
        v=r['model'].get('verdict')
        if v not in('agrees','disagrees','cannot say'): left.append(r['id']); continue
        for q in r['model'].get('file','').split(','):
            q=q.split('(')[0].strip()
            if q and not (here.parent/q).exists(): print('REFUSED',r['id'],'names a missing file',q); bad+=1
        rows.append(r)
(here.parent/'frontier.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
print(len(rows),'rows in frontier.jsonl;','not put to the model yet:',', '.join(left) or 'none'); sys.exit(1 if bad else 0)
