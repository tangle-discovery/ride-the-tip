#!/usr/bin/env python3
"""The same machine, the same wind, the same water through a second code: OpenFAST 4.2.1 with ROSCO.
usage: openfast.py DECK_DIR OPENFAST LIBDISCON OUT CASE [SECONDS]        then: python run/compare.py OUT/CASE ...
CASE = KIND-SEED-BLADES[-wake|-nowake|-slant], for example turb-12-bend
  KIND    turb, turb8, turb18  12, 8, 18 m/s with the turbulence of the standard, and waves        stop  even wind of 13 m/s with shear, and waves; at 120 s the generator lets go and the blades turn out by the program in run/settings.json
          gust  even wind of 11 m/s, the operating gust of the standard at 120 s, waves        storm  50 m/s and the waves of fifty years, parked, blades out of the wind, rotor free
          stopU, astopU, gstopU, bstopU, tstopU  the grid lost in an even wind of U m/s, or 2.6, 5.25, 7.9 s into the operating gust, or in turbulence; gstopU@SaA: S seconds into the gust, first blade at A degrees at the start: for run/stop_check.mjs
          The start from standstill is not among them: the two programs do not start a rotor in the same way
  BLADES  stiff  ElastoDyn: they bend but cannot twist, and neither do the core's then        bend  BeamDyn: they bend and twist, with the drawn weight and bending stiffness put into its published 6 x 6 sections
  slant   waves run 45 degrees off the wind (last word)
  wake    ElastoDyn runs with the deck's wake that takes time to answer (DBEMT_Mod 2), BeamDyn without (0), because analysis/openfast/run_twist.py saw it drift away there; the last word turns it round
What goes over from run/machine_drawn.json: weight and stiffness of blade, tower and pile metre by metre, hub, nacelle with its centre, generator and shaft inertia. Mode shapes for its simple blade and tower are fitted to the core's.
Water: the core's own wave record at the pile (WaveMod 5), so both codes meet the same crests."""
import sys, re, json, subprocess, shutil, os, pathlib; import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; GAUGES = [2, 5, 7, 9, 11, 13, 15, 17, 19]      # nodes of the tower, 20 in all
def sub(f, pairs):
    s = f.read_text()
    for n, v in pairs:
        s, k = re.subn(r'(?m)^\s*\S+(\s+)'+re.escape(n)+r'(?=\s)', lambda m: f'{v}{m[1]}{n}', s, count=1); assert k == 1, (f.name, n)
    f.write_text(s)
def table(f, head, rows):
    """replace the numbers under the line that starts with `head` (and its units line)"""
    L = f.read_text().splitlines(); i = next(i for i, l in enumerate(L) if l.split()[:1] == [head])+2; j = i
    while j < len(L) and re.match(r'\s*[-+.\dEe]+(\s|$)', L[j]) and not L[j].startswith('---'): j += 1
    L[i:j] = [' '.join(f'{v:.8e}' for v in r) for r in rows]; f.write_text('\n'.join(L)+'\n')
def poly(x, y, slope0=True):
    c, *_ = np.linalg.lstsq(np.stack([x**k for k in range(2, 7)], 1), y, rcond=None); return c/c.sum()
def deck(src, d, dll, seconds, case, M):
    B = 'IEA-15-240-RWT'; p = B+'-Monopile'
    for n in (B, p): shutil.copytree(pathlib.Path(src)/n, d/n)
    m = d/p; ed = m/f'{p}_ElastoDyn.dat'; g = M['geom']; w = case; bl = next((d/B).glob('*ElastoDyn_blade.dat')); tw = m/f'{p}_ElastoDyn_tower.dat'
    sub(m/f'{p}.fst', [('TMax', seconds)]); s = M['shapes']
    sub(ed, [('TTDspFA', .37), ('PtfmSurge', .062), ('PtfmPitch', .153), ('TTDspSS', -.15), ('PtfmSway', -.009), ('PtfmRoll', .023), ('RotSpeed', w['rpm']), ('HubMass', g['hubMass']), ('HubIner', g['hubIner']), ('GenIner', g['genIner']), ('NacMass', g['nacMass']), ('NacCMxn', g['nacCM'][0]), ('NacCMyn', 0.), ('NacCMzn', g['nacCM'][2]), ('NacYIner', g['nacYIner']), ('YawBrMass', 0.)]+[(f'BlPitch({i})', w['pitch']) for i in (1, 2, 3)]+([('Azimuth', w['azimuth'])] if 'azimuth' in w else []))
    table(bl, 'BlFract', M['elastic']['rows']); r = np.array(s['r'])/s['r'][-1]
    for q, tag in ((0, 'BldFl1Sh'), (2, 'BldFl2Sh'), (1, 'BldEdgSh')):
        y = np.array(s['blade'][q][0 if 'Fl' in tag else 1]); c = poly(r, y/y[-1]); sub(bl, [(f'{tag}({k})', f'{c[k-2]:.6f}') for k in range(2, 7)])
    S = [q for q in M['support']['rows'] if q[0] >= 14.9995]; H = S[-1][0]-15.; table(tw, 'HtFract', [[(q[0]-15)/H if q[0]-15 > .01 else 0., q[3], q[4], q[4]] for q in S]); sub(tw, [('NTwInpSt', len(S))])
    z = np.array(s['z']); k = z >= 15-1e-6; h = (z[k]-15)/H
    for q in (0, 1):
        y, sl = np.array(s['tower'][q])[k], np.array(s['slope'][q])[k]; y = y-y[0]-sl[0]*(z[k]-15); c = poly(h, y/y[-1])
        for side in ('FA', 'SS'): sub(tw, [(f'Tw{side}M{q+1}Sh({j})', f'{c[j-2]:.6f}') for j in range(2, 7)])
    # pile and transition piece
    sd = m/f'{p}_SubDyn.dat'; L = sd.read_text().splitlines(); i = next(i for i, l in enumerate(L) if l.split()[:1] == ['PropSetID'])+2; n = int(L[i-3].split()[0]) if L[i-3].split()[1:2] == ['NPropSets'] else 9; W = [q for q in M['support']['rows'] if -30.01 < q[0] < 14.9][::2]; assert len(W) == n, (len(W), n)
    # SubDyn wants one material along a tapering member. So: one modulus, one density (the mean), and rings of a width and wall that give the drawn weight and stiffness; the water sees the true 10 m (HydroDyn has its own)
    A0 = [np.pi*(10-t)*t for t in (float(L[i+j].split()[5]) for j in range(n))]; rho = float(np.mean([q[3]/a for q, a in zip(W, A0)]))
    for j, q in enumerate(W): A, I = q[3]/rho, q[4]/2e11; a, b = 16*I/A, 4*A/np.pi; D, d_ = np.sqrt((a+b)/2), np.sqrt((a-b)/2); L[i+j] = f'{j+1} 2.0e11 79.3e9 {rho:.3f} {D:.6f} {(D-d_)/2:.6f}'
    sd.write_text('\n'.join(L)+'\n'); sv = [('DLL_FileName', f'"{dll}"')]
    if case['name'] == 'storm': sv += [('PCMode', 0), ('VSContrl', 0), ('TimGenOn', 9999.9)]
    if 'stop' in case['name']: sv += [('GenTiStp', 'True'), ('TimGenOf', case.get('lost', 120.))]; stop_program(m, dll, case['stop_pitch'], case.get('lost', 120.)); sv[0] = ('DLL_FileName', f'"{m.resolve()}/libstop.so"')
    sub(m/f'{p}_ServoDyn.dat', sv); np.savetxt(m/'sea.Elev', np.array(case['water']), fmt='%.5f', header='Time Elev', comments='! ')
    sub(m/f'{p}_SeaState.dat', [('WaveMod', 5), ('WaveTMax', round(case['water'][-1][0])), ('WvKinFile', '"sea"'), ('WaveDT', .1)])
    inflow = next((d/B).glob('*InflowFile.dat')); gr = case.get('box'); a = case.get('shear', .14); U = case['U']
    if gr: x = (d/'wind').resolve(); sub(inflow, [('WindType', 5), ('FileName_u', f'"{x}/u.bin"'), ('FileName_v', f'"{x}/v.bin"'), ('FileName_w', f'"{x}/w.bin"'), ('nx', gr['nx']), ('ny', gr['ny']), ('nz', gr['nz']), ('dx', gr['dx']), ('dy', gr['dy']), ('dz', gr['dy']), ('RefHt_Hawc', gr['refHt']), ('ScaleMethod', 0), ('URef', U*(gr['refHt']/150)**a), ('WindProfile', 2), ('PLExp_Hawc', a)])
    elif case.get('gust'):
        t = np.concatenate([[0], 120+np.arange(0, 10.51, .05), [max(seconds, 140)+10]]); s = np.clip(t-120, 0, 10.5); v = U-.37*case['gust']*np.sin(3*np.pi*s/10.5)*(1-np.cos(2*np.pi*s/10.5))
        (d/B/'gust.wnd').write_text('! Time Speed Dir Vert HShear PwrLaw LinShear Gust Upflow\n'+''.join(f'{x:.3f} {y:.5f} 0 0 0 {a} 0 0 0\n' for x, y in zip(t, v))); sub(inflow, [('WindType', 2)])
        L = inflow.read_text().splitlines(); k = next(i for i, l in enumerate(L) if 'WindType = 2' in l and '=' in l and 'Uniform' in l); L[k+1] = re.sub(r'^\s*\S+', '"gust.wnd"', L[k+1]); L[k+2] = re.sub(r'^\s*\S+', '150.0', L[k+2]); inflow.write_text('\n'.join(L)+'\n')
    else: sub(inflow, [('WindType', 1), ('HWindSpeed', U), ('RefHt', 150.), ('PLexp', a)])
    return m, p
def stop_program(m, dll, p, lost=120.):
    """OpenFAST's own pitch manoeuvre knows one rate; run/stop_program.c, set between it and ROSCO, turns the blades by the program of run/settings.json"""
    ways = (p, p) if isinstance(p, list) else (p['below'], p['above']); (m/'stop_program.txt').write_text('\n'.join([str(dll), str(lost), str(0 if isinstance(p, list) else p['switch_deg'])]+[' '.join(map(str, [len(w)]+[v for q in w for v in q])) for w in ways])+'\n')
    ready = pathlib.Path(dll).with_name('libstop.so')
    if ready.exists(): shutil.copy(ready, m/'libstop.so')
    else: subprocess.run(['cc', '-std=c99', '-shared', '-fPIC', '-O2', '-o', str(m/'libstop.so'), str(HERE/'stop_program.c'), '-ldl'], check=True)
def bending_blades(d, m, p, M):
    """BeamDyn: bending stiffness of every published section brought to the drawn one (K' = D K D, which keeps its couplings and its place), mass matrix times drawn over published weight; twist and shear stiffness stay published"""
    B = d/'IEA-15-240-RWT'; f = B/'IEA-15-240-RWT_BeamDyn_blade.dat'; L = f.read_text().splitlines(); i = next(k for k, l in enumerate(L) if 'DISTRIBUTED PROPERTIES' in l)+1; E = np.array(M['elastic']['rows']); S = []
    while i < len(L):
        if len(L[i].split()) == 1:
            rows = [k for k in range(i+1, min(i+16, len(L))) if len(L[k].split()) == 6][:12]; q = np.array([[float(x) for x in L[k].split()] for k in rows]); S.append([float(L[i]), rows, q]); i = rows[-1]
        i += 1
    x = np.array([a[0] for a in S]); W = np.interp(x, E[:, 0], E[:, 3]); fine = np.linspace(0, 1, 2001); W *= np.trapezoid(E[:, 3], E[:, 0])/np.trapezoid(np.interp(fine, x, W), fine)
    for (r, rows, q), w in zip(S, W):
        C = np.linalg.inv(q[:6]); D = np.diag([1, 1, 1, np.sqrt(np.interp(r, E[:, 0], E[:, 5])*C[3, 3]), np.sqrt(np.interp(r, E[:, 0], E[:, 4])*C[4, 4]), 1]); q = np.vstack([D@q[:6]@D, q[6:]*w/q[6, 0]])
        for k, v in zip(rows, q): L[k] = ' '.join(f'{y:.12e}' for y in v)
    f.write_text('\n'.join(L)+'\n'); b = B/'IEA-15-240-RWT_BeamDyn.dat'; sub(b, [('refine', 1), ('order_elem', 7)]); s = b.read_text(); b.write_text(s[:s.index('====== Outputs for all blade stations')])
    sub(m/f'{p}.fst', [('CompElast', 2), ('DT', .0025)])
if __name__ == '__main__':
    src, of, dll, out, name = sys.argv[1:6]; dll = pathlib.Path(dll).resolve(); T = float(sys.argv[6]) if len(sys.argv) > 6 else 220. if name.startswith('tstop') else 200. if 'stop' in name or name.startswith('gust') else 675.; d = pathlib.Path(out)/name; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    M = json.loads(subprocess.check_output(['node', str(HERE/'pair.mjs'), 'give', name, str(T), str(d/'wind')])); m, p = deck(src, d, dll, T, M['case'], M['machine']); bend = '-bend' in name; wake = name.endswith('-wake') or not (bend or name.endswith('-nowake')); sub(m/f'{p}_AeroDyn15.dat', [('DBEMT_Mod', 2 if wake else 0)])
    if name.split('-')[0] not in ('turb', 'stop'):       # start from the lean this core starts with, shared between sea bed and tower as at 12 m/s
        x, y = M['case']['lean']; q = x/.777; y = 0. if name.startswith('storm') else y; sub(m/f'{p}_ElastoDyn.dat', [('TTDspFA', .37*q), ('PtfmSurge', .062*q), ('PtfmPitch', .153*q), ('TTDspSS', .72*y), ('PtfmSway', .043*y), ('PtfmRoll', -.11*y)])
    if re.match(r'[agbt]?stop\d', name):      # moments up the tower, and how near the tips come to the yaw axis
        e = m/f'{p}_ElastoDyn.dat'; s = re.sub(r'(?m)^\s*\S+\s+NTwGages.*$', f'{len(GAUGES)} NTwGages', e.read_text()); s = re.sub(r'(?m)^.*TwrGagNd .*$', ', '.join(map(str, GAUGES))+' TwrGagNd', s); i = s.index('\n', s.index('OutList')); e.write_text(s[:i+1]+'\n'.join([f'"TwHt{k+1}ML{x}t"' for k in range(len(GAUGES)) for x in 'xy']+[f'"TipClrnc{b}"' for b in (1, 2, 3)])+'\n'+s[i+1:])
    if name.startswith('storm'): sub(m/f'{p}_AeroDyn15.dat', [('Wake_Mod', 0), ('UA_Mod', 0)])
    if bend: bending_blades(d, m, p, M['machine'])
    if name.endswith('-slant'): sub(m/f'{p}_SeaState.dat', [('WaveDir', 45)])
    # only what the readers need: no diary of the controller (27 MB a run), no list for every node of the blades (8 MB). Wind files of a stop go when it is done, for this core makes the same wind itself
    sub(m/f'{p}_DISCON.IN', [('! LoggingLevel', 0)]); [sub(m/f'{p}_{k}.dat', [('BldNd_BladesOut', 0)]) for k in ('ElastoDyn', 'AeroDyn15')]
    sub(m/f'{p}.fst', [('DT_Out', .05)]); (d/'case.json').write_text(json.dumps(M['case']))
    env = {k: v for k, v in os.environ.items() if k != 'LD_LIBRARY_PATH'}; env['OMP_NUM_THREADS'] = '1'
    r = subprocess.run([str(pathlib.Path(of).resolve()), f'{p}.fst'], cwd=m, stdout=open(d/'log.txt', 'w'), stderr=subprocess.STDOUT, env=env); print(name, 'exit', r.returncode)
    if r.returncode == 0 and name.startswith('tstop'): shutil.rmtree(d/'wind')
