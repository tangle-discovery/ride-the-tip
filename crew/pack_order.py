"""The order of assembly for crew/pack.py: reads crew/order.json (its first lines and those of crew/order.py say how) and answers for every piece which run brings it.
A run is one row of the page's film: step, when in the step it starts and ends, the way out (legs in the frame of the kind, metres), the unit it belongs to, and whether the way was judged.
Tolerant on purpose: a kind that the order names and the build no longer has is counted and left out; a piece the order does not name gets run -1 and the page shows it with its bench, standing still."""
import json, pathlib, os, collections
import numpy as np
def numbers(t):
    out = []
    for q in str(t).split(','):
        if '-' in q: a, b = map(int, q.split('-')); out.append(np.arange(a, b+1) if b >= a else np.arange(a, b-1, -1))
        elif q: out.append(np.array([int(q)]))
    return np.concatenate(out) if out else np.empty(0, int)
class Plan:
    def __init__(s, file, R, size, text=None):
        """R: the kinds of crew/pack.py; size: metres across one solid of a kind"""
        s.R = R; s.run = []; s.ways = {}; s.units = []; s.lost = collections.Counter(); s.key = {}; s.first = {}
        for i, r in enumerate(R): s.key[(r['group'] if r['module'] == 'base' else r['module'])+'.'+r['own']] = i
        try: O = json.loads(text or pathlib.Path(file).read_bytes())
        except Exception as e: print('no order of assembly:', e); O = dict(steps=[], exchange=[], benches={})
        great = O.get('great') or {}
        for i, r in enumerate(R):                                                    # solids that are welded to each other count as one body in the order: its own count says how many a copy has
            c, m = (great.get('count') or {}).get(f"{r['group'] if r['module'] == 'base' else r['module']}.{r['own']}", 0), len(r['matrices']); r['n'] = c//m if c and c%m == 0 and c//m <= r['solids'] else r['solids']
        s.of = [np.full(r['n']*len(r['matrices']), -1, np.int32) for r in R]; s.out = [np.full(len(a), -1, np.int32) for a in s.of]
        fine = set(great['fine']) if 'fine' in great else None; s.steps = [q['id'] for q in O.get('steps', [])]; s.exchange = [q['id'] for q in O.get('exchange', [])]; s.bench = [q.get('bench') for q in O.get('steps', [])]
        for k, (q, into) in enumerate([(q, s.of) for q in O.get('steps', [])]+[(q, s.out) for q in O.get('exchange', [])]):
            if fine is None or q['id'] in fine or into is s.out: s.read(k, q.get('runs', []), into, size)
        # a piece whose step is known but whose way out is not worked out (or no longer fits the shapes) gets one row for the whole step, with flag 4 and no way
        for k, q in enumerate(O.get('steps', [])):
            P = great.get('pieces', {}).get(q['id'], {}); r = None
            for kind, num in P.items():
                i = s.key.get(kind)
                if i is None: s.lost[kind] += 1; continue
                a = s.of[i]; n = np.arange(len(a)) if num == '*' else numbers(num); ok = n < len(a); s.lost[kind] += int((~ok).sum()); n = n[ok]; n = n[a[n] < 0]
                if len(n):
                    if r is None: r = len(s.run); s.run.append((k, 0, 65535, s.way([], 1), 0, 4))
                    a[n] = r
    def way(s, w, k):
        t = tuple((*(round(float(x), 4)+0. for x in l[:3]), round(float(l[3])*k, 4)) for l in w); return s.ways.setdefault(t, len(s.ways))
    def read(s, k, runs, into, size):
        """when each run starts: large things take longer; what follows starts before the one ahead has arrived, and seats after it"""
        W = []
        for kind, num, way, extra in runs: i = s.key.get(kind); W.append(1.5 if kind == '@unit' else .3 if i is None else .3+min(3., size[i])**.5)
        if not W: return
        W = np.array(W); lag = max(.12, min(1., 1.6*W.max()/W.sum())); a = np.concatenate([[0], np.cumsum(W)[:-1]])/max(W.sum()-W[-1], 1e-9)*(1-lag); u0 = len(s.units); at = {}
        for j, (kind, num, way, extra) in enumerate(runs):                                   # the units first: what is put together away from the rest names the move that brings it
            if kind == '@unit': at[str(num)] = len(s.units); s.units.append((s.way(way, 1e-3), float(a[j]), float(a[j]+lag)))
        for j, (kind, num, way, extra) in enumerate(runs):
            if kind == '@unit': continue
            i = s.key.get(kind)
            if i is None: s.lost[kind] += len(numbers(num)); continue
            n = numbers(num); ok = n < len(into[i]); s.lost[kind] += int((~ok).sum()); n = n[ok]; u = at.get(str((extra or {}).get('unit')), -1); f = (1 if (extra or {}).get('soft') else 0)+(2 if (extra or {}).get('blocked') else 0)
            into[i][n] = len(s.run); s.run.append((k, round(a[j]*65535), round((a[j]+lag)*65535), s.way(way, 1e-3), u+1, f))
    def classes(s, i):
        """solids of a kind that always arrive together: -> number of the class of each solid, or None if there is one only"""
        r = s.R[i]; n = r['n']
        if n < 2: return None
        s.sig = getattr(s, 'sig', None) if getattr(s, 'sig', None) is not None else np.array([(-1, 0, 0, 0)]+[(q[0], q[3], q[4], q[5]) for q in s.run]); sig = lambda a: s.sig[a+1].reshape(len(r['matrices']), n, 4).transpose(1, 0, 2).reshape(n, -1); u, c = np.unique(np.concatenate([sig(s.of[i]), sig(s.out[i])], 1), axis=0, return_inverse=True); c = c.reshape(-1); return c if len(u) > 1 else None
    def columns(s):
        """tables of numbers for the head"""
        R = np.array(s.run, np.int64).reshape(-1, 6); return dict(steps=s.steps, exchange=s.exchange, run=R.T.tolist(), ways=[[x for l in w for x in l] for w in s.ways], units=[[w, round(a, 4), round(b, 4)] for w, a, b in s.units])
    def told(s):      # the page draws the blade's skin itself: its shells are not missed
        n = sum(len(a) for a in s.of); got = sum(int((a >= 0).sum()) for a in s.of); l = {k: v for k, v in s.lost.items() if v and not k.startswith(('blade.shell_', 'blade.web_skin', 'blade.web_foam'))}; return f'order: {len(s.steps)} steps, {len(s.exchange)} of the exchange, {len(s.run)} runs, {len(s.ways)} ways, {len(s.units)} units; {got} of {n} pieces have a place in it' + (f'; named in the order and not in the build: {len(l)} kinds {list(l)[:6]}' if l else '')
