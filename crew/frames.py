"""Where every frame of the machine stands: python crew/frames.py    -> CREW_DIR/now/{closed,open}/frames.json, name: 4 x 4 matrix to the world, metres. Read by crew/pack.py and renders/. Follows the sizes in cad/params.py."""
import sys, os, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent; W = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); sys.path[:0] = [str(HERE.parent/'cad'), str(HERE)]
from build123d import Location; from layout import P; from assembly import nodes, world_loc
import re; AZ = float(re.search(r'^AZ = ([\d.]+)', (HERE/'build.py').read_text(), re.M)[1])                      # how far the rotor is turned in the opened machine
def matrix(l): t = l.wrapped.Transformation(); return [[round(t.Value(i, j)/(1000 if j == 4 else 1), 9) for j in (1, 2, 3, 4)] for i in (1, 2, 3)]+[[0., 0., 0., 1.]]
for how in ('closed', 'open'):
    N = nodes(P)
    if how == 'open': N['rotor'].loc = N['rotor'].loc*Location((0, 0, 0), (AZ, 0, 0))
    f = W/'now'/how/'frames.json'; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({k: matrix(world_loc(N, k)) for k in N})); print(f)
