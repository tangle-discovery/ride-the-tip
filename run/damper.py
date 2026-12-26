#!/usr/bin/env python3
"""Does the tuned damper in the top of the tower earn its place? The drawn machine through OpenFAST 4.2.1, with waves square to the wind.
usage: damper.py DECK_DIR OPENFAST LIBDISCON OUT [JOBS] [CASE-SEED-VARIANT ... | short]      -> OUT/damper.json
CASES   storm (50 m/s, 9 m waves, parked)   idle10, idle18 (blades out of the wind, rotor free)   run12   run12along, run12slant (waves with the wind, and 30 degrees off)   yUUalong, slant, cross (running at UU m/s for the sum over the year)   even5, odd5, even8, odd8 (12 m/s, beat 5 or 8 % above one turn, rotor in balance or not)   stop (13 m/s even wind, grid lost at 200 s, blades out at 2 degrees a second; three seas)
VARIANTS  locked  the damper's plates as dead weight, as in every other run      gone  31 t less
          drawn   the rods as drawn, 8.6 m: 0.17 Hz, 330 mm of room and then rubber      stops  tuned, near the best damping, the same room      wide  tuned, 0.9 m of room
          free    tuned, room without end: only for a run of 500 s before each set, which finds how the tower leans in the mean. Every run starts from that lean: started upright, it swings for many minutes, and a damper that ends this swing would look better than it is
Damper: a mass free sideways and fore-aft at the height of its brackets. Its spring stands for the pendulum. Damping of the drawn cylinders and stiffness of the rubber are assumed.
Ranges: rainflow, summed with slope 4 (welded steel), as the equal range at one swing a second. First 300 s dropped, 700 s kept."""
import sys, os, re, json, shutil, subprocess, pathlib; import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent/'validation')]; from openfast import sub, deck, stop_program; from read_outb import read
KG, TOP, HANG = 31146., 144.386, 140.9; Hs = lambda U: .9+.0085*U*U; Tp = lambda U: 5.5+.8*U**.5+.5*Hs(U); IEC = lambda U: .14*(.75*U+5.6)/U
CASES = dict(storm=(50., .11, .11, 9., 13., 1000), idle10=(10., IEC(10.), .14, Hs(10), Tp(10), 1000), idle18=(18., IEC(18.), .14, Hs(18), Tp(18), 1000), run12=(12., IEC(12.), .14, Hs(12), Tp(12), 1000), stop=(13., 0., .14, Hs(13), Tp(13), 500)); CASES.update(run12along=CASES['run12'], run12slant=CASES['run12']); WAVES = dict(run12along=0, run12slant=30)
YEAR = {f'y{U:02d}{d}': (U, a) for U in (6, 10, 14, 18, 22) for d, a in (('along', 0), ('slant', 45), ('cross', 90))}; PITCH = {6.: 0., 10.: 0., 12.: 5.2, 13.: 8., 14.: 9.5, 18.: 15., 22.: 20., 24.: 22.}
# sea of the year cases: expected height and period at the reference turbine's own site (US East Coast, Documentation/ArchetypeOffshoreSites-DistributionParameters.xlsx, sheet DLC Inputs)
SITE = {6: (1.179, 8.310), 10: (1.537, 7.651), 14: (2.188, 7.461), 18: (3.061, 8.047), 22: (4.027, 8.987)}
for n_, (U_, a_) in YEAR.items(): CASES[n_] = (float(U_), IEC(U_), .14, *SITE[U_], 1000); WAVES[n_] = a_
# rotor out of balance: blade 1 heavier by 0.5 % (assumed; the same order as balance grade G16), blades 1 and 2 pitched 0.3 degrees apart from the third, one each way (assumed). Tower and pile made softer until the beat lies 5 or 8 % above one turn at 7.56 rpm
YAWED = {}   # nacelle turned away, degrees: set by run/yaw_openfast.py
TURN, BEAT = 7.56/60, .1436; SOFT = {}
for q_ in (5, 8):
    for k_ in ('even', 'odd'): n_ = f'{k_}{q_}'; CASES[n_] = CASES['run12']; WAVES[n_] = 0; SOFT[n_] = (TURN*(1+q_/100)/BEAT, k_ == 'odd')
VARIANTS = dict(locked=None, gone=None, drawn=(.1700, .07, .33), stops=(.1415, .07, .33), wide=(.1415, .07, .90), free=(.1415, .07, 9.)); GAUGES = [14, 15, 17, 19, 20]; ZG = [round(15+(TOP-15)/20*(k-.5), 1) for k in GAUGES]
def unbalance(B, ed, ad, i, heavy, turn):
    a, b = B/f'blade_{i}.dat', B/f'air_{i}.dat'; shutil.copy(next(B.glob('*ElastoDyn_blade.dat')), a); sub(a, [('AdjBlMs', float((re.search(r'(?m)^\s*(\S+)\s+AdjBlMs', a.read_text()))[1])*heavy)]); L = next(B.glob('*AeroDyn15_blade.dat')).read_text().splitlines(); j = next(j for j, l in enumerate(L) if l.split()[:1] == ['BlSpn']); c = L[j].split().index('BlTwist')
    for k in range(j+2, len(L)):
        q = L[k].split()
        if len(q) > c: q[c] = f'{float(q[c])+turn:.6f}'; L[k] = ' '.join(q)
    b.write_text('\n'.join(L)+'\n'); sub(ed, [(f'BldFile{i}', f'"../{B.name}/{a.name}"')]); sub(ad, [(f'ADBlFile({i})', f'"../{B.name}/{b.name}"')])
def stc(f, var, beat=1.):
    hz, zeta, room = VARIANTS[var]; hz *= beat; w = 2*np.pi*hz; k, c = KG*w*w, 2*zeta*KG*w; H = '---------------------- '; T = [H+'SIMULATION CONTROL', 'False Echo', H+'DOF', '2 StC_DOF_MODE', 'false StC_X_DOF', 'false StC_Y_DOF', 'false StC_Z_DOF', H+'LOCATION', '0 StC_P_X', '0 StC_P_Y', f'{HANG-15:.3f} StC_P_Z', H+'INITIAL']
    T += ['0 StC_X_DSP', '0 StC_Y_DSP', '0 StC_Z_DSP', '"none" StC_Z_PreLd', H+'CONFIGURATION', f'{room} StC_X_PSP', f'{-room} StC_X_NSP', f'{room} StC_Y_PSP', f'{-room} StC_Y_NSP', '0 StC_Z_PSP', '0 StC_Z_NSP', H+'MASS', f'{KG} StC_X_M', f'{KG} StC_Y_M', '0 StC_Z_M', f'{KG} StC_XY_M', f'{k:.2f} StC_X_K', f'{k:.2f} StC_Y_K', '0 StC_Z_K', f'{c:.2f} StC_X_C', f'{c:.2f} StC_Y_C', '0 StC_Z_C']
    T += ['2.0E+06 StC_X_KS', '2.0E+06 StC_Y_KS', '0 StC_Z_KS', '5.0E+04 StC_X_CS', '5.0E+04 StC_Y_CS', '0 StC_Z_CS', H+'USER SPRING', 'False Use_F_TBL', '2 NKInpSt', H+'TABLE', 'X F_X Y F_Y Z F_Z', '(m) (N) (m) (N) (m) (N)', '-6 0 -6 0 -6 0', '6 0 6 0 6 0', H+'CONTROL', '0 StC_CMODE', '0 StC_CChan', '1 StC_SA_MODE']+[f'0 StC_{a}_C_{q}' for a in 'XYZ' for q in ('HIGH', 'LOW')]+[f'0 StC_{a}_C_BRAKE' for a in 'XYZ']
    T += [H+'TLCD']+[f'1 {n}_{a}' for a in 'XY' for n in ('L', 'B', 'area', 'area_ratio', 'headLossCoeff', 'rho')]+[H+'PRESCRIBED', '1 PrescribedForcesCoord', '"none" PrescribedForcesFile', '-'*60]; f.write_text('------- STRUCTURAL CONTROL (StC) INPUT FILE\nthe damper of the drawn tower\n'+'\n'.join(T)+'\n')
def cycles(x):
    """rainflow: ranges and how often"""
    d = np.diff(x); x = x[np.r_[True, d != 0]]; k = np.r_[0, 1+np.where((x[1:-1]-x[:-2])*(x[2:]-x[1:-1]) < 0)[0], len(x)-1]; o, st = [], []
    for v in x[k]:
        st.append(v)
        while len(st) >= 3:
            a, b = abs(st[-1]-st[-2]), abs(st[-2]-st[-3])
            if a < b: break
            if len(st) == 3: o.append((b, .5)); st.pop(0)
            else: o.append((b, 1.)); del st[-3:-1]
    return np.array(o+[(abs(b-a), .5) for a, b in zip(st, st[1:])])
def rain(x, m=4): c = cycles(x); return float((c[:, 0]**m*c[:, 1]).sum())
def steps(x, seconds):
    c = cycles(x); u, i = np.unique((c[:, 0]/.5).astype(int), return_inverse=True); return [[(q+.5)*.5, float(w)] for q, w in zip(u.tolist(), np.bincount(i.ravel(), c[:, 1])/seconds)]
LEAN = {}; lean = lambda n: n[:3]+'along' if n in YEAR else n
def one(a):
    name, seed, var = a; U, TI, sh, hs, tp, T = CASES[name]; T = SHORT or (500 if var == 'free' else T); stops = name == 'stop' and var != 'free'; d = OUT/'-'.join(map(str, a)); shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); parked = name[:4] in ('stor', 'idle'); M = json.loads(json.dumps(MACHINE)); w = OUT/f'wind-{name}-{seed}'
    if var != 'locked':
        for q in M['support']['rows']:
            if q[0] > 132.0005 or q is [r for r in M['support']['rows'] if abs(r[0]-132) < .01][-1]: q[3] -= KG/(TOP-132)
    if name in SOFT:
        for q in M['support']['rows']: q[4] *= SOFT[name][0]**2
    case = dict(name='power' if name == 'stop' and var == 'free' else name, U=U, rpm=.1 if parked else 5. if U < 7 else 7.56, pitch=90. if parked else PITCH[U], box=json.loads((w/'box.json').read_text()) if TI else None, water=[[0, 0], [T, 0]], stop_pitch=[[0, 2]]); (d/'wind').symlink_to(w)
    lib = DLL; m, p = deck(DECK, d, lib, T, case, M); ed, sv, ad = [m/f'{p}_{n}.dat' for n in ('ElastoDyn', 'ServoDyn', 'AeroDyn15')]
    if stops: stop_program(m, lib, [[0, 2]], 200.); sub(sv, [('TimGenOf', 200.)])
    if parked: sub(sv, [('PCMode', 0), ('VSContrl', 0), ('TimGenOn', 9999.9)]); sub(ad, [('Wake_Mod', 0), ('UA_Mod', 0)])
    sub(sv, [('YawNeut', YAWED.get(name, 0))])   # without it the yaw spring swings the nacelle back into the wind
    sub(ed, [('NacYaw', YAWED.get(name, 0))]+([(q, LEAN[lean(name)].get(q, 0) if lean(name) in LEAN else 0) for q in ('TTDspFA', 'TTDspSS', 'PtfmSurge', 'PtfmPitch', 'PtfmSway', 'PtfmRoll')] if lean(name) in LEAN or parked else []))
    if sh != .14: sub(next((d/'IEA-15-240-RWT').glob('*InflowFile.dat')), [('PLExp_Hawc', sh), ('URef', U*(case['box']['refHt']/150)**sh)])
    sub(m/f'{p}_SeaState.dat', [('WaveMod', 2), ('WaveTMax', T), ('WaveDT', .25), ('WaveHs', hs), ('WaveTp', tp), ('WaveDir', WAVES.get(name, 90)), ('WaveSeed(1)', 1000+seed)]); s = ed.read_text(); s = re.sub(r'(?m)^\s*\S+\s+NTwGages.*$', f'{len(GAUGES)} NTwGages', s); s = re.sub(r'(?m)^.*TwrGagNd .*$', ', '.join(map(str, GAUGES))+' TwrGagNd', s)
    extra = [f'"TwHt{i+1}ML{x}t"' for i in range(len(GAUGES)) for x in 'xy']; i = s.index('\n', s.index('OutList')); ed.write_text(s[:i+1]+'\n'.join(extra)+'\n'+s[i+1:])
    if name in SOFT and SOFT[name][1]:
        for i, (heavy, turn) in enumerate(((1.005, .3), (1., -.3))): unbalance(d/'IEA-15-240-RWT', ed, ad, i+1, heavy, turn)
    if VARIANTS[var]: stc(m/'damper.dat', var, SOFT.get(name, (1,))[0] if var != 'drawn' else 1); sub(sv, [('NumTStC', 1), ('TStCfiles', '"damper.dat"')]); s = sv.read_text(); i = s.index('\n', s.index('OutList')); sv.write_text(s[:i+1]+'"TStC1_XQ"\n"TStC1_YQ"\n'+s[i+1:])
    sub(m/f'{p}.fst', [('DT_Out', .05)]); env = {k: v for k, v in os.environ.items() if k != 'LD_LIBRARY_PATH'}; env['OMP_NUM_THREADS'] = '1'
    subprocess.run([OF, f'{p}.fst'], cwd=m, stdout=open(d/'log.txt', 'w'), stderr=subprocess.STDOUT, env=env); log = (d/'log.txt').read_text(errors='replace'); o = next(m.glob('*.outb'), None)
    if 'terminated normally' not in log or not o: return '-'.join(map(str, a)), dict(failed=log[-600:])
    x = read(o); t = x['Time']; k = t > (0 if SHORT else 195 if stops else 200 if name == 'stop' or var == 'free' else 60 if name in YAWED else 300); n = k.sum()*(t[1]-t[0]); C = {'foot side': x['TwrBsMxt']/1e3, 'foot fore-aft': x['TwrBsMyt']/1e3, 'sea bed side': x['-ReactMXss']/1e6, 'sea bed fore-aft': x['-ReactMYss']/1e6}
    for i, z in enumerate(ZG): C[f'{z:.0f} m side'], C[f'{z:.0f} m fore-aft'] = x[f'TwHt{i+1}MLxt']/1e3, x[f'TwHt{i+1}MLyt']/1e3
    H = TOP-15; y = x['YawBrTDyt']+x['PtfmSway']-H*np.sin(np.radians(x['PtfmRoll'])); f = np.fft.rfftfreq(k.sum(), t[1]-t[0]); S = abs(np.fft.rfft((y[k]-y[k].mean())*np.hanning(k.sum()))); b = (f > .1) & (f < .2)
    r = dict(seconds=n, equal_range_MNm={c: (rain(v[k])/n)**.25 for c, v in C.items()}, highest_MNm={c: float(abs(v[k]).max()) for c, v in C.items()}, top_side_sd_m=float(y[k].std()), side_beat_Hz=float(f[b][S[b].argmax()]), wave_sd_m=float(x['Wave1Elev'][k].std()), rpm=float(x['RotSpeed'][k].mean()))
    r['lean'] = {q: float(x[c][k].mean()) for q, c in (('TTDspFA', 'YawBrTDxt'), ('TTDspSS', 'YawBrTDyt'), ('PtfmSurge', 'PtfmSurge'), ('PtfmPitch', 'PtfmPitch'), ('PtfmSway', 'PtfmSway'), ('PtfmRoll', 'PtfmRoll'))}
    # what a point of the wall feels: moment about its own axis, points every 30 degrees round from the lee side; cycles in steps of 0.5 MNm, how often in a second
    if name in YEAR or name in SOFT or name[:5] == 'run12': r['cycles_a_second'] = {g: {str(a): steps(C[f'{g} fore-aft'][k]*np.cos(np.radians(a))+C[f'{g} side'][k]*np.sin(np.radians(a)), n) for a in range(0, 180, 30)} for g in ('foot', '102 m')}
    q = x['YawBrMzp'][k]/1e3; r['yaw_bearing_MNm'] = dict(highest=float(abs(q).max()), mean=float(q.mean()), sd=float(q.std()))
    # shaking of the tower's top between 0.25 and 0.38 Hz, where the hanging cables have their beat: spread and largest, m/s2
    for c, u in (('side', y), ('fore-aft', x['YawBrTDxt']+x['PtfmSurge']+H*np.sin(np.radians(x['PtfmPitch'])))): Q = np.fft.rfft(u[k]-u[k].mean()); Q *= -(2*np.pi*f)**2*((f >= .25) & (f <= .38)); g = np.fft.irfft(Q, k.sum()); r.setdefault('shake_025_038Hz_m_s2', {})[c] = [float(g.std()), float(abs(g).max())]
    h = k.nonzero()[0]; r['foot_sd_first_and_second_half_MNm'] = {c: [float(C[c][q].std()) for q in np.array_split(h, 2)] for c in ('foot side', 'foot fore-aft')}
    if VARIANTS[var]: s = np.hypot(x['TStC1_XQ'], x['TStC1_YQ'])[k]; r.update(damper_swing_max_m=float(s.max()), damper_side_sd_m=float(x['TStC1_YQ'][k].std()), share_of_time_past_330mm=float((s > .33).mean()))
    shutil.rmtree(d); return '-'.join(map(str, a)), r
if __name__ == '__main__':
    DECK, OF, DLL = sys.argv[1], str(pathlib.Path(sys.argv[2]).resolve()), pathlib.Path(sys.argv[3]).resolve(); OUT = pathlib.Path(sys.argv[4]).resolve(); JOBS = int(sys.argv[5]) if len(sys.argv) > 5 else 30; only = sys.argv[6:]; SHORT = 20 if 'short' in only else 0; only = [o for o in only if o != 'short']; OUT.mkdir(parents=True, exist_ok=True)
    MACHINE = json.loads(subprocess.check_output(['node', str(HERE/'pair.mjs'), 'give', 'turb-12-stiff', '10', str(OUT/'scrap')]))['machine']
    todo = [(c, s, v) for c in ('storm', 'idle10', 'idle18', 'run12', 'stop') for s in (1, 2, 3) for v in VARIANTS if v != 'free']
    if only: todo = [(a, int(b), c) for a, b, c in (o.split('-') for o in only)]
    for c, s in sorted({q[:2] for q in todo}|{(lean(q[0]), 1) for q in todo}):
        U, TI, sh, hs, tp, T = CASES[c]
        if TI: w = OUT/f'wind-{c}-{s}'; g = json.loads(subprocess.check_output(['node', str(HERE.parent/'validation/export_wind.mjs'), str(w), str(700+s), str(U), str(TI), '256' if SHORT else '2048'])); (w/'box.json').write_text(json.dumps(g))
        else: (OUT/f'wind-{c}-{s}').mkdir(exist_ok=True)
    R = {}; LEAN = {}
    with ThreadPoolExecutor(JOBS) as ex:
        for n, r in ex.map(one, [(c, 1, 'free') for c in dict.fromkeys(lean(q[0]) for q in todo)]): R[n] = r; print(n, json.dumps(r)[-420:], flush=True); LEAN[n.split('-')[0]] = r['lean']
    with ThreadPoolExecutor(JOBS) as ex:
        for n, r in ex.map(one, todo): R[n] = r; (OUT/'damper.json').write_text(json.dumps(dict(mass_kg=KG, hangs_at_m=HANG, variants={k: v and dict(Hz=v[0], damping=v[1], room_m=v[2]) for k, v in VARIANTS.items()}, runs=R), indent=1)+'\n'); print(n, json.dumps(r)[:700], flush=True)
