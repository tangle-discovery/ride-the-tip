"""Steady machine: this repository's core against OpenFAST 4.2.1 and the published table.
usage: compare_openfast.py STEADY_DIR   (writes validation/steady_comparison.json)
The OpenFAST runs use the published deck, whose blades cannot twist, so the core runs with torsion and straighten off here."""
import sys,json,subprocess,tempfile,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).parent)); from read_outb import read
here=Path(__file__).resolve().parent; T=json.loads((here/'../data/rotor_performance.json').read_text()); tab=np.array([[float(x) for x in r] for r in T['rows']]); I=lambda u,k:float(np.interp(u,tab[:,0],tab[:,T['columns'].index(k)]))
probe=lambda *a: json.loads(subprocess.check_output(['node',str(here/'probe.mjs'),*map(str,a)]))
W=(3*68516+69131)*9.81*np.sin(np.radians(6))/1e6 # rotor weight along the tilted shaft, which OpenFAST's RotThrust includes
def openfast(f):
    x=read(f); m=np.arange(len(x['Time']))[::8]; m=m[x['Time'][m]>40]; c=lambda k,s=1.:x[k][m]*s # every 0.04 s, as the core is read
    rows=np.array([x['Time'][m],np.radians(c('Azimuth')),c('GenPwr',1e-3),c('RotThrust',1e-3)-W,c('BldPitch1'),c('RotSpeed'),c('RootMyc1',1e-3),c('OoPDefl1'),c('TwrBsMyt',1e-3),c('TwrBsMxt',1e-3),np.abs(c('-ReactMYss',1e-6)),c('RootMxc1',1e-3),c('TwstDefl1'),c('RotTorq',1e-3)]).T
    turn=60/x['RotSpeed'][-1]; settle=x['Time'][-1]-turn*int((x['Time'][-1]-110)/turn) # whole turns at the end
    with tempfile.NamedTemporaryFile('w',suffix='.json') as t: json.dump(rows.tolist(),t); t.flush(); return probe('reduce',t.name,settle),float(x['Time'][-1])
def one(d):
    u=float(d.name[1:]); f=next(d.glob('*/*Monopile.outb'),None)
    if not f: print(u,'no OpenFAST output'); return
    of,end=openfast(f); co=probe('steady',u,'{"torsion":false,"straighten":false}')
    pub={k:I(u,c) for k,c in dict(power_MW='Power [MW]',thrust_MN='Thrust [MN]',pitch_deg='Pitch [deg]',rpm='Rotor Speed [rpm]',rootflap_MNm='Blade Moment [MNm]').items()}
    return dict(U=u,t_end=end,core=co,openfast=of,published=pub)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as ex: rows=[r for r in ex.map(one,sorted(Path(sys.argv[1]).glob('U*'),key=lambda p:float(p.name[1:]))) if r]
    show=['power_MW','thrust_MN','pitch_deg','rootflap_MNm','tip_oop_m','towerbase_MNm','mud_MNm','side_MNm','edgeswing_MNm','towerdent_MNm','sidering_Hz','sidering_pct']
    print('core/OpenFAST(/published)'); [print(f"{r['U']:6.2f}",' | '.join(f"{k.split('_')[0]} {r['core'][k]:.3g}/{r['openfast'][k]:.3g}"+(f"/{r['published'][k]:.3g}" if k in r['published'] else '') for k in show)) for r in rows]
    r5=lambda x: {k:r5(v) for k,v in x.items()} if isinstance(x,dict) else [r5(v) for v in x] if isinstance(x,list) else float(f'{x:.5g}') if isinstance(x,float) else x
    (here/'steady_comparison.json').write_text(json.dumps(r5(rows))) # a plain list: the page reads it
