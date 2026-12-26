"""Carries a solution from one mesh of the family to a finer one: python carry.py keep CASE STATE.npz, then python carry.py STATE.npz TO_CASE. Both have the same blocks with the same corners, only more cells, so a cell looks up its place by its position in the block and
no search is needed (mapFields spent more than twenty minutes on it). Only a start: the solver then runs on the new mesh until it has settled there."""
import json, pathlib, re, sys, numpy as np
from scipy.ndimage import map_coordinates
from mesh import LEVEL
FIELDS = ('U', 'p', 'k', 'omega', 'nut')
def blocks(I):
    """for every block of cells, in the order of mesh.py: along each direction the number of cells of each stretch between two corners"""
    v = LEVEL[I['level']]; Kb = I['Kb']; Ko = len(I['r'])-1-Kb; N = I['N']; nT, nS, na, J, ns = (v[k] for k in ('nT', 'nS', 'na', 'J', 'ns')); nb = N//2-na; Jb = round(.62*J); K = (Kb, Ko); ring = (nT, nS, nT, nS)
    return [(K, ring, (Jb, J-Jb)), (K, (v['Hu'],), (ns, nb, ns)), (K, (v['Hd'],), (ns, nb, ns)), ((Ko,), (nS,), (nT,)), (K, (na,), (ns,)), (K, (na,), (ns,)), ((Ko,), ring, (v['Ji'],))]
def place(new, old):
    """centre of every new cell along one direction, in numbers of old cells"""
    out, at = [], 0
    for n, o in zip(new, old): out.append(np.clip((np.arange(n)+.5)/n*o-.5, 0, o-1)+at); at += o
    return np.concatenate(out)
def carry(v, I0, I1):
    out, at = [], 0
    for b0, b1 in zip(blocks(I0), blocks(I1)):
        s = [sum(d) for d in b0]; n = int(np.prod(s)); q = v[at:at+n].reshape(*s, -1); at += n; g = np.meshgrid(*[place(x, y) for x, y in zip(b1, b0)], indexing='ij'); out.append(np.stack([map_coordinates(q[..., c], g, order=1).ravel() for c in range(q.shape[-1])], 1))
    assert at == len(v), 'the field does not fit the mesh'; out = np.concatenate(out); assert len(out) == I1['cells']; return out
def read(f, n):
    b = f.read_bytes(); u = re.search(rb'internalField\s+uniform\s+([^;]+);', b)
    if u: return np.tile(np.array(u[1].replace(b'(', b'').replace(b')', b'').split(), float), (n, 1))
    m = re.search(rb'internalField\s+nonuniform\s+List<(\w+)>\s+(\d+)\s*\(', b); d = 3 if m[1] == b'vector' else 1; return np.frombuffer(b, 'f8', int(m[2])*d, m.end()).reshape(-1, d)
def last(a): return max((d for d in a.iterdir() if re.fullmatch(r'\d+', d.name) and (d/'U').exists() and d.name != '0'), key=lambda d: int(d.name))
def keep(a, out):
    """the solved fields of a sound run in one file, single precision: what the next mesh starts from, on whatever machine that is"""
    a = pathlib.Path(a); I = json.load(open(a/'mesh.json')); t = last(a); np.savez_compressed(out, mesh=json.dumps(I), sound=(a/'sound').read_text(), case=(a/'case.json').read_text(), iteration=int(t.name), **{f: read(t/f, I['cells']).astype('f4') for f in FIELDS}); print('kept', t, 'in', out)
def main(a, b):
    Z = np.load(a); b = pathlib.Path(b); I0, I1 = json.loads(str(Z['mesh'])), json.load(open(b/'mesh.json')); assert str(Z['sound']), 'the state did not come out sound'
    for q in ('rotor', 'pitch', 'tip_pitch', 'cone', 'bent'): assert I0.get(q) == I1.get(q), f'another {q}'
    for f in FIELDS:
        v = carry(Z[f].astype(float), I0, I1); assert np.isfinite(v).all(), f'{f} holds numbers that are not numbers'; s = (b/'0.orig'/f).read_text(); d = v.shape[1]
        if d == 3: body = '\n'.join('(%.7g %.7g %.7g)' % tuple(x) for x in v)
        else: body = '\n'.join('%.7g' % x for x in v[:, 0])
        s, n = re.subn(r'internalField\s+uniform\s+[^;]+;', lambda m: f'internalField nonuniform List<{"vector" if d == 3 else "scalar"}>\n{len(v)}\n(\n{body}\n);', s, count=1); assert n == 1; (b/'0').mkdir(exist_ok=True); (b/'0'/f).write_text(s)
    print(f'carried {a} ({I0["cells"]} cells) to {I1["cells"]} cells')
if __name__ == '__main__': keep(*sys.argv[2:4]) if sys.argv[1] == 'keep' else main(*sys.argv[1:3])
