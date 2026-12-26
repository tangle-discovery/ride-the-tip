"""Downloaded files -> the small JSON and CSV files the measured test reads.
usage: python -I data/measured/extract.py DOWNLOAD_DIR   (folders uae/, exa/, mow/ inside; sources in data/measured/README.md)"""
import sys, json, re, glob, csv
from pathlib import Path
import numpy as np, scipy.io, openpyxl
src, here = Path(sys.argv[1]), Path(__file__).resolve().parent
num = lambda s: [float(x) for x in s.split()]
def table(path, after):  # numeric rows of 3 or more columns after the first line that contains `after`
    out, on = [], False
    for l in Path(path).read_text(errors='replace').splitlines():
        if on:
            try: v = num(l)
            except ValueError: continue
            if len(v) >= 3: out.append(v[:4])
        elif after in l: on = True
    return out

# A. Phase VI
u = src/'uae'; rows = []
for l in (u/'UAE_Ames_AeroDyn_blade.dat').read_text().splitlines():
    p = l.split()
    if len(p) == 16 and re.match(r'^-?\d.*E', p[0]): rows.append([float(p[0]), float(p[4]), float(p[5]), int(p[6])])
names = ['cylinder'] + [f'Mod_S809_{k}' for k in ('129', '185', '242', '298', '354', '410', '600', '800', 'Outboard')]
polars = {n: table(u/f'{n}.dat', 'NumAlf') for n in names}
el = []
for l in (u/'UAE_Ames_Blades.dat').read_text().splitlines():
    p = l.split()
    if len(p) == 5 and 'E' in p[0]: el.append([float(x) for x in p])
json.dump(dict(source='OpenFAST r-test commit dd5feaaaa500ba7283140107806300d551cff0a7, glue-codes/openfast/UAE_VI, Apache-2.0',
  blade_columns=['span from hub radius m', 'twist deg', 'chord m', 'airfoil number'], blade=rows, airfoil_names=names,
  polar_columns=['alpha deg', 'cl', 'cd', 'cm'], polars=polars, elastic_columns=['fraction', 'twist deg', 'kg/m', 'flap N m2', 'edge N m2'], elastic=el), open(here/'phase6/machine.json', 'w'))
with open(here/'phase6/measured.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['quantity', 'unit', 'wind_m_s', 'mean', 'low', 'high'])
    for q, unit, fn in (('torque', 'N m', 'exp_torque.dat'), ('thrust', 'N', 'exp_thrust.dat')):
        v = [[float(x) for x in l.split(',')] for l in (src/'exa'/fn).read_text().splitlines() if l.strip()]
        for i, U in enumerate(v[0]): w.writerow([q, unit, U, v[1][i], v[2][i], v[3][i]])

# B. Oldenburg rotor
z = next((src/'mow').glob('**/Profiles_and_layout')); ws = openpyxl.load_workbook(next(z.glob('*.xlsx')), data_only=True).active
rows = [list(r) for r in ws.iter_rows(min_row=3, values_only=True) if isinstance(r[1], (int, float))]
pol = {}
for r in rows:
    mm = str(round(r[1])); hit = [p for p in (z.parent/'polars_for_Re_480rpm').glob('*.dat') if f'_{mm}_' in p.name] if r[0] != 'cylinder' else [next((z.parent/'polars_for_Re_480rpm').glob('Circular*'))]
    assert len(hit) == 1, (r, hit); pol[r[0]] = dict(file=hit[0].name, rows=[v[:3] for v in table(hit[0], 'Minimum CD')])
json.dump(dict(source='doi 10.5281/zenodo.5552172, MoWiTO_for_simulations_2021.zip, CC-BY-4.0', blade_columns=['profile', 'radius mm', 'chord mm', 'aerodynamic centre', 'twist deg'],
  blade=rows, polar_columns=['alpha deg', 'cl', 'cd'], polars=pol), open(here/'oldenburg_1p8m/machine.json', 'w'))
def thin(t, cols, dt):  # block means, so nothing is aliased
    k = int(round(dt / (t[1] - t[0]))); n = len(t) // k * k
    return np.column_stack([t[:n].reshape(-1, k).mean(1)] + [c[:n].reshape(-1, k).mean(1) for c in cols])
m = scipy.io.loadmat(src/'mow/loads_SG_data.mat'); t = m['t_SG'].ravel(); ks = [f'{q}_SG_{d}' for q in ('F_thrust', 'M_flap', 'M_aero') for d in ('pos', 'neg')]
np.savetxt(here/'oldenburg_1p8m/loads_strain_gauge.csv', thin(t, [m[k].ravel() for k in ks], 0.002), fmt='%.5g', delimiter=',', header='t_s,' + ','.join(ks), comments='')
m = scipy.io.loadmat(src/'mow/loads_LDA_data.mat'); t = m['t_recon'].ravel(); ks = [f'{q}_{v}_{d}' for q in ('F_thrust', 'M_flap') for v in ('recon', 'reconUA') for d in ('pos', 'neg')]
np.savetxt(here/'oldenburg_1p8m/loads_reconstructed.csv', thin(t, [m[k].ravel() for k in ks], 0.002), fmt='%.5g', delimiter=',', header='t_s,' + ','.join(ks), comments='')
m = scipy.io.loadmat(src/'mow/induction_data.mat'); t = m['t_LDA'].ravel(); R = m['LDA_r_coo'].ravel()
ks = [(d, i) for d in ('pos', 'neg') for i in range(len(R))]
np.savetxt(here/'oldenburg_1p8m/axial_induction.csv', thin(t, [m[f'aa_{d}'][:, i] for d, i in ks], 0.005), fmt='%.5g', delimiter=',', header='t_s,' + ','.join(f'aa_{d}_r{R[i]:.2f}' for d, i in ks), comments='')
json.dump(dict(r_over_R=R.tolist(), ci95_pos=m['aa_CI95_pos'].ravel().tolist(), ci95_neg=m['aa_CI95_neg'].ravel().tolist()), open(here/'oldenburg_1p8m/axial_induction_ci95.json', 'w'))
