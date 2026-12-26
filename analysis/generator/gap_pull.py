#!/usr/bin/env python3
"""NEVER RUN TO ITS END: stopped on 24 December, because the gap stays at 10 mm; there is no result file. What a wider gap or thinner magnets do to the pull per millimetre that draws the rotor off centre, and what they cost. The field model of magnetics.py (iron with saturation, published slots and tooth tips), magnets and gap changed.
On the farm, never here: python analysis/generator/gap_pull.py     (13 machines, eight at a time)
For each machine: pull per mm of closing gap, no load and at rated torque; the same when the coils hold their flux (all coil pairs of a phase in parallel, as drawn: a current runs round between them, by our sum with no resistance, the best case); current, heat, power factor and converter for the same rated torque, current on the torque axis; lowest field in the magnets at rated load and at 1.8 times the steady short circuit, 80 C, against the knee of an assumed 45SH grade.
Magnet weight at 7,500 kg/m3 over the length of the iron. Heat in the copper goes with the square of the current. Slots, iron and length are unchanged. Nothing here has been built."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import magnetics as G, machine as K; from magnetics import *
BASE = dict(gap=10.1, hm=58.4); YOKE = R['ro'] - R['mo']; D0 = json.loads((AN / 'generator/results_magnetics.json').read_text())['data']; sg = D0['sign']
def rig(gap, hm): R['mi'] = R['st'] + gap/1e3; R['mo'] = R['mi'] + hm/1e3; R['ro'] = R['mo'] + YOKE
def open_(dg=0.): m = Machine(dg=dg); m.solve(); return m
def case(a):
    gap, hm, back = a; rig(**BASE); lam_b = open_().dqangle()[1]
    if back:                                                       # magnets thicker until the coils see the old flux
        h0, h1 = hm, hm*1.12; rig(gap, h0); f0 = open_().dqangle()[1]
        for _ in range(3): rig(gap, h1); f1 = open_().dqangle()[1]; h0, f0, h1 = h1, f1, h1 + (lam_b - f1)*(h1 - h0)/(f1 - f0)
        hm = float(h1)
    rig(gap, hm); m = open_(); d, lam = m.dqangle(); o = dict(gap=gap, magnet_mm=round(hm, 1), magnet_t=round(float(np.pi*(R['mo']**2 - R['mi']**2)*.8*LEN*7.5), 1), B1=float(m.harmonic()[0]), linkage=float(lam), pull_kPa=float(m.pull())/1e3)
    q = d + sg*np.pi/2; ni = D0['NI']; m.solve(ni, q); t = abs(m.torque()); o['torque_at_old_current'] = float(t/TRATED)
    for _ in range(4): ni *= (TRATED/t)**1.1; m.solve(ni, q); t = abs(m.torque())
    v = K.linkdq(m, ni, d, q); pf = abs(np.real((1j*v)*np.conj(1j*sg)))/abs(v); o.update(torque_reached=float(t/TRATED), current=float(ni/D0['NI']), copper_heat=float((ni/D0['NI'])**2), power_factor=float(pf), converter_MVA=float(15e6/.957/pf/1e6))
    sc = K.linkdq(m, ni, d, d + np.pi); Ld = (lam - sc.real)/ni; o['Ld_mH'] = float(Ld*1e3); o['Lq_mH'] = float(abs(v.imag)/ni*1e3); brh = BR*(1 - .0012*60); knee = brh - MU0*MUR*.9*1592e3*(1 - .0055*60); o['knee_T'] = float(knee)
    for nm, (k, an) in dict(rated=(ni, q), short_circuit_peak=(1.8*lam/Ld, d + np.pi)).items(): m.solve(k, an, br=brh); lo, sh = K.bpar(m); o['lowest_field_'+nm] = float(lo); o['below_knee_'+nm] = float(sh(knee))
    p = {}
    for s_ in (-1, 1):
        c = open_(s_*1e-3); l = c.dqangle()[1]; p['no_load', s_] = float(c.pull()); i = (l - lam)/Ld; an = d + (np.pi if i > 0 else 0); p['held_l', s_] = float(K.linkdq(c, abs(i), d, an).real/lam); p['flux_held', s_] = float(c.pull()); c.solve(ni, q); p['rated', s_] = float(c.pull())
    for nm in ('no_load', 'flux_held', 'rated'): k = (p[nm, 1] - p[nm, -1])/2e-3; o['per_m_'+nm] = k; o['sideways_MN_per_mm_'+nm] = float(k*np.pi*(R['st'] + gap/2e3)*LEN/1e9)
    o['flux_held_check'] = [p['held_l', -1], p['held_l', 1]]; o['formula_per_m'] = float(2*o['pull_kPa']*1e3*19.71/np.tanh(19.71*(gap + hm)/1e3)); print(json.dumps(o), flush=True); return o
CASES = [(10.1, 58.4, 0), (11.1, 58.4, 0), (12.1, 58.4, 0), (13.1, 58.4, 0), (11.1, 58.4, 1), (12.1, 58.4, 1), (13.1, 58.4, 1), (10.1, 45., 0), (10.1, 35., 0), (10.1, 28., 0), (12.1, 45., 0), (12.1, 35., 0), (13.1, 45., 0)]
if __name__ == '__main__':
    from multiprocessing import get_context
    with get_context('spawn').Pool(8, maxtasksperchild=1) as P: out = P.map(case, CASES, chunksize=1)
    (AN / 'generator/results_gap_pull.json').write_text(json.dumps(dict(cases=out), indent=1) + '\n')
