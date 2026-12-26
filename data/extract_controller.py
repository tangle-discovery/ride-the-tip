import json,re
from pathlib import Path
H=Path.home(); L=next((H/'ref/IEA-15-240-RWT/OpenFAST/IEA-15-240-RWT-Monopile').glob('*DISCON.IN')).read_text().splitlines()
def g(k,i=None):
    l=next(l for l in L if re.search(r'!\s*'+k+r'\b',l)); v=[float(x) for x in l.split('!')[0].split()]; return v
P=H/'machine/data/reference.json'; d=json.loads(P.read_text())
d['controller']={'pitchGS':g('PC_GS_angles'),'kp':g('PC_GS_KP'),'ki':g('PC_GS_KI'),'psU':g('PS_WindSpeeds'),'psPitch':g('PS_BldPitchMin'),
 'refSpd':g('PC_RefSpd')[0],'vsRefSpd':g('VS_RefSpd')[0],'minSpd':g('VS_MinOMSpd')[0],'ratedTq':g('VS_RtTq')[0],'maxTqRate':g('VS_MaxRat')[0],'maxPitchRate':g('PC_MaxRat')[0],
 'vsKP':g('VS_KP')[0],'vsKI':g('VS_KI')[0],'tsr':g('VS_TSRopt')[0],'tripSpd':g('SD_MaxGenSpd')[0],'genEff':g('VS_GenEff')[0]/100,'lpf':g('F_LPFCornerFreq')[0],'lpfZeta':g('F_LPFDamping')[0],
 'weCorner':g('F_WECornerFreq')[0],'vsRefCorner':g('F_VSRefSpdCornerFreq')[0],'ssCorner':g('F_SSCornerFreq')[0],'ssVS':g('SS_VSGain')[0],'ssPC':g('SS_PCGain')[0],'pcSwitch':g('PC_Switch')[0],
 'weJ':g('WE_Jtot')[0],'weR':g('WE_BladeRadius')[0],'weRho':g('WE_RhoAir')[0],'source':'IEA-15-240-RWT-Monopile_DISCON.IN'}
# ROSCO keeps the estimator's wind speeds and poles on the lines after WE_FOPoles_N, and the rotor surface in its own file
k=next(i for i,l in enumerate(L) if 'WE_FOPoles_N' in l); num=lambda l:[float(x) for x in l.split('!')[0].split()]
C=(H/'ref/IEA-15-240-RWT/OpenFAST/IEA-15-240-RWT/Cp_Ct_Cq.IEA15MW.txt').read_text().splitlines(); at=lambda key:next(i for i,l in enumerate(C) if key in l)
beta=num(C[at('Pitch angle vector')+1]); tsr=num(C[at('TSR vector')+1]); j=at('# Power coefficient'); cp=[num(l) for l in C[j+1:j+4+len(tsr)] if l.strip() and not l.startswith('#')][:len(tsr)]
assert len(cp)==26 and all(len(r)==len(beta)==36 for r in cp),(len(cp),len(beta))
d['controller'].update({'poleU':num(L[k+1]),'poles':num(L[k+2]),'cpTable':{'betaDeg':beta,'tsr':tsr,'cp':cp,'source':'Cp_Ct_Cq.IEA15MW.txt'}})
import openpyxl
r=list(openpyxl.load_workbook(H/'ref/IEA-15-240-RWT/Documentation/IEA-15-240-RWT_tabular.xlsx',data_only=True)['Tower Properties'].iter_rows(values_only=True))
d['support']={'columns':['z','OD','t_mm','m','EI'],'rows':[[x[1],x[2],x[3],x[4],x[7]] for x in r[1:] if x[1] is not None],'source':'IEA-15-240-RWT_tabular.xlsx, Tower Properties'}
P.write_text(json.dumps(d)); print({k:(v if not isinstance(v,list) else len(v)) for k,v in d['controller'].items()},len(d['support']['rows']))
