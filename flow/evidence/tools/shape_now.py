# does the stored outer surface still equal the blade that cad/ draws today? stored file untouched
import sys, numpy as np, pathlib
sys.path.insert(0, str(pathlib.Path.home()/'machine/flow')); import shapes
old = dict(np.load(shapes.HERE/'data/our_blade.npz')); save = np.savez_compressed; new = {}
class E(Exception): pass
def grab(f, **q): new.update(q)
np.savez_compressed = grab; ex = pathlib.Path.exists
pathlib.Path.exists = lambda p: False if p.name == 'our_blade.npz' else ex(p)
shapes.ours_sections()
for k in old: print(k, 'largest difference', float(np.abs(np.asarray(new[k], float)-old[k]).max()), 'of', float(np.abs(old[k]).max()))
