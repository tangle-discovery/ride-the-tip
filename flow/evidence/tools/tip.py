import sys, numpy as np, pathlib; sys.path.insert(0, str(pathlib.Path.home()/'machine/cad'))
import blade as B; from params import make
b = B.Blade(make()); L = b.L; w = lambda d: float(np.ptp(b.loop(1-d*1000/L)[1][:, 1])); a, e = 117/360*2, 117/360
ds = np.linspace(e, a, 41); gap = np.array([w(d)-(w(e)+(w(a)-w(e))*(d-e)/(a-e)) for d in ds]); print('chord mm at', a, w(a), 'at', e, w(e)); print('largest cut mm', gap.max().round(1), 'at', ds[gap.argmax()].round(3), 'm from the end; area m2', (np.trapezoid(gap, ds)/1000).round(4))
import inspect; s = inspect.getsource(B); import re; print([l.strip()[:200] for l in s.splitlines() if 'cap' in l.lower() and 'tip' in l.lower()][:6])
