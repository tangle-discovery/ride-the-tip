#!/usr/bin/env python3
"""Do the released walls (results_studs_list.json) hold the emergency stops the wall list leaves out? Worst of the seeds in evidence/, factors 1.35 (stop) and 1.1 (gust), head 1550 t; one share for the foot of each tower can from 15 m up.
  python stop_check.py        two programs, chosen by the blade angle at the loss: below 10 deg 2 deg/s for 2 s then 0.5, above 0.5 (winds over 14 m/s taken as above)
  python stop_check.py fast   2 deg/s all the way, as run/settings.json had it on 24 December. Nothing was built."""
import sys; FAST = 'fast' in sys.argv; sys.argv = sys.argv[:1]
from walls_list import *
W=json.loads((HERE/'results_studs_list.json').read_text())['walls']; t=np.array([q['mm'] for q in W])/1e3
runs={}
for f in ['evidence/loc_all.jsonl','evidence/loc_c.jsonl','evidence/strength-tower-4.jsonl','evidence/stop24_in_service.jsonl']:
    for l in open(HERE/f):
        j=json.loads(l)
        if j.get('storm') or 'M' not in j: continue
        if j['U']==24 and not j.get('gust') and j.get('pitch_at_loss') is None: continue      # she had parked herself before the grid went: no stops
        runs[(j['name'],j['U'],j.get('gust'),j['seed'],str(j.get('walls'))[:20])]=j
g={}
for k,j in runs.items(): g.setdefault(k[:3],[]).append(j)
M=1550e3
for (n,U,gu),v in sorted(g.items(),key=str):
    if n != ('2' if FAST else '.5' if U > 14 else '2 for 2 s, then .5'): continue
    m=[max(q['M'][i] for q in v) for i in range(10)]; f=1.1 if gu else 1.35; o=[]
    for a in range(10):
        i=int(np.argmin(abs(tc.LO-tw.Z[a]))); z=tc.LO[i]+.1; D=float(np.interp(z,tc.R[:,0],tc.R[:,1])); add=STEEL_(t); up=(M+sum((tc.MU[j]+add[j]/(tc.HI[j]-tc.LO[j]))*(tc.HI[j]-max(tc.LO[j],z)) for j in range(tc.n) if tc.HI[j]>z))*G*1.1
        o.append(round(float((m[a]*1e6*f/WZ(D,t[i])+up/AREA(D,t[i]))*1.1/rb.ec3(D,t[i],25.)[1]),2))
    print(n,U,gu,'runs',len(v),'worst of seeds, used',o)
