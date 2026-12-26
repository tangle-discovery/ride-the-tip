"""Twisting stiffness and shear centre of the blade, from the BeamDyn blade file of the published deck. Adds `torsion` to reference.json.
The 6x6 section stiffness is written about the pitch axis; taking the shear out of it leaves the pure twisting stiffness GJ and the shear centre.
y is measured across the blade from the pitch axis, positive towards the trailing edge, the same way as BlSwpAC (the quarter-chord line, where lift acts)."""
import json,numpy as np
from pathlib import Path
H=Path.home(); L=(H/'ref/IEA-15-240-RWT/OpenFAST/IEA-15-240-RWT/IEA-15-240-RWT_BeamDyn_blade.dat').read_text().splitlines(); P=Path(__file__).with_name('reference.json'); rows=[]; i=next(k for k,l in enumerate(L) if 'DISTRIBUTED' in l)+1
while i<len(L):
    if not L[i].strip(): i+=1; continue
    K=np.array([[float(x) for x in L[i+1+j].split()] for j in range(6)]); s=np.linalg.solve(K[:2,:2],K[:2,5]); rows.append([float(L[i].split()[0]),float(K[5,5]-K[:2,5]@s),float(-s[0])]); i+=7
    while not L[i].strip(): i+=1
    i+=6
d=json.loads(P.read_text()); d['torsion']={'columns':['BlFract','GJ_Nm2','ShearCentre_y_m'],'rows':rows,'source':'IEA-15-240-RWT_BeamDyn_blade.dat, section stiffness about the pitch axis'}; P.write_text(json.dumps(d)); print(len(rows),rows[13],rows[-1])
