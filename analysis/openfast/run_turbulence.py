#!/usr/bin/env python3
"""The same turbulence, point for point, through OpenFAST 4.2.1 + ROSCO.
usage: run_turbulence.py DECK_DIR OPENFAST LIBDISCON OUT TMAX U TI SEED [noUA|noDBEMT|bend]   (the last switches off one part of the aerodynamics, to see what it is worth; bend: BeamDyn blades, which twist, with the settings of run_twist.py, so without the wake that takes time)
NX=2048 in the environment: planes of the wind box along the wind, 12 m apart (256)"""
import os,sys,json,subprocess,shutil,re
from pathlib import Path
deck,ofast,dll,out,tmax,U,TI,seed=sys.argv[1:9]; U=float(U); off=sys.argv[9] if len(sys.argv)>9 else ''; here=Path(__file__).resolve().parents[2]; ALPHA=0.14
src=Path(__file__).with_name('run_cases.py').read_text(); ns={'__file__':str(Path(__file__).with_name('run_cases.py'))}
save=sys.argv; sys.argv=['',deck,ofast,dll,out,'1',tmax]; exec(compile(src.split('with ThreadPoolExecutor')[0],'run_cases','exec'),ns); sys.argv=save
sub,interp=ns['sub'],ns['interp']
d=Path(out)/f'T{U:g}s{seed}{off}'; shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
g=json.loads(subprocess.check_output(['node',str(here/'validation/export_wind.mjs'),str(d/'wind'),seed,str(U),TI,os.environ.get('NX','256')]))
for n in ('IEA-15-240-RWT','IEA-15-240-RWT-Monopile'): shutil.copytree(Path(deck)/n,d/n)
m=d/'IEA-15-240-RWT-Monopile'; p='IEA-15-240-RWT-Monopile_'
sub(m/'IEA-15-240-RWT-Monopile.fst',[('TMax',tmax)])
sub(m/(p+'ElastoDyn.dat'),[('RotSpeed',interp(U,'Rotor Speed [rpm]'))]+[(f'BlPitch({i})',interp(U,'Pitch [deg]')) for i in (1,2,3)])
sub(m/(p+'ServoDyn.dat'),[('DLL_FileName',f'"{dll}"')]); sub(m/(p+'SeaState.dat'),[('WaveMod',0)])
if off in ('noUA','noDBEMT'): sub(m/(p+'AeroDyn15.dat'),[({'noUA':'UA_Mod','noDBEMT':'DBEMT_Mod'}[off],0)])
if off=='bend':
    sub(m/'IEA-15-240-RWT-Monopile.fst',[('DT','0.0025'),('DT_Out',0.05),('CompElast',2),('SttsTime',5.0)]); sub(m/(p+'AeroDyn15.dat'),[('DBEMT_Mod',0)]); b=d/'IEA-15-240-RWT/IEA-15-240-RWT_BeamDyn.dat'; sub(b,[('refine','1'),('order_elem','7')]); s=b.read_text(); b.write_text(s[:s.index('====== Outputs for all blade stations')])
w=(d/'wind').resolve()
sub(d/'IEA-15-240-RWT/IEA-15-240-RWT_InflowFile.dat',[('WindType',5),('FileName_u',f'"{w}/u.bin"'),('FileName_v',f'"{w}/v.bin"'),('FileName_w',f'"{w}/w.bin"'),
 ('nx',g['nx']),('ny',g['ny']),('nz',g['nz']),('dx',g['dx']),('dy',g['dy']),('dz',g['dy']),('RefHt_Hawc',g['refHt']),('ScaleMethod',0),
 ('URef',U*(g['refHt']/150)**ALPHA),('WindProfile',2),('PLExp_Hawc',ALPHA)])
r=subprocess.run([ofast,'IEA-15-240-RWT-Monopile.fst'],cwd=m,stdout=open(d/'log.txt','w'),stderr=subprocess.STDOUT); print(d.name,'exit',r.returncode)
