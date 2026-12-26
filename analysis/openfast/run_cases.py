#!/usr/bin/env python3
"""Run the published IEA-15-240-RWT monopile deck in OpenFAST 4.2.1 + ROSCO.
usage: run_cases.py DECK_DIR OPENFAST LIBDISCON OUT JOBS TMAX [U ...]
Edits only wind speed, start speed/pitch, waves (still water), duration and the DLL path."""
import sys,re,shutil,subprocess,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
deck,ofast,dll,out,jobs,tmax=sys.argv[1:7]; speeds=[float(x) for x in sys.argv[7:]]
here=Path(__file__).resolve().parents[2]
tab=json.loads((here/'data/rotor_performance.json').read_text())
def interp(u,k):
    a=tab['rows']; i=tab['columns'].index(k)
    for p,q in zip(a,a[1:]):
        if p[0]<=u<=q[0]: return p[i]+(q[i]-p[i])*(u-p[0])/(q[0]-p[0] or 1)
def sub(f,pairs):
    s=f.read_text()
    for name,val in pairs:
        s,n=re.subn(r'(?m)^\s*\S+(\s+)'+re.escape(name)+r'(?=\s)',lambda m:f'{val}{m[1]}{name}',s,count=1)
        assert n==1,(f.name,name)
    f.write_text(s)
def run(u):
    d=Path(out)/f'U{u:g}'; shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
    for n in ('IEA-15-240-RWT','IEA-15-240-RWT-Monopile'): shutil.copytree(Path(deck)/n,d/n)
    m=d/'IEA-15-240-RWT-Monopile'; p='IEA-15-240-RWT-Monopile_'
    th,om=interp(u,'Pitch [deg]'),interp(u,'Rotor Speed [rpm]')
    sub(m/'IEA-15-240-RWT-Monopile.fst',[('TMax',tmax)])
    sub(m/(p+'ElastoDyn.dat'),[('RotSpeed',om)]+[(f'BlPitch({i})',th) for i in (1,2,3)])
    sub(m/(p+'ServoDyn.dat'),[('DLL_FileName',f'"{dll}"')])
    sub(m/(p+'SeaState.dat'),[('WaveMod',0)])
    sub(d/'IEA-15-240-RWT/IEA-15-240-RWT_InflowFile.dat',[('HWindSpeed',u),('PLexp',0.0)])
    r=subprocess.run([ofast,'IEA-15-240-RWT-Monopile.fst'],cwd=m,stdout=open(d/'log.txt','w'),stderr=subprocess.STDOUT)
    print(u,'exit',r.returncode,flush=True)
with ThreadPoolExecutor(int(jobs)) as ex: list(ex.map(run,speeds))
