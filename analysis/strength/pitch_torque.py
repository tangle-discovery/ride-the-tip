#!/usr/bin/env python3
"""Torque on the pinion's shaft of one pitch drive while the machine runs, for sizing its gears: greatest, and a steady one that wears a gear the same way, with the turns of the pinion.
Series of the running owner (OpenFAST with BeamDyn, blades that twist, class B turbulence, one seed, 40 to 235 s: the last seconds are spoilt by the filter), slower than 0.95 Hz: without the vibration above 21 m/s.   python analysis/strength/pitch_torque.py FOLDER -> results_pitch_torque.json
Friction of the bearing with coefficient 0.003, ASSUMED (hub_open.py). Two drives share, one takes a tenth more. No load factor in the lasting figures. Ring 190 teeth, pinion 13."""
import sys, json, numpy as np; from pathlib import Path; from scipy.signal import butter, sosfiltfilt
o = {}; share = 1.1 / 2 / 2.36 * .1625                                   # torque of one drive per moment on the blade
for n, f in (('21 m/s', 's_U21'), ('23 m/s', 's_U23'), ('24 m/s', 's_base'), ('25 m/s', 's_U25'), ('24 m/s, blade as drawn', 's_drawn')):
    d = np.load(Path(sys.argv[1]) / f'{f}.npz'); t = d['Time']; k = (t >= 40) & (t < 235); fs = 1 / np.median(np.diff(t)); low = butter(6, .95, 'low', fs=fs, output='sos'); A = []; travel = []; raw, slow, at = [], [], []
    for b in '123':
        mz = sosfiltfilt(low, d[f'B{b}RootMzr'])[k]; S = lambda c: sosfiltfilt(low, d[f'B{b}Root{c}r'])[k]; m = np.hypot(S('Mx'), S('My')); fr = np.hypot(S('Fx'), S('Fy')); raw.append(np.hypot(d[f'B{b}RootMxr'], d[f'B{b}RootMyr'])[k].max()); slow.append(m.max()); th = d[f'BldPitch{b}'][k]; v = np.gradient(sosfiltfilt(low, d[f'BldPitch{b}'])[k], 1 / fs)
        fric = .0015 * (4.4 * m + fr * 5.44); drive = np.abs(mz) + fric                                                  # the worse way round: friction against the drive
        j = int(np.argmax(drive)); at.append(dict(blade=int(b), t_s=round(float(t[k][j]), 2), moment_Nm=float(abs(mz[j])), bending_Nm=float(m[j]), side_N=float(fr[j]), with_friction_Nm=float(drive[j]))); A.append(np.c_[drive * share, np.abs(v), np.abs(mz) * share]); travel.append(np.abs(np.diff(sosfiltfilt(low, d[f'BldPitch{b}'])[k])).sum() / (t[k][-1] - t[k][0]) * 3600)
    A = np.concatenate(A); T, v, H = A.T; w = v / v.sum(); eq = lambda p: float((w * T**p).sum()**(1 / p)); o[n] = dict(same_instant=max(at, key=lambda a: a['with_friction_Nm']), root_bending_MNm_slow_and_raw=[round(float(max(slow)) / 1e6, 1), round(float(max(raw)) / 1e6, 1)], greatest_kNm=round(float(T.max()) / 1e3, 1), lasting_bending_kNm=round(eq(6.2) / 1e3, 1), lasting_flank_kNm=round(eq(3.3) / 1e3, 1), mean_kNm=round(float(T.mean()) / 1e3, 1), holding_mean_kNm=round(float(H.mean()) / 1e3, 1), pitch_travel_deg_per_hour=round(float(np.mean(travel))), pinion_turns_per_hour=round(float(np.mean(travel)) / 360 * 190 / 13, 1))
    print(n, o[n])
big = None                                                               # the raw signal, with the vibration: also moment, bending and side force of one instant
for f in ('s_U21', 's_U23', 's_base', 's_U25', 's_drawn'):
    d = np.load(Path(sys.argv[1]) / f'{f}.npz'); t = d['Time']; k = t >= 40
    for b in '123':
        mz = np.abs(d[f'B{b}RootMzr'])[k]; m = np.hypot(d[f'B{b}RootMxr'], d[f'B{b}RootMyr'])[k]; fr = np.hypot(d[f'B{b}RootFxr'], d[f'B{b}RootFyr'])[k]; T = mz + .0015 * (4.4 * m + fr * 5.44); i = int(np.argmax(T))
        if big is None or T[i] > big['with_friction_Nm']: big = dict(run=f, blade=int(b), t_s=round(float(t[k][i]), 2), moment_Nm=float(mz[i]), bending_Nm=float(m[i]), side_N=float(fr[i]), with_friction_Nm=float(T[i]))
o['with the vibration'] = dict(same_instant=big); print(big)
o['filter'] = 'this filter lets a little of the vibration through: with a sharp one the running owner finds 850 kN m on the blade instead of 1,029 (24 m/s, blade as drawn). The sums keep 1,029, which lies above that; 850 is a LOWER bound of the design value (one seed, 195 s, ordinary turbulence)'
o['open'] = 'only winds from 21 m/s, 200 s each, one seed; ordinary winds between 11 and 20 m/s, where the drives work most hours, are missing: no cycles for a life yet. Exponents 6.2 for bending and 3.3 for flanks assumed'
Path(__file__).with_name('results_pitch_torque.json').write_text(json.dumps(o, indent=1))
