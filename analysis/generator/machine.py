#!/usr/bin/env python3
"""Generator, second page: terminal power factor, losses and efficiency, demagnetisation, cogging, magnetic pull.
Uses the field model and the rated point of magnetics.py (run that first)."""
from magnetics import *
def linkdq(m, ni, d, el): m.solve(ni, el); L = m.linkage(); a = np.array([0, 2, 4]) * np.pi / 3; v = 2 / 3 * np.sum(L * np.exp(1j * a)) * np.exp(-1j * d); return v    # real = d axis, imaginary = q axis
def bpar(m, frac=.02):
    """flux density along the magnetisation in every magnet: volume share below a level, and the lowest value away from corners"""
    b = m.B(); er = CF((x, y)) / m.r; s_ = m.mesh.MaterialCF({'magN': 1., 'magS': -1.}, 0); v = s_ * (b * er); M = m.mesh.Materials('mag.*'); A = Integrate(1, m.mesh, definedon=M)
    share = lambda lim: Integrate(IfPos(lim - v, 1, 0), m.mesh, definedon=M, order=6) / A
    lo, hi = -2., 1.3
    for _ in range(18):
        mid = (lo + hi) / 2
        if share(mid) > frac: hi = mid
        else: lo = mid
    return hi, share
if __name__ == '__main__':
    Rz = Results('generator', 'machine.py'); d0 = json.loads((AN / 'generator/results_magnetics.json').read_text())['data']; ni, d, sg = d0['NI'], d0['d_axis'], d0['sign']
    m = Machine(); m.solve(); d, lam0 = m.dqangle(); w = 2 * np.pi * F_E; Acu = m.area; T_ = TRATED
    v = linkdq(m, ni, d, d + sg * np.pi / 2); i = 1j * sg                                                                                              # current phasor on the q axis
    pf = abs(np.real((1j * v) * np.conj(i))) / abs(v); print('linkage per turn at load d %.2f q %.2f Wb, open %.2f; power factor at q-axis current %.3f' % (v.real, v.imag, lam0, pf))
    Lq = abs(v.imag) / ni; sc = linkdq(m, ni, d, d + np.pi); Ld = (lam0 - sc.real) / ni; nisc = lam0 / Ld; print('Ld, Lq per turn^2', Ld, Lq, 'steady short-circuit NI', nisc, '=', nisc / ni, 'x rated')
    # losses. copper: DC loss in the filled CAD slot, end turns by the reference's formula; iron: reference coefficients on FE flux density
    tau_s = 2 * np.pi * R['st'] / SLOTS; bt = 2 * np.pi * 4.84 / SLOTS - Acu / (R['so'] - R['si']) * 2; lturn = 2 * (LEN + np.pi / 4 * (tau_s + bt)); J = d0['J']
    Pcu = RHOCU * J**2 * (SLOTS * 2 * Acu * KF) * lturn / 2 ; f60 = F_E / 60
    m.solve(ni, d + sg * np.pi / 2); B2 = Norm(m.B())**2; rad = m.r; zone = lambda a, b: Integrate(IfPos(rad - a, 1, 0) * IfPos(b - rad, 1, 0) * B2, m.mesh, definedon=m.mesh.Materials('fe'), order=6) * NSEC * LEN * 7700
    # peak over a cycle ~ local peak: teeth carry sinusoidal flux, so the 12-tooth average of B^2 is half of the cycle peak^2 ; the same holds for the yoke
    Pfe = 2 * (zone(R['si'], R['st']) + zone(R['yi'], R['si'])) / 1.5**2 * (4 * f60 + 1 * f60**2) * 1.7                                              # 1.7: build factor, assumed
    Pmag = 300 * 200 * .8 * np.pi * 2 * R['mi'] / 200 * LEN; Pstray = .2 * Pfe; Pfric = 2 * 4e3 * 13e6 * 0 + 30e3; losses = dict(copper=Pcu, iron=Pfe, magnets=Pmag, stray=Pstray, bearing_and_seal=Pfric)
    Pm = 15e6 / .957; eff = 1 - sum(losses.values()) / Pm; print('losses kW', {k: round(q / 1e3) for k, q in losses.items()}, 'efficiency', eff)
    Aturn = 3396 / 6e6; Pcu_min = RHOCU * J**2 * (SLOTS * 2 * Acu * KF) * lturn / 2 * (Acu * KF / (2 * Aturn))
    # demagnetisation: rated load and steady short circuit, magnets hot. Remanence -0.12 %/K, coercivity from an assumed 45SH-class grade
    TM = 80.; brh = BR * (1 - .0012 * (TM - 20)); Hcj = 1592e3 * (1 - .0055 * (TM - 20)); knee = brh - MU0 * MUR * .9 * Hcj; dem = {}
    for nm, (k, an) in dict(rated=(1, sg * np.pi / 2), short_circuit=(nisc / ni, np.pi), short_circuit_peak=(1.8 * nisc / ni, np.pi)).items():
        m.solve(k * ni, d + an, br=brh); q, sh = bpar(m); dem[nm] = dict(B2pct=q, share_below_knee=float(sh(knee))); print('demag', nm, dem[nm], 'knee', knee)
    # cogging over one period (0.3 deg): remesh at every position, torque from the gap integral
    P = 360 / 1200; pos = np.linspace(0, P, 9)[:-1]; cog = []
    for a in pos: c = Machine(rot=a, h=.8); c.solve(); cog.append(c.torque())
    cog = np.array(cog); print('cogging kNm', np.round(cog / 1e3, 1), 'peak-peak % rated', 100 * np.ptp(cog) / T_)
    # pull and its gradient with gap: uniform closure by 1 mm
    p0 = []; 
    for dg in (0., .001, .002): c = Machine(dg=dg); c.solve(); p0.append(float(c.pull()))
    kA = (p0[1] - p0[0]) / .001; ge = R['mi'] - R['st'] + (R['mo'] - R['mi']) / MUR; hk = d0['Brms']**2 / MU0 / ge; r0 = R['st']; kr = kA * np.pi * r0 * LEN
    print('pull', p0, 'Pa; gradient FE', kA, 'hand', hk, 'N/m3; sideways', kr / 1e6, 'MN/m')
    Rz.computed('power_factor', 'Terminal power factor with all current on the torque axis', pf, '-', 'reference assumes 0.85. The 447 mm deep slot leaks: a passive rectifier could not run this machine, the converter must supply the reactive current')
    Rz.computed('efficiency', 'Generator efficiency at rated load, copper filling the CAD slot', eff, '-', 'published 0.957 (constant in the ontology, may include the converter); iron and magnet loss coefficients are the reference optimiser\'s')
    Rz.claim('efficiency_published', 'Generator efficiency in the ontology', .957, '-', 'published', SRC + ' WT_Ontology drivetrain.generator.rpm_efficiency')
    Rz.computed('copper_loss', 'Copper loss at rated load', Pcu, 'W', f'{Pcu_min/1e6:.2f} MW if only the copper of the optimiser (6 A/mm2) were in the slot'); Rz.computed('iron_loss', 'Iron loss at rated load', Pfe, 'W')
    Rz.computed('short_circuit', 'Steady short-circuit current over rated current', nisc / ni, '-', 'low because the machine reactance is high'); Rz.computed('demag_sc', 'Magnet flux density exceeded in 98 % of the magnet, first short-circuit peak at 80 C', dem['short_circuit_peak']['B2pct'], 'T', f'demagnetisation knee {knee:.2f} T for an assumed 45SH-class grade (Hcj 1592 kA/m at 20 C); the reference names no grade')
    Rz.computed('cogging', 'Cogging torque, peak to peak, perfect geometry', 100 * np.ptp(cog) / T_, '% rated', '1200 pulses a turn; real cogging comes from tolerances and is larger')
    Rz.computed('pull_mean', 'Mean radial magnetic traction in the gap', p0[0], 'Pa', f'{p0[0]*2*np.pi*r0*LEN/1e6:.0f} MN total, balanced only while the gap is even'); Rz.computed('neg_stiffness', 'Negative magnetic stiffness for a sideways rotor', kr, 'N/m', f'hand B^2/(mu0 g) gives {hk*np.pi*r0*LEN/1e6:.0f} MN/m; uses magnets and gap as the reluctance path')
    Rz.data.update(pf=pf, Ld=Ld, Lq=Lq, losses=losses, eff=eff, demag=dem, knee=knee, cogging=dict(pos=pos, T=cog), pull=p0, kA=kA, k_hand=hk, k_rotor=kr, Pcu_min=Pcu_min); Rz.save()
