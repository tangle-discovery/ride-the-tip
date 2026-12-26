"""Thin wrapper round CalculiX: run a deck, read frequencies, buckling factors, displacements, stresses from .dat/.frd."""
import subprocess, os, re, shutil; import numpy as np
from . import WORK
def run(name, text, threads=2, timeout=1500):
    d = WORK / name; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); (d / f'{name}.inp').write_text(text)
    env = dict(os.environ, OMP_NUM_THREADS=str(threads), CCX_NPROC_EQUATION_SOLVER=str(threads))
    r = subprocess.run(['ccx', '-i', name], cwd=d, env=env, stdout=open(d / 'log.txt', 'w'), stderr=subprocess.STDOUT, timeout=timeout)
    log = (d / 'log.txt').read_text()
    if r.returncode or '*ERROR' in log: raise RuntimeError(f'ccx {name}: ' + '\n'.join(l for l in log.splitlines()[-25:]))
    return d / name
def eigen(base):
    t = open(f'{base}.dat').read(); out = []
    for l in t.splitlines():
        m = re.match(r'\s+(\d+)\s+(\S+E[+-]\d+)\s+(\S+)\s+(\S+)', l)
        if m: out.append(float(m[4]))
        elif 'P A R T I C I P' in l: break
    return np.array(out)
def buckling(base):
    t = open(f'{base}.dat').read(); return np.array([float(x) for x in re.findall(r'^\s+\d+\s+(-?\d\.\d+E[+-]\d+)\s*$', t, re.M)])
def frd_fields(base, name='DISP'):
    """list of dict node -> values for every step/mode of the named field"""
    res = []; cur = None
    for l in open(f'{base}.frd'):
        if l.startswith(' -4'): cur = {} if l[5:].split()[0] == name else None; 
        elif l.startswith(' -3') and cur is not None: res.append(cur); cur = None
        elif l.startswith(' -1') and cur is not None:
            v = l[13:].rstrip('\n'); cur[int(l[3:13])] = [float(v[i:i+12]) for i in range(0, len(v), 12)]
    return res
def lines(ids, k=16):
    ids = list(map(str, ids)); return '\n'.join(', '.join(ids[i:i+k]) for i in range(0, len(ids), k))
