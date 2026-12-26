#!/usr/bin/env python3
"""One coherent gust (the IEC 61400-1 operating gust shape) through the published deck in OpenFAST + ROSCO.
usage: run_gust.py DECK_DIR OPENFAST LIBDISCON OUT U T0 TMAX A [A ...]    A = gust height in m/s, starts at T0"""
import sys,re,shutil,subprocess,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
deck,ofast,dll,out=sys.argv[1:5]; U,T0,TMAX=map(float,sys.argv[5:8])
def sub(f,pairs):
    s=f.read_text()
    for name,val in pairs:
        s,n=re.subn(r'(?m)^\s*\S+(\s+)'+re.escape(name)+r'(?=\s)',lambda m:f'{val}{m[1]}{name}',s,count=1); assert n==1,(f.name,name)
    f.write_text(s)
def run(A):
    d=Path(out)/f'G{U:g}_{A:g}'; shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
    for n in ('IEA-15-240-RWT','IEA-15-240-RWT-Monopile'): shutil.copytree(Path(deck)/n,d/n)
    m=d/'IEA-15-240-RWT-Monopile'; p='IEA-15-240-RWT-Monopile_'
    t=np.concatenate([[0],T0+np.arange(0,10.51,.05),[TMAX+10]]); s=np.clip(t-T0,0,10.5)
    w=U-.37*A*np.sin(3*np.pi*s/10.5)*(1-np.cos(2*np.pi*s/10.5))
    (d/'IEA-15-240-RWT/gust.wnd').write_text('! Time Speed Dir Vert HShear PwrLaw LinShear Gust Upflow\n'+''.join(f'{a:.3f} {b:.5f} 0 0 0 0.14 0 0 0\n' for a,b in zip(t,w)))
    sub(m/'IEA-15-240-RWT-Monopile.fst',[('TMax',TMAX)]); sub(m/(p+'ElastoDyn.dat'),[('RotSpeed',7.55)]+[(f'BlPitch({i})',2.0) for i in (1,2,3)])
    sub(m/(p+'ServoDyn.dat'),[('DLL_FileName',f'"{dll}"')]); sub(m/(p+'SeaState.dat'),[('WaveMod',0)])
    f=d/'IEA-15-240-RWT/IEA-15-240-RWT_InflowFile.dat'; sub(f,[('WindType',2)]); s=f.read_text(); L=s.splitlines(); k=next(i for i,l in enumerate(L) if 'Uniform' in l and '=' in l and 'WindType = 2' in l)
    L[k+1]=re.sub(r'^\s*\S+','"gust.wnd"',L[k+1]); L[k+2]=re.sub(r'^\s*\S+','150.0',L[k+2]); f.write_text('\n'.join(L)+'\n'); print('\n'.join(L[k:k+4]),flush=True)
    r=subprocess.run([ofast,'IEA-15-240-RWT-Monopile.fst'],cwd=m,stdout=open(d/'log.txt','w'),stderr=subprocess.STDOUT); print(A,'exit',r.returncode,flush=True)
with ThreadPoolExecutor(2) as ex: list(ex.map(run,[float(a) for a in sys.argv[8:]]))
