"""Collect the runs of the size question. usage: python frontier/limit_table.py   -> frontier/limit_table.json and a table on screen"""
import json,math
from pathlib import Path
h=Path(__file__).parent; out={}
for tag,d in (('simplified controller','runs'),('published controller','runs_rosco')):
    R={}
    for f in sorted((h/d).glob('*.json')):
        if f.stat().st_size==0 or 'nowaves' in f.name: continue
        r=json.loads(f.read_text()); R.setdefault(r['scale'],[]).append(r)
    rows=[]; print(tag); print('  MW   rotor f_tower  edge fatigue        pile fatigue       peak strain  closest pass / free')
    for s in sorted(R):
        q=R[s]; g=lambda f:[f(r) for r in q]; e=g(lambda r:r['damage']['edgewise']); m=g(lambda r:r['damage']['mudline']); st=max(g(lambda r:r['extreme']['strain'])); c=min(g(lambda r:r['extreme']['clear'])); fr=q[0]['extreme']['freeClear']
        rows.append(dict(scale=s,MW=q[0]['MW'],towerHz=q[0]['towerHz'],edge=e,pile=m,strain=st,clear=c,free=fr)); print(f"{q[0]['MW']:5.1f} {242*s:5.0f} {q[0]['towerHz']:.3f}   "+' '.join(f'{x:5.2f}' for x in e).ljust(18)+' '.join(f'{x:5.2f}' for x in m).ljust(18)+f' {st:.4f}      {c:.1f} / {fr:.1f}')
    n=min(len(r['edge']) for r in rows); cross=[]
    for k in range(n):
        for a,b in zip(rows,rows[1:]):
            x,y=a['edge'][k],b['edge'][k]
            if x<1<=y: f=math.log(1/x)/math.log(y/x); s=a['scale']*(b['scale']/a['scale'])**f; cross.append(round(15*s*s,1))
    print('  edge fatigue passes 1 at',cross,'MW, one figure per wind sample'); out[tag]=dict(rows=rows,edgeCrossesMW=cross)
w={s:(json.loads((h/f'runs/{s}_300_11.json').read_text())['damage']['mudline'],json.loads((h/f'runs/{s}_300_11_nowaves.json').read_text())['damage']['mudline']) for s in ('1','1.3')}
print('pile fatigue with and without waves',w); out['wavesOff']=w; (h/'limit_table.json').write_text(json.dumps(out,indent=1))

md=[]
for tag in ('simplified controller','published controller'):
    md+=[f'**With the {tag}** (two wind samples each)','','| MW | rotor m | tower note Hz | blade edge fatigue | pile fatigue | worst strain | closest pass / free, m |','|---|---|---|---|---|---|---|']
    md+=[f"| {r['MW']:.0f} | {242*r['scale']:.0f} | {r['towerHz']:.3f} | {', '.join(f'{x:.2f}' for x in r['edge'])} | {', '.join(f'{x:.2f}' for x in r['pile'])} | {r['strain']:.4f} | {r['clear']:.0f} / {r['free']:.0f} |" for r in out[tag]['rows']]
    md+=['',f"Edge fatigue passes 1 at {' and '.join(f'{x:.0f}' for x in out[tag]['edgeCrossesMW'])} MW.",'']
p=h/'limit-result.md'; t=p.read_text(); a='<!-- table -->'; b='<!-- end -->'
if b not in t: t=t.replace(a,a+'\n'+b)
i,j=t.index(a)+len(a),t.index(b); p.write_text(t[:i]+'\n'+'\n'.join(md)+t[j:])
