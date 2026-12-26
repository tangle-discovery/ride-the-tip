#!/usr/bin/env python3
"""Gusts of any shape (validation/lull_shapes.json, written by validation/lull.mjs) through the published deck in OpenFAST + ROSCO.
usage: run_shapes.py DECK_DIR OPENFAST LIBDISCON OUT T0 TMAX [name ...]    writes validation/lull_openfast.json when all have run"""
import sys,re,json,shutil,subprocess,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(here/'validation')); from read_outb import *; import read_outb
deck,ofast,dll,out=sys.argv[1:5]; T0,TMAX=map(float,sys.argv[5:7]); J=json.loads((here/'validation/lull_shapes.json').read_text()); U=J['U']; names=sys.argv[7:] or list(J['shapes'])
src=Path(__file__).with_name('run_gust.py').read_text(); ns={}; a=src.index('def sub'); b=src.index('def run'); exec('import re\n'+src[a:b],ns); sub=ns['sub']
def run(n):
    q=J['shapes'][n]; d=Path(out)/re.sub(r'\W+','_',n); shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
    for k in ('IEA-15-240-RWT','IEA-15-240-RWT-Monopile'): shutil.copytree(Path(deck)/k,d/k)
    m=d/'IEA-15-240-RWT-Monopile'; p='IEA-15-240-RWT-Monopile_'; T=q['T']; tt=np.arange(0,T+.01,.05); w=np.interp(tt/T,np.linspace(0,1,len(q['w'])),q['w'])
    t=np.concatenate([[0],T0+tt,[TMAX+10]]); w=U+np.concatenate([[0],w,[0]])
    (d/'IEA-15-240-RWT/gust.wnd').write_text('! Time Speed Dir Vert HShear PwrLaw LinShear Gust Upflow\n'+''.join(f'{a:.3f} {b:.5f} 0 0 0 0.14 0 0 0\n' for a,b in zip(t,w)))
    sub(m/'IEA-15-240-RWT-Monopile.fst',[('TMax',TMAX)]); sub(m/(p+'ElastoDyn.dat'),[('RotSpeed',7.55)]+[(f'BlPitch({i})',2.0) for i in (1,2,3)])
    sub(m/(p+'ServoDyn.dat'),[('DLL_FileName',f'"{dll}"')]); sub(m/(p+'SeaState.dat'),[('WaveMod',0)])
    f=d/'IEA-15-240-RWT/IEA-15-240-RWT_InflowFile.dat'; sub(f,[('WindType',2)]); s=f.read_text(); L=s.splitlines(); k=next(i for i,l in enumerate(L) if 'Uniform' in l and '=' in l and 'WindType = 2' in l)
    L[k+1]=re.sub(r'^\s*\S+','"gust.wnd"',L[k+1]); L[k+2]=re.sub(r'^\s*\S+','150.0',L[k+2]); f.write_text('\n'.join(L)+'\n')
    r=subprocess.run([ofast,'IEA-15-240-RWT-Monopile.fst'],cwd=m,stdout=open(d/'log.txt','w'),stderr=subprocess.STDOUT); print(n,'exit',r.returncode,flush=True)
with ThreadPoolExecutor(2) as ex: list(ex.map(run,names))
